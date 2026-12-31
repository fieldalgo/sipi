# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Explicit UI or saved-input execution; importing this module starts no host."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile


class _OutputError(OSError):
    def __init__(self, message, *, published=False):
        super().__init__(message)
        self.published = published


def _input_limit(value):
    number = int(value)
    if not 1 <= number <= 64 * 1024 * 1024:
        raise argparse.ArgumentTypeError('input limit must be 1..67108864 bytes')
    return number


def _read_bytes(path, limit):
    if path == '-':
        data = sys.stdin.buffer.read(limit + 1)
    else:
        with open(path, 'rb') as stream:
            data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f'saved input exceeds max_input_bytes ({limit} bytes); '
                         'allow more with --max-input-bytes N (at most 67108864)')
    return data


def _read_input(path, limit):
    return _read_bytes(path, limit).decode('utf-8')


def _write_output(path, text):
    data = text if isinstance(text, bytes) else text.encode('utf-8')
    if path == '-':
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
        return
    target = Path(path)
    temporary = None
    published = False
    failure = None
    try:
        # Exclusive publication never truncates a previous result, including
        # a symlink or a destination created by another process during a solve.
        with tempfile.NamedTemporaryFile(mode='wb', dir=target.parent,
                prefix='.sipi-result-', suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, target)
        published = True
    except (OSError, KeyboardInterrupt) as exc:
        failure = exc
    finally:
        if temporary is not None:
            try:
                temporary.unlink()
            except OSError as exc:
                if failure is None:
                    failure = exc
    if failure is not None:
        if isinstance(failure, KeyboardInterrupt):
            raise failure
        suffix = ' Result was published; reopen it before retrying.' if published else ' No result was published by this invocation.'
        raise _OutputError(str(failure) + suffix, published=published) from failure


def _parser():
    from . import __version__
    parser = argparse.ArgumentParser(prog='sipi', description='Open the local SIPI UI, validate/run saved calculation inputs, or work with project bundles.')
    parser.add_argument('--version', action='version', version='%(prog)s ' + __version__)
    subcommands = parser.add_subparsers(dest='command')
    gui = subcommands.add_parser('gui', help='Open the installed local UI (the default without a subcommand).')
    gui.add_argument('--no-browser', action='store_true', help='Print the local URL without opening a browser.')
    gui.add_argument('--port', type=_port, default=0, help='Loopback port, 0 selects an available port.')
    gui.add_argument('--allow-native-code', action='store_true',
                     help='Experimental: let this session run the IBIS-AMI models of the --ami-ibs files (native '
                          'code with your user rights; not a sandbox). Needed on every launch; never stored.')
    gui.add_argument('--ami-ibs', action='append', default=[], metavar='FILE.ibs',
                     help='An .ibs file whose AMI models the eye page may offer (repeatable, at most 16).')
    for name, help_text in [('run', 'Run an input and write an execution receipt.'),
                            ('validate', 'Validate and write canonical input without a field solve.')]:
        command = subcommands.add_parser(name, help=help_text)
        command.add_argument('input', help='Input JSON path, or - for UTF-8 standard input.')
        command.add_argument('--output', default='-', help='New output path, or - for UTF-8 standard output; existing paths are never overwritten.')
        command.add_argument('--max-input-bytes', type=_input_limit, default=262144)
        if name == 'run':
            command.add_argument('--max-evaluations', type=int, default=128)
            command.add_argument('--diagnostic', action='append', default=[], choices=['characteristic', 'modes', 'accuracy'])
            command.add_argument('--max-points', type=_max_points, default=None, metavar='N|none',
                help='Point limit of cross-section meshes in this run: an integer >= 1, or none for no limit '
                     '(default: the mesher limit, 300000). Not part of the receipt; a mesh that fits is the same.')
    from .project_cli import add_parser as add_project_parser
    add_project_parser(subcommands)
    _add_ami_eye(subcommands)
    table = subcommands.add_parser('table', help='Exchange stackup inputs and result tables as CSV or .xlsx.')
    actions = table.add_subparsers(dest='table_command', required=True)
    for name, help_text, source in [
            ('import', 'Read a stackup CSV or .xlsx table and write the canonical input JSON.', 'Stackup CSV/.xlsx path'),
            ('export', 'Write a stackup CSV or .xlsx table for a saved input JSON.', 'Input JSON path'),
            ('results', 'Write result CSV or .xlsx tables from a run receipt.', 'Receipt JSON path'),
            ('ipc2581', 'Write a stackup table draft from an IPC-2581 stackup.', 'IPC-2581 XML path')]:
        command = actions.add_parser(name, help=help_text)
        command.add_argument('input', help=source + ', or - for standard input.')
        command.add_argument('--output', default='-', help='New output path, or - for standard output; existing paths are never overwritten.')
        command.add_argument('--max-input-bytes', type=_input_limit, default=262144)
        command.add_argument('--format', default='auto', choices=['auto', 'csv', 'xlsx'],
            help='Table format; auto uses the .xlsx suffix of the table path (input for import, output otherwise). '
                 '.xlsx needs the optional extra sipi[xlsx].')
        if name != 'import':
            command.add_argument('--bom', action='store_true', help='Start the CSV with a UTF-8 byte order mark for spreadsheet programs.')
        if name == 'ipc2581':
            command.add_argument('--stackup', help='Stackup name when the file has several.')
            command.add_argument('--length-unit', default='um', choices=['m', 'mm', 'um', 'mil', 'in'])
        if name == 'export':
            command.add_argument('--length-unit', default='m', choices=['m', 'mm', 'um', 'mil', 'in'])
            command.add_argument('--frequency-unit', default='Hz', choices=['Hz', 'kHz', 'MHz', 'GHz'])
            command.add_argument('--layer-order', default='top-down', choices=['top-down', 'bottom-up'])
        if name == 'results':
            command.add_argument('--section', help='Write only this table as plain CSV, e.g. propagation.')
    return parser


