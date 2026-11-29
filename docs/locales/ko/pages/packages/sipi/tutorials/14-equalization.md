# 14. FFE, CTLE, DFE로 아이 열기

[English](../../../../../../packages/sipi/tutorials/14-equalization.md)

[안내서](README.md) · 이전: [13. 비트 아이와 통계 아이](13-bit-and-statistical-eyes.md) ·
다음: [15. 누화 공격자](15-crosstalk-aggressors.md)

> **실험 기능.** [12편](12-channel-pulse-response.md)을 보세요.

25 Gb/s에서 0.2 m 채널은 BER 1e-12에서 0.061 V 아이만 남깁니다. 세 종류의 등화기로 아이를
열 수 있습니다.

- **송신 FFE**(feed-forward equalizer)는 송신기에서 각 비트의 크기를 바꾸고 지연한 복사본을
  뺍니다: `tx_ffe(pulse, taps, main)`.
- **수신 CTLE**(continuous-time linear equalizer)는 DC에 비해 높은 주파수를 키웁니다. 전달
  함수가 펄스를 만들기 전에 채널에 곱해집니다: `ctle_spectrum(f, dc_gain_db=, fz=, fp1=, fp2=)`.
- **수신 DFE**(decision-feedback equalizer)는 이미 판정한 비트의 후행 간섭을 뺍니다:
  `dfe_taps=n`(이상적인 DFE).

```python
import numpy as np
from sipi import CrossSectionDocument, coupled_microstrip, rlgc_network
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import WidebandDielectric

coarse = np.geomspace(0.1e9, 40e9, 20)   # field solves
fine = np.arange(1, 401) * 100e6         # 0.1 .. 40 GHz network samples
pair = coupled_microstrip(width=0.15e-3, gap=0.2e-3, substrate_height=0.1e-3,
                          eps_r=3.8, thickness=35e-6)
line = DefaultPanelTransmissionLineDocument(CrossSectionDocument(pair), coarse.tolist(),
    materials={"substrate": WidebandDielectric(eps_ref=3.8, tan_delta_ref=0.01,
                                               reference_hz=1e9)},
    conductor=dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
                   relative_permeability=1.0, roughness=dict(kind="smooth")),
    length=0.2).analyze()

def on_fine(matrix):
    return np.stack([[np.interp(fine, coarse, matrix[:, i, j]) for j in range(2)]
                     for i in range(2)]).transpose(2, 0, 1)

network = rlgc_network(fine, R=on_fine(line.R), L=on_fine(line.L), G=on_fine(line.G),
                       C=on_fine(line.C), length=0.2, z_ref=50., names=["p", "n"])
```

```python
from sipi.eye_engine import (TimeGrid, terminated_transfer, resample_transfer,
                             gaussian_limit, pulse_response)

grid = TimeGrid(unit_interval=40e-12, samples_per_ui=16, window_ui=256, pre_ui=8)
differential = dict(drive={"near:p": 0.5, "near:n": -0.5},
                    observe={"far:p": 1., "far:n": -1.})
transfer = terminated_transfer(network, **differential)
channel = resample_transfer(transfer.frequency, transfer.transfer, grid,
                            dc="extrapolate").transfer
tx_edge = gaussian_limit(grid.frequency, 24e-12).spectrum
pulse = pulse_response(grid, channel * tx_edge)
```

```python
from sipi.eye_diagram import statistical_eye, tx_ffe, ctle_spectrum

def opening(p, dfe_taps=0):
    stat = statistical_eye(p, amplitude=0.4, noise_sigma=2e-3, rj=0.01, dj=0.05,
                           dfe_taps=dfe_taps, voltage_bins=256)
    return f"height {stat.height:.3f} V, width {stat.width:.3f} UI"

ffe = tx_ffe(pulse, [1., -0.2], main=0)
ctle = ctle_spectrum(grid.frequency, dc_gain_db=-3., fz=4e9, fp1=25e9, fp2=50e9)
ctle_pulse = pulse_response(grid, channel * tx_edge * ctle)
print("no equalization:  ", opening(pulse))
print("TX FFE [1, -0.2]: ", opening(ffe))
print("RX CTLE:          ", opening(ctle_pulse))
print("CTLE + 1-tap DFE: ", opening(ctle_pulse, dfe_taps=1))
print("CTLE + 2-tap DFE: ", opening(ctle_pulse, dfe_taps=2))
```

| 등화 | 높이 | 폭 |
|---|---|---|
| 없음 | 0.061 V | 0.375 UI |
| 송신 FFE [1, −0.2] | 0.126 V | 0.625 UI |
| 수신 CTLE(DC −3 dB, 영점 4 GHz, 극점 25·50 GHz) | 0.191 V | 0.500 UI |
| CTLE + 1탭 DFE | 0.235 V | 0.562 UI |
| CTLE + 2탭 DFE | 0.252 V | 0.562 UI |

이 채널에서는 CTLE가 대부분을 하고 DFE가 조금 더 열며, 탭을 늘릴수록 이득이 줄어듭니다.
설정값은 무난한 출발점이지 최적값이 아닙니다. SIPI는 등화기 설정을 적응·최적화하지 않으므로
직접 바꿔 보고, 고른 값은 저장 문서에 남기세요(16편). 여기 DFE는 이상적이어서 판정이 옳다고
가정하며 오류 전파가 없습니다.
