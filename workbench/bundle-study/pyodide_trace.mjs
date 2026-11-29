// Run trace_imports.py inside Pyodide under Node (investigation only).
//   node workbench/bundle-study/pyodide_trace.mjs RUNTIME_DIR WHEEL_DIR --out trace.json [--scipy REDUCED.whl] [--quick | --load-only]
// RUNTIME_DIR is a staged runtime/ directory (pyodide.js, lock file and package wheels).
// WHEEL_DIR holds the pure sipi/galerkin/meshine/array-api-compat wheels. The adapter
// (workbench/desktop) is copied from this checkout. Load timings go to stderr.
import {readFile, readdir, writeFile} from 'node:fs/promises';
import {join, resolve, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';

const [runtimeDir, wheelDir, ...rest] = process.argv.slice(2);
const scipyIndex = rest.indexOf('--scipy');
const reducedScipy = scipyIndex >= 0 ? resolve(rest[scipyIndex + 1]) : null;
const quick = rest.includes('--quick');
const loadOnly = rest.includes('--load-only');
const outPath = resolve(rest[rest.indexOf('--out') + 1]);
const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '../..');
const require = createRequire(import.meta.url);
const {loadPyodide} = require(resolve(runtimeDir, 'pyodide.js'));
const t0 = performance.now(), times = {};
const pyodide = await loadPyodide({indexURL: resolve(runtimeDir) + '/'});
times.runtime_ms = performance.now() - t0;
let t = performance.now();
if (reducedScipy) {
  await pyodide.loadPackage(['numpy', 'shapely']);
  times.numpy_shapely_ms = performance.now() - t; t = performance.now();
  await pyodide.loadPackage(reducedScipy);
  times.scipy_ms = performance.now() - t;
} else {
  await pyodide.loadPackage(['numpy', 'shapely']);
  times.numpy_shapely_ms = performance.now() - t; t = performance.now();
  await pyodide.loadPackage(['scipy']);
  times.scipy_ms = performance.now() - t;
}
const target = '/home/pyodide/sipi-env';
pyodide.FS.mkdirTree(target);
for (const name of await readdir(wheelDir)) if (name.endsWith('.whl'))
  pyodide.unpackArchive(new Uint8Array(await readFile(join(wheelDir, name))), 'zip', {extractDir: target});
for (const name of ['engine.py', 'artifacts.py', 'recording.py', 'browser_recording.py'])
  pyodide.FS.writeFile(join(target, name), new Uint8Array(await readFile(join(root, 'workbench/desktop', name))));
pyodide.FS.writeFile('/home/pyodide/trace_imports.py', new Uint8Array(await readFile(join(here, 'trace_imports.py'))));
t = performance.now();
let out = '';
pyodide.setStdout({batched: line => { out += line + '\n'; }});
await pyodide.runPythonAsync(`import sys\nsys.path.insert(0, ${JSON.stringify(target)})\nsys.argv = ['trace'${quick ? ", '--quick'" : ''}${loadOnly ? ", '--load-only'" : ''}]\ntry:\n    exec(open('/home/pyodide/trace_imports.py').read(), {'__name__': '__main__'})\nexcept SystemExit:\n    pass`);
times.trace_ms = performance.now() - t;
const result = JSON.parse(out);
result.load = times;
result.heap_bytes = pyodide._module?.HEAPU8?.buffer.byteLength ?? null;
console.error(JSON.stringify(times));
await writeFile(outPath, JSON.stringify(result, null, 1));
process.exit(0);
