// Dielectric material documents (sipi.dielectric/1, and /2 and /3 kept as they are) for the
// web forms. A model line's layer materials are edited here; every document is checked and
// written in canonical form by the engine (material-document, material-open, material-names
// of the adapter), and sampled values come from the engine too. This file only maps form
// text to documents and back.

// Editable kinds of sipi.dielectric/1, plus the section's own constant value and a saved
// model kept as it is (sipi.dielectric/2 principal axes, /3 tensor Debye).
export const MATERIAL_KINDS = ['section', 'constant', 'wideband', 'debye', 'table', 'kept'];
export const KIND_LABELS = {section: 'Section value', constant: 'Constant tan δ', wideband: 'Wideband (Djordjevic–Sarkar)',
  debye: 'Debye (multi-term)', table: 'Table (interpolated)', kept: 'Saved model (kept as is)'};
// The fields each kind uses, in display order.
export const KIND_FIELDS = {section: [], constant: ['eps_r', 'tan_delta'], wideband: ['eps_r', 'tan_delta', 'reference_ghz', 'low_hz', 'high_hz'],
  debye: ['eps_inf', 'strengths', 'relaxation_hz'], table: ['table'], kept: []};
export const FIELD_LABELS = {eps_r: 'εr', tan_delta: 'tan δ', reference_ghz: 'At · GHz', low_hz: 'Model from · Hz', high_hz: 'Model to · Hz',
  eps_inf: 'ε∞', strengths: 'Strengths Δε (list)', relaxation_hz: 'Relaxation frequencies · Hz (list)', table: 'Table rows: frequency · Hz, εr, tan δ'};

const g = v => String(Number(Number(v).toPrecision(12)));
const num = (text, what) => {
  const value = Number(String(text).trim());
  if (String(text).trim() === '' || !Number.isFinite(value)) throw new Error(`Enter a number for ${what}.`);
  return value;
};
const list = (text, what) => {
  const parts = String(text).split(/[\s,;]+/).filter(Boolean);
  if (!parts.length) throw new Error(`Enter a number for ${what}.`);
  return parts.map(p => num(p, what));
};

// Values shown with 12 significant digits: where the form still shows an opened value, the
// opened number itself is kept, so an opened file is saved again byte for byte.
const SAME_VALUE = 1e-10;
function reconcile(built, source) {
  if (typeof built === 'number' && typeof source === 'number')
    return Math.abs(built - source) <= SAME_VALUE * Math.max(Math.abs(built), Math.abs(source)) ? source : built;
  if (Array.isArray(built) && Array.isArray(source)) return built.length === source.length ? built.map((v, k) => reconcile(v, source[k])) : built;
  if (built && source && typeof built === 'object' && typeof source === 'object')
    return Object.fromEntries(Object.entries(built).map(([k, v]) => [k, k in source ? reconcile(v, source[k]) : v]));
  return built;
}

// A layer that keeps its section value until another kind is chosen; the other fields start
// from that value, so choosing a kind starts close to the section.
export function defaultMaterialState(name, eps_r = 1, tan_delta = 0) {
  return {name, section: {eps_r, tan_delta}, kind: 'section', eps_r: g(eps_r), tan_delta: g(tan_delta), reference_ghz: '1', low_hz: '1000', high_hz: '1e12',
    eps_inf: g(eps_r), strengths: '', relaxation_hz: '', table: '', source: null};
}

// Form state of a canonical document returned by the engine (the source is kept for reconcile).
export function materialState(doc, base) {
  const s = {...base, source: structuredClone(doc)};
  const p = doc.parameters;
  if (doc.schema !== 'sipi.dielectric/1') return {...s, kind: 'kept'};
  if (doc.kind === 'constant') return {...s, kind: 'constant', eps_r: g(p.eps_r), tan_delta: g(p.tan_delta)};
  if (doc.kind === 'wideband') return {...s, kind: 'wideband', eps_r: g(p.eps_ref), tan_delta: g(p.tan_delta_ref), reference_ghz: g(p.reference_hz / 1e9), low_hz: g(p.low_hz), high_hz: g(p.high_hz)};
  if (doc.kind === 'debye') return {...s, kind: 'debye', eps_inf: g(p.eps_inf), strengths: p.strengths.map(g).join(', '), relaxation_hz: p.relaxation_hz.map(g).join(', ')};
  if (doc.kind === 'table') return {...s, kind: 'table', table: p.frequency.map((f, k) => `${g(f)}, ${g(p.eps_r[k])}, ${g(p.tan_delta[k])}`).join('\n')};
  return {...s, kind: 'kept'};
}

