# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Project bundles: same project bytes after a round trip, refusal of damaged bundles, saves."""
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pytest
from sipi import LumpedNetworkDocument
from sipi.execution_record import SavedExecutionRecord, _canonical
from sipi.graph_project import SavedGraphProject
from sipi import project_bundle
from sipi.project_bundle import (ATTACHMENT_THRESHOLD, BundleAttachmentError, bundle_index, read_bundle,
                                 remove_unreferenced, save_bundle)
from sipi.project_io import ProjectBusyError, ProjectConflictError, ProjectSaveError
import sipi.project_io as io

# Synthetic declaration for the fixture; no claim about an actual build.
ENGINE = [dict(component='sipi', version='example-only', kind='wheel', sha256='1'*64)]
WIDE = dict(max_input_bytes=2**21)


def _run(project, design_id):
    for node in project.plan(design_id, ['load'], artifacts=ENGINE):
        request = project.prepare(design_id, node, artifacts=ENGINE)
        record = SavedExecutionRecord(request, request.run(), run_id=f'{design_id}:{node}', artifacts=ENGINE)
        project = project.attach_record(design_id, node, record)
    return project


def _load(far=50, near='near'):
    return json.dumps({'schema': 'sipi.circuit/4', 'network': {'$ref': {'node': 'channel', 'mode': 'result'}},
                       'excitation': {'kind': 'sources', 'voltages': {near: 1}}, 'terminations': {'far': far}})


@pytest.fixture(scope='module')
def large():
    """A 3000-frequency network consumed by a circuit, run in two designs (about 6 MB)."""
    channel = LumpedNetworkDocument(list(np.linspace(0, 1e10, 3000)), resistance=10, inductance=2e-9,
                                    port_names=('near', 'far')).dumps()
    project = SavedGraphProject([dict(node_id='channel', label='Channel', source_text=channel),
                                 dict(node_id='load', label='Load', source_text=_load(), controls=WIDE)],
                                project_id='demo:bundle', design_id='a', title='선로 묶음', label='Baseline')
    project = _run(project, 'a')
    project = project.add_design('b', '75 ohm', overrides={'load': (_load(75), WIDE)})
    return _run(project, 'b')


def _small():
    text = LumpedNetworkDocument([0, 1e9], resistance=10).dumps()
    return SavedGraphProject([dict(node_id='main', label='m', source_text=text)],
                             project_id='demo:small', design_id='a', title='t', label='a')


def _index(bundle):
    return json.loads((bundle / 'project.json').read_text(encoding='utf-8'))


def _write_index(bundle, index):
    (bundle / 'project.json').write_text(_canonical(index), encoding='utf-8')


def _request_ids(project):
    return {(d, n): project.prepare(d, n, artifacts=ENGINE).request_id
            for d in project.design_ids for n in project.node_ids}


def test_round_trip_keeps_project_bytes_and_identities(tmp_path, large):
    receipt = save_bundle(tmp_path / 'board', large)
    loaded = read_bundle(tmp_path / 'board')
    assert loaded.project.dumps() == large.dumps()
    assert loaded.project.to_dict()['content_sha256'] == large.to_dict()['content_sha256']
    assert _request_ids(loaded.project) == _request_ids(large)
    raw = (tmp_path / 'board' / 'project.json').read_bytes()
    assert loaded.index_sha256 == receipt.index_sha256 == hashlib.sha256(raw).hexdigest()
    assert loaded.attachments == tuple(sorted(receipt.attachments_written)) and not receipt.attachments_reused
    # Repeated values are stored once: there are more references than attachments.
    refs = raw.decode('utf-8').count('"$attachment"')
    assert refs > len(loaded.attachments) > 0
    total = raw.__len__() + sum((tmp_path / 'board' / 'attachments' / a).stat().st_size for a in loaded.attachments)
    assert total < len(large.dumps().encode('utf-8'))
    for name in loaded.attachments:
        blob = (tmp_path / 'board' / 'attachments' / name).read_bytes()
        assert hashlib.sha256(blob).hexdigest() == name and len(blob) >= ATTACHMENT_THRESHOLD
    # The index is a pure function of the project.
    save_bundle(tmp_path / 'again', loaded.project)
    assert (tmp_path / 'again' / 'project.json').read_bytes() == raw
    assert bundle_index(large).encode('utf-8') == raw
    index = _index(tmp_path / 'board')
    assert index['schema'] == 'sipi.project-bundle/1'
    assert index['project_sha256'] == hashlib.sha256(large.dumps().encode('utf-8')).hexdigest()


