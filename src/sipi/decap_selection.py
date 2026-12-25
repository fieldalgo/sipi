# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""Decoupling capacitor selection for a lumped PDN (experimental; not exported from ``sipi``).

The network is one node between the planes with parallel branches to the other plane:

- an optional regulator, ``sipi.pdn.Vrm``: R + j omega L;
- an optional plane capacitance C_p: 1 / (j omega C_p);
- capacitors already on the board, each a ``sipi.pdn.Decap`` with a count;
- candidate parts i = 1..K, each a ``Decap`` placed n_i = 0..max_count_i times.

    Z(f) = 1 / (Y_vrm + Y_plane + sum_fixed m_j / Z_j + sum_i n_i / Z_i)

with Z_i = ESR + j omega (ESL + mounting inductance) + 1 / (j omega C). A combination
with no branch at all has Z = infinity.

The constraint is |Z(f)| <= Z_target(f) at every evaluation frequency; nothing
between the samples is judged. The margin of a combination is
max_f |Z(f)| / Z_target(f), and it meets the target when the margin is <= 1.

``select_decaps`` evaluates every combination with sum n_i <= max_parts (exhaustive
search) and ranks them lexicographically:

1. fewest parts, sum n_i;
2. lowest total cost, sum n_i cost_i (only when every part has a cost);
3. smallest margin;
4. tie-break: the count vector (n_1, ..., n_K) in parts-list order that is
   lexicographically smallest, so an earlier part is placed fewer times.

When no combination meets the target, the result is "none" with the closest
combination: smallest margin, then fewest parts, lowest cost and the same tie-break.
The same input always gives the same combination on one platform: every sum is
taken in a fixed order and the ranking compares exact values.

``DecapSelectionDocument`` is the saved input ``sipi.decap-selection/1``.

exp(+j omega t); frequencies in Hz, impedances in ohm, capacitance in F, inductance in H.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass

import numpy as np

from ._validation import _integer, _json_copy, _keys, _number, _unique_object
from .pdn import Decap, Vrm

__all__ = ["DecapPart", "DecapSelection", "DecapSelectionDocument", "decap_combinations",
           "select_decaps", "target_from_table", "SCHEMA", "RANKING"]

SCHEMA = "sipi.decap-selection/1"
#: Most candidate parts, placements of one part, parts of a combination, fixed entries.
MAX_PARTS = 16
MAX_COUNT = 64
MAX_TOTAL = 64
MAX_FIXED = 100
MAX_FIXED_COUNT = 10000
MAX_FREQUENCIES = 2000
MAX_TABLE = 1000
#: Most combinations one search evaluates, and most combinations x frequencies x (parts + 1).
MAX_COMBINATIONS = 1_000_000
MAX_WORK = 500_000_000
#: Combinations evaluated together.
CHUNK = 4096
RANKING = ("fewest parts, then lowest total cost (when every part has a cost), then smallest "
           "margin max |Z| / Z_target, then the count vector in parts-list order that is "
           "lexicographically smallest")
CLOSEST_RANKING = ("smallest margin, then fewest parts, then lowest total cost (when every part "
                   "has a cost), then the count vector in parts-list order that is "
                   "lexicographically smallest")


@dataclass(frozen=True)
class DecapPart:
    """A candidate part: a ``Decap`` that may be placed 0..max_count times, at an optional cost."""

    name: str
    decap: Decap
    max_count: int
    cost: float | None = None

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name or len(self.name) > 64:
            raise ValueError("a part name must be a string of 1..64 characters")
        if not isinstance(self.decap, Decap):
            raise ValueError(f"part {self.name!r} needs a sipi.pdn.Decap")
        _integer(f"part {self.name!r} max_count", self.max_count, 0, MAX_COUNT)
        if self.cost is not None:
            cost = _number(self.cost, f"part {self.name!r} cost")
            if cost < 0:
                raise ValueError(f"part {self.name!r} cost must be >= 0")
            object.__setattr__(self, "cost", cost)


def decap_combinations(max_counts, max_parts) -> int:
    """Number of count vectors with 0 <= n_i <= max_counts[i] and sum n_i <= max_parts."""
    ways = [1] + [0] * max_parts
    for limit in max_counts:
        new = [0] * (max_parts + 1)
        for total, count in enumerate(ways):
            if count:
                for n in range(min(limit, max_parts - total) + 1):
                    new[total + n] += count
        ways = new
    return sum(ways)


