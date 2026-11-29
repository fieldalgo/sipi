# 7. 선로의 S 파라미터와 RLGC

[English](../../../../../../packages/sipi/tutorials/07-line-s-parameters.md)

[안내서](README.md) · 이전: [6. 정확도 읽기](06-reading-accuracy.md) ·
다음: [8. Touchstone 파일](08-touchstone.md)

7–11편은 [3편](03-materials-and-loss.md)의 선로 모델로 채널을 만듭니다. 이 편에서는 선로의
네트워크를 읽습니다.

## 대역에서 선로 풀기

저장 선로(`sipi.transmission-line/8`)는 주파수마다 미터당 R, L, G, C와 지정한 길이의 S
파라미터를 모두 한 메시에서 줍니다.

```python
import numpy as np
from sipi import CrossSectionDocument, microstrip
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import WidebandDielectric

frequency = np.linspace(0.5e9, 10e9, 20)
section = microstrip(width=0.35e-3, substrate_height=0.2e-3, eps_r=4.3, thickness=35e-6)
copper = dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
              relative_permeability=1.0, roughness=dict(kind="smooth"))
fr4 = {"substrate": WidebandDielectric(eps_ref=4.3, tan_delta_ref=0.02, reference_hz=1e9)}
line = DefaultPanelTransmissionLineDocument(CrossSectionDocument(section),
    frequency.tolist(), materials=fr4, conductor=copper, length=0.1)
result = line.analyze()
network = result.network
print(network.port_names, network.s.shape, network.z_ref)
print("R shape", result.R.shape, "(frequency, conductor, conductor), ohm/m")
```

네트워크에는 50 Ω 기준의 포트 두 개 `near:signal`, `far:signal`이 있습니다.
`s[k, i, j]`는 `frequency[k]`에서의 S(i+1, j+1)이며, 이름이 `signal`인 도체의 가까운 끝이
포트 1, 먼 끝이 포트 2입니다.

## 삽입 손실과 반사 손실

```python
insertion_db = -20 * np.log10(abs(network.s[:, 1, 0]))
return_db = -20 * np.log10(abs(network.s[:, 0, 0]))
for f, il, rl in zip(frequency[::4], insertion_db[::4], return_db[::4]):
    print(f"{f / 1e9:5.1f} GHz  insertion loss {il:5.2f} dB  return loss {rl:5.1f} dB")
assert insertion_db[-1] > insertion_db[0]
```

0.1 m 선로의 손실은 0.5 GHz에서 약 0.3 dB, 10 GHz에서 3.4 dB입니다. 반사 손실은 약 33 dB
위에 머뭅니다. 선로가 50 Ω에 가깝고, 물결 모양은 두 끝에서 반사된 작은 부정합입니다.

## 다른 길이에 RLGC 다시 쓰기

R, L, G, C는 미터당 값이므로 한 번 추출하면 모든 길이에 쓸 수 있습니다. `rlgc_network`는
이 값으로 균일 선로의 네트워크를 만들며, 같은 길이에서는 문서의 네트워크를 정확히
재현합니다.

```python
from sipi import rlgc_network

same = rlgc_network(result.frequency, R=result.R, L=result.L, G=result.G,
                    C=result.C, length=0.1, z_ref=50)
assert np.array_equal(same.s, network.s)
longer = rlgc_network(result.frequency, R=result.R, L=result.L, G=result.G,
                      C=result.C, length=0.3, z_ref=50)
print(f"0.3 m at 10 GHz: {-20 * np.log10(abs(longer.s[-1, 1, 0])):.2f} dB")
```

길이가 세 배이면 10 GHz에서 약 10.3 dB입니다. `rlgc_network`는 모든 주파수에 행렬 하나, 또는
주파수마다 행렬 하나인 명시적 RLGC를 받으므로 다른 출처의 값도 같은 방식으로 쓸 수 있습니다
([균일 선로 네트워크](../network.md)).
