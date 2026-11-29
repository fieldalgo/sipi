// Options: manifestSha256 pins runtime-manifest.json (default: the page's
// <meta name="sipi-runtime-manifest" content="…">, if any); onProgress receives
// engine-loading and calculation stages for every request.
function pinnedManifest() {
  const value = globalThis.document?.querySelector?.('meta[name="sipi-runtime-manifest"]')?.content;
  return value || undefined;
}
export class BrowserTransport {
  constructor({manifestSha256 = pinnedManifest(), onProgress = null} = {}) {
    if (manifestSha256 !== undefined && !/^[0-9a-f]{64}$/.test(manifestSha256)) throw new Error('Expected manifest SHA-256 must be 64 lowercase hex digits.');
    this.worker = null; this.sequence = 0; this.pending = new Map();
    this.manifestSha256 = manifestSha256; this.onProgress = onProgress; this.identity = null;
  }
  post(message, onProgress) {
    if (!this.worker) {
      this.worker = new Worker(new URL('./worker.js', import.meta.url));
      this.worker.onmessage = event => {
        const message = event.data;
        const pending = this.pending.get(message.id);
        if (!pending) return;
        if (message.type === 'progress') { pending.onProgress?.(message); return; }
        clearTimeout(pending.timer); this.pending.delete(message.id);
        if (message.status === 'complete') pending.resolve(message.result);
        else {
          const error = new Error(message.message); error.history = message.history; pending.reject(error);
          if (message.fatal) this.reset(error);
        }
      };
      this.worker.onerror = event => this.reset(new Error(event.message || 'Browser calculation engine failed to load.'));
    }
    const id = ++this.sequence;
    const progress = onProgress ?? this.onProgress;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => this.reset(new Error('Calculation exceeded the five-minute limit.')), 300000);
      this.pending.set(id, {resolve, reject, timer, onProgress: progress});
      this.worker.postMessage({id, ...message, ...(progress ? {progress: true} : {}),
        ...(this.manifestSha256 ? {manifest_sha256: this.manifestSha256} : {})});
    });
  }
  async run(input, {onProgress} = {}) { return this.post({input}, onProgress); }
  // Loads the engine without calculating; returns its versions, commits and manifest hash.
  async info({onProgress} = {}) {
    this.identity = await this.post({type: 'hello'}, onProgress);
    return this.identity;
  }
  reset(error) {
    this.worker?.terminate(); this.worker = null; this.identity = null;
    for (const pending of this.pending.values()) { clearTimeout(pending.timer); pending.reject(error); }
    this.pending.clear();
  }
  async cancel() { this.reset(new DOMException('Calculation cancelled.', 'AbortError')); }
  async close() { this.reset(new DOMException('Workspace closed.', 'AbortError')); }
}
