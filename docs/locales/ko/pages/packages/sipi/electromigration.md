# 전기 이동(electromigration) 상대 지표

[English](../../../../../packages/sipi/electromigration.md) · [전원면](overview.md#전원면-dc-전압강하ir-drop) · [DC 전압 강하 안내](../../../../../power-plane-drop.ko.md)

`sipi.electromigration`은 Black 식으로 DC 전류밀도와 온도를 기준 조건과
비교합니다. **수명 예측이 아니라 상대 지표입니다.** 같은 금속·공정에서 "이곳의
기대 수명이 기준 조건보다 얼마나 짧은가(또는 긴가)"에 답하고, 그 비율로 평면의
영역 순위를 매깁니다. 고장까지의 시간은 주지 않습니다.

이 모듈은 `sipi.electromigration`으로 쓰며 `sipi` 최상위에서 내보내지 않습니다.

## 정의

Black 식(J. R. Black, *IEEE Trans. Electron Devices* ED-16(4), 338–347, 1969)은
DC 전류에서 고장까지의 중앙값 시간을 `MTTF = A J^(-n) exp(Ea / (k_B T))`로
나타냅니다. 앞 계수 `A`는 금속, 공정, 고장 기준에 따라 다르며, 기준 조건의 같은
식으로 나누면 사라집니다.

```text
r(J, T) = MTTF(J, T) / MTTF(J_ref, T_ref)
        = (|J| / J_ref)^(-n) · exp((Ea / k_B) · (1/T − 1/T_ref))
s = 1 / r   (상대 고장률)
```

- `r < 1`: 기준보다 기대 수명이 짧음, `r > 1`: 김.
- `J = 0`이면 `r = inf`, `s = 0`입니다.
- `k_B`는 SI 정의에서 정확히 나오는 8.617333262…e-5 eV/K(`BOLTZMANN_EV`)입니다.
- J는 크기만 씁니다. 식은 DC용이며, AC·펄스 전류에는 따로 평균 가정이 필요하고
  이 모듈은 그 가정을 하지 않습니다.

## 입력

| 입력 | 단위 | 허용 | 거부 이유 |
| --- | --- | --- | --- |
| `current_exponent` n | — | 0 < n ≤ 10 | MTTF는 J^(−n)로 줄어듦. 음수 n은 부호 실수 |
| `activation_energy_ev` Ea | eV | 0.05 ≤ Ea ≤ 3 | 1e-19 근처 값은 줄(J) 단위 |
| `source` | 문자열 | 비어 있지 않음 | n과 Ea는 경험값이므로 출처를 적음 |
| 온도 T, T_ref | K | 200 ≤ T ≤ 1000 | 85 같은 값은 섭씨(°C) |
| `current_density` J_ref | A/m² | > 0, 유한 | |

n, Ea, J_ref, T_ref에는 **기본값이 없습니다.** n과 Ea는 한 금속·공정에 맞춘
값이므로 자신의 데이터나 공급사 자료에서 가져오세요. 위 범위는 단위 실수를 잡기
위한 검사이지 재료 안내가 아닙니다. J와 J_ref가 같은 단위이면 어떤 단위든 됩니다.

## 사용

```python
from sipi import PowerPlane, Sink, Source, circle, rectangle_outline
from sipi.electromigration import (BlackParameters, ReferenceCondition, plane_electromigration,
                                   relative_mttf, trace_current_density, via_barrel_current_density)

plane = PowerPlane(
    rectangle_outline(0, 0, 60e-3, 40e-3), thickness=35e-6,
    holes=[rectangle_outline(25e-3, 10e-3, 32e-3, 32e-3)],
    sources=[Source("vrm", circle((6e-3, 6e-3), 2e-3), voltage=1.0)],
    sinks=[Sink("cpu", circle((48e-3, 26e-3), 3e-3), current=10.0),
           Sink("mem", circle((50e-3, 8e-3), 1.5e-3), current=3.0)])
result = plane.solve()

black = BlackParameters(current_exponent=2.0, activation_energy_ev=0.9,
                        source="illustrative values, not material data")
reference = ReferenceCondition(current_density=10e6, temperature=358.15)  # 10 A/mm², 85 °C

em = plane_electromigration(result, black, reference, temperature=358.15)
print(em.mean_relative_rate, em.area_quantile(0.01), em.worst)
print(em.ranking(5))

# closed-form current densities of a trace and a plated via barrel
j_trace = trace_current_density(1.0, width=0.2e-3, thickness=35e-6)
j_via = via_barrel_current_density(1.0, drill_diameter=0.3e-3, plating_thickness=25e-6)
print(relative_mttf([j_trace, j_via], 358.15, black, reference))
```

[`examples/sipi/plane_electromigration.py`](../../../../../../examples/sipi/plane_electromigration.py)는
이 평면을 85 °C와 105 °C에서 계산합니다. 예시값 n = 2, Ea = 0.9 eV에서 면적 평균
상대 고장률은 85 °C에서 1.27, 105 °C에서 5.94입니다. 가장 작은 r은 13 A가 모두
지나는 레귤레이터 접점에 있으며 각각 0.0465와 0.00994입니다.

### `plane_electromigration(result, parameters, reference, *, temperature, temperature_at=None)`

`result`는 `PowerPlane.solve()` 결과입니다. `temperature`(K)는 다음 중 하나입니다.

- 평면 전체에 하나인 스칼라
- 메시 절점마다 하나, 모양 (N,). 각 요소는 세 절점의 평균을 씁니다. 같은 메시에서
  따로 푼 열 해석(예: galerkin 정상 줄 발열)의 절점 온도를 그대로 넘길 수 있습니다.
- 요소마다 하나, 모양 (T,)

메시의 절점 수와 요소 수가 같으면 `temperature_at="nodes"` 또는 `"elements"`를
지정합니다.

반환되는 `PlaneElectromigration`에는 요소별 `current_density`(|J|, A/m²),
`temperature`(K), `area`(m²), `centroid`(m), `relative_mttf`(r), `relative_rate`(s)와
다음이 있습니다.

- `worst`: 가장 작은 r의 (요소, 중심, r)
- `mean_relative_rate`: s의 면적 가중 평균 `Σ s A / Σ A`
- `area_quantile(q)`: 구리 면적의 비율 q가 그보다 작은 r을 갖는 값. 요소를 r 순으로
  정렬해 누적 면적이 전체의 q에 처음 닿는 요소의 r입니다(보간 없음).
- `ranking(count)`: r이 가장 작은 `count`개 요소

### 도우미

- `relative_mttf(current_density, temperature, parameters, reference)`: 스칼라·배열의 r
- `trace_current_density(current, width, thickness)`: `I / (w t)`
- `via_barrel_current_density(current, drill_diameter, plating_thickness)`:
  `r`이 드릴 반지름일 때 `I / (π (r² − (r − t)²))`. 도금 두께가 `r` 이상이면 채움
  비아 `I / (π r²)`입니다. 전류는 배럴에 균일하다고 가정합니다.

## 메시와 모서리

구리의 재진입 모서리에서 |J|는 모서리까지 거리 ρ에 대해 ρ^(−1/3)로 커집니다.
요소 |J|의 최댓값과 그에 따른 `worst`는 그곳을 세분할수록 커지며 수렴하지
않습니다. 평면의 `Sink`는 접점에 균일 전류를 주므로 부하 접점 옆의 전류밀도는
모델 가정입니다. 메시 사이 비교에는 `mean_relative_rate`와 `area_quantile`을 쓰고,
`worst`와 `ranking`은 위치로 읽되 값을 비교하기 전에 세분하세요.

## 다루지 않는 것

시간·연 단위 수명, 줄 발열과 결합한 온도 의존 전도도(온도는 입력), 비아와 평면이
만나는 곳의 전류 집중, 짧은 선로(Blech) 효과, AC·펄스 전류, 구리 두께 방향 전류,
여러 층.

## 검증(`tests/sipi/test_electromigration.py`)

- 두 조건의 비율이 독립 50자리 십진 계산과 1e-12 안에서 같습니다. n ∈ {1, 2, 3.5},
  Ea ∈ {0.5, 0.9, 1.2} eV, 전류 비 네 가지, 온도 쌍 여덟 가지입니다.
- J와 J_ref의 단위를 함께 바꾸거나 J의 부호를 바꿔도 r은 같고, J나 T가 오르면
  엄격히 줄며, 기준에서 정확히 1입니다.
- 선로·비아 도우미가 닫힌 꼴과 1e-14 안에서 같습니다.
- 균일 띠에서 모든 요소의 |J|와 r이 `I / (W t)`와 1e-9 안에서 같습니다.
- x에 선형인 절점 온도가 요소 중심 온도로 정확히 옮겨집니다.
- 면적 가중 평균과 분위를 불균등 메시에서 손으로 계산해 확인합니다.
- L자 평면(20 × 20 mm에서 10 × 10 mm 모서리를 뺀 판, 5 A가 모서리를 돌아감)에서 가장
  작은 r은 재진입 모서리에 닿은 요소에 있습니다.
- 그 평면의 메시 수렴. n = 2, Ea = 0.9 eV, 균일 358.15 K, (edge_size, far_size) = (h, h)
  이며 판정 기준은 실행 전에 정했습니다.

  | h (mm) | 절점 | `mean_relative_rate` | `area_quantile(0.10)` | `area_quantile(0.01)` | `worst` r | 최대 \|J\| (A/mm²) |
  | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
  | 0.667 | 1601 | 0.8512 | 0.8178 | 0.4040 | 0.127 | 40.1 |
  | 0.333 | 6273 | 0.8522 | 0.8210 | 0.4129 | 0.078 | 51.1 |
  | 0.167 | 24833 | 0.8526 | 0.8203 | 0.4115 | 0.049 | 64.6 |

  0.333 mm에서 0.167 mm로 가면 평균 고장률은 0.05 %(기준 ≤ 1 %), 10 % 분위는
  0.09 %(≤ 2 %) 바뀌며 각각 앞 단계보다 작습니다. 최대 |J|는 세분할 때마다 1.27배로
  커져 모서리 특이의 2^(1/3) = 1.26에 가깝고, `worst`는 계속 줄어 수렴하지 않습니다.
- 위 표의 거부 입력은 모두 단위를 밝힌 `ValueError`를 냅니다.

결과는 Linux에서 얻었습니다. 이 모듈은 macOS와 Windows에서 아직 검증되지 않았습니다.
