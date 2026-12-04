# 13. 비트·통계 아이로 수신 여유 비교하기

[English](../../../../../../packages/sipi/tutorials/13-bit-and-statistical-eyes.md)

<a id="13-비트-아이와-통계-아이"></a>

[안내서](README.md) · 이전: [12. 채널 펄스 진단하기](12-channel-pulse-response.md) ·
다음: [14. 등화 설정 비교하기](14-equalization.md)

> **실험 기능.** 아이 함수는 `sipi.eye_diagram`에 있으며 `sipi`에서 내보내지 않습니다.
> [12편](12-channel-pulse-response.md)을 보세요.

같은 채널에서 세 가지를 비교합니다. 반복하는 PRBS9 패턴이 남기는 개구, 최악 비트열이
남기는 개구, 그리고 수신기 잡음·지터를 더했을 때 목표 BER에서 남는 개구입니다. 결과로
아이 높이·폭과 표본화 위상·판정 문턱값에 따른 BER 지도를 얻습니다.

이 쪽만으로 실행할 수 있도록 [12편](12-channel-pulse-response.md)의 채널과 펄스를
아래에 다시 적습니다. 주파수 격자와 펄스 진단은 12편에서, 입력과 결과를 저장 계산으로
보관하는 방법은 [16편](16-saved-eye-documents.md)에서 설명합니다.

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

## 비트 아이와 최악 경우

비트 아이는 반복 패턴의 모든 비트에 대해 펄스를 더하고, 가장 좋은 표본화 위상에서 받은
"1" 가운데 가장 낮은 값과 "0" 가운데 가장 높은 값의 간격을 잽니다. 피크 왜곡(peak
distortion)은 가능한 모든 비트 순서에 대한 최악 경우를 줍니다.

```python
from sipi.eye_diagram import prbs, bit_eye, peak_distortion, statistical_eye

swing = dict(amplitude=0.4)              # +-0.4 V source EMF: 0.8 V peak to peak
bits = prbs(9)
eye = bit_eye(pulse, bits, **swing)
worst = peak_distortion(pulse, **swing)
print(f"PRBS9 bit eye: height {eye.metrics.height:.3f} V, width {eye.metrics.width:.2f} UI")
print(f"worst case (peak distortion): height {worst.metrics.height:.3f} V")
```

PRBS9 아이는 높이 0.102 V, 폭 0.77 UI입니다. 최악 경우 0.086 V가 더 낮은 것은 PRBS9에 가장
해로운 순서가 들어 있지 않기 때문입니다. 둘 다 잡음이 없는 값입니다.

## 통계 아이와 BER 등고선

통계 아이는 비트를 무작위로 보고 수신기 잡음과 표본화 클록 지터를 더합니다. 잡음 2 mV rms,
랜덤 지터 0.01 UI rms, 결정적 지터 0.05 UI 피크-피크입니다. 표본화 위상과 판정 문턱값에 대한
비트 오류율(BER) 지도와, BER이 목표 아래인 영역의 높이와 폭을 돌려줍니다.

```python
for target in (1e-6, 1e-12):
    stat = statistical_eye(pulse, **swing, noise_sigma=2e-3, rj=0.01, dj=0.05,
                           target_ber=target, voltage_bins=256)
    print(f"BER {target:.0e}: height {stat.height:.3f} V, width {stat.width:.3f} UI")
print("BER map:", stat.ber.shape, "(phases x voltage thresholds)")
best = stat.ber[list(stat.phase).index(stat.best_phase)]
print(f"BER at 0 V, best phase: {best[np.argmin(abs(stat.voltage))]:.1e}")
```

| 목표 BER | 높이 | 폭 |
|---|---|---|
| 1e-6 | 0.081 V | 0.500 UI |
| 1e-12 | 0.061 V | 0.375 UI |

목표 BER이 낮을수록 여유가 더 필요해 아이가 작아집니다. `stat.ber`는 전체 지도(여기서는 위상
32 × 문턱값 256)입니다. 1e-6, 1e-9, 1e-12의 등고선은 위상·전압에 따른 통계 아이 개구를
보여 줍니다. 수평 배스텁(bathtub) 곡선은 판정 문턱값을 고정한 BER 대 위상 그래프이고,
수직 배스텁 곡선은 위상을 고정한 BER 대 문턱값 그래프입니다. 서로 다른 보기입니다.
여기서는 격자가 UI당 16표본이므로 폭은 1/16 UI 단위로 나옵니다.

잡음과 지터는 수신기에 맞게 사용자가 정하는 입력입니다. 아이가 스스로 알려 주지 않습니다.
PAM4 지도와 송신 에지 지터를 포함한 전체 계약은 [비트·통계 아이](../eye_diagram.md)에 있습니다.
