// `sipi table` in the web (CSV): stackup tables to and from input documents, result tables from a
// receipt, and an IPC-2581 stackup draft. The engine converts (adapter table-import,
// table-export, table-results, table-ipc2581) with the same functions as the CLI, so the files
// are the CLI's bytes. .xlsx is not offered here: it needs openpyxl, which the browser lacks;
// use `sipi table … --format xlsx` in an installation.

export const TABLE_MAX_BYTES = 256 * 1024;
export const LENGTH_UNITS = ['m', 'mm', 'um', 'mil', 'in'];
export const FREQUENCY_UNITS = ['Hz', 'kHz', 'MHz', 'GHz'];

// Download name of a result section table: plain ASCII, the section name kept.
export function resultFileName(section) {
  return section ? `sipi-result-${String(section).replace(/[^A-Za-z0-9_-]+/g, '_')}.csv` : 'sipi-result.csv';
}

export function mountTables(root, {transport, input, setInput, download}) {
  const options = list => list.map(u => `<option value="${u}">${u}</option>`).join('');
  root.innerHTML = `<div class="panel-heading"><h2>Tables (CSV)</h2></div>
    <p class="fine">Stackup and result tables in the <code>sipi table</code> format, converted by the engine: the files are the same bytes as the command line writes. Importing gives an ordinary input that its own loader checks; nothing is solved. .xlsx workbooks need an installation (<code>sipi table … --format xlsx</code>).</p>
    <div class="saved-actions"><button id="table-import">Import stackup CSV…</button><input id="table-import-file" type="file" accept=".csv,text/csv" hidden></div>
    <div class="saved-project-fields">
      <label>Length unit<select id="table-length">${options(LENGTH_UNITS)}</select></label>
      <label>Frequency unit<select id="table-frequency">${options(FREQUENCY_UNITS)}</select></label>
      <label>Layer order<select id="table-order"><option value="top-down">Top down</option><option value="bottom-up">Bottom up</option></select></label>
      <button id="table-export">Export input as stackup CSV ↓</button></div>
    <div class="saved-project-fields"><label>Result section (empty: all tables)<input id="table-section" type="text" autocomplete="off" placeholder="propagation"></label>
      <button id="table-results">Result tables from a receipt…</button><input id="table-results-file" type="file" accept=".json,application/json" hidden></div>
    <div class="saved-project-fields"><label>Draft length unit<select id="table-ipc-length">${options(LENGTH_UNITS)}</select></label>
      <button id="table-ipc">Stackup draft from IPC-2581…</button><input id="table-ipc-file" type="file" accept=".xml,.cvg,text/xml,application/xml" hidden></div>
    <ul id="table-notes" class="fine"></ul>
    <p id="table-status" class="fine" role="status" aria-live="polite"></p>`;
  const $ = id => root.querySelector('#' + id);
  $('table-ipc-length').value = 'um';
  const say = (text, error = false) => { $('table-status').textContent = text; $('table-status').classList.toggle('error', error); };
  const notes = lines => $('table-notes').replaceChildren(...lines.map(t => Object.assign(document.createElement('li'), {textContent: t})));
  let busy = false;
  async function task(work) {
    if (busy) return;
    busy = true; for (const el of root.querySelectorAll('button, select, input')) el.disabled = true;
    try { notes([]); await work(); } catch (error) { say(error.message, true); }
    finally { busy = false; for (const el of root.querySelectorAll('button, select, input')) el.disabled = false; }
  }
  const readFile = async file => {
    if (file.size > TABLE_MAX_BYTES && !/\.json$/i.test(file.name)) throw new Error('Tables and stackup files must be at most 256 KiB.');
    return file.text();
  };
  const picker = (button, fileId, work) => {
    $(button).addEventListener('click', () => $(fileId).click());
    $(fileId).addEventListener('change', () => {
      const file = $(fileId).files[0]; $(fileId).value = ''; if (!file) return;
      task(async () => work(file, await readFile(file)));
    });
  };
  picker('table-import', 'table-import-file', async (file, text) => {
    const reply = await transport.run({action: 'table-import', text});
    setInput(reply.document_text);
    say(`Imported ${file.name} as ${JSON.parse(reply.document_text).schema}. Check or run it.`);
  });
  $('table-export').addEventListener('click', () => task(async () => {
    const reply = await transport.run({action: 'table-export', text: input(), length_unit: $('table-length').value,
      frequency_unit: $('table-frequency').value, layer_order: $('table-order').value});
    download('sipi-stackup.csv', reply.table_text, 'text/csv;charset=utf-8');
    say('Saved sipi-stackup.csv.');
  }));
  picker('table-results', 'table-results-file', async (file, text) => {
    const section = $('table-section').value.trim();
    const reply = await transport.run({action: 'table-results', text, ...(section ? {section} : {})});
    download(resultFileName(section), reply.table_text, 'text/csv;charset=utf-8');
    if (reply.sections) notes([`Tables: ${reply.sections.join(', ')}.`]);
    say(`Saved ${resultFileName(section)} from ${file.name}.`);
  });
  picker('table-ipc', 'table-ipc-file', async (file, text) => {
    const reply = await transport.run({action: 'table-ipc2581', text, length_unit: $('table-ipc-length').value});
    download('sipi-stackup-draft.csv', reply.table_text, 'text/csv;charset=utf-8');
    notes([...reply.unsupported.map(t => `Not used: ${t}`), ...reply.missing.map(t => `Missing: ${t}`)]);
    say(`Saved sipi-stackup-draft.csv from ${file.name}. Complete the traces and the missing values before importing it.`);
  });
  return {setDisabled(on) { if (!busy) for (const el of root.querySelectorAll('button, select, input')) el.disabled = on; }};
}
