// Runs every real-browser driver listed in workbench/tests/browser-drivers.json, one after
// another, and records each run; a report, not a gate on its own (the caller decides).
//   node workbench/tests/run-browser-drivers.mjs --staged DIR --site DIR --out DIR
//        [--shard I/N] [--only ID,ID...] [--report FILE]
// Environment: CHROME (the browser to drive; required), SIPI_PYTHON (a Python with the built
// SIPI wheel installed; it also serves the staged app and runs the case fixtures) and
// SIPI_CONSOLE (that installation's `sipi` command). Each run gets a fresh output directory
// under --out, its own time limit from the list, and the whole process tree is stopped when
// the limit passes. The report (default OUT/report.json) is rewritten after every run with the
// status (passed, failed or timed out), exit code, duration and the tail of the output; the
// exit code is 1 when any run did not pass, and 2, before any run, when the selection names no
// run (an unknown --only id or a bad --shard). The report also records, once, the start-up times of
// Chrome, Python and the static server that the drivers start, and after every run the TCP
// sockets and browser, Python and Node processes left on the machine (and the same at the moment
// a driver reports a failed network request). Diagnostics, records only: each run's until(...)
// waits (waits.mjs: a line at the start and the end of each, with label, time, limit, duration
// and how it ended; past 1000 lines the first and last 500) and, when a run does not pass, the
// failure.json files its driver wrote to its output directory (page status, errors, server log;
// each up to 20000 characters). Run from the repository root.
import {spawn, spawnSync} from 'node:child_process';
import {cp, mkdir, mkdtemp, readFile, readdir, rm, writeFile, appendFile} from 'node:fs/promises';
import {tmpdir, release} from 'node:os';
import {delimiter, join, resolve} from 'node:path';
import {staticServer} from './static-server.mjs';

const root = resolve(import.meta.dirname, '..', '..');
const option = (name, fallback = null) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : fallback; };
const staged = option('staged') && resolve(option('staged'));
const site = option('site') && resolve(option('site'));
const out = resolve(option('out', '.validation/browser-drivers'));
const reportPath = resolve(option('report', join(out, 'report.json')));
const [shardIndex, shardCount] = (option('shard', '0/1')).split('/').map(Number);
const only = option('only')?.split(',');
const tailBytes = 6000, waitsKept = 500, failureChars = 20000;
// The waits a driver recorded (waits.mjs), oldest first; past 2 × waitsKept lines, the first and
// the last waitsKept with the number left out between them.
async function driverWaits(file) {
  let text = '';
  try { text = await readFile(file, 'utf8'); } catch { return []; }
  const lines = text.split('\n').filter(Boolean);
  const read = line => { try { return JSON.parse(line); } catch { return {unreadable: line.slice(0, 200)}; } };
  if (lines.length <= 2 * waitsKept) return lines.map(read);
  return [...lines.slice(0, waitsKept).map(read), {left_out: lines.length - 2 * waitsKept}, ...lines.slice(-waitsKept).map(read)];
}
// The failure.json files under a run's output directory, as JSON, or as text cut to failureChars.
async function driverFailures(dir) {
  let names = [];
  try { names = (await readdir(dir, {recursive: true})).filter(name => name.split(/[\\/]/).at(-1) === 'failure.json').sort(); } catch { return []; }
  const found = [];
  for (const name of names) {
    let text = '';
    try { text = await readFile(join(dir, name), 'utf8'); } catch { continue; }
    if (text.length > failureChars) { found.push({file: name, truncated: true, text: text.slice(0, failureChars)}); continue; }
    try { found.push({file: name, content: JSON.parse(text)}); } catch { found.push({file: name, text}); }
  }
  return found;
}
for (const [name, value] of [['--staged', staged], ['CHROME', process.env.CHROME], ['SIPI_PYTHON', process.env.SIPI_PYTHON], ['SIPI_CONSOLE', process.env.SIPI_CONSOLE]])
  if (!value) { console.error(`${name} is required (see the header of this file)`); process.exit(2); }

