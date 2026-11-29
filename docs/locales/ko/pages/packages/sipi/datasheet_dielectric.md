# 유전체 모델 고르기: 데이터시트 Dk/Df에서 인과 모델 만들기

[English](../../../../../packages/sipi/datasheet_dielectric.md) · [유전체 모델](dielectrics.md) · [고정 pole fitting](dielectric_fit.md)

재료 데이터시트는 보통 몇 주파수(예: 1 GHz, 10 GHz)의 Dk와 Df만 줍니다. 가장 간단한
입력인 상수 손실 탄젠트(`Layer(..., tan_delta=...)`, 템플릿의 `tan_delta`,
`ConstantDielectric(eps_r, tan_delta)`)는 **인과적이지 않습니다**. Kramers-Kronig 관계에
따르면 에너지를 잃는 재료의 유전율은 주파수가 높아질수록 낮아져야 합니다. 한 주파수나 좁은
대역에서는 차이가 작습니다. 시간 영역에서는 다릅니다. 손실 선로의 응답이 신호가 끝단에 닿기도
전에 나타납니다. Dk 4, Df 0.02인 0.3 m 선로에 20 ps 가우스 에지를 주면, 상수 탄젠트의
선행 면적(임펄스 응답 중 t < 0 부분의 비율)은 2.9e-3입니다. 아래 인과 모델에서는 4.9e-5 이하로,
eye 연구의 경고 기준 1e-4보다 작습니다. 기본값은 바뀌지 않습니다. `tan_delta`는 그대로 상수
손실 탄젠트입니다. 이 문서는 대신 무엇을 쓰면 되는지 안내합니다.

## 어떤 모델을 쓸까

| 아는 것 | 권장 모델 |
|---|---|
| 한 주파수의 Dk와 Df | `causal_replacement(ConstantDielectric(dk, df), f)`: `f`에서 같은 Dk·Df를 갖는 `WidebandDielectric` |
| 두 주파수 이상의 Dk와 Df(데이터시트) | `fit_datasheet_dielectric(f, dk, df)`: 그 점들을 지나는 인과 Debye 모델 |
| 촘촘한 측정 유전율 | 고정 pole [`fit_debye`](dielectric_fit.md)(인과), 또는 주파수 영역 전용 `TabulatedDielectric`(인과 아님) |
| 손실 없는 유전체 | `ConstantDielectric(eps_r)`: 손실 0이면 인과 |
| 한 주파수의 주파수 영역 결과만 | 그 경우에는 상수 `tan_delta`로 충분 |

```python
import numpy as np
from sipi import microstrip
from sipi.datasheet_dielectric import causal_replacement, fit_datasheet_dielectric
from sipi.dielectric import ConstantDielectric, dispersive_line

# Datasheet: Dk 4.4 / Df 0.016 at 1 GHz, Dk 4.2 / Df 0.018 at 10 GHz.
fit = fit_datasheet_dielectric([1e9, 1e10], [4.4, 4.2], [.016, .018])
assert fit.accepted                      # both points within 1 % (here 0.4 %)
material = fit.model                     # a DebyeDielectric: passive and causal

# Only one point known: the causal model with the same values at 1 GHz.
single = causal_replacement(ConstantDielectric(4.4, .016), 1e9)

section = microstrip(width=.5e-3, substrate_height=1e-3, eps_r=4.4)
sweep = dispersive_line(section, [1e8, 1e9, 1e10], materials={'substrate': material})
```

