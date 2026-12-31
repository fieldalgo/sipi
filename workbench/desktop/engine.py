"""Small JSON adapter shared by the desktop and browser Python runtimes."""

import math
import json
from pathlib import Path
from itertools import product
from numbers import Real

import numpy as np
import sipi
from sipi.templates import broadside_stripline, coated_microstrip, coupled_stripline, offset_stripline

ASYMMETRIC_PAIR_TEMPLATES = {'asymmetric_coupled_microstrip', 'asymmetric_coupled_stripline'}

TEMPLATES = {name: getattr(sipi, name) for name in (
    'asymmetric_coupled_microstrip', 'asymmetric_coupled_stripline',
    'layered_coplanar_stripline', 'coupled_layered_coplanar_stripline',
    'layered_stripline', 'coupled_layered_stripline',
    'coplanar_stripline', 'coupled_coplanar_stripline',
    'conformal_coated_unbacked_coplanar', 'coupled_conformal_coated_unbacked_coplanar', 'conformal_coated_grounded_coplanar', 'coupled_conformal_coated_grounded_coplanar', 'conformal_coated_microstrip', 'coupled_conformal_coated_microstrip', 'microstrip', 'stripline', 'coupled_microstrip', 'unbacked_coplanar', 'coupled_unbacked_coplanar', 'coated_unbacked_coplanar', 'coupled_coated_unbacked_coplanar', 'grounded_coplanar', 'coupled_grounded_coplanar', 'coupled_coated_microstrip', 'coated_grounded_coplanar', 'coupled_coated_grounded_coplanar')}
TEMPLATES['broadside_stripline'] = broadside_stripline
TEMPLATES['coated_microstrip'] = coated_microstrip
TEMPLATES['coupled_stripline'] = coupled_stripline
TEMPLATES['offset_stripline'] = offset_stripline
PAIR_TEMPLATES = {'asymmetric_coupled_microstrip', 'asymmetric_coupled_stripline', 'coupled_layered_coplanar_stripline', 'coupled_layered_stripline', 'broadside_stripline', 'coupled_coplanar_stripline', 'coupled_conformal_coated_unbacked_coplanar', 'coupled_conformal_coated_grounded_coplanar', 'coupled_conformal_coated_microstrip', 'coupled_coated_unbacked_coplanar', 'coupled_unbacked_coplanar', 'coupled_microstrip', 'coupled_stripline', 'coupled_grounded_coplanar', 'coupled_coated_microstrip', 'coupled_coated_grounded_coplanar'}


EXTENDED_TEMPLATES = ('asymmetric_coupled_layered_stripline', 'asymmetric_coupled_layered_coplanar_stripline', 'asymmetric_coupled_coplanar_stripline', 'asymmetric_coupled_grounded_coplanar', 'asymmetric_coupled_unbacked_coplanar', 'asymmetric_coupled_coated_grounded_coplanar', 'asymmetric_coupled_coated_unbacked_coplanar', 'asymmetric_coupled_coated_microstrip', 'asymmetric_coupled_conformal_coated_microstrip', 'asymmetric_coupled_conformal_coated_grounded_coplanar', 'asymmetric_coupled_conformal_coated_unbacked_coplanar', 'layered_broadside_stripline')
from sipi import templates as _templates
TEMPLATES.update((name, getattr(_templates, name)) for name in EXTENDED_TEMPLATES)
ASYMMETRIC_PAIR_TEMPLATES.update(name for name in EXTENDED_TEMPLATES if name.startswith('asymmetric_'))
PAIR_TEMPLATES.update(EXTENDED_TEMPLATES)
LAYERED_SURFACE_TEMPLATES = ('layered_grounded_coplanar', 'coupled_layered_grounded_coplanar', 'asymmetric_coupled_layered_grounded_coplanar', 'layered_microstrip', 'coupled_layered_microstrip', 'asymmetric_coupled_layered_microstrip')
TEMPLATES.update((name, getattr(_templates, name)) for name in LAYERED_SURFACE_TEMPLATES)
PAIR_TEMPLATES.update(name for name in LAYERED_SURFACE_TEMPLATES if name.startswith(('coupled_', 'asymmetric_')))
ASYMMETRIC_PAIR_TEMPLATES.update(name for name in LAYERED_SURFACE_TEMPLATES if name.startswith('asymmetric_'))
FORWARD_PAIR_TEMPLATES = ASYMMETRIC_PAIR_TEMPLATES | {'layered_broadside_stripline'}
# The workbench forms, saved inputs and goal/study documents use the v1 default
# boxes; sipi.templates defaults to v2 since 2026-11-28. Keep v1 per call.
from sipi._template_registry import _pinned_v1
TEMPLATES.update((name, _pinned_v1(factory)) for name, factory in list(TEMPLATES.items()))


# ---- Catalog of every registered template (all of sipi._template_registry) ----
# The workbench forms above stay a reviewed subset with their own search and study
# policies. The catalog offers single calculations and editable documents for every
# registered template, including templates added to the registry later.
CATALOG_FORWARD = {'layered_broadside_stripline', 'asymmetric_layered_broadside_stripline',
                   'tapered_layered_broadside_stripline', 'split_gap_broadside_stripline'}


def catalog_quantity(name):
    """Scalar impedance shown for a template: matches the forms' sets for all 48 of them."""
    if name.startswith('asymmetric_') or name in CATALOG_FORWARD:
        return 'z_diff_forward'
    if name.startswith('coupled_') or name == 'broadside_stripline':
        return 'z_diff'
    return 'z0'


# Catalog templates without a form that are validated for Find a value and tolerance
# studies. Each uses the automatic search-mesh policy of the named form template (its
# nearest reviewed analogue) and the forms' 32-evaluation, point and time limits; the
# measurements are in CATALOG_TOOLS.md. Templates left out offer only Calculate.
CATALOG_TOOLS = {
    'asymmetric_coupled_layered_coated_grounded_coplanar': 'asymmetric_coupled_coated_grounded_coplanar',
    'asymmetric_coupled_layered_coated_microstrip': 'asymmetric_coupled_coated_microstrip',
    'asymmetric_coupled_layered_coated_unbacked_coplanar': 'asymmetric_coupled_coated_unbacked_coplanar',
    'asymmetric_coupled_layered_conformal_coated_grounded_coplanar': 'asymmetric_coupled_conformal_coated_grounded_coplanar',
    'asymmetric_coupled_layered_conformal_coated_microstrip': 'asymmetric_coupled_conformal_coated_microstrip',
    'asymmetric_coupled_layered_conformal_coated_unbacked_coplanar': 'asymmetric_coupled_conformal_coated_unbacked_coplanar',
    'asymmetric_coupled_layered_unbacked_coplanar': 'asymmetric_coupled_unbacked_coplanar',
    'asymmetric_layered_broadside_stripline': 'layered_broadside_stripline',
    'coupled_layered_coated_grounded_coplanar': 'coupled_coated_grounded_coplanar',
    'coupled_layered_coated_microstrip': 'coupled_coated_microstrip',
    'coupled_layered_coated_unbacked_coplanar': 'coupled_coated_unbacked_coplanar',
    'coupled_layered_conformal_coated_grounded_coplanar': 'coupled_conformal_coated_grounded_coplanar',
    'coupled_layered_conformal_coated_microstrip': 'coupled_conformal_coated_microstrip',
    'coupled_layered_conformal_coated_unbacked_coplanar': 'coupled_conformal_coated_unbacked_coplanar',
    'coupled_layered_unbacked_coplanar': 'coupled_unbacked_coplanar',
    'layered_coated_grounded_coplanar': 'coated_grounded_coplanar',
    'layered_coated_microstrip': 'coated_microstrip',
    'layered_coated_unbacked_coplanar': 'coated_unbacked_coplanar',
    'layered_conformal_coated_grounded_coplanar': 'conformal_coated_grounded_coplanar',
    'layered_conformal_coated_microstrip': 'conformal_coated_microstrip',
    'layered_conformal_coated_unbacked_coplanar': 'conformal_coated_unbacked_coplanar',
    'layered_unbacked_coplanar': 'unbacked_coplanar',
    'tapered_layered_broadside_stripline': 'layered_broadside_stripline',
}
# Search variables where a template has neither width nor left/right widths, or where
# only one of its two widths passed (CATALOG_TOOLS.md): the upper-width search of the
# asymmetric broadside pair met a mesh coincidence for one of the two inputs.
CATALOG_SEARCH = {
    'asymmetric_layered_broadside_stripline': ('lower_width',),
    'tapered_layered_broadside_stripline': ('lower_width', 'upper_width'),
}


def tool_factory(name):
    """Factory for searches and studies (forms: v1 default boxes), or None if they are not offered."""
    from sipi._template_registry import _TEMPLATES as registry
    return TEMPLATES.get(name) or (registry[name] if name in CATALOG_TOOLS else None)


def search_variables(name):
    """Inputs Find a value may change for a template; empty where it is not validated."""
    if name in CATALOG_TOOLS:
        return list(CATALOG_SEARCH.get(name, ('left_width', 'right_width') if name.startswith('asymmetric_') else ('width',)))
    if name not in TEMPLATES:
        return []
    return ['left_width', 'right_width'] if name in ASYMMETRIC_PAIR_TEMPLATES else ['width']


def _parameter_kind(name):
    if name.endswith('eps_r'):
        return 'relative_permittivity'
    if name.endswith('tan_delta'):
        return 'loss_tangent'
    if name == 'offset':
        return 'signed_length'
    return 'length'


def catalog():
    from inspect import Parameter, getdoc, signature
    from sipi._template_registry import _TEMPLATES as registry
    rows = []
    for name, factory in registry.items():
        parameters = []
        for p in signature(factory).parameters.values():
            required = p.default is Parameter.empty
            default = None if required or isinstance(p.default, bool) else p.default
            parameters.append(dict(name=p.name, kind=_parameter_kind(p.name), required=required,
                                   default=default if default is None or isinstance(default, (int, float)) else None,
                                   nullable=not required and p.default is None))
        doc = (getdoc(factory) or '').strip()
        names = [p['name'] for p in parameters]
        form = name in TEMPLATES
        # Searches and studies keep the forms' reviewed policies: form templates and the
        # catalog templates validated with a form analogue (CATALOG_TOOLS) offer them.
        search = [v for v in search_variables(name) if v in names]
        study = sorted(study_variables(name, {'trace_height': 1}) & set(names)) if form or name in CATALOG_TOOLS else []
        rows.append(dict(template=name, quantity=catalog_quantity(name), parameters=parameters,
                         summary=' '.join(doc.split('\n\n')[0].split()), form=form,
                         search_variables=search, study_variables=study))
    return {'engine': engine_info(), 'schema': 'sipi.workbench-catalog/1', 'templates': rows}


