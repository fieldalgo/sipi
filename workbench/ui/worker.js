// Pyodide remains an unmodified, separate runtime asset.
// Messages: {id, input} runs a calculation; {id, type: 'hello'} loads the engine and
// returns its identity. Optional fields: progress (true asks for {id, type: 'progress'}
// messages before the reply; replies keep the original form) and manifest_sha256 (the
// expected SHA-256 of runtime-manifest.json, checked before anything else is trusted).
// Engine assets live beside this script, or under the same-origin directory named by
// ?engine= (a static build keeps the app and the engine in separate versioned paths).
const engineBase = (() => {
  const raw = new URLSearchParams(self.location.search).get('engine');
  const url = new URL(raw ?? './', self.location.href);
  if (url.origin !== self.location.origin || url.search || url.hash) throw new Error('The engine assets must be a same-origin directory.');
  return url.href.endsWith('/') ? url.href : url.href + '/';
})();
// Only bytes whose SHA-256 matched the manifest reach Pyodide: each listed file is
// fetched once, checked, then served from memory; other engine requests are refused.
const nativeFetch = self.fetch.bind(self);
const verifiedAssets = new Map();
let sealed = false;
self.fetch = async (input, init) => {
  if (!sealed) return nativeFetch(input, init);
  const url = new URL(typeof input === 'string' || input instanceof URL ? input : input.url, engineBase).href;
  const bytes = verifiedAssets.get(url);
  if (!bytes) throw new TypeError('Unverified calculation asset requested: ' + url);
  return new Response(bytes, {status: 200, headers: {'Content-Type': url.endsWith('.wasm') ? 'application/wasm' : 'application/octet-stream'}});
};
let runtime;
let running = false;
let report = () => {};

async function sha256(bytes) {
  return [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))].map(v => v.toString(16).padStart(2, '0')).join('');
}

async function checkedBytes(path, manifest) {
  const response = await nativeFetch(new URL(path, engineBase));
  if (!response.ok) throw new Error('Could not load calculation asset: ' + path);
  const bytes = await response.arrayBuffer();
  const hash = await sha256(bytes);
  if (hash !== manifest.files[path]?.sha256) throw new Error('Calculation asset integrity mismatch: ' + path);
  return bytes;
}

async function initialize(expectedManifest) {
  const started = performance.now();
  report({stage: 'manifest'});
  const response = await nativeFetch(new URL('./runtime-manifest.json', engineBase));
  if (!response.ok) throw new Error('The browser calculation assets are not staged.');
  const manifestBytes = await response.arrayBuffer();
  if (manifestBytes.byteLength > 1024*1024) throw new Error('Browser manifest exceeds 1 MiB.');
  const manifestSha256 = await sha256(manifestBytes);
  if (expectedManifest !== undefined && manifestSha256 !== expectedManifest)
    throw new Error('Browser manifest does not match the expected SHA-256.');
  const manifestText = new TextDecoder('utf-8', {fatal: true}).decode(manifestBytes);
  const manifest = JSON.parse(manifestText);
  const entries = Object.entries(manifest.files || {});
  if (!entries.length || entries.length > 128) throw new Error('Browser manifest needs 1 to 128 source files.');
  let total = 0, verified = 0;
  const checked = new Map();
  const declared = entries.reduce((sum, [, row]) => sum + (Number.isSafeInteger(row?.bytes) ? row.bytes : 0), 0);
  for (const [path, row] of entries) {
    if (!/^(?:(?:runtime|wheels)\/[A-Za-z0-9_+.-]+|[a-z_]+\.py|notices\.txt)$/.test(path)
        || path.split('/').some(part => part === '.' || part === '..')
        || !Number.isSafeInteger(row?.bytes) || row.bytes < 0 || row.bytes > 64*1024*1024
        || !/^[0-9a-f]{64}$/.test(row?.sha256)) throw new Error('Invalid browser source-file descriptor.');
    total += row.bytes;
    if (total > 128*1024*1024) throw new Error('Browser source files exceed 128 MiB.');
    const bytes = await checkedBytes(path, manifest);
    if (bytes.byteLength !== row.bytes) throw new Error('Calculation asset size mismatch: ' + path);
    verified += bytes.byteLength;
    report({stage: 'verify', loaded: verified, total: declared});
    checked.set(path, bytes);
    verifiedAssets.set(new URL(path, engineBase).href, bytes);
  }
  sealed = true;
  report({stage: 'runtime'});
  // The two runtime scripts run from the checked bytes; Pyodide skips loading
  // pyodide.asm.js again once _createPyodideModule exists.
  for (const name of ['runtime/pyodide.js', 'runtime/pyodide.asm.js']) {
    if (!checked.has(name)) throw new Error('Runtime script was not checked: ' + name);
    const url = URL.createObjectURL(new Blob([checked.get(name)], {type: 'text/javascript'}));
    try { importScripts(url); } finally { URL.revokeObjectURL(url); }
  }
  const pyodide = await loadPyodide({indexURL: new URL('./runtime/', engineBase).href});
  if (pyodide.version !== manifest.pyodide) throw new Error('Browser runtime version does not match its manifest.');
  report({stage: 'packages'});
  await pyodide.loadPackage(['numpy', 'scipy', 'shapely']);
  report({stage: 'engine'});
  const target = '/home/pyodide/sipi-env';
  pyodide.FS.mkdirTree(target);
  for (const wheel of manifest.wheels) {
    if (!checked.has(wheel)) throw new Error('Source wheel was not checked: ' + wheel);
    pyodide.unpackArchive(checked.get(wheel), 'zip', {extractDir: target});
  }
  for (const name of ['engine.py', 'artifacts.py', 'recording.py', 'browser_recording.py']) {
    if (!checked.has(name)) throw new Error('Calculation helper was not checked: ' + name);
    pyodide.FS.writeFile(target + '/' + name, new Uint8Array(checked.get(name)));
  }
  pyodide.globals.set('_sipi_source_manifest', manifestText);
  pyodide.runPython(`import sys, json, time\nsys.path.insert(0, ${JSON.stringify(target)})\nfrom engine import execute_interactive\nfrom browser_recording import BrowserSourceRecorder\n_sipi_browser_record = BrowserSourceRecorder(_sipi_source_manifest)\nimport sipi, numpy, scipy`);
  verifiedAssets.clear(); checked.clear();
  const identity = {sipi: pyodide.runPython('sipi.__version__'), engine_commit: manifest.engine_commit ?? null,
    shared_commit: manifest.shared_commit ?? null, pyodide: manifest.pyodide, manifest_sha256: manifestSha256};
  return {pyodide, manifest, identity, initialization_ms: performance.now() - started};
}