def _add_ami_eye(subcommands):
    command = subcommands.add_parser('ami-eye', help='Experimental: the eye of a saved sipi.eye/1 document with '
                                     'IBIS-AMI models (AMI_Init); runs native code only with --allow-native-code.')
    command.add_argument('input', help='sipi.eye/1 JSON path, or - for UTF-8 standard input.')
    command.add_argument('--allow-native-code', action='store_true',
                         help='Run the models\' native code for this command. It runs with your user rights; the '
                              'separate process is not a sandbox. Needed on every run.')
    for side, name in (('tx', 'Tx'), ('rx', 'Rx')):
        command.add_argument(f'--{side}-ibs', help=f'{name} model: the .ibs file.')
        command.add_argument(f'--{side}-model', help=f'{name} model: the [Model] name.')
        command.add_argument(f'--{side}-component', help=f'{name} model: optional [Component] that uses it.')
        command.add_argument(f'--{side}-executable', help=f'{name} model: the executable, when several suit '
                             'this system.')
        command.add_argument(f'--{side}-param', action='append', default=[], metavar='PATH=VALUE',
                             help=f'{name} model parameter, e.g. Model_Specific.tap_0=0.8 (repeatable).')
    command.add_argument('--corner', default='typ', choices=['typ', 'slow', 'fast'])
    command.add_argument('--timeout', type=float, default=60., help='Seconds per AMI_Init call (0.1..3600).')
    command.add_argument('--max-evaluations', type=int, default=128)
    command.add_argument('--max-input-bytes', type=_input_limit, default=262144)
    command.add_argument('--output', default='-', help='New output path, or - for standard output; existing '
                         'paths are never overwritten.')