def _enumerate(max_counts, max_parts):
    """(M, K) int64 array of every count vector, sum <= max_parts."""
    rows = np.zeros((1, 0), dtype=np.int64)
    for limit in max_counts:
        used = rows.sum(axis=1)
        parts = []
        for n in range(limit + 1):
            keep = rows[used + n <= max_parts]
            if len(keep):
                parts.append(np.hstack([keep, np.full((len(keep), 1), n, dtype=np.int64)]))
        rows = np.vstack(parts)
    return rows


def target_from_table(frequency, table):
    """Z_target at ``frequency`` from [(f_k, Z_k)]: linear in log f and log Z between points.

    The table needs at least two points with increasing frequency, and every
    frequency must lie inside [f_first, f_last].
    """
    f = np.asarray(frequency, dtype=float)
    points = np.asarray(table, dtype=float)
    if points.ndim != 2 or points.shape[1] != 2 or len(points) < 2:
        raise ValueError("a target table needs at least two [frequency, impedance] points")
    if np.any(points <= 0) or not np.all(np.isfinite(points)):
        raise ValueError("target table frequencies and impedances must be finite and > 0")
    if np.any(np.diff(points[:, 0]) <= 0):
        raise ValueError("target table frequencies must increase")
    if np.any(f < points[0, 0]) or np.any(f > points[-1, 0]):
        raise ValueError("the frequency band must lie inside the target table")
    return np.exp(np.interp(np.log(f), np.log(points[:, 0]), np.log(points[:, 1])))


@dataclass(frozen=True)
class DecapSelection:
    """Result of ``select_decaps``.

    status:        "selected" (a combination meets the target) or "none"
    counts:        the chosen combination (the closest one when status is "none"), one per part
    parts, cost:   its number of parts and total cost (None unless every part has a cost)
    margin:        its max |Z| / Z_target, and frequency_at_margin where that occurs (first)
    impedance:     its |Z| at every frequency (ohm)
    combinations:  number of combinations evaluated
    """

    status: str
    part_names: tuple
    counts: tuple
    parts: int
    cost: float | None
    margin: float
    frequency_at_margin: float
    frequency: np.ndarray
    target: np.ndarray
    impedance: np.ndarray
    combinations: int

    @property
    def met(self):
        return self.status == "selected"

    def to_dict(self):
        chosen = dict(counts=[dict(name=n, count=int(c)) for n, c in zip(self.part_names, self.counts)],
                      parts=int(self.parts), cost=self.cost,
                      margin=None if not math.isfinite(self.margin) else float(self.margin),
                      frequency_at_margin_hz=float(self.frequency_at_margin),
                      impedance_ohms=[None if not math.isfinite(v) else float(v) for v in self.impedance])
        return dict(model="lumped-decap-selection", status=self.status,
                    selection=chosen if self.met else None, closest=None if self.met else chosen,
                    ranking=RANKING if self.met else CLOSEST_RANKING,
                    combinations=int(self.combinations), coverage="frequency-samples-only",
                    frequency_hz=self.frequency.tolist(), target_ohms=self.target.tolist())


