# NRZ 채널 하나의 COM 추정(실험)

[English](../../../../../packages/sipi/com_estimate.md) · [비트 아이와 통계 아이](eye_diagram.md) · [시간 영역 엔진](eye_engine.md)

`sipi.com_estimate`는 차동 스루 하나에 대해 IEEE 802.3 Clause 93 / Annex 93A
(100GBASE-KR4) 방식의 채널 동작 여유 **추정**(COM estimate)을 계산합니다.
Annex 93A 송신·수신 패키지와 다이 종단, NEXT·FEXT 누화 공격자를 선택으로 넣을 수 있습니다. Python API는
**실험** 기능이며 `sipi` 이름공간에서 내보내지 않습니다. 이 계산은 공개된
방법 설명으로 만들었고, 기준 구현 하나와 채널 몇 개에서만 비교했습니다.
규격 본문과는 대조하지 않았으므로 "추정"이라고 부릅니다. 아래 비교표에는
맞지 않은 경우도 들어 있습니다.

## 사용

`com_estimate(frequency, sdd21, parameters)`는 0 Hz보다 큰 증가 주파수에서
차동 삽입 손실 SDD21(V/V, 복소수)을 받습니다. `ComParameters()`에는
Clause 93 매개변수 표가 들어 있습니다. 기본값은 CTLE 설정 13개 × 송신 FFE
설정 155개를 탐색하며 몇 초가 걸립니다. 아래 예제는 탐색 범위를 줄였습니다.

```python
import numpy as np
from sipi import rlgc_network
from sipi.com_estimate import ComParameters, com_estimate

f = np.round(np.arange(5, 4001)*1e7)                    # 0.05-40 GHz, 10 MHz step
L = np.array([[300e-9, 30e-9], [30e-9, 300e-9]])
C = np.array([[120e-12, -10e-12], [-10e-12, 120e-12]])
r = np.hypot(5., 1.72e-3*np.sqrt(f))                    # DC plus skin-effect resistance
R = np.array([[[x, .1*x], [.1*x, x]] for x in r])
G = np.array([2*np.pi*fi*.015*C for fi in f])          # loss tangent 0.015
net = rlgc_network(f, R=R, L=L, G=G, C=C, length=.3, names=['p', 'n']).mixed_mode()
sdd21 = net.s[:, 1, 0]

small = ComParameters(window_ui=512, pre_ui=32, ctle_dc_gains_db=(-8., -4., 0.),
                      tx_pre_values=(-.1, 0.), tx_post_values=(-.2, -.1, 0.))
result = com_estimate(f, sdd21, small)
print(f'COM {result.com_db:.2f} dB, FOM {result.fom_db:.2f} dB, '
      f'g_DC {result.ctle_dc_gain_db:g} dB, FFE {result.tx_ffe}')
assert result.com_db > 0
```

`result`에는 A_s(`signal`)와 A_ni(`interference`)가 V 단위로 들어 있고,
잡음 항 `sigma_tx`, `sigma_isi`, `sigma_n`, `sigma_jitter_rj`,
`sigma_jitter_dd`도 있습니다. DFE 탭, 표본화 시점(`sample_index`와 펄스
최댓값에서 잰 `sample_offset_ui`), 등화된 펄스 응답도 들어 있습니다. `notes`에는
DC 외삽 같은 [`resample_transfer`](eye_engine.md)의 재표본 메모가 있습니다.

## 방법

1. SDD21을 단위 간격당 M = 32 표본, 길이 `window_ui` 단위 간격의 주기 격자로
   다시 표본화합니다. DC는 외삽하고, 마지막 자료 주파수 위에서는 전달이
   0입니다(`band_taper` 0).
2. 수신 필터 H_r는 f_r = 0.75 f_b의 4차 버터워스입니다
   (`rx_filter_spectrum`, |H_r|² = 1/(1 + (f/f_r)⁸)). SDD21에 H_r와
   Annex 93A CTLE(`ctle_spectrum`, 아이 모듈 것을 그대로 재사용)를 곱합니다.
