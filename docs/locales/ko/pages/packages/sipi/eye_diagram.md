# 비트 아이와 통계 아이 (실험)

[English](../../../../../packages/sipi/eye_diagram.md)

`sipi.eye_diagram`은 [시간 영역 엔진](eye_engine.md)의 펄스 응답으로 NRZ·PAM4
아이를 만듭니다. 블록 처리 비트 아이, 피크 왜곡 해석, 잡음·타이밍 지터를 넣은 통계
아이, 송신 FFE, CTLE 전달 함수, 이상적 DFE, 동기 누화와 주기 파형의
송신 에지 지터를 제공합니다. 이 함수들은 **실험** API로
`sipi`에서 내보내지 않으며, 저장 문서 [`sipi.eye/1`](eye_document.md)이 이를 실행하는
지원 방법입니다.

## 규약

- 기호는 소스 기전력 `+amplitude`·`-amplitude` V(비트 1·0)에 `pulse_response`의 V/V 펄스
  응답을 곱합니다. 높이는 관측 단자 전압[V], 폭과 위상은 UI입니다.
- 위상은 2 UI이며 주 커서(펄스의 최대 표본, 양수여야 함) 둘레
  `-samples_per_ui .. samples_per_ui-1` 표본입니다. 창은 그 주 커서를 가진 비트에
  속합니다.
- `cursors(pulse)`는 `values[phase, j]`, 즉 지연 `j` 비트의 펄스 값(`j > 0`은
  후행 커서)을 줍니다. 펄스 창의 모든 지연을 `MAX_POST_CURSORS = 1000`까지 쓰며,
  더 긴 창은 `post_cursors=`로 자릅니다.
- 패턴은 주기적으로 반복되므로 한 주기의 모든 비트가 정상 상태 ISI를 봅니다.
  `prbs(order, bits=None)`는 ITU-T O.150 수열(차수 7, 9, 11, 15, 20, 23, 31,
  초기값 모두 1)입니다.

## 비트 아이와 피크 왜곡

`bit_eye(pulse, bits, ...)`는 패턴의 모든 비트를
`y_k(phase) = sum_j a_(k-j) c_j(phase)`(+공격자 항)로 `block_bits`(기본 4096)
단위 블록에서 계산하므로 메모리가 패턴 길이가 아니라 블록에 비례합니다. 위상별
높이 `min(v | 비트 1) - max(v | 비트 0)`, 최적 위상·높이·폭(0 교차 선형 보간),
`voltage_edges` 사이 히스토그램 `histogram[phase, bin]`(최대 1024칸, 범위는 피크
왜곡 한계라 잘리는 표본 없음)을 돌려줍니다.

`peak_distortion(pulse, ...)`은 모든 기호열의 최악 경우
`2*(amplitude*c0 - sum |다른 항|)`(위상별), 곧 잡음 없는 BER-0 아이입니다. 패턴이
각 최악 조합을 포함하면 비트 아이와 같습니다.

## 통계 아이

`statistical_eye(pulse, noise_sigma=..., rj=..., dj=..., sj=..., target_ber=1e-12)`는
기호를 독립·등확률로 봅니다. 위상마다 ISI와 공격자 분포를 `voltage_bins` 문턱
격자보다 `isi_oversample`(기본 16)배 촘촘한 전압 격자에서 두 점 분포의 합성곱으로
만들고, 각 항은 가장 가까운 격자점으로 반올림합니다. 각 항을 이웃 격자점에 선형으로
나누면 확률이 번져 아이를 비관적으로 닫으므로(독립 프로토타입에서 RC 아이 폭이
0.97에서 0.03 UI로 줄어듦) 제공하지 않습니다. 그다음

```
BER(v) = 1/2 P(a c0 + X + N < v) + 1/2 P(-a c0 + X + N > v)
```

이고 `N`은 rms `noise_sigma`[V]인 가우스 잡음입니다(0이면 잡음 없는 계단).
표본화 클록 지터는 BER을 위상 이동에 대해 평균합니다: 가우스 `rj`(rms UI), 이중
디랙 `dj`(peak-to-peak UI), 정현 `sj`(진폭 UI)를 위상 칸마다 적분하며, 창 밖
위상은 가장자리 값을 씁니다. `height`는 최적 위상에서 0 V 둘레 BER <= 목표인 연속
문턱 범위, `width`는 BER(0 V) <= 목표인 연속 위상 범위이며 분해능은
1/samples_per_ui입니다.

