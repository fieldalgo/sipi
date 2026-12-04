# 9. 혼합 모드 S 파라미터와 누화 확인하기

[English](../../../../../../packages/sipi/tutorials/09-mixed-mode-and-crosstalk.md)

<span id="9-혼합-모드-s-파라미터와-누화"></span>

[안내서](README.md) · 이전: [8. Touchstone 교환](08-touchstone.md) ·
다음: [10. 채널 부품 연결](10-cascading-a-channel.md)

같은 50 mm 결합 쌍을 차동 링크로 보고, 이어서 공격선과 피해선으로 봅니다. 1, 5, 10 GHz에서
차동 삽입 손실과 모드 변환을 읽고, 네 포트를 모두 50 Ω으로 종단한 NEXT·FEXT를 계산합니다.
혼합 모드 S 파라미터는 모드별 파를 나타내지만, 뒤의 누화 결과는 부하를 포함한 단자 전압비라는
차이를 확인합니다.

## 4포트로 본 결합 선로

[2편](02-differential-pair.md)의 차동 쌍을 길이 50 mm, 인과 적층판과 구리 손실을 넣은 저장
선로로 만듭니다.

```python
import numpy as np
from sipi import CrossSectionDocument, coupled_microstrip
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import WidebandDielectric

frequency = [1e9, 5e9, 10e9]
pair = coupled_microstrip(width=0.15e-3, gap=0.2e-3, substrate_height=0.1e-3,
                          eps_r=3.8, thickness=35e-6)
line = DefaultPanelTransmissionLineDocument(CrossSectionDocument(pair), frequency,
    materials={"substrate": WidebandDielectric(eps_ref=3.8, tan_delta_ref=0.01,
                                               reference_hz=1e9)},
    conductor=dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
                   relative_permeability=1.0, roughness=dict(kind="smooth")),
    length=0.05)
network = line.analyze().network
print(network.port_names)
```

포트는 `near:positive`, `near:negative`, `far:positive`, `far:negative`이고 모두 50 Ω
기준입니다.

## 혼합 모드로 보기

`mixed_mode()`는 단일 종단 포트 네 개를 끝마다 차동 포트와 공통 포트로 바꿔 씁니다. 차동 기준은
100 Ω, 공통 기준은 25 Ω으로, 50 Ω 단일 종단 포트에서 나오는 값입니다.

```python
mixed = network.mixed_mode()
print(mixed.port_names, mixed.z_ref)
db = lambda x: 20 * np.log10(abs(x))
for k, f in enumerate(frequency):
    s = mixed.s[k]
    print(f"{f / 1e9:4.0f} GHz  Sdd21 {db(s[1, 0]):6.2f} dB  Scc21 {db(s[3, 2]):6.2f} dB  "
          f"Sdd11 {db(s[0, 0]):6.1f} dB  Scd21 {db(s[3, 0]):6.1f} dB")
```

포트 순서는 `d_near`, `d_far`, `c_near`, `c_far`이므로 Sdd21은 `s[1, 0]`, Scc21은
`s[3, 2]`, 모드 변환 Scd21은 `s[3, 0]`입니다. Sdd21은 1 GHz에서 약 −0.2 dB, 10 GHz에서
−1.1 dB입니다. 변환 항은 −79~−97 dB입니다. 이상적으로 대칭인 쌍에서는 0이며, 남은 값은 쌍이
아니라 메시의 작은 수치적 비대칭입니다.

## 근단·원단 누화

이번에는 두 트레이스를 공격선과 피해선으로 봅니다. `loaded_crosstalk`는 한 포트를 그 종단을
통해 구동하고, 근단과 원단에서 피해선의 단자 전압을 공격선의 입사 전압으로 나눈 값을 줍니다.

```python
from sipi.termination import loaded_crosstalk

crosstalk = loaded_crosstalk(network, aggressor="near:positive",
                             near_victim="near:negative", far_victim="far:negative",
                             terminations={port: 50 for port in network.port_names})
for f, near, far in zip(frequency, crosstalk.next_ratio, crosstalk.fext_ratio):
    print(f"{f / 1e9:4.0f} GHz  NEXT {db(near):6.1f} dB  FEXT {db(far):6.1f} dB")
assert np.all(abs(crosstalk.fext_ratio) < 1)
```

모든 포트를 50 Ω으로 종단하면 NEXT는 −22~−29 dB 근처에 머물고, FEXT는 1 GHz의 약 −24 dB에서
10 GHz의 −5 dB까지 커집니다. 마이크로스트립에서는 even·odd 모드의 속도가 달라서(2편에서 εeff
2.9와 2.5) 원단 결합이 주파수와 길이에 따라 커집니다. 종단은 어떤 복소 임피던스여도 되며,
`crosstalk.response`에 모든 포트의 전압·전류가 있습니다([종단 네트워크와 누화](../termination.md)).