const manifest = JSON.parse(await readFile(join(root, 'workbench/tests/browser-drivers.json'), 'utf8'));
// A selection that names no run would pass with no report, so it is refused: an --only id that
// is not in the list, a shard that is not I/N with 0 <= I < N, or nothing selected.
const unknown = only?.filter(id => !manifest.runs.some(run => run.id === id)) ?? [];
if (unknown.length) { console.error(`--only names runs not in browser-drivers.json: ${unknown.join(', ')}`); process.exit(2); }
if (!only && !(Number.isInteger(shardIndex) && Number.isInteger(shardCount) && shardIndex >= 0 && shardIndex < shardCount)) {
  console.error(`--shard must be I/N with 0 <= I < N, not ${option('shard')}`); process.exit(2);
}
const runs = manifest.runs.filter((run, index) => (only ? only.includes(run.id) : index % shardCount === shardIndex));
if (!runs.length) { console.error('No run selected.'); process.exit(2); }
await mkdir(out, {recursive: true});

// The browser version, from the DevTools endpoint (`chrome --version` prints nothing on Windows),
// and the seconds from launch until that endpoint answered.
const seconds = since => Math.round((performance.now() - since) / 10) / 100;
async function browserVersion() {
  const profile = await mkdtemp(join(tmpdir(), 'sipi-drivers-version-'));
  const started = performance.now();
  const child = spawn(process.env.CHROME, ['--headless=new', '--no-sandbox', '--disable-gpu', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: 'ignore'});
  try {
    for (let i = 0; i < 1200; i++) {
      try {
        const port = (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0];
        const browser = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).Browser;
        return {browser, launch_s: seconds(started)};
      } catch { await new Promise(r => setTimeout(r, 100)); }
    }
    return {browser: null, launch_s: null};
  } finally { stopTree(child); await new Promise(r => setTimeout(r, 500)); await rm(profile, {recursive: true, force: true, maxRetries: 5}); }
}
function stopTree(child) {
  if (child.exitCode !== null || child.signalCode !== null) return;
  if (process.platform === 'win32') spawnSync('taskkill', ['/pid', String(child.pid), '/T', '/F'], {stdio: 'ignore'});
  else { try { process.kill(-child.pid, 'SIGKILL'); } catch { child.kill('SIGKILL'); } }
}