def test_small_project_has_no_attachments(tmp_path):
    receipt = save_bundle(tmp_path / 'small', _small())
    assert receipt.attachments_written == () and not (tmp_path / 'small' / 'attachments').exists()
    assert read_bundle(tmp_path / 'small').project.dumps() == _small().dumps()


def test_project_larger_than_the_index_limit_reads_within_the_defaults(tmp_path, large):
    save_bundle(tmp_path / 'b', large)
    size = len(large.dumps().encode('utf-8'))
    index_size = (tmp_path / 'b' / 'project.json').stat().st_size
    assert index_size < size // 4
    assert read_bundle(tmp_path / 'b', max_index_bytes=index_size).project.dumps() == large.dumps()
    with pytest.raises(ValueError, match='exceeds max_project_bytes'):
        read_bundle(tmp_path / 'b', max_index_bytes=index_size - 1)
    with pytest.raises(ValueError, match='exceeds max_project_bytes'):
        read_bundle(tmp_path / 'b', max_project_bytes=size - 1)
    with pytest.raises(ValueError):
        read_bundle(tmp_path / 'b', max_project_bytes=1024 * 1024 * 1024 + 1)


@pytest.fixture
def saved(tmp_path, large):
    save_bundle(tmp_path / 'b', large)
    return tmp_path / 'b'


def _first(bundle):
    return bundle / 'attachments' / sorted(os.listdir(bundle / 'attachments'))[0]


