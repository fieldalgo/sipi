// Calculation session for the application shell: one engine, cost classes,
// constrained-device hand-off and the engine identity seen in results.
// It wraps a BrowserTransport or LocalTransport and keeps their run/cancel/close API.

import {eyeCost} from './eye.js';
import {tdrCost} from './tdr.js';
import {pdnCostClass} from './power.js';
import {requestEstimate, computerEstimate} from './cost.js';

// Target searches and parameter studies solve many cross-sections. An eye analysis is
// heavy when its waveform or statistical grid is large or its channel solves fields.
const HEAVY_ACTIONS = new Set(['design', 'study']);
const HEAVY_SAVED = /^sipi\.[a-z0-9-]*(?:design|study|yield)\/\d+$/;

export function costClass(input) {
  if (!input || typeof input !== 'object') return 'light';
  if (HEAVY_ACTIONS.has(input.action)) return 'heavy';
  // Calculations with a measured cost: heavy when the table (or the mesh model) says so.
  if (requestEstimate(input)?.tier === 'heavy') return 'heavy';
  if (['saved-analyze', 'saved-receipt', 'saved-record', 'eye-run', 'tdr-run', 'pdn-run'].includes(input.action) && typeof input.text === 'string') {
    try {
      const doc = JSON.parse(input.text);
      if (HEAVY_SAVED.test(doc?.schema)) return 'heavy';
      if (/^sipi\.eye\/\d+$/.test(doc?.schema)) return eyeCost(doc);
      if (/^sipi\.tdr\/\d+$/.test(doc?.schema)) return tdrCost(doc);
      if (/^sipi\.pdn\/\d+$/.test(doc?.schema)) return pdnCostClass(doc);
    } catch { /* the engine reports invalid text */ }
  }
  return 'light';
}

// A phone or small touch device, or a browser reporting at most 4 GB of memory.
export function constrainedDevice({deviceMemory, maxTouchPoints = 0, width = Infinity, mobile = false} = {}) {
  return mobile || (Number.isFinite(deviceMemory) && deviceMemory <= 4) || (maxTouchPoints > 0 && width <= 820);
}
export function currentDevice() {
  const n = globalThis.navigator ?? {};
  return {deviceMemory: n.deviceMemory, maxTouchPoints: n.maxTouchPoints ?? 0,
    width: Math.min(globalThis.screen?.width ?? Infinity, globalThis.innerWidth ?? Infinity), mobile: n.userAgentData?.mobile === true};
}

export class HandoffRequired extends Error {
  constructor(input) {
    super('This calculation is limited to a computer on this device. Save it below and run it in the SIPI desktop application or with “sipi run”.');
    this.name = 'HandoffRequired'; this.input = input;
  }
}

// The saved document a computer can run for a refused heavy request.
export function handoffRequest(input) {
  const {_cost, ...request} = input;
  if (request.action === 'design' || request.action === 'study') return {...request, action: request.action + '-document'};
  if (request.action === 'analyze') return {...request, action: 'template-document'};
  if (request.action === 'catalog-analyze') return {...request, action: 'catalog-document'};
  return null; // saved-* requests already carry their document text
}

export class EngineSession {
  constructor(transport, {runtime, constrained = false, onState = () => {}} = {}) {
    this.transport = transport; this.runtime = runtime; this.constrained = constrained; this.onState = onState;
    this.state = {phase: 'idle', identity: null, stage: null, loaded: null, total: null, started: null, last: null, handoff: null};
  }
  update(change) { this.state = {...this.state, ...change}; this.onState(this.state); }
  // The wrapped transport's engine lifecycle (browser: loaded engine, memory released after a long run).
  get engineLoaded() { return this.transport.engineLoaded ?? true; }
  get released() { return this.transport.released ?? null; }
  identityFrom(result) {
    const runtime = result?.runtime ?? null, engine = result?.engine ?? null;
    if (!runtime && !engine) return;
    this.update({identity: {...this.state.identity, ...(engine ? {sipi: engine.sipi, build: engine.build ?? null} : {}),
      ...(runtime ? {engine_commit: runtime.engine_commit, pyodide: runtime.pyodide, manifest_sha256: runtime.manifest_sha256 ?? null,
        wasm_heap_bytes: runtime.wasm_heap_bytes} : {})}});
  }
  progress = message => {
    if (message.stage === 'meshing' || message.stage === 'field-solve') {
      this.update({phase: 'calculating', stage: message.stage, mesh: message,
        peakPoints: Math.max(this.state.peakPoints ?? 0, message.points, message.peakPoints ?? 0)});
    } else {
      this.update({phase: message.stage === 'calculating' ? 'calculating' : 'loading', stage: message.stage,
        loaded: message.loaded ?? null, total: message.total ?? null});
    }
  };
  async run(input) {
    // The expected time from the cost table; the page's `_cost` hint never reaches the engine.
    // The desktop application calculates natively: its status line shows the estimate for
    // this computer; the hand-off (a browser on a constrained device) keeps the browser time.
    const browser = requestEstimate(input);
    const estimate = this.runtime === 'browser' ? browser : computerEstimate(browser);
    // A search in the browser keeps the 300,000-point limit and can run again on the coarser
    // mesh (retry note); the desktop application searches without the limit, so once.
    const expected = this.runtime !== 'browser' && input?.action === 'design' && estimate?.retry ? {...estimate, retry: false} : estimate;
    const {_cost, ...request} = input && typeof input === 'object' ? input : {};
    if (this.constrained && costClass(input) === 'heavy') {
      const error = new HandoffRequired(input); this.update({handoff: input, expected: browser}); throw error;
    }
    const started = Date.now();
    this.update({phase: this.runtime === 'browser' && !this.state.identity?.engine_commit ? 'loading' : 'calculating', stage: null, mesh: null, peakPoints: 0, started, expected, action: input?.action});
    try {
      const result = await this.transport.run(request, {onProgress: this.progress});
      this.identityFrom(result);
      this.update({phase: 'idle', stage: null, last: {ok: true, ms: Date.now() - started, action: input?.action}});
      return result;
    } catch (error) {
      if (error.name === 'AbortError' && this.runtime === 'browser') this.update({identity: null});
      this.update({phase: 'idle', stage: null, last: {ok: false, ms: Date.now() - started, action: input?.action, cancelled: error.name === 'AbortError'}});
      throw error;
    }
  }
  // Builds the saved document for a refused request without the size gate (no field solve).
  async handoffDocument(input) {
    const request = handoffRequest(input);
    if (!request) return {name: {'eye-run': 'sipi-eye.json', 'tdr-run': 'sipi-tdr.json', 'pdn-run': 'sipi-pdn.json'}[input.action] ?? 'sipi-saved-input.json', text: input.text};
    const result = await this.transport.run(request);
    return {name: {design: 'sipi-width-search.json', study: 'sipi-study.json'}[input.action] ?? 'sipi-design.json', text: result.document_text};
  }
  async info() {
    if (!this.transport.info) return this.state.identity;
    this.update({phase: 'loading', stage: null, action: null, mesh: null, peakPoints: 0, started: Date.now()});
    try {
      const identity = await this.transport.info({onProgress: this.progress});
      this.update({identity: {...this.state.identity, ...identity}});
      return identity;
    } finally { this.update({phase: 'idle', stage: null}); }
  }
  async cancel() { return this.transport.cancel(); }
  async close() { return this.transport.close(); }
}
