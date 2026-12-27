# 디커플링 커패시터 선택 (실험)

[English](../../../../../packages/sipi/decap_selection.md) · [전원 분배망](pdn.md) · [저장 실행](execution.md)

`sipi.decap_selection`은 작은 부품 목록에서 디커플링 커패시터를 골라, 부하가 보는
임피던스가 모든 평가 주파수에서 목표 이하가 되게 합니다. 모든 조합을 시험하고(전수 탐색)
부품 수가 적은 순, 비용이 낮은 순, 여유가 큰 순으로 순위를 매깁니다. 저장 입력은
`sipi.decap-selection/1`이며 `sipi validate`와 `sipi run`으로 실행합니다. **실험 기능**입니다.
`sipi` 최상위에서 내보내지 않으며 이름, 한도, 스키마가 바뀔 수 있습니다.

```python
import numpy as np
from sipi.decap_selection import DecapPart, select_decaps
from sipi.pdn import Decap, Vrm, target_impedance

target = target_impedance(1.0, 0.03, 1.2)   # 1.0 V rail, 3 % ripple, 1.2 A step: 25 mOhm
frequency = np.geomspace(1e4, 2e7, 121)
parts = [
    DecapPart("100u", Decap(100e-6, esr=5e-3, esl=1.5e-9, mounting_inductance=0.5e-9), 4, cost=0.30),
    DecapPart("10u", Decap(10e-6, esr=3e-3, esl=0.5e-9, mounting_inductance=0.4e-9), 8, cost=0.05),
    DecapPart("1u", Decap(1e-6, esr=8e-3, esl=0.4e-9, mounting_inductance=0.4e-9), 8, cost=0.02),
    DecapPart("100n", Decap(100e-9, esr=20e-3, esl=0.35e-9, mounting_inductance=0.4e-9), 8, cost=0.01),
]
result = select_decaps(frequency, target, parts, max_parts=12, vrm=Vrm(1e-3, 20e-9),
                       plane_capacitance=5e-9)
print(result.status, dict(zip(result.part_names, result.counts)))
print(f"{result.parts} parts, cost {result.cost:.2f}, margin {result.margin:.3f} "
      f"at {result.frequency_at_margin / 1e6:.3f} MHz, {result.combinations} combinations")
```

출력은 `selected {'100u': 3, '10u': 3, '1u': 1, '100n': 0}`과
`7 parts, cost 1.07, margin 0.997 at 0.063 MHz, 1385 combinations`입니다. 부품 7개로
25 mΩ를 만족하고, 가장 나쁜 점은 63 kHz 근처에서 레귤레이터 인덕턴스와 벌크 커패시터가 만드는
반공진입니다. 목표가 20 mΩ이면 부품 12개 이하의 어떤 조합도 만족하지 못하며, 결과는 `none`과
가장 가까운 조합, 그 여유입니다.

## 모델

평면 사이의 한 마디에서 다른 평면으로 가는 병렬 가지들입니다.

- 선택 사항인 레귤레이터 `sipi.pdn.Vrm`: R + jωL
- 선택 사항인 평면 정전용량 C_p: 1/(jωC_p)
- 이미 보드에 있는 커패시터(`fixed`): 각각 개수가 있는 `sipi.pdn.Decap`
- 후보 부품 i = 1..K: 각각 n_i = 0..`max_count`번 놓는 `Decap`

