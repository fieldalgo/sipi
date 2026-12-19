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
- an exception type a public name lets through from the sipi functions it calls (followed
  three calls deep, a type caught by an enclosing ``try`` dropped) is named in its docstring,
  unless ``UNREACHABLE`` gives the reason no caller can meet it;
- a public function appears in a code block that ``tests/docs/test_examples.py`` runs
  (a fenced ``python`` block of README.md or ``docs/`` not marked ``not run``, outside
  the generated API reference, or a script of ``examples/sipi``);
- a public class appears in that code too, or in a block marked ``slow`` (run only by the
  daily full validation; ``DAILY_ONLY_CLASSES`` caps how many classes rely on those alone),
  or its docstring has an ``Example:`` paragraph saying which existing documentation page
  ``runs`` the producer that returns it (or ``describes when`` a warning is issued), and the
  page mentions the class or that producer;
- a public function has a ``Returns:`` paragraph;
- every name of ``sipi.__all__`` (constants included) is mentioned in a user page of
  ``docs/packages/sipi`` other than the generated API reference, except the names
  ``WITHOUT_USER_PAGE`` lists with the reason;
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
import builtins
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


def slow_example_code():
    """The code of the blocks marked slow, which only the daily full validation runs."""
    skip = {api.EN_PAGE, api.KO_PAGE}
    return '\n'.join(code for page in examples.pages() if page not in skip
                     for code in examples.slow_code(page))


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


# (public name or module, exception type) -> why a propagated type the heuristic finds
# cannot reach a caller, so the docstring need not name it.
UNREACHABLE = {
    ('sipi.templates', 'TypeError'):
        'the factories build the Layer and Trace objects whose types CrossSection checks',
    ('SampledImpedanceDesignDocument', 'TypeError'):
        'the document passes its own template factory, so "factory must be callable" cannot fail',
    ('PairImpedanceDesignDocument', 'TypeError'):
        'the document passes its own template factory, so "factory must be callable" cannot fail',
    ('ImpedanceDesignDocument', 'TypeError'):
        'the document passes its own template factory and a max_points it has already checked',
    ('FEMShapeLineQuantityStudyDocument', 'TypeError'):
        'the document builds the line documents from its own validated study',
    ('NetworkTransformDocument', 'TypeError'):
        'the document builds every LineNetwork it passes on from its own saved data',
    ('NetworkAssemblyDocument', 'TypeError'):
        'the document builds every LineNetwork it passes on from its own saved data',
    ('DifferentialVia', 'TypeError'):
        'analyze connects only the section networks it builds itself',
    ('GaussianConductivityProfile', 'TypeError'):
        'analyze passes the profile itself to ConductivityProfileResult',
}
PROPAGATION_DEPTH = 3
_CATCH_ALL = {'Exception', 'BaseException'}


def _exception_name(node):
    node = node.func if isinstance(node, ast.Call) else node
    return node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else None


def _handled(name, guards, namespace):
    """Whether an exception type called name is caught by one of the guard names."""
    if name in guards or guards & _CATCH_ALL:
        return True
    cls = namespace.get(name, getattr(builtins, name, None))
    return isinstance(cls, type) and any(base.__name__ in guards for base in cls.__mro__)


def _callee(call, namespace):
    func = call.func
    if isinstance(func, ast.Name):
        target = namespace.get(func.id)
    elif isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        target = getattr(namespace.get(func.value.id), func.attr, None)
    else:
        return []
    if not (getattr(target, '__module__', None) or '').startswith('sipi'):
        return []
    if inspect.isfunction(target):
        return [target]
    if inspect.isclass(target):
        return [m for m in (vars(target).get('__init__'), vars(target).get('__post_init__'))
                if inspect.isfunction(m)]
    return []


