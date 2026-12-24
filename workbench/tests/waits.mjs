// Diagnostics for the browser drivers: when SIPI_DRIVER_WAITS names a file (the drivers runner
// sets it for each run), every until(...) wait of a driver appends one JSON line to it when it
// starts and one when it ends: the label, the time in seconds since the driver started, the
// wait's limit and, at the end, how long it took and whether it ended with a value or not (timed
// out or an error). A wait still going when the runner stops the driver has only its start line.
// A record only: it changes no wait, limit or verdict.
import {appendFileSync} from 'node:fs';

function note(entry) {
  const file = process.env.SIPI_DRIVER_WAITS;
  if (!file) return;
  try { appendFileSync(file, JSON.stringify(entry) + '\n', 'utf8'); } catch {}
}

export async function timedWait(label, timeout, wait) {
  const started = performance.now(), limit = typeof timeout === 'number' ? timeout / 1000 : null;
  note({label: String(label), event: 'start', at_s: Math.round(started) / 1000, timeout_s: limit});
  let ok = false;
  try {
    const value = await wait();
    ok = true;
    return value;
  } finally {
    const ended = performance.now();
    note({label: String(label), event: ok ? 'value' : 'no value', at_s: Math.round(ended) / 1000,
      seconds: Math.round(ended - started) / 1000, timeout_s: limit});
  }
}