Z(f) = 1 / (Y_vrm + Y_plane + Σ m_j/Z_j + Σ n_i/Z_i)이고
Z_i = ESR + jω(ESL + 실장 인덕턴스) + 1/(jωC)는 [`sipi.pdn`](pdn.md#모델)과 같은 가지입니다.
가지가 하나도 없는 조합은 Z = ∞입니다.

모든 것이 한 점에 있습니다. 평면의 퍼짐 인덕턴스, 커패시터마다의 배치, 평면 사이 결합은
모델링하지 않습니다. 실제 평면 쌍에서 선택을 확인하려면 고른 부품을
[`sipi.pdn/1`](pdn.md) 문서의 포트에 놓으세요.

## 목표와 순위

제약은 모든 평가 주파수에서 |Z(f)| ≤ Z_target(f)입니다. Z_target은 Ω 단위 값 하나이거나
(주파수, 임피던스) 점의 표이며, 표는 log f와 log Z에서 선형 보간합니다. 대역은 표 범위 안이어야
합니다. 표본만 판정합니다(`"coverage": "frequency-samples-only"`). 두 표본 사이의 봉우리는 보이지
않으므로 반공진 근처에 점을 충분히 주세요.

조합의 여유(margin)는 max_f |Z(f)|/Z_target(f)이고, 여유가 1 이하이면 목표를 만족합니다.
Σ n_i ≤ `max_parts`인 모든 조합을 계산하고 다음 순서로 순위를 매깁니다.

1. 부품 수 Σ n_i가 가장 적은 것
2. 모든 부품에 비용이 있으면 총비용 Σ n_i·cost_i가 가장 낮은 것(일부 부품에만 비용이 있으면 거부)
3. 여유가 가장 작은 것
4. 동률 깨기: 부품 목록 순서의 개수 벡터 (n_1, …, n_K)가 사전식으로 가장 작은 것. 같은 부품 두
   개 사이에서는 목록의 뒤 부품을 놓습니다.

만족하는 조합이 없으면 상태는 `none`이고 가장 가까운 조합을 알려 줍니다. 여유가 가장 작은 것,
그다음 부품 수, 비용, 같은 동률 깨기 순입니다. 한 플랫폼에서 같은 입력은 같은 조합을 줍니다.
모든 합을 정해진 순서로 구하고, 순위는 정확한 값을 비교합니다.

한 번의 탐색은 부품 16개, 한 부품 64개, 조합 안의 부품 64개, 주파수 2000개, 조합 1,000,000개,
조합 × 주파수 × (부품 수 + 1) 5×10⁸까지 받습니다. 더 큰 탐색은 아무것도 계산하기 전에 거부합니다.
조합 수는 `sipi.decap_selection.decap_combinations`가 알려 줍니다.

## 저장 문서 `sipi.decap-selection/1`

정확히 다음 필드이며 모두 필수입니다.

| 필드 | 내용 |
|---|---|
| `schema` | `"sipi.decap-selection/1"` |
| `frequency` | `start_hz`, `stop_hz`, `points`: 로그 간격, 양 끝 포함. 시작과 끝이 같으면 주파수 하나(`points` 1) |
| `target` | `{"impedance_ohms": z}` 또는 `{"table": [{"frequency_hz", "impedance_ohms"}, ...]}`(2..1000점) |
| `vrm` | `null` 또는 `resistance_ohms`, `inductance_h` |
| `plane_capacitance_f` | 0 이상. 0이면 넣지 않음 |
| `fixed` | `name`, `capacitance_f`, `esr_ohms`, `esl_h`, `mounting_inductance_h`, `count`의 목록 |
| `parts` | `name`, `capacitance_f`, `esr_ohms`, `esl_h`, `mounting_inductance_h`, `max_count`, `cost`의 목록(`cost`는 모든 부품에 0 이상의 수이거나 모든 부품에 `null`) |
| `search` | `max_parts` |

```json
{
  "schema": "sipi.decap-selection/1",
  "frequency": {"start_hz": 1e4, "stop_hz": 2e7, "points": 121},
  "target": {"impedance_ohms": 0.025},
  "vrm": {"resistance_ohms": 0.001, "inductance_h": 2e-8},
  "plane_capacitance_f": 5e-9,
  "fixed": [],
  "parts": [
    {"name": "10u", "capacitance_f": 1e-5, "esr_ohms": 0.003, "esl_h": 5e-10,
     "mounting_inductance_h": 4e-10, "max_count": 8, "cost": 0.05}
  ],
  "search": {"max_parts": 12}
}
```

```text
sipi validate decaps.json
sipi run decaps.json --output decaps-result.json
```

결과(영수증의 `execution.result`)에는 `status`(`selected` 또는 `none`), 부품별 `counts`,
`parts`, `cost`(비용이 없으면 `null`), `margin`, `frequency_at_margin_hz`,
`impedance_ohms`(모든 주파수의 |Z|)를 담은 `selection`(상태가 `none`이면 `closest`), 그리고
`ranking`(위 규칙을 글로), `combinations`, `coverage`, `frequency_hz`, `target_ohms`가 있습니다.
무한대인 |Z|나 여유는 `null`입니다.

## 검증 (`tests/sipi/test_decap_selection.py`)

- |Z(f)|를 닫힌형과 상대 10⁻¹²로 비교: 커패시터 하나(√(ESR² + (ωL − 1/(ωC))²)), 같은 커패시터
  n개(그 값 / n), 레귤레이터와 평면 정전용량의 병렬((R + jωL)/(1 − ω²LC + jωRC)), 반공진이 대역
  안에 있는 서로 다른 커패시터 두 개의 병렬. 직렬 공진에서 임피던스는 ESR입니다(10⁻⁹).
- 고른 조합을 SIPI를 쓰지 않는 순수 Python 열거와 무작위 부품 목록 40개에서 비교: 개수가 같고,
  여유는 10⁻¹² 안.
- 순위 사례: 부품 수 우선, 여유보다 비용, 같은 부품 사이의 동률 깨기, 가장 가까운 조합과 함께
  `none`, 가지가 없는 조합, 레귤레이터만으로 만족.
- 저장 문서: 왕복, Python 호출과 같은 결과, 두 번의 `sipi run` 결과가 바이트 단위로 같음.

사전 등록한 306개 사례 연구(V1–V5)는 연구 기록과 함께 보관합니다.

## 한계

- 집중 마디 하나입니다. 배치, 비아 인덕턴스, 평면 퍼짐 인덕턴스, 여러 평면 사이 결합은 없습니다.
- 레귤레이터는 선형 출력 임피던스입니다.
- 주파수 표본만 판정합니다.
- 웹 앱에서는 전원 모듈의 **디커플링 커패시터 선택** 패널이 같은 엔진 호출로 이 문서를 만들고
  실행합니다. 브라우저 결과는 `sipi run`과 상대 1e-9 또는 절대 1e-12 안에서 일치하고 같은 부품을 고릅니다
  ([전원 공급](../../../../../../workbench/POWER.ko.md#디커플링-커패시터-선택)).