def catalog_section(request, *, keys):
    """Build a template-section document for any registered template (no field solve)."""
    from sipi.template_document import TemplateSectionDocument
    from sipi._template_registry import _TEMPLATES as registry
    if not {'action', 'template', 'parameters'} <= request.keys() or not request.keys() <= keys:
        raise ValueError('Catalog requests need template, parameters, optional mesh and optional schema.')
    if request['template'] not in registry:
        raise ValueError('Choose a registered cross-section template.')
    schema = request.get('schema', 'sipi.template-section/2')
    if schema not in ('sipi.template-section/1', 'sipi.template-section/2'):
        raise ValueError('Editable designs are sipi.template-section/1 or /2.')
    if not isinstance(request['parameters'], dict):
        raise ValueError('Template parameters must be an object.')
    return TemplateSectionDocument(request['template'], request['parameters'], mesh=request.get('mesh'), schema=schema)


def catalog_reply(editable, extra=None):
    data = editable.to_dict()
    return {'engine': engine_info(), 'schema': data['schema'], 'template': editable.template,
            'parameters': editable.parameters, 'quantity': catalog_quantity(editable.template),
            'document_text': editable.dumps(), 'document': editable.cross_section.to_dict(), **(extra or {})}


def _db(values):
    """20 log10 |S| with an explicit display floor; exported S is never clipped."""
    return (20*np.log10(np.maximum(np.abs(values), 1e-15))).tolist()


def _view(net):
    s = np.asarray(net.s)
    return dict(frequency_hz=net.frequency.tolist(), port_names=list(net.port_names), basis=net.basis,
                reference_ohms=net.z_ref.tolist(), real=s.real.tolist(), imag=s.imag.tolist(),
                db=_db(s), phase_deg=np.angle(s, deg=True).tolist(), db_floor=-300)


def _source_network(request):
    """The network of a view request (Touchstone text or engine arrays), with an explicit reference change."""
    from sipi.network import LineNetwork
    from sipi.touchstone import loads_touchstone
    source = request['source']
    if not isinstance(source, dict) or len(source) != 1 or not source.keys() <= {'touchstone', 'network'}:
        raise ValueError('The source is either touchstone or network.')
    if 'touchstone' in source:
        data = source['touchstone']
        if not isinstance(data, dict) or set(data) != {'text', 'ports', 'port_names'}:
            raise ValueError('A Touchstone source needs text, ports and explicit port_names.')
        if not isinstance(data['text'], str) or len(data['text'].encode('utf-8')) > 4*1024*1024:
            raise ValueError('Touchstone files must be text up to 4 MiB.')
        if type(data['ports']) is not int or not isinstance(data['port_names'], list) or len(data['port_names']) != data['ports']:
            raise ValueError('Touchstone ports must match the explicit names count.')
        net = loads_touchstone(data['text'], ports=data['ports'], port_names=data['port_names'])
    else:
        data = source['network']
        if not isinstance(data, dict) or not {'frequency_hz', 'port_names', 'reference_ohms', 's'} <= data.keys() \
                or not data.keys() <= {'frequency_hz', 'port_names', 'reference_ohms', 's', 'basis'}:
            raise ValueError('A network source needs frequency_hz, port_names, reference_ohms and s.')
        s = data['s']
        if not isinstance(s, dict) or set(s) != {'real', 'imag'}:
            raise ValueError('Network s must have real and imag parts.')
        net = LineNetwork(data['frequency_hz'], np.asarray(s['real'], dtype=float) + 1j*np.asarray(s['imag'], dtype=float),
                          data['reference_ohms'], tuple(data['port_names']), data.get('basis', 'single-ended'))
    target = request.get('renormalize_to')
    if target is not None:
        if isinstance(target, bool) or not isinstance(target, Real) or not math.isfinite(target) or target <= 0:
            raise ValueError('renormalize_to must be a positive reference impedance in ohms.')
        net = net.renormalized(float(target))
    return net, target


def network_view(request):
    """Display data for one network: a Touchstone file or a network returned by the engine.

    No interpolation, fitting or new quantities: magnitude/phase of the given S, the
    engine's mixed-mode conversion for an explicit near+/near-/far+/far- port order,
    an explicit reference change only when asked, and Touchstone export.
    """
    allowed = {'action', 'source', 'port_map', 'renormalize_to'}
    if not {'action', 'source'} <= request.keys() or not request.keys() <= allowed:
        raise ValueError('A network view needs a source and optional port_map and renormalize_to.')
    net, target = _source_network(request)
    out = {'engine': engine_info(), 'network': _view(net), 'renormalized_to': target}
    if net.basis == 'single-ended':
        out['touchstone'] = net.touchstone()
        out['extension'] = f's{len(net.port_names)}p'
    mapping = request.get('port_map')
    if mapping is not None:
        ordered = _ordered(net, mapping)
        out['mixed'] = _view(ordered.mixed_mode())
        out['crosstalk'] = dict(excitation=f'{mapping[0]} driven; every other port terminated in its reference',
                                next_ports=[mapping[1], mapping[0]], fext_ports=[mapping[3], mapping[0]],
                                next_db=_db(np.asarray(ordered.s)[:, 1, 0]), fext_db=_db(np.asarray(ordered.s)[:, 3, 0]))
    return out


def _ordered(net, mapping):
    from sipi.network import LineNetwork
    names = list(net.port_names)
    if not isinstance(mapping, list) or len(mapping) != 4 or len(set(mapping)) != 4 or any(m not in names for m in mapping):
        raise ValueError('port_map names four distinct ports in the order near+, near-, far+, far-.')
    order = [names.index(m) for m in mapping]
    return LineNetwork(net.frequency, np.asarray(net.s)[:, order][:, :, order], net.z_ref[order], tuple(mapping), net.basis)


def network_group_delay(request):
    """Engine group delay (sipi.group_delay) of chosen S entries of a view's network.

    Entries name ports of the single-ended network or, with an explicit port_map, of
    its mixed-mode conversion. Undefined samples (|S| <= magnitude_floor) are null.
    """
    allowed = {'action', 'source', 'port_map', 'renormalize_to', 'entries', 'magnitude_floor'}
    if not {'action', 'source', 'entries', 'magnitude_floor'} <= request.keys() or not request.keys() <= allowed:
        raise ValueError('Group delay needs a source, entries, a magnitude floor and optional port_map and renormalize_to.')
    floor = request['magnitude_floor']
    if isinstance(floor, bool) or not isinstance(floor, Real) or not math.isfinite(floor) or floor < 0:
        raise ValueError('The magnitude floor must be a finite |S| ≥ 0.')
    entries = request['entries']
    if not isinstance(entries, list) or not 1 <= len(entries) <= 16 or any(
            not isinstance(e, list) or len(e) != 2 or not all(isinstance(p, str) for p in e) for e in entries):
        raise ValueError('Choose 1 to 16 S entries as [output port, input port].')
    net, target = _source_network(request)
    mixed = _ordered(net, request['port_map']).mixed_mode() if request.get('port_map') is not None else None
    out = []
    for output_port, input_port in entries:
        chosen = net if output_port in net.port_names and input_port in net.port_names else mixed
        if chosen is None or output_port not in chosen.port_names or input_port not in chosen.port_names:
            raise ValueError(f'S({output_port}, {input_port}) is not an entry of this network.')
        delay = chosen.group_delay(output_port, input_port, magnitude_floor=float(floor))
        out.append(dict(output_port=output_port, input_port=input_port, basis=chosen.basis,
                        frequency_hz=chosen.frequency.tolist(),
                        group_delay_s=[float(v) if ok else None for v, ok in zip(delay.group_delay_s, delay.valid & np.isfinite(delay.group_delay_s))]))
    return {'engine': engine_info(), 'magnitude_floor': float(floor), 'renormalized_to': target, 'group_delay': out}


def receipt_open(request, *, max_bytes=2*1024*1024):
    """Read a receipt written by `sipi run` (or the desktop application) without running it.

    The request identity is recomputed from the receipt's own input and controls, so a
    receipt whose input, controls or identity were edited is reported, not trusted.
    """
    from sipi.execution_request import SavedExecutionRequest
    if set(request) != {'action', 'text'}:
        raise ValueError('Opening a result needs only raw text.')
    text = request['text']
    if not isinstance(text, str) or len(text.encode('utf-8')) > max_bytes:
        raise ValueError(f'Result files must be UTF-8 text up to {max_bytes // (1024*1024)} MiB.')
    def reject(value):
        raise ValueError(f'invalid JSON constant: {value}')
    data = json.loads(text, parse_constant=reject)
    if not isinstance(data, dict) or data.get('schema') != 'sipi.execution-receipt/1':
        raise ValueError('Choose a sipi.execution-receipt/1 file written by “sipi run”.')
    claimed, execution = data.get('request'), data.get('execution')
    if not isinstance(claimed, dict) or not isinstance(execution, dict) or execution.get('schema') != 'sipi.execution/1':
        raise ValueError('The receipt has no request or sipi.execution/1 result.')
    controls = claimed.get('controls')
    if not isinstance(controls, dict) or set(controls) != {'max_input_bytes', 'max_evaluations', 'diagnostics'}:
        raise ValueError('The receipt request has no complete execution controls.')
    prepared = SavedExecutionRequest(json.dumps(claimed.get('input'), ensure_ascii=False, allow_nan=False), **controls)
    checks = dict(request_id=prepared.request_id == claimed.get('request_id'),
                  input_sha256=prepared.input_sha256 == claimed.get('input_sha256'),
                  execution_input=execution.get('input') == json.loads(prepared.input_json))
    data_input = json.loads(prepared.input_json)
    return {'engine': engine_info(), 'request_id': prepared.request_id, 'checks': checks,
            'consistent': all(checks.values()), 'input': data_input,
            'input_schema': data_input.get('schema'), 'template': data_input.get('template'),
            'status': execution.get('status'), 'result': execution.get('result'), 'error': execution.get('error')}


# Measured-versus-model comparison (sipi.network-comparison/1). A comparison embeds the
# measured Touchstone text (up to 4 MiB), so its inputs may exceed the 256 KiB default of
# `sipi run`; larger inputs use an explicit 8 MiB limit, recorded in the receipt controls.
COMPARISON_SCHEMA = 'sipi.network-comparison/1'
COMPARISON_DEFAULT_BYTES = 262144
COMPARISON_MAX_BYTES = 8*1024*1024


