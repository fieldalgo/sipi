// Browser workspace of the application shell: several designs of one project,
// kept in this browser (IndexedDB) and exported as an engine `sipi.project/1` file.
// Files are made and checked only by engine actions; nothing here writes engine JSON.

export const WORKSPACE_VERSION = 1;
const uuid = () => globalThis.crypto.randomUUID();

export function emptyWorkspace(state, {title = 'Cross-section designs', label = 'Design 1'} = {}) {
  const id = uuid();
  return {version: WORKSPACE_VERSION, id, title, designs: [{id: uuid(), label, state}], active: null,
    project_text: null, exported: null, modified: Date.now()};
}
export function activeDesign(ws) { return ws.designs.find(d => d.id === ws.active) ?? ws.designs[0]; }

// Designs already in the exported or opened project file. The engine cannot drop a design
// from a project, so these cannot be deleted; their run history stays in the file.
export function savedDesignIds(ws) {
  if (!ws.project_text) return new Set();
  return new Set(JSON.parse(ws.project_text).designs.map(d => d.design_id));
}
export function withDesign(ws, label, state) {
  const id = uuid();
  return {...ws, designs: [...ws.designs, {id, label, state}], active: id, modified: Date.now()};
}
export function withState(ws, id, state) {
  return {...ws, designs: ws.designs.map(d => d.id === id ? {...d, state} : d), modified: Date.now()};
}
export function withLabel(ws, id, label) {
  if (!label.trim()) throw new Error('Enter a design name.');
  return {...ws, designs: ws.designs.map(d => d.id === id ? {...d, label} : d), modified: Date.now()};
}
export function withoutDesign(ws, id) {
  if (ws.designs.length === 1) throw new Error('A project keeps at least one design.');
  if (savedDesignIds(ws).has(id)) throw new Error('This design is in the saved project file and keeps its history there; it cannot be removed.');
  const designs = ws.designs.filter(d => d.id !== id);
  return {...ws, designs, active: ws.active === id ? designs[0].id : ws.active, modified: Date.now()};
}
export function nextLabel(ws) {
  const used = new Set(ws.designs.map(d => d.label));
  for (let n = ws.designs.length + 1; ; n++) if (!used.has(`Design ${n}`)) return `Design ${n}`;
}

// Export: one engine round trip per step, starting from the opened/exported project so that
// existing records and selections are kept. `documentFor(state, label)` returns editable JSON.
export async function exportProject(ws, run, documentFor) {
  let text = ws.project_text;
  let ids = savedDesignIds(ws);
  for (const design of ws.designs) {
    const source = await documentFor(design.state, design.label);
    if (!text) {
      text = (await run({action: 'project-create', text: source, project_id: ws.id, design_id: design.id,
        title: ws.title, label: design.label})).project_text;
    } else {
      if (!ids.has(design.id)) {
        const from = JSON.parse(text).designs[0].design_id;
        text = (await run({action: 'project-duplicate', project_text: text, source_id: from, design_id: design.id, label: design.label})).project_text;
      }
      text = (await run({action: 'project-update', project_text: text, design_id: design.id, text: source, label: design.label})).project_text;
    }
    ids = new Set(JSON.parse(text).designs.map(d => d.design_id));
  }
  return text;
}

// Open: the engine validates the project, then `openDesign(source_text, label)` turns each
// design's input into a form state. If any design cannot be edited here the project is
// refused as a whole; the current workspace is unchanged.
export async function importProject(text, run, openDesign) {
  const project_text = (await run({action: 'project-open', project_text: text})).project_text;
  const project = JSON.parse(project_text);
  const designs = [];
  for (const design of project.designs) {
    const state = await openDesign(design.source_text, design.label).catch(error => {
      throw new Error(`Design “${design.label}” is not an editable cross-section (${error.message}). Open this project in the full workbench.`);
    });
    designs.push({id: design.design_id, label: design.label, state});
  }
  return {version: WORKSPACE_VERSION, id: project.project_id, title: project.title, designs,
    active: designs[0].id, project_text, exported: null, modified: Date.now()};
}

// Storage: one current workspace per browser profile and origin. Falls back to memory
// (and says so) where IndexedDB is unavailable, such as some private windows.
export async function openStore(indexedDB = globalThis.indexedDB) {
  let memory = null;
  const fallback = reason => ({persistent: false, reason,
    async load() { return memory; }, async save(ws) { memory = structuredClone(ws); }, async clear() { memory = null; }});
  if (!indexedDB) return fallback('This browser does not provide storage for this page.');
  let db;
  try {
    db = await new Promise((resolve, reject) => {
      const request = indexedDB.open('sipi-workspace', 1);
      request.onupgradeneeded = () => request.result.createObjectStore('workspaces');
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
      request.onblocked = () => reject(new Error('Storage is blocked by another open SIPI page.'));
    });
  } catch (error) { return fallback(`Browser storage is unavailable: ${error.message}`); }
  const tx = (mode, work) => new Promise((resolve, reject) => {
    const transaction = db.transaction('workspaces', mode), store = transaction.objectStore('workspaces');
    let value; const request = work(store); if (request) request.onsuccess = () => { value = request.result; };
    transaction.oncomplete = () => resolve(value); transaction.onerror = () => reject(transaction.error); transaction.onabort = () => reject(transaction.error);
  });
  return {persistent: true, reason: null,
    async load() {
      const value = await tx('readonly', store => store.get('current'));
      return value?.version === WORKSPACE_VERSION ? value : null;
    },
    async save(ws) { await tx('readwrite', store => store.put(ws, 'current')); },
    async clear() { await tx('readwrite', store => store.delete('current')); }};
}