피팅된 모델은 일반 `DebyeDielectric`입니다. 그래서 `dielectric_to_dict`로
`sipi.dielectric/1`의 `debye` 종류로 저장되고, 재료를 받는 모든 곳에서 쓸 수 있습니다:
[`dispersive_line`](dielectrics.md), [전송선 문서](line_model.md)와 연구. 시간 영역 Debye
ladder 엔진은 pole을 1~4개(결합·다신호 선로는 pole 행렬 1~4개)만 받는데, 기본 구현은 36개입니다. 그
엔진에는 `max_poles`와 `band_hz`를 주세요([시간 영역 사용](#시간-영역-사용-pole-줄이기) 참고).

## SIPI의 모델

| 모델 | 인과성 | 필요한 입력 |
|---|---|---|
| `ConstantDielectric(eps_r, tan_delta)` | `tan_delta = 0`일 때만 | 임의 한 주파수의 Dk, Df |
| `WidebandDielectric(eps_ref, tan_delta_ref, reference_hz, low_hz, high_hz)` | 예(유한 대역 Djordjevic-Sarkar 법칙) | 한 주파수의 Dk, Df |
| `DebyeDielectric(eps_inf, strengths, relaxation_hz)` | 예 | pole과 strength |
| `TabulatedDielectric(frequency, eps_r, tan_delta)` | 아니오(표본 보간) | 표 |
| `fit_debye` | 예(Debye 결과) | 촘촘한 표본과 고정 pole |
| `fit_datasheet_dielectric` | 예(Debye 결과) | 1~32개 주파수의 Dk, Df |
| `causal_replacement` | 예(`WidebandDielectric`) | `ConstantDielectric`과 주파수 |
| `PrincipalAxisDielectric`, `TensorDebyeDielectric`, `fit_tensor_debye` | 구성 스칼라 모델을 따름 | 이방성 자료. [주축 유전체](principal_dielectrics.md) 참고 |

## 데이터시트 피팅 방법

모델은 `low_hz`(기본 1 kHz), 데이터시트 주파수들, `high_hz`(기본 1 THz)로 나뉜 각 구간에서
로그 주파수에 대해 일정한 relaxation spectrum입니다. 구간 [a, b]의 수준이 s이면
s·log((b + jf)/(a + jf))를 더하며, 이는 `WidebandDielectric`의 유한 대역 법칙입니다. 점이
하나면 전체 대역이 한 구간입니다. 각 구간은 로그 중점에 놓인 `poles_per_decade`(기본 4)개의
Debye pole로 구현하고, 가중치는 ln f 폭입니다. decade당 4개면 10 kHz~100 GHz에서 해석적
대역 법칙과의 상대 차이가 최대 1.4e-5입니다. 미지수는 eps_inf − 1과 구간 수준이고 모두 0
이상이므로 모델은 구조상 수동적이며 Kramers-Kronig 관계를 만족합니다. 피팅된 손실로 계산한
수치 Kramers-Kronig 적분은 실수부를 1.2e-7까지 재현합니다.

피팅은 각 점의 Dk와 Df 상대 오차 제곱합을 최소화합니다(비음수 최소제곱). 점이 N ≥ 2개면 값
2N개에 미지수 N + 2개입니다. 두 점은 인과 모델로 맞출 수 있으면 정확히 맞추고, 점이 더 많으면
최소제곱으로 맞춥니다. 어떤 수동 인과 relaxation도 만들 수 없는 점(예: 손실이 있는데 Dk가
주파수에 따라 오르거나, Df가 허용하는 것보다 Dk가 훨씬 많이 떨어지는 경우)에는 가장 가까운
인과 모델을 `accepted` False로 돌려줍니다. 오차는 `dk_error`, `df_error`(모델/데이터시트 − 1)에
남고, 수락 기준은 `max_error`(기본 0.01)입니다. 전형적인 데이터시트 쌍(1 GHz 4.4/0.016,
10 GHz 4.2/0.018)은 0.4 % 안에서 맞습니다.

`low_hz`와 `high_hz`는 rolloff이지 유효 범위가 아닙니다. 데이터시트 주파수 밖에서 모델은
측정이 아니라 인과성이 요구하는 방식으로 외삽합니다. 저주파 relaxation은 시간 영역에서 느린
꼬리를 만듭니다. 위 시간 영역 예에서 한 점 대체 모델의 선행 면적은 100 ns 창에서 4.9e-5,
400 ns에서 2.6e-6입니다(꼬리가 창을 돌아 감김). 상수 탄젠트는 창 길이와 상관없이 2.9e-3입니다.

## 시간 영역 사용: pole 줄이기

`fit_datasheet_dielectric(..., max_poles=K, band_hz=(f_low, f_high))`(K는 1~4)는 Debye ladder
엔진용으로 모델을 pole K개 이하의 모델로 바꿉니다. pole 1개, 2개, …를 차례로 시도하면서 pole
주파수를 최적화하고 strength를 구합니다. 최소화하는 것은 두 오차 중 큰 쪽입니다:
`band_hz`에서 전체 모델과의 Dk/Df 상대 차이, 그리고 데이터시트 점의 상대 오차. 둘 다
`max_error` 안에 드는 첫 개수를 씁니다. `full_model`에 전체 모델이, `reduction_error`에 그
차이가 남습니다. `band_hz` 밖에서는 축소 모델을 맞추지 않으므로, `band_hz`가 신호 스펙트럼을
덮도록 고르세요. 이 인자를 주지 않으면 아무것도 바뀌지 않습니다.

위 데이터시트 쌍(1 GHz 4.4/0.016, 10 GHz 4.2/0.018)을 Linux 코어 하나에서 측정했습니다.
`poles_per_decade`별 전체 모델:

| poles_per_decade | Pole 수 | 점 오차 | 해석 대역 법칙과의 차이, 10 kHz–100 GHz | 피팅 시간 | 스펙트럼(FFT) 선로 응답, 40,000점 |
|---|---|---|---|---|---|
| 2 | 18 | 0.35 % | 2.5e-4 | 1.0 ms | 23 ms, 2 MiB |
| 4 (기본) | 36 | 0.39 % | 1.4e-5 | 0.9 ms | 29 ms, 2 MiB |
| 8 | 72 | 0.40 % | 3.6e-6 | 1.2 ms | 41 ms, 2 MiB |

`band_hz=(1e8, 5e10)`의 축소 모델입니다. Debye ladder 엔진은 0.1 m, 50 Ω 선로를 셀 128개,
시간 표본 4000개(4 ns, 30 ps 램프)로 실행했습니다. 계단 응답 차이는 0.3 m 선로에서 전체
모델 대비입니다:

| Pole 수 | 0.1–50 GHz 최대 Dk/Df 차이 | 점 오차 | 계단 응답 차이 | 축소 시간 | ladder 엔진 시간, 최대 메모리 |
|---|---|---|---|---|---|
| 1 | 30 % | 13 % | 4.8e-2 | 0.03 s | 0.79 s, 75 MiB |
| 2 | 7.5 % | 4.8 % | 1.0e-2 | 0.14 s | 0.90 s, 117 MiB |
| 3 | 0.97 % | 0.97 % | 1.3e-3 | 0.34 s | 1.32 s, 159 MiB |
| 4 | 0.92 % | 0.92 % | 9.5e-4 | 0.55 s | 2.16 s, 202 MiB |

`max_error=0.01`이면 이 대역에서 pole 세 개를 씁니다. 엔진의 시간과 메모리는 pole 수에 따라
늘고(여기서는 pole당 약 40 MiB), 36-pole 전체 모델은 엔진이 거부합니다. 스펙트럼(FFT) 방식의
시간 영역 계산은 주파수 격자에서 유전율만 계산하므로 전체 모델을 적은 비용으로 그대로 쓸 수
있습니다. 대역이 넓을수록 pole이 더 필요합니다. 10 MHz–100 GHz는 pole 네 개로 1.5 %였습니다.

## 바뀌지 않는 것

`Layer(..., tan_delta=...)`, 템플릿의 `tan_delta` 인자, 저장 문서와 모든 기록값은 상수 손실
탄젠트를 유지합니다. 그 기본값을 바꾸면 결과가 바뀌므로 별도의 결정입니다. DC 전도도, 자기
분산, 측정 재료 검증은 포함하지 않습니다. 중요한 주파수에서 재료 자체의 자료로 Dk/Df를
확인하세요.
