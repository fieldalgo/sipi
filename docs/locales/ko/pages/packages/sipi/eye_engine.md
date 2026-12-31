# 아이 해석 시간 영역 엔진 (실험)

[English](../../../../../packages/sipi/eye_engine.md) · [이 엔진 위의 TDR/TDT](tdr.md)

`sipi.eye_engine`은 표본 네트워크를 균일 시간 격자의 펄스 응답으로 바꾸며,
아이 해석의 첫 단계입니다. Python API는 **실험 단계**이며 `sipi` 이름공간에서
내보내지 않습니다. 계산을 저장하고 실행할 때는 지원되는
[`sipi.eye/1` 저장 문서](eye_document.md)를 사용하세요.
[16편](tutorials/16-saved-eye-documents.md)에는 내려받을 입력과 실제 결과 그림이
있습니다. [비트·통계 아이, 등화, 지터](eye_diagram.md)는 이 펄스 응답을 사용합니다.
이 엔진은 입력 네트워크를 보정하지 않고 인과성·수동성 진단 결과를 보고합니다.

## 종단 전달 함수

`terminated_transfer(network, drive=..., observe=..., terminations=...)`는
단일 종단 `LineNetwork`(도체 N개에 포트 2N개)를 받아 **모든** 단자를 각자의
유한 수동 임피던스[ohm]로 종단합니다(기본값: 포트 기준 임피던스). 그 임피던스는
해당 포트 테브난 소스의 직렬 임피던스이기도 합니다. `drive`는 실수 기전력
가중치, `observe`는 단자 전압의 실수 가중치이며 포트 이름으로 지정합니다.
빠진 포트의 가중치는 0입니다. 결과 `transfer[f]`는 기전력 1 V당 관측 전압(V/V)입니다.

| 신호 | `drive` | `observe` |
|---|---|---|
| 차동 통과 | `{near:p: 0.5, near:n: -0.5}` | `{far:p: 1, far:n: -1}` |
| 차동→공통 | `{near:p: 0.5, near:n: -0.5}` | `{far:p: 0.5, far:n: 0.5}` |
| 근단 누화(NEXT) | `{near:p: 1}` | `{near:n: 1}` |
| 원단 누화(FEXT) | `{near:p: 1}` | `{far:n: 1}` |

단자 회로는 기존 `terminate_network`(조건수 한도 1e12, 잔차 한도 1e-10)로 직접
풀기 때문에 모드 변환과 혼합 모드 기준과 다른 종단이 모두 반영됩니다. Sdd21만으로
차동 답을 얻으려면 모든 선을 모드 기준(50 ohm 포트이면 차동 100 ohm, 공통
25 ohm)으로 종단해야 합니다. 그때는 모드 변환이 있어도 `transfer = Sdd21/2`이고,
비대칭 종단에서는 그렇지 않습니다. `load_network(data)`는 저장된
`sipi.circuit/1` 네트워크 객체 하나(RLGC·Touchstone·집중 소자·선로 추출 등
회로 문서의 kind)를 읽어 `LineNetwork`를 돌려줍니다. 선로 추출 객체는 읽을 때
메시하고 전계를 풉니다. 옛 이름 `network_input`도 동작하지만 `DeprecationWarning`을
내며, 지금부터 두 번째로 나오는 출시에서 지웁니다.

## 시간 격자, 재표본, 대역 제한

`TimeGrid(unit_interval, samples_per_ui, window_ui, pre_ui=4)`의 표본 수는
`count = window_ui*samples_per_ui`, 간격은 `dt = unit_interval/samples_per_ui`
[s], 주기는 `window_ui*unit_interval`입니다. `time`은
`-pre_ui*unit_interval`에서 시작하므로 일찍 도착한 에너지가 끝으로 감기지 않고
보입니다. `frequency`는 실수 FFT 격자[Hz], `nyquist`는 그 최고 주파수
`samples_per_ui/(2*unit_interval)`입니다.
`TimeGrid.from_bit_rate(bit_rate, samples_per_ui, window_ui)`는
`unit_interval = 1/bit_rate`(UI당 1비트)로 정합니다.

`resample_transfer(frequency, transfer, grid, dc=..., band_taper=0.1)`는

1. 최대 크기의 1e-6을 넘는 표본에 선형 위상(지연)을 맞추고 제거합니다. 이웃
   표본 사이 남은 위상이 반 바퀴보다 작아야 위상을 펼칠 수 있습니다.
