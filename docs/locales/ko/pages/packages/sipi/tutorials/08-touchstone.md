# 8. Touchstone 파일 교환하고 기준 임피던스 바꾸기

[English](../../../../../../packages/sipi/tutorials/08-touchstone.md)

<span id="8-touchstone-파일과-기준-임피던스"></span>

[안내서](README.md) · 이전: [7. 선로 네트워크 계산](07-line-s-parameters.md) ·
다음: [9. 모드 변환·누화 확인](09-mixed-mode-and-crosstalk.md)

2포트 선로 모델을 다른 네트워크 도구와 주고받습니다. `line.s2p`를 만들고 다시 읽어 복소
S 파라미터 차이를 확인한 뒤, 포트 기준을 50 Ω에서 75 Ω으로 바꿨다가 되돌립니다. 기준에
따라 반사 손실이 달라지는 이유를 볼 수 있습니다. 예제는 100 mm 선로를 직접 생성하므로
측정 파일이 필요하지 않습니다. 자신의 파일을 모델과 비교할 때는 포트 순서와 주파수 격자를
먼저 확인하세요.

## Touchstone 파일 쓰기

`network.touchstone()`은 파일을 쓰지 않고 Touchstone 2.0 텍스트를 반환합니다. 반환된
텍스트를 명시적으로 저장합니다.

```python
import numpy as np
from pathlib import Path
from sipi import CrossSectionDocument, microstrip
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import WidebandDielectric

line = DefaultPanelTransmissionLineDocument(
    CrossSectionDocument(microstrip(width=0.35e-3, substrate_height=0.2e-3,
                                    eps_r=4.3, thickness=35e-6)),
    np.linspace(0.5e9, 10e9, 20).tolist(),
    materials={"substrate": WidebandDielectric(eps_ref=4.3, tan_delta_ref=0.02,
                                               reference_hz=1e9)},
    conductor=dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
                   relative_permeability=1.0, roughness=dict(kind="smooth")),
    length=0.1)
network = line.analyze().network
Path("line.s2p").write_text(network.touchstone(), encoding="ascii")
print("\n".join(Path("line.s2p").read_text(encoding="ascii").splitlines()[:10]))
```

머리말에는 기준 임피던스와 포트 이름이 주석(`! Port 1: near:signal`)으로 남으므로 파일만
보고도 어느 포트가 어느 것인지 알 수 있습니다.

## 다시 읽어 비교하기

`loads_touchstone`은 단일 종단 Touchstone 텍스트를 읽습니다. 포트 이름은 직접 주세요. 파일의
포트 순서는 쓴 사람의 관례이며 SIPI는 추측하지 않습니다. `compare_networks`는 같은
주파수에서 표본화된 두 네트워크를 비교합니다.

```python
from sipi.touchstone import loads_touchstone, compare_networks

measured = loads_touchstone(Path("line.s2p").read_text(encoding="ascii"),
                            ports=2, port_names=network.port_names)
comparison = compare_networks(measured, network)
print("largest |delta S|:", comparison.max_abs_error)
assert comparison.max_abs_error < 1e-12
```

여기서는 우리가 쓴 파일이라 차이가 0입니다. 측정한 쿠폰이라면 `comparison.delta_s`에 주파수마다
복소 차이가 들어 있습니다. 요청하지 않으면 보간하지 않고, 어느 네트워크도 맞추거나 고치지
않습니다([Touchstone 입력](../touchstone.md)).

## 기준 임피던스 바꾸기

S 파라미터는 포트 기준에 따라 달라집니다. `renormalized`는 같은 네트워크를 다른 포트
임피던스(값 하나 또는 포트마다 하나) 기준으로 돌려줍니다.

```python
at_75 = network.renormalized(75)
back = at_75.renormalized(50)
print("return loss at 75 ohm, 0.5 GHz:", round(-20 * np.log10(abs(at_75.s[0, 0, 0])), 1), "dB")
assert np.allclose(back.s, network.s, atol=1e-12)
```

50 Ω 선로를 75 Ω 포트에서 보면 반사가 훨씬 커서 반사 손실이 약 35 dB에서 약 9 dB로
떨어집니다. 바꿨다가 되돌리면 원래 값이 나옵니다. `renormalized` 뒤에 쓴 Touchstone 파일의
머리말에는 새 기준이 적힙니다.
