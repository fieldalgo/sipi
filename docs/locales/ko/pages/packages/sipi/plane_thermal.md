# 전원면 온도 (전기–열 반복)

[English](../../../../../packages/sipi/plane_thermal.md) · [전원면](overview.md#전원면-dc-전압강하ir-drop) · [DC 전압 강하 안내](../../../../../power-plane-drop.ko.md)

구리의 저항률은 온도가 오르면 커집니다. 큰 전류가 흐르는 평면은 뜨거워지고, 그만큼 전압이 더 떨어지며,
그래서 더 뜨거워집니다. `PowerPlane(..., thermal=PlaneThermal(...))`은 DC 전압 강하 풀이에 이 되먹임을
더합니다. 전압·전류밀도와 함께 절점 온도를 돌려줍니다. `thermal`을 주지 않으면 평면은 전과 똑같이 풀립니다.

모델은 `sipi.plane_thermal`에 있고 `sipi` 최상위에서 내보내지 않습니다.

## 모델

전기와 열 문제는 구리의 한 메시를 함께 씁니다.

```text
electric:  div(sigma(T) t grad V) = 0,      sigma(T) = sigma0 / (1 + alpha (T - T0))
heat:      -div(k t grad T) + h (T - T_a) = sigma(T) |grad V|^2 t        [W/m^2]
```

- `sigma0`는 `PowerPlane.conductivity`이고 기준 온도 `T0`에서 성립합니다. 저항률은 온도에 선형입니다:
  `rho = rho0 (1 + alpha (T - T0))`.
- 열 모델은 **층 평균**입니다. 구리 두께 `t` 방향으로 온도가 같습니다. `h`(W/(m² K))는 평면에서 온도
  `T_a`의 주변으로 가는 모든 길을 면적당 하나로 묶습니다. 예를 들면 유전체를 지나 방열판으로 내려가는 길과
  윗면 대류의 합입니다.
- 각 삼각형은 `sigma`에 세 절점 온도의 평균을 씁니다.
- 외곽, 구멍, 단자 접점은 단열입니다. `terminal_temperatures`로 단자 온도를 고정한 경우만 다릅니다.

반복은 고정점(Picard) 반복입니다. `T`에서 `sigma(T)`로 전기 문제를 풀고, 그 줄 열로 열 문제를 풉니다:
`H(T)`. 가장 큰 `|H(T) - T|`가 `tolerance + 1e-12 max|T|`보다 작으면 멈춥니다. 아니면
`T + relaxation (H(T) - T)`에서 이어 갑니다. 돌려주는 온도는 `H(T)`이고 돌려주는 전기 해는 `sigma(T)`에서의
해입니다. 그래서 줄 열과 나가는 열이 풀이 정밀도로 맞습니다.

부하 전류가 고정이면 반복은 인수 `q`로 줄어듭니다. `q`는 켈빈당 늘어나는 줄 열을 켈빈당 잃는 열로 나눈
값입니다. 단자가 단열인 균일한 띠에서는 정확히 `q = alpha rho0 J² t / h`입니다. `q < 1`이면 반복이
수렴하고, `q >= 1`이면 정상 상태가 없습니다(열 폭주).

## 사용

```python
from sipi import PowerPlane, Sink, Source, edge, rectangle_outline
from sipi.plane_thermal import PlaneThermal

thermal = PlaneThermal(heat_transfer_coefficient=15.0,  # W/(m^2 K)
                       ambient_temperature=298.15,      # K
                       thermal_conductivity=390.0)      # W/(m K), copper
plane = PowerPlane(rectangle_outline(0, 0, 60e-3, 2e-3), 35e-6,
                   sources=[Source("in", edge((0, 0), (0, 2e-3)), 1.0)],
                   sinks=[Sink("out", edge((60e-3, 0), (60e-3, 2e-3)), 3.0)],
                   thermal=thermal)
result = plane.solve()
print(result.temperature.max() - 273.15, "°C hottest")
print(result.drop("out") * 1e3, "mV")
print(result.thermal.iterations, result.thermal.biot_number, result.thermal.spreading_length)
```

| `PlaneThermal` 입력 | 단위 | 기본값 |
| --- | --- | --- |
| `heat_transfer_coefficient` h | W/(m² K), ≥ 0 | 필수 |
| `ambient_temperature` T_a | K | 필수 |
| `thermal_conductivity` k | W/(m K), > 0 | 필수 |
| `temperature_coefficient` α | 1/K | 3.93e-3 (20 °C 풀림 구리, 100 % IACS 값) |
| `reference_temperature` T0 | K | 293.15 (20 °C, `COPPER_CONDUCTIVITY`가 성립하는 온도) |
| `terminal_temperatures` | {단자 이름: K} | 없음 (모든 접점 단열) |
| `initial_temperature` | K | T_a |
| `tolerance` | K, > 0 | 1e-6 |
| `relaxation` | (0, 1] | 1 |
| `iteration_limit` | 횟수 | 100 |

온도는 200–1000 K 안이어야 합니다. 25나 85 같은 값(섭씨)은 거부합니다. `h = 0`이면 단자 온도를 하나 이상
고정해야 합니다.

결과에는 절점 온도 `temperature` (N,) K, `element_conductivity` (T,) S/m, 그리고 `PlaneThermalReport`인
`thermal`이 더해집니다.

| 필드 | 뜻 |
| --- | --- |
| `iterations`, `history` | 풀이 횟수와 매번의 가장 큰 `\|H(T) - T\|` (K) |
| `residual_temperature` | `history`의 마지막 값 (K) |
| `joule_power`, `cooling_power` | 생긴 열 W, h로 나가는 열 W |
| `terminal_heat` | {이름: W}, 온도를 고정한 각 접점으로 나가는 열 |
| `biot_number` | `h t / k` |
| `spreading_length` | `sqrt(k t / h)` m (h = 0이면 inf) |

`result.temperature`는 [전기 이동 지표](electromigration.md)에 그대로 넘길 수 있습니다:
`plane_electromigration(result, parameters, reference, temperature=result.temperature)`.

온도가 200–1000 K를 벗어나거나, 저항률 인수가 0 이하가 되거나, 반복 한도에 이르면
`PlaneThermalConvergenceError`가 `history`, `last_temperature`와 함께 나고 결과는 돌려주지 않습니다.
범위를 벗어났다는 것은 정상 온도가 1000 K보다 높거나 정상 상태가 없다는 뜻입니다. 균일한 띠에서 온도 상승은
`q / (1 - q) (1/alpha + T_a - T0)`이므로 `q`가 약 0.73을 넘으면 이미 1000 K를 넘습니다. `q = 1` 가까이에서는
반복이 `1 / (1 - q)`에 비례해 느려집니다.

## 한계

층 평균 모델은 근사입니다. 맞는 범위는 다음과 같습니다.

- **두께 방향 Biot 수** `h t / k`가 1보다 훨씬 작아야 합니다(예: ≤ 0.1). 구리 평면은 쉽게 만족합니다.
  h = 1000 W/(m² K), t = 35 µm, k = 390 W/(m K)이면 9e-5입니다. 보고에 이 수가 들어 있습니다.
- **면내 확산 길이** `sqrt(k t / h)`는 열이 h로 빠져나가기 전에 구리 안에서 퍼지는 거리이며, 평면과 패턴
  폭에 견주어 봅니다. h는 유전체를 지나는 1차원 열저항을 뜻합니다. 유전체 안의 옆 방향 확산은 무시하므로,
  구리 패턴 폭이 유전체 두께보다 훨씬 클 때 맞습니다. 35 µm 구리, k = 390, h = 15이면 확산 길이는 30 mm입니다.
  그러면 열이 보통 평면 전체로 퍼지므로, 다른 구리와 보드의 배치가 이 단일 평면 모델이 담는 것보다 더
  중요해집니다.

이 조건 밖에서는 결과를 근사로 보세요. 그 밖에 모델에 없는 것: `k(T)`(k는 상수), 복사, 비아와 다른 층을
통한 열, 여러 평면, 과도 가열, 선형이 아닌 저항률 법칙. 평면에는 저장 JSON 문서가 없고 Python만 지원합니다.

## 검증 (`tests/sipi/test_plane_thermal.py`)

기준은 구현 전에 등록했습니다. 2026-12-15, Linux x86_64, Python 3.13, 고정한 엔진으로 측정했습니다. 띠는 폭
2 mm, 두께 35 µm이고 σ0 = 5.8e7 S/m, α = 3.93e-3 /K, T0 = 293.15 K, k = 390 W/(m K), T_a = 298.15 K입니다.
전원이 한쪽 끝, 부하가 다른 끝에 있으므로 `J = I/(w t)`이고, `θ = T − T_a`로 쓰면 열 방정식은
`−k t θ'' + (h − a) θ = c`가 되어 닫힌 꼴 해가 있습니다.

| 경우 | 기준 | 판정 기준 | 측정 |
| --- | --- | --- | --- |
| 띠 60 mm, 3 A, h = 15, 두 접점 T_a (cosh 분포) | 닫힌 꼴 | 가장 고운 메시 절점 T 오차 ≤ 최대 상승의 1e-3, 강하 ≤ 1e-4, 차수 ≥ 1.5 | 2.0e-6, 1.6e-7, 차수 1.85, 1.89 |
| 띠 60 mm, 6 A, h = 0, 두 접점 T_a (cos 분포) | 닫힌 꼴 | 위와 같음 | 5.6e-6, 2.7e-6, 차수 2.07, 1.99 |
| 띠 20 mm, 3 A, 단열, q = 0.1, 0.5 | 균일 `θ = c / (h − a)` | 1e-8 | ≤ 1.6e-12 (T), ≤ 1.7e-12 (강하) |
| 반복 비율, 균일 띠, q = 0.5, 완화 1과 0.5 | `1 − ω (1 − q)` | 1e-6 | ≤ 1.9e-12 |
| 반복 비율, 접점 고정 60 mm 띠, h = 0 | `q1 = a / (h + k t π²/L²)` = 0.4656 | 1 % | ≤ 0.008 % |
| q = 1.2 | 열 폭주 | 오류, 결과 없음 | 오류 발생 |
| α = 0 | `thermal` 없는 풀이, 선형 열 풀이 한 번 | 1e-12 | 충족 |
| `thermal` 없음 | 이 모델을 더하기 전의 배열 | 바이트 동일 | 동일 (기록한 환경에서) |
| 에너지 | 줄 열 = 냉각 + 접점 열, Σ V I = 줄 손실 | 1e-9 | 충족 |
| `plane_electromigration`에 넘긴 온도 | 직접 계산 | 비트 동일 | 동일 |

q = 0.9인 균일한 띠도 등록했습니다. 그 항목은 등록했지만 판정할 수 없습니다. 입력이 허용 범위 밖이고(정상 상승
2335 K, 약 2633 K로 1000 K 한도 위) 평면은 거부됩니다. q = 0.7 항목과 q = 0.9 거부 시험은 결과를 본 뒤 더했으며 등록 판정에
들지 않습니다. 등록한 고장 주입은
두 가지를 빼고 모두 잡혔습니다. 요소 온도로 평균 대신 첫 절점을 쓰는 고장은 띠 경우가 구별하지 못하고,
열 모델 없이 균일한 요소 전도도를 넘기는 고장은 바이트 단위로 같은 결과를 냅니다.

galerkin의 σ(T) 줄 반복(h = 0, 같은 메시)과 비교하면 온도 상승의 1.2e-10까지 맞았습니다. 엔진의 조립을
함께 쓰므로 독립 검증은 아닙니다.