3. 진폭 A_v의 펄스 응답은 임펄스 응답을 연속한 M개 표본에 걸쳐 더한 값,
   곧 표본 격자 위의 1 단위 간격 상자입니다. `eye_engine.pulse_response`는
   연속 직사각형을 쓰므로 반 표본 늦습니다. 기준 대조에서 이 반 표본 때문에
   h(+1)이 약 4% 달라졌습니다.
4. 송신 FFE 격자는 c(0) = 1 − |c(−1)| − |c(1)| ≥ 0.62입니다(`tx_ffe_grid`).
5. 표본화 시점 t_s는 수정 Mueller-Muller 규칙
   h(t_s − T) = h(t_s + T) − b(1)h(t_s)를 따릅니다. 최댓값에서 1 단위 간격
   안에서 부호가 바뀌는 두 표본 가운데 0에 더 가까운 쪽을 고릅니다.
6. DFE는 N_b = 14 탭입니다: b(n) = clip(h(n)/h(0), ±b_max(n))(`dfe_weights`).
7. FOM = 10 log10(A_s²/(σ_TX² + σ_ISI² + σ_J² + σ_N²))입니다. 각 항은 다음과 같습니다.
   - A_s = h(t_s)
   - σ_TX = A_s·10^(−SNR_TX/20)
   - σ_J² = (σ_RJ² + A_DD²)·Σh′(n)²(h′은 중앙 차분 기울기, V/UI)
   - σ_N² = η₀∫₀^Nyquist |H_r H_CTLE|² df(`rx_noise_sigma`)

   탐색은 FOM이 가장 큰 설정을 고릅니다.
8. COM은 그 설정에서만 계산합니다: COM = 20 log10(A_s/A_ni). A_ni
   (`interference_amplitude`)는 아래쪽 꼬리 확률이 DER₀인 준위입니다. 그
   분포는 두 부분으로 이루어집니다.
   - 남은 ISI와 커서마다 두 점 ±A_DD·h′(n)인 이중 디랙 항. `voltage_step`
     간격으로 묶어 합성곱합니다(`interference_pmf`).
   - 분산 σ_TX² + σ_N² + σ_RJ²·Σh′(n)²인 가우스 잡음

   이 혼합의 꼬리는 구간 탐색으로 풉니다.

| 매개변수(Clause 93) | `ComParameters` 필드 | 기본값 |
|---|---|---|
| f_b | `bit_rate` | 25.78125e9 Bd |
| M | `samples_per_ui` | 32 |
| DER₀ | `der0` | 1e-5 |
| A_v | `amplitude` | 0.4 V |
| SNR_TX | `snr_tx_db` | 27 dB |
| η₀ | `eta0` | 5.2e-17 V²/Hz (5.2e-8 V²/GHz) |
| σ_RJ, A_DD | `sigma_rj`, `a_dd` | 0.01 UI, 0.05 UI |
| f_r/f_b | `rx_filter_ratio` | 0.75 |
| g_DC | `ctle_dc_gains_db` | −12 ~ 0 dB, 1 dB 간격 |
| f_z, f_p1, f_p2 | `ctle_fz`, `ctle_fp1`, `ctle_fp2` | f_b/4, f_b/4, f_b |
| c(−1), c(1), c(0) 최소 | `tx_pre_values`, `tx_post_values`, `tx_main_min` | −0.18:0.02:0, −0.38:0.02:0, 0.62 |
| N_b, b_max(n) | `dfe_bmax` | 14 탭, 각 1 |

## 검사

구성 요소 검사는 구현 전에 sipi-lab
`notes/com-estimate-2026-12-26/registration.md`에 등록했고
`tests/sipi/test_com_estimate.py`에서 실행합니다.

