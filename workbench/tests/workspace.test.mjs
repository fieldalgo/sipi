import test from 'node:test';
import assert from 'node:assert/strict';
import {emptyWorkspace, activeDesign, savedDesignIds, withDesign, withState, withLabel, withoutDesign, nextLabel,
  exportProject, importProject, openStore} from '../ui/workspace.js';
import {requestFromState, editableState} from '../ui/pair-preview.js';

const state = (width = '0.3') => ({template: 'coupled_microstrip', fields: {width, gap: '0.2', height: '0.2', thickness: '0.035', eps_r: '4', box_width: '8', air_height: '2'},
  parameters: null, mesh: null, changed: [], schema: 'sipi.template-section/2', preset: 'surface', material: {label: 'm', note: ''}});

// A minimal stand-in for the engine's project actions: designs keep source text and records.
function fakeEngine() {
  const calls = [];
  const run = async input => {
    calls.push(input.action);
    const project = input.project_text ? JSON.parse(input.project_text) : null;
    const out = p => ({project_text: JSON.stringify(p)});
    switch (input.action) {
      case 'project-create': return out({schema: 'sipi.project/1', project_id: input.project_id, title: input.title, designs: [{design_id: input.design_id, label: input.label, source_text: input.text, records: []}]});
      case 'project-duplicate': {
        const source = project.designs.find(d => d.design_id === input.source_id);
        return out({...project, designs: [...project.designs, {...source, design_id: input.design_id, label: input.label, records: []}]});
      }
      case 'project-update': return out({...project, designs: project.designs.map(d => d.design_id === input.design_id ? {...d, source_text: input.text, label: input.label ?? d.label} : d)});
      case 'project-open': return {project_text: input.project_text};
      case 'template-open': {
        const doc = JSON.parse(input.text);
        if (doc.schema === 'other') throw new Error('unsupported template-section schema');
        return {schema: doc.schema, template: doc.template, parameters: doc.parameters, document: {mesh: {edge_size: 1e-5}}};
      }
      default: throw new Error('unexpected ' + input.action);
    }
  };
  return {run, calls};
}
const documentFor = async (s, label) => JSON.stringify({schema: s.schema, template: s.template, parameters: requestFromState(s, 'template-document').parameters, label});

test('design list operations keep at least one design and refuse saved designs', () => {
  let ws = emptyWorkspace(state()); ws.active = ws.designs[0].id;
  assert.equal(activeDesign(ws).label, 'Design 1');
  ws = withDesign(ws, nextLabel(ws), state('0.25'));
  assert.equal(ws.designs.length, 2); assert.equal(activeDesign(ws).label, 'Design 2');
  ws = withLabel(ws, ws.active, 'Wider');
  assert.throws(() => withLabel(ws, ws.active, '  '), /design name/);
  ws = withState(ws, ws.active, state('0.4'));
  assert.equal(activeDesign(ws).state.fields.width, '0.4');
  assert.equal(nextLabel(ws), 'Design 3');
  const one = withoutDesign(ws, ws.active);
  assert.equal(one.designs.length, 1); assert.equal(one.active, one.designs[0].id);
  assert.throws(() => withoutDesign(one, one.active), /at least one/);
  const saved = {...ws, project_text: JSON.stringify({designs: [{design_id: ws.designs[1].id}]})};
  assert.deepEqual([...savedDesignIds(saved)], [ws.designs[1].id]);
  assert.throws(() => withoutDesign(saved, ws.designs[1].id), /cannot be removed/);
  assert.equal(withoutDesign(saved, ws.designs[0].id).designs.length, 1);
});

test('export creates a project, then updates it in place and adds new designs by duplication', async () => {
  const engine = fakeEngine();
  let ws = emptyWorkspace(state()); ws.active = ws.designs[0].id;
  ws = withDesign(ws, 'B', state('0.25'));
  const first = await exportProject(ws, engine.run, documentFor);
  assert.deepEqual(engine.calls, ['project-create', 'project-duplicate', 'project-update']);
  const project = JSON.parse(first);
  assert.deepEqual(project.designs.map(d => d.label), ['Design 1', 'B']);
  assert.equal(JSON.parse(project.designs[1].source_text).parameters.width, 0.25 * 1e-3);
  assert.equal(project.project_id, ws.id);
  // Records already in the file stay; a later export only updates or adds.
  project.designs[0].records = [{run_id: 'r1'}];
  ws = {...ws, project_text: JSON.stringify(project)};
  ws = withDesign(ws, 'C', state('0.5'));
  engine.calls.length = 0;
  const second = JSON.parse(await exportProject(ws, engine.run, documentFor));
  assert.deepEqual(engine.calls, ['project-update', 'project-update', 'project-duplicate', 'project-update']);
  assert.deepEqual(second.designs.map(d => d.label), ['Design 1', 'B', 'C']);
  assert.deepEqual(second.designs[0].records, [{run_id: 'r1'}]);
});

