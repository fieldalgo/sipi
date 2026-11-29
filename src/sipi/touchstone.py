# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Strict single-ended Touchstone input and explicit-condition comparison.

No file/network I/O, guessed port correspondence, impedance renormalization,
extrapolation or material fitting. Arbitrary imported S need not be passive.
"""
from __future__ import annotations

from dataclasses import dataclass
from numbers import Integral
import re

import numpy as np

from .network import LineNetwork
from .parameter_network import impedance_network, admittance_network
from .hybrid_parameters import hybrid_network, inverse_hybrid_network

__all__ = ['loads_touchstone', 'loads_touchstone_parameters', 'loads_touchstone_hybrid', 'loads_touchstone_normalized', 'NetworkComparison', 'compare_networks',
           'read_touchstone', 'dumps_touchstone', 'TouchstoneData', 'TouchstoneNoise']

_UNITS = {'hz':1.,'khz':1e3,'mhz':1e6,'ghz':1e9}
_NUMBER = re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\Z')


def _number(value):
    if not _NUMBER.fullmatch(value):
        raise ValueError(f'invalid Touchstone number: {value!r}')
    result = float(value)
    if not np.isfinite(result):
        raise ValueError('Touchstone numbers must be finite')
    return result


def _count(value):
    if not re.fullmatch(r'[0-9]+',value) or int(value) <= 0:
        raise ValueError('Touchstone counts must be positive integers')
    return int(value)


def _options(line, *, allowed):
    unit,form,resistance,parameter = 'ghz','ma',50.,'s'
    words,seen = line[1:].lower().split(),set()
    i = 0
    while i < len(words):
        word = words[i]
        if word in _UNITS:
            key,unit = 'unit',word
        elif word in ('ri','ma','db'):
            key,form = 'format',word
        elif word in ('s','y','z','h','g'):
            key = 'parameter'
            if word not in allowed:
                raise ValueError('unsupported Touchstone parameter for this reader')
            parameter = word
        elif word == 'r':
            key = 'reference'
            i += 1
            if i == len(words):
                raise ValueError('R needs a positive reference resistance')
            resistance = _number(words[i])
            if resistance <= 0:
                raise ValueError('reference resistance must be positive')
        else:
            raise ValueError(f'unsupported option token: {word!r}')
        if key in seen:
            raise ValueError('duplicate option category')
        seen.add(key)
        i += 1
    if parameter not in allowed:
        raise ValueError('explicit '+' or '.join(p.upper() for p in allowed)+' parameter is required')
    return _UNITS[unit],form,resistance,parameter


def loads_touchstone(text, *, ports=None, port_names=None):
    """Read strict Touchstone 1.0/2.0 single-ended S samples into LineNetwork.

    Version 1 requires an explicit positive ports count. Version 2 declares it;
    a supplied count must match. Port names are caller-specified in file order,
    or neutral port1,port2,... labels; comments never assign physical pairing.
    RI/MA/DB, real positive per-port references and Full/Lower/Upper matrices
    are supported. Mixed-mode, noise and non-S parameters are rejected.
    """
    frequency,values,references,names,_ = _read_touchstone(
        text, ports=ports, port_names=port_names, allowed=('s',))
    return LineNetwork(frequency,values,references,names)


def loads_touchstone_parameters(text, *, z_ref, ports=None, port_names=None):
    """Read strict Touchstone2.0 physical Y/Z data at explicit target references.

    Accept only single-ended version2 Y[siemens]/Z[ohms]; target z_ref is a
    required positive real scalar/per-port value. File R/[Reference] values
    are syntax-checked but do not normalize version2 physical matrices or
    select the output reference. Use impedance_network/admittance_network
    with their unchanged finite/conditioning/residual gates.

    RI/MA/DB, frequency units, full/triangular matrices, two-port data order
    and caller names follow the strict S reader. Version1, S/H/G, mixed-mode
    and noise are rejected. No port pairing, passivity, physical accuracy,
    interpolation or measurement provenance is inferred. No file/network I/O.
    """
    frequency,values,_,names,parameter = _read_touchstone(
        text, ports=ports, port_names=port_names, allowed=('y','z'), require_version2=True)
    convert = admittance_network if parameter == 'y' else impedance_network
    return convert(frequency,values,z_ref=z_ref,names=names)


def loads_touchstone_hybrid(text, *, z_ref, ports=None, port_names=None):
    """Read strict Touchstone2.0 physical H/G data at explicit target references.

    Exactly two single-ended ports and an explicit H or G option are required.
    Mixed physical units follow hybrid_network/inverse_hybrid_network; version2
    R/[Reference] values are validated but do not scale H/G or select target
    z_ref. Convert directly with the existing finite/conditioning/residual gates.

    RI/MA/DB, frequency units, both two-port orders and Full/Lower/Upper formats
    follow the shared strict parser. Triangles mean numerical transpose symmetry,
    not hybrid reciprocity. Version1, S/Y/Z/defaultS, mixed mode and noise are
    rejected. No inferred passivity, physical accuracy, port pairing, interpolation
    or measurement provenance; no file/network I/O.
    """
    if isinstance(port_names, str):
        raise ValueError('port_names must be a sequence, not a string')
    frequency, values, _, names, parameter = _read_touchstone(
        text, ports=ports, port_names=port_names, allowed=('h', 'g'), require_version2=True)
    if values.shape[1:] != (2, 2):
        raise ValueError('hybrid Touchstone data requires exactly two ports')
    convert = hybrid_network if parameter == 'h' else inverse_hybrid_network
    return convert(frequency, values, z_ref=z_ref, names=names)


def loads_touchstone_normalized(text, *, ports, z_ref, port_names=None):
    """Read strict version1.0 normalized Y/Z/H/G with explicit output references.

    ports and target z_ref are required; H/G need exactly two ports. The
    scalar option R (default50ohms) normalizes input values, independently of
    the positive-real output target. Recover physical Z=R*Zn and Y=Yn/R;
    H11=R*Hn11,H22=Hn22/R;G11=Gn11/R,G22=R*Gn22. Hybrid off-diagonals
    remain dimensionless. Reject nonfinite recovered values before conversion.

    Reuse strict RI/MA/DB, Hz/kHz/MHz/GHz and the version1 two-port21_12 order.
    Call the existing physical converter once with its unchanged numerical gates.
    Version2, S/defaultS, multiple reference values, mixed/noise and unsupported
    metadata are rejected. No implicit port count, file I/O, interpolation,
    passivity/causality or measurement provenance is inferred.
    """
    if isinstance(port_names, str):
        raise ValueError('port_names must be a sequence, not a string')
    frequency, values, references, names, parameter = _read_touchstone(
        text, ports=ports, port_names=port_names, allowed=('y', 'z', 'h', 'g'),
        require_version1=True)
    if parameter in ('h', 'g') and values.shape[1:] != (2, 2):
        raise ValueError('hybrid Touchstone data requires exactly two ports')
    resistance = references[0]
    physical = np.array(values, dtype=complex, copy=True)
    with np.errstate(over='ignore', under='ignore', invalid='ignore', divide='ignore'):
        if parameter == 'z':
            physical *= resistance
        elif parameter == 'y':
            physical /= resistance
        elif parameter == 'h':
            physical[:, 0, 0] *= resistance
            physical[:, 1, 1] /= resistance
        else:
            physical[:, 0, 0] /= resistance
            physical[:, 1, 1] *= resistance
    if not np.all(np.isfinite(physical)):
        raise ValueError('normalized input exceeds finite physical scales')
    convert = {'z': impedance_network, 'y': admittance_network,
               'h': hybrid_network, 'g': inverse_hybrid_network}[parameter]
    return convert(frequency, physical, z_ref=z_ref, names=names)


def _read_touchstone(text, *, ports, port_names, allowed, require_version2=False, require_version1=False):
    parsed = _parse(text, ports=ports, allowed=allowed, require_version2=require_version2,
                    require_version1=require_version1)
    if parsed['mixed_mode_order'] is not None:
        raise ValueError('[Mixed-Mode Order] needs an explicit choice: read_touchstone(..., '
                         "mixed_mode='single-ended' or 'mixed-mode')")
    if parsed['noise'] is not None:
        raise ValueError("noise data is present; read_touchstone(..., noise='keep') keeps it")
    n = len(parsed['references'])
    names = tuple(f'port{i+1}' for i in range(n)) if port_names is None else tuple(port_names)
    if len(names) != n:
        raise ValueError('port_names count must match the file')
    return parsed['frequency'], parsed['values'], parsed['references'], names, parsed['parameter']


def _mixed_order(arg, n):
    """Parse [Mixed-Mode Order] tokens into (kind, ports) with 0-based ports."""
    tokens = arg.split()
    if len(tokens) != n:
        raise ValueError('[Mixed-Mode Order] needs one entry per matrix row')
    entries, seen = [], set()
    for token in tokens:
        match = re.fullmatch(r'([DCS])(\d+)(?:,(\d+))?', token, re.I)
        if not match or (match.group(1).upper() == 'S') != (match.group(3) is None):
            raise ValueError(f'malformed [Mixed-Mode Order] entry: {token!r}')
        kind = match.group(1).upper()
        group = tuple(int(x)-1 for x in match.group(2, 3) if x is not None)
        if any(not 0 <= p < n for p in group) or len(set(group)) != len(group):
            raise ValueError(f'[Mixed-Mode Order] entry {token!r} names an invalid port')
        if (kind, group) in seen:
            raise ValueError(f'duplicate [Mixed-Mode Order] entry: {token!r}')
        seen.add((kind, group))
        entries.append((kind, group))
    used = []
    for kind, group in entries:
        if kind in ('S', 'D'):
            used.extend(group)
        if kind == 'D' and ('C', group) not in seen:
            raise ValueError(f'differential pair {group[0]+1},{group[1]+1} needs its common-mode entry')
        if kind == 'C' and ('D', group) not in seen:
            raise ValueError(f'common-mode pair {group[0]+1},{group[1]+1} needs its differential entry')
    if sorted(used) != list(range(n)):
        raise ValueError('[Mixed-Mode Order] must use every physical port exactly once')
    return [(kind, group) for kind, group in entries]


def _mixed_matrix(order, n):
    """Real orthogonal M with mixed-mode waves = M @ single-ended waves.

    D i,j: (a_i - a_j)/sqrt2 and C i,j: (a_i + a_j)/sqrt2, i the positive port;
    the same definition as LineNetwork.mixed_mode (Vd = Vi - Vj, Vc = (Vi+Vj)/2).
    """
    m = np.zeros((n, n))
    for row, (kind, group) in enumerate(order):
        if kind == 'S':
            m[row, group[0]] = 1.
        else:
            m[row, group[0]] = 1/np.sqrt(2)
            m[row, group[1]] = (-1 if kind == 'D' else 1)/np.sqrt(2)
    return m


def _parse(text, *, ports, allowed, require_version2=False, require_version1=False):
    if not isinstance(text,str) or any(ord(c)>126 or (ord(c)<32 and c not in '\t\r\n') for c in text):
        raise ValueError('Touchstone input must be ASCII text')
    if ports is not None and (isinstance(ports,bool) or not isinstance(ports,Integral) or ports <= 0):
        raise ValueError('ports must be a positive integer')
    lines = [line.split('!',1)[0].rstrip() for line in text.splitlines()]
    lines = [line for line in lines if line.strip()]
    if not lines:
        raise ValueError('empty Touchstone input')
    version2 = bool(re.fullmatch(r'\[version\][ \t]+2\.0',lines[0],re.I))
    if require_version2 and not version2:
        raise ValueError('physical parameter reader requires Touchstone version2.0')
    if require_version1 and version2:
        raise ValueError('normalized parameter reader requires Touchstone version1.0')
    if version2:
        lines = lines[1:]
    elif lines[0].lstrip().startswith('['):
        raise ValueError('unsupported or malformed Touchstone version')
    if not lines or not lines[0].lstrip().startswith('#'):
        raise ValueError('Touchstone option line is required first')
    scale,form,reference,parameter = _options(lines[0].lstrip(), allowed=allowed)
    lines = lines[1:]
    metadata,values,rows = {},[],[]
    noise_values = []
    data,ended,information,noise_block = not version2,False,False,False
    pending_reference = False
    for line in lines:
        stripped = line.strip()
        if ended:
            raise ValueError('content after [End]')
        if information:
            if stripped.lower() == '[end information]':
                information = False
            continue
        if stripped.startswith('#'):
            raise ValueError('multiple option lines are not supported')
        if stripped.startswith('['):
            if not version2 or not line.startswith('['):
                raise ValueError('version-2 keywords must start in column one')
            match = re.fullmatch(r'\[([A-Za-z -]+)\](?:[ \t]+(.*))?',line)
            if not match:
                raise ValueError('malformed Touchstone keyword')
            key,arg = match.group(1).lower(),(match.group(2) or '').strip()
            if key != key.strip() or '  ' in key:
                raise ValueError('malformed Touchstone keyword spacing')
            if key in metadata:
                raise ValueError(f'duplicate keyword: {key}')
            if key == 'end':
                if not data or arg:
                    raise ValueError('[End] must follow network data without arguments')
                ended = True
                continue
            if key == 'noise data':
                if not data or arg or 'number of noise frequencies' not in metadata:
                    raise ValueError('[Noise Data] must follow network data and [Number of Noise Frequencies]')
                metadata[key],noise_block = True,True
                continue
            if data:
                raise ValueError('only [Noise Data] and [End] are supported after network data')
            if not metadata and key != 'number of ports':
                raise ValueError('[Number of Ports] must follow the option line')
            if key in ('number of ports','number of frequencies','number of noise frequencies'):
                metadata[key] = _count(arg)
            elif key == 'reference':
                metadata[key] = [_number(v) for v in arg.split()]
            elif key == 'matrix format' and arg.lower() in ('full','lower','upper'):
                metadata[key] = arg.lower()
            elif key == 'two-port data order' and arg.lower() in ('21_12','12_21'):
                metadata[key] = arg.lower()
            elif key == 'mixed-mode order' and arg:
                metadata[key] = arg
            elif key == 'begin information' and not arg:
                metadata[key],information = True,True
            elif key == 'network data' and not arg:
                if 'number of frequencies' not in metadata:
                    raise ValueError('[Number of Frequencies] is required before data')
                metadata[key],data = True,True
            else:
                raise ValueError(f'unsupported keyword or argument: {key}')
            pending_reference = key == 'reference'
        elif pending_reference and not data:
            metadata['reference'].extend(_number(v) for v in stripped.split())
        elif noise_block:
            noise_values.append([_number(v) for v in stripped.split()])
        elif data:
            row = [_number(v) for v in stripped.split()]
            values.append(row)
            rows.append(len(row))
        else:
            raise ValueError('numeric data before [Network Data]')
    if information or (version2 and (not ended or not data)):
        raise ValueError('unterminated Touchstone block')
    n = metadata.get('number of ports',ports)
    if n is None:
        raise ValueError('version 1 requires an explicit ports count')
    if ports is not None and ports != n:
        raise ValueError('ports count does not match the file')
    if version2 and (('two-port data order' in metadata) != (n == 2)):
        raise ValueError('[Two-Port Data Order] is required exactly for two-port files')
    matrix = metadata.get('matrix format','full')
    entries = n*n if matrix == 'full' else n*(n+1)//2
    width = 1+2*entries
    if not version2 and n == 2:
        # Version-1 two-port noise rows (5 numbers) follow the network rows.
        split = next((i for i, row in enumerate(values) if len(row) == 5), None)
        if split is not None:
            noise_values, values, rows = values[split:], values[:split], rows[:split]
            if not values or noise_values[0][0] > values[-1][0]:
                raise ValueError('version-1 noise data must start at or below the last network frequency')
    flat = [v for row in values for v in row]
    if not flat or len(flat)%width:
        raise ValueError('incomplete Touchstone frequency record')
    if not version2 and n <= 2 and any(size != width for size in rows):
        raise ValueError('version-1 one/two-port records need one complete row; noise is unsupported')
    count = len(flat)//width
    if version2 and count != metadata['number of frequencies']:
        raise ValueError('frequency count does not match the data')
    noise = None
    if noise_values or 'number of noise frequencies' in metadata:
        if n != 2:
            raise ValueError('noise data is defined for two-port files only')
        if any(len(row) != 5 for row in noise_values):
            raise ValueError('noise rows need frequency, NFmin dB, |Gamma_opt|, angle and Rn')
        if version2 and len(noise_values) != metadata['number of noise frequencies']:
            raise ValueError('noise frequency count does not match the data')
        table = np.asarray(noise_values, dtype=float).reshape(-1, 5)
        if not len(table) or np.any(np.diff(table[:, 0]) <= 0) or np.any(table[:, 2] < 0) or np.any(table[:, 4] < 0):
            raise ValueError('noise data needs increasing frequencies and nonnegative |Gamma_opt| and Rn')
        noise = table
    z = metadata.get('reference',[reference]*n)
    if len(z) != n or np.any(np.asarray(z) <= 0):
        raise ValueError('[Reference] must give one positive resistance per port')
    raw = np.asarray(flat).reshape(count,width)
    pairs = raw[:,1:].reshape(count,entries,2)
    with np.errstate(over='ignore',invalid='ignore'):
        if form == 'ri':
            complex_values = pairs[:,:,0]+1j*pairs[:,:,1]
        else:
            magnitude = pairs[:,:,0]
            if form == 'ma' and np.any(magnitude < 0):
                raise ValueError('MA magnitudes cannot be negative')
            if form == 'db':
                magnitude = np.power(10.,magnitude/20)
            complex_values = magnitude*np.exp(1j*np.deg2rad(pairs[:,:,1]))
        frequency = raw[:,0]*scale
    if matrix == 'full':
        s = complex_values.reshape(count,n,n)
        if n == 2 and metadata.get('two-port data order','21_12') == '21_12':
            s = s.swapaxes(1,2)
    else:
        i,j = np.tril_indices(n) if matrix == 'lower' else np.triu_indices(n)
        s = np.empty((count,n,n),dtype=complex)
        s[:,i,j] = complex_values
        s[:,j,i] = complex_values  # Symmetry is transpose, not conjugate transpose.
    order = metadata.get('mixed-mode order')
    if order is not None:
        if parameter != 's':
            raise ValueError('[Mixed-Mode Order] is supported for S parameters only')
        order = _mixed_order(order, n)
    if noise is not None:
        noise = noise.copy()
        noise[:, 0] *= scale
    return dict(version='2.0' if version2 else '1', frequency=frequency, values=s,
                references=list(z), parameter=parameter, form=form, scale=scale,
                matrix_format=matrix, two_port_order=metadata.get('two-port data order'),
                mixed_mode_order=order, noise=noise, reference_option=reference)


@dataclass(frozen=True)
class NetworkComparison:
    """Model-minus-measured complex residual at model frequencies; no fit claim."""
    measured: LineNetwork
    model: LineNetwork
    interpolation: str

    @property
    def delta_s(self):
        result = self.model.s-self.measured.s
        result.setflags(write=False)
        return result

    @property
    def max_abs_error(self):
        return float(np.max(abs(self.delta_s)))


def compare_networks(measured,model,*,interpolation='none'):
    """Align measured samples to model frequencies under explicit conditions.

    Port names/order, basis and real reference impedances must match exactly.
    Default requires each model frequency in the measured samples. Opt-in
    'linear' interpolates real and imaginary S against Hz, within the measured
    range only. It does not establish causality, passivity or sampling adequacy.
    """
    if not isinstance(measured,LineNetwork) or not isinstance(model,LineNetwork):
        raise TypeError('comparison requires LineNetwork inputs')
    if (measured.port_names != model.port_names or measured.basis != model.basis
            or not np.array_equal(measured.z_ref,model.z_ref)):
        raise ValueError('port order, basis and reference impedances must match explicitly')
    if interpolation not in ('none','linear'):
        raise ValueError('interpolation must be none or linear')
    f = model.frequency
    if f[0] < measured.frequency[0] or f[-1] > measured.frequency[-1]:
        raise ValueError('comparison cannot extrapolate measured samples')
    if interpolation == 'none':
        indices = np.searchsorted(measured.frequency,f)
        if not np.array_equal(measured.frequency[indices],f):
            raise ValueError('model frequencies are absent from measured samples')
        s = measured.s[indices]
    else:
        flat = measured.s.reshape(len(measured.frequency),-1)
        s = np.column_stack([np.interp(f,measured.frequency,col.real)
                             +1j*np.interp(f,measured.frequency,col.imag) for col in flat.T])
        s = s.reshape(len(f),len(model.port_names),len(model.port_names))
    aligned = LineNetwork(f,s,measured.z_ref,measured.port_names,measured.basis)
    return NetworkComparison(aligned,model,interpolation)


# --- Touchstone 2.0 files: mixed-mode order, noise data and writing -----------

@dataclass(frozen=True)
class TouchstoneNoise:
    """Two-port noise parameters exactly as stored: Hz, dB, complex, normalized.

    rn_normalized is the file's effective noise resistance divided by the
    file's reference resistance; it is kept as stored, not converted.
    """
    frequency: np.ndarray
    nf_min_db: np.ndarray
    gamma_opt: np.ndarray
    rn_normalized: np.ndarray

    def __post_init__(self):
        f = np.array(self.frequency, dtype=float)
        n = len(f)
        values = dict(frequency=f, nf_min_db=np.array(self.nf_min_db, dtype=float),
                      gamma_opt=np.array(self.gamma_opt, dtype=complex),
                      rn_normalized=np.array(self.rn_normalized, dtype=float))
        if (f.ndim != 1 or not n or any(v.shape != (n,) or not np.all(np.isfinite(v)) for v in values.values())
                or np.any(f < 0) or np.any(np.diff(f) <= 0) or np.any(values['rn_normalized'] < 0)):
            raise ValueError('noise data needs finite one-dimensional arrays, increasing frequencies and Rn >= 0')
        for key, value in values.items():
            value.setflags(write=False)
            object.__setattr__(self, key, value)


@dataclass(frozen=True)
class TouchstoneData:
    """A read Touchstone file: the network plus the file-level choices it used."""
    network: LineNetwork
    version: str
    data_format: str
    matrix_format: str
    two_port_order: str | None
    mixed_mode_order: tuple[str, ...] | None
    file_references: tuple[float, ...]
    noise: TouchstoneNoise | None


def _order_tokens(order):
    return tuple(kind + ','.join(str(p+1) for p in group) for kind, group in order)


def _mixed_references(order, references):
    out = []
    for kind, group in order:
        z = [references[p] for p in group]
        if len(set(z)) != 1:
            raise ValueError(f'ports {",".join(str(p+1) for p in group)} of a mixed-mode pair need one common reference')
        out.append(z[0]*{'S': 1., 'D': 2., 'C': .5}[kind])
    return np.array(out)


def read_touchstone(text, *, ports=None, port_names=None, mixed_mode=None, noise='reject'):
    """Read a strict Touchstone 1.x or 2.0 S-parameter file into TouchstoneData.

    Version-2 keywords: [Number of Ports], [Two-Port Data Order],
    [Number of Frequencies], [Number of Noise Frequencies], per-port
    [Reference], [Matrix Format] Full/Lower/Upper, [Mixed-Mode Order],
    [Begin Information]/[End Information], [Network Data], [Noise Data], [End].
    A file with [Mixed-Mode Order] needs mixed_mode='mixed-mode' (keep the
    file's mixed-mode network, ports named by the order entries such as
    'D1,2' unless port_names are given in file order; references 2Z for D,
    Z/2 for C and Z for S from the per-physical-port [Reference]) or
    'single-ended' (convert back to physical ports 1..N with M.T @ S @ M, the
    inverse of the definition LineNetwork.mixed_mode uses: Vd = Vi - Vj,
    Vc = (Vi + Vj)/2, i the first port). Both ports of a pair must share a
    reference. mixed_mode on a file without the keyword is an error.
    Two-port noise data is rejected unless noise='keep', which returns it
    unconverted. Other rules follow loads_touchstone; no file I/O.
    """
    if mixed_mode not in (None, 'single-ended', 'mixed-mode'):
        raise ValueError("mixed_mode must be None, 'single-ended' or 'mixed-mode'")
    if noise not in ('reject', 'keep'):
        raise ValueError("noise must be 'reject' or 'keep'")
    if isinstance(port_names, str):
        raise ValueError('port_names must be a sequence, not a string')
    parsed = _parse(text, ports=ports, allowed=('s',))
    order = parsed['mixed_mode_order']
    n = len(parsed['references'])
    if order is None and mixed_mode is not None:
        raise ValueError('mixed_mode applies only to files with [Mixed-Mode Order]')
    if order is not None and mixed_mode is None:
        raise ValueError('[Mixed-Mode Order] needs an explicit choice: '
                         "mixed_mode='single-ended' or 'mixed-mode'")
    if parsed['noise'] is not None and noise == 'reject':
        raise ValueError("noise data is present; pass noise='keep' to keep it")
    references = np.asarray(parsed['references'], dtype=float)
    s = parsed['values']
    if order is None:
        names = tuple(f'port{i+1}' for i in range(n)) if port_names is None else tuple(port_names)
        network_refs, basis = references, 'single-ended'
    elif mixed_mode == 'mixed-mode':
        names = _order_tokens(order) if port_names is None else tuple(port_names)
        network_refs, basis = _mixed_references(order, references), 'mixed-mode'
    else:
        _mixed_references(order, references)
        m = _mixed_matrix(order, n)
        s = m.T @ s @ m
        names = tuple(f'port{i+1}' for i in range(n)) if port_names is None else tuple(port_names)
        network_refs, basis = references, 'single-ended'
    if len(names) != n:
        raise ValueError('port_names count must match the file')
    network = LineNetwork(parsed['frequency'], s, network_refs, names, basis)
    table = parsed['noise']
    kept = None if table is None else TouchstoneNoise(
        table[:, 0], table[:, 1], table[:, 2]*np.exp(1j*np.deg2rad(table[:, 3])), table[:, 4])
    return TouchstoneData(network, parsed['version'], parsed['form'].upper(), parsed['matrix_format'],
                          parsed['two_port_order'], None if order is None else _order_tokens(order),
                          tuple(map(float, references)), kept)


def _frequency_text(f, scale):
    """Shortest text whose float, times the reader's scale, is exactly f."""
    if scale == 1:
        return f'{f:.17g}'
    up = down = f/scale
    candidates = [up]
    for _ in range(4):  # the nearest few doubles around the quotient
        up, down = np.nextafter(up, np.inf), np.nextafter(down, -np.inf)
        candidates += [up, down]
    for value in candidates:
        text = repr(float(value))
        if float(text)*scale == f:
            return text
    raise ValueError(f'frequency {f!r} Hz is not exactly representable in this unit; write Hz')


