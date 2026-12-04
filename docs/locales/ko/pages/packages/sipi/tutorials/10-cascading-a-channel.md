# 10. 커패시터·선로·수신 패드 연결하기

[English](../../../../../../packages/sipi/tutorials/10-cascading-a-channel.md)

<a id="10-집중-소자와-채널-연결하기"></a>

[안내서](README.md) · 이전: [9. 혼합 모드와 누화](09-mixed-mode-and-crosstalk.md) ·
다음: [11. 클록 수신 파형 계산하기](11-periodic-response.md)

[7편](07-line-s-parameters.md)의 0.1 m 선로에 AC 결합 커패시터와 수신 패드를 연결하고,
전체 채널의 삽입 손실·반사 손실을 선로만 있을 때와 비교합니다. 아래에서 세 부품을 모두
만듭니다. 결과는 포트 이름이 `input`, `output`인 2포트 채널이며 저장하고 다시 실행할 수
있습니다.

네트워크 조립은 네트워크를 포트끼리 잇습니다. Touchstone 데이터와 이상적인 분기점도
같은 방식으로 연결할 수 있으므로, 저장한 선로를 더 큰 채널의 한 부품으로 쓸 수 있습니다.

## 부품

직렬 저항과 인덕턴스가 있는 AC 결합 커패시터, [7편](07-line-s-parameters.md)의 0.1 m
마이크로스트립, 수신 패드의 0.3 pF 병렬 정전용량입니다. 모든 부품은 같은 주파수를 써야
합니다.

```python
import numpy as np
from sipi import (CrossSectionDocument, LumpedNetworkDocument,
                  NetworkAssemblyDocument, microstrip)
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import WidebandDielectric

frequency = [0.5e9, 1e9, 2e9, 5e9, 10e9]
line = DefaultPanelTransmissionLineDocument(
    CrossSectionDocument(microstrip(width=0.35e-3, substrate_height=0.2e-3,
                                    eps_r=4.3, thickness=35e-6)),
    frequency,
    materials={"substrate": WidebandDielectric(eps_ref=4.3, tan_delta_ref=0.02,
                                               reference_hz=1e9)},
    conductor=dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
                   relative_permeability=1.0, roughness=dict(kind="smooth")),
    length=0.1)
capacitor = LumpedNetworkDocument(frequency, resistance=0.05, inductance=0.5e-9,
                                  capacitance=100e-9, placement="series",
                                  port_names=("in", "out"))
pad = LumpedNetworkDocument(frequency, capacitance=0.3e-12, placement="shunt",
                            port_names=("a", "b"))
```

## 잇기

커패시터에서 시작해 연결마다 네트워크 하나를 더합니다. `ports`의 각 쌍은 지금까지 만든 것의
포트 하나를 새 부품의 포트 하나에 잇고, `port_names`는 남은 바깥 포트의 이름을 정합니다.

```python
channel = NetworkAssemblyDocument(
    dict(kind="lumped-network", document=capacitor.to_dict()),
    connections=[
        dict(network=dict(kind="transmission-line", document=line.to_dict()),
             ports=[["out", "near:signal"]]),
        dict(network=dict(kind="lumped-network", document=pad.to_dict()),
             ports=[["far:signal", "a"]], port_names=["input", "output"]),
    ],
    schema="sipi.network-assembly/2")
result = channel.analyze()
line_alone = result.source_networks[1]
db = lambda x: -20 * np.log10(abs(x))
for k, f in enumerate(frequency):
    print(f"{f / 1e9:4.1f} GHz  line {db(line_alone.s[k, 1, 0]):5.2f} dB  "
          f"channel {db(result.network.s[k, 1, 0]):5.2f} dB  "
          f"channel return loss {db(result.network.s[k, 0, 0]):5.1f} dB")
assert result.network.port_names == ("input", "output")
```

`sipi.transmission-line/8` 선로를 받는 것은 조립 버전 2(`sipi.network-assembly/2`)입니다.
10 GHz에서 선로만의 손실은 약 3.4 dB, 채널은 약 4.6 dB입니다. 커패시터의 인덕턴스와 패드
정전용량이 부정합을 더하며, 반사 손실이 약 10 dB로 떨어지는 것에서 보입니다.

이어지는 포트는 기준 임피던스와 주파수 격자가 같아야 합니다. 조립 과정에서 재정규화하거나
보간하지 않습니다. 저장 텍스트 `channel.dumps()`는
[5편](05-saved-inputs-and-receipts.md)처럼 `sipi run`으로 실행됩니다.
소스에서 부하까지 구동하려면 채널을 저장 회로(`sipi.circuit/2`)에 넣고, 포트를 종단하거나
재정규화하려면 네트워크 변환을 쓰세요([네트워크 조립](../network_assembly.md),
[집중 소자 네트워크](../lumped_network.md), [회로](../circuit_document.md)).