test('import opens every design through the engine and refuses the project if one cannot be edited', async () => {
  const engine = fakeEngine();
  const p = {width: 3e-4, gap: 2e-4, substrate_height: 2e-4, thickness: 3.5e-5, eps_r: 4, box_width: 8e-3, air_height: 2e-3, tan_delta: 0, top_width: null};
  const text = JSON.stringify({schema: 'sipi.project/1', project_id: 'p1', title: 'Board', designs: [
    {design_id: 'a', label: 'A', source_text: JSON.stringify({schema: 'sipi.template-section/1', template: 'coupled_microstrip', parameters: p})},
    {design_id: 'b', label: 'B', source_text: JSON.stringify({schema: 'sipi.template-section/2', template: 'coupled_microstrip', parameters: {...p, width: 2e-4}})}]});
  const openPair = async (source, label) => editableState(await engine.run({action: 'template-open', text: source}), label);
  const ws = await importProject(text, engine.run, openPair);
  assert.equal(ws.title, 'Board'); assert.equal(ws.id, 'p1'); assert.equal(ws.active, 'a');
  assert.deepEqual(ws.designs.map(d => [d.id, d.label, d.state.schema, d.state.fields.width]), [['a', 'A', 'sipi.template-section/1', '0.3'], ['b', 'B', 'sipi.template-section/2', '0.2']]);
  assert.deepEqual([...savedDesignIds(ws)], ['a', 'b']);
  // Version 1 stays version 1 when saved again.
  assert.equal(requestFromState(ws.designs[0].state, 'template-document').schema, undefined);
  assert.equal(requestFromState(ws.designs[1].state, 'template-document').schema, 'sipi.template-section/2');
  const bad = JSON.parse(text); bad.designs[1].source_text = JSON.stringify({schema: 'other'});
  await assert.rejects(importProject(JSON.stringify(bad), engine.run, openPair), /Design “B” is not an editable cross-section/);
  const wider = JSON.parse(text); wider.designs[0].source_text = JSON.stringify({schema: 'sipi.template-section/1', template: 'microstrip', parameters: p});
  await assert.rejects(importProject(JSON.stringify(wider), engine.run, openPair), /only symmetric microstrip or stripline pairs/);
});

test('requestFromState mirrors the page: SI lengths, edited fields over opened parameters, no stripline air', () => {
  const fresh = requestFromState(state(), 'analyze');
  const mm = v => v * 1e-3; // the page multiplies the entered millimetres the same way
  assert.deepEqual(fresh, {action: 'analyze', template: 'coupled_microstrip', parameters: {width: mm(0.3), gap: mm(0.2), substrate_height: mm(0.2), thickness: mm(0.035), eps_r: 4, box_width: mm(8), air_height: mm(2)}});
  const opened = {...state('0.25'), template: 'coupled_stripline', parameters: {width: 1e-4, plane_spacing: 1e-3, trace_height: null}, changed: ['width'], mesh: {edge_size: 1}};
  const request = requestFromState(opened, 'template-document');
  assert.deepEqual(request.parameters, {width: mm(0.25), plane_spacing: 1e-3, trace_height: null});
  assert.deepEqual(request.mesh, {edge_size: 1}); assert.equal(request.schema, 'sipi.template-section/2');
  assert.throws(() => requestFromState({...state(''), label: 'X'}, 'analyze'), /Design “X” has an invalid width/);
});

test('without IndexedDB the store keeps the workspace in memory and says so', async () => {
  const store = await openStore(undefined);
  assert.equal(store.persistent, false); assert.match(store.reason, /does not provide storage/);
  const ws = emptyWorkspace(state());
  await store.save(ws);
  assert.deepEqual(await store.load(), ws);
  await store.clear(); assert.equal(await store.load(), null);
});
