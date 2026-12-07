# 전기 이동 지표(Black 식, 상대값)

[English](../../../../../packages/sipi/electromigration.md) · [전원면](overview.md#전원면-dc-전압강하ir-drop)

`electromigration_indicator`는 [`PowerPlane`](overview.md#전원면-dc-전압강하ir-drop) DC 결과와 온도로
Black 식을 요소마다 **기준 상태에 대한 비**로 내고 가장 나쁜 요소를 알려 줍니다. 전류 밀집 지점을 찾거나 설계를
비교하는 지표이며 **수명이 아닙니다**.

```python
from sipi import electromigration_indicator

r = plane.solve()
em = electromigration_indicator(r, temperature=358.15, current_exponent=2.0, activation_energy=0.7,
                                reference_current_density=1e9, reference_temperature=373.15)
em.worst          # {"element", "centroid", "relative_lifetime", "current_density", "temperature"}
em.relative_lifetime, em.relative_stress
```

## 정의

Black의 경험식은 중앙 고장 시간 MTTF = A |J|^(−n) exp(E_a/(k_B T))입니다. 앞 계수 A는 실제로 알 수 없고 비에서
소거되므로 받지 않습니다. 요소마다:

R_e = MTTF_e / MTTF_ref = (|J_e| / J_ref)^(−n) · exp((E_a/k_B)(1/T_e − 1/T_ref))

- R < 1은 사용자가 고른 기준 상태(J_ref, T_ref)보다 중앙 수명이 짧다는 뜻이며, 기준 상태에서 R = 1입니다.
- 전류가 없는 요소는 R = +inf이고 가장 나쁜 요소가 되지 않습니다.
- `relative_stress` = 1/R.
- k_B = `scipy.constants.k / scipy.constants.e` = 8.617333262145179e-05 eV/K(`BOLTZMANN_EV_PER_K`; 두 SI 상수 모두
  정확값).

| 입력 | 뜻 |
| --- | --- |
| result | `IRDropResult`; 그 `current_density` (T, 2) A/m²를 씀 |
| `temperature` | K: 스칼라, 요소마다 (T,), 또는 절점마다 (N,). 요소는 세 절점의 평균을 받음 |
| `current_exponent` | n, (0, 10] |
| `activation_energy` | E_a(eV), [0, 5] |
| `reference_current_density`, `reference_temperature` | J_ref > 0 A/m², T_ref > 0 K |

재료 값(n, E_a)과 기준 상태에는 기본값이 없습니다. `relative_lifetime(J, T, ...)`는 배열에 같은 비를 줍니다:
J (T, 2) 또는 (T,); T는 스칼라나 (T,), 또는 `triangles=`와 함께 절점값.

거절(입력 이름을 밝힌 `ValueError`):
- 0 K 이하이거나 유한하지 않은 온도;
- 범위 밖의 n이나 E_a;
- 0 이하의 기준값;
- 유한하지 않은 전류 밀도;
- 요소나 절점과 맞지 않는 모양.

JAX·PyTorch 값은 `TypeError`.

## 검증 (`tests/sipi/test_electromigration.py`)

코드 전 2026-12-07에 등록한 관문(openphysics-lab `notes/electromigration-c16-2026-12-07`).

| 관문 | 사례 | 기준 | 측정 | |
| --- | --- | --- | --- | --- |
| E1 | 균일 띠 20 × 2 mm, 35 µm, 1 A: 요소 J = I/(w t); R 대 닫힌 꼴, T 균일 350 K와 절점 T = 330 + 40 x/L K(요소 T = 절점 평균 = 무게중심 값) | ≤ 1e-12 | J·R 반올림까지 정확 | 통과 |
| E2 | 기준에서 R = 1; J·J_ref를 1e±6 함께 배율; J → sJ면 R s^n; E_a = 0 | 정확; ≤ 1e-15; ≤ 1e-14; 정확 | 적힌 대로 | 통과 |
| E3 | 시드 고정 1000 요소: R은 \|J\|와 T에 감소; 최악 = argmax(n ln\|J\| − E_a/(k_B T)) | 적힌 대로 | 적힌 대로 | 통과 |
| E4 | 반지름 r 절연 구멍이 있는 80r × 20r 판, 메시 h + 0.2 d, h = r/4, r/8, r/16: 최악 요소가 전류에 수직인 점에서 2h 안; 최대 \|J\|/J_∞ 대 2(원기둥 주위 퍼텐셜 흐름) | 모든 단계 위치; r/16에서 ≤ 5 % | 모든 단계; 2.0240 | 통과 |
| E4 | 세 단계에서 최대 비가 엄격히 증가 | 예측 1.84 < 1.92 < 1.97 | 1.9955, 2.0562, 2.0240 | **실패** |
| E5 | 거절 | 적힌 대로 | 적힌 대로 | 통과 |

실패한 부분은 시험이 아니라 여기에 기록합니다. 결과 뒤 진단(관문 아님):
- 최대 비는 h = r/8에서 2를 넘었다가 유한 폭 값 2.008 쪽으로 내려갑니다(h = r/32: 2.0172).
- 최악 요소는 구멍 가장자리에서 r의 0.6–3.5 % 떨어져 있어 예측이 가정한 h/3보다 훨씬 가깝습니다.

## 한계

- **수명이 아닙니다.** Black 식은 정상 단방향 DC의 경험식입니다. 설계 비교와 지점 찾기에만 쓰세요.
- 모델에 없는 것: 교류·펄스 전류, Blech 길이, 열 이동, 응력 이동, 비아 형상 계수, 비아 안 전류.
- J와 T는 주어진 값이며 연성하지 않습니다(판의 구리는 온도 의존이 아님).
- 재진입 모서리에서는 메시를 세분할수록 요소 전류 밀도가 한없이 커집니다. 그곳의 최악 값은 메시에 따라 달라지지만
  위치는 모서리에 남습니다. 매끄러운 가장자리에서는 최댓값이 수렴합니다(E4).