def select_decaps(frequency, target, parts, *, max_parts, vrm=None, plane_capacitance=0.0,
                  fixed=()) -> DecapSelection:
    """Exhaustive decap selection; see the module docstring for the model and the ranking.

    frequency:         (F,) evaluation frequencies (Hz, > 0)
    target:            Z_target in ohm: one value, or (F,) values per frequency
    parts:             sequence of ``DecapPart`` (unique names, at most 16)
    max_parts:         most parts of one combination, 0..64
    vrm:               optional ``sipi.pdn.Vrm``
    plane_capacitance: plane capacitance in F (>= 0; 0 leaves it out)
    fixed:             sequence of (Decap, count) already on the board

    Raises ValueError for invalid input or more than MAX_COMBINATIONS combinations, or
    more than MAX_WORK combinations x frequencies x (parts + 1), before evaluating any.
    """
    f = np.asarray(frequency, dtype=float)
    if f.ndim != 1 or not 1 <= len(f) <= MAX_FREQUENCIES or not np.all(np.isfinite(f)) or np.any(f <= 0):
        raise ValueError(f"frequency must hold 1..{MAX_FREQUENCIES} finite values > 0")
    z_target = np.broadcast_to(np.asarray(target, dtype=float), f.shape).copy()
    if not np.all(np.isfinite(z_target)) or np.any(z_target <= 0):
        raise ValueError("target impedances must be finite and > 0")
    parts = tuple(parts)
    if len(parts) > MAX_PARTS or any(not isinstance(p, DecapPart) for p in parts):
        raise ValueError(f"parts must be at most {MAX_PARTS} DecapPart")
    names = [p.name for p in parts]
    if len(set(names)) != len(names):
        raise ValueError("part names must be unique")
    _integer("max_parts", max_parts, 0, MAX_TOTAL)
    costs = [p.cost for p in parts]
    if any(c is None for c in costs) and any(c is not None for c in costs):
        raise ValueError("give a cost for every part or for none")
    priced = bool(parts) and costs[0] is not None
    plane_capacitance = _number(plane_capacitance, "plane_capacitance")
    if plane_capacitance < 0:
        raise ValueError("plane_capacitance must be >= 0")
    if vrm is not None and not isinstance(vrm, Vrm):
        raise ValueError("vrm must be a sipi.pdn.Vrm")
    fixed = tuple(fixed)
    if len(fixed) > MAX_FIXED:
        raise ValueError(f"at most {MAX_FIXED} fixed entries")
    for decap, count in fixed:
        if not isinstance(decap, Decap):
            raise ValueError("a fixed entry needs a sipi.pdn.Decap")
        _integer("fixed count", count, 1, MAX_FIXED_COUNT)

    max_counts = [p.max_count for p in parts]
    total = decap_combinations(max_counts, max_parts)
    if total > MAX_COMBINATIONS:
        raise ValueError(f"{total} combinations exceed the limit of {MAX_COMBINATIONS}")
    if total * len(f) * (len(parts) + 1) > MAX_WORK:
        raise ValueError(f"{total} combinations at {len(f)} frequencies exceed the work limit")

    w = 2.0 * np.pi * f
    base = np.zeros(len(f), dtype=complex)
    if vrm is not None:
        base = base + 1.0 / vrm.impedance(f)
    if plane_capacitance > 0:
        base = base + 1j * w * plane_capacitance
    for decap, count in fixed:
        base = base + count / decap.impedance(f)
    admittance = [1.0 / p.decap.impedance(f) for p in parts]

    vectors = _enumerate(max_counts, max_parts)
    margins = np.empty(len(vectors))
    for start in range(0, len(vectors), CHUNK):
        block = vectors[start:start + CHUNK]
        y = np.broadcast_to(base, (len(block), len(f))).copy()
        for i, yi in enumerate(admittance):
            y += block[:, i, None] * yi[None, :]
        with np.errstate(divide="ignore"):
            margins[start:start + CHUNK] = np.max(1.0 / np.abs(y) / z_target[None, :], axis=1)
    sizes = vectors.sum(axis=1)
    cost = np.zeros(len(vectors))
    if priced:
        for i, c in enumerate(costs):
            cost = cost + vectors[:, i] * c
    columns = [vectors[:, i] for i in reversed(range(len(parts)))]
    met = margins <= 1.0
    if np.any(met):
        index = np.flatnonzero(met)
        order = np.lexsort([*(c[index] for c in columns), margins[index], cost[index], sizes[index]])
        best = int(index[order[0]])
        status = "selected"
    else:
        order = np.lexsort([*columns, cost, sizes, margins])
        best = int(order[0])
        status = "none"

    counts = vectors[best]
    y = base.copy()
    for i, yi in enumerate(admittance):
        y = y + counts[i] * yi
    with np.errstate(divide="ignore"):
        impedance = 1.0 / np.abs(y)
    ratio = impedance / z_target
    return DecapSelection(
        status=status, part_names=tuple(names), counts=tuple(int(c) for c in counts),
        parts=int(sizes[best]), cost=float(cost[best]) if priced else None,
        margin=float(np.max(ratio)), frequency_at_margin=float(f[int(np.argmax(ratio))]),
        frequency=f.copy(), target=z_target, impedance=impedance, combinations=int(total))


def _nonnegative(value, where):
    value = _number(value, where)
    if value < 0:
        raise ValueError(f"{where} must be >= 0")
    return value


def _positive(value, where):
    value = _number(value, where)
    if value <= 0:
        raise ValueError(f"{where} must be > 0")
    return value


_DECAP_KEYS = ("capacitance_f", "esr_ohms", "esl_h", "mounting_inductance_h")