// Start-up times of what every driver starts, measured once before the runs (a record, not a
// check): the Python start, the reverse lookup of 127.0.0.1 that http.server's bind makes
// (HTTPServer.server_bind calls socket.getfqdn), and `python -m http.server` from launch until
// it prints its address, and the same for the drivers' own static server (static_server.py, no
// reverse lookup). Each is capped at 180 s.
function pythonSeconds(code) {
  const done = spawnSync(process.env.SIPI_PYTHON, ['-c', code], {encoding: 'utf8', timeout: 180000});
  return done.status === 0 ? Number(done.stdout.trim()) : null;
}
async function serverLaunch(server) {
  const started = performance.now();
  const child = spawn(process.env.SIPI_PYTHON, ['-u', ...server, '0', '--bind', '127.0.0.1', '--directory', staged], {detached: process.platform !== 'win32', stdio: ['ignore', 'pipe', 'pipe']});
  let log = ''; child.stdout.on('data', d => log += d); child.stderr.on('data', d => log += d);
  try {
    while (performance.now() - started < 180000) {
      if (/http:\/\/127\.0\.0\.1:\d+\//.test(log)) return seconds(started);
      if (child.exitCode !== null) return null;
      await new Promise(r => setTimeout(r, 50));
    }
    return null;
  } finally { stopTree(child); }
}
async function startupProbes() {
  const started = performance.now(); spawnSync(process.env.SIPI_PYTHON, ['-c', 'pass'], {timeout: 180000});
  return {python_start_s: seconds(started),
    getfqdn_127_0_0_1_s: pythonSeconds("import socket,time;t=time.perf_counter();socket.getfqdn('127.0.0.1');print(round(time.perf_counter()-t,2))"),
    http_server_launch_s: await serverLaunch(['-m', 'http.server']), static_server_launch_s: await serverLaunch([staticServer])};
}

// What is left on the machine after each run (a record, not a check): TCP sockets by state and
// running Chrome, Python and Node processes. Drivers start a fresh browser and server each time,
// so sockets or processes that pile up from run to run show here. Windows reports a failed
// connection as net::ERR_NO_BUFFER_SPACE (WSAENOBUFS) when it runs out of socket resources.
// A field is null when its tool is missing.
const tcpStates = {'01': 'ESTABLISHED', '02': 'SYN_SENT', '03': 'SYN_RECV', '04': 'FIN_WAIT1', '05': 'FIN_WAIT2', '06': 'TIME_WAIT', '07': 'CLOSE', '08': 'CLOSE_WAIT', '09': 'LAST_ACK', '0A': 'LISTEN', '0B': 'CLOSING'};
function count(values) { const counts = {}; for (const value of values) counts[value] = (counts[value] ?? 0) + 1; return counts; }
async function tcpSockets() {
  if (process.platform === 'linux') {
    const states = []; let read = false;
    for (const file of ['/proc/net/tcp', '/proc/net/tcp6']) {
      try { for (const line of (await readFile(file, 'utf8')).split('\n').slice(1)) { const state = line.trim().split(/\s+/)[3]; if (state) states.push(tcpStates[state] ?? state); } read = true; }
      catch { /* not on this kernel */ }
    }
    return read ? count(states) : null;
  }
  const done = spawnSync('netstat', ['-an', '-p', 'tcp'], {encoding: 'utf8', timeout: 30000, windowsHide: true});
  if (done.status !== 0) return null;
  return count(done.stdout.split('\n').map(line => line.trim().split(/\s+/)).filter(parts => /^tcp/i.test(parts[0])).map(parts => parts.at(-1).toUpperCase()));
}
function processes() {
  const done = process.platform === 'win32'
    ? spawnSync('tasklist', ['/fo', 'csv', '/nh'], {encoding: 'utf8', timeout: 30000, windowsHide: true})
    : spawnSync('ps', ['-A', '-o', 'comm='], {encoding: 'utf8', timeout: 30000});
  if (done.status !== 0) return null;
  const names = done.stdout.split('\n').map(line => (process.platform === 'win32' ? line.split('","')[0].replace(/^"/, '') : line.trim().split('/').at(-1)).toLowerCase());
  return Object.fromEntries(['chrome', 'python', 'node', 'sipi'].map(name => [name, names.filter(n => n.includes(name)).length]));
}
const leftover = async () => ({tcp: await tcpSockets(), processes: processes()});

// Preparation, only for what the selected runs use.
const places = {staged, site};
const uses = key => runs.some(run => JSON.stringify(run).includes('{' + key + '}'));
const pythonPath = [join(root, 'src'), join(root, 'workbench', 'desktop')].join(delimiter);
for (const [key, script] of Object.entries(manifest.generators)) {
  if (!uses(key)) continue;
  places[key] = join(out, key);
  const made = spawnSync(process.env.SIPI_PYTHON, [script, places[key]], {cwd: root, encoding: 'utf8', env: {...process.env, PYTHONPATH: pythonPath}});
  if (made.status !== 0) { console.error(`${script} failed:\n${made.stdout}${made.stderr}`); process.exit(2); }
}
if (uses('web_corrupt')) {
  // A separate copy of the stage with one helper whose bytes no longer match the manifest.
  places.web_corrupt = join(out, 'web_corrupt');
  await rm(places.web_corrupt, {recursive: true, force: true});
  await cp(staged, places.web_corrupt, {recursive: true});
  await appendFile(join(places.web_corrupt, 'recording.py'), '\n# altered for the integrity check\n');
}
if (uses('site') && !site) { console.error('--site is required for the selected runs'); process.exit(2); }

const report = {
  tool: 'workbench/tests/run-browser-drivers.mjs', started: new Date().toISOString(), shard: `${shardIndex}/${shardCount}`,
  environment: {platform: process.platform, release: release(), arch: process.arch, node: process.version,
    runner_os: process.env.RUNNER_OS ?? null, image: process.env.ImageOS ? `${process.env.ImageOS} ${process.env.ImageVersion ?? ''}`.trim() : null,
    ...await (async () => { const {browser, launch_s} = await browserVersion(); return {browser, chrome_launch_s: launch_s}; })(),
    chrome: process.env.CHROME, sipi_python: process.env.SIPI_PYTHON, startup: await startupProbes(),
    dynamic_tcp_ports: process.platform === 'win32' ? spawnSync('netsh', ['int', 'ipv4', 'show', 'dynamicport', 'tcp'], {encoding: 'utf8', timeout: 30000, windowsHide: true}).stdout?.trim().replace(/\s+/g, ' ') || null : null,
    before_runs: await leftover(),
    commit: spawnSync('git', ['rev-parse', 'HEAD'], {cwd: root, encoding: 'utf8'}).stdout?.trim() || null},
  runs: [],
};
const fill = text => text.replace(/\{(\w+)\}/g, (whole, key) => key === 'out' ? whole : (places[key] ?? whole));
for (const run of runs) {
  const dir = join(out, 'runs', run.id.replace(/[^\w.-]+/g, '_'));
  await rm(dir, {recursive: true, force: true}); await mkdir(dir, {recursive: true});
  const args = run.args.map(arg => fill(arg).replace('{out}', dir));
  const waitsFile = join(dir, 'waits.jsonl');
  const env = {...process.env, ...Object.fromEntries(Object.entries(run.env ?? {}).map(([k, v]) => [k, fill(v)])), SIPI_DRIVER_WAITS: waitsFile};
  const start = Date.now(); let output = '', timedOut = false;
  const child = spawn(process.execPath, [run.driver, ...args], {cwd: root, env, detached: process.platform !== 'win32', stdio: ['ignore', 'pipe', 'pipe']});
  // When a driver reports a failed network request (cdp.mjs workerEvents writes
  // "Network.loadingFailed ..."), record sockets and processes at once, while the driver and its
  // browser and server are still running. Only the first such line in a run; a record, not a check.
  let atNetworkFailure = null;
  const keep = data => {
    output = (output + data).slice(-tailBytes);
    if (!atNetworkFailure && String(data).includes('Network.loadingFailed')) atNetworkFailure = leftover();
  };
  child.stdout.on('data', keep); child.stderr.on('data', keep);
  const timer = setTimeout(() => { timedOut = true; stopTree(child); }, run.timeout_s * 1000);
  const [code, signal] = await new Promise(r => child.on('close', (c, s) => r([c, s])));
  clearTimeout(timer);
  const status = timedOut ? 'timed out' : code === 0 ? 'passed' : 'failed';
  report.runs.push({id: run.id, driver: run.driver, args: run.args, env: run.env ?? {}, status, exit_code: code, signal, seconds: Math.round((Date.now() - start) / 100) / 10, left: await leftover(), at_network_failure: await atNetworkFailure, waits: await driverWaits(waitsFile), failures: status === 'passed' ? [] : await driverFailures(dir), output_tail: output});
  console.log(`${status.padEnd(9)} ${String(report.runs.at(-1).seconds).padStart(7)} s  ${run.id}`);
  report.finished = new Date().toISOString();
  report.summary = Object.fromEntries(['passed', 'failed', 'timed out'].map(s => [s, report.runs.filter(r => r.status === s).length]));
  await writeFile(reportPath, JSON.stringify(report, null, 2) + '\n');
}
console.log(JSON.stringify({report: reportPath, ...report.summary}));
process.exit(report.runs.every(r => r.status === 'passed') ? 0 : 1);