| 검사 | 결과 |
|---|---|
| H_r | \|H_r(f_r)\|² = 1/2, 1e-12까지; ∫\|H_r\|² df = π f_r/(8 sin(π/8)), 1e-6까지 |
| CTLE | 아이 모듈의 `ctle_spectrum`과 비트 단위로 같음 |
| 송신 FFE 격자 | 설정 155개, 손으로 센 Σ_{i=0}^{9}(20 − i)와 같음 |
| DFE | clip이 정확히 같음 |
| ISI PDF | 2^K 전수 열거(항 10개 이하)와 1e-12까지 같음 |
| A_ni | 가우스만: σ·Q⁻¹(DER₀)와 상대 1e-9; 이중 디랙만: Σ\|a_k\|와 1e-9 V |
| σ_N | H_r만: √(η₀ π f_r/(8 sin(π/8)))와 1e-6 |

**기준 대조.** 기준은 SiCoPR 1.3.2(BSD-3-Clause)입니다. 기본 4p18p0 흉내,
길이 0 패키지, 같은 통합 문서와 Touchstone 파일로 소스를 보지 않고 입력과 출력만으로 실행했습니다.
채널은 합성 결합 RLGC 쌍입니다. 등록한 허용오차는 |ΔCOM| ≤ 0.1 dB,
|ΔFOM| ≤ 0.1 dB, 같은 등화 선택입니다.

| 채널(f_b/2 삽입 손실) | COM 추정 / 기준 | ΔCOM | ΔFOM | g_DC, c(−1), c(1) 같음 |
|---|---|---|---|---|
| 0.3 m (14.4 dB) | 11.040 / 11.053 dB | −0.013 ✓ | +0.025 ✓ | 아님: g_DC −5 대 −4 dB |
| 0.5 m (24.0 dB) | 4.004 / 4.192 dB | −0.188 ✗ | +0.618 ✗ | 아님: g_DC −2 대 −10 dB |
| 0.5 m 부정합 (16.3 dB) | 10.516 / 10.505 dB | +0.011 ✓ | +0.013 ✓ | 같음 |
| 0.8 m (38.4 dB) | −3.56 dB / 기준 실패 | — | — | — |

맞지 않는 원인은 두 가지입니다.
- **버려지는 후보.** 기준 도구는 문서에 설명하지 않은 규칙으로 일부 등화
  설정을 버립니다. 0.5 m 채널에서는 g_DC ≥ −8 dB를 모두 버리고, 0.8 m
  채널에서는 모든 설정을 버려 결과 없이 멈춥니다. 기준 도구가 남긴 설정에서는
  두 FOM이 0.003 dB 안에서 같습니다. 추정한 버림 규칙은 이 계산에 넣지 않았습니다.
- **표본화 동점.** 0.3 m 채널 g_DC −5 dB에서는 부호가 바뀌는 두 표본이 거의
  동점입니다: |d|가 기준에서 0.574와 0.580 mV, 여기서 0.603과 0.547 mV입니다.
  두 도구가 서로 이웃한 표본을 고르고, 거기서는 M = 32의 표본 하나가 FOM을
  0.26 dB 바꿉니다.

## 패키지 모델

`Package()`에는 공개 COM Quick Guide의 Clause 93 패키지 값이 들어 있습니다.
- 다이·볼 정전용량: 패드당 C_d 2.5e-13 F, C_p 1.8e-13 F
- 다이 종단 R_d 55 Ω, 기준 R_0 50 Ω
- 패키지 선로: 길이 z_p(`length_mm`, 기본 12 mm), Z_c 78.2 Ω,
  γ₀, a₁, a₂, τ = 0, 1.734e-3, 1.455e-4, 6.141e-3(표 단위)

값은 (TX, RX) 쌍이거나 둘에 같은 값 하나입니다. 패키지를 쓰려면 SDD21만이
아니라 채널의 차동 두 포트 S 전체([[SDD11, SDD12], [SDD21, SDD22]],
기준 2R_0)가 필요합니다.

```python
from dataclasses import replace
from sipi.com_estimate import Package

s = net.s[:, :2, :2]                                    # [[SDD11, SDD12], [SDD21, SDD22]]
packaged = com_estimate(f, s, replace(small, package=Package(length_mm=30.)))
print(f'with 30 mm packages: COM {packaged.com_db:.2f} dB')
assert packaged.com_db < result.com_db
```