def comparison_controls(text):
    size = len(text.encode('utf-8'))
    if size > COMPARISON_MAX_BYTES:
        raise ValueError('Comparison inputs must be UTF-8 text up to 8 MiB.')
    return dict(max_input_bytes=COMPARISON_DEFAULT_BYTES if size <= COMPARISON_DEFAULT_BYTES else COMPARISON_MAX_BYTES,
                max_evaluations=128, diagnostics=[])


def pdn_controls(text):
    """Receipt controls of a sipi.pdn/1 text: the comparison size limits, and enough
    evaluations for the "direct" method (one per frequency, given, band ends and
    refinement; the other methods count none)."""
    from sipi.pdn import PdnDocument
    controls = comparison_controls(text)
    controls['max_evaluations'] = max(controls['max_evaluations'], int(PdnDocument.loads(text).field_solves()))
    return controls


def saved_input(request, schema, document_class, *, cancel_seconds=None, controls=None):
    """Build, run and open one saved schema in the browser; the engine does every step.

    <kind>-document: canonical document text for a document object (no evaluation).
    <kind>-run: the `sipi run` receipt of a document text (same request identity as
    `sipi run FILE` with the returned controls).
    <kind>-open: a saved document, or a receipt of one (checked, not rerun).
    """
    from sipi.execution_request import SavedExecutionRequest
    controls = controls or comparison_controls
    step = request['action'].rsplit('-', 1)[1]
    if step == 'document':
        if set(request) != {'action', 'document'} or not isinstance(request['document'], dict):
            raise ValueError('A document request needs only the document object.')
        doc = document_class.from_dict(request['document'])
        text = doc.dumps()
        return {'engine': engine_info(), 'document_text': text, 'document': doc.to_dict(), 'controls': controls(text)}
    if set(request) != {'action', 'text'} or not isinstance(request['text'], str):
        raise ValueError('This request needs only raw text.')
    text = request['text']
    if len(text.encode('utf-8')) > COMPARISON_MAX_BYTES + 4*1024*1024:
        raise ValueError('Saved files must be UTF-8 text up to 12 MiB.')
    def reject(value):
        raise ValueError(f'invalid JSON constant: {value}')
    data = json.loads(text, parse_constant=reject)
    found = data.get('schema') if isinstance(data, dict) else None
    if step == 'run':
        if found != schema:
            raise ValueError(f'Choose a {schema} document.')
        prepared = SavedExecutionRequest(text, **controls(text))
        receipt = prepared.run()
        return {'engine': engine_info(), 'receipt': receipt,
                'receipt_text': json.dumps(receipt, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + '\n',
                'document_text': prepared.input_json}
    if step != 'open':
        raise ValueError('Unknown saved-input action.')
    if found == schema:
        doc = document_class.loads(text)
        return {'engine': engine_info(), 'kind': 'document', 'document_text': doc.dumps(), 'document': doc.to_dict()}
    if found == 'sipi.execution-receipt/1':
        opened = receipt_open({'action': 'receipt-open', 'text': text}, max_bytes=COMPARISON_MAX_BYTES + 4*1024*1024)
        if opened['input_schema'] != schema:
            raise ValueError(f'This receipt is not for a {schema} input.')
        doc = document_class.from_dict(opened['input'])
        return {**opened, 'kind': 'receipt', 'document_text': doc.dumps(), 'document': doc.to_dict()}
    raise ValueError(f'Choose a {schema} document or a receipt of one.')


def comparison(request):
    """Measured-versus-model comparison (sipi.network-comparison/1): document, run, open."""
    from sipi.network_comparison import NetworkComparisonDocument
    if request.get('action') not in ('comparison-document', 'comparison-run', 'comparison-open'):
        raise ValueError('Unknown comparison action.')
    return saved_input(request, COMPARISON_SCHEMA, NetworkComparisonDocument)


def eye(request):
    """Saved NRZ or PAM4 eye analysis (sipi.eye/1): document, run (its own max_seconds budget), open."""
    from sipi.eye_document import EyeDocument
    if request.get('action') not in ('eye-document', 'eye-run', 'eye-open'):
        raise ValueError('Unknown eye action.')
    return saved_input(request, 'sipi.eye/1', EyeDocument)


def dc_choice(request):
    """The low-frequency handling a time-domain document (sipi.eye/1, sipi.tdr/1) would
    best use for a saved network object, by the engine's own rules and without any
    field solve: "given" when the data start at 0 Hz; "model" when every nested model
    has a 0 Hz response (``sipi.model_dc.with_dc_sample`` accepts it); otherwise
    "extrapolate", with the engine's reason for refusing "model"."""
    from sipi.circuit_document import _GATED, _network_input
    from sipi.model_dc import with_dc_sample, has_surface_conductor
    if set(request) != {'action', 'network'} or not isinstance(request['network'], dict):
        raise ValueError('A dc choice needs only the network object.')
    network = request['network']
    frequency = _network_input(network, admit=_GATED)[2]
    surface = has_surface_conductor(network)
    if frequency[0] == 0:
        return dict(engine=engine_info(), dc='given', reason='data start at 0 Hz', refused=None, surface_conductor=surface)
    try:
        with_dc_sample(network, admit=_GATED)
    except ValueError as error:
        return dict(engine=engine_info(), dc='extrapolate', reason='no 0 Hz sample and no 0 Hz model', refused=str(error), surface_conductor=surface)
    return dict(engine=engine_info(), dc='model', reason='every nested model has a 0 Hz response', refused=None, surface_conductor=surface)


def plane_network_files(result):
    """The bare planes of a sipi.pdn/1 result as a Touchstone text and their Z matrix.

    None when the result holds no plane network (output.plane_network false). The
    numbers are the result's own: the engine's LineNetwork writes the Touchstone text,
    and Z = (I - S0)^-1 (I + S0) R with S0 = R^1/2 S R^-1/2 inverts the power-wave S
    the engine formed from Z at the same references. The receipt is not changed.
    """
    data = result.get('plane_network') if isinstance(result, dict) else None
    if not data:
        return None
    from sipi.network import LineNetwork
    s = np.asarray(data['s']['real'], dtype=float) + 1j * np.asarray(data['s']['imag'], dtype=float)
    ref = np.asarray(data['reference_ohms'], dtype=float)
    net = LineNetwork(np.asarray(data['frequency_hz'], dtype=float), s, ref, tuple(data['port_names']), data['basis'])
    root = np.sqrt(ref)
    s0 = s * root[None, :, None] / root[None, None, :]
    eye = np.eye(len(ref))
    z = np.linalg.solve(eye - s0, (eye + s0) * ref[None, None, :])
    count = len(net.port_names)
    return dict(port_names=list(net.port_names), frequency_hz=net.frequency.tolist(), reference_ohms=ref.tolist(),
                z_ohms=dict(real=z.real.tolist(), imag=z.imag.tolist()),
                touchstone=net.touchstone(), extension=f's{count}p')


def pdn_plane_diagnostics(request):
    """Diagnostic only, not used by the interface: the plane mesh and modes a sipi.pdn/1 run
    builds, so that a test can compare two platforms (workbench/tests/plane-pair-browser.mjs).

    Runs the document as ``sipi run`` does and reads the mesh and modes that run used: SHA-256
    of the node coordinates (little-endian float64) and of the triangles (little-endian
    int64), their counts, and the lowest mode eigenvalues (1/m^2) with the wavenumbers and
    resonance frequencies of the modes below the highest frequency. No receipt is changed.
    """
    import hashlib
    from sipi.pdn import PdnDocument
    if set(request) != {'action', 'text'} or not isinstance(request['text'], str):
        raise ValueError('This request needs only raw text.')
    doc = PdnDocument.loads(request['text'])
    doc.analyze()
    pair = doc.plane_pair
    solved = getattr(pair, '_solved', None)
    if solved is None:
        return {'engine': engine_info(), 'mesh': None, 'modes': None}
    mesh, disc = solved
    lam = np.asarray(disc._modes[1][0]) if disc._modes is not None else np.array([])
    top = float(doc.to_dict()['frequency_hz'][-1])
    resonant = pair.modes(top, mesh=mesh, mode_ratio=doc.to_dict()['solver']['mode_ratio'])
    digest = lambda a, kind: hashlib.sha256(np.ascontiguousarray(a, dtype=kind).tobytes()).hexdigest()
    return {'engine': engine_info(),
            'mesh': dict(nodes=int(mesh.num_nodes), triangles=int(mesh.num_triangles),
                         nodes_sha256=digest(mesh.nodes, '<f8'), triangles_sha256=digest(mesh.triangles, '<i8')),
            'modes': dict(count=int(len(lam)), eigenvalues=lam[:14].tolist(),
                          wavenumbers=np.asarray(resonant.wavenumber).tolist(),
                          frequency_hz=np.asarray(resonant.frequency).tolist())}


def pdn(request):
    """Saved power distribution network (sipi.pdn/1): document, run, open.

    A run, and a reopened receipt, also carry ``plane``: the bare planes' Touchstone
    text and Z (``plane_network_files``) when the result holds the plane network.
    """
    from sipi.pdn import PdnDocument
    if request.get('action') not in ('pdn-document', 'pdn-run', 'pdn-open'):
        raise ValueError('Unknown power delivery action.')
    reply = saved_input(request, 'sipi.pdn/1', PdnDocument, controls=pdn_controls)
    if 'receipt' in reply:
        result = (reply['receipt'].get('execution') or {}).get('result')
    elif reply.get('kind') == 'receipt':
        result = reply.get('result')
    else:
        return reply
    plane = plane_network_files(result)
    return reply if plane is None else {**reply, 'plane': plane}


def ir_drop(request):
    """Saved DC voltage drop: one plane (sipi.ir-drop/1) or layers joined by vias (sipi.ir-drop/2).

    document, run, open; the schema of the document or text picks the version.
    """
    from sipi.ir_drop_document import IRDropDocument, IRDropStackDocument
    if request.get('action') not in ('irdrop-document', 'irdrop-run', 'irdrop-open'):
        raise ValueError('Unknown IR drop action.')
    schema = None
    if isinstance(request.get('document'), dict):
        schema = request['document'].get('schema')
    elif isinstance(request.get('text'), str):
        try:
            data = json.loads(request['text'])
        except ValueError:
            data = None
        if isinstance(data, dict):
            schema = data.get('schema')
            if schema == 'sipi.execution-receipt/1' and isinstance(data.get('request'), dict):
                found = data['request'].get('input')
                schema = found.get('schema') if isinstance(found, dict) else None
    if schema == 'sipi.ir-drop/2':
        return saved_input(request, 'sipi.ir-drop/2', IRDropStackDocument)
    return saved_input(request, 'sipi.ir-drop/1', IRDropDocument)


def decap_selection(request):
    """Saved decoupling capacitor selection (sipi.decap-selection/1): document, run, open."""
    from sipi.decap_selection import DecapSelectionDocument
    if request.get('action') not in ('decap-document', 'decap-run', 'decap-open'):
        raise ValueError('Unknown decap selection action.')
    return saved_input(request, 'sipi.decap-selection/1', DecapSelectionDocument)


COM_MAX_BYTES = 8*1024*1024


def com_controls(text):
    """Request controls of a saved COM estimate: the CLI default input limit when the text
    fits it, otherwise 8 MiB (the Touchstone networks are in the document)."""
    size = len(text.encode('utf-8'))
    if size > COM_MAX_BYTES:
        raise ValueError('COM estimate inputs must be UTF-8 text up to 8 MiB.')
    return dict(max_input_bytes=COMPARISON_DEFAULT_BYTES if size <= COMPARISON_DEFAULT_BYTES else COM_MAX_BYTES,
                max_evaluations=128, diagnostics=[])


def com_estimate(request):
    """Saved COM estimate (sipi.com-estimate/1): document, run (its own max_seconds budget), open."""
    from sipi.com_document import ComEstimateDocument
    if request.get('action') not in ('com-document', 'com-run', 'com-open'):
        raise ValueError('Unknown COM estimate action.')
    return saved_input(request, 'sipi.com-estimate/1', ComEstimateDocument, controls=com_controls)


def tdr(request):
    """Saved TDR/TDT (sipi.tdr/1): document, run (its own max_seconds budget), open."""
    from sipi.tdr_document import TdrDocument
    if request.get('action') not in ('tdr-document', 'tdr-run', 'tdr-open'):
        raise ValueError('Unknown TDR action.')
    return saved_input(request, 'sipi.tdr/1', TdrDocument)

MATERIAL_MAX_BYTES = 200*1024
MATERIAL_MAX_FREQUENCIES = 201


def material_text(data):
    """Canonical text of a dielectric material document (the form saved files use)."""
    return json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)


