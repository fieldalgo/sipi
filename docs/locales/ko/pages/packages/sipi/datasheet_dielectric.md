# 유전체 모델 고르기: 데이터시트 Dk/Df에서 인과 모델 만들기

[English](../../../../../packages/sipi/datasheet_dielectric.md) · [유전체 모델](dielectrics.md) · [고정 pole fitting](dielectric_fit.md)

재료 데이터시트는 보통 몇 주파수(예: 1 GHz, 10 GHz)의 Dk와 Df만 줍니다. 가장 간단한
입력인 상수 손실 탄젠트(`Layer(..., tan_delta=...)`, 템플릿의 `tan_delta`,
`ConstantDielectric(eps_r, tan_delta)`)에 0이 아닌 손실을 주면 **인과적인 광대역 재료 모델이
되지 않습니다**. Kramers–Kronig 관계는 주파수에 따른 유전율의 실수부와 허수부를 연결합니다.
여기서 쓰는 수동 Debye 완화 모델의 실수 유전율은 주파수가 높아질수록 낮아지지만, 인과성이
모든 손실 재료에 같은 단조 감소를 요구하는 것은 아닙니다. 상수 모델로 한 주파수의 값을
맞출 수는 있어도, 이를 넓은 대역에 적용하면 신호가 선로 끝에 도달하기 전의 응답이 생길 수
있습니다. Dk 4, Df 0.02인 0.3 m 선로에 20 ps 가우스 에지를 주면, 상수 탄젠트의
선행 면적(임펄스 응답 중 t < 0 부분의 비율)은 2.9e-3입니다. 아래 인과 모델에서는 4.9e-5 이하로,
eye 연구의 경고 기준 1e-4보다 작습니다. 기본값은 바뀌지 않습니다. `tan_delta`는 그대로 상수
손실 탄젠트입니다. 이 문서는 대신 무엇을 쓰면 되는지 안내합니다.

## 어떤 모델을 쓸까

| 아는 것 | 권장 모델 |
|---|---|
| 한 주파수의 Dk와 Df | `causal_replacement(ConstantDielectric(dk, df), f)`: `f`에서 같은 Dk·Df를 갖는 `WidebandDielectric` |
| 두 주파수 이상의 Dk와 Df(데이터시트) | `fit_datasheet_dielectric(f, dk, df)`: 그 점들에 피팅한 인과 Debye 모델. `accepted`와 오차 확인 |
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

## 기본값을 바꾸지 않는 이유

이 절은 결정 자료입니다. 손실이 있는 상수 손실 탄젠트를 기본적으로 인과 모델로 바꾸면 무엇이
바뀌는지 정리합니다.

### 손실 있는 상수 탄젠트를 쓰는 곳

- 라이브러리 기본값: 없음. 모든 `tan_delta` 기본값(템플릿, `Layer`, `ConstantDielectric`)이
  0이며, 손실이 없으므로 이미 인과적입니다.
- 예제: `examples/sipi` 스크립트 16개 중 4개(`coated_trace`, `pcb_lines`, `polygon_mask`,
  `volume_line`), 모두 tan δ 0.02.
- 문서 예제: 영어 문서 110쪽(한국어 문서도 같음). 대부분 0.02, 일부 0.003, 그 밖에 0.01–0.03.
- workbench 입력 기본값: 균일 유전체와 코팅은 tan δ 0, 층 유전체 아래·위는 0.01과 0.02, gap은
  0.01. 프리셋 하나가 0.02를 넣습니다. 저장 예제는 0.01과 0.02를 씁니다.
- 시험: 시험 모듈 519개 중 105개, 기준 데이터 JSON 8개.

### 결과가 얼마나 바뀌는가

기준 주파수를 1 GHz 또는 10 GHz로 둔 `causal_replacement`와 상수 탄젠트를 비교했습니다. 유전체만
보며(R = 0), 선로 길이는 0.1 m입니다. S21은 정합 선로 전달 exp(−γl)이고, 선행 면적은 20 ps
에지로 계산했습니다. 마이크로스트립의 C는 기판의 복소 유전율 값마다 전계 풀이 하나로 정해집니다.
풀이 12개로 만든 ε의 3차 피팅은 검증용으로 따로 둔 풀이를 1.7e-7까지 재현했습니다. 값은
1 / 10 / 20 GHz 순입니다.

