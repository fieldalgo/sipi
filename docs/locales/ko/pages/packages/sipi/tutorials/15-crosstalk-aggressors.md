# 15. 근단·원단 누화가 아이를 닫는 정도 비교하기

[English](../../../../../../packages/sipi/tutorials/15-crosstalk-aggressors.md)

<a id="15-누화-공격자-더하기"></a>

[안내서](README.md) · 이전: [14. 등화 설정 비교하기](14-equalization.md) ·
다음: [16. 아이 계산 저장하고 다시 실행하기](16-saved-eye-documents.md)

> **실험 기능.** [12편](12-channel-pulse-response.md)을 보세요.

마이크로스트립과 스트립라인 경로를 고르기 전에 이웃 트레이스가 수신 아이에 미치는 영향을
확인합니다. 길이 0.2 m, 10 Gb/s인 각 단면에서 피해선만 있을 때, 원단 누화(FEXT)를 더했을 때,
근단 누화(NEXT)를 더했을 때를 비교합니다. 결과는 세 경우의 아이 높이·폭을 담은 표입니다.

여기서 두 트레이스는 별개의 단일 종단 신호를 전달합니다. 누화는 공격자(aggressor)로 아이에
들어옵니다. 이웃 비트가 피해선 수신기에 만드는 펄스와 그 이웃의 비트 패턴입니다. 코드는 두
단면과 펄스를 모두 만듭니다. 비교에 쓰는 통계 아이는
[13편](13-bit-and-statistical-eyes.md)에서 설명합니다.

## 피해선과 공격선 펄스

단면마다 피해선 펄스는 피해선의 가까운 끝에서 먼 끝으로 갑니다. 원단 누화(FEXT)는 같은
방향으로 보내는 공격선(가까운 끝에서 구동)에서, 근단 누화(NEXT)는 반대 방향으로 보내는
공격선(피해선 수신기 옆의 먼 끝에서 구동)에서 옵니다.

```python
import numpy as np
from sipi import CrossSectionDocument, coupled_microstrip, rlgc_network
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import WidebandDielectric
from sipi.templates import coupled_stripline
from sipi.eye_engine import (TimeGrid, terminated_transfer, resample_transfer,
                             gaussian_limit, pulse_response)
from sipi.eye_diagram import prbs, statistical_eye, Aggressor

coarse = np.geomspace(0.1e9, 40e9, 20)
fine = np.arange(1, 401) * 100e6
grid = TimeGrid.from_bit_rate(10e9, samples_per_ui=16, window_ui=102, pre_ui=8)
tx_edge = gaussian_limit(grid.frequency, 40e-12).spectrum

def channel_pulses(section):
    materials = {layer.name: WidebandDielectric(eps_ref=3.8, tan_delta_ref=0.01, reference_hz=1e9)
                 for layer in section.layers if layer.name != "air"}
    line = DefaultPanelTransmissionLineDocument(CrossSectionDocument(section), coarse.tolist(),
        materials=materials,
        conductor=dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
                       relative_permeability=1.0, roughness=dict(kind="smooth")),
        length=0.2).analyze()
    on_fine = lambda m: np.stack([[np.interp(fine, coarse, m[:, i, j]) for j in range(2)]
                                  for i in range(2)]).transpose(2, 0, 1)
    network = rlgc_network(fine, R=on_fine(line.R), L=on_fine(line.L), G=on_fine(line.G),
                           C=on_fine(line.C), length=0.2, z_ref=50., names=["victim", "aggressor"])
    def pulse(drive):
        h = terminated_transfer(network, drive={drive: 1.}, observe={"far:victim": 1.})
        return pulse_response(grid, resample_transfer(h.frequency, h.transfer, grid,
                                                      dc="extrapolate").transfer * tx_edge)
    return pulse("near:victim"), pulse("near:aggressor"), pulse("far:aggressor")
```

## 공격자가 있을 때와 없을 때의 아이

`Aggressor(pulse, bits, amplitude=)`는 공격선의 펄스를 그 자신의 반복 비트와 함께, 피해선과
비트 단위로 맞춰 더합니다. 이 예제는 PRBS9를 밀어 서로 다른 동기식 패턴을 만들고,
FEXT와 NEXT를 각각 비교합니다. 독립적인 비동기 데이터 소스를 모델링한 것은 아닙니다.

```python
bits = prbs(9)
sections = {
    "microstrip": coupled_microstrip(width=0.15e-3, gap=0.3e-3, substrate_height=0.1e-3,
                                     eps_r=3.8, thickness=35e-6),
    "stripline": coupled_stripline(width=0.12e-3, gap=0.25e-3, plane_spacing=0.4e-3,
                                   eps_r=3.8, thickness=35e-6),
}
for name, section in sections.items():
    victim, fext, next_ = channel_pulses(section)
    fext_aggressor = Aggressor(fext, np.roll(bits, 100), amplitude=0.4)
    next_aggressor = Aggressor(next_, np.roll(bits, 200), amplitude=0.4)
    print(f"{name}: victim peak {victim.values.max():.3f}, FEXT peak {abs(fext.values).max():.3f},"
          f" NEXT peak {abs(next_.values).max():.3f} V/V")
    for label, aggressors in (("alone", []), ("+ FEXT", [fext_aggressor]),
                              ("+ NEXT", [next_aggressor])):
        stat = statistical_eye(victim, amplitude=0.4, noise_sigma=2e-3, rj=0.01, dj=0.05,
                               aggressors=aggressors, voltage_bins=256)
        print(f"   {label:7s} height {stat.height:.3f} V, width {stat.width:.3f} UI")
```

| 단면 | 피해선만 | + FEXT | + NEXT |
|---|---|---|---|
| 마이크로스트립(간격 0.3 mm) | 0.099 V, 0.500 UI | 닫힘 | 0.079 V, 0.438 UI |
| 스트립라인(간격 0.25 mm) | 0.182 V, 0.625 UI | 0.182 V, 0.625 UI | 0.165 V, 0.562 UI |

마이크로스트립에서는 원단 누화 펄스가 피해선 펄스의 거의 절반이어서 아이를 닫습니다.
마이크로스트립의 even·odd 모드는 속도가 달라 원단 결합이 선로를 따라 쌓입니다. 스트립라인에서는
유전체가 두 트레이스를 고르게 둘러싸 두 모드가 함께 진행하므로 FEXT가 거의 상쇄됩니다(0.001
V/V). NEXT는 둘 다 작습니다. 길고 빠른 단일 종단 배선을 흔히 스트립라인에 묻는 이유입니다.

여기서 공격자는 피해선과 동기입니다. `offset=`으로 공격자를 표본 단위로 밀 수 있습니다.
펄스는 피해선과 같은 시간 격자를 써야 합니다([아이 함수](../eye_diagram.md#등화와-누화)).
