# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""The docstrings of the public API agree with the signatures they describe.

Checks every name of ``sipi.__all__``:

- it has its own docstring, and the docstring names a unit when a parameter is a
  physical quantity (the ``--gaps`` report of ``tools/api_reference.py`` is empty);
- a default the docstring states (``x defaults to 3``, ``x (default 3)``, ``x (>= 0, default 3)``,
  ``default x=3``, ``x=3 (the default)``) is the default of parameter ``x``;
- an identifier in the docstring that is close to one of its parameter names
  (a likely stale rename such as ``search_tolerence`` for ``search_tolerance``) is a parameter or
  attribute of some public name, or a saved-document key of a parameter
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
    known = set()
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