패키지 사슬은 `package_transfer`가 만듭니다.
- 다이에서 바깥으로 R_d, 병렬 C_d(쌍 사이에 C/2), 선로, 병렬 C_p 순입니다.
  송신 패키지는 채널 앞에, 거울상인 수신 패키지는 채널 뒤에 붙습니다.
- 선로는 `package_gamma`로 전파합니다:
  γ(f) = γ₀ + a₁(1 + j)√f + a₂f(1 − j(2/π) ln f) + j2πfτ(f는 GHz, mm당).
- 구간들은 기준 2R_0의 ABCD 행렬로 잇습니다.
- 다이 종단은 Γᵢ = (R_d,i − R_0)/(R_d,i + R_0)이고,
  H = S21(1 − Γ1)(1 + Γ2)/((1 − S11Γ1)(1 − S22Γ2) − S12S21Γ1Γ2)입니다.
  H는 소스 기전력당 부하 전압의 두 배입니다.
- 값이 0인 요소는 빼고, R_d = R_0이면 H는 S21입니다. 그래서
  `Package(c_d=0, c_p=0, length_mm=0, r_d=50)`은 SDD21만 쓴 결과와 비트 단위로
  같습니다.

**검사.** sipi-lab `notes/com-extension-2026-12-27/registration-package.md`에
등록했고 `tests/sipi/test_com_estimate.py`에서 실행합니다.
- 병렬 C를 Annex 93A의 패드당 형태와 비교하고 무손실을 확인
- 무손실 정합 선로와 길이 0 선로
- Re γ를 γ₀ + a₁√f + a₂f와 비교
- 직렬 연결을 독립된 산란 행렬 연결과 비교
- 종단 닫힌형
- 패키지를 끈 결과를 패키지 없는 결과와 비교

모두 1e-12까지 또는 정확히 같습니다.

**기준 대조.** 기준은 SiCoPR 1.3.2이고, 같은 패키지 값에 z_p 12 mm와 30 mm를
썼습니다. 기준 도구가 보고한 패키지 길이, Z_c, C_d, R_d는 설정과 같았습니다.

| 채널, z_p | COM 추정 / 기준 | ΔCOM | ΔFOM | g_DC, c(−1), c(1) 같음 |
|---|---|---|---|---|
| 0.3 m, 12 mm | 9.806 / 9.799 dB | +0.007 ✓ | +0.004 ✓ | 같음 |
| 0.3 m, 30 mm | 9.353 / 9.347 dB | +0.005 ✓ | +0.004 ✓ | 같음 |
| 0.5 m 부정합, 12 mm | 8.646 / 8.641 dB | +0.005 ✓ | +0.008 ✓ | 같음 |
| 0.5 m 부정합, 30 mm | 7.618 / 7.882 dB | −0.264 ✗ | +0.017 ✓ | g_DC −4 대 −10 dB(두 도구 모두 FOM 차 0.006 dB) |
| 0.5 m·0.8 m, 두 z_p | 기준 실패 | — | — | — |

- **채널 전달:** H·H_r는 비교할 수 있는 네 경우 모두 40 GHz까지 기준 도구가
  내보낸 채널 전달과 상대 3.1e-7 안에서 같습니다(등록 1e-6).
- **다이 대 다이 삽입 손실:** 등록한 `IL_db_die_to_die_at_Fnq` 비교는 2.4~4.2 dB
  차이로 실패합니다. 그 열은 이 패키지 사슬이 주는 다이 대 다이 |H|가
  아닙니다. f_b/2의 |H|는 기준 도구의 `VIP_to_VMP_IL_dB_at_Fnq`와 1e-4 dB 안에서
  같습니다.
- **부정합 채널 30 mm의 COM:** FOM이 거의 같은 두 설정 때문입니다. 두 도구
  모두 두 설정의 FOM 차는 0.006 dB인데, COM 차는 여기서 0.27 dB, 기준에서 0.29 dB입니다.
- **0.5 m와 0.8 m:** 패키지를 넣으면 기준 도구가 이 채널들에서 모든 등화
  설정을 버리고 결과 없이 멈춥니다.

## 누화