// The material document of a form state; null for the section value.
export function materialDocument(s) {
  if (s.kind === 'section') return null;
  if (s.kind === 'kept') {
    if (!s.source) throw new Error('Open a saved material file first.');
    return structuredClone(s.source);
  }
  const doc = buildMaterial(s);
  return s.source?.schema === doc.schema && s.source?.kind === doc.kind ? reconcile(doc, s.source) : doc;
}
function buildMaterial(s) {
  const one = parameters => ({schema: 'sipi.dielectric/1', kind: s.kind, parameters});
  if (s.kind === 'constant') return one({eps_r: num(s.eps_r, 'εr'), tan_delta: num(s.tan_delta, 'tan δ')});
  if (s.kind === 'wideband') return one({eps_ref: num(s.eps_r, 'εr'), tan_delta_ref: num(s.tan_delta, 'tan δ'), reference_hz: num(s.reference_ghz, 'the reference frequency') * 1e9,
    low_hz: num(s.low_hz, 'the model’s low frequency'), high_hz: num(s.high_hz, 'the model’s high frequency')});
  if (s.kind === 'debye') {
    const strengths = list(s.strengths, 'the Debye strengths'), relaxation_hz = list(s.relaxation_hz, 'the relaxation frequencies');
    if (strengths.length !== relaxation_hz.length) throw new Error('Enter one relaxation frequency for each Debye strength.');
    return one({eps_inf: num(s.eps_inf, 'ε∞'), strengths, relaxation_hz});
  }
  if (s.kind === 'table') {
    const rows = String(s.table).split('\n').map(r => r.trim()).filter(Boolean).map(r => list(r, 'a table row'));
    if (rows.length < 2 || rows.some(r => r.length !== 3)) throw new Error('Enter at least two table rows of frequency, εr and tan δ.');
    return one({frequency: rows.map(r => r[0]), eps_r: rows.map(r => r[1]), tan_delta: rows.map(r => r[2])});
  }
  throw new Error('Choose a material kind.');
}

// The `materials` mapping of a sipi.transmission-line document: only layers that do not keep
// their section value. No materials gives {} exactly as before.
export function lineMaterials(states) {
  const out = {};
  for (const s of states) { const doc = materialDocument(s); if (doc) out[s.name] = doc; }
  return out;
}

// Layer states for the engine's current material names, keeping each name's chosen model.
export function syncMaterials(states, names) {
  const by = new Map(states.map(s => [s.name, s]));
  return names.map(({name, eps_r, tan_delta}) => {
    const old = by.get(name);
    return old ? {...old, section: {eps_r, tan_delta}} : defaultMaterialState(name, eps_r, tan_delta);
  });
}

// Download name of a saved material: letters and digits of any script stay.
export function materialFileName(name) {
  const stem = String(name).normalize('NFC').replace(/[^\p{L}\p{M}\p{N}\p{Pc}.-]+/gu, '_').replace(/^\.+/, '');
  return `${/[\p{L}\p{N}]/u.test(stem) ? stem : 'material'}.sipi-dielectric.json`;
}

// One-line summary of the engine's sampled values at the grid ends.
export function sampleSummary(samples) {
  const p = v => Number(v).toPrecision(4), f = samples.frequency_hz, n = f.length - 1;
  return `εr ${p(samples.eps_real[0])} → ${p(samples.eps_real[n])}, tan δ ${p(samples.tan_delta[0])} → ${p(samples.tan_delta[n])} from ${p(f[0] / 1e9)} to ${p(f[n] / 1e9)} GHz (engine values).`;
}

