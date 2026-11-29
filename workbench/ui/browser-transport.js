// WebAssembly memory grows but never shrinks while its Worker lives. After a
// long calculation, or once the heap passes a limit, the idle Worker is ended
// so the browser can return that memory; the next run loads a fresh engine.
export const RELEASE_AFTER_MS = 20000;
export const RELEASE_HEAP_BYTES = 512 * 1024 * 1024;

export class BrowserTransport {
  constructor({releaseAfterMs = RELEASE_AFTER_MS, releaseHeapBytes = RELEASE_HEAP_BYTES} = {}) {
    this.worker = null; this.sequence = 0; this.pending = new Map();
    this.loaded = false; this.released = null;
    this.releaseAfterMs = releaseAfterMs; this.releaseHeapBytes = releaseHeapBytes;
  }
  // True when the next run reuses an engine that has already loaded.
  get engineLoaded() { return this.worker !== null && this.loaded; }
  async run(input) {
    if (!this.worker) {
      const worker = this.worker = new Worker(new URL('./worker.js', import.meta.url));
      this.loaded = false; this.released = null;
      worker.onmessage = event => {
        if (worker !== this.worker) return;
        const message = event.data;
        const pending = this.pending.get(message.id);
        if (!pending) return;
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
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => this.reset(new Error('Calculation exceeded the five-minute limit.')), 300000);
      this.pending.set(id, {resolve, reject, timer});
      this.worker.postMessage({id, input});
    });
  }
  releaseIfLarge({calculation_ms: ms, heap_bytes: heap}) {
    const reason = Number.isFinite(heap) && heap >= this.releaseHeapBytes ? 'heap'
      : Number.isFinite(ms) && ms >= this.releaseAfterMs ? 'long calculation' : null;
    if (!reason) return;
    this.worker.terminate(); this.worker = null; this.loaded = false;
    this.released = {reason, heap_bytes: Number.isFinite(heap) ? heap : null, calculation_ms: Number.isFinite(ms) ? ms : null};
  }
  reset(error) {
    this.worker?.terminate(); this.worker = null; this.loaded = false; this.released = null;
    for (const pending of this.pending.values()) { clearTimeout(pending.timer); pending.reject(error); }
    this.pending.clear();
  }
  async cancel() { this.reset(new DOMException('Calculation cancelled.', 'AbortError')); }
  async close() { this.reset(new DOMException('Workspace closed.', 'AbortError')); }
}