def _pairs(values, form):
    out = []
    for v in values:
        if form == 'RI':
            out.extend((v.real, v.imag))
        else:
            magnitude = abs(v)
            if form == 'DB':
                if magnitude == 0:
                    raise ValueError('DB format cannot represent an exactly zero S value')
                magnitude = 20*np.log10(magnitude)
            out.extend((magnitude, float(np.angle(v, deg=True))))
    return [f'{x:.17g}' for x in out]


def dumps_touchstone(network, *, version='2.0', frequency_unit='Hz', data_format='RI',
                     matrix_format='full', two_port_order='21_12', mixed_mode_order=None,
                     noise=None, port_comments=True):
    """Return Touchstone text for a LineNetwork; no file is written.

    version '2.0' writes keywords, per-port [Reference] and optional
    [Matrix Format] Lower/Upper (S must equal its transpose exactly),
    [Mixed-Mode Order] and [Noise Data]; version '1' writes a single option
    line and therefore needs one common reference, full matrices, the 21_12
    two-port order and at most four pairs per line for three or more ports.
    mixed_mode_order (2.0 only) lists entries such as ['D1,2', 'D3,4',
    'C1,2', 'C3,4']: a single-ended network is converted with M @ S @ M.T
    (pairs need a common reference), a mixed-mode network is written as is in
    that order and its references must be 2Z/Z/2/Z consistent. RI with Hz
    reproduces every value exactly; other units are written so the reader
    recovers the same Hz values, or rejected. With the defaults the text is
    byte-identical to LineNetwork.touchstone().
    """
    if not isinstance(network, LineNetwork):
        raise TypeError('dumps_touchstone requires a LineNetwork')
    if version not in ('1', '2.0'):
        raise ValueError("version must be '1' or '2.0'")
    units = {'hz': ('Hz', 1.), 'khz': ('kHz', 1e3), 'mhz': ('MHz', 1e6), 'ghz': ('GHz', 1e9)}
    if not isinstance(frequency_unit, str) or frequency_unit.lower() not in units:
        raise ValueError('frequency_unit must be Hz, kHz, MHz or GHz')
    unit, scale = units[frequency_unit.lower()]
    form = data_format.upper() if isinstance(data_format, str) else None
    if form not in ('RI', 'MA', 'DB'):
        raise ValueError('data_format must be RI, MA or DB')
    if matrix_format not in ('full', 'lower', 'upper'):
        raise ValueError('matrix_format must be full, lower or upper')
    if two_port_order not in ('21_12', '12_21'):
        raise ValueError('two_port_order must be 21_12 or 12_21')
    n = len(network.port_names)
    s = network.s
    if mixed_mode_order is None:
        if network.basis != 'single-ended':
            raise ValueError('a mixed-mode network needs mixed_mode_order to be written')
        file_refs = network.z_ref
        tokens = None
    else:
        if version != '2.0':
            raise ValueError('[Mixed-Mode Order] needs version 2.0')
        if isinstance(mixed_mode_order, str):
            raise ValueError('mixed_mode_order must be a sequence of entries')
        order = _mixed_order(' '.join(mixed_mode_order), n)
        tokens = _order_tokens(order)
        if network.basis == 'single-ended':
            refs = network.z_ref
            _mixed_references(order, refs)
            m = _mixed_matrix(order, n)
            s = m @ s @ m.T
            file_refs = refs
        else:
            file_refs = np.empty(n)
            for (kind, group), z in zip(order, network.z_ref):
                file_refs[list(group)] = z/{'S': 1., 'D': 2., 'C': .5}[kind]
            if not np.array_equal(_mixed_references(order, file_refs), network.z_ref):
                raise ValueError('mixed-mode references are not 2Z (D), Z/2 (C), Z (S) of one per-port reference')
    if matrix_format != 'full':
        if version != '2.0':
            raise ValueError('Lower/Upper matrix formats need version 2.0')
        if not np.array_equal(s, s.swapaxes(1, 2)):
            raise ValueError('Lower/Upper matrix formats need S exactly equal to its transpose')
    if version == '1':
        if not np.all(file_refs == file_refs[0]):
            raise ValueError('version 1 has one reference resistance; use version 2.0 for per-port references')
        if two_port_order != '21_12':
            raise ValueError('version 1 two-port data is always in 21_12 order')
    if noise is not None:
        if not isinstance(noise, TouchstoneNoise):
            raise TypeError('noise must be TouchstoneNoise')
        if n != 2:
            raise ValueError('noise data is defined for two-port files only')
        if version == '1' and noise.frequency[0] > network.frequency[-1]:
            raise ValueError('version-1 noise data must start at or below the last network frequency')
    rows = []
    option = f'# {unit} S {form} R {file_refs[0]:.17g}'
    if version == '2.0':
        rows += ['[Version] 2.0', option, f'[Number of Ports] {n}',
                 f'[Number of Frequencies] {len(network.frequency)}']
        if noise is not None:
            rows.append(f'[Number of Noise Frequencies] {len(noise.frequency)}')
        rows += ['[Reference] ' + ' '.join(f'{x:.17g}' for x in file_refs),
                 '[Matrix Format] ' + matrix_format.capitalize()]
        if n == 2:
            rows.append(f'[Two-Port Data Order] {two_port_order}')
        if tokens is not None:
            rows.append('[Mixed-Mode Order] ' + ' '.join(tokens))
    else:
        rows.append(option)
    if port_comments:
        names = network.port_names
        rows.extend(f'! Port {i+1}: {name}'.encode('ascii', errors='backslashreplace').decode('ascii')
                    for i, name in enumerate(names))
    if version == '2.0':
        rows.append('[Network Data]')
    for f, matrix in zip(network.frequency, s):
        if matrix_format == 'lower':
            sequence = [matrix[i, j] for i in range(n) for j in range(i+1)]
        elif matrix_format == 'upper':
            sequence = [matrix[i, j] for i in range(n) for j in range(i, n)]
        elif n == 2 and two_port_order == '21_12':
            sequence = list(matrix.T.ravel())
        else:
            sequence = list(matrix.ravel())
        frequency = _frequency_text(float(f), scale)
        if version == '1' and n >= 3:
            # At most four pairs per line; each matrix row starts a new line.
            for i in range(n):
                row = _pairs(sequence[i*n:(i+1)*n], form)
                for k in range(0, len(row), 8):
                    prefix = [frequency] if i == 0 and k == 0 else []
                    rows.append(' '.join(prefix + row[k:k+8]))
        else:
            rows.append(' '.join([frequency] + _pairs(sequence, form)))
    if noise is not None:
        if version == '2.0':
            rows.append('[Noise Data]')
        for f, nf, gamma, rn in zip(noise.frequency, noise.nf_min_db, noise.gamma_opt, noise.rn_normalized):
            rows.append(' '.join([_frequency_text(float(f), scale), f'{nf:.17g}', f'{abs(gamma):.17g}',
                                  f'{float(np.angle(gamma, deg=True)):.17g}', f'{rn:.17g}']))
    if version == '2.0':
        rows.append('[End]')
    return '\n'.join(rows)+'\n'
