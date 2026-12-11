// Chrome DevTools Protocol client shared by the browser checks (no automation package).
//
//   const cdp = await connect(url, {onEvent, timeout, evaluateTimeout});
//   await cdp.call(method, params, sessionId, ms);      // one CDP command
//   await cdp.evaluate('document.title');               // a fixed expression, by value
//   await cdp.callFunction(function (id) { return document.getElementById(id).value; }, id);
//   await cdp.query('#status', el => el.textContent);   // read(element) of a selector
//
// callFunction runs a fixed function in the page with Runtime.callFunctionOn and passes
// the values as call arguments, so a value never becomes page code. evaluate takes code
// only; drivers.test.mjs refuses an evaluate argument built from values.
//
// onEvent(data, cdp) receives every message that is not a reply. `timeout` is null (no
// limit), a number of milliseconds, or a function of the method name; evaluate and the
// callFunctionOn step of callFunction use `evaluateTimeout`, by default the limit of
// Runtime.evaluate. A command that runs out of time is rejected with 'CDP timeout METHOD'.
//
// callFunction and query take two commands: one that names the page's global object, one
// that calls on it. A navigation between them (an entry page that forwards, a reload)
// destroys that object's context and Chrome answers 'Cannot find context with specified
// id'. Both commands are then sent again in the new context, as a single Runtime.evaluate
// would have run there; any other error is passed on.

export async function connect(url, {onEvent = () => {}, timeout = null, evaluateTimeout} = {}) {
  const ws = new WebSocket(url); const pending = new Map(); let id = 0;
  const limit = method => typeof timeout === 'function' ? timeout(method) : timeout;
  const evaluateLimit = evaluateTimeout === undefined ? limit('Runtime.evaluate') : evaluateTimeout;
  await new Promise((ok, fail) => { ws.addEventListener('open', ok, {once: true}); ws.addEventListener('error', fail, {once: true}); });
  const contextGone = error => String(error?.message).includes('Cannot find context with specified id');
  const inCurrentContext = async run => {
    for (let attempt = 1; ; attempt++) {
      try { return await run(); } catch (error) { if (!contextGone(error) || attempt === 5) throw error; }
    }
  };
  const cdp = {
    ws,  // the socket, for the drivers' own close() at the end
    // Sends a command without waiting for its reply (dialog answers sent from an event).
    send(method, params = {}) { ws.send(JSON.stringify({id: ++id, method, params})); },
    call(method, params = {}, sessionId, ms = limit(method)) {
      const n = ++id;
      return new Promise((resolve, reject) => {
        const timer = ms == null ? null : setTimeout(() => { pending.delete(n); reject(new Error('CDP timeout ' + method)); }, ms);
        pending.set(n, {resolve, reject, timer});
        ws.send(JSON.stringify({id: n, method, params, ...(sessionId ? {sessionId} : {})}));
      });
    },
    async evaluate(expression, ms = evaluateLimit) {
      const r = await cdp.call('Runtime.evaluate', {expression, awaitPromise: true, returnByValue: true}, undefined, ms);
      if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
      return r.result.value;
    },
    async callFunction(declaration, ...args) {
      // Fixed function source; values travel as CDP call arguments and never become code.
      const r = await inCurrentContext(async () => {
        const global = await cdp.call('Runtime.evaluate', {expression: 'globalThis'});
        return cdp.call('Runtime.callFunctionOn', {functionDeclaration: String(declaration), objectId: global.result.objectId,
          arguments: args.map(value => ({value})), awaitPromise: true, returnByValue: true}, undefined, evaluateLimit);
      });
      if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
      return r.result.value;
    },
    async query(selector, read = el => el) {
      // read(element) for document.querySelector(selector); the element travels as an object
      // reference (null when nothing matches), so neither the selector nor read is spliced.
      const r = await inCurrentContext(async () => {
        const global = await cdp.call('Runtime.evaluate', {expression: 'globalThis'});
        const found = await cdp.call('Runtime.callFunctionOn', {functionDeclaration: String(function (selector) { return document.querySelector(selector); }),
          objectId: global.result.objectId, arguments: [{value: selector}]}, undefined, evaluateLimit);
        if (found.exceptionDetails) throw new Error(JSON.stringify(found.exceptionDetails));
        const element = found.result.objectId ? {objectId: found.result.objectId} : {value: null};
        return cdp.call('Runtime.callFunctionOn', {functionDeclaration: String(read), objectId: global.result.objectId,
          arguments: [element], awaitPromise: true, returnByValue: true}, undefined, evaluateLimit);
      });
      if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
      return r.result.value;
    },
  };
  ws.addEventListener('message', event => {
    const data = JSON.parse(event.data);
    if (data.id) {
      const p = pending.get(data.id);
      if (p) { clearTimeout(p.timer); pending.delete(data.id); data.error ? p.reject(new Error(JSON.stringify(data.error))) : p.resolve(data.result); }
      return;
    }
    onEvent(data, cdp);
  });
  return cdp;
}