`com_estimate(..., fext=[...], next=[...])`로 누화 공격자를 더합니다. 공격자마다
희생 수신기로의 결합을 스루와 같은 형태로 줍니다. SDD21이거나, 패키지를 쓰면
S 전체입니다. 각 결합은 희생 채널과 같은 패키지, 수신 필터, CTLE를 지납니다.

- **FEXT:** 공격자는 희생 송신 FFE를 쓰고, 진폭은 `fext_amplitude`(A_fe
  0.4 V)입니다.
- **NEXT:** 공격자는 FFE가 없고, 진폭은 `next_amplitude`(A_ne 0.6 V)입니다.
- **위상:** 공격자마다 `crosstalk_phase`가 UI 간격 표본의 제곱합이 가장 큰
  표본 위상을 고릅니다.
- **FOM:** 그 표본이 FOM에 σ_XT² = Σh²를 더합니다. 탐색에서는 위상별 0, 1,
  2 UI 지연 자기상관으로 계산하므로, 후보마다 공격자를 다시 거르지 않습니다.
- **COM:** 같은 표본이 A_ni 분포에 두 점 항으로 들어갑니다.

`icn`은 패키지 없는 결합으로 integrated crosstalk noise를 냅니다:

ICN² = 2Δf Σ_{f ≤ f_b} [W_ft |MDFEXT|² + W_nt |MDNEXT|²],
W = (A²/f_b) sinc²(f/f_b)/(1 + (f/f_b)⁸)/(1 + (f/f_r)⁸).

8제곱은 `icn_order` 4입니다.

```python
xt = com_estimate(f, sdd21, small, fext=[0.03*sdd21], next=[0.01*sdd21])
print(f'with crosstalk: COM {xt.com_db:.2f} dB, sigma_xt {xt.sigma_xt*1e3:.2f} mV, ICN {xt.icn*1e3:.2f} mV')
assert xt.com_db < result.com_db and xt.icn > 0
```

**검사.** sipi-lab `notes/com-extension-2026-12-27/registration-crosstalk.md`에
등록했고 `tests/sipi/test_com_estimate.py`에서 실행합니다.
- A_fe·A_ne에 선형
- σ_XT 닫힌형
- 최악 위상을 전수 최대와 비교
- FFE 이차 형식을 직접 거른 결과와 비교
- 누화 항을 넣은 분포를 2^K 전수 열거와 비교
- ICN 전력 합
- 공격자 없음이 비트 단위로 같음

모두 1e-12까지 또는 정확히 같습니다.

**기준 대조.** 기준은 `--fext`와 `--next`를 쓴 SiCoPR 1.3.2입니다. 채널은 세 쌍
결합(희생 B)이고, 기록의 공격자 수는 넣은 파일 수와 같았습니다.

| 경우 | COM 추정 / 기준 | ΔCOM | ΔFOM | ICN | g_DC, c(−1), c(1) 같음 |
|---|---|---|---|---|---|
| 0.3 m, FEXT A | 8.375 / 8.403 dB | −0.028 ✓ | −0.508 ✗ | −0.14% ✓ | g_DC 0 대 −1 dB |
| 0.3 m, FEXT A·C + NEXT A | 6.274 / 6.273 dB | +0.001 ✓ | −0.661 ✗ | −0.14% ✓ | g_DC 0 대 −1 dB |
| 0.5 m, FEXT A | 1.673 / 0.863 dB | +0.810 ✗ | +1.634 ✗ | −0.04% ✓ | g_DC −1 대 −10 dB |
| 0.5 m, FEXT A·C + NEXT A | −0.343 / −1.984 dB | +1.641 ✗ | +1.963 ✗ | −0.04% ✓ | g_DC −1 대 −10 dB |
| 0.3 m, 공격자 셋, 패키지 12 mm | 5.884 / 5.874 dB | +0.010 ✓ | −0.200 ✗ | −0.14% ✓ | g_DC 0 대 −2 dB, FFE 다름 |

