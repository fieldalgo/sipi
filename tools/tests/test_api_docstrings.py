# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""The docstrings of the public API agree with the signatures they describe.

Checks every name of ``sipi.__all__``:

- it has its own docstring, and the docstring names a unit when a parameter is a
  physical quantity (the ``--gaps`` report of ``tools/api_reference.py`` is empty);
- its docstring names every parameter of its signature (for a dataclass, every
  field), as a whole word, except ``self``, ``*args`` and ``**kwargs``;
- a public name whose own source raises an exception (``raise Name(...)``) says so: its
  docstring contains the word "raise" (or "raises"/"raised");
- a public function appears in a code block that ``tests/docs/test_examples.py`` runs
  (a fenced ``python`` block of README.md or ``docs/`` not marked ``not run``, outside
  the generated API reference, or a script of ``examples/sipi``);
- a public class appears in that code too, or its docstring has an ``Example:`` paragraph
  naming an existing documentation page that mentions the class or the producer the
  paragraph names (for results of field solves too costly to run in the examples);
- a default the docstring states (``x defaults to 3``, ``x (default 3)``, ``x (>= 0, default 3)``,
  ``default x=3``, ``x=3 (the default)``) is the default of parameter ``x``;
- an identifier in the docstring that is close to one of its parameter names
  (a likely stale rename such as ``search_tolerence`` for ``search_tolerance``) is a parameter or
  attribute of some public name, a public name itself, or a saved-document key of a parameter
  (``frequency_hz`` for ``frequency``).

A stated default is compared only when it is a Python literal (number, string, None,
True, False); prose such as "ten substrate heights" is not a default value.
``EXCEPTIONS`` lists intended differences with the reason; a listed entry that no
longer differs is reported, so the list only shrinks.
"""
import ast
import difflib
import importlib.util
import inspect
from pathlib import Path
import re

TOOLS = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('api_reference', TOOLS / 'api_reference.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

# (public name, parameter) -> why the docstring intentionally states another default.
EXCEPTIONS = {}

_VALUE = r"""('[^']*'|"[^"]*"|[-+]?[0-9][0-9.eE+-]*|None|True|False)"""
DEFAULT_PATTERNS = [
    re.compile(r'\b([a-z_][a-z0-9_]*)\s+defaults?\s+to\s+' + _VALUE),
    re.compile(r'\b([a-z_][a-z0-9_]*)\s+\([^()]*?\bdefault:?\s+' + _VALUE + r'(?![\w.])'),
    re.compile(r'\b(?:the\s+)?default\s+([a-z_][a-z0-9_]*)\s?=\s?' + _VALUE),
    re.compile(r'\b([a-z_][a-z0-9_]*)\s?=\s?' + _VALUE + r',?\s+\(?the default\b'),
]
IDENTIFIER = re.compile(r'(?<![\w.])([a-z][a-z0-9]*(?:_[a-z0-9]+)+)(?![\w(])')
SAVED_SUFFIXES = ('_hz', '_ohm', '_ohms', '_f', '_h', '_m', '_s', '_s_per_m', '_f_per_m', '_h_per_m')


def _public():
    import sipi
    return [(name, getattr(sipi, name)) for name in sipi.__all__ if callable(getattr(sipi, name))]


def _parameters(obj):
    try:
        return inspect.signature(obj).parameters
    except (TypeError, ValueError):
        return {}


def _literal(text):
    try:
        return True, ast.literal_eval(text.rstrip('.'))
    except (ValueError, SyntaxError):
        return False, None


def stated_defaults(doc):
    """(parameter, stated value text) pairs a docstring states as defaults."""
    text = ' '.join(doc.split())
    found = []
    for pattern in DEFAULT_PATTERNS:
        found += [m.groups() for m in pattern.finditer(text)]
    return found


def default_mismatches(objects):
    """(name, parameter, stated, actual) where a stated literal default differs."""
    wrong = []
    for name, obj in objects:
        parameters = _parameters(obj)
        for key, stated in stated_defaults(api.own_doc(obj)):
            if key not in parameters:
                continue
            ok, value = _literal(stated)
            if not ok:
                continue
            actual = parameters[key].default
            same = (actual is not inspect.Parameter.empty and actual == value
                    and isinstance(actual, bool) == isinstance(value, bool))
            if not same:
                wrong.append((name, key, stated, 'required' if actual is inspect.Parameter.empty
                              else repr(actual)))
    return wrong


def stale_names(objects):
    """(name, identifier, closest parameter) for likely stale parameter names."""
    known = {name for name, _ in objects}
    for _, obj in objects:
        known |= set(_parameters(obj))
        if inspect.isclass(obj):
            known |= set(dir(obj))
    wrong = []
    for name, obj in objects:
        parameters = [p for p in _parameters(obj) if p not in ('self', 'cls')]
        own = set(dir(obj)) if inspect.isclass(obj) else set()
        for word in sorted(set(IDENTIFIER.findall(api.own_doc(obj)))):
            if word in parameters or word in own or word in known:
                continue
            if any(word == p + suffix for p in parameters for suffix in SAVED_SUFFIXES):
                continue
            close = difflib.get_close_matches(word, parameters, n=1, cutoff=0.8)
            if close:
                wrong.append((name, word, close[0]))
    return wrong


def test_every_public_name_has_a_docstring_and_units():
    import sipi
    assert api.gaps(api.entries(sipi)) == ([], []), 'run python tools/api_reference.py --gaps'