통계 아이 지터는 표본화 클록 지터입니다. 송신 에지 지터는 아래
`edge_jitter_waveform`입니다.

## PAM4

`pam4_symbols(bits)`는 비트 쌍(앞 비트가 MSB)을 IEEE 802.3 Gray 부호 00, 01, 11, 10으로
준위 번호 0..3에 대응시키며, 길이가 홀수인 패턴은 두 번 이어 씁니다.
`pam4_levels(inner_level=1/3)`는 정규화 준위 `(-1, -e, e, 1)`이고 `e = 1/3`이면
등간격, 다른 값은 준위 불일치를 나타냅니다(이 대칭 준위에서 e <= 1/3이면 RLM = 3e).
`pam4_bit_eye`, `pam4_peak_distortion`, `pam4_statistical_eye`는 NRZ 함수와 같은
인자에 `inner_level`을 더 받고, 기호는 `amplitude*levels`이며 아래·가운데·위 세
아이를 돌려줍니다. 통계 아이에서 모든 ISI·공격자 항이 네 준위를 가지며 문턱 i의 지도는

```
map_i(v) = [P(L_i c0 + X + N > v) + P(L_(i+1) c0 + X + N < v)] / 8
```

이고 Gray 부호에서 그 문턱의 비트 오류율(두 비트 중 하나가 뒤집힘)입니다. 세 지도를
각 문턱에서 더하면 전체 BER입니다. ISI가 없고 간격 `d`가 같으면 문턱마다
`Q(d/2 sigma)/4`, 기호 오류율 `1.5 Q(d/2 sigma)`, 비트 오류율 `0.75 Q(d/2 sigma)`입니다.
각 아이의 높이·폭은 준위 중점 `amplitude*c0*(L_i + L_(i+1))/2` 둘레에서 잽니다.
공격자는 자기 `modulation`과 `inner_level`을 가집니다.

PAM4 결과는 세 아이를 `eyes`에 담습니다. NRZ 결과에도 아이 하나를 담은 `eyes` 속성이
있어 두 결과를 같은 방식으로 읽을 수 있습니다. `BitEye.eyes`와 `PeakDistortion.eyes`는
`(metrics,)`, `StatisticalEye.eyes`는 `(EyeOpening(best_phase, height, width),)`입니다.

## 송신 에지 지터

`sipi.eye_diagram.edge_jitter_waveform(grid, spectrum, symbols, jitter, method='exact')`는
기호 k로 들어가는 에지가 `jitter[k]` UI만큼 움직인 패턴 전체의 주기 수신 파형을
만듭니다(`grid.window_ui`는 기호 수). 정확 방식은 에지마다 자기 스펙트럼 위상
`exp(-j 2 pi f (k + j_k) T)`를 주며 비용은 (준위가 바뀌는 에지 수) × (주파수 수)이고
시간 예산을 확인합니다. `method='linear'`는 1차 항
`y0 - sum_k (a_k - a_(k-1)) j_k T h(t - kT)`만 남깁니다. `waveform_eye(waveform, levels, peak)`는
그 파형의 NRZ·PAM4 아이를 잽니다. 지터가 없으면 파형은 펄스의 원형 합이므로 같은
주기의 `bit_eye`/`pam4_bit_eye`와 아이가 같습니다.

선형 근사의 오차를 지터 효과로 나눈 값 rms(선형 - 정확)/rms(정확 - 지터 없음)은
가우스 RJ 0.005, 0.01, 0.02, 0.05 UI에서 1.7, 3.4, 6.7, 16.6 %였고(PRBS7, 30 ps
가우스 채널) RJ에 선형으로 커집니다. 독립 프로토타입은 3-16 %를 보고했습니다.
그래서 아이에는 정확 방식을 씁니다.

이 함수들은 `sipi.eye_edge_jitter`에 있었습니다. 그 모듈은 아직 import되지만
`sipi.eye_diagram`의 함수를 다시 내보내기만 하고 `DeprecationWarning`을 내며, 지금부터
두 번째로 나오는 출시에서 지웁니다.

## 아이 마스크

