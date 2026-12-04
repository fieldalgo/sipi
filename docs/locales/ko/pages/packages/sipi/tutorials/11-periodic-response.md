# 11. 클록 수신 파형과 지연 계산하기

[English](../../../../../../packages/sipi/tutorials/11-periodic-response.md)

<a id="11-주기-시간-응답"></a>

[안내서](README.md) · 이전: [10. 채널 부품 연결하기](10-cascading-a-channel.md) ·
다음: [12. 채널 펄스 진단하기](12-channel-pulse-response.md)

100 MHz 클록을 0.3 m 마이크로스트립에 보내 수신 전압, 둥글어진 에지와 지연을 계산합니다.
예제는 선로의 S 파라미터와 클록 표본을 만들고, 수신 파형의 교차 시점이 선로의 전파 지연과
맞는지 확인합니다. `response`에는 모든 포트의 전류와 전압도 담깁니다.

`periodic_response`는 이 표본들이 나타내는 반복 신호를 계산합니다. DC부터 선택한 최고
주파수까지 모든 고조파를 쓰며 보간·외삽·창 처리를 하지 않습니다. 표본화한 네트워크와 신호에
대해서는 정확하지만, 파형의 세부를 표현하는 데에는 최고 고조파의 한계가 있습니다. 이 클록
계산은 뒤의 아이 해석 안내서와 별개로 사용할 수 있습니다.

## 고조파에서 선로 표본화

100 MHz 클록(주기 10 ns)을 5 GHz 고조파까지 다루려면 0, 0.1, 0.2, …, 5 GHz의 표본이
필요합니다. 선로 모델은 0.1 GHz부터의 표본을 줍니다. 표면 손실 모델은 DC에 적용되지 않으므로
여기서는 DC 표본을 직접 줍니다. 트레이스의 DC 저항, 유전체 컨덕턴스 0, 가장 낮은 고조파의
L과 C입니다. 이것은 사용자가 내리는 모델링 선택이므로 밝혀 두어야 합니다.

```python
import numpy as np
from sipi import CrossSectionDocument, microstrip, rlgc_network, periodic_response
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import WidebandDielectric

fundamental = 100e6
harmonics = fundamental * np.arange(1, 51)
line = DefaultPanelTransmissionLineDocument(
    CrossSectionDocument(microstrip(width=0.35e-3, substrate_height=0.2e-3,
                                    eps_r=4.3, thickness=35e-6)),
    harmonics.tolist(),
    materials={"substrate": WidebandDielectric(eps_ref=4.3, tan_delta_ref=0.02,
                                               reference_hz=1e9)},
    conductor=dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
                   relative_permeability=1.0, roughness=dict(kind="smooth")),
    length=0.3)
ac = line.analyze()
r_dc = 1 / (5.8e7 * 0.35e-3 * 35e-6)  # trace only, ohm/m
frequency = np.concatenate([[0.0], harmonics])
network = rlgc_network(frequency,
    R=np.concatenate([[[[r_dc]]], ac.R]), L=np.concatenate([ac.L[:1], ac.L]),
    G=np.concatenate([[[[0.0]]], ac.G]), C=np.concatenate([ac.C[:1], ac.C]),
    length=0.3, z_ref=50)
```

## 클록으로 구동

한 주기를 `N = 2F − 1`개 점으로 표본화합니다(F는 주파수 표본 수). 입력은 입사 전력파이며,
개방 전압이 v(t)인 정합 50 Ω 소스는 `a = v / (2 √50)`을 보냅니다.

```python
count = 2 * len(frequency) - 1
phase = np.arange(count) / count
source = np.clip(np.minimum(phase, 0.5 - phase) / 0.03 + 0.5, 0, 1)
incident = np.zeros((count, 2))
incident[:, 0] = source / (2 * np.sqrt(50))
response = periodic_response(network, incident)
far = response.voltage[:, 1]

def crossing(wave, level):
    i = np.argmax((wave[:-1] < level) & (wave[1:] >= level))
    return (i + (level - wave[i]) / (wave[i + 1] - wave[i])) * response.dt

delay = crossing(far, 0.25) - crossing(source / 2, 0.25)
print(f"dt {response.dt * 1e12:.0f} ps, far-end high {far.max():.3f} V, delay {delay * 1e9:.2f} ns")
assert abs(delay - 0.3 * np.sqrt(ac.L[10, 0, 0] * ac.C[10, 0, 0])) < response.dt
```

소스가 0/1 V 사다리꼴이므로 정합된 근단은 0.5 V를, 50 Ω으로 종단된 원단은 지연되고 조금
둥글어진 복사본을 봅니다. 50 % 교차는 1.79 ns 늦게 오며, 이는 선로 지연 `길이 · √(LC)`입니다.
`response.voltage`와 `response.current`에 모든 포트가 있고 `response.time`이 표본 시각입니다.

염두에 둘 한계: 응답은 단일 에지가 아니라 주기 신호의 응답이고, 가장 짧은 특징은 가장 높은
고조파로 제한되며, 여기서는 포트가 정합되어 있습니다. 기준 임피던스와 다른 소스·부하는
[주기 종단](../periodic_termination.md)을 쓰세요. 전체 계약은 [주기 응답](../periodic.md)에
있습니다.
