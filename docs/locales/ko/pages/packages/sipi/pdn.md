# 평면 쌍 위의 전원 분배망 (실험)

[English](../../../../../packages/sipi/pdn.md) · [평면 쌍 임피던스](plane_pair.md) · [저장 실행](execution.md)

`sipi.pdn`은 [평면 쌍](plane_pair.md) 하나의 포트에 디커플링 커패시터와
레귤레이터를 연결해 부하가 보는 임피던스를 구하고, 목표 임피던스와 견주어
판정합니다. 입력은 저장 문서 `sipi.pdn/1`이며 다른 저장 입력처럼
`sipi validate`와 `sipi run`으로 실행합니다. **실험 기능**입니다. `sipi`
최상위에서 내보내지 않으며 이름, 기본값, 스키마가 바뀔 수 있습니다.

```python
import numpy as np
from sipi.dielectric import WidebandDielectric, dielectric_to_dict
from sipi.pdn import PdnDocument

def square(x, y, w):
    return dict(polygon=[[x - w/2, y - w/2], [x + w/2, y - w/2], [x + w/2, y + w/2], [x - w/2, y + w/2]])

document = PdnDocument(
    dict(outline=dict(polygon=[[0, 0], [0.1, 0], [0.1, 0.08], [0, 0.08]]),
         holes=[dict(circle=dict(center=[0.075, 0.02], radius_m=5e-3, segments=32))],
         separation_m=100e-6,
         dielectric=dielectric_to_dict(WidebandDielectric(4.2, 0.02, 1e9)),
         conductor=dict(conductivity_s_per_m=5.8e7, thickness_m=35e-6, surface_impedance="finite")),
    [dict(name="ic", shape=square(0.020, 0.020, 2e-3), role="load", model=None),
     dict(name="c1", shape=square(0.026, 0.020, 2e-3), role="decap",
          model=dict(capacitance_f=1e-6, esr_ohms=0.010, esl_h=0.5e-9, mounting_inductance_h=0.3e-9)),
     dict(name="vrm", shape=square(0.090, 0.070, 2e-3), role="vrm",
          model=dict(resistance_ohms=2e-3, inductance_h=20e-9))],
    np.geomspace(1e4, 1e9, 200),
    target=dict(kind="ripple", voltage_v=1.0, ripple=0.05, current_step_a=2.0, frequency_hz=[1e4, 1e8]))

result = document.analyze()
result.passed            # False: the target is not met
result.checks[0]         # largest |Z|, its frequency, the bands above the target
result.z_load            # (F, loads, loads) ohm on result.frequency
result.network()         # the bare planes as a LineNetwork
text = document.dumps()  # sipi.pdn/1; PdnDocument.loads(text) reads it back
```

