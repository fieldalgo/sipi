// Copyright 2026 Yongha Kim (FieldAlgo)
// SPDX-License-Identifier: Apache-2.0
// Time representative web cases in Pyodide under node, with the same case code
// as the native measurement (tools/web_cost/measure.py run_case).
//
//   npm install pyodide@0.29.5            (the web app's version; in a scratch directory)
//   node tools/web_cost/pyodide_measure.mjs --pyodide <dir>/node_modules/pyodide \
//     --sipi src --galerkin <openphysics>/packages/galerkin/src \
//     --meshine <openphysics>/packages/meshine/src --adapter workbench/desktop/engine.py \
//     --out pyodide.json stripline:analyze coupled_microstrip:lossy microstrip:search ...
//
// Every case runs in a fresh Pyodide instance after numpy, scipy and shapely are
// loaded and sipi is imported (not timed). A search first runs the analyze case in
// the same instance for its target (not timed). Memory is the WebAssembly heap
// size after the case (it only grows), not a resident-set measurement.
import {pathToFileURL} from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const args = process.argv.slice(2);
const option = name => { const i = args.indexOf(name); if (i < 0) return undefined; const v = args[i + 1]; args.splice(i, 2); return v; };
const dir = path.resolve(option('--pyodide'));
const roots = {sipi: option('--sipi'), galerkin: option('--galerkin'), meshine: option('--meshine')};
const adapter = path.resolve(option('--adapter'));
const out = option('--out');
const cases = args.map(text => { const [template, operation] = text.split(':'); return {template, operation}; });
const tool = path.dirname(new URL(import.meta.url).pathname);
const {loadPyodide} = await import(pathToFileURL(path.join(dir, 'pyodide.mjs')).href);

function mount(pyodide, host, target) {
  pyodide.FS.mkdirTree(target);
  pyodide.FS.mount(pyodide.FS.filesystems.NODEFS, {root: path.resolve(host)}, target);
}

async function fresh() {
  const pyodide = await loadPyodide({indexURL: dir + path.sep});
  await pyodide.loadPackage(['numpy', 'scipy', 'shapely', 'micropip'], {messageCallback: () => {}});
  // The web app ships the array-api-compat 1.16.0 wheel itself; here it comes from PyPI.
  await pyodide.runPythonAsync("import micropip\nawait micropip.install('array-api-compat==1.16.0')");
  for (const [name, host] of Object.entries(roots)) mount(pyodide, host, `/mnt/${name}`);
  mount(pyodide, tool, '/mnt/tool');
  // The repository, for tools/catalog_starters.py and the catalog's workbench/ui/catalog.js.
  mount(pyodide, path.resolve(tool, '..', '..'), '/mnt/repo');
  mount(pyodide, path.dirname(adapter), '/mnt/adapter');
  pyodide.runPython(`
import sys
sys.path[:0] = ['/mnt/sipi', '/mnt/galerkin', '/mnt/meshine', '/mnt/tool', '/mnt/repo/tools']
import json, numpy, scipy, sipi, measure
`);
  return pyodide;
}

const records = [];
let version, packages;
try {
for (const {template, operation} of cases) {
  const pyodide = await fresh();
  version = pyodide.version;
  packages = JSON.parse(pyodide.runPython("json.dumps({m.__name__: m.__version__ for m in (numpy, scipy, sipi)})"));
  const adapterPath = `/mnt/adapter/${path.basename(adapter)}`;
  let target = 'None';
  if (operation === 'search') {
    const first = JSON.parse(pyodide.runPython(`json.dumps(measure.run_case(${JSON.stringify(adapterPath)}, ${JSON.stringify(template)}, 'analyze', None))`));
    target = first.impedance_ohm === undefined ? 'None' : String(first.impedance_ohm);
  }
  const record = JSON.parse(pyodide.runPython(
    `json.dumps(measure.run_case(${JSON.stringify(adapterPath)}, ${JSON.stringify(template)}, ${JSON.stringify(operation)}, ${target}))`));
  record.wasm_heap_mib = Math.round(pyodide._module.HEAP8.buffer.byteLength / 1048576);
  delete record.peak_rss_mib; delete record.baseline_rss_mib;
  console.log(JSON.stringify(record));
  records.push(record);
}
} catch (error) {
  // Pyodide errors carry the Python traceback in message; node would print minified source.
  console.error('ERROR:', String(error?.message ?? error).slice(-3000));
  process.exit(1);
}
const result = {schema: 'sipi.web-cost-pyodide/1', environment: {pyodide: version, node: process.version, packages,
  platform: `${process.platform}-${process.arch}`}, records};
if (out) fs.writeFileSync(out, JSON.stringify(result, null, 1) + '\n');