`EyeMask(points)`는 아이 중심 둘레 `(시간 [UI], 전압 [V])` 점의 단순 다각형이며 중심을
엄밀히 안에 품어야 합니다. 볼록 마스크는 위상마다 전압 구간이 하나이고, 비볼록 마스크는
짝홀 규칙으로 여러 구간을 가질 수 있습니다(`EyeMask.intervals`, `EyeMask.convex`). `EyeMask.hexagon(width_ui, height_v, flat_ui=0.)`은 흔한
육각형입니다(`flat_ui = 0`이면 마름모). `bit_eye`, `pam4_bit_eye`, `statistical_eye`,
`pam4_statistical_eye`에 `mask=`, `mask_centre_ui=`를 줍니다. 마스크는 주 커서 위상(DFE
위상)에서 `mask_centre_ui`만큼 떨어진 곳, 전압으로는 각 아이의 준위 중점(NRZ는 0 V, PAM4는
주 커서 위상의 `c0`로 `amplitude*c0*(L_i + L_(i+1))/2`)에 놓입니다. 결과에 `MaskResult`의
`mask`(NRZ) 또는 `masks`(PAM4)가 더해집니다.

- 비트 아이는 마스크 안에 엄밀히 든 표본을 모두 세고(`violations`, 블록 반복 안에서 정확히)
  `margin_v`를 보고합니다. 이는 표본에서 그 위상의 마스크 가장자리까지의 부호 있는 세로
  거리의 최솟값(음수면 가장 깊은 침입)이므로 `passed`는 `violations == 0`이자
  `margin_v >= 0`입니다.
- 통계 아이는 BER이 목표를 넘는 문턱 전압까지의 같은 부호 거리를 보고하며 분해능은 전압
  한 칸입니다.

마스크는 아이의 열린 부분 안에 두십시오. 닫힌 영역에 높이 0인 마스크 끝이 걸리면 표본 궤적과
BER 영역이 다른 여유를 줄 수 있습니다.

## 등화와 누화

- `tx_ffe(pulse, taps, main)`은 `sum_i taps[i]*p(t-(i-main)*UI)`를 돌려줍니다.
  이동은 펄스 창 안에서 원형이며 탭은 정규화하지 않습니다.
- `ctle_spectrum(f, dc_gain_db=, fz=, fp1=, fp2=)`는
  `(g + j f/fz)/((1 + j f/fp1)(1 + j f/fp2))`, `g = 10**(dc_gain_db/20)`인 IEEE
  802.3 Annex 93A 형태입니다. `pulse_response` 전에 전달 함수에 곱합니다.
  `dc_gain2_db=`와 `f_lf=`를 함께 주면 저주파 극·영점 쌍
  `(g2 + j f/f_lf)/(1 + j f/f_lf)`(`g2 = 10**(dc_gain2_db/20)`)이 더해집니다. DC 이득은
  `g*g2`이고 `f_lf`보다 훨씬 높은 주파수에서는 93A 형태에 가까워집니다.
  `CtleSetting(dc_gain_db, fz, fp1, fp2, dc_gain2_db=None, f_lf=None)`은 설정 하나와 그
  `spectrum(f)`를 담습니다.
- `dfe_taps=n`은 이상적 DFE로, 위상 0의 후행 커서 1..n(`dfe_weights`)에 판정
  비트를 곱해 창 전체에서 뺍니다. `dfe_limit=L`(수 하나 또는 탭마다 하나, 각각 0 이상;
  IEEE 802.3 Annex 93A의 b_max)은 가중치를 `w_k = clip(c_k, -L_k c_0, +L_k c_0)`로
  제한합니다. `c_0`는 위상 0의 주 커서이고, 지우지 못한 나머지는 ISI로 남습니다. 기본값
  `None`은 제한 없는 DFE이고, 0은 DFE가 없는 것과 같습니다. 모든 아이와
  `search_equalization`이 받습니다(탐색은 수 하나를 모든 탭 수에 씁니다).
- `aggressors=[Aggressor(pulse, bits, offset=0, amplitude=1.)]`는 동기 누화를
  더합니다. 공격자 펄스는 피해선 관측 단자에서의 응답(같은 격자, 예: 공격자 drive로
  `terminated_transfer`), 비트는 비트 단위로 맞춘 자체 반복 패턴, offset은 정수
  표본 에지 이동입니다.