| 선로(상수 탄젠트 값) | 기준 | Z0 | εeff | α (dB/m) | S21 위상 (°) | 군지연 (ps) | 선행 면적 |
|---|---|---|---|---|---|---|---|
| 마이크로스트립 w 0.5 mm, h 1 mm, εr 4, tan δ 0.02 (Z0 99.05 Ω, εeff 2.815, α 2.60/26.0/52.0, 지연 559.6 ps, 선행 2.6e-3) | 1 GHz | 0 / +1.27 / +1.67 % | 0 / −2.50 / −3.25 % | 0 / +0.72 / +0.47 % | 0 / +25.3 / +66.0 | −3.0 / −10.1 / −12.2 | 1.2e-5 |
| | 10 GHz | −1.23 / 0 / +0.38 % | +2.51 / 0 / −0.76 % | −0.69 / 0 / −0.26 % | −2.5 / 0 / +15.3 | +4.0 / −3.1 / −5.2 | 1.1e-5 |
| 스트립라인 w 0.5 mm, b 1 mm, εr 4, tan δ 0.02 (Z0 50.0 Ω, εeff 4.00, α 3.64/36.4/72.8, 지연 667.2 ps, 선행 3.1e-3) | 1 GHz | 0 / +1.50 / +1.96 % | 0 / −2.93 / −3.82 % | 0 / +0.92 / +0.73 % | 0 / +35.5 / +92.5 | −4.2 / −14.2 / −17.2 | 1.6e-5 |
| | 10 GHz | −1.44 / 0 / +0.45 % | +2.95 / 0 / −0.89 % | −0.88 / 0 / −0.20 % | −3.5 / 0 / +21.4 | +5.6 / −4.3 / −7.3 | 1.6e-5 |
| 위 마이크로스트립, tan δ 0.003 (α 0.39/3.90/7.80, 선행 4.0e-4) | 1 GHz | 0 / +0.19 / +0.25 % | 0 / −0.38 / −0.49 % | 0 / −0.38 / −0.96 % | 0 / +3.8 / +9.8 | −0.46 / −1.5 / −1.8 | 1.8e-6 |
| | 10 GHz | −0.19 / 0 / +0.06 % | +0.38 / 0 / −0.11 % | +0.38 / 0 / −0.58 % | −0.38 / 0 / +2.3 | +0.60 / −0.46 / −0.78 | 1.8e-6 |

기준 주파수에서는 결과가 같습니다. 그 밖에서 εeff는 대략 (2/π)·tan δ·ln(f/f_ref)만큼 바뀌고,
Z0와 위상이 그에 따라 바뀝니다. 상수 탄젠트의 군지연은 주파수와 무관하지만, 인과 모델의 군지연은
주파수가 높을수록 줄어듭니다. 손실 변화는 1 % 미만입니다. 시간 영역 선행 면적은 100분의 1 정도로
줄어듭니다.

### 기본값을 바꾸면 깨지는 것과 비용

- 저장 형식: `sipi.cross-section`의 층·영역, 템플릿 문서, workbench 프로젝트의 `tan_delta`는
  상수 탄젠트를 뜻합니다. 인과 기본값에는 재료마다 기준 주파수(와 대역)가 필요합니다. 그래서
  cross-section, template-section, 선로 문서와 workbench 프로젝트의 새 버전이 필요하고, 옛
  파일은 옛 결과를 그대로 내야 합니다.
- 기록값: 손실 있는 `tan_delta`를 쓰는 시험 모듈 105개와 기준 파일 8개는 기준 주파수가 아닌
  모든 주파수에서 값이 바뀝니다. 상수 탄젠트로 만든 독립 교차검사에도 인과 대응이 필요합니다.
- 계산: 상수 탄젠트는 모든 주파수에 복소 전계 풀이 하나면 되지만, 주파수 의존 재료는 주파수마다
  풀이 하나가 필요합니다. 기본 메시 마이크로스트립에서 해석 한 번은 0.53 s이고, 분산 추출은
  주파수 1/10/100개에 0.55/0.79/3.97 s입니다.

### 선택지

| 선택지 | 바뀌는 것 | 비용 | 결과가 바뀌는 범위 |
|---|---|---|---|
| 권장만 유지(현재) | 이 문서 | 없음 | 없음 |
| 새 예제만 인과 | 새 문서·예제가 `fit_datasheet_dielectric`나 `causal_replacement`를 씀. 기존 예제는 그대로 | 낮음, 문서마다 | 새 예제만 |
| 새 버전과 함께 기본 전환 | 기준 주파수가 있는 손실 `tan_delta`를 새 문서 버전에서 인과로. 옛 버전은 그대로 | 큼: 스키마, workbench 입력·프로젝트, 시험 모듈 105개 검토, 기록값, 주파수마다 풀이 | 새 버전에서 기준 주파수 밖의 모든 손실 결과 |

## 바뀌지 않는 것

`Layer(..., tan_delta=...)`, 템플릿의 `tan_delta` 인자, 저장 문서와 모든 기록값은 상수 손실
탄젠트를 유지합니다. 그 기본값을 바꾸면 결과가 바뀌므로 별도의 결정입니다. DC 전도도, 자기
분산, 측정 재료 검증은 포함하지 않습니다. 중요한 주파수에서 재료 자체의 자료로 Dk/Df를
확인하세요.
