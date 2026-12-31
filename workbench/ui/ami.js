// IBIS-AMI models in the eye module: offered only by `sipi gui` started from a regular Python
// installation with --allow-native-code and --ami-ibs. The page never names a library or a path:
// it picks among the host's model ids. Every run is prepared by the host (document, model and
// parameters checked; library path and SHA-256 returned) and confirmed by the user in a dialog
// before it starts. This module keeps nothing between visits: it reads and writes no storage.

export const WEB_REASON = 'AMI models run only in sipi gui from a regular Python installation, started with --allow-native-code; this browser app cannot load native libraries.';

// The page's text for a host that offers no AMI runs.
export function disabledReason(status) {
  if (status?.enabled) return '';
  return status?.reason || WEB_REASON;
}

// Models that serve one side, for its menu: [{id, label}].
export function sideModels(status, side) {
  return (status?.models ?? []).filter(m => m.sides?.[side]?.available)
    .map(m => ({id: m.id, label: `${m.model} (${m.model_type}) · ${m.ibs.split(/[\\/]/).pop()}`}));
}

// AMI parameter Types, read from the .ami (not interface text).
const READ = {Boolean: raw => raw === true || String(raw).toLowerCase() === 'true', Integer: raw => Number.parseInt(raw, 10),
  String: raw => String(raw)};

// The parameter values the user changed, as {path: value}; empty fields keep the .ami default.
export function selectionsFrom(parameters, values) {
  const out = {};
  for (const p of parameters ?? []) {
    const raw = values?.[p.path];
    if (raw === undefined || raw === '' || String(raw) === String(p.default)) continue;
    out[p.path] = (READ[p.type] ?? Number)(raw);
  }
  return out;
}

const LABELS = {tx: ['Transmitter model', 'Transmitter library SHA-256', 'Transmitter parameters out', 'Transmitter message', 'Transmitter parameters in'],
  rx: ['Receiver model', 'Receiver library SHA-256', 'Receiver parameters out', 'Receiver message', 'Receiver parameters in']};
// Rows of the confirmation dialog, [label, value], from the host's prepare answer. Labels are
// interface text; values are the host's (paths, hashes, the chain) and stay as they are.
export function confirmationRows(prepared) {
  const rows = [];
  for (const side of ['tx', 'rx']) {
    const s = prepared?.sides?.[side];
    if (s) rows.push([LABELS[side][0], `${s.model} · ${s.library_path}`], [LABELS[side][1], `${s.sha256} (${s.size} B)`],
      [LABELS[side][4], s.parameters_in]);
  }
  rows.push(['Corner', prepared?.corner ?? 'typ'], ['Order of stages', (prepared?.chain ?? []).join(' → ')]);
  return rows;
}

// What the result panel shows besides the eye: [label, value] rows.
export function resultRows(result) {
  const ami = result?.ami ?? {};
  const rows = [['Order of stages', (ami.chain ?? []).join(' → ')]];
  for (const side of ['tx', 'rx']) {
    const s = ami[side];
    if (!s) continue;
    const [model, hash, out, message] = LABELS[side];
    rows.push([model, `${s.model} · ${s.library_path}`], [hash, s.library_sha256], [out, s.parameters_out ?? '—'], [message, s.message ?? '—']);
  }
  return rows;
}

// The eye part of a sipi.ibis-ami-eye/1 result, which the eye view reads like an eye run's result.
export function eyeOf(result) {
  if (result?.schema !== 'sipi.ibis-ami-eye/1' || !result.eye) throw new Error('The engine did not return an AMI eye result.');
  return result.eye;
}