[`examples/sipi/pdn_target_impedance.py`](https://github.com/fieldalgo/sipi/blob/main/examples/sipi/pdn_target_impedance.py)는
커패시터 셋과 레귤레이터가 있는 평면 쌍을 계산합니다(코어 4개에서 1.5 s).

## 모델

평면 쌍의 포트마다 역할이 있습니다.

| `role` | 두 평면 사이에 연결되는 것 | `model` |
|---|---|---|
| `load` | 없음. 이 포트의 임피던스가 결과입니다 | `null` |
| `decap` | `ESR + j omega (ESL + 장착 L) + 1 / (j omega C)` | `capacitance_f`, `esr_ohms`, `esl_h`, `mounting_inductance_h` |
| `vrm` | 이상 전원까지 `R + j omega L` | `resistance_ohms`, `inductance_h` |
| `open` | 없음 | `null` |

평면만의 행렬을 Z, 부품 포트의 `y = 1 / z`(나머지는 0)라 하면

    Z_loaded = (Z^-1 + diag(y))^-1 = (1 + Z diag(y))^-1 Z.

`connect_shunts(z, {포트 번호: z_branch(f)})`는 임의의 Z에 이 계산을 하고,
`Decap`과 `Vrm`은 `impedance(frequency)`를 줍니다. 부품 값은 상수입니다.
바이어스·온도 의존이 없고, 커패시터끼리는 평면을 통해서만 결합합니다. 장착
인덕턴스는 직접 넣는 수이며, 평면의 퍼짐 인덕턴스는 패치가 이미 담고
있습니다.

## 목표 임피던스

`target_impedance(voltage, ripple, current_step)`는 `V ripple / dI`입니다.
문서의 `target`은 다음 둘 중 하나입니다.

- `{"kind": "ripple", "voltage_v", "ripple", "current_step_a", "frequency_hz"}`
- `{"kind": "impedance", "impedance_ohms", "frequency_hz"}`

`frequency_hz`는 `[low, high]` 대역이거나 전체 대역을 뜻하는 `null`입니다.
해석 대역 안에 있는 대역 끝은 표본이 됩니다. 대역 안 모든 표본에서
`|Z_loaded[load, load]|`가 목표 이하이면 그 부하는 통과입니다. `TargetCheck`마다
최대값, 그 주파수, 여유, 위반 대역(목표를 넘는 연속 표본의 처음과 끝)이 들어
있습니다.

판정은 표본에서만 합니다. 표본 사이의 좁은 봉우리를 놓치지 않도록
`analyze`가 표본을 더합니다(`refine_frequencies`).

- 부하 `|Z|`의 국소 최대인 표본마다, 양옆 구간의 기하 중점에 표본을 더합니다.
  두 이웃이 모두 그 값의 `tolerance`(기본 1 %) 안에 들 때까지 되풀이합니다.
  그런 세 표본을 지나는 포물선은 가운데 값을 그 8분의 1 넘게 웃돌 수
  없습니다.
- 대역 안에서 `|Z|`가 목표를 가로지르는 구간마다 중점에 표본을 더합니다.
  구간이 0.1 %보다 좁아질 때까지 되풀이합니다.

절차는 결정적입니다. `max_added_frequencies`(기본 1000)나 주파수 예산에서
멈추며, 그때는 `refinement["complete"]`가 false이고 마지막으로 더한 표본은 가장
높은 봉우리에 배정됩니다. 한계가 둘 남습니다.

- 준 표본 가운데 국소 최대가 없어 낌새가 없는 봉우리는 찾지 못합니다.
  디케이드당 수십 개 이상의 표본을 주세요.
- 목표를 넘는 두 표본 사이에서, 목표 아래로 내려가는 좁은 골은 찾지
  않습니다. 그래서 위반 대역이 실제보다 넓을 수 있습니다. 표본에 드러난
  위반을 빠뜨리지는 않습니다.

`"modal"`과 `"cavity"`에서 더한 표본 하나의 비용은 모드 합 한 번이고,
`"direct"`에서는 분해 한 번입니다.

## 저장 문서 `sipi.pdn/1`

필드는 정확히 다음과 같고 저장 형태에서는 모두 필수입니다(`PdnDocument(...)`가
기본값을 채웁니다).

| 필드 | 내용 |
|---|---|
| `schema` | `"sipi.pdn/1"` |
| `plane_pair` | `outline`, `holes`(목록), `separation_m`, `dielectric`, `conductor` |
| `ports` | `name`, `shape`, `role`, `model`의 목록 |
| `frequency_hz` | 증가하는, 0보다 큰 값 |
| `target` | 위 참고, 또는 `null` |
| `solver` | `method`(`modal`, `direct`, `cavity`), `mode_ratio`(3), `cells_per_wavelength`(20), `cavity_lobes`(8), `mesh` = `edge_size_m`, `far_size_m`(`null`이면 기본값), `grade`(0.15) |
| `refinement` | `max_added_frequencies`(1000, 0이면 끔), `tolerance`(0.01) |
| `budgets` | `max_nodes`(30000, 최대 50000), `max_modes`(400, 최대 400), `max_ports`(100, 최대 100), `max_frequencies`(5000, 최대 5000) |
| `reference_ohms` | 평면 네트워크 출력의 기준 임피던스(50) |

- 모양은 `{"polygon": [[x, y], ...]}` 또는
  `{"circle": {"center": [x, y], "radius_m", "segments"}}`이고 단위는 미터입니다.
- `dielectric`은 `sipi.dielectric/1` 문서(`constant`, `debye`, `wideband`,
  `table`)입니다. 인과 모델을 권합니다. 상수 손실 탄젠트도 읽지만 실행
  결과가 Kramers–Kronig 불일치를 경고로 알립니다.
- `conductor`는 `conductivity_s_per_m`(무손실 평면이면 `null`), `thickness_m`,
  `surface_impedance`(`"skin"` 또는 `"finite"`,
  [평면 쌍 임피던스](plane_pair.md#도체-손실) 참고)입니다.

읽을 때 모든 필드, 모양의 배치, 메시 없이 알 수 있는 예산(포트, 주파수)을
검사하며 메시는 만들지 않습니다. 모르는 필드나 빠진 필드, 중복 JSON 키,
유한하지 않은 수, 수 자리의 불리언은 거부합니다. `analyze`는 메시 절점이
`max_nodes`를 넘거나 필요한 모드가 `max_modes`를 넘으면 고유모드 풀이 전에
`PdnBudgetError`를 냅니다. `execute_saved` / `sipi run`에서 `"direct"`는
주파수(준 것, 대역 끝, `max_added_frequencies`)마다 평가 하나로 세어
`max_evaluations`와 비교합니다. `"modal"`과 `"cavity"`는 문서 자체의 예산으로
묶입니다.

실행 결과에는 `frequency_hz`(준 것과 더한 것), `port_names`, `port_roles`,
`plane_network`(평면만의 S), `load_ports`, `load_impedance_ohms`, `target`(값,
`passed`, 부하별 판정, `coverage: "frequency-samples-only"`), `refinement`,
`modes`, `mesh`, `diagnostics`(수동성, Kramers–Kronig 불일치, 표피 깊이, 포트
크기, 경고)가 들어 있습니다.

## 검증 (`tests/sipi/test_pdn.py`)

2026-11-29, Linux, Python 3.12, 고정한 엔진에서 측정했습니다.

| 사례 | 기준 | 판정 기준 | 측정값 |
|---|---|---|---|
| P1 유한 두께 구리, 얇은 극한, f = 경계 주파수의 1e-6, 1e-4, 1e-2배 | `1 / (sigma t) + j omega mu0 t / 3` | 1e-11, 3e-9, 3e-5 | 8.9e-14, 8.9e-10, 8.9e-6 |
| P1 유한 두께 구리, 두꺼운 극한, f = 경계 주파수의 100배 | `(1 + j) / (sigma delta)` | 2e-8 | 4.1e-9 |
| P1 띠 100 × 2 mm, 두 구리 모델, 10 kHz~1 GHz | 같은 표면 임피던스를 쓴 개방 선로 닫힌 식, Z21 | 3e-5 | 6.5e-6 |
| P1 띠 먼 끝의 레귤레이터 1 mΩ, 10 Hz와 100 Hz | `R + 2 L_eff / (sigma t w)` = 48.95 mΩ | 1e-3 | −1.2e-4 (`"skin"`은 1.08 mΩ) |
| P2 `connect_shunts` | 병렬 합성, 분로 하나의 닫힌 식 | 1e-12 | 통과 |
| P2 7포트 평면 쌍에 커패시터 넷과 레귤레이터, 60개 주파수 | 같은 회로를 `connect_networks`와 `lumped_network`로 포트마다 연결 | 최대 \|Z\| 대비 1e-10, 원소별 1e-7 | 1.8e-12, 1.1e-9 |
| P3 병렬 R-L-C 봉우리, Q = 200, 네 디케이드에 81개 표본 | 봉우리 값과 주파수 | 0.125 % 안; 9회, 표본 18개 | −7.0e-5; 주파수 3.0e-5 |
| P3 문서, 5.3 디케이드에 60개 표본 | 4990개 표본 훑기 | 최대 \|Z\| 2e-3 안, 위반 대역 끝 4e-3 안 | +3.5e-4 (표본 165개 추가; 61개 표본만으로는 −40 %) |
| P4 `execute_saved`로 modal 대 direct, 구멍 있는 평면 | 서로 | 1e-3 | 2.3e-4 |

P3 문서 사례에서 세분한 결과의 위반 대역은 다섯, 촘촘한 훑기는 여섯입니다.
촘촘한 훑기는 180.5~183.2 MHz에서 목표 아래로 내려가는 골을 찾는데, 이 골은
목표를 넘는 두 세분 표본 사이에 있습니다(위의 둘째 한계).

## 한계

- 평면 쌍 하나. 비아와 다른 층은 없습니다. 부품은 한 포트의 이상적인 직렬
  가지입니다.
- 레귤레이터는 선형 출력 임피던스입니다. 제어 루프와 부하 전류의 스펙트럼은
  다루지 않습니다.
- 판정은 표본(준 것과 더한 것)에 대한 것이며 연속 대역에 대한 것이 아닙니다.
- 평면 모델 자체의 한계는 [평면 쌍 문서](plane_pair.md#한계)에 있습니다.