self.onmessage = async event => {
  const {id, input, type, progress, manifest_sha256: expected} = event.data;
  if (running) { self.postMessage({id, status: 'error', message: 'A calculation is already running.'}); return; }
  if (type !== undefined && type !== 'hello') { self.postMessage({id, status: 'error', message: 'Unknown Worker message type.'}); return; }
  if (expected !== undefined && !/^[0-9a-f]{64}$/.test(expected)) { self.postMessage({id, status: 'error', message: 'Expected manifest SHA-256 must be 64 lowercase hex digits.'}); return; }
  running = true;
  report = progress === true ? detail => self.postMessage({id, type: 'progress', ...detail}) : () => {};
  try {
    runtime ??= initialize(expected);
    const {pyodide, manifest, identity, initialization_ms} = await runtime;
    if (expected !== undefined && identity.manifest_sha256 !== expected)
      throw new Error('Browser manifest does not match the expected SHA-256.');
    if (type === 'hello') {
      self.postMessage({id, status: 'complete', result: {...identity, initialization_ms,
        wasm_heap_bytes: pyodide._module?.HEAPU8?.buffer.byteLength ?? null}});
      return;
    }
    report({stage: 'calculating'});
    const started = performance.now();
    pyodide.globals.set('_sipi_request_json', JSON.stringify(input));
    pyodide.globals.set('_sipi_mesh_event', json => report(JSON.parse(json)));
    const text = await pyodide.runPythonAsync(`
try:
    _sipi_result = {'status': 'complete', 'result': execute_interactive(json.loads(_sipi_request_json), lambda event: _sipi_mesh_event(json.dumps(event)), record_provider=_sipi_browser_record, max_points=300000)}
except MemoryError:
    _sipi_result = {'status': 'error', 'message': 'The browser ran out of memory during calculation.', 'type': 'MemoryError'}
except Exception as exc:
    _sipi_result = {'status': 'error', 'message': str(exc), 'type': type(exc).__name__}
    if isinstance(exc, sipi.GoalSeekError):
        _sipi_result['history'] = [vars(row) for row in exc.history]
json.dumps(_sipi_result, allow_nan=False)
`);
    const result = JSON.parse(text);
    const calculation_ms = performance.now() - started;
    const heap_bytes = pyodide._module?.HEAPU8?.buffer.byteLength ?? null;
    if (result.status === 'complete') result.result.runtime = {pyodide: manifest.pyodide,
      initialization_ms, calculation_ms, wasm_heap_bytes: heap_bytes,
      engine_commit: manifest.engine_commit, manifest_sha256: identity.manifest_sha256};
    // The page uses these to decide whether to end this Worker and free its heap.
    self.postMessage({id, ...result, calculation_ms, heap_bytes});
  } catch (error) {
    runtime = null;
    self.postMessage({id, status: 'error', message: error.message, fatal: true});
  } finally { running = false; report = () => {}; }
};
