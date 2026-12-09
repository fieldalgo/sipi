# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Experimental project bundles: ``sipi.project/2`` with large values kept as attachments.

A bundle is a directory holding an index, ``project.json``
(``sipi.project-bundle/1``), and ``attachments/<sha256>`` files. The index is
the ``sipi.project/2`` content in which every string or array whose canonical
JSON has at least 65536 UTF-8 bytes is replaced by
``{"$attachment": {"sha256": ..., "bytes": ...}}``; an array qualifies only when
it holds no object at any depth (arrays of objects are searched instead). The
attachment holds that canonical JSON. Identical values (a measured Touchstone network repeated in
every record that used it) are stored once.

Reading checks every attachment's size and SHA-256, rebuilds the project,
checks the SHA-256 and length of its canonical text recorded in the index,
validates it fully with ``SavedGraphProject`` and refuses an index that is not
exactly the one this module writes for that project. Nothing is repaired.
``sipi.project/2`` itself, ``SavedGraphProject``, ``sipi.project/1`` and
``sipi.project_io`` are unchanged: the rebuilt project has the same bytes,
checksum and request IDs as the project that was saved. Conversion is explicit:
save a ``SavedGraphProject`` into a bundle, or keep ``project.dumps()``.

Saving follows ``sipi.project_io``: create only when no index exists, replace
only with the SHA-256 of the index bytes the caller read, a cooperative lock
file that is never stolen, fsync before link/replace publication. Attachments
are published (create only, never overwritten) before the index. Attachments
no index refers to are removed only by ``remove_unreferenced``. This module is
not exported from the package top level and its interface may change.
"""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile

from ._validation import _float, _integer, _reject_number, _unique_object
from .execution_record import _canonical, _matches, _DIGEST
from .graph_project import SavedGraphProject
from .project_io import (ProjectBusyError, ProjectConflictError, ProjectSaveError, _read_raw,
                         _sync_directory)

__all__ = ['SCHEMA', 'ATTACHMENT_THRESHOLD', 'LoadedBundle', 'BundleSaveReceipt', 'BundleAttachmentError',
           'read_bundle', 'save_bundle', 'remove_unreferenced', 'bundle_index']

SCHEMA = 'sipi.project-bundle/1'
ATTACHMENT_THRESHOLD = 65536  # part of version 1: canonical UTF-8 bytes of a value kept as an attachment
INDEX = 'project.json'
ATTACHMENTS = 'attachments'
_MARK = '$attachment'
_KEYS = ('schema', 'project_sha256', 'project_bytes', 'attachments', 'project')
_DEFAULT_INDEX = 64 * 1024 * 1024  # an index holds every value below the threshold; 40 measured records need 13.6 MB
_MAX_INDEX = 64 * 1024 * 1024
# The rebuilt project: attachments may be referenced many times, so this bounds what a small
# bundle can expand to in memory. SavedGraphProject reads at most 1 GiB.
_DEFAULT_PROJECT = 512 * 1024 * 1024
_MAX = 1024 * 1024 * 1024
_LOCK = '.sipi-project-bundle.lock'
_HEX = re.compile(r'[0-9a-f]{64}')


class BundleAttachmentError(ValueError):
    """An attachment is missing, damaged or not what the index records."""


@dataclass(frozen=True)
class LoadedBundle:
    project: SavedGraphProject
    index_sha256: str
    attachments: tuple


@dataclass(frozen=True)
class BundleSaveReceipt:
    index_sha256: str
    attachments_written: tuple
    attachments_reused: tuple
    directory_synced: bool


def _loads(text, where):
    try:
        return json.loads(text, object_pairs_hook=_unique_object, parse_constant=_reject_number,
                          parse_float=_float)
    except ValueError as error:
        raise ValueError(f'{where}: {error}') from error


def _refuse_marker(value):
    if isinstance(value, dict):
        if _MARK in value:
            raise ValueError(f'a project with a "{_MARK}" object key cannot be saved as a bundle')
        for item in value.values():
            _refuse_marker(item)
    elif isinstance(value, list):
        for item in value:
            _refuse_marker(item)


def _plain(value):
    """True for an array holding no object at any depth (numbers, strings, arrays)."""
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            return False
        if isinstance(item, list):
            stack.extend(item)
    return True


def _walker(blobs, known=None, sizes=None):
    """The index form of a value: large plain values become references collected in ``blobs``.

    ``known`` maps ``id()`` of values read from attachments to their digest and
    ``sizes`` gives each digest's size; their bytes are not encoded again.
    """
    known = known or {}

    def walk(value):
        if isinstance(value, dict):
            return {key: walk(item) for key, item in value.items()}
        if isinstance(value, list) and not _plain(value):
            return [walk(item) for item in value]
        if isinstance(value, (str, list)):
            digest = known.get(id(value))
            if digest is not None:
                blobs[digest] = None
                return {_MARK: dict(sha256=digest, bytes=sizes[digest])}
            raw = _canonical(value).encode('utf-8')
            if len(raw) >= ATTACHMENT_THRESHOLD:
                digest = hashlib.sha256(raw).hexdigest()
                blobs[digest] = raw
                return {_MARK: dict(sha256=digest, bytes=len(raw))}
        return value
    return walk


def _index_text(project, blobs, project_sha256, project_bytes, sizes=None):
    rows = [dict(sha256=d, bytes=sizes[d] if blobs[d] is None else len(blobs[d])) for d in sorted(blobs)]
    index = dict(schema=SCHEMA, project_sha256=project_sha256, project_bytes=project_bytes,
                 project=project, attachments=rows)
    return _canonical(index)


def _index_of(data, project_sha256, project_bytes, known=None, sizes=None):
    """(canonical index text, {sha256: attachment bytes or None}) for whole project data."""
    blobs = {}
    project = _walker(blobs, known, sizes)(data)
    return _index_text(project, blobs, project_sha256, project_bytes, sizes), blobs


def _split(project):
    """(canonical index text, {sha256: attachment bytes}) of a project.

    Records are read one at a time from the snapshot, so the whole project is
    never parsed at once.
    """
    if not isinstance(project, SavedGraphProject):
        raise ValueError('project must be a SavedGraphProject (sipi.project/2)')
    raw_text = project.dumps().encode('utf-8')
    project_sha256, project_bytes = hashlib.sha256(raw_text).hexdigest(), len(raw_text)
    del raw_text
    state = project._state
    data = json.loads(_canonical(state.data))  # nodes, designs and light record entries
    _refuse_marker(data)
    blobs = {}
    walk = _walker(blobs)
    for design in data['designs']:
        for wrapper in design['records']:
            full = state.records[wrapper['record']['run_id']].to_dict()
            _refuse_marker(full)
            wrapper['record'] = walk(full)
            del full
    return _index_text(walk(data), blobs, project_sha256, project_bytes), blobs


def bundle_index(project):
    """The canonical ``sipi.project-bundle/1`` index text of a project, without I/O."""
    return _split(project)[0]


def _directory(path):
    value = os.fspath(path)
    if not isinstance(value, str) or not value:
        raise ValueError('bundle path must be a nonempty text path')
    target = Path(value)
    if not target.name or target.name in ('.', '..'):
        raise ValueError('bundle path must name a directory')
    parent = target.parent.resolve(strict=True)
    if not parent.is_dir():
        raise ValueError('bundle parent must be an existing directory')
    return parent / target.name


def _is_directory(path):
    try:
        mode = os.lstat(path).st_mode
    except FileNotFoundError:
        return False
    if not stat.S_ISDIR(mode):
        raise ValueError(f'{path.name} must be a directory, not a symlink or file')
    return True


def _checked_index(raw, limit):
    index = _loads(raw.decode('utf-8'), 'bundle index')
    if not isinstance(index, dict) or index.get('schema') != SCHEMA:
        raise ValueError('unsupported bundle schema')
    if set(index) != set(_KEYS):
        raise ValueError('bundle index must have exactly ' + ', '.join(_KEYS))
    if not _matches(_DIGEST, index['project_sha256']):
        raise ValueError('project_sha256 must be 64 lowercase hex characters')
    if type(index['project_bytes']) is not int or not 1 <= index['project_bytes']:
        raise ValueError('project_bytes must be a positive integer')
    if index['project_bytes'] > limit:
        raise ValueError('saved project exceeds max_project_bytes')
    rows = index['attachments']
    if not isinstance(rows, list):
        raise ValueError('attachments must be a list')
    listed = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'sha256', 'bytes'}:
            raise ValueError('an attachment entry must have exactly sha256 and bytes')
        if (not _matches(_DIGEST, row['sha256']) or type(row['bytes']) is not int
                or not ATTACHMENT_THRESHOLD <= row['bytes'] <= limit or row['sha256'] in listed):
            raise ValueError('attachment entries need a unique SHA-256 and a size within the limits')
        listed[row['sha256']] = row['bytes']
    if sum(listed.values()) > limit:
        raise ValueError('attachments exceed max_project_bytes')
    return index, listed


def _references(value, out):
    if isinstance(value, dict):
        if _MARK in value:
            ref = value[_MARK]
            if set(value) != {_MARK} or not isinstance(ref, dict) or set(ref) != {'sha256', 'bytes'}:
                raise ValueError('an attachment reference must be {"$attachment": {"sha256", "bytes"}} alone')
            if not _matches(_DIGEST, ref['sha256']) or type(ref['bytes']) is not int:
                raise ValueError('an attachment reference needs a SHA-256 and a byte count')
            if out.setdefault(ref['sha256'], ref['bytes']) != ref['bytes']:
                raise ValueError(f'attachment {ref["sha256"]} is recorded with two sizes')
            return
        for item in value.values():
            _references(item, out)
    elif isinstance(value, list):
        for item in value:
            _references(item, out)


def read_bundle(path, *, max_index_bytes=_DEFAULT_INDEX, max_project_bytes=_DEFAULT_PROJECT):
    """Read and fully validate a bundle without executing calculations.

    ``max_index_bytes`` bounds ``project.json`` (default 16 MiB);
    ``max_project_bytes`` bounds the rebuilt ``sipi.project/2`` text and the
    sum of the attachments (default and largest 64 MiB). ``index_sha256``
    identifies the raw index bytes; pass it to ``save_bundle`` to replace them.
    """
    index_limit = _integer('max_index_bytes', max_index_bytes, 1, _MAX_INDEX)
    limit = _integer('max_project_bytes', max_project_bytes, 1, _MAX)
    bundle = _directory(path)
    if not _is_directory(bundle):
        raise FileNotFoundError(f'bundle directory not found: {bundle}')
    raw = _read_raw(bundle / INDEX, index_limit)
    index, listed = _checked_index(raw, limit)
    used = {}
    _references(index['project'], used)
    if used != listed:
        raise ValueError('the attachments list does not match the references in the project')
    store = bundle / ATTACHMENTS
    values = {}
    if listed and not _is_directory(store):
        raise BundleAttachmentError('attachments directory is missing')
    for digest, size in listed.items():
        try:
            status = os.lstat(store / digest)
            if not stat.S_ISREG(status.st_mode):
                raise BundleAttachmentError(f'attachment {digest} must be a regular file, not a symlink')
            if status.st_size != size:
                raise BundleAttachmentError(f'attachment {digest} does not match its size and SHA-256')
            blob = _read_raw(store / digest, size)
        except FileNotFoundError as error:
            raise BundleAttachmentError(f'attachment {digest} is missing') from error
        except BundleAttachmentError:
            raise
        except ValueError as error:
            raise BundleAttachmentError(f'attachment {digest}: {error}') from error
        if len(blob) != size or hashlib.sha256(blob).hexdigest() != digest:
            raise BundleAttachmentError(f'attachment {digest} does not match its size and SHA-256')
        value = _loads(blob.decode('utf-8'), f'attachment {digest}')
        if not isinstance(value, (str, list)) or _canonical(value).encode('utf-8') != blob:
            raise BundleAttachmentError(f'attachment {digest} must be one canonical JSON string or array')
        values[digest] = value

    def join(value):
        if isinstance(value, dict):
            if _MARK in value:
                return values[value[_MARK]['sha256']]
            return {key: join(item) for key, item in value.items()}
        if isinstance(value, list):
            return [join(item) for item in value]
        return value

    data = join(index.pop('project'))
    # The index this module would write for the rebuilt data; attachments are known by identity.
    known = {id(value): digest for digest, value in values.items()}
    expected, _ = _index_of(data, index['project_sha256'], index['project_bytes'], known, listed)
    if expected.encode('utf-8') != raw:
        raise ValueError('bundle index is not canonical')
    project = SavedGraphProject._from_owned(data, limit)  # the joined data is not used again
    del data
    values.clear()
    text = project.dumps().encode('utf-8')
    if len(text) != index['project_bytes'] or hashlib.sha256(text).hexdigest() != index['project_sha256']:
        raise ValueError('the rebuilt project does not match project_sha256 and project_bytes')
    return LoadedBundle(project, hashlib.sha256(raw).hexdigest(), tuple(sorted(listed)))


def _write_new(directory, name, data, prefix):
    """Publish ``data`` as a new file; False when the name already exists."""
    fd, temporary = tempfile.mkstemp(prefix=prefix, suffix='.tmp', dir=directory)
    temporary = Path(temporary)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, directory / name)
        except FileExistsError:
            return False
        return True
    finally:
        temporary.unlink(missing_ok=True)


def _existing_attachment(store, digest):
    """True if a matching attachment exists; a damaged one is refused, never replaced."""
    try:
        blob = _read_raw(store / digest, _MAX)
    except FileNotFoundError:
        return False
    if hashlib.sha256(blob).hexdigest() != digest:
        raise BundleAttachmentError(f'existing attachment {digest} is damaged; it is not overwritten')
    return True


class _Lock:
    def __init__(self, bundle):
        self.path = bundle / _LOCK

    def __enter__(self):
        try:
            os.close(os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
        except FileExistsError as error:
            raise ProjectBusyError(self.path) from error
        return self

    def __exit__(self, *exc):
        self.path.unlink(missing_ok=True)


def _expect(bundle, expected_sha256):
    if expected_sha256 is None:
        try:
            os.lstat(bundle / INDEX)
        except FileNotFoundError:
            return
        raise FileExistsError('bundle index already exists; load it before replacement')
    current = _read_raw(bundle / INDEX, _MAX)
    if hashlib.sha256(current).hexdigest() != expected_sha256:
        raise ProjectConflictError('bundle index changed since the supplied version was loaded')


def save_bundle(path, project, *, expected_sha256=None):
    """Create, or cooperatively replace, a bundle directory.

    None creates: the directory is made if missing and must not hold an index.
    Replacement requires the SHA-256 of the index bytes the caller read.
    Attachments are written first, each create only; an existing attachment is
    reused after its SHA-256 is checked, and a damaged one is refused. The
    index is published last, so a reader sees the old or the new index, each
    with all its attachments. Old attachments stay until
    ``remove_unreferenced``. Permissions, platform support and recovery are as
    in ``sipi.project_io.save_project``.
    """
    if expected_sha256 is not None and not _matches(_DIGEST, expected_sha256):
        raise ValueError('expected_sha256 must be null or 64 lowercase hex characters')
    index, blobs = _split(project)
    raw = index.encode('utf-8')
    digest = hashlib.sha256(raw).hexdigest()
    bundle = _directory(path)
    if not _is_directory(bundle):
        if expected_sha256 is not None:
            raise FileNotFoundError(f'bundle directory not found: {bundle}')
        try:
            os.mkdir(bundle)
        except FileExistsError:
            pass
        _is_directory(bundle)
    published, written, reused, synced = False, [], [], False
    try:
        with _Lock(bundle):
            _expect(bundle, expected_sha256)
            store = bundle / ATTACHMENTS
            if blobs and not _is_directory(store):
                os.mkdir(store)
            for name in sorted(blobs):
                if _existing_attachment(store, name):
                    reused.append(name)
                elif _write_new(store, name, blobs[name], '.sipi-attachment-'):
                    written.append(name)
                elif _existing_attachment(store, name):  # another writer published it meanwhile
                    reused.append(name)
            if blobs:
                _sync_directory(store)
            if expected_sha256 is None:
                if not _write_new(bundle, INDEX, raw, '.sipi-bundle-'):
                    raise FileExistsError('bundle index already exists; load it before replacement')
            else:
                fd, temporary = tempfile.mkstemp(prefix='.sipi-bundle-', suffix='.tmp', dir=bundle)
                temporary = Path(temporary)
                try:
                    with os.fdopen(fd, 'wb') as stream:
                        stream.write(raw)
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.replace(temporary, bundle / INDEX)
                finally:
                    temporary.unlink(missing_ok=True)
            published = True
        synced = _sync_directory(bundle)
    except (ProjectBusyError, ProjectConflictError, FileExistsError, FileNotFoundError,
            BundleAttachmentError) as error:
        if published:
            raise ProjectSaveError(published=True, file_sha256=digest) from error
        raise
    except OSError as error:
        raise ProjectSaveError(published=published, file_sha256=digest) from error
    return BundleSaveReceipt(digest, tuple(written), tuple(reused), synced)


def remove_unreferenced(path, *, expected_sha256):
    """Remove attachment files the current index does not refer to; returns their names.

    Requires the SHA-256 of the index the caller read, under the save lock.
    Only files named by a SHA-256 are considered; other files are left alone.
    """
    if not _matches(_DIGEST, expected_sha256):
        raise ValueError('expected_sha256 must be 64 lowercase hex characters')
    bundle = _directory(path)
    if not _is_directory(bundle):
        raise FileNotFoundError(f'bundle directory not found: {bundle}')
    removed = []
    with _Lock(bundle):
        raw = _read_raw(bundle / INDEX, _MAX)
        if hashlib.sha256(raw).hexdigest() != expected_sha256:
            raise ProjectConflictError('bundle index changed since the supplied version was loaded')
        index, listed = _checked_index(raw, _MAX)
        store = bundle / ATTACHMENTS
        if not _is_directory(store):
            return ()
        for entry in sorted(os.listdir(store)):
            if _HEX.fullmatch(entry) and entry not in listed:
                (store / entry).unlink()
                removed.append(entry)
        if removed:
            _sync_directory(store)
    return tuple(removed)