export function mountAmi(root, {client, buildDocument, renderEye, say, download}) {
  root.innerHTML = `<p class="hint" id="ami-state"></p>
    <div id="ami-form" hidden>
      <div class="fields"><label>Transmitter model<select id="ami-tx"></select></label><label>Receiver model<select id="ami-rx"></select></label>
        <label>Corner<select id="ami-corner"><option value="typ">typ</option><option value="slow">slow</option><option value="fast">fast</option></select></label></div>
      <div id="ami-params"></div>
      <p class="hint">A side given as a model replaces that side's equalizers in this analysis: turn off the transmit FFE for a transmitter model, and the receive CTLE and DFE for a receiver model. The run is refused otherwise.</p>
      <div class="files"><button id="ami-prepare" type="button">Check and run with AMI models…</button></div>
    </div>
    <dialog id="ami-dialog" aria-labelledby="ami-dialog-title"><h3 id="ami-dialog-title">Run native model code?</h3>
      <p><strong>The model library runs as native code with your user rights. A separate process isolates crashes; it is not a sandbox. Run only models you trust.</strong></p>
      <div class="table-scroll"><table><tbody id="ami-dialog-rows"></tbody></table></div><div id="ami-dialog-notes"></div>
      <div class="files"><button id="ami-confirm" class="primary" type="button">Run the model</button><button id="ami-dismiss" type="button">Do not run</button></div></dialog>
    <div id="ami-result" hidden><h3>AMI run</h3><div class="table-scroll"><table><tbody id="ami-rows"></tbody></table></div><div id="ami-notes"></div>
      <div class="files"><button id="ami-export" type="button">Export AMI result</button></div></div>`;
  const $ = id => root.querySelector('#' + id);
  // A label in the interface language and a value kept as the host gave it.
  const row = ([label, value]) => {
    const tr = document.createElement('tr');
    const td = Object.assign(document.createElement('td'), {textContent: value}); td.setAttribute('data-i18n-skip', '');
    tr.append(Object.assign(document.createElement('th'), {scope: 'row', textContent: label}), td);
    return tr;
  };
  // The host's notes (the aggressor-transmitter assumption, GetWave not used) are interface text.
  const note = text => Object.assign(document.createElement('p'), {className: 'hint', textContent: text});
  let status = null, prepared = null, documentDraft = null, last = null;
  const values = {tx: {}, rx: {}};
  function parametersOf(side) {
    const id = $(`ami-${side}`).value;
    return status?.models?.find(m => m.id === id)?.sides?.[side]?.parameters ?? [];
  }
  function renderParameters() {
    const groups = [];
    for (const side of ['tx', 'rx']) {
      const params = parametersOf(side);
      if (!params.length) continue;
      const box = document.createElement('div'); box.className = 'fields';
      for (const p of params) {
        const label = document.createElement('label');
        label.append(`${side === 'tx' ? 'Tx' : 'Rx'} ${p.path}`);
        let input;
        if (p.choices) {
          input = document.createElement('select');
          for (const v of p.choices) input.append(Object.assign(document.createElement('option'), {value: String(v), textContent: String(v)}));
        } else input = Object.assign(document.createElement('input'), {type: 'text', autocomplete: 'off'});
        input.value = values[side][p.path] ?? String(p.default ?? '');
        input.setAttribute('data-i18n-skip', '');
        input.addEventListener('input', () => { values[side][p.path] = input.value; });
        input.addEventListener('change', () => { values[side][p.path] = input.value; });
        label.append(input); box.append(label);
      }
      groups.push(box);
    }
    $('ami-params').replaceChildren(...groups);
  }
  async function refresh() {
    try { status = await client.ami('/api/ami'); } catch (error) { status = {enabled: false, reason: error.message}; }
    const reason = disabledReason(status);
    $('ami-state').textContent = reason || status.statement;
    $('ami-form').hidden = Boolean(reason);
    if (reason) return;
    for (const side of ['tx', 'rx']) {
      const options = [{id: '', label: 'None'}, ...sideModels(status, side)];
      $(`ami-${side}`).replaceChildren(...options.map(o => Object.assign(document.createElement('option'), {value: o.id, textContent: o.label})));
    }
    renderParameters();
  }
  for (const side of ['tx', 'rx']) $(`ami-${side}`).addEventListener('change', renderParameters);
  $('ami-prepare').addEventListener('click', async () => {
    try {
      documentDraft = await buildDocument();
      const body = {document: documentDraft, corner: $('ami-corner').value};
      for (const side of ['tx', 'rx']) {
        const id = $(`ami-${side}`).value;
        if (id) body[side] = {model: id, selections: selectionsFrom(parametersOf(side), values[side])};
      }
      prepared = await client.ami('/api/ami/prepare', body);
      $('ami-dialog-rows').replaceChildren(...confirmationRows(prepared).map(row));
      $('ami-dialog-notes').replaceChildren(...(prepared.notes ?? []).map(note));
      $('ami-dialog').showModal();
    } catch (error) { say(error.message, 'error'); }
  });
  $('ami-dismiss').addEventListener('click', () => { prepared = null; $('ami-dialog').close(); say('The model was not run.', ''); });
  $('ami-confirm').addEventListener('click', async () => {
    const nonce = prepared?.nonce; prepared = null; $('ami-dialog').close();
    if (!nonce) return;
    say('Running the AMI models…', 'busy');
    try {
      last = await client.run({nonce}, {path: '/api/ami/confirm'});
      renderEye(eyeOf(last), documentDraft);
      $('ami-rows').replaceChildren(...resultRows(last).map(row));
      $('ami-notes').replaceChildren(...(last.ami.notes ?? []).map(note));
      $('ami-result').hidden = false;
      say('Eye calculated with the AMI models.', 'success');
    } catch (error) { say(error.name === 'AbortError' ? 'Calculation cancelled. No result retained.' : error.message, 'error'); }
  });
  $('ami-export').addEventListener('click', () => { if (last) download('sipi-ami-eye-result.json', JSON.stringify(last, null, 2) + '\n'); });
  refresh();
  return {refresh};
}
