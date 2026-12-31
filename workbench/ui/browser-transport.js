// WebAssembly memory grows but never shrinks while its Worker lives. After a
// long calculation, or once the heap passes a limit, the idle Worker is ended
// so the browser can return that memory; the next run loads a fresh engine.
export const RELEASE_AFTER_MS = 20000;
export const RELEASE_HEAP_BYTES = 512 * 1024 * 1024;

// The time limit of one calculation (user decision, 2026-12-01): fifteen minutes for width
// searches, parameter studies and yield, live or saved, and five minutes for everything else.
// The desktop server applies the same rule (desktop/main.py limit_seconds, kept equal by
// tests/test_cost_table.py).
export const LIMIT_SECONDS = 300, LONG_LIMIT_SECONDS = 900;
const LONG_ACTIONS = new Set(['design', 'study']), SAVED_ACTIONS = new Set(['saved-analyze', 'saved-receipt', 'saved-record']);
const LONG_SCHEMA = /^sipi\.[a-z0-9-]*(?:design|study|yield)\/\d+$/;
export function limitSeconds(request) {
  if (LONG_ACTIONS.has(request?.action)) return LONG_LIMIT_SECONDS;
  if (SAVED_ACTIONS.has(request?.action) && typeof request.text === 'string') {
    try { if (LONG_SCHEMA.test(JSON.parse(request.text)?.schema)) return LONG_LIMIT_SECONDS; } catch { /* the engine reports invalid text */ }
  }
  return LIMIT_SECONDS;
}
export const limitMessage = seconds => `Calculation exceeded the ${seconds === LONG_LIMIT_SECONDS ? 'fifteen' : 'five'}-minute limit.`;

// Further options: manifestSha256 pins runtime-manifest.json (default: the page's
// <meta name="sipi-runtime-manifest" content="…">, if any); onProgress receives
// engine-loading and calculation stages for every request.
function pinnedManifest() {
  const value = globalThis.document?.querySelector?.('meta[name="sipi-runtime-manifest"]')?.content;
  return value || undefined;
}
// A static build serves the engine from its own versioned directory (<meta name="sipi-engine-base">).
function pageEngineBase() {
  const value = globalThis.document?.querySelector?.('meta[name="sipi-engine-base"]')?.content;
  return value ? new URL(value, globalThis.document.baseURI).href : undefined;
}
// The browser app cannot load native libraries: it offers no IBIS-AMI runs (ami.js shows why).
export const AMI_WEB_REASON = 'AMI models run only in sipi gui from a regular Python installation, started with --allow-native-code; this browser app cannot load native libraries.';
export class BrowserTransport {
  constructor({releaseAfterMs = RELEASE_AFTER_MS, releaseHeapBytes = RELEASE_HEAP_BYTES,
               manifestSha256 = pinnedManifest(), onProgress = null, engineBase = pageEngineBase()} = {}) {
    if (manifestSha256 !== undefined && !/^[0-9a-f]{64}$/.test(manifestSha256)) throw new Error('Expected manifest SHA-256 must be 64 lowercase hex digits.');
    this.worker = null; this.sequence = 0; this.pending = new Map();
    this.loaded = false; this.released = null;
    this.releaseAfterMs = releaseAfterMs; this.releaseHeapBytes = releaseHeapBytes;
    this.manifestSha256 = manifestSha256; this.onProgress = onProgress; this.identity = null; this.engineBase = engineBase;
  }
  // True when the next run reuses an engine that has already loaded.
  get engineLoaded() { return this.worker !== null && this.loaded; }
  // No AMI runs here: GET /api/ami answers disabled with the reason; nothing else is sent.
  async ami(path) {
    if (path === '/api/ami') return {enabled: false, reason: AMI_WEB_REASON};
    throw new Error(AMI_WEB_REASON);
  }
  post(message, onProgress, seconds = LIMIT_SECONDS) {
    if (!this.worker) {
      const script = new URL('./worker.js', import.meta.url);
      if (this.engineBase) script.searchParams.set('engine', this.engineBase);
      const worker = this.worker = new Worker(script);
      this.loaded = false; this.released = null;
      worker.onmessage = event => {
        if (worker !== this.worker) return;
        const message = event.data;
        const pending = this.pending.get(message.id);
        if (!pending) return;
        // Progress precedes the reply; it never settles a request or releases the Worker.
        if (message.type === 'progress') { pending.onProgress?.(message); return; }
        clearTimeout(pending.timer); this.pending.delete(message.id);
        if (!message.fatal) {
          this.loaded = true;
          if (!this.pending.size) this.releaseIfLarge(message);
        }
        if (message.status === 'complete') pending.resolve(message.result);
        else {
          const error = new Error(message.message); error.history = message.history; pending.reject(error);
          if (message.fatal) this.reset(error);
        }
      };
      worker.onerror = event => { if (worker === this.worker) this.reset(new Error(event.message || 'Browser calculation engine failed to load.')); };
    }
    const id = ++this.sequence;
    const progress = onProgress ?? this.onProgress;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => this.reset(new Error(limitMessage(seconds))), seconds * 1000);
      this.pending.set(id, {resolve, reject, timer, onProgress: progress});
      this.worker.postMessage({id, ...message, ...(progress ? {progress: true} : {}),
        ...(this.manifestSha256 ? {manifest_sha256: this.manifestSha256} : {})});
    });
  }
  // `_cost` is a page-side cost hint (ui/cost.js); it never reaches the engine.
  async run(input, {onProgress} = {}) { const {_cost, ...request} = input ?? {}; return this.post({input: request}, onProgress, limitSeconds(request)); }
  // Loads the engine without calculating; returns its versions, commits and manifest hash.
  async info({onProgress} = {}) {
    this.identity = await this.post({type: 'hello'}, onProgress);
    return this.identity;
  }
  releaseIfLarge({calculation_ms: ms, heap_bytes: heap}) {
    const reason = Number.isFinite(heap) && heap >= this.releaseHeapBytes ? 'heap'
      : Number.isFinite(ms) && ms >= this.releaseAfterMs ? 'long calculation' : null;
    if (!reason) return;
    this.worker.terminate(); this.worker = null; this.loaded = false; this.identity = null;
    this.released = {reason, heap_bytes: Number.isFinite(heap) ? heap : null, calculation_ms: Number.isFinite(ms) ? ms : null};
  }
  reset(error) {
    this.worker?.terminate(); this.worker = null; this.loaded = false; this.released = null; this.identity = null;
    for (const pending of this.pending.values()) { clearTimeout(pending.timer); pending.reject(error); }
    this.pending.clear();
  }
  async cancel() { this.reset(new DOMException('Calculation cancelled.', 'AbortError')); }
  async close() { this.reset(new DOMException('Workspace closed.', 'AbortError')); }
}