2. `dc='given'`은 0 Hz 표본이 있어야 하며 그 실수부를 씁니다(허수부가 0이
   아니면 버리고 메모에 남깁니다). `dc='extrapolate'`는 0 Hz가 없는 데이터가
   필요합니다. 실수 임펄스의 실수부는 짝함수이므로 지연을 제거한 처음 두 표본의
   실수부를 a + b f^2로 맞추고 DC = a = (f1^2 x0 - f0^2 x1)/(f1^2 - f0^2)로 둡니다.
   값은 메모에 남깁니다. 표본 2·3으로 구한 DC가 `DC_SPREAD_NOTE = 1e-3`보다 멀면
   외삽을 믿을 수 없으니 0 Hz 표본을 주라는 메모를 남기고, 크기가
   max(1, max |H|)를 넘는 DC는 잘라 메모에 남깁니다.
3. 실수부·허수부를 선형 보간하고, 데이터 대역 위쪽 `band_taper` 비율에 raised-cosine
   창을 곱하고, 데이터 대역 위는 0으로 두고 지연을 되돌립니다. 대역 밖 데이터를
   만들어 내지 않으며, 격자 Nyquist 주파수가 데이터보다 높거나 낮을 때와 창이
   1/(데이터 간격)보다 짧아 느린 꼬리가 감길 수 있을 때 메모가 알려 줍니다.

결과에는 `transfer`, `fitted_delay`[s], `data_band`·`nyquist`[Hz], `dc_value`,
`dc_method`, `notes`가 있습니다.

DC 규칙은 0 Hz 닫힌 답(50 ohm 안의 30–100 ohm, 0.5–2.5 ns 손실·무손실 선로, 1 nH
직렬 인덕터, 1 pF 병렬 커패시터, 결합 쌍)과 10 MHz부터 10 MHz 간격 데이터로
골랐습니다. 이전 규칙은 |H|를 선형으로 늘리고 첫 실수부의 부호를 붙였습니다. 단조로운
S21에는 맞지만 반사가 0 근처를 지날 때 잘못 꺾여, 손실 선로 S11에서 DC 오차가
-2.5e-3~-1.7e-2, S21에서 최대 1.5e-3이었습니다. 실수부 짝함수 맞춤은 S11 1.3e-6~7.3e-5,
S21 1.2e-7~1.6e-5, 직렬 L·병렬 C 3e-13·2e-11이었습니다. 복소 선형 외삽(-8e-4~-7.7e-3)과
scikit-rf의 크기·위상 규칙(무손실 S11의 1.5e-10을 빼면 이전 규칙과 비슷)은 더
나빴습니다. 첫 표본의 잡음은 선형 규칙의 2.24배 대신 1.37배로 DC에 들어갑니다. 데이터가
반사 물결 주기의 상당 부분에서 시작하면(0.1 GHz부터 0.1 GHz 간격인 1 ns, 60 ohm 선로)
어느 두 표본 규칙도 DC를 복원하지 못해 모든 규칙의 오차가 1e-3~4e-2였습니다(이 규칙은
S11에서 3.0e-2). 그때 표본 2·3의 DC는 0.133 떨어지고 메모가 0 Hz 표본을 요구합니다.
데이터가 물결을 분해하는 동안 그 차이는 실제 오차의 약 8배였습니다. 훨씬 거친 데이터에서는
에일리어싱으로 차이가 작게 나올 수 있으니 0 Hz 데이터가 믿을 만한 입력입니다. 이 맞춤은
0 Hz에서 Re H가 매끄럽다(짝함수)고 가정합니다. DC까지 sqrt(f)로 자라는 저항은 그렇지 않아,
R = R0 + Rs sqrt(f)인 닫힌 답 선로에서 이전 규칙과 이 규칙 모두 DC를 1e-3~5e-2 놓쳤고(이 규칙이
약 1.4배 더), 대부분 신뢰 불가 메모가 나왔습니다. 이런 채널에는 0 Hz 표본을 주십시오.