- **결합 전달:** H_r를 거친 전달은 기준 내보내기와 3.1e-7까지 같습니다(등록 1e-6).
- **σ_XT:** 기준의 등화 설정에서는 기준이 보고한 값과 공격자 하나일 때 0.01%,
  셋일 때 0.07~0.10% 안에서 같습니다. 각자 고른 설정에서는 설정이 달라 3~19%
  다릅니다(등록 1%).
- **0.3 m의 FOM:** 기준의 FOM은 스스로 보고한 σ_XT보다 누화를 적게 셉니다.
  FOM에서 거꾸로 구하면 보고값의 0.88~0.96배입니다.
  그래서 기준의 g_DC 선택이 달라지며, 그 뒤 COM은 이 추정과 0.03 dB 안에서
  맞습니다.
- **0.5 m:** 누화 없는 대조에서처럼 기준 도구가 이 채널에서 g_DC ≥ −8 dB를 모두
  버립니다.
- **ICN:** 모든 경우가 0.04~0.14% 낮습니다(등록 1%). 일정한 정규화 차이와
  들어맞습니다.

## 저장 문서와 웹 앱

COM 추정도 저장 문서 `sipi.com-estimate/1`
(`sipi.com_document.ComEstimateDocument`, 실험)로 남길 수 있습니다. 문서에
네트워크, 모든 매개변수, 시간 예산이 들어 있으므로 `sipi validate`와
`sipi run`이 Python 호출과 같은 수치를 내고, 웹 앱의 COM 추정 화면도 같은
문서를 만들어 실행합니다([워크벤치 안내](../../../../../../workbench/COM.ko.md)).
문서는 `com_estimate`를 바꾸지 않고 부르므로 결과가 직접 호출과 수치 하나하나까지
같습니다.

```python
import json
import numpy as np
from sipi.com_document import ComEstimateDocument, default_parameters
from sipi.execution_request import SavedExecutionRequest

line = dict(kind='rlgc', frequency_hz=[float(x) for x in np.linspace(5e7, 3e10, 61)],
            R=[[5., .5], [.5, 5.]], L=[[3e-7, 3e-8], [3e-8, 3e-7]], G=[[0., 0.], [0., 0.]],
            C=[[1.2e-10, -1e-11], [-1e-11, 1.2e-10]], length_m=.2, reference_ohms=50., names=['p', 'n'])
pairs = dict(tx=['near:p', 'near:n'], rx=['far:p', 'far:n'])
parameters = {**default_parameters(), 'window_ui': 256, 'samples_per_ui': 8, 'pre_ui': 16,
              'ctle_dc_gains_db': [-6., -3., 0.], 'tx_pre_values': [-.1, 0.],
              'tx_post_values': [-.2, 0.], 'dfe_bmax': [1., 1., 1.]}
doc = ComEstimateDocument(dict(network=line, pairs=pairs), parameters=parameters,
                          fext=[dict(name='A', network={**line, 'length_m': .05}, pairs=pairs)])
receipt = SavedExecutionRequest(doc.dumps()).run()
result = receipt['execution']['result']
print(f"COM {result['com_db']:.2f} dB, sigma_xt {result['sigma_xt_v']*1e3:.3f} mV")
assert receipt['execution']['status'] == 'complete' and result['evaluated'] == 12
```

같은 텍스트를 파일로 두면 CLI로 실행합니다. Touchstone 네트워크가 든
문서는 대개 CLI 기본 입력 한도 256 KiB를 넘으며, 그때 오류가 한도를 올리는
플래그를 알려 줍니다(최대 64 MiB).

```
sipi run com.json --max-input-bytes 8388608 --output result.json
```

| 블록 | 필드 | 뜻 |
|---|---|---|
| `channel` | `reference_ohms` | 단일 종단 기준 R₀ [Ω]. 모든 네트워크를 이 값으로 다시 정규화하고, 패키지의 r₀도 이 값입니다 |
| | `thru` | `network`와 `pairs`: 피해 채널 |
| | `fext`, `next` | `name`, `network`, `pairs`의 목록: 공격자에서 피해 수신기로 가는 결합 |
| `parameters` | 아래 표 | `ComParameters`의 모든 필드. 정규형 텍스트에 모두 드러남 |
| `package` | `null` 또는 아래 필드 | Annex 93A 패키지와 다이 종단 |
| `budgets` | `max_seconds` | 계산 시간 제한, (0, 3600] s |