def unnamed_parameters(objects):
    """(name, parameter) for each signature parameter its docstring never names."""
    missing = []
    for name, obj in objects:
        doc = api.own_doc(obj)
        for key, parameter in _parameters(obj).items():
            if key in ('self', 'cls') or parameter.kind in (parameter.VAR_POSITIONAL,
                                                            parameter.VAR_KEYWORD):
                continue
            if not re.search(r'(?<!\w)' + re.escape(key) + r'(?!\w)', doc):
                missing.append((name, key))
    return missing


def test_every_parameter_is_named_in_the_docstring():
    assert unnamed_parameters(_public()) == []


ROOT = TOOLS.parent
_spec = importlib.util.spec_from_file_location('doc_examples', ROOT / 'tests' / 'docs' / 'test_examples.py')
examples = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(examples)


def example_code():
    """The code tests/docs/test_examples.py runs: unmarked blocks and examples/sipi."""
    skip = {api.EN_PAGE, api.KO_PAGE}
    code = [block for page in examples.pages() if page not in skip
            for _, block in examples.runnable(page)]
    code += [(ROOT / script).read_text(encoding='utf-8') for script in examples.SCRIPTS]
    return '\n'.join(code)


def functions_without_examples(objects, code):
    return [name for name, obj in objects if not inspect.isclass(obj)
            and not re.search(r'(?<![\w])' + re.escape(name) + r'(?!\w)', code)]


RAISES = re.compile(r'\braise\s+[A-Za-z_][\w.]*\(')
RAISE_WORD = re.compile(r'\brais(?:e|es|ed)\b', re.I)


def undocumented_errors(objects):
    """Names whose own source raises but whose docstring never says what raises."""
    missing = []
    for name, obj in objects:
        try:
            source = inspect.getsource(obj)
        except (OSError, TypeError):
            continue
        if RAISES.search(source) and not RAISE_WORD.search(api.own_doc(obj)):
            missing.append(name)
    return missing


def test_every_raising_name_states_its_errors():
    assert undocumented_errors(_public()) == []


def test_every_public_function_has_a_code_example():
    assert functions_without_examples(_public(), example_code()) == []


EXAMPLE = re.compile(r'Example:\s+((?:docs/)\S+?\.md)\s+(?:runs|documents|describes when)\s+([\w.]+)')


def classes_without_examples(objects, code, root=ROOT):
    """Classes in no run example and without an Example paragraph that points somewhere."""
    missing = []
    for name, obj in objects:
        if not inspect.isclass(obj) or re.search(r'(?<![\w])' + re.escape(name) + r'(?!\w)', code):
            continue
        match = EXAMPLE.search(' '.join(api.own_doc(obj).split()))
        page = None if match is None else root / match.group(1)
        if page is None or not page.is_file():
            missing.append(name)
            continue
        text = page.read_text(encoding='utf-8')
        producer = match.group(2).rstrip('.,;').split('.')[-1]
        if name not in text and producer not in text:
            missing.append(name)
    return missing


def test_every_public_class_has_an_example():
    assert classes_without_examples(_public(), example_code()) == []


def test_stated_defaults_match_the_signature():
    found = {(name, key): (stated, actual) for name, key, stated, actual in default_mismatches(_public())}
    assert {k: v for k, v in found.items() if k not in EXCEPTIONS} == {}
    assert sorted(set(EXCEPTIONS) - set(found)) == [], 'remove entries that now match from EXCEPTIONS'


def test_no_stale_parameter_names_in_docstrings():
    assert stale_names(_public()) == []


def test_the_checks_find_planted_mismatches():
    def line(width, *, search_tolerance=0.1, mode='fast', box=None):
        """A line.

        search_tolerance defaults to 0.2; mode (default 'fast'); default box=None. The
        width_m key saves width. The search_tolerence is misspelled. Prose: box defaults
        to ten heights.
        """
    objects = [('line', line)]
    assert stated_defaults(api.own_doc(line)) == [
        ('search_tolerance', '0.2'), ('mode', "'fast'"), ('box', 'None')]
    assert default_mismatches(objects) == [('line', 'search_tolerance', '0.2', '0.1')]
    assert stale_names(objects) == [('line', 'search_tolerence', 'search_tolerance')]
    assert unnamed_parameters(objects) == []

    def bare(width, *args, height=1., **kwargs):
        """Only the width is described here; widths do not name the other one."""
    assert unnamed_parameters([('bare', bare)]) == [('bare', 'height')]
    def strict(width):
        """Checks the width."""
        if width <= 0:
            raise ValueError('width must be > 0')
    def stated(width):
        """Checks the width; a width <= 0 raises ValueError."""
        if width <= 0:
            raise ValueError('width must be > 0')
    assert undocumented_errors([('strict', strict), ('stated', stated)]) == ['strict']

    class Shown:
        """Appears in the example code."""
    class Linked:
        """A result.

        Example: docs/packages/sipi/group_delay.md runs group_delay, which returns it.
        """
    class Dangling:
        """Example: docs/packages/sipi/no_such_page.md runs nothing, which returns it."""
    assert classes_without_examples([('Shown', Shown), ('Linked', Linked), ('Dangling', Dangling)],
                                    'x = Shown()') == ['Dangling']
    assert functions_without_examples([('line', line), ('bare', bare)],
                                      'x = line(1.)\nbaref = 2') == ['bare']