def material_reply(model, frequency_hz):
    """Canonical document and text of a material, with the engine's sampled values.

    Scalar models (sipi.dielectric/1) return eps_real, eps_imag (εr = ε′ − jε″, so
    eps_imag ≤ 0 for a passive material) and tan_delta = −eps_imag/eps_real at each
    requested frequency; tensor models (/2, /3) return no samples.
    """
    from sipi.dielectric import dielectric_to_dict
    data = dielectric_to_dict(model)
    out = {'engine': engine_info(), 'document': data, 'document_text': material_text(data), 'samples': None}
    if frequency_hz is None or data['schema'] != 'sipi.dielectric/1':
        return out
    if (not isinstance(frequency_hz, list) or not frequency_hz or len(frequency_hz) > MATERIAL_MAX_FREQUENCIES
            or any(isinstance(f, bool) or not isinstance(f, (int, float)) for f in frequency_hz)):
        raise ValueError(f'Material samples need 1 to {MATERIAL_MAX_FREQUENCIES} frequencies in Hz.')
    eps = np.asarray(model.permittivity(np.asarray(frequency_hz, dtype=float)), dtype=complex)
    out['samples'] = {'frequency_hz': [float(f) for f in frequency_hz], 'eps_real': eps.real.tolist(),
                      'eps_imag': eps.imag.tolist(), 'tan_delta': (-eps.imag/eps.real).tolist()}
    return out


def material(request):
    """Dielectric material documents (sipi.dielectric/1, /2, /3) for the web forms.

    material-document: canonical document and text of a document object, sampled at
    optional frequencies (nothing is solved).
    material-open: a saved material file, checked strictly (duplicate keys, nonfinite
    numbers, unknown kinds or fields are refused) and returned in canonical form.
    material-names: the layer and local-region materials of a cross-section document,
    in input order, with their constant eps_r and tan_delta (the keys a line's
    ``materials`` mapping may use).
    """
    from sipi.dielectric import dielectric_from_dict
    action = request.get('action')
    if action == 'material-names':
        if set(request) != {'action', 'document'} or not isinstance(request['document'], dict):
            raise ValueError('Material names need only the cross-section document.')
        section = sipi.CrossSectionDocument.from_dict(request['document']).section
        return {'engine': engine_info(), 'materials': [
            {'name': m.name, 'eps_r': float(m.eps_r), 'tan_delta': float(m.tan_delta)} for m in section.materials]}
    if action == 'material-document':
        if not {'action', 'document'} <= request.keys() or not request.keys() <= {'action', 'document', 'frequency_hz'}:
            raise ValueError('A material document request needs the document and optional frequencies.')
        return material_reply(dielectric_from_dict(request['document']), request.get('frequency_hz'))
    if action == 'material-open':
        if not {'action', 'text'} <= request.keys() or not request.keys() <= {'action', 'text', 'frequency_hz'}:
            raise ValueError('Opening a material needs only raw text and optional frequencies.')
        text = request['text']
        if not isinstance(text, str) or len(text.encode('utf-8')) > MATERIAL_MAX_BYTES:
            raise ValueError('Material files must be UTF-8 text up to 200 KiB.')
        from sipi._validation import _json_loads
        from sipi.document import _unique_object

        def reject(value):
            raise ValueError(f'nonfinite JSON number: {value}')
        data = _json_loads(text, object_pairs_hook=_unique_object, parse_constant=reject)
        if not isinstance(data, dict) or not str(data.get('schema', '')).startswith('sipi.dielectric/'):
            raise ValueError('Choose a sipi.dielectric material file.')
        return material_reply(dielectric_from_dict(data), request.get('frequency_hz'))
    raise ValueError('Unknown material action.')


TABLE_MAX_BYTES = 262144                 # the `sipi table` default --max-input-bytes
IBIS_MAX_BYTES = 8*1024*1024


def _text_request(request, keys, *, limit, what):
    """The raw-text field of a request with only the given optional keys."""
    if not {'action', 'text'} <= request.keys() or not request.keys() <= {'action', 'text', *keys}:
        raise ValueError(f'{what} needs raw text' + (f' and optional {", ".join(sorted(keys))}' if keys else '') + '.')
    text = request['text']
    if not isinstance(text, str) or len(text.encode('utf-8')) > limit:
        raise ValueError(f'{what} must be UTF-8 text up to {limit // 1024} KiB.')
    return text


def table(request):
    """`sipi table` in the web: the same functions as the CLI, CSV only.

    table-import: a stackup/1 CSV -> the canonical input JSON (`sipi table import`).
    table-export: an input JSON -> a stackup/1 CSV (`sipi table export`, same units options).
    table-results: a `sipi run` receipt -> result/1 CSV (`sipi table results`, optional section).
    table-ipc2581: an IPC-2581 stackup -> a stackup/1 draft (`sipi table ipc2581`), with the
    items it did not use and the values it is missing (the CLI's stderr lines).
    The texts equal the CLI output without its trailing newline (import) or exactly (tables,
    which end with CRLF). .xlsx is not offered: it needs openpyxl, which the browser lacks.
    """
    from sipi import table_exchange
    action = request.get('action')
    if action == 'table-import':
        text = _text_request(request, set(), limit=TABLE_MAX_BYTES, what='A stackup table')
        return {'engine': engine_info(), 'document_text': table_exchange.stackup_table_to_json(text)}
    if action == 'table-export':
        text = _text_request(request, {'length_unit', 'frequency_unit', 'layer_order'}, limit=TABLE_MAX_BYTES, what='An input document')
        options = {k: request[k] for k in ('length_unit', 'frequency_unit', 'layer_order') if k in request}
        return {'engine': engine_info(), 'table_text': table_exchange.json_to_stackup_table(text, **options)}
    if action == 'table-results':
        text = _text_request(request, {'section'}, limit=COMPARISON_MAX_BYTES + 4*1024*1024, what='A receipt')
        section = request.get('section')
        if section is not None and not isinstance(section, str):
            raise ValueError('The section must be a table name.')
        out = {'engine': engine_info(), 'table_text': table_exchange.receipt_to_result_table(text, section=section)}
        if section is None:
            out['sections'] = sorted(table_exchange.read_result_table(out['table_text']))
        return out
    if action == 'table-ipc2581':
        text = _text_request(request, {'stackup', 'length_unit'}, limit=TABLE_MAX_BYTES, what='An IPC-2581 file')
        from sipi.stackup_formats import read_ipc2581_stackup
        stackup = read_ipc2581_stackup(text.encode('utf-8'), stackup=request.get('stackup'))
        return {'engine': engine_info(), 'table_text': stackup.to_table(length_unit=request.get('length_unit', 'um')),
                'unsupported': list(stackup.unsupported), 'missing': list(stackup.missing)}
    raise ValueError('Unknown table action.')


def _finite(value):
    """JSON-safe number or None (IBIS NA)."""
    if value is None:
        return None
    value = float(value)
    return value if math.isfinite(value) else None


def _triple(values):
    return None if values is None else [_finite(v) if not isinstance(v, str) else v for v in values]