// The per-layer material list of a model line. names(): the engine's material names of the
// current design; frequencies(): the grid ends to sample; download(name, text) saves a file.
export function mountMaterials(root, {transport, names, frequencies, download}) {
  let states = [], busy = false;
  root.innerHTML = `<p class="hint">Each layer keeps its section value unless a material is chosen. Materials are sipi.dielectric documents: wideband (Djordjevic–Sarkar), multi-term Debye or an interpolated table; a saved principal-axis or tensor model is kept as is. The engine samples them at every frequency of the line.</p>
    <div class="files"><button type="button" class="mat-refresh">Read layers of the current design</button></div>
    <div class="mat-list"></div><p class="hint mat-status" role="status" aria-live="polite"></p>
    <input class="mat-file" type="file" accept=".json,application/json" hidden>`;
  const list = root.querySelector('.mat-list'), status = root.querySelector('.mat-status'), file = root.querySelector('.mat-file');
  const say = (text, error = false) => { status.textContent = text; status.classList.toggle('error', error); };
  let opening = null;
  function render() {
    list.replaceChildren(...states.map((s, index) => {
      const box = document.createElement('fieldset'); box.className = 'mat-layer'; box.dataset.name = s.name; box.dataset.kind = s.kind;
      const legend = document.createElement('legend'); legend.textContent = s.name; box.append(legend);
      const fields = document.createElement('div'); fields.className = 'fields';
      const kind = document.createElement('label'); kind.append('Material');
      const select = document.createElement('select'); select.className = 'mat-kind'; select.setAttribute('aria-label', `Material of ${s.name}`);
      for (const k of MATERIAL_KINDS) {
        if (k === 'kept' && s.kind !== 'kept') continue;
        select.append(Object.assign(document.createElement('option'), {value: k, textContent: k === 'section' ? `${KIND_LABELS.section} (εr ${g(s.section.eps_r)}, tan δ ${g(s.section.tan_delta)})` : KIND_LABELS[k]}));
      }
      select.value = s.kind;
      select.addEventListener('change', () => { read(); states[index].kind = select.value; delete states[index].values; render(); });
      kind.append(select); fields.append(kind);
      for (const key of KIND_FIELDS[s.kind]) {
        const label = document.createElement('label'); label.append(FIELD_LABELS[key]);
        const input = document.createElement(key === 'table' ? 'textarea' : 'input');
        if (key === 'table') { input.rows = 4; input.spellcheck = false; label.classList.add('wide'); } else input.type = 'text';
        input.className = 'mat-' + key; input.value = s[key]; input.disabled = busy;
        input.setAttribute('aria-label', `${FIELD_LABELS[key]} of ${s.name}`);
        label.append(input); fields.append(label);
      }
      select.disabled = busy;
      box.append(fields);
      if (s.kind === 'kept') box.append(Object.assign(document.createElement('p'), {className: 'hint', textContent: `${s.source.schema} ${s.source.kind}, kept as opened.`}));
      const buttons = document.createElement('div'); buttons.className = 'files';
      const open = Object.assign(document.createElement('button'), {type: 'button', className: 'mat-open', textContent: 'Open material…', disabled: busy});
      const save = Object.assign(document.createElement('button'), {type: 'button', className: 'mat-save', textContent: 'Save material…', disabled: busy || s.kind === 'section'});
      const check = Object.assign(document.createElement('button'), {type: 'button', className: 'mat-check', textContent: 'Show values', disabled: busy || s.kind === 'section' || s.kind === 'kept'});
      open.addEventListener('click', () => { opening = s.name; file.click(); });
      save.addEventListener('click', () => task(async () => {
        const reply = await transport.run({action: 'material-document', document: materialDocument(states[index])});
        download(materialFileName(s.name), reply.document_text); say(`Saved ${materialFileName(s.name)}.`);
      }));
      check.addEventListener('click', () => task(async () => {
        const reply = await transport.run({action: 'material-document', document: materialDocument(states[index]), frequency_hz: frequencies()});
        states[index].values = sampleSummary(reply.samples); say('');
      }));
      buttons.append(open, save, check); box.append(buttons);
      if (s.values) box.append(Object.assign(document.createElement('p'), {className: 'hint mat-values', textContent: s.values}));
      return box;
    }));
  }
  // Form text back into the states (fields of the shown kind only).
  function read() {
    for (const box of list.querySelectorAll('.mat-layer')) {
      const s = states.find(x => x.name === box.dataset.name);
      if (!s || s.kind !== box.dataset.kind) continue;
      for (const key of KIND_FIELDS[s.kind]) {
        const value = box.querySelector('.mat-' + key).value;
        if (value !== s[key]) { s[key] = value; delete s.values; }
      }
    }
  }
  async function task(work) {
    if (busy) return;
    read(); busy = true; render();
    try { await work(); } catch (error) { say(error.message, true); } finally { busy = false; render(); }
  }
  async function refresh() {
    const reply = await names();
    states = syncMaterials(states, reply);
    render();
  }
  root.querySelector('.mat-refresh').addEventListener('click', () => task(async () => { await refresh(); say(`${states.length} layers read from the current design.`); }));
  file.addEventListener('change', () => {
    const chosen = file.files[0], name = opening; file.value = ''; if (!chosen || !name) return;
    task(async () => {
      if (chosen.size > 200 * 1024) throw new Error('Material files must be at most 200 KiB.');
      const reply = await transport.run({action: 'material-open', text: await chosen.text()});
      const at = states.findIndex(s => s.name === name);
      states[at] = materialState(reply.document, {...states[at], values: undefined});
      say(`Opened ${chosen.name} for ${name}.`);
    });
  });
  return {
    // Before a line is built: the layers of the current design, then the mapping.
    async materials() { read(); await refresh(); return lineMaterials(states); },
    states: () => { read(); return structuredClone(states); },
    setDisabled(on) { read(); busy = on; render(); },
  };
}