def _decap(entry, where):
    decap = Decap(capacitance=_positive(entry["capacitance_f"], f"{where} capacitance_f"),
                  esr=_nonnegative(entry["esr_ohms"], f"{where} esr_ohms"),
                  esl=_nonnegative(entry["esl_h"], f"{where} esl_h"),
                  mounting_inductance=_nonnegative(entry["mounting_inductance_h"],
                                                   f"{where} mounting_inductance_h"))
    return decap, dict(capacitance_f=decap.capacitance, esr_ohms=decap.esr, esl_h=decap.esl,
                       mounting_inductance_h=decap.mounting_inductance)


def _name(value, where):
    if not isinstance(value, str) or not value or len(value) > 64:
        raise ValueError(f"{where} name must be a string of 1..64 characters")
    return value


class DecapSelectionDocument:
    """Strict ``sipi.decap-selection/1``: band, target, fixed network, candidate parts, search.

    frequency: dict(start_hz, stop_hz, points): ``points`` log-spaced frequencies from
               start to stop inclusive (one frequency when start equals stop)
    target:    dict(impedance_ohms) for a constant, or dict(table=[dict(frequency_hz,
               impedance_ohms), ...]) interpolated linearly in log f and log Z; the band
               must lie inside the table
    vrm:       null or dict(resistance_ohms, inductance_h)
    plane_capacitance_f: >= 0 (0 leaves it out)
    fixed:     list of dict(name, capacitance_f, esr_ohms, esl_h, mounting_inductance_h, count)
    parts:     list of dict(name, capacitance_f, esr_ohms, esl_h, mounting_inductance_h,
               max_count, cost); cost is a number >= 0 for every part or null for every part
    search:    dict(max_parts)

    ``analyze`` returns the ``DecapSelection``; ``result_record`` the saved result.
    Example: docs/packages/sipi/decap_selection.md.
    """

    def __init__(self, frequency, target, parts, *, max_parts, vrm=None, plane_capacitance=0.0,
                 fixed=()):
        self._assign(dict(schema=SCHEMA, frequency=frequency, target=target, vrm=vrm,
                          plane_capacitance_f=plane_capacitance, fixed=list(fixed), parts=list(parts),
                          search=dict(max_parts=max_parts)))

    def _assign(self, data):
        data = _json_copy(data)
        _keys(data, ("schema", "frequency", "target", "vrm", "plane_capacitance_f", "fixed", "parts",
                     "search"), where="decap-selection")
        if data["schema"] != SCHEMA:
            raise ValueError("unsupported decap-selection schema")

        band = data["frequency"]
        _keys(band, ("start_hz", "stop_hz", "points"), where="decap-selection frequency")
        start = _positive(band["start_hz"], "start_hz")
        stop = _positive(band["stop_hz"], "stop_hz")
        points = _integer("points", band["points"], 1, MAX_FREQUENCIES)
        if start > stop:
            raise ValueError("start_hz must not exceed stop_hz")
        if start == stop and points != 1:
            raise ValueError("one frequency (start_hz equal to stop_hz) needs points 1")
        if start < stop and points < 2:
            raise ValueError("a band (start_hz below stop_hz) needs at least 2 points")
        frequency = np.array([start]) if points == 1 else np.geomspace(start, stop, points)

        target = data["target"]
        if not isinstance(target, dict) or len(target) != 1:
            raise ValueError("target must be an object with exactly one of impedance_ohms, table")
        if "impedance_ohms" in target:
            value = _positive(target["impedance_ohms"], "target impedance_ohms")
            z_target = np.full(len(frequency), value)
            target = dict(impedance_ohms=value)
        elif "table" in target:
            table = target["table"]
            if not isinstance(table, list) or not 2 <= len(table) <= MAX_TABLE:
                raise ValueError(f"target table must hold 2..{MAX_TABLE} points")
            rows = []
            for k, row in enumerate(table):
                _keys(row, ("frequency_hz", "impedance_ohms"), where=f"target table point {k}")
                rows.append(dict(frequency_hz=_positive(row["frequency_hz"], f"target table point {k} frequency_hz"),
                                 impedance_ohms=_positive(row["impedance_ohms"],
                                                          f"target table point {k} impedance_ohms")))
            z_target = target_from_table(frequency, [[r["frequency_hz"], r["impedance_ohms"]] for r in rows])
            target = dict(table=rows)
        else:
            raise ValueError("target must be an object with exactly one of impedance_ohms, table")

        vrm = data["vrm"]
        vrm_object = None
        if vrm is not None:
            _keys(vrm, ("resistance_ohms", "inductance_h"), where="decap-selection vrm")
            vrm_object = Vrm(_nonnegative(vrm["resistance_ohms"], "vrm resistance_ohms"),
                             _nonnegative(vrm["inductance_h"], "vrm inductance_h"))
            vrm = dict(resistance_ohms=vrm_object.resistance, inductance_h=vrm_object.inductance)
        plane = _nonnegative(data["plane_capacitance_f"], "plane_capacitance_f")

        fixed, fixed_objects = [], []
        if not isinstance(data["fixed"], list) or len(data["fixed"]) > MAX_FIXED:
            raise ValueError(f"fixed must be a list of at most {MAX_FIXED} entries")
        for k, entry in enumerate(data["fixed"]):
            _keys(entry, ("name", *_DECAP_KEYS, "count"), where=f"fixed entry {k}")
            name = _name(entry["name"], f"fixed entry {k}")
            decap, canonical = _decap(entry, f"fixed {name!r}")
            count = _integer(f"fixed {name!r} count", entry["count"], 1, MAX_FIXED_COUNT)
            fixed.append(dict(name=name, **canonical, count=count))
            fixed_objects.append((decap, count))
        if len({e["name"] for e in fixed}) != len(fixed):
            raise ValueError("fixed entry names must be unique")

        parts, part_objects = [], []
        if not isinstance(data["parts"], list) or len(data["parts"]) > MAX_PARTS:
            raise ValueError(f"parts must be a list of at most {MAX_PARTS} entries")
        for k, entry in enumerate(data["parts"]):
            _keys(entry, ("name", *_DECAP_KEYS, "max_count", "cost"), where=f"part {k}")
            name = _name(entry["name"], f"part {k}")
            decap, canonical = _decap(entry, f"part {name!r}")
            part = DecapPart(name, decap, entry["max_count"], entry["cost"])
            parts.append(dict(name=name, **canonical, max_count=part.max_count, cost=part.cost))
            part_objects.append(part)

        search = data["search"]
        _keys(search, ("max_parts",), where="decap-selection search")
        max_parts = _integer("max_parts", search["max_parts"], 0, MAX_TOTAL)

        names = [p.name for p in part_objects]
        if len(set(names)) != len(names):
            raise ValueError("part names must be unique")
        costs = [p.cost for p in part_objects]
        if any(c is None for c in costs) and any(c is not None for c in costs):
            raise ValueError("give a cost for every part or for none")
        total = decap_combinations([p.max_count for p in part_objects], max_parts)
        if total > MAX_COMBINATIONS:
            raise ValueError(f"{total} combinations exceed the limit of {MAX_COMBINATIONS}")
        if total * len(frequency) * (len(part_objects) + 1) > MAX_WORK:
            raise ValueError(f"{total} combinations at {len(frequency)} frequencies exceed the work limit")

        self._frequency, self._target = frequency, z_target
        self._options = dict(max_parts=max_parts, vrm=vrm_object, plane_capacitance=plane,
                             fixed=tuple(fixed_objects))
        self._parts = tuple(part_objects)
        self._data = dict(schema=SCHEMA, frequency=dict(start_hz=start, stop_hz=stop, points=points),
                          target=target, vrm=vrm, plane_capacitance_f=plane, fixed=fixed, parts=parts,
                          search=dict(max_parts=max_parts))

    @classmethod
    def from_dict(cls, data):
        out = cls.__new__(cls)
        out._assign(data)
        return out

    @classmethod
    def loads(cls, text):
        def reject(value):
            raise ValueError(f"nonfinite JSON number: {value}")
        return cls.from_dict(json.loads(text, object_pairs_hook=_unique_object, parse_constant=reject))

    def dumps(self):
        return json.dumps(self._data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)

    def to_dict(self):
        return json.loads(self.dumps())

    @property
    def frequency(self):
        """The evaluation frequencies (Hz)."""
        return self._frequency.copy()

    @property
    def target(self):
        """Z_target at every evaluation frequency (ohm)."""
        return self._target.copy()

    def analyze(self) -> DecapSelection:
        """``select_decaps`` on this document's frequencies, target, parts and network."""
        return select_decaps(self._frequency, self._target, self._parts, **self._options)

    def result_record(self, result) -> dict:
        """The saved result: ``DecapSelection.to_dict`` (an infinite |Z| or margin is null)."""
        return result.to_dict()