def raised_types(function, depth=PROPAGATION_DEPTH, _memo=None):
    """Exception types function raises itself or lets through from the sipi functions it calls.

    A heuristic: it follows direct calls of module-level sipi functions and classes to
    ``depth`` levels and drops a type that an enclosing ``try`` catches; calls through
    variables, methods of other objects and the engine are not followed.
    """
    memo = {} if _memo is None else _memo
    if (function, depth) in memo:
        return memo[function, depth]
    memo[function, depth] = set()
    try:
        tree = ast.parse(inspect.cleandoc('\n' + inspect.getsource(function)))
    except (OSError, TypeError, SyntaxError):
        return set()
    namespace = getattr(function, '__globals__', {})
    found = set()

    def visit(node, guards):
        if isinstance(node, ast.Try):
            caught = set()
            for handler in node.handlers:
                if handler.type is None:
                    caught.add('BaseException')
                elif isinstance(handler.type, ast.Tuple):
                    caught.update(_exception_name(e) for e in handler.type.elts)
                else:
                    caught.add(_exception_name(handler.type))
            for child in node.body:
                visit(child, guards | caught)
            for child in node.handlers + node.orelse + node.finalbody:
                visit(child, guards)
            return
        if node is not tree.body[0] and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
            return  # a nested definition runs later, if at all
        if isinstance(node, ast.Raise) and node.exc is not None:
            name = _exception_name(node.exc)
            if name and name[:1].isupper() and not _handled(name, guards, namespace):
                found.add(name)
        if isinstance(node, ast.Call) and depth > 0:
            for target in _callee(node, namespace):
                found.update(n for n in raised_types(target, depth - 1, memo) if not _handled(n, guards, namespace))
        for child in ast.iter_child_nodes(node):
            visit(child, guards)

    visit(tree.body[0], set())
    memo[function, depth] = found
    return found


def _own_functions(obj):
    if not inspect.isclass(obj):
        return [obj]
    functions = []
    for value in vars(obj).values():
        value = getattr(value, '__func__', value)
        if isinstance(value, property):
            functions += [f for f in (value.fget, value.fset) if f is not None]
        elif inspect.isfunction(value):
            functions.append(value)
    # Only SIPI's own code: Python 3.13 dataclasses add __replace__ (module dataclasses),
    # whose TypeError would otherwise count as the class's own raise on that version only.
    return [f for f in functions if (getattr(f, '__module__', None) or '').startswith('sipi')]


def unnamed_errors(objects):
    """(name, type) for each exception type a name lets through from the functions it calls
    but neither raises itself nor names in its docstring (its own raises are checked by
    undocumented_errors)."""
    missing = []
    for name, obj in objects:
        doc = api.own_doc(obj)
        functions = _own_functions(obj)
        own = set().union(set(), *(raised_types(f, 0) for f in functions))
        types = set().union(set(), *(raised_types(f) for f in functions)) - own
        for kind in sorted(types):
            if not re.search(r'\b' + re.escape(kind) + r'\b', doc):
                missing.append((name, kind))
    return missing


def test_every_error_a_name_lets_through_is_named():
    found = unnamed_errors(_public())
    import sipi
    allowed = {(name, kind) for name, kind in found
               if (name, kind) in UNREACHABLE or (getattr(sipi, name).__module__, kind) in UNREACHABLE}
    assert sorted(set(found) - allowed) == []
    used = {key for key in UNREACHABLE for name, kind in allowed
            if key[1] == kind and key[0] in (name, getattr(sipi, name).__module__)}
    assert sorted(set(UNREACHABLE) - used) == [], 'remove entries that no longer apply from UNREACHABLE'


def test_every_public_function_has_a_code_example():
    assert functions_without_examples(_public(), example_code()) == []


EXAMPLE = re.compile(r'Example:\s+((?:docs/)\S+?\.md)\s+(?:runs|describes when)\s+([\w.]+)')
# Classes shown only by slow (daily) examples; the count may only fall.
DAILY_ONLY_CLASSES = 14


def _mentioned(name, code):
    return re.search(r'(?<![\w])' + re.escape(name) + r'(?!\w)', code) is not None


def classes_without_examples(objects, code, root=ROOT, slow=''):
    """Classes in no run example (slow ones included) and without an Example paragraph that
    points somewhere."""
    missing = []
    for name, obj in objects:
        if not inspect.isclass(obj) or _mentioned(name, code) or _mentioned(name, slow):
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