def test_damaged_and_missing_attachments_are_refused(saved):
    path = _first(saved)
    blob = bytearray(path.read_bytes())
    blob[len(blob) // 2] ^= 1
    path.write_bytes(bytes(blob))
    with pytest.raises(BundleAttachmentError, match='does not match its size and SHA-256'):
        read_bundle(saved)
    path.write_bytes(bytes(blob[:-1]))
    with pytest.raises(BundleAttachmentError, match='does not match its size and SHA-256'):
        read_bundle(saved)
    path.unlink()
    with pytest.raises(BundleAttachmentError, match='is missing'):
        read_bundle(saved)


def _first_of(bundle, kind):
    """The attachment, in name order, holding a JSON string or array (names are digests of
    numerical results, so which kind comes first differs between platforms)."""
    for name in sorted(os.listdir(bundle / 'attachments')):
        path = bundle / 'attachments' / name
        if isinstance(json.loads(path.read_text(encoding='utf-8')), kind):
            return path
    raise AssertionError(f'no {kind.__name__} attachment')


def _noncanonical(value):
    """Valid JSON for ``value`` that is not its canonical text."""
    if isinstance(value, str):  # escape the first character: same string, other bytes
        return ('"\\u%04x' % ord(value[0]) + json.dumps(value, ensure_ascii=False)[2:]).encode('utf-8')
    return json.dumps(value, ensure_ascii=True, separators=(', ', ': ')).encode('utf-8')


@pytest.mark.parametrize('kind', [list, str])
def test_attachment_with_correct_hash_but_noncanonical_json_is_refused(saved, kind):
    path = _first_of(saved, kind)
    value = json.loads(path.read_text(encoding='utf-8'))
    blob = _noncanonical(value)
    assert blob != path.read_bytes() and json.loads(blob) == value  # really another text of the same value
    digest = hashlib.sha256(blob).hexdigest()
    (saved / 'attachments' / digest).write_bytes(blob)
    text = (saved / 'project.json').read_text(encoding='utf-8').replace(path.name, digest)
    index = json.loads(text)
    for row in index['attachments']:
        if row['sha256'] == digest:
            row['bytes'] = len(blob)
    text = _canonical(index).replace(
        f'"bytes":{path.stat().st_size},"sha256":"{digest}"', f'"bytes":{len(blob)},"sha256":"{digest}"')
    (saved / 'project.json').write_text(text, encoding='utf-8')
    with pytest.raises(BundleAttachmentError, match='canonical JSON string or array'):
        read_bundle(saved)


def test_symlinked_attachment_is_refused(saved):
    path = _first(saved)
    moved = saved / 'elsewhere'
    path.rename(moved)
    try:
        path.symlink_to(moved)
    except (OSError, NotImplementedError):
        pytest.skip('symlinks are not available')
    with pytest.raises(BundleAttachmentError, match='symlink'):
        read_bundle(saved)


@pytest.mark.parametrize('edit, message', [
    (lambda i: i.update(project_sha256='0'*64), 'does not match project_sha256'),
    (lambda i: i.update(project_bytes=i['project_bytes'] + 1), 'does not match project_sha256'),
    (lambda i: i['attachments'].pop(), 'does not match the references'),
    (lambda i: i['attachments'].append(dict(sha256='f'*64, bytes=ATTACHMENT_THRESHOLD)),
     'does not match the references'),
    (lambda i: i.update(extra=1), 'exactly'),
    (lambda i: i.update(schema='sipi.project-bundle/2'), 'unsupported bundle schema'),
    (lambda i: i['project'].update(title='changed'), 'digest mismatch'),
    (lambda i: i['attachments'][0].update(bytes=ATTACHMENT_THRESHOLD - 1), 'within the limits'),
])
def test_index_edits_are_refused(saved, edit, message):
    index = _index(saved)
    edit(index)
    _write_index(saved, index)
    with pytest.raises(ValueError, match=message):
        read_bundle(saved)


def _references(value):
    if isinstance(value, dict):
        if '$attachment' in value:
            yield value
        else:
            for item in value.values():
                yield from _references(item)
    elif isinstance(value, list):
        for item in value:
            yield from _references(item)


def test_noncanonical_index_is_refused(saved):
    raw = (saved / 'project.json').read_text(encoding='utf-8')
    (saved / 'project.json').write_text(raw + '\n', encoding='utf-8')
    with pytest.raises(ValueError, match='not canonical'):
        read_bundle(saved)
    # An attachment inlined again gives the same project, but not the index the writer makes.
    index = json.loads(raw)
    ref = next(_references(index['project']))
    digest = ref['$attachment']['sha256']
    value = json.loads((saved / 'attachments' / digest).read_text(encoding='utf-8'))

    def inline(item):
        if isinstance(item, dict):
            if item.get('$attachment', {}).get('sha256') == digest:
                return value
            return {k: inline(v) for k, v in item.items()}
        if isinstance(item, list):
            return [inline(v) for v in item]
        return item
    index['project'] = inline(index['project'])
    index['attachments'] = [row for row in index['attachments'] if row['sha256'] != digest]
    _write_index(saved, index)
    with pytest.raises(ValueError, match='not canonical'):
        read_bundle(saved)


def test_duplicate_keys_and_malformed_references_are_refused(saved):
    raw = (saved / 'project.json').read_text(encoding='utf-8')
    (saved / 'project.json').write_text(raw[:-1] + ',"schema":"sipi.project-bundle/1"}', encoding='utf-8')
    with pytest.raises(ValueError, match='duplicate JSON field'):
        read_bundle(saved)
    index = json.loads(raw)
    ref = next(_references(index['project']))
    ref['other'] = 1
    _write_index(saved, index)
    with pytest.raises(ValueError, match='alone'):
        read_bundle(saved)
    ref.pop('other')
    ref['$attachment']['sha256'] = '../' + '0'*61
    _write_index(saved, index)
    with pytest.raises(ValueError, match='needs a SHA-256'):
        read_bundle(saved)


def test_marker_key_in_a_project_is_refused_on_save(tmp_path):
    channel = LumpedNetworkDocument([0, 1e9], resistance=10, port_names=('$attachment', 'far')).dumps()
    project = SavedGraphProject([dict(node_id='channel', label='c', source_text=channel),
                                 dict(node_id='load', label='l', source_text=_load(near='$attachment'))],
                                project_id='demo:m', design_id='a', title='t', label='a')
    project = _run(project, 'a')
    with pytest.raises(ValueError, match='cannot be saved as a bundle'):
        save_bundle(tmp_path / 'm', project)
    assert not (tmp_path / 'm').exists()


def test_create_replace_conflict_busy_and_reuse(tmp_path, large):
    bundle = tmp_path / 'b'
    first = save_bundle(bundle, large)
    with pytest.raises(FileExistsError):
        save_bundle(bundle, large)
    with pytest.raises(ProjectConflictError):
        save_bundle(bundle, large, expected_sha256='0'*64)
    (bundle / '.sipi-project-bundle.lock').write_bytes(b'')
    with pytest.raises(ProjectBusyError):
        save_bundle(bundle, large, expected_sha256=first.index_sha256)
    (bundle / '.sipi-project-bundle.lock').unlink()
    edited = large.select_record('a', 'channel', 'a:channel')
    second = save_bundle(bundle, edited, expected_sha256=first.index_sha256)
    assert second.attachments_written == () and second.attachments_reused == first.attachments_written
    assert read_bundle(bundle).project.dumps() == edited.dumps()
    with pytest.raises(FileNotFoundError):
        save_bundle(tmp_path / 'missing', large, expected_sha256=first.index_sha256)
    assert sorted(os.listdir(bundle)) == ['attachments', 'project.json']


def test_damaged_existing_attachment_is_never_overwritten(saved, large):
    path = _first(saved)
    path.write_bytes(b'x' * path.stat().st_size)
    index_sha = hashlib.sha256((saved / 'project.json').read_bytes()).hexdigest()
    with pytest.raises(BundleAttachmentError, match='is damaged'):
        save_bundle(saved, large, expected_sha256=index_sha)
    assert path.read_bytes() == b'x' * path.stat().st_size
    assert not (saved / '.sipi-project-bundle.lock').exists()


def test_remove_unreferenced_only_on_request(saved, large):
    index_sha = hashlib.sha256((saved / 'project.json').read_bytes()).hexdigest()
    before = set(os.listdir(saved / 'attachments'))
    smaller = large.remove_design('b')
    receipt = save_bundle(saved, smaller, expected_sha256=index_sha)
    assert set(os.listdir(saved / 'attachments')) == before  # nothing is deleted by a save
    (saved / 'attachments' / 'notes.txt').write_text('kept')
    with pytest.raises(ProjectConflictError):
        remove_unreferenced(saved, expected_sha256=index_sha)
    removed = remove_unreferenced(saved, expected_sha256=receipt.index_sha256)
    kept = set(read_bundle(saved).attachments)
    assert removed and set(removed) == before - kept
    assert set(os.listdir(saved / 'attachments')) == kept | {'notes.txt'}
    assert read_bundle(saved).project.dumps() == smaller.dumps()


def test_attachments_reused_many_times_are_bounded_by_the_rebuilt_size(saved, large):
    """A small bundle that refers to one attachment many times expands only within max_project_bytes."""
    size = len(large.dumps().encode('utf-8'))
    with pytest.raises(ValueError, match='exceeds max_project_bytes'):
        read_bundle(saved, max_project_bytes=size - 1)
    assert read_bundle(saved, max_project_bytes=size).project.dumps() == large.dumps()
    with pytest.raises(ValueError):
        read_bundle(saved, max_index_bytes=64 * 1024 * 1024 + 1)


@pytest.mark.parametrize('edit, message', [
    (lambda i: i.update(project_sha256='A'*64), 'project_sha256 must be 64 lowercase hex characters'),
    (lambda i: i.update(project_bytes=0), 'project_bytes must be a positive integer'),
    (lambda i: i.update(project_bytes=True), 'project_bytes must be a positive integer'),
    (lambda i: i.update(attachments={}), 'attachments must be a list'),
    (lambda i: i['attachments'][0].update(note='x'), 'an attachment entry must have exactly sha256 and bytes'),
])
def test_more_index_edits_are_refused(saved, edit, message):
    index = _index(saved)
    edit(index)
    _write_index(saved, index)
    with pytest.raises(ValueError, match=message):
        read_bundle(saved)


def test_attachment_sizes_are_checked_against_the_limit_and_each_other(saved):
    index = _index(saved)
    total = sum(row['bytes'] for row in index['attachments'])
    # Every row fits the limit and so does the project, but not the sum of the rows.
    index['project_bytes'] = total - 1
    _write_index(saved, index)
    with pytest.raises(ValueError, match='attachments exceed max_project_bytes'):
        read_bundle(saved, max_project_bytes=total - 1)
    # The same attachment referenced twice with two sizes.
    index = _index(saved)
    seen = {}
    for ref in _references(index['project']):
        digest = ref['$attachment']['sha256']
        if digest in seen:
            ref['$attachment']['bytes'] += 1
            break
        seen[digest] = ref
    else:
        raise AssertionError('no attachment is referenced twice')
    _write_index(saved, index)
    with pytest.raises(ValueError, match=f'attachment {digest} is recorded with two sizes'):
        read_bundle(saved)


def test_missing_attachments_directory_is_refused(saved):
    store = saved / 'attachments'
    for name in os.listdir(store):
        (store / name).unlink()
    store.rmdir()
    with pytest.raises(BundleAttachmentError, match='attachments directory is missing'):
        read_bundle(saved)


def test_bundle_paths_and_arguments_are_checked(tmp_path):
    with pytest.raises(ValueError, match='bundle path must be a nonempty text path'):
        read_bundle('')
    with pytest.raises(ValueError, match='bundle path must name a directory'):
        read_bundle(tmp_path / '..')
    with pytest.raises(FileNotFoundError, match='bundle directory not found'):
        read_bundle(tmp_path / 'absent')
    (tmp_path / 'plain').write_text('not a directory', encoding='utf-8')
    with pytest.raises(ValueError, match='plain must be a directory, not a symlink or file'):
        read_bundle(tmp_path / 'plain')
    with pytest.raises(ValueError, match=r'project must be a SavedGraphProject \(sipi.project/2\)'):
        save_bundle(tmp_path / 'b', _small().dumps())
    with pytest.raises(ValueError, match='expected_sha256 must be null or 64 lowercase hex characters'):
        save_bundle(tmp_path / 'b', _small(), expected_sha256='F'*64)
    with pytest.raises(FileNotFoundError, match='bundle directory not found'):
        save_bundle(tmp_path / 'b', _small(), expected_sha256='f'*64)
    with pytest.raises(ValueError, match='expected_sha256 must be 64 lowercase hex characters'):
        remove_unreferenced(tmp_path / 'b', expected_sha256=None)
    with pytest.raises(FileNotFoundError, match='bundle directory not found'):
        remove_unreferenced(tmp_path / 'b', expected_sha256='f'*64)
    # A small project has no attachments directory; removal finds nothing to remove.
    receipt = save_bundle(tmp_path / 'b', _small())
    assert remove_unreferenced(tmp_path / 'b', expected_sha256=receipt.index_sha256) == ()


def test_windows_bundle_lock_pending_deletion_is_busy(tmp_path, monkeypatch):
    # The bundle lock follows the project lock: on Windows a lock name still
    # pending deletion refuses creation with PermissionError, which is busy.
    bundle = tmp_path / 'b'
    bundle.mkdir()
    lock = bundle / project_bundle._LOCK
    real_open = os.open

    def fake_open(path, flags, *args, **kwargs):
        if Path(path) == lock and flags & os.O_EXCL:
            raise PermissionError(13, 'Access is denied', str(path))
        return real_open(path, flags, *args, **kwargs)
    monkeypatch.setattr(os, 'open', fake_open)
    monkeypatch.setattr(io, '_WINDOWS', True, raising=False)
    lock.write_bytes(b'')
    with pytest.raises(ProjectBusyError):
        save_bundle(bundle, _small())
    lock.unlink()
    with pytest.raises(ProjectSaveError) as exc:          # no lock name: a real permission failure
        save_bundle(bundle, _small())
    assert not exc.value.published and isinstance(exc.value.__cause__, PermissionError)
