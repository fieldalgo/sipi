# Touchstone 2.0 files, mixed-mode order and noise data

[한국어](../../locales/ko/pages/packages/sipi/touchstone2.md) · [Touchstone input](touchstone.md) · [Measured-versus-model comparison](network_comparison.md) · [Diagnostics and repairs](network_repair.md)

`read_touchstone` and `dumps_touchstone` in `sipi.touchstone` read and write
S-parameter files in version 1 (single option line) and version 2.0
(keywords). `loads_touchstone` keeps its contract and now shares the same
parser; it still refuses mixed-mode and noise files, with a message naming the
explicit choice.

```python
import numpy as np
from sipi import rlgc_network
from sipi.touchstone import dumps_touchstone, read_touchstone

L = [[400e-9, 80e-9], [80e-9, 400e-9]]
C = [[160e-12, -20e-12], [-20e-12, 160e-12]]
pair = rlgc_network([1e7, 1e9], R=[[3., .4], [.4, 3.]], L=L,
                    G=[[0., 0.], [0., 0.]], C=C, length=0.05, names=['p', 'n'])

text = dumps_touchstone(pair, mixed_mode_order=['D1,2', 'D3,4', 'C1,2', 'C3,4'])
mixed = read_touchstone(text, mixed_mode='mixed-mode').network      # 100/25 ohm
single = read_touchstone(text, mixed_mode='single-ended').network   # 50 ohm ports
assert np.allclose(mixed.s, pair.mixed_mode().s, atol=1e-15)
assert np.allclose(single.s, pair.s, atol=1e-15)

v1 = dumps_touchstone(pair, version='1', frequency_unit='GHz')     # '# GHz S RI R 50'
assert np.array_equal(read_touchstone(v1, ports=4).network.s, pair.s)
```

## Reading

`read_touchstone(text, *, ports=None, port_names=None, mixed_mode=None,
noise='reject')` returns `TouchstoneData`: `network`, `version` (`'1'` or
`'2.0'`), `data_format`, `matrix_format`, `two_port_order`,
`mixed_mode_order`, `file_references` and `noise`. Only S parameters are read
here; Y/Z/H/G keep their [dedicated readers](touchstone_parameters.md).

- Version 2.0 keywords: `[Number of Ports]` (right after the option line),
  `[Two-Port Data Order]` (exactly for two ports), `[Number of Frequencies]`,
  `[Number of Noise Frequencies]`, `[Reference]` with one value per port
  (continuation lines allowed), `[Matrix Format]` Full/Lower/Upper,
  `[Mixed-Mode Order]`, `[Begin Information]`/`[End Information]` (skipped),
  `[Network Data]`, `[Noise Data]` and `[End]`. Unknown keywords, counts that
  do not match the data, and content after `[End]` are rejected.
- Lower and Upper data fill both triangles, so S equals its transpose.
- **Mixed-mode order.** Entries are `Di,j`, `Ci,j` (port i positive, port j
  negative) and `Sk`, one per matrix row; every physical port is used once and
  each differential entry needs its common-mode entry. The file's
  `[Reference]` gives one value per physical port, and both ports of a pair
  must share it. A file with the keyword requires `mixed_mode`:
  `'mixed-mode'` keeps the mixed-mode network (basis `mixed-mode`, ports named
  by the entries unless `port_names` are given in file order, references 2Z for
  D, Z/2 for C and Z for S); `'single-ended'` converts back to physical ports
  1..N with Sse = Mᵀ·Smm·M, where M is the real orthogonal map with
  D = (a_i − a_j)/√2 and C = (a_i + a_j)/√2. That is the inverse of
  `LineNetwork.mixed_mode` (Vd = Vi − Vj, Id = (Ii − Ij)/2, Vc = (Vi + Vj)/2,
  Ic = Ii + Ij). Passing `mixed_mode` for a file without the keyword is an error.
- **Noise data** (two-port only) is rejected unless `noise='keep'`, which
  returns `TouchstoneNoise` (frequency in Hz, NFmin in dB, complex Γopt from
  magnitude and angle, Rn normalized to the file reference) without converting
  it. In version 1 the noise rows are recognized as the first five-number row
  after the network rows, starting at or below the last network frequency.

## Writing

`dumps_touchstone(network, *, version='2.0', frequency_unit='Hz',
data_format='RI', matrix_format='full', two_port_order='21_12',
mixed_mode_order=None, noise=None, port_comments=True)` returns text; no file
is written. With the defaults it is byte-identical to `LineNetwork.touchstone()`.

- Version `'1'` needs one common reference, full matrices and the 21_12
  two-port order, and puts at most four pairs on a line for three or more
  ports (each matrix row starts a line). Per-port references, Lower/Upper and
  mixed-mode order need `'2.0'`.
- Lower/Upper are written only when S equals its transpose exactly.
- `mixed_mode_order` converts a single-ended network with M·S·Mᵀ (pairs need a
  common reference) or writes a mixed-mode network as it is, whose references
  must be consistent with one per-port value.
- Numbers use 17 significant digits. RI values read back exactly; a frequency
  in kHz/MHz/GHz is written as the shortest text the reader turns back into
  the same Hz value, or rejected. MA and DB round trips are numerical
  (relative 1e-14 in the tests); DB cannot write an exactly zero value.

No file I/O, port pairing from comments, interpolation, renormalization or
passivity claim. The test files are small synthetic examples written for the
tests; no external or vendor files are included.