def daily_only_classes(objects, code, slow):
    """Classes that appear in slow example code but in no example every run executes."""
    return [name for name, obj in objects
            if inspect.isclass(obj) and not _mentioned(name, code) and _mentioned(name, slow)]


RETURNS = re.compile(r'^Returns:', re.M)
# Public name -> why no user page needs to mention it. An entry that no longer applies fails.
WITHOUT_USER_PAGE = {
    '__version__': 'package metadata, read by tools and shown by pip; no analysis uses it',
}


def functions_without_returns(objects):
    """Public functions whose docstring has no Returns: paragraph."""
    return [name for name, obj in objects
            if not inspect.isclass(obj) and not RETURNS.search(api.own_doc(obj))]


def test_every_public_function_has_a_returns_paragraph():
    assert functions_without_returns(_public()) == []


def names_without_user_page(names, root=ROOT):
    """Names that no page of docs/packages/sipi mentions, the generated API reference aside."""
    text = '\n'.join(path.read_text(encoding='utf-8')
                     for path in sorted((root / 'docs/packages/sipi').glob('*.md'))
                     if path.as_posix() != (root / api.EN_PAGE).as_posix())
    return [name for name in names if not _mentioned(name, text)]


def test_every_public_name_is_on_a_user_page():
    import sipi
    assert names_without_user_page(sipi.__all__) == sorted(WITHOUT_USER_PAGE, key=sipi.__all__.index)


def test_every_public_class_has_an_example():
    code, slow = example_code(), slow_example_code()
    assert classes_without_examples(_public(), code, slow=slow) == []
    daily = daily_only_classes(_public(), code, slow)
    assert len(daily) <= DAILY_ONLY_CLASSES, daily
    assert len(daily) == DAILY_ONLY_CLASSES, f'lower DAILY_ONLY_CLASSES to {len(daily)}: {daily}'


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
    globals()['_planted_check'] = strict
    def passes_on(width):
        """Calls a checker; its own TypeError is left to undocumented_errors."""
        _planted_check(width)
        if width > 1:
            raise TypeError('width must be at most 1')
    def names_it(width):
        """Calls a checker, which raises ValueError."""
        _planted_check(width)
    def guarded(width):
        """Calls a checker inside a handler."""
        try:
            _planted_check(width)
        except ValueError:
            return None
    passes_on.__module__ = names_it.__module__ = guarded.__module__ = 'sipi.planted'
    strict.__module__ = 'sipi.planted'
    try:
        assert unnamed_errors([('passes_on', passes_on), ('names_it', names_it),
                               ('guarded', guarded)]) == [('passes_on', 'ValueError')]
    finally:
        del globals()['_planted_check']

    class Shown:
        """Appears in the example code."""
    class Linked:
        """A result.

        Example: docs/packages/sipi/group_delay.md runs group_delay, which returns it.
        """
    class Dangling:
        """Example: docs/packages/sipi/no_such_page.md runs nothing, which returns it."""
    class Daily:
        """Appears only in a slow block."""
    class Documented:
        """Example: docs/packages/sipi/group_delay.md documents group_delay, which returns it."""
    objects = [('Shown', Shown), ('Linked', Linked), ('Dangling', Dangling), ('Daily', Daily),
               ('Documented', Documented)]
    assert classes_without_examples(objects, 'x = Shown()', slow='y = Daily()') == [
        'Dangling', 'Documented']
    assert daily_only_classes(objects, 'x = Shown()', 'y = Daily()') == ['Daily']
    def answers(width):
        """A line.

        Returns: the width.
        """
    assert functions_without_returns([('line', line), ('answers', answers), ('Shown', Shown)]) == ['line']
    assert names_without_user_page(['group_delay', 'no_such_public_name']) == ['no_such_public_name']
    assert functions_without_examples([('line', line), ('bare', bare)],
                                      'x = line(1.)\nbaref = 2') == ['bare']