// Page events of the single-page checks: uncaught exceptions, requests that leave the
// local server, and (when asked) JavaScript dialogs, recorded and accepted.
export function pageEvents({errors, remote = null, dialogs = null, acceptDialogs = false}) {
  return (data, cdp) => {
    if (data.method === 'Runtime.exceptionThrown') errors.push(data.params.exceptionDetails);
    else if (acceptDialogs && data.method === 'Page.javascriptDialogOpening') { dialogs?.push(data.params.message); cdp.send('Page.handleJavaScriptDialog', {accept: true}); }
    else if (remote && data.method === 'Network.requestWillBeSent' && /^https?:/.test(data.params.request.url) && !data.params.request.url.startsWith('http://127.0.0.1:')) remote.push(data.params.request.url);
  };
}

// Events of the form checks, which also follow the engine Worker: each attached worker is
// recorded, given the URLs in cdp.blockedWorkerURLs to block, and released; remote and
// '/api/' requests are recorded. A failed '/api/' request is also written to stderr with
// Chrome's network error (a page only sees "Failed to fetch"); this is a record, not a check.
export function workerEvents({errors, workerTargets, remoteRequests, apiRequests}) {
  const api = new Map();
  return (data, cdp) => {
    if (data.method === 'Network.loadingFailed' && api.has(data.params.requestId)) {
      const {errorText, canceled, blockedReason} = data.params;
      console.error(`Network.loadingFailed ${api.get(data.params.requestId)}: ${errorText}${canceled ? ' (canceled)' : ''}${blockedReason ? ' blocked ' + blockedReason : ''}`);
    }
    if (data.method === 'Target.attachedToTarget') {
      const {sessionId, targetInfo} = data.params;
      if (targetInfo.type === 'worker') workerTargets.push(targetInfo.url);
      (async () => {
        await cdp.call('Network.enable', {}, sessionId);
        if (cdp.blockedWorkerURLs?.length) await cdp.call('Network.setBlockedURLs', {urls: cdp.blockedWorkerURLs}, sessionId);
        await cdp.call('Runtime.enable', {}, sessionId);
        await cdp.call('Runtime.runIfWaitingForDebugger', {}, sessionId);
      })().catch(error => errors.push({workerAttach: error.message}));
    } else if (data.method === 'Runtime.exceptionThrown') errors.push(data.params.exceptionDetails);
    else if (data.method === 'Network.requestWillBeSent') {
      const url = data.params.request.url;
      if (/^https?:/.test(url) && !url.startsWith('http://127.0.0.1:')) remoteRequests.push(url);
      if (url.includes('/api/')) { apiRequests.push({url, method: data.params.request.method}); api.set(data.params.requestId, data.params.request.method + ' ' + url.replace(/#.*/, '')); }
    }
  };
}
