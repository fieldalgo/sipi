"""IBIS-AMI runs for the local screen (desktop host only; the browser engine never loads this file).

Native runs exist only when the user starts the host with --allow-native-code and names the
.ibs files with --ami-ibs. The page never sends a path: it gets an opaque id per model, chosen
at random for each launch. Every run needs a prepare step, which checks the document,
the model and its parameters and returns the resolved library path and SHA-256, and a
confirm step with the single-use nonce it returned (120 s, bound to that request).
The confirmation is shown to the user; it is not a security boundary against code that
already runs with the user's rights. The launch flag and the launch-time list are.
"""
import secrets
import threading
import time
from pathlib import Path

MAX_IBS = 16
NONCE_SECONDS = 120.
PREPARE_KEYS = frozenset(('document', 'tx', 'rx', 'corner'))
SIDE_KEYS = frozenset(('model', 'selections'))
ENABLE_HINT = ('AMI models run only in sipi gui from a regular Python installation, started with '
               '--allow-native-code and --ami-ibs FILE.ibs.')
STATEMENT = ('AMI models run as native code with your user rights. A separate process isolates crashes; '
             'it is not a sandbox. Every run asks for your confirmation.')
_clock = time.monotonic  # tests replace it


class AmiRefused(Exception):
    """A request the host refuses; status is the HTTP status."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def unavailable_reason():
    """Why native runs cannot exist in this process, or None."""
    from sipi.ibis_ami_eye import _refuse_unavailable
    from sipi.ibis_ami_run import AmiNativeCodeUnavailable
    try:
        _refuse_unavailable()
    except AmiNativeCodeUnavailable as exc:
        return str(exc)
    return None


def _parameters(ami):
    """The In and InOut parameters the page may set, with what it needs to show them."""
    from sipi.ibis_ami import default_value
    out = []
    for p in ami.parameters():
        if p.usage not in ('In', 'InOut') or p.format in ('Table', 'Gaussian', 'Dual-Dirac', 'DjRj'):
            continue
        default = default_value(p)
        out.append(dict(path='.'.join(p.path), name=p.name, type=p.types[0], format=p.format,
                        choices=list(p.data) if p.format == 'List' else None, default=default,
                        description=p.description))
    return out


class AmiLaunch:
    """The models the user named at launch, and the pending confirmations."""

    def __init__(self, ibs_paths):
        from sipi.ibis import loads_ibis
        from sipi.ibis_ami_eye import ami_side
        if len(ibs_paths) > MAX_IBS:
            raise ValueError(f'at most {MAX_IBS} --ami-ibs files')
        self.statement = STATEMENT
        self.models = {}
        self.lock = threading.Lock()
        self.pending = {}
        for name in ibs_paths:
            path = Path(name).resolve()
            try:
                text = path.read_bytes()[:16 * 1024 * 1024 + 1].decode('utf-8', errors='replace')
                ibis = loads_ibis(text, algorithmic='strict')
            except (OSError, ValueError) as exc:
                self.models[secrets.token_urlsafe(9)] = dict(ibs=str(path), model=None, sides={},
                                                               reason=str(exc))
                continue
            for model in ibis.models.values():
                if not model.algorithmic:
                    continue
                sides = {}
                for side in ('tx', 'rx'):
                    try:
                        chosen = ami_side(path, side, model.name)
                    except ValueError as exc:
                        sides[side] = dict(available=False, reason=str(exc))
                    else:
                        sides[side] = dict(available=True, library_path=chosen.library,
                                           sha256=chosen.library_sha256,
                                           max_init_aggressors=chosen.max_init_aggressors,
                                           getwave_exists=chosen.getwave_exists,
                                           parameters=_parameters(chosen.ami))
                self.models[secrets.token_urlsafe(9)] = dict(ibs=str(path), model=model.name,
                                                               model_type=model.model_type, sides=sides)

    def status(self):
        """GET /api/ami: enabled, the statement and the models (ids, names, sides)."""
        models = [dict(id=key, ibs=item['ibs'], model=item['model'], model_type=item.get('model_type'),
                       sides=item['sides'], **({'reason': item['reason']} if 'reason' in item else {}))
                  for key, item in self.models.items()]
        return dict(enabled=True, statement=self.statement, models=models)

    def _sides(self, body):
        from sipi.ibis_ami_eye import ami_side
        chosen = {}
        for side in ('tx', 'rx'):
            value = body.get(side)
            if value is None:
                continue
            if not isinstance(value, dict) or set(value) - SIDE_KEYS or 'model' not in value:
                raise AmiRefused(f'{side} takes only model and selections')
            item = self.models.get(value['model']) if isinstance(value['model'], str) else None
            if item is None or item['model'] is None:
                raise AmiRefused('unknown model id', 404)
            selections = value.get('selections') or {}
            if not isinstance(selections, dict) or not all(isinstance(k, str) for k in selections):
                raise AmiRefused('selections map parameter paths to values')
            settings = []
            for path, setting in selections.items():
                if isinstance(setting, bool):
                    setting = 'True' if setting else 'False'
                elif not isinstance(setting, (str, int, float)):
                    raise AmiRefused(f'{path}: a value is a string, number or boolean')
                settings.append(f'{path}={setting}')
            try:
                chosen[side] = ami_side(item['ibs'], side, item['model'], settings=settings,
                                        corner=body.get('corner') or 'typ')
            except ValueError as exc:
                raise AmiRefused(str(exc)) from None
            chosen[side + '_request'] = dict(ibs=item['ibs'], model=item['model'], settings=settings)
        if not any(side in chosen for side in ('tx', 'rx')):
            raise AmiRefused('give a Tx model, an Rx model or both')
        return chosen

    def prepare(self, body):
        """POST /api/ami/prepare: check everything, run nothing, return a nonce."""
        from sipi.eye_document import EyeDocument
        from sipi.ibis_ami_eye import AGGRESSOR_TX_NOTE, _check
        if not isinstance(body, dict) or set(body) - PREPARE_KEYS or 'document' not in body:
            raise AmiRefused('prepare takes only document, tx, rx and corner')
        if body.get('corner', 'typ') not in ('typ', 'slow', 'fast'):
            raise AmiRefused("corner is 'typ', 'slow' or 'fast'")
        try:
            document = EyeDocument.from_dict(body['document'])
        except (TypeError, ValueError, KeyError) as exc:
            raise AmiRefused(f'document: {exc}') from None
        chosen = self._sides(body)
        try:
            chain, data = _check(document, chosen.get('tx'), chosen.get('rx'))
        except (TypeError, ValueError) as exc:
            raise AmiRefused(str(exc)) from None
        nonce = secrets.token_urlsafe(24)
        corner = body.get('corner') or 'typ'
        sides = {side: dict(library_path=chosen[side].library, sha256=chosen[side].library_sha256,
                            size=Path(chosen[side].library).stat().st_size, model=chosen[side].model,
                            parameters_in=chosen[side].parameters_in)
                 for side in ('tx', 'rx') if side in chosen}
        # What the user is shown is what runs: library, its hash and the AMI_parameters_in string.
        request = dict(document=document.dumps(), corner=corner,
                       **{side: dict(chosen[side + '_request'], sha256=sides[side]['sha256'],
                                     library=sides[side]['library_path'],
                                     parameters_in=sides[side]['parameters_in']) for side in sides})
        with self.lock:
            now = _clock()
            for key in [k for k, (deadline, _) in self.pending.items() if deadline < now]:
                del self.pending[key]
            self.pending[nonce] = (now + NONCE_SECONDS, request)
        notes = [AGGRESSOR_TX_NOTE] if 'tx' in sides and data['link']['aggressors'] else []
        return dict(nonce=nonce, statement=self.statement, chain=chain, notes=notes, sides=sides, corner=corner,
                    expires_seconds=NONCE_SECONDS)

    def confirm(self, body):
        """POST /api/ami/confirm: the job request for a valid nonce; the nonce is used up."""
        if not isinstance(body, dict) or set(body) != {'nonce'} or not isinstance(body['nonce'], str):
            raise AmiRefused('confirm takes only the nonce from prepare')
        with self.lock:
            entry = self.pending.pop(body['nonce'], None)
        if entry is None:
            raise AmiRefused('unknown or used confirmation; prepare the run again', 409)
        deadline, request = entry
        if _clock() > deadline:
            raise AmiRefused('the confirmation expired; prepare the run again', 409)
        for side in ('tx', 'rx'):
            if side in request:
                try:
                    _same_as_shown(request, side)
                except ValueError as exc:
                    raise AmiRefused(f'{exc}; prepare the run again', 409) from None
        return dict(action='ami-eye', **request)


def _same_as_shown(request, side):
    """Choose the side again from its files; refuse unless library, hash and parameters_in are
    those the user confirmed. Returns the AmiSide."""
    from sipi.ibis_ami_eye import ami_side
    item, name = request[side], side.capitalize()
    try:
        current = ami_side(item['ibs'], side, item['model'], settings=item['settings'], corner=request['corner'])
    except (OSError, ValueError) as exc:
        raise ValueError(f'the {name} model can no longer be used as shown ({exc})') from None
    if current.library != item['library'] or current.library_sha256 != item['sha256']:
        raise ValueError(f'the {name} library changed after it was shown')
    if current.parameters_in != item['parameters_in']:
        raise ValueError(f'the {name} parameters passed to AMI_Init changed after they were shown (was the .ami '
                         'file edited?)')
    return current


def worker(request, connection, cancel=None):
    """Job process: run one confirmed request (spawned like the engine's jobs)."""
    try:
        from sipi.eye_document import EyeDocument
        from sipi.ibis_ami_eye import ami_eye
        document = EyeDocument.loads(request['document'])
        sides = {}
        for side in ('tx', 'rx'):
            if side in request:
                try:
                    sides[side] = _same_as_shown(request, side)
                except ValueError as exc:
                    raise ValueError(f'{exc}; nothing ran') from None
        result = ami_eye(document, allow_native_code=True, cancel=cancel, **sides)
        connection.send({'status': 'complete', 'result': result})
    except Exception as exc:
        connection.send({'status': 'error', 'message': str(exc), 'type': type(exc).__name__})
    finally:
        connection.close()