`network`는 저장된 Touchstone(`kind: "touchstone"`, `text`, `ports`,
`port_names`) 또는 RLGC(`kind: "rlgc"`) 네트워크이며, 기준 임피던스 하나를
함께 쓰는 **단일 종단 4포트**여야 합니다. `pairs`는 포트 이름을 적습니다:
`tx: [p, n]`, `rx: [p, n]`. 공격자에서는 `tx`가 공격자의 송신 쌍, `rx`가
피해 선로의 수신 쌍입니다. 차동 S는 포트를 tx p, tx n, rx p, rx n 순서로 놓은
[[SDD11, SDD12], [SDD21, SDD22]]입니다(`LineNetwork.mixed_mode`, 기준 2R₀).
모든 공격자는 스루와 같은 주파수를 가져야 하고, 그 주파수는 0 Hz보다 커야
합니다.

`parameters`의 이름에는 단위가 붙습니다.

| JSON 이름 | `ComParameters` | | JSON 이름 | `ComParameters` |
|---|---|---|---|---|
| `bit_rate_bps` | `bit_rate` | | `tx_pre_values`, `tx_post_values` | 같음 |
| `samples_per_ui` | 같음 | | `tx_main_min` | 같음 |
| `der0` | 같음 | | `dfe_bmax` | 같음(0–32탭) |
| `amplitude_v` | `amplitude` | | `window_ui`, `pre_ui` | 같음 |
| `snr_tx_db` | 같음 | | `voltage_step_v` | `voltage_step` |
| `eta0_v2_per_hz` | `eta0` | | `band_taper` | 같음 |
| `sigma_rj_ui`, `a_dd_ui` | `sigma_rj`, `a_dd` | | `fext_amplitude_v`, `next_amplitude_v` | `fext_amplitude`, `next_amplitude` |
| `rx_filter_ratio` | 같음 | | `icn_order` | 같음 |
| `ctle_dc_gains_db` | 같음 | | `ctle_fz_hz`, `ctle_fp1_hz`, `ctle_fp2_hz` | `ctle_fz`, `ctle_fp1`, `ctle_fp2`; `null`이면 f_b/4, f_b/4, f_b |

`default_parameters()`와 `default_package()`가 Clause 93 표를 줍니다.
`package` 필드는 [TX, RX] 쌍인 `c_d_f`, `c_p_f`, `r_d_ohms`, `length_mm`와
`z_c_ohms`, `gamma0_per_mm`, `a1_per_mm_sqrt_ghz`, `a2_per_mm_ghz`,
`tau_ns_per_mm`입니다.

**크기 한도.** 문서를 읽을 때, 계산 전에 확인합니다.

| 항목 | 한도 |
|---|---|
| 네트워크당 주파수 | 2~10,000개, 0 Hz 없음 |
| 주파수 간격(공격자가 있을 때) | 고르게: (가장 큰 간격 − 가장 작은 간격) / 평균 간격이 1e-9 이하(`icn`의 규칙). 스루만이면 증가하는 어떤 격자도 됨 |
| 공격자(FEXT와 NEXT 합) | 8개 |
| 등화 설정(CTLE 이득 × `tx_ffe_grid`) | 4096개 |
| `samples_per_ui` | 4~64 |
| `window_ui` | 8192; `window_ui` × `samples_per_ui`는 262,144 이하 |
| `voltage_step_v` | 1e-5~1e-2 V |
| 진폭 | 2 V |
| `max_seconds` | (0, 3600] |
| 입력 크기 | CLI의 `--max-input-bytes`; 웹 앱은 8 MiB |