def _ami_eye(args):
    if not args.allow_native_code:
        print('sipi: ami-eye runs the models\' native code with your user rights (a separate process, not a '
              'sandbox); add --allow-native-code to this command to run it.', file=sys.stderr)
        return 2
    from . import ibis_ami_eye as ami
    from .ibis_ami_run import AmiNativeCodeUnavailable, AmiRunError
    try:
        ami._refuse_unavailable()
    except AmiNativeCodeUnavailable as exc:
        print('sipi: ' + str(exc), file=sys.stderr)
        return 2
    if args.output != '-' and os.path.lexists(args.output):
        print('sipi: output already exists; choose a new path.', file=sys.stderr)
        return 3
    try:
        from .eye_document import EyeDocument
        document = EyeDocument.loads(_read_input(args.input, args.max_input_bytes))
        sides = {}
        for side in ('tx', 'rx'):
            ibs, model = getattr(args, side + '_ibs'), getattr(args, side + '_model')
            if (ibs is None) != (model is None):
                raise ValueError(f'--{side}-ibs and --{side}-model go together')
            if ibs is not None:
                sides[side] = ami.ami_side(ibs, side, model, component=getattr(args, side + '_component'),
                                           executable=getattr(args, side + '_executable'),
                                           settings=getattr(args, side + '_param'), corner=args.corner)
        chain, _ = ami._check(document, sides.get('tx'), sides.get('rx'))
    except (OSError, ValueError, TypeError) as exc:
        print('sipi: input: ' + str(exc), file=sys.stderr)
        return 2
    for side in sides.values():
        print(f'sipi: {side.side.capitalize()} model {side.model}: {side.library} (SHA-256 {side.library_sha256})',
              file=sys.stderr)
    print('sipi: chain: ' + ' -> '.join(chain), file=sys.stderr)
    print('sipi: ' + ami.STATEMENT, file=sys.stderr)
    try:
        result = ami.ami_eye(document, tx=sides.get('tx'), rx=sides.get('rx'), allow_native_code=True,
                             timeout=args.timeout, max_evaluations=args.max_evaluations)
    except AmiRunError as exc:
        detail = f' (model message: {exc.model_message})' if exc.model_message else ''
        print(f'sipi: model: {exc}{detail}', file=sys.stderr)
        return 1
    except ValueError as exc:
        print('sipi: input: ' + str(exc), file=sys.stderr)
        return 2
    except Exception as exc:
        print('sipi: calculation: ' + str(exc), file=sys.stderr)
        return 1
    for note in result['ami']['notes']:
        print('sipi: note: ' + note, file=sys.stderr)
    eye = result['eye']['statistical_eye'] or result['eye']['bit_eye']
    if eye is not None and 'height_v' in eye:
        print(f"sipi: eye height {eye['height_v']:.6g} V, width {eye['width_ui']:.6g} UI", file=sys.stderr)
    try:
        _write_output(args.output, json.dumps(result, sort_keys=True, indent=2, ensure_ascii=False,
                                              allow_nan=False) + '\n')
    except OSError as exc:
        print('sipi: output: ' + str(exc), file=sys.stderr)
        return 3
    return 0


def _max_points(value):
    """--max-points: 'none' (no limit) or an integer >= 1; returns (value,) to tell it from absent."""
    if value.strip().lower() == 'none':
        return (None,)
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError('max points must be an integer >= 1 or none') from None
    if number < 1:
        raise argparse.ArgumentTypeError('max points must be an integer >= 1 or none')
    return (number,)


def _port(value):
    number = int(value)
    if not 0 <= number <= 65535:
        raise argparse.ArgumentTypeError('port must be 0..65535')
    return number


def _launch_gui(args):
    try:
        from ._workbench.main import main as host_main
    except ModuleNotFoundError as exc:
        if exc.name != 'sipi._workbench.main':
            raise
        print('sipi: UI assets are unavailable. Install a built SIPI wheel; a source checkout can use workbench/desktop/main.py.', file=sys.stderr)
        return 1
    options = [] if args.command is None else ['--port', str(args.port)]
    if args.command == 'gui' and args.no_browser:
        options.append('--no-browser')
    if args.command == 'gui' and args.allow_native_code:
        options.append('--allow-native-code')
    for path in (args.ami_ibs if args.command == 'gui' else ()):
        options += ['--ami-ibs', path]
    try:
        host_main(options)
    except (OSError, ValueError) as exc:
        print('sipi: UI: ' + str(exc), file=sys.stderr)
        return 1
    return 0