def ibis(request):
    """IBIS buffer data (sipi.ibis) in the web: read, summarize and draft; nothing is simulated.

    ibis-open: the file's version, header, components (package values and pins), models (type,
    numeric parameters, ranges, V-I tables present, edge times and output resistance per
    corner where they exist) and the keywords it does not read.
    ibis-tx: `eye_tx_draft` for a model, corner, source and edge (a sipi.eye/1 tx fragment).
    ibis-package: `package_draft` for a component (optional pin and model), canonical text of the
    sipi.network-assembly/1 it returns, and its review notes.
    """
    from sipi.ibis import CORNERS, edge_times, eye_tx_draft, loads_ibis, output_resistance, package_draft
    action = request.get('action')
    keys = {'ibis-open': set(), 'ibis-tx': {'model', 'corner', 'source', 'edge'},
            'ibis-package': {'component', 'frequency_hz', 'pin', 'model', 'corner', 'z_ref'}}
    if action not in keys:
        raise ValueError('Unknown IBIS action.')
    text = _text_request(request, keys[action], limit=IBIS_MAX_BYTES, what='An IBIS file')
    data = loads_ibis(text)
    if action == 'ibis-tx':
        model = data.models.get(request.get('model'))
        if model is None:
            raise ValueError(f'The file has no model {request.get("model")!r}.')
        draft = eye_tx_draft(model, request.get('corner', 'typ'), request.get('source', 'ramp'), request.get('edge', 'rise'))
        return {'engine': engine_info(), **draft}
    if action == 'ibis-package':
        frequency = request.get('frequency_hz')
        if (not isinstance(frequency, list) or not frequency or len(frequency) > 5001
                or any(isinstance(f, bool) or not isinstance(f, (int, float)) for f in frequency)):
            raise ValueError('The package draft needs 1 to 5001 frequencies in Hz.')
        options = {k: request[k] for k in ('pin', 'model', 'corner', 'z_ref') if k in request}
        draft = package_draft(data, request.get('component'), frequency, **options)
        from sipi.assembly_document import NetworkAssemblyDocument
        doc = NetworkAssemblyDocument.from_dict(draft['document'])
        return {'engine': engine_info(), 'status': draft['status'], 'review': draft['review'],
                'document': doc.to_dict(), 'document_text': doc.dumps()}
    models = {}
    for name, model in data.models.items():
        entry = dict(model_type=model.model_type,
                     parameters={k: (v if isinstance(v, str) else _triple(v)) for k, v in model.parameters.items()},
                     ranges={k: _triple(v) for k, v in model.ranges.items()}, vi_tables=sorted(model.vi),
                     ramp=model.ramp is not None, waveforms=[w['kind'] for w in model.waveforms], corners={})
        for corner in CORNERS:
            row = {}
            try:
                times = edge_times(model, corner)
                row['edges'] = dict(ramp_rise_s=times['ramp']['rise'], ramp_fall_s=times['ramp']['fall'],
                                    r_load_ohm=times['ramp']['r_load'],
                                    waveforms=[dict(kind=w['kind'], fixture=w['fixture'], t20_80_s=w['t20_80_s'])
                                               for w in times['waveforms']])
            except ValueError as error:
                row['edges_error'] = str(error)
            for table_name in ('Pulldown', 'Pullup'):
                if table_name in model.vi:
                    try:
                        row[f'{table_name.lower()}_ohm'] = output_resistance(model, table_name, corner)
                    except ValueError as error:
                        row[f'{table_name.lower()}_error'] = str(error)
            entry['corners'][corner] = row
        models[name] = entry
    components = {name: dict(manufacturer=part.manufacturer, package={k: _triple(v) for k, v in part.package.items()},
                             pins=[dict(pin=p.pin, signal=p.signal, model=p.model, r_pin=_finite(p.r_pin),
                                        l_pin=_finite(p.l_pin), c_pin=_finite(p.c_pin)) for p in part.pins])
                  for name, part in data.components.items()}
    return {'engine': engine_info(), 'version': data.version, 'header': dict(data.header),
            'components': components, 'models': models,
            'unsupported': [dict(keyword=k, line=line, count=n) for k, line, n in data.unsupported]}


def engine_info():
    out = {'sipi': sipi.__version__}
    for directory in (Path(__file__).resolve().parent / 'ui', Path(__file__).resolve().parent.parent / 'ui'):
        path = directory / 'build-info.json'
        if path.is_file():
            out['build'] = json.loads(path.read_text(encoding='utf-8'))
            break
    return out


def document(request):
    if 'document_text' in request:
        return sipi.CrossSectionDocument.loads(request['document_text'])
    if 'document' in request:
        return sipi.CrossSectionDocument.from_dict(request['document'])
    name = request.get('template')
    factory = tool_factory(name) if isinstance(name, str) else None
    if factory is None:
        raise ValueError('Choose a supported cross-section template.')
    parameters = request.get('parameters')
    if not isinstance(parameters, dict):
        raise ValueError('Template parameters must be an object.')
    section = factory(**parameters)
    # Persist the actual settings, including defaults, in every saved design.
    mesh = section.mesh_settings(**request.get('mesh', {}))
    return sipi.CrossSectionDocument(section, mesh=mesh)


def serialize_line(line, *, forward_pair=False):
    out = {name: getattr(line, name).tolist() for name in ('C', 'C0', 'L', 'C_loss')}
    out.update(names=list(line.names), G_1GHz=line.G(1e9).tolist())
    if forward_pair:
        if len(line.names) != 2:
            raise ValueError('A forward differential launch requires exactly two signals.')
        out.update(z_diff_forward=line.z_diff_forward, forward_launch=dict(
            quantity='z_diff_forward', condition='Icommon=0; I=[Idiff,-Idiff]',
            model='real lossless forward diagnostic from L and Re(C); excludes R and C_loss'))
    elif len(line.names) == 1:
        out.update(z0=line.z0, eps_eff=line.eps_eff, delay=line.delay)
    elif len(line.names) == 2:
        try:
            out.update(line.even_odd())
        except ValueError as error:
            # A valid asymmetric pair still has C/L/G and a full network.
            # Do not manufacture symmetric modal impedances for that geometry.
            out['scalar_summary_unavailable'] = str(error)
    else:
        out['scalar_summary_unavailable'] = 'Scalar summaries require one signal or a symmetric pair.'
    return out



def network_settings(value):
    if not isinstance(value, dict) or set(value) != {'start_hz', 'stop_hz', 'points', 'length', 'resistance', 'z_ref'}:
        raise ValueError('Network settings need frequency bounds, points, length, resistance and z_ref.')
    for key in ('start_hz', 'stop_hz', 'length', 'resistance', 'z_ref'):
        v = value[key]
        if isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v):
            raise ValueError(f'{key} must be finite and real.')
    if not 0 <= value['start_hz'] < value['stop_hz'] <= 1e12:
        raise ValueError('Use increasing frequencies between 0 and 1 THz; check quasi-TEM validity separately.')
    if type(value['points']) is not int or not 2 <= value['points'] <= 201:
        raise ValueError('Use 2 to 201 frequency points.')
    if not 0 <= value['length'] <= 100 or value['resistance'] < 0 or value['z_ref'] <= 0:
        raise ValueError('Use length 0 to 100 m, resistance >= 0 and reference impedance > 0.')
    return dict(value)


def serialize_network(line, settings):
    count = len(line.names)
    f = np.linspace(settings['start_hz'], settings['stop_hz'], settings['points'])
    net = sipi.quasistatic_network(line, f, length=settings['length'],
        R=np.eye(count)*settings['resistance'], z_ref=settings['z_ref'])
    out = dict(settings=settings, frequency=net.frequency.tolist(),
               ports=list(net.port_names), z_ref=net.z_ref.tolist(),
               real=net.s.real.tolist(), imag=net.s.imag.tolist(),
               touchstone=net.touchstone(), extension=f's{2*count}p',
               model='constant diagonal series R; extracted C/L and constant-tangent G(f)')
    plotted = net
    if count == 2:
        plotted = net.mixed_mode()
        out['mixed'] = dict(ports=list(plotted.port_names), z_ref=plotted.z_ref.tolist(),
                            real=plotted.s.real.tolist(), imag=plotted.s.imag.tolist())
        out['crosstalk'] = dict(
            excitation='near conductor 1; every other port terminated in z_ref',
            next_ports=[2, 1], fext_ports=[4, 1],
            next_db=(20*np.log10(np.maximum(np.abs(net.s[:, 1, 0]), 1e-15))).tolist(),
            fext_db=(20*np.log10(np.maximum(np.abs(net.s[:, 3, 0]), 1e-15))).tolist())
    # Positive loss in dB; display floor is explicit, exported S is never clipped.
    out['transmission'] = 'Sdd21' if count == 2 else 'S21'
    out['insertion_loss_db'] = (-20*np.log10(np.maximum(np.abs(plotted.s[:, 1, 0]), 1e-15))).tolist()
    out['return_loss_db'] = (-20*np.log10(np.maximum(np.abs(plotted.s[:, 0, 0]), 1e-15))).tolist()
    out['phase_deg'] = np.angle(plotted.s[:, 1, 0], deg=True).tolist()
    return out


def study_variables(template, parameters):
    """Template inputs a quick study may vary (the workbench forms' reviewed set)."""
    if template in CATALOG_TOOLS:
        # Physical lengths and permittivities; loss tangents and the open box stay fixed.
        from inspect import signature
        from sipi._template_registry import _TEMPLATES as registry
        return {p for p in signature(registry[template]).parameters
                if not p.endswith('tan_delta') and p not in ('box_width', 'air_height', 'lower_air_height')}
    allowed = {'width', 'top_width', 'substrate_height', 'plane_spacing', 'thickness',
               'gap', 'ground_gap', 'ground_width', 'eps_r', 'coating_thickness', 'coating_height', 'coating_eps_r'}
    if template in ('coupled_stripline', 'offset_stripline', 'coplanar_stripline', 'coupled_coplanar_stripline') and parameters.get('trace_height') is not None:
        allowed.add('trace_height')
    if template in ('broadside_stripline', 'layered_broadside_stripline'):
        allowed.add('offset')
    if template in ASYMMETRIC_PAIR_TEMPLATES:
        allowed.update(('left_width', 'right_width', 'left_thickness', 'right_thickness',
                        'left_top_width', 'right_top_width'))
    if template in LAYERED_SURFACE_TEMPLATES or template in ('layered_stripline', 'coupled_layered_stripline', 'layered_coplanar_stripline', 'coupled_layered_coplanar_stripline'):
        allowed.update(('lower_height', 'upper_height', 'lower_eps_r', 'upper_eps_r'))
    if template in EXTENDED_TEMPLATES or template in LAYERED_SURFACE_TEMPLATES:
        allowed.update(('ground_thickness', 'trace_height', 'lower_height', 'upper_height', 'lower_eps_r', 'upper_eps_r', 'gap_eps_r'))
    return allowed


