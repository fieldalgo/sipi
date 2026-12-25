# 평면 쌍 위의 전원 분배망 (실험)

[English](../../../../../packages/sipi/pdn.md) · [평면 쌍 임피던스](plane_pair.md) · [저장 실행](execution.md) · [디캡 선택](decap_selection.md)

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

[`examples/sipi/pdn_target_impedance.py`](../../../../../../examples/sipi/pdn_target_impedance.py)는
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
높은 봉우리에 배정됩니다. 한계가 둘 남고, 각각 선택 스위치가 있습니다(없으면
꺼짐, 문서 필드 참고).

- 준 표본 가운데 국소 최대가 없어 낌새가 없는 봉우리는 찾지 못합니다.
  `refinement.seed_resonances`는 세분에 앞서 해석 대역 안 평면만의 고유
  주파수를 표본으로 더합니다(`"modal"`과 `"cavity"`. `max_added_frequencies`에
  포함되며 낮은 것부터 넣습니다). 부품을 달면 봉우리가 그 주파수에서 옮겨
  가므로 씨앗은 세분의 출발점일 뿐 봉우리 자체가 아닙니다. 저손실 평면에서
  3.5 디케이드에 표본 8개를 주면, 세분만으로는 아무것도 더하지 못해 최대
  `|Z|`가 69 % 낮았고, 씨앗을 쓰면 0.04 % 안이었습니다(씨앗 14개, 표본 68개
  추가). 씨앗 없이 쓸 때는 디케이드당 수십 개 이상의 표본을 주세요.
- 목표를 넘는 두 표본 사이에서, 목표 아래로 내려가는 좁은 골은 찾지 않아
  위반 대역이 실제보다 넓을 수 있습니다. 표본에 드러난 위반을 빠뜨리지는
  않습니다. `refinement.minima`는 목표를 넘는 표본의 국소 최소도 세분합니다.
  표본에 낌새가 있는 골을 따라 내려가고, 목표 아래로 내려가면 그 자리에서
  대역이 갈라집니다. `output.violation_details`는 대역마다 표본 수,
  `widest_gap`(대역 안 표본 사이의 가장 큰 상대 간격), `minimum_ohms`, `dips`를
  적습니다. `dips`는 최소 세분이 끝까지 되었으면 `"refined"`, 아니면
  `"unsearched"`입니다. 어느 쪽이든 `widest_gap`보다 좁고 표본에 드러나지 않은
  골은 배제하지 못합니다. 세부를 적을 때는 결과의 `target.notes`에도 이 점이
  들어갑니다.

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
| `output` (선택) | `plane_network`와 `violation_details`, 둘 다 true 또는 false |

선택 필드는 준 경우에만 저장합니다. 선택 필드가 없는 문서는 이 필드들이 생기기
전과 바이트, 요청 식별자, 결과 형태가 같습니다(시험으로 고정). `refinement`의
선택 스위치는 `seed_resonances`와 `minima`입니다. `output.plane_network`가
false이면 결과에서 `plane_network`를 빼고 부하 임피던스, 목표 평가, 진단은
둡니다(7포트·31개 주파수에서 0.42 MB 대신 15 kB).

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
`PdnBudgetError`를 냅니다. 또 포트² × 실행이 가질 수 있는 최대 주파수
수(준 것, 대역 끝, `max_added_frequencies`, `max_frequencies`로 제한)가 다음을
넘으면 메시를 만들기 전에 같은 오류를 냅니다.

- 어느 경우든 12,500,000(100포트·1,250개 주파수, 50포트·5,000개)
- 결과에 평면 네트워크가 들어갈 때 500,000(22포트·1,000개, 10포트·5,000개).
  메시지가 `output.plane_network: false`를 알려 줍니다.

측정(코어 4개, 따로 적지 않으면 `"modal"`, 100포트는 변 길이 0.5 mm):

| 포트 × 주파수 | 평면 네트워크 | 시간 | 최대 메모리 | 결과 |
|---|---|---|---|---|
| 10 × 400 (`"cavity"`) | 포함 | 0.7 s | 0.19 GB | 1.8 MB |
| 30 × 5,000 | 포함 | 5.7 s | 0.94 GB | 202 MB |
| 100 × 200 (`"cavity"`) | 포함 | 2.1 s | 0.46 GB | 91 MB |
| 45 × 5,000 | 제외 | 5.3 s | 0.84 GB | 0.4 MB |
| 100 × 1,000 | 제외 | 10.0 s | 0.87 GB | 0.1 MB |
| 100 × 5,000 | 제외 | 16.8 s | 3.4 GB | 0.4 MB |