- `AsyncAggressor(pulse, bits, start=0., amplitude=1.)`는 자기 비트율의 공격자로, 펄스는
  자기 `TimeGrid` 위에 있습니다. 통계 아이는 그 위상을 균일로 봅니다. 공격자 표본을 UI
  안의 표본마다 하나씩 커서 집합으로 나누고, ISI 분포는 그 집합들의 평균이며 모든 피해선
  위상에서 같습니다. 최악 경우는 가장 큰 집합의 절댓값 합을 모든 위상에 더합니다. 비트
  아이는 비트를 `start`[s]부터 자유롭게 흘리고 정확히 중첩한 파형을 피해선 표본 시각에서
  선형 보간합니다. 보간 오차는 공격자 UI당 표본 수에 2차이며 0.2 V 공격자에서
  8, 16, 32 표본일 때 3.5e-3, 9.0e-4, 2.3e-4입니다.
- 둘 다 `timing_jitter=None` 또는 `(rj, dj, sj)` [UI]를 받습니다. 피해선 표본 클록에 대한
  그 레인의 시각이며 펄스 한 길이 동안 일정하고, 피해선과 다른 레인의 지터와 독립입니다.
  통계 아이만 씁니다. `Aggressor`는 피해선 위상마다 ISI 분포가 `rj`/`dj`/`sj`와 같은
  커널(정수 표본 이동)에 대해 `offset + 이동`의 분포를 섞은 것이며, 잡음 0과 이중 디랙에서
  닫힌 형태와 정확히 같습니다. `AsyncAggressor`는 위상이 이미 균일하므로 효과가 없습니다.
  비트 아이와 최대 왜곡은 무시합니다. 공격자 송신 에지마다의 지터는 에지 지터 아이의 저장
  문서 선택 사항입니다([공격자 지터](eye_document.md#공격자-지터)).

## 등화 자동 탐색

`search_equalization(make_pulse, ctle_dc_gains_db=..., ffe=[(taps, main), ...], objective=...)`는
CTLE DC 이득(바깥 반복, 준 순서대로; `make_pulse(gain)`은 FFE 전 수신 펄스를 돌려줌)과
FFE 설정(안쪽 반복)의 모든 조합을 평가해 후보 전체와 최적 번호를 돌려줍니다. `objective`는
`'peak-distortion'`(최악 높이) 또는 `'statistical'`(목표 BER 높이, `statistical=`에 통계
아이 인자)이며 PAM4는 세 아이 중 가장 작은 아이로 셉니다. 높이가 같으면 먼저 나온 후보가
이기므로 결과는 결정적입니다. 후보는 최대 `MAX_SEARCH_CANDIDATES = 256`개이고 후보마다
시간 예산을 확인합니다. 정확한 RC 펄스에서 FFE 탭 `[1, -x]`는 `2(1-a) - 2|a-x|`를 주고
탐색은 `x = a`를 고릅니다.

`ctle_dc_gains_db` 대신 `ctle=[CtleSetting(...), ...]`를 주면 CTLE 설정 전체(영점, 극,
두 형태)를 탐색합니다. 그때 `make_pulse(setting)`이 설정을 하나씩 받고, 후보마다
`ctle`에 그 설정이 담깁니다. `dfe_tap_counts=[n, ...]`는 고정 `dfe_taps` 대신 이상적
DFE 탭 수를 탐색하며, 후보에 `dfe_taps`가 담깁니다. 반복은 CTLE(바깥), FFE, DFE 탭
수(안쪽) 순이고 각각 준 순서를 따르며, 높이가 같으면 여전히 먼저 나온 후보가 이깁니다.
256개 상한은 모든 목록 길이의 곱으로 셉니다. 빈 목록, `post_cursors`를 넘는 탭 수,
`ctle`과 `ctle_dc_gains_db`를 함께 준 경우는 펄스를 만들기 전에 거부합니다. 정확한 RC
펄스에서 이상적 DFE 탭 `n`개는 `2((1-a) - a^(n+1))`를 주므로 탭 수 탐색은 가장 큰 `n`을
고릅니다.

## 상한과 예산

`samples_per_ui <= 64`, 비트 `2**20` 이하, 후행 커서 `MAX_POST_CURSORS = 1000`,
전압 칸 `MAX_VOLTAGE_BINS = 1024`이며 넘으면 `ValueError`입니다. `max_seconds`
(기본 30)와 선택 `should_stop()`은 비트 블록과 통계 위상 사이에서 확인하며, 어느
쪽이든 `EyeCancelled`를 냅니다.

## 결과 형

`prbs`, `cursors`, `tx_ffe`, `ctle_spectrum`, `bit_eye`, `peak_distortion`, `statistical_eye`,
`EyeMask`는 `sipi`에서 내보냅니다. PAM4 함수, 누화 레인, 송신 에지 지터, 등화 탐색은
`sipi.eye_diagram`에 남습니다(아이 문서 [상태](eye_document.md#상태)). `cursors`는
`Cursors`(`values[phase, lag]`), `bit_eye`는 `BitEye`(히스토그램, `metrics`, `dfe_weights`),
`peak_distortion`은 `PeakDistortion`, `statistical_eye`는 `StatisticalEye`를 돌려줍니다.
`EyeMetrics`는 위상별 높이(V)와 최적 위상·높이(V)·폭(UI)을, `MaskResult`는 마스크 위반 수와
V 단위 여유를 담습니다.

## 예

```python
import numpy as np
from sipi import rlgc_network
from sipi import (TimeGrid, terminated_transfer, gaussian_limit, pulse_response,
                  prbs, tx_ffe, ctle_spectrum, cursors, bit_eye, peak_distortion,
                  statistical_eye)

grid = TimeGrid.from_bit_rate(10e9, samples_per_ui=32, window_ui=128)
f = grid.frequency
line = rlgc_network(f, R=[[20.]], L=[[250e-9]], G=[[2e-3]], C=[[100e-12]],
                    length=0.3, z_ref=50.)
h = terminated_transfer(line, drive={'near:1': 1.}, observe={'far:1': 1.})
spectrum = h.transfer*gaussian_limit(f, 30e-12).spectrum
spectrum = spectrum*ctle_spectrum(f, dc_gain_db=-3., fz=2e9, fp1=8e9, fp2=20e9)
pulse = tx_ffe(pulse_response(grid, spectrum), [1., -0.1], main=0)
table = cursors(pulse, post_cursors=8)        # values[phase, lag], phase 0 at row 32
assert table.values[32, list(table.lags).index(0)] == pulse.values[table.peak]

eye = bit_eye(pulse, prbs(15), amplitude=0.5, dfe_taps=2)
worst = peak_distortion(pulse, amplitude=0.5, dfe_taps=2)
stat = statistical_eye(pulse, amplitude=0.5, dfe_taps=2, noise_sigma=2e-3,
                       rj=0.01, dj=0.05, target_ber=1e-12)
print(eye.metrics.height, eye.metrics.width)      # about 0.745 V, 0.70 UI
print(worst.metrics.height, stat.height, stat.width)  # 0.745 V, 0.63 V, 0.50 UI
assert worst.metrics.height <= eye.metrics.height
```

## 검증

`tests/sipi/test_eye_diagram.py`. 한도는 이 구현에서 잰 오차에 여유를 두어
정했습니다.

| 확인 | 기준 | 측정 | 한도 |
|---|---|---|---|
| PRBS 7, 9, 11, 15 | 비트 단위 LFSR, 주기, 균형 | 정확 | 정확 |
| RC 최악 높이(tau 0.25, 0.4 UI), PDA와 PRBS15 비트 아이 | `2(1-2a)`, `a = exp(-T/tau)` | 1.6e-15 | 1e-12 |
| RC 아이 폭, tau 0.4 UI | `h0 - sum abs(h_k)`의 근(0.965740) | 7.6e-5(32/UI), 1.8e-5(64/UI) | 2e-4, 5e-5 |
| 통계 아이 대 2^K 패턴 전수, 잡음 0.05 V | 정확한 열거, BER > 1e-15 | log10 BER 0.0024-0.0034 | 0.01 |
| ISI 없음, 커서 0.05 V, 잡음 0.01 V | `BER(0) = Q(5)` | 같음 | 상대 1e-12 |
| 잡음 없는 통계 아이 | 피크 왜곡 | 폭 같음, 높이 2칸 이내 | |
| 이중 디랙·정현 지터 | 지터 폭만큼 아이 폭 감소 | 정확 | 1e-15 |
| 지터 커널 | 평균 0, 분산 `rj^2 + 1/(12 spui^2)` | 상대 1.2e-12 | 1e-9 |
| RC에 FFE `[1, -a]` | 위상 0 후행 커서 0, 높이 `2(1-a)` | 4e-18 | 1e-15 |
| 이상적 DFE 1-3 탭 | `2(1-a-a^(n+1))` | 6.7e-16 | 1e-12 |
| RC에서 DFE 한계, n = 0..5, L = 0, 0.01, 0.05, 1 | `2((1-a) - (1-a) sum max(a^k - L, 0) - a^(n+1))` | 2.2e-16 | 1e-14 |
| DFE 한계 대 커서 표를 따로 자른 참조 | 최대 왜곡 높이, 최적 위상, 가중치 | 같음 | 상대 1e-12, 정확 |
| RC 극점 위 CTLE 영점 | `1/(1+jf/fp)^2`; 펄스는 UI당 표본에 2차 수렴 | 2.5e-16; 64/UI에서 8.8e-5 | 1e-15; 2e-4 |
| 누화, 피해선 펄스의 배수 | `2(1-2a-b)`; 1 UI offset = 1비트 늦춘 패턴 | 1e-12 한도 | |
| 2^20 비트, UI당 32 표본 | 추적 최대 메모리 | 21 MB, 1.8 s | 64 MB |
| ISI 없는 PAM4, 등간격·RLM 0.9 준위 | 모든 문턱 전압에서 `[Q(..)+Q(..)]/8`; 합 `0.75 Q(d/2 sigma)` | 상대 0; 1e-14 | 1e-12 |
| PAM4 RC 최악, 등간격·비등간격 | `(L(i+1)-L(i))(1-a) - 2a`; DFE `2/3(1-a) - 2a^(n+1)` | 정확 | 1e-14 |
| PAM4 PRBS15 비트 아이, 무잡음 통계 아이 | 최악 경우 | 4.1e-7 위; 폭 같음, 높이 1칸 이내 | 1e-6 |
| 다준위 재구성 뒤 NRZ 결과 | 이전 구현 | 비트 단위 동일 | 정확 |
| 에지 지터 없음 | 펄스 원형 합; 커서 비트 아이 | 2.4e-15; 2.8e-15 | 1e-13 |
| 정확 에지 지터, RJ 0.02 UI | 닫힌 형태 가우스 계단 | 3.3e-14 | 1e-12 |
| 일정 에지 지터 2표본 | 2표본 이동 | 2.4e-15 | 1e-13 |
| 선형 대 정확 에지 지터, RJ 0.005-0.05 UI | 비율 구간 | 1.7-16.6 % | RJ별 구간 |
| 비동기 공격자 비트 아이, 속도비 0.77·1.31 | 피해선 시각의 닫힌 형태 가우스 상자 | 5.2e-11, 4.3e-13 | 1e-9 |
| 비동기 통계 아이 | 공격자 위상 평균 전수 열거 | log10 BER 0.0046 | 0.01 |
| 비동기 최악 경우 | 2 x 가장 큰 위상 집합 절댓값 합 | 상대 1e-14 | 1e-14 |
| RC 마스크 위반·여유 | 정확한 펄스의 독립 직접 합 | 개수 정확; 1e-12 | 정확; 1e-12 |
| 무잡음 통계 대 비트 마스크 여유 | 최악 궤적 | 전압 한 칸 이내 | 한 칸 |
| RC에서 FFE `[1, -x]` 탐색 | `2(1-a) - 2abs(a-x)`, 최적 `x = a` | 1e-14 | 1e-14 |
| CTLE 이득 x FFE 탐색, 통계 | 전수 통계 아이 | 동일 | 정확 |
| CTLE 설정 x FFE x DFE 탭 수 탐색 | 전수 최대 왜곡 | 동일 | 정확 |
| RC에서 DFE 탭 수 탐색 | `2((1-a) - a^(n+1))`, 최적은 가장 큰 `n` | 0 | 1e-14 |
| 두 번째 CTLE 형태 | `dc_gain2_db = 0`에서 93A 형태; 손 계산식 | 2.2e-16; 1.5e-16 | 1e-15; 1e-14 |

독립 프로토타입은 RC 폭 0.9657 대 0.9658 UI, 열거 비교 0.004, 2^20 비트에서
블록 없이 1.8 GB 대 스트리밍 36 MB를 측정했습니다. 런타임에 제3자 라이브러리를
쓰지 않습니다.

[저장 아이 해석](eye_document.md) · [시간 영역 엔진](eye_engine.md) · [종단](termination.md)