def study_documents(request, nominal):
    """Validate all sampled inputs before any solve; independent bounded inputs."""
    if 'document' in request or 'document_text' in request:
        raise ValueError('Choose a template before running a parameter study.')
    settings = request.get('study')
    if not isinstance(settings, dict) or set(settings) != {'mode', 'variables', 'points', 'seed'}:
        raise ValueError('Study needs mode, variables, points and seed.')
    mode, variables = settings['mode'], settings['variables']
    if mode not in ('sweep', 'corners', 'monte_carlo'):
        raise ValueError('Choose sweep, corners or monte_carlo.')
    if not isinstance(variables, list) or not 1 <= len(variables) <= (1 if mode == 'sweep' else 2):
        raise ValueError('Use one sweep variable or one/two tolerance variables.')
    if type(settings['points']) is not int or not 2 <= settings['points'] <= 32:
        raise ValueError('Use 2 to 32 study samples.')
    if type(settings['seed']) is not int or not 0 <= settings['seed'] < 2**32:
        raise ValueError('Seed must be an integer from 0 through 4294967295.')
    parameters = request['parameters']
    allowed = study_variables(request['template'], parameters)
    names, low, high = [], [], []
    for variable in variables:
        if not isinstance(variable, dict) or set(variable) != {'parameter', 'lower', 'upper'}:
            raise ValueError('Each variable needs parameter, lower and upper.')
        name = variable['parameter']
        if not isinstance(name, str) or name not in allowed or name not in parameters or name in names:
            raise ValueError('Study variables must be distinct, supported template inputs.')
        lower, upper = variable['lower'], variable['upper']
        if any(isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v) for v in (lower, upper)) or lower >= upper:
            raise ValueError('Study bounds must be finite and strictly increasing.')
        names.append(name); low.append(lower); high.append(upper)
    if mode == 'sweep':
        samples = np.linspace(low, high, settings['points'])
    elif mode == 'corners':
        samples = np.asarray(list(product(*zip(low, high))), dtype=float)
    else:
        rng = np.random.Generator(np.random.PCG64(settings['seed']))
        samples = rng.uniform(low, high, size=(settings['points'], len(names)))
    # Validate the entire bounds box as well as sampled inputs. No resampling
    # around physically invalid inputs or silently discarding failed samples.
    factory = tool_factory(request['template'])
    for corner in product(*zip(low, high)):
        factory(**{**parameters, **dict(zip(names, corner))})
    documents = []
    for sample in samples:
        values = dict(zip(names, map(float, sample)))
        section = factory(**{**parameters, **values})
        documents.append((values, sipi.CrossSectionDocument(section, mesh=nominal.mesh_options)))
    cleaned = dict(mode=mode, variables=[dict(v) for v in variables], points=len(samples),
                   seed=settings['seed'], generator='PCG64' if mode == 'monte_carlo' else None,
                   distribution='independent uniform' if mode == 'monte_carlo' else None)
    return cleaned, documents


def execute_study(request, nominal):
    settings, documents = study_documents(request, nominal)
    quantity = catalog_quantity(request['template'])
    rows = []
    for values, doc in documents:
        row = dict(parameters=values, document=doc.to_dict())
        try:
            line = serialize_line(doc.analyze(), forward_pair=quantity == 'z_diff_forward')
            value = line[quantity]
            if not math.isfinite(value) or value <= 0:
                raise ValueError('Solver returned an invalid study impedance.')
            row.update(status='complete', impedance=value, line=line)
        except Exception as error:
            row.update(status='error', error=str(error), error_type=type(error).__name__)
        rows.append(row)
    failed = sum(row['status'] != 'complete' for row in rows)
    summary = None
    if not failed:
        z = np.array([row['impedance'] for row in rows])
        summary = dict(minimum=float(z.min()), maximum=float(z.max()), mean=float(z.mean()),
                       sample_std=float(z.std(ddof=1)))
    return dict(schema='sipi.parameter-study/1', status='incomplete' if failed else 'complete',
                engine=dict(sipi=sipi.__version__, numpy=np.__version__), template=request['template'],
                nominal_parameters=dict(request['parameters']), nominal_document=nominal.to_dict(),
                settings=settings, quantity=quantity, rows=rows, failed=failed, summary=summary,
                mesh_policy='fixed resolved nominal mesh; no per-sample refinement check')


# Two automatic search-mesh policies take the measured candidate "far x2, edge x2" of
# tools/width_search/results/meshes.json (edge_size and far_size twice as large). Requests
# with an explicit mesh (a reopened document) are never changed.
#
# COARSER_SEARCH_MESH: always. The refined check of the earlier search mesh exceeded the
# 300,000-point limit at every measured width (0.1, 0.3, 0.6 mm) for the first five, and
# only at 0.6 mm for coated_microstrip (added by a user decision; with the coarser mesh it
# completed a 50 ohm search in 67 s instead of 143 s).
COARSER_SEARCH_MESH = frozenset((
    'grounded_coplanar', 'layered_grounded_coplanar', 'coupled_layered_grounded_coplanar',
    'asymmetric_coupled_coated_grounded_coplanar', 'asymmetric_coupled_coated_unbacked_coplanar',
    'coated_microstrip'))
# COARSER_ON_POINT_LIMIT: search on the earlier (finer) mesh, and run the search once more
# on the coarser mesh only when its refined check stops at the point limit (user decision,
# 2026-11-30). For coupled_coated_unbacked_coplanar the two trouble regions do not overlap:
# the finer mesh exceeds the point limit only near 0.6 mm, while the coarser mesh's
# refinement shift exceeds the 0.25 ohm search room below about 0.25 mm (0.10 mm +0.399,
# 0.15 +0.307, 0.20 +0.268, 0.25 +0.250, 0.30 +0.224, 0.60 +0.169 ohm; a 140 ohm search that
# passed on the finer mesh failed on the coarser one).
# For the coupled layered grounded pair even its normal x2 search mesh can exceed
# the refined point budget with finite copper. Retry relative to that first mesh.
COARSER_ON_POINT_LIMIT = frozenset(('coupled_coated_unbacked_coplanar', 'coupled_layered_grounded_coplanar'))


def coarser_mesh(mesh):
    """The measured coarser candidate of an automatic search mesh."""
    return dict(mesh, edge_size=mesh['edge_size'] * 2, far_size=mesh['far_size'] * 2)


# REFINED_ROOT: a search on the automatic mesh whose refined check misses the tolerance
# corrects the value on the refined mesh (seek_impedance refinement policy 'root', three
# refined steps at most) instead of failing (user decision, 2026-12-04). A search whose
# refined check passes is unchanged. The answer then meets the tolerance on the refined
# mesh (basis 'refined'); its search-mesh impedance is reported but need not. Requests with
# an explicit mesh (a reopened document) keep the policy they name, 'check' when none.
REFINED_ROOT = {'policy': 'root', 'max_refined_evaluations': 3}


def design_inputs(request, doc):
    settings = request.get('design', {})
    if not isinstance(settings, dict) or not {'bounds', 'target'} <= settings.keys() or not settings.keys() <= {'bounds', 'target', 'variable', 'tolerance', 'search_tolerance', 'refinement'}:
        raise ValueError('A width target needs bounds, target and supported search options.')
    choices = search_variables(request['template'])
    # Any variable other than width is named explicitly (unequal pairs; broadside catalog pairs).
    asymmetric = choices != ['width']
    variable = 'width'
    if asymmetric:
        if not isinstance(settings, dict) or not {'bounds', 'target', 'variable'} <= settings.keys() or not settings.keys() <= {'bounds', 'target', 'variable', 'tolerance', 'search_tolerance', 'refinement'}:
            raise ValueError('An unequal pair target needs bounds, target and an explicit width variable.')
        variable = settings['variable']
        if variable not in choices:
            raise ValueError(f'Select {" or ".join(choices)} for an unequal pair target.')
    params = dict(request['parameters'])
    factory = tool_factory(request['template'])
    # A validated catalog template uses its form analogue's automatic mesh policy.
    policy = CATALOG_TOOLS.get(request['template'], request['template'])
    mesh = request.get('mesh')
    if mesh is None:
        mesh = doc.section.mesh_settings()
        if policy.startswith('asymmetric_coupled_conformal_coated_') and 'coplanar' in policy or policy in ('conformal_coated_unbacked_coplanar', 'coupled_conformal_coated_unbacked_coplanar', 'conformal_coated_grounded_coplanar', 'coupled_conformal_coated_grounded_coplanar'):
            mesh['edge_size'] *= 10
        elif policy == 'asymmetric_coupled_conformal_coated_microstrip' or policy in ('conformal_coated_microstrip', 'coupled_conformal_coated_microstrip'):
            # Start at feature/20 instead of the factory's feature/100.
            # The separate refined solve and residual gates remain required.
            mesh['edge_size'] *= 5
        mesh['far_size'] /= 4
        # These defaults already resolve finite ground gaps or coating.
        # Keep their edge/growth settings before the mandatory independent
        # refinement; pre-refining both again can exceed the point budget.
        if policy in ASYMMETRIC_PAIR_TEMPLATES or policy in ('coplanar_stripline', 'coupled_coplanar_stripline', 'layered_coplanar_stripline', 'coupled_layered_coplanar_stripline'):
            # Resolve buried conductor edges without halving growth twice.
            # The separate refinement and residual gates still apply.
            mesh['edge_size'] /= 2
        elif policy not in ('conformal_coated_unbacked_coplanar', 'coupled_conformal_coated_unbacked_coplanar', 'conformal_coated_grounded_coplanar', 'coupled_conformal_coated_grounded_coplanar', 'conformal_coated_microstrip', 'coupled_conformal_coated_microstrip', 'unbacked_coplanar', 'coupled_unbacked_coplanar', 'coated_unbacked_coplanar', 'coupled_coated_unbacked_coplanar', 'coupled_grounded_coplanar', 'coupled_coated_microstrip', 'coated_grounded_coplanar', 'coupled_coated_grounded_coplanar'):
            mesh['edge_size'] /= 4
            mesh['grade'] /= 2
        if policy in COARSER_SEARCH_MESH:
            mesh = coarser_mesh(mesh)
    search_options = {}
    if not asymmetric and 'variable' in settings and settings['variable'] != 'width':
        raise ValueError('This target searches width only.')
    if 'search_tolerance' not in settings:
        tolerance = settings.get('tolerance', 0.1)
        if (isinstance(tolerance, bool) or not isinstance(tolerance, Real)
                or not math.isfinite(tolerance) or tolerance <= 0):
            raise ValueError('tolerance must be a positive finite real number')
        # Every template: stop the search at half the tolerance, so a refined check that
        # moves by up to tolerance / 2 still passes. Final acceptance is unchanged. A
        # request that names its search tolerance (a reopened document) keeps it.
        search_options['search_tolerance'] = tolerance / 2
    if 'search_tolerance' in settings:
        value = settings['search_tolerance']
        if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value) or not 0 < value <= settings.get('tolerance', .1):
            raise ValueError('search_tolerance must be positive and no greater than tolerance')
        search_options['search_tolerance'] = value
    if 'refinement' in settings:
        # A reopened document keeps the refinement policy it was saved with.
        from sipi.design import _refinement
        policy, count = _refinement(settings['refinement'])
        search_options['refinement'] = ({'policy': 'check'} if policy == 'check'
                                         else {'policy': 'root', 'max_refined_evaluations': count})
    elif request.get('mesh') is None:
        search_options['refinement'] = dict(REFINED_ROOT)
    return settings, asymmetric, variable, params, factory, mesh, search_options