평면 네트워크는 복소수 하나에 JSON 46바이트가 들고, 실행은 최대일 때 포트
쌍·주파수 하나에 약 68바이트를 가집니다. 두 한도는 결과를 약 23 MB, 실행을 약
1 GB 아래로 묶습니다. 둘째·셋째 행(네트워크 포함)과 마지막 행은 이제
거부됩니다. 포트가 16개를 넘으면 모드 합을 행렬 곱으로 계산합니다(100포트·
200개 주파수 `"cavity"`: 116 s 대신 2.1 s). 16개 이하에서는 달라진 것이
없습니다. `execute_saved` / `sipi run`에서 `"direct"`는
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

| H1 3.5 디케이드에 표본 8개, 저손실 평면, 부하와 열린 포트 | 씨앗과 세분을 쓴 4000개 표본 훑기 | 씨앗을 쓰면 2e-3 안; 없으면 추가 없음 | 씨앗 +4.0e-4; 없으면 −69.2 % |
| H1 같은 사례, tan delta 0.02 | 같음 | 씨앗을 쓰면 2e-3 안 | −2e-4, 위반 대역 5개 중 4개; 세분만으로는 −23.1 %, 1개 |
| H1 FEM 모드에서 얻은 씨앗 | 닫힌 식 모드에서 얻은 씨앗 | 최대 \|Z\| 5e-3, 그 주파수 2e-3 | −1.6e-4, 5.9e-6 |
| H2 P3 문서 사례에 `minima` | 4990개 표본 훑기 | 대역 여섯, 끝 4e-3 안 | 대역 여섯, 2.1e-3 (표본 28개 더) |
| H3 평면 네트워크를 뺀 결과 | 포함한 결과 | 그 키만 빼고 같음 | 같음 |
| H3 크기 한도 | 메시 전에 거부 | 메시지에 수와 대안 | 통과 |
| H3 행렬 곱으로 계산한 모드 합(20포트) | einsum | 1e-10 | 2e-13 |
| H4 선택 필드가 없는 문서 | 필드가 생기기 전의 바이트, 요청 식별자, 결과 키 | 동일 | 동일 |

P3 문서 사례에서 세분한 결과의 위반 대역은 다섯, 촘촘한 훑기는 여섯입니다.
촘촘한 훑기는 180.5~183.2 MHz에서 목표 아래로 내려가는 골을 찾는데, 이 골은
목표를 넘는 두 세분 표본 사이에 있습니다(위의 둘째 한계).
`refinement.minima`를 켜면 이 골을 찾습니다(H2).

## 브라우저 런타임에서

Node 22 위 Pyodide 314.0.8(Python 3.14, wasm32, numpy 2.4.6, scipy 1.18.0,
같은 배포판의 shapely. `array-api-compat`, galerkin, meshine, sipi는 순수 Python
소스)에서 희소 고유모드 풀이를 포함해 코드가 그대로 돌았고 수치도 네이티브
실행과 같았습니다. 2026-11-29 측정:

| 사례 | 네이티브 | Pyodide |
|---|---|---|
| `sipi.pdn` import | 0.7 s | 4.1 s |
| 예제(5포트, 5822절점, 14모드, 200 + 82개 주파수) | 0.74 s | 1.3~1.8 s |
| 같은 평면 쌍을 3 GHz까지, 31246절점: 메시 | 2.9 s | 5.0 s |
| …: 400개 주파수 modal 훑기(103모드) | 4.4 s | 15.9 s |
| …: 같은 모드로 주파수 200개 더 | 0.012 s | 0.030 s |
| 메모리 | 최대 0.35 GB | wasm 힙 0.58 GB(프로세스 1.06 GB) |

numpy, scipy, shapely를 싣는 데 4.5 s가 걸렸습니다. 브라우저가 아니라 Node에서
쟀고 사례마다 한 번씩 실행했습니다.

## 한계

- 평면 쌍 하나. 비아와 다른 층은 없습니다. 부품은 한 포트의 이상적인 직렬
  가지입니다.
- 레귤레이터는 선형 출력 임피던스입니다. 제어 루프와 부하 전류의 스펙트럼은
  다루지 않습니다.
- 판정은 표본(준 것과 더한 것)에 대한 것이며 연속 대역에 대한 것이 아닙니다.
- 평면 모델 자체의 한계는 [평면 쌍 문서](plane_pair.md#한계)에 있습니다.