외삽한 데이터가 기호율의 `EXTRAPOLATED_BAND_WARNING = 0.02`(f0 * 단위 간격)를
넘는 f0에서 시작하면, [0, f0]가 측정이 아니라 외삽이며 대역 통과 자료는 기저대역
채널을 나타내지 못한다는 메모를 남기고 `sipi.eye/1`은 같은 내용을 경고로 냅니다.
값은 바뀌지 않습니다. 무작위 기호열은 전력의 약 2 f0 T가 f0 아래에 있습니다.
선형 DC 외삽은 부정합 손실 선로(100 ohm 양단, R 20 ohm/m, 0.15 m, 30 ps 상승)의
펄스를 f0 T = 0.0125에서 최댓값의 6.9e-4, 0.02에서 1.4e-3, 0.03에서 6.5e-3,
0.05에서 2.7e-2만큼 바꿨고, 정합 선로는 3e-7 아래였습니다. 임계값은 이 급증
앞이면서 `sipi.eye/1` 문서에 적은 전계 풀이(16 Gb/s에서 0.2 GHz 데이터, 0.0125)
위에 있습니다. 10 Gb/s에서 1 GHz부터인 데이터(0.1)와 아래 도파관 예(1.5)는
알립니다.

`gaussian_limit(frequency, t20_80, delay=None)`은 DC 이득 1인 가우스 필터로,
계단 응답의 20-80 % 상승 시간이 `t20_80`[s]입니다:
`sigma = t20_80/1.6832`. 기본 지연 `5*sigma`에서는 임펄스의
`Phi(-5) = 2.9e-7`만 자기 지연보다 앞서므로 실질적으로 인과적이지만 정확히
인과적이지는 않습니다.

## 펄스 응답

`pulse_response(grid, spectrum)`은 1 UI 사각 기전력에 대한 연속 응답의
표본입니다. 사각파 스펙트럼 `T*sinc(f*T)*exp(-j*pi*f*T)`를 해석적으로 곱하므로,
곱이 격자 Nyquist 아래로 대역 제한되고 응답이 창 안에 들어가면 표본이
정확합니다. `impulse_response(grid, spectrum)`은 이산 원형 임펄스 가중치이며
합이 DC 전달값입니다. `count`가 짝수이면 실수 역변환이 Nyquist 칸의 허수부를
버리므로, 그 칸이 무시할 만하도록 대역 제한하십시오.

```python
import numpy as np
from sipi import rlgc_network
from sipi.eye_engine import (TimeGrid, terminated_transfer, resample_transfer,
                             gaussian_limit, pulse_response, causality_report,
                             impulse_response)

grid = TimeGrid(unit_interval=100e-12, samples_per_ui=16, window_ui=64)
data_f = np.arange(1, 5001)*20e6           # 20 MHz .. 100 GHz, no DC sample
line = rlgc_network(data_f, R=[[5.]], L=[[250e-9]], G=[[1e-3]], C=[[100e-12]],
                    length=0.1, z_ref=50.)
h = terminated_transfer(line, drive={'near:1': 1.}, observe={'far:1': 1.},
                        terminations={'near:1': 40., 'far:1': 60.})
resampled = resample_transfer(h.frequency, h.transfer, grid, dc='extrapolate')
spectrum = resampled.transfer*gaussian_limit(grid.frequency, 30e-12).spectrum
pulse = pulse_response(grid, spectrum)      # V per V, on pulse.time [s]
report = causality_report(impulse_response(grid, spectrum))
assert report.warnings == ()
```

## 진단

`network_diagnostics(network)`는 주파수마다 S의 최대 특이값(`sigma_max`; 수동
전력파 네트워크는 `sigma_max <= 1`)과 `max |S - S^T|`(실수 기준 임피던스의 상반
네트워크에서 0)를 보고합니다. `passive(tolerance=1e-9)`는 가장 큰 `sigma_max`를
`1+tolerance`와 비교합니다. `passivity_max_sigma`·`reciprocity_max`는 최댓값이고,
`warnings`는 수동이 아닌 표본 네트워크를 보고합니다. `mode_conversion(network)`은
4포트 쌍의 혼합 모드 기준 Scd21·Sdc21(`max_abs_scd21`, `max_abs_sdc21`)을 주며,
다른 종단에서의 실제 변환은 `terminated_transfer`로 구합니다.

`causality_report(response)`는 t < 0의 에너지·면적 비율과 창 마지막 1/16의
에너지 비율을 주고 다음 경고를 냅니다.