def _table(args, data):
    from . import table_exchange
    path = args.input if args.table_command == 'import' else args.output
    xlsx = args.format == 'xlsx' or (args.format == 'auto' and path.lower().endswith('.xlsx'))
    if args.table_command == 'import':
        if xlsx:
            from .stackup_formats import stackup_xlsx_to_json
            return stackup_xlsx_to_json(data) + '\n'
        return table_exchange.stackup_table_to_json(data.decode('utf-8')) + '\n'
    if xlsx and getattr(args, 'bom', False):
        raise ValueError('--bom applies to CSV output only')
    if args.table_command == 'export':
        output = table_exchange.json_to_stackup_table(data.decode('utf-8'), length_unit=args.length_unit,
            frequency_unit=args.frequency_unit, layer_order=args.layer_order)
    elif args.table_command == 'results':
        if xlsx and args.section:
            raise ValueError('--section writes one plain CSV table; omit it for .xlsx output')
        output = table_exchange.receipt_to_result_table(data.decode('utf-8'), section=args.section)
    else:
        from .stackup_formats import read_ipc2581_stackup
        stackup = read_ipc2581_stackup(data, stackup=args.stackup)
        for item in stackup.unsupported:
            print('sipi: ipc2581: not used: ' + item, file=sys.stderr)
        for item in stackup.missing:
            print('sipi: ipc2581: missing: ' + item, file=sys.stderr)
        output = stackup.to_table(length_unit=args.length_unit)
    if xlsx:
        from .stackup_formats import table_to_xlsx
        return table_to_xlsx(output)
    return ('\ufeff' if args.bom else '') + output


def main(argv=None):
    """Return a documented exit code; argparse handles usage and help exits."""
    args = _parser().parse_args(argv)
    try:
        if args.command in (None, 'gui'):
            return _launch_gui(args)
        if args.command == 'ami-eye':
            return _ami_eye(args)
        if args.command == 'project':
            from .project_cli import main as project_main
            return project_main(args)
        if args.output != '-' and os.path.lexists(args.output):
            print('sipi: output already exists; choose a new path.', file=sys.stderr)
            return 3
        try:
            if args.command == 'table':
                output, status = _table(args, _read_bytes(args.input, args.max_input_bytes)), 0
            elif args.command == 'validate':
                text = _read_input(args.input, args.max_input_bytes)
                from .execution import normalize_saved
                output = normalize_saved(text, max_input_bytes=args.max_input_bytes) + '\n'
                status = 0
            else:
                text = _read_input(args.input, args.max_input_bytes)
                from .execution_request import SavedExecutionRequest
                request = SavedExecutionRequest(text, max_input_bytes=args.max_input_bytes,
                    max_evaluations=args.max_evaluations, diagnostics=args.diagnostic)
        except (OSError, ValueError, TypeError, ImportError) as exc:
            print('sipi: input: ' + str(exc), file=sys.stderr)
            return 2
        if args.command == 'run':
            try:
                receipt = request.run() if args.max_points is None else request.run(max_points=args.max_points[0])
                output = json.dumps(receipt, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + '\n'
                status = 0 if receipt['execution']['status'] == 'complete' else 1
            except Exception as exc:
                print('sipi: calculation: ' + str(exc), file=sys.stderr)
                return 1
        try:
            _write_output(args.output, output)
        except OSError as exc:
            # Python flushes stdout again at shutdown. Windows can report
            # EINVAL, not EPIPE, for a closed pipe; both must retain exit 3.
            if args.output == '-':
                try:
                    with open(os.devnull, 'wb') as sink:
                        os.dup2(sink.fileno(), sys.stdout.fileno())
                except (OSError, ValueError):
                    pass
            print('sipi: output: ' + str(exc), file=sys.stderr)
            return 3
        return status
    except KeyboardInterrupt:
        print('sipi: interrupted; inspect any output path before retrying.', file=sys.stderr)
        return 130


if __name__ == '__main__':
    raise SystemExit(main())