def saved_controls(request):
    """Save or reopen quick-analysis inputs without performing a field solve."""
    from sipi.design_document import ImpedanceDesignDocument
    from sipi.study import ImpedanceStudyDocument
    from sipi.template_document import TemplateSectionDocument
    from sipi.quasistatic_line_document import QuasistaticLineDocument
    action = request['action']
    kind, operation = action.split('-')
    classes = dict(design=ImpedanceDesignDocument, study=ImpedanceStudyDocument,
                   network=QuasistaticLineDocument)
    if operation == 'open':
        if set(request) != {'action', 'text'} or not isinstance(request['text'], str) or len(request['text'].encode('utf-8')) > 200*1024:
            raise ValueError('Opening analysis inputs needs only UTF-8 text up to 200 KiB.')
        saved = classes[kind].loads(request['text'])
        data = saved.to_dict()
        if kind == 'network':
            editable = saved.section
            if not isinstance(editable, TemplateSectionDocument):
                raise ValueError('Use Saved analysis for a network with explicit geometry.')
            frequency = np.array(data['frequency_hz'])
            if len(frequency) < 2 or not np.array_equal(frequency, np.linspace(frequency[0], frequency[-1], len(frequency))):
                raise ValueError('Use Saved analysis for a nonuniform or single frequency grid.')
            controls = network_settings(dict(start_hz=float(frequency[0]), stop_hz=float(frequency[-1]),
                points=len(frequency), length=data['length_m'], resistance=data['resistance_ohm_per_m'], z_ref=data['reference_ohms']))
            template, parameters, mesh = editable.template, editable.parameters, editable.mesh_options
        else:
            if data.get('fixed_pitch_m') is not None or data.get('fixed_plane_spacing_m') is not None or 'material_evaluation' in data:
                raise ValueError('Use Saved analysis for constrained or material-dependent inputs.')
            template, parameters, mesh = data['template'], data['parameters'], data['mesh']
            if template not in TEMPLATES:
                raise ValueError('Use Saved analysis for a template without an editable form.')
            quantity = 'z_diff_forward' if template in FORWARD_PAIR_TEMPLATES else 'z_diff' if template in PAIR_TEMPLATES else 'z0'
            if data['quantity'] != quantity:
                raise ValueError('Use Saved analysis for this impedance quantity.')
            if kind == 'design':
                if data['max_evaluations'] != 32:
                    raise ValueError('Use Saved analysis for a different target evaluation budget.')
                controls = dict(bounds=data['bounds'], target=data['target_ohm'], tolerance=data['tolerance_ohm'])
                variable = data['variable']
                if template in ASYMMETRIC_PAIR_TEMPLATES:
                    controls['variable'] = variable
                elif variable != 'width':
                    raise ValueError('The quick target searches width only; use Saved analysis.')
                # Version 1 explicitly restores its original search threshold.
                controls['search_tolerance'] = data.get('search_tolerance_ohm', data['tolerance_ohm'])
                # Versions 5 and 6 restore their refinement policy; earlier versions check only.
                if 'refinement' in data:
                    controls['refinement'] = dict(data['refinement'])
            else:
                sampling = data['sampling']; mode = {'sweep':'sweep','corners':'corners','uniform':'monte_carlo'}.get(sampling['kind'])
                if mode is None:
                    raise ValueError('Use Saved analysis for this sampling distribution.')
                controls = dict(mode=mode, points=sampling.get('count', 2), seed=sampling.get('seed', 0),
                    variables=[dict(parameter=v['name'], lower=v['lower'], upper=v['upper']) for v in sampling['variables']])
        if template not in TEMPLATES:
            raise ValueError('Use Saved analysis for a template without an editable form.')
        candidate = dict(action=kind, template=template, parameters=parameters, mesh=dict(mesh), **{kind:controls})
        doc = document(candidate)
        if kind == 'design': design_inputs(candidate, doc)
        elif kind == 'study': study_documents(candidate, doc)
        return dict(engine=engine_info(), document_text=saved.dumps(), template=template,
                    parameters=parameters, document=doc.to_dict(), **{kind:controls})

    required = {'action', 'template', 'parameters', kind}
    if not required <= request.keys() or not request.keys() <= required | {'mesh'}:
        raise ValueError('Saving analysis inputs requires a template, parameters and explicit controls.')
    doc = document(request)
    # Same as the forms' sets for their 48 templates (test_catalog); also covers CATALOG_TOOLS.
    quantity = catalog_quantity(request['template'])
    if kind == 'design':
        settings, _, variable, params, _, mesh, search = design_inputs(request, doc)
        saved = ImpedanceDesignDocument(request['template'], params, variable=variable,
            bounds=settings['bounds'], target=settings['target'], quantity=quantity,
            tolerance=settings.get('tolerance', .1), max_evaluations=32, mesh=mesh,
            **{'search_tolerance':settings.get('tolerance', .1), **search})
    elif kind == 'study':
        settings, _ = study_documents(request, doc)
        mode = settings['mode']
        sampling = dict(kind={'sweep':'sweep','corners':'corners','monte_carlo':'uniform'}[mode],
            variables=[dict(name=v['parameter'], lower=v['lower'], upper=v['upper']) for v in settings['variables']])
        if mode != 'corners': sampling['count'] = settings['points']
        if mode == 'monte_carlo': sampling['seed'] = settings['seed']
        saved = ImpedanceStudyDocument(request['template'], request['parameters'],
            sampling=sampling, quantity=quantity, mesh=doc.mesh_options)
    else:
        settings = network_settings(request['network'])
        editable = TemplateSectionDocument(request['template'], request['parameters'], mesh=doc.mesh_options, schema='sipi.template-section/1')
        saved = QuasistaticLineDocument(editable, np.linspace(settings['start_hz'], settings['stop_hz'], settings['points']),
            resistance=settings['resistance'], length=settings['length'], z_ref=settings['z_ref'])
    return dict(engine=engine_info(), document=doc.to_dict(), document_text=saved.dumps())