- precursor 면적 비율이 `PRECURSOR_AREA_WARNING = 1e-4`를 넘으면 비인과 모델을
  경고합니다. 일정 정전 용량에서 주파수와 무관한 손실 탄젠트, 내부 인덕턴스를
  맞추지 않은 sqrt(f) 저항이 흔한 예입니다. 짧은 창에 감긴 꼬리, 지연을 제거한
  데이터, 너무 짧은 `pre_ui`도 원인이 될 수 있습니다.
- 창 꼬리 에너지 비율이 `WINDOW_TAIL_WARNING = 1e-8`을 넘으면 응답이 감길 수
  있다고 경고합니다. `window_ui`를 적어도 1/(데이터 간격)까지 늘리십시오.

0.1 m, 50 ohm 선로를 30 ps 가우스와 UI당 16 표본으로 격자 위에서 계산한
precursor 면적 비율 측정값: 일정 RLGC 3.4e-16, 일정 tan(delta) = 0.02 1.1e-3,
R = 1e-3*sqrt(f) ohm/m 1.8e-3, 둘 다 2.9e-3. 거친 데이터를 재표본하면 인과 모델의
비율도 커집니다. 위 예(일정 RLGC, 40/60 ohm 종단, 0.1 m)는 50·20·10 MHz 데이터에서
6.3e-5, 9.8e-6, 2.6e-6입니다. 10 MHz..50 GHz 데이터를 재표본한 0.3 m 선로(UI당
32 표본, 1024 UI 창)에서 인과 모델(내부 인덕턴스를 맞춘 sqrt(f) R, Debye 유전체)은
5.4e-6, 일정 tan(delta) = 0.02는 2.1e-3입니다. 128 UI 창은 인과 모델의 느린 꼬리를
감아 precursor 면적 2.6e-4, 꼬리 에너지 1.1e-7이 되어 두 경고가 함께 나옵니다.
임계값은 이 사례들을 가르는 값이며 인과성의 증명이 아닙니다. 임계값을 1e-3으로
하면 0.1 m 선로의 일정 tan(delta)만 있는 경우(1.1e-3)가 겨우 10 % 위라서 1e-4를 씁니다.

## 결과 형