한도를 넘은 문서는 넘은 항목과 한도를 말하는 메시지와 함께 거부되며 아무것도
계산하지 않습니다. 채널이 아니라 파일 때문에 생기는 거부가 둘 있습니다. 0 Hz에서
시작하는 Touchstone 파일은 거부되므로 그 행을 빼세요(추정은 DC 값을 외삽합니다).
공격자가 있을 때 주파수를 유효숫자 6–7자리로 적은 파일은 반올림 때문에 간격이
고르지 않아(간격의 약 3e-4~3e-3) 대개 거부됩니다. 네트워크를 고른 간격의 격자로,
주파수를 전체 정밀도로 내보내세요. `max_seconds`를 넘으면 실행이 멈추고 상태는 `failed`, 오류
종류는 `EyeCancelled`이며 결과는 없습니다. Linux 컴퓨터 한 대에서 기본값은
네이티브로 약 10 s, 한도에 닿은 문서(설정 4096개, 2^18 표본 격자, 공격자 8개)는
약 41 s 걸렸습니다.

**결과.** `com_db`, `fom_db`, `signal_v`, `interference_v`, `tx_ffe`
(`pre`, `main`, `post`), `ctle_dc_gain_db`, `dfe_weights`,
`sample_offset_ui`, 잡음 항 `sigma_tx_v`, `sigma_isi_v`, `sigma_n_v`,
`sigma_jitter_rj_v`, `sigma_jitter_dd_v`, `sigma_xt_v`, 그리고 `icn_v`,
`evaluated`, `notes`. `pulse`는 표본점 8 UI 앞부터 (DFE 탭 수 + 16) UI
뒤까지의 등화된 펄스입니다(`samples_per_ui`, 표본점에 대한 `first_sample`,
`values_v`). COM이나 FOM이 무한대이면 `null`입니다.

**이 수치의 뜻.** 결과는 어디에 보이든 추정치이며 규격 적합 판정이 아닙니다.
이 문서의 합성 채널에서 SiCoPR 1.3.2와 비교하면 COM은 비교 12건(누화 없음,
패키지, 누화) 중 8건에서 0.1 dB 안으로 맞았습니다. 맞지 않은 4건은 모두
0.5 m 채널이었고, 그 채널에서 기준 도구가 등화 설정 일부를 버렸습니다.
손실이 더 큰 5건(패키지 없는 0.8 m, 그리고 12 mm·30 mm 패키지의 0.5 m와
0.8 m)은 기준 도구가 결과를 내지 않아 대조하지 못했습니다. COM이 맞는
경우에도 고른 등화 설정은 기준과 다를 수 있습니다. 문서와 웹 앱은 COM 문턱에
대한 합격·불합격을 보이지 않습니다.

**작업대에서.** 웹 앱이나 설치판에서 COM 실행은 `max_seconds`와 상관없이
작업대의 5분 한도에서도 멈춥니다. 그러면 "Calculation exceeded the
five-minute limit." 메시지가 나오고 결과는 없습니다. `sipi run`에는 `max_seconds`만
적용됩니다. 설치판은 COM 요청을 24 MiB까지 받으므로(다른 요청은 256 KiB),
8 MiB 텍스트 한도 안의 문서는 브라우저에서처럼 열립니다.

## 한계

- NRZ(L = 2)만 지원합니다. PAM4, 비동기 누화, ERL은 없습니다. 패키지는
  Clause 93의 선로 하나짜리 형태이고, 보드 모델(z_bp)과 다구간 패키지는
  없습니다. Clause 162 이후 COM 기능(802.3ck g_DC_HP, 긴 FFE, 떠 있는 DFE)도
  모델링하지 않습니다.
- 이 추정은 적합성 판정이 아닙니다. 같은 매개변수에서 채널끼리 비교하는 데
  쓰세요.
- 저장 문서는 4포트 Touchstone 또는 RLGC 네트워크만 받고(필드 추출 없음,
  남는 포트 없음), 위 크기 한도를 넘는 입력은 일부만 계산하지 않고 거부합니다.
- 탐색은 `ctle_dc_gains_db` × `tx_ffe_grid` 전체를 돌고, `max_seconds`를
  넘거나 `should_stop()`이 True를 돌려주면 멈춥니다(`EyeCancelled`).

[비트 아이와 통계 아이](eye_diagram.md) · [시간 영역 엔진](eye_engine.md) · [네트워크](network.md)