def edit_project(request):
    """Transform a bounded project snapshot without running or saving it."""
    from sipi.project import SavedProject
    from sipi.execution_request import SavedExecutionRequest
    action = request['action']
    keys = {
        'project-create': ({'action', 'text', 'project_id', 'design_id', 'title', 'label'}, {'controls'}),
        'project-open': ({'action', 'project_text'}, set()),
        'project-duplicate': ({'action', 'project_text', 'source_id', 'design_id', 'label'}, set()),
        'project-update': ({'action', 'project_text', 'design_id', 'text'}, {'controls', 'label'}),
        'project-attach': ({'action', 'project_text', 'design_id', 'record_text', 'select'}, set()),
        'project-select': ({'action', 'project_text', 'design_id', 'run_id'}, set()),
        'project-remove-record': ({'action', 'project_text', 'design_id', 'run_id'}, set()),
        'project-record': ({'action', 'project_text', 'design_id', 'run_id'}, set()),
    }
    required, optional = keys[action]
    if not required <= request.keys() or not request.keys() <= required | optional:
        raise ValueError('Project operation has missing or unsupported options.')
    encoded = json.dumps(request, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    if len(encoded.encode('utf-8')) > 256*1024:
        raise ValueError('Encoded project request exceeds 256 KiB.')
    if 'label' in request and not isinstance(request['label'], str):
        raise ValueError('Design label must be text.')
    if action != 'project-create':
        project = SavedProject.loads(request['project_text'], max_project_bytes=200*1024)
    if action == 'project-record':
        from sipi.execution_record import SavedExecutionRecord
        design = project.design(request['design_id'])
        run_id = request['run_id']
        if not isinstance(run_id, str):
            raise ValueError('run_id must identify a record in this design.')
        raw = next((item for item in design['records'] if item['run_id'] == run_id), None)
        if raw is None:
            raise ValueError('run_id is not in this design.')
        record = SavedExecutionRecord.from_dict(raw, max_record_bytes=200*1024)
        return {'engine': engine_info(), 'record_text': record.dumps(),
                'selected': design['selected_run_id'] == run_id,
                'matches_current': record.prepare().request_id == project.prepare(request['design_id']).request_id}
    if action in ('project-create', 'project-update'):
        text = request['text']
        if not isinstance(text, str) or len(text.encode('utf-8')) > 200*1024:
            raise ValueError('Design input must be UTF-8 text up to 200 KiB.')
        defaults = (project.prepare(request['design_id']).controls if action == 'project-update'
                    else dict(max_input_bytes=200*1024, max_evaluations=128, diagnostics=[]))
        controls = request.get('controls', defaults)
        if not isinstance(controls, dict) or set(controls) != {'max_input_bytes', 'max_evaluations', 'diagnostics'}:
            raise ValueError('Project controls need exactly byte limit, evaluation limit and diagnostics.')
        prepared = SavedExecutionRequest(text, **controls)
        if action == 'project-create':
            project = SavedProject(prepared, project_id=request['project_id'],
                design_id=request['design_id'], title=request['title'], label=request['label'],
                max_project_bytes=200*1024)
        else:
            project = project.update_design(request['design_id'], prepared, label=request.get('label'))
    elif action == 'project-duplicate':
        project = project.duplicate_design(request['source_id'], request['design_id'], request['label'])
    elif action == 'project-attach':
        from sipi.execution_record import SavedExecutionRecord
        record = SavedExecutionRecord.loads(request['record_text'], max_record_bytes=200*1024)
        project = project.attach_record(request['design_id'], record, select=request['select'])
    elif action == 'project-select':
        project = project.select_record(request['design_id'], request['run_id'])
    elif action == 'project-remove-record':
        project = project.remove_record(request['design_id'], request['run_id'])
    return {'engine': engine_info(), 'project_text': project.dumps()}


def execute(request, *, record_provider=None):
    if isinstance(request, dict) and request.get('action') in ('design-document', 'design-open', 'study-document', 'study-open', 'network-document', 'network-open'):
        return saved_controls(request)
    if not isinstance(request, dict):
        raise ValueError('Request must be a JSON object.')
    action = request.get('action')
    if action in ('saved-receipt', 'saved-record'):
        from sipi.execution_request import SavedExecutionRequest
        if not {'action', 'text'} <= request.keys() or not request.keys() <= {'action', 'text', 'controls'}:
            raise ValueError('Receipt execution needs text and optional complete controls.')
        encoded = json.dumps(request, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
        if len(encoded.encode('utf-8')) > 256*1024:
            raise ValueError('Encoded receipt request exceeds 256 KiB.')
        text = request['text']
        if not isinstance(text, str) or len(text.encode('utf-8')) > 200*1024:
            raise ValueError('Saved input must be UTF-8 text up to 200 KiB.')
        controls = request.get('controls', dict(max_input_bytes=200*1024,
                                               max_evaluations=128, diagnostics=[]))
        if not isinstance(controls, dict) or set(controls) != {'max_input_bytes', 'max_evaluations', 'diagnostics'}:
            raise ValueError('Receipt controls need exactly byte limit, evaluation limit and diagnostics.')
        prepared = SavedExecutionRequest(text, **controls)
        if prepared.max_evaluations > 128:
            raise ValueError('This workbench accepts at most 128 evaluations per request.')
        if action == 'saved-record':
            if record_provider is not None:
                if not callable(record_provider):
                    raise ValueError('The host record provider must be callable.')
                return {'engine': engine_info(), **record_provider(prepared)}
            if globals().get('__compiled__') is not None:
                if __package__:
                    from .frozen_recording import run_recorded_frozen
                else:
                    from frozen_recording import run_recorded_frozen
                return {'engine': engine_info(), **run_recorded_frozen(prepared)}
            try:
                if __package__:
                    from .recording import run_recorded
                else:
                    from recording import run_recorded
            except ImportError as error:
                raise ValueError('Recorded execution requires an inspectable native wheel installation.') from error
            return {'engine': engine_info(), **run_recorded(prepared)}
        return {'engine': engine_info(), 'receipt': prepared.run()}
    if action in ('project-create', 'project-open', 'project-duplicate', 'project-update',
                  'project-attach', 'project-select', 'project-remove-record', 'project-record'):
        return edit_project(request)
    if action in ('template-document', 'template-open'):
        from sipi.template_document import TemplateSectionDocument
        if action == 'template-open':
            if set(request) != {'action', 'text'}:
                raise ValueError('Opening an editable design needs only raw text.')
            text = request['text']
            if not isinstance(text, str) or len(text.encode('utf-8')) > 200*1024:
                raise ValueError('Editable designs must be UTF-8 text up to 200 KiB.')
            editable = TemplateSectionDocument.loads(text)
        else:
            required = {'action', 'template', 'parameters'}
            if not required <= request.keys() or not request.keys() <= required | {'mesh', 'schema'}:
                raise ValueError('Saving an editable design needs template, parameters, optional mesh and optional schema.')
            # Version 1 (v1 boxes) unless the caller names version 2, so existing callers keep their files.
            schema = request.get('schema', 'sipi.template-section/1')
            if schema not in ('sipi.template-section/1', 'sipi.template-section/2'):
                raise ValueError('Editable designs are sipi.template-section/1 or /2.')
            editable = TemplateSectionDocument(request['template'], request['parameters'],
                                               mesh=request.get('mesh'), schema=schema)
        if editable.template not in TEMPLATES:
            raise ValueError('This workspace has no editable form for that template; use Saved analysis.')
        return {'engine': engine_info(), 'document_text': editable.dumps(),
                'schema': editable.to_dict()['schema'],
                'template': editable.template, 'parameters': editable.parameters,
                'document': editable.cross_section.to_dict()}
    if action == 'network-view':
        return network_view(request)
    if action == 'network-group-delay':
        return network_group_delay(request)
    if action in ('comparison-document', 'comparison-run', 'comparison-open'):
        return comparison(request)
    if action in ('eye-document', 'eye-run', 'eye-open'):
        return eye(request)
    if action in ('tdr-document', 'tdr-run', 'tdr-open'):
        return tdr(request)
    if action == 'pdn-plane-diagnostics':
        return pdn_plane_diagnostics(request)
    if action in ('pdn-document', 'pdn-run', 'pdn-open'):
        return pdn(request)
    if action in ('irdrop-document', 'irdrop-run', 'irdrop-open'):
        return ir_drop(request)
    if action in ('decap-document', 'decap-run', 'decap-open'):
        return decap_selection(request)
    if action in ('com-document', 'com-run', 'com-open'):
        return com_estimate(request)
    if action == 'dc-choice':
        return dc_choice(request)
    if action in ('material-document', 'material-open', 'material-names'):
        return material(request)
    if action in ('table-import', 'table-export', 'table-results', 'table-ipc2581'):
        return table(request)
    if action in ('ibis-open', 'ibis-tx', 'ibis-package'):
        return ibis(request)
    if action == 'receipt-open':
        return receipt_open(request)
    if action == 'catalog':
        if set(request) != {'action'}:
            raise ValueError('The catalog request takes no options.')
        return catalog()
    if action == 'catalog-open':
        from sipi.template_document import TemplateSectionDocument
        if set(request) != {'action', 'text'}:
            raise ValueError('Opening a catalog design needs only raw text.')
        text = request['text']
        if not isinstance(text, str) or len(text.encode('utf-8')) > 200*1024:
            raise ValueError('Editable designs must be UTF-8 text up to 200 KiB.')
        return catalog_reply(TemplateSectionDocument.loads(text))
    if action in ('catalog-document', 'catalog-analyze'):
        editable = catalog_section(request, keys={'action', 'template', 'parameters', 'mesh', 'schema'})
        if action == 'catalog-document':
            return catalog_reply(editable)
        # The calculation uses the saved document's own section, so v2 boxes stay v2.
        quantity = catalog_quantity(editable.template)
        line = serialize_line(editable.analyze(), forward_pair=quantity == 'z_diff_forward')
        return catalog_reply(editable, {'line': line})
    if action in ('saved-normalize', 'saved-analyze'):
        from sipi.execution import normalize_saved, execute_saved
        required = {'action', 'text'}
        allowed = required | ({'diagnostics'} if action == 'saved-analyze' else set())
        if not required <= request.keys() or not request.keys() <= allowed:
            raise ValueError('Saved analysis needs text and only the selected action options.')
        out = {'engine': engine_info()}
        if action == 'saved-normalize':
            out['document_text'] = normalize_saved(request['text'], max_input_bytes=200*1024)
        else:
            out['execution'] = execute_saved(request['text'], max_input_bytes=200*1024,
                max_evaluations=128, diagnostics=request.get('diagnostics', ()))
        return out
    if action not in ('document', 'analyze', 'design', 'network', 'study'):
        raise ValueError('Unknown calculation action.')
    settings = network_settings(request.get('network')) if action == 'network' else None
    doc = document(request)
    if action == 'network' and sum(not t.ground for t in doc.section.traces) not in (1, 2):
        raise ValueError('The network workbench supports one or two signal conductors.')
    out = {'engine': engine_info(), 'document': doc.to_dict()}
    forward_pair = (isinstance(request.get('template'), str) and catalog_quantity(request['template']) == 'z_diff_forward'
                    and 'document' not in request and 'document_text' not in request)
    if action == 'study':
        out['study'] = execute_study(request, doc)
    elif action == 'analyze':
        out['line'] = serialize_line(doc.analyze(), forward_pair=forward_pair)
    elif action == 'network':
        line = doc.analyze()
        out['line'] = serialize_line(line, forward_pair=forward_pair)
        out['network'] = serialize_network(line, settings)
    elif action == 'design':
        if 'document' in request or 'document_text' in request:
            raise ValueError('Choose a template before searching for a width.')
        settings, asymmetric, variable, params, factory, mesh, search_options = design_inputs(request, doc)

        def search(search_mesh):
            return sipi.seek_impedance(
                lambda value: factory(**{**params, variable: value}),
                settings.get('bounds'), settings.get('target'),
                tolerance=settings.get('tolerance', 0.1),
                quantity=catalog_quantity(request['template']),
                mesh=search_mesh, max_evaluations=32, return_line=True, **search_options)
        retry = None
        try:
            result, line = search(mesh)
        except sipi.GoalMeshSizeLimitError as error:
            # Only an automatic mesh of a fallback template, and only when the refined check
            # stopped at the point limit; any other failure is reported as it is.
            policy = CATALOG_TOOLS.get(request['template'], request['template'])
            if request.get('mesh') is not None or policy not in COARSER_ON_POINT_LIMIT or error.stage != 'refinement':
                raise
            retry = dict(first_mesh=dict(mesh), first_stage=error.stage, first_parameter=error.parameter,
                         first_evaluations=len(error.history), first_error=str(error))
            mesh = coarser_mesh(mesh)
            result, line = search(mesh)
        # Matrix output must correspond to the returned design, not the initial width.
        out['document'] = sipi.CrossSectionDocument(
            result.document.section,
            mesh=result.document.section.mesh_settings(**result.document.mesh_options)).to_dict()
        out['line'] = serialize_line(line, forward_pair=forward_pair)
        out['design'] = {
            **({'variable': variable, 'parameter': result.parameter, 'quantity': 'z_diff_forward'} if asymmetric else {'width': result.parameter}), 'target': result.target,
            'impedance': result.impedance, 'refined_impedance': result.refined_impedance,
            'residual': result.residual, 'refined_residual': result.refined_residual,
            'mesh_change': result.mesh_change,
            # 'refined' when the refined check missed and the value was corrected on the
            # refined mesh; only the refined impedance then meets the tolerance.
            'basis': result.basis or 'search',
            **({'search_parameter': result.search_parameter} if result.basis == 'refined' else {}),
            'history': [vars(row) for row in result.history],
            # The search mesh actually used: passing it as the request mesh reproduces the search.
            'search_mesh': dict(mesh)}
        if retry is not None:
            out['design']['mesh_retry'] = retry
        out['design'].update(search_options)
    return out


def execute_interactive(request, report, *, record_provider=None, max_points=None):
    """Run interactive impedance jobs with mesh progress reports.

    ``max_points`` is the mesh point limit of the job: None (the desktop application)
    lets the mesh grow past meshine's 300,000-point default; the browser Worker passes
    300,000 (user decision, 2026-12-15), so a search there stops at the limit and the
    fallback templates retry on their coarser mesh as before.
    """
    if isinstance(request, dict) and request.get('action') in ('analyze', 'catalog-analyze', 'design', 'study'):
        from sipi._mesh_progress import interactive_mesh
        with interactive_mesh(report, max_points):
            return execute(request, record_provider=record_provider)
    return execute(request, record_provider=record_provider)


def worker(request, connection):
    try:
        def progress(event):
            connection.send({'status': 'running', 'progress': event})
        result = execute_interactive(request, progress)
        connection.send({'status': 'complete', 'result': result})
    except Exception as exc:
        error = {'status': 'error', 'message': str(exc), 'type': type(exc).__name__}
        if isinstance(exc, sipi.GoalSeekError):
            error['history'] = [vars(row) for row in exc.history]
        connection.send(error)
    finally:
        connection.close()