이 이름들은 `sipi`에서 내보냅니다(아이 문서 [상태](eye_document.md#상태)의 안정 목록).
`terminated_transfer`는 `TerminatedTransfer`(망 주파수에서 V/V인 `transfer`), `resample_transfer`는
`ResampledTransfer`(격자 위 전달 함수, s 단위 맞춤 지연, DC 값, 안내), `gaussian_limit`은
`GaussianLimit`(`spectrum`, s 단위 `sigma`·`delay`), `pulse_response`와 `impulse_response`는
`TimeResponse`(s 단위 `time`과 `values`), `network_diagnostics`는 `NetworkDiagnostics`,
`causality_report`는 `CausalityReport`, `mode_conversion`은 `ModeConversion`을 돌려줍니다. 모두
읽기 전용 배열을 가진 고정 dataclass입니다.

## 검증

`tests/sipi/test_eye_engine.py`는 닫힌 답과 독립 계산으로 비교합니다. 허용오차는
이 구현에서 잰 오차에 약 10배 여유를 두어 정했습니다.

| 확인 | 기준 | 측정 | 한도 |
|---|---|---|---|
| 무손실 정합 선로 펄스 | 지연된 가우스 필터 사각파 | 1.0e-15 | 1e-14 |
| 25/150 ohm 부정합 선로, 격자 위 | 반사 급수 | 5.9e-14 | 1e-12 |
| 같은 경우, DC 없는 1 MHz 데이터 재표본 | 반사 급수; 간격에 2차 수렴 | 1.10e-6 | 2e-6 |
| 손실 선로, 외삽 DC 대 주어진 DC(2 MHz 데이터) | DC 포함 같은 데이터 | 1.65e-12 | 1e-7 |
| 50 ohm 안의 30–80 ohm 선로 S11·S21 DC, 10 MHz..20 GHz 데이터 | 0 Hz 닫힌 답 | 1.2e-7..7.3e-5 | 측정의 10배 |
| RC(100 ohm 양단 사이 병렬 C) | 가우스 필터 RC 닫힌 답(erfc) | 2.2e-16 | 1e-14 |
| RC 50 % 펄스 폭, UI당 64 표본 | 세밀 격자 닫힌 답 | 5e-7 UI | 5e-6 UI |
| 임펄스 대 `periodic_impulse`·`periodic_response` | 기존 주기 변환, 홀수 격자 | 4.9e-17 | 1e-15 |
| 차동·모드 변환·NEXT·FEXT | 독립 임피던스 행렬 풀이 | 상대 한도 1e-12 | |
| 프로토타입 무손실 0.1 m, 50/50·30/80 ohm, UI당 32 표본 | 반사 급수 | 7.5e-16, 1.2e-15 | 1e-14 |
| 프로토타입 DC 없는 10 MHz..50 GHz 데이터, 10 % 대역 테이퍼 | 지연된 가우스 사각파 | 4.70e-9 | (1e-9, 1e-8) |
| 대역 제한 없는 RC 펄스, UI당 16..128 표본 | 정확한 RC 펄스, t >= 0 | 1.58e-2 .. 1.98e-3, 비 2 | 비 2 +- 0.05 |
| 프로토타입 0.3 m 인과 / tan(delta) / 짧은 창 | precursor 면적 | 5.4e-6 / 2.1e-3 / 2.6e-4 | 경고 구간 |

독립 프로토타입은 프로토타입 사례에서 6.7e-16, 2.8e-8, 4.7e-9, 1.6e-2..2.0e-3,
5.3e-6, 2.1e-3, 주기 변환 일치에서 5.6e-16을 측정했습니다. 런타임에 제3자 라이브러리를
쓰지 않습니다. 이 확인은 변환과 단자 풀이를 검증할 뿐, 특정 S 파라미터 파일이나
추출 선로 모델의 정확도는 말하지 않습니다.

## 독립 비교 (scikit-rf)

`tests/sipi/test_eye_crosscheck_skrf.py`는 엔진을 scikit-rf 2.2.0(BSD-3-Clause,
https://github.com/scikit-rf/scikit-rf)과 비교합니다. scikit-rf는 `sipi[test]`
추가 의존성에만 고정되고 시험 모듈 안에서 가져오며, 런타임 의존성이 아닙니다.
로컬에서는 없으면 건너뛰고, CI(`OPENPHYSICS_REQUIRE_CROSSCHECK=1`)에서는 실패합니다.
각 시험은 비교 기록(도구, 버전, 라이선스, 맞춘 조건과 맞추지 않은 조건)을 출력합니다.

맞춘 조건: DC 포함, 같은 균일 주파수 격자와 변환 길이, 창 없음, 저역 변환. 두 도구
모두 NumPy FFT를 쓰므로 일치는 변환 자체가 아니라 격자, 정규화, 시간 원점을
확인합니다. 위의 닫힌 답 확인이 계속 합격 기준입니다. `TimeGrid`와 다른 scikit-rf
규약:

- `impulse_response`는 fftshift(irfft(S, n))을 돌려주며 지연 0이 표본 n//2에
  있습니다. SIPI와는 지연(lag)으로 비교합니다(SIPI 지연 l은 인덱스 l + pre_samples).
- 시간 라벨은 linspace(-dt (n//2), dt (n//2), n)입니다. 홀수 n에서는 정확하고,
  짝수 n에서는 간격이 n/(n-1) dt입니다(n = 1024에서 9.8e-4만큼 깁니다).
- `step_response`는 임펄스의 누적 사다리꼴 적분을 표본 단위(dt 곱 없음)로,
  지연 -n//2부터 계산합니다.

| 확인 | 측정 | 한도 |
|---|---|---|
| SIPI 손실 선로 S21과 결합 쌍 16개 항, 지연 기준 임펄스, n = 1024와 201 | 0.0 | 1e-15 |
| 시간 라벨, 홀수 n = 201 | 3.3e-14 dt | 1e-11 dt |
| 시간 라벨 간격, 짝수 n = 1024 | n/(n-1), 상대 9.8e-4 | 보고(규약) |
| 계단 S21, 한 주기 전체에 사다리꼴 규칙을 직접 적용 | 0.0 | 1e-14 |
| scikit-rf가 DC로 확장한 `ntwk1.s2p`, 같은 입력: 재표본 S21 | 1.6e-16 | 1e-14 |
| 같은 경우, 지연 기준 임펄스 S21 | 2.5e-17 | 1e-14 |
| `ntwk1.s2p` DC: SIPI 0.952118(실수부 짝함수 맞춤) 대 scikit-rf 0.963159(크기·위상 선형), 둘 다 1 GHz부터 | 1.1e-2 | 보고 |
| 그 DC 차이에 따른 임펄스 변화(최대 0.54) | 5.8e-4 | 보고 |

한도는 측정된 0.0 또는 1e-16 수준에 표본마다 한 번의 반올림 여유를 둔 값이며,
사례를 통과시키려고 완화하지 않았습니다.

### 번들 Touchstone 파일

scikit-rf는 배포판(`skrf/data`, 같은 BSD-3-Clause 라이선스)에 예제 Touchstone
파일을 담고 있습니다. 시험은 설치된 패키지에서 읽고 이 저장소에 복사하지 않습니다.
배포판에는 4포트 파일이 없고 실측 기저대역 채널이라고 밝힌 2포트도 없습니다(실측이라고
적힌 것은 1포트 하나뿐입니다).

| 파일 | 내용 | 여기서의 쓰임 |
|---|---|---|
| `ntwk1.s2p` | 1–10 GHz, 91점, DC 없음, 출처 표기 없음; σmax 1 + 7.6e-10; 간격이 2.9e-6 Hz에서 반올림됨 | 통과 채널, 같은 입력 비교 |
| `line.s2p` | 75–110 GHz 도파관 대역, 이상 선로(S11 = 0, abs S21 = 1) | 통과 채널(아래 참고) |
| `ring slot.s2p`, `wr1p5*`, `wr2p2*` | 75–110, 330–750 GHz 도파관 대역 | 실행 안 함: `line.s2p`와 같은 대역 통과 자료 |
| `ind.s2p`, `open.s2p`, `short.s2p` | 10점 회로 시뮬레이션 블록 | 실행 안 함: 채널이 아님 |

그 파일로 실행한 `sipi.eye/1`(NRZ, PRBS9, UI당 32 표본, 64 UI 창, 50 ohm 양단,
선형 DC 외삽, 10 % 대역 테이퍼)과 각 경고의 원인:

| 파일, 비트율, 20–80 % 상승 | 상태, 시간 | 경고 | 값 | 원인 |
|---|---|---|---|---|
| `ntwk1.s2p`, 2.5 Gb/s, 100 ps | complete, 0.04 s | 자료가 1 GHz(기호율의 0.4)에서 시작 | | 0–1 GHz에 자료가 없어 1, 1.1 GHz에서 선형 외삽으로 메움 |
| | | precursor 면적 | 8.8e-4 | 같은 메운 대역 |
| | | 대역 끝 | 0.002 | 자료가 10 GHz에서 끝나는데 100 ps 상승은 그곳에서 0.2 %를 통과 |
| `line.s2p`, 50 Gb/s, 10 ps | complete, 0.07 s | 자료가 75 GHz(기호율의 1.5)에서 시작 | | 0–75 GHz에 자료가 없음; 도파관은 차단 주파수 아래로 전달하지 않음 |
| | | precursor 면적 | 1.9e-2 | 같은 지어낸 대역 |
| | | 창 꼬리 | 9.4e-7 | 1.28 ns 창이 1/간격 = 5.7 ns보다 짧음(메모도 냄) |
| | | 대역 끝 | 0.0041 | 자료가 110 GHz에서 끝남 |

`ntwk1.s2p` 아이는 0.378 V(비트 아이, 폭 0.999 UI)와 0.360 V(통계, 1e-12)입니다.
이전의 크기 선형 DC 규칙에서는 0.378 V와 0.363 V, precursor 3.0e-3, 창 꼬리 경고
(1.23e-8)가 있었고, 짝함수 맞춤으로 그 경고가 사라졌습니다(5.6e-9). `line.s2p` 실행은
0.07 V 아이로 끝나지만(이전 규칙에서 0.27 V) 둘 다 물리적 의미가 없습니다. 75 GHz 아래
대역을 DC 외삽이 지어낸 것이며 외삽 대역 경고가 이를 알리고, 외삽 신뢰 불가 메모도
나옵니다(표본 2·3의 DC가 2.6e-3 떨어짐). 실측 채널 검증은 아직 없습니다. 배포판에 실측 4포트나
2포트 기저대역 채널이 없기 때문입니다.

[저장 아이 해석](eye_document.md) · [비트 아이와 통계 아이](eye_diagram.md) · [주기 응답](periodic.md) · [종단](termination.md) · [네트워크](network.md)
