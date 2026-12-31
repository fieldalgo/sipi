# 저장 아이 해석 `sipi.eye/1`

[English](../../../../../packages/sipi/eye_document.md)

`sipi.eye/1`은 NRZ 또는 PAM4 아이 해석 하나를 저장합니다: 네트워크, 단자 구동·관측·종단,
송수신 등화, 시간 격자, 계산할 아이. `sipi validate`·`sipi run`([명령](cli.md)),
`normalize_saved`/`execute_saved`, `SavedExecutionRequest`가 다른 저장 스키마와
똑같이 받습니다. 문서는 [시간 영역 엔진](eye_engine.md)과
[비트·통계 아이](eye_diagram.md)를 호출합니다. 그 Python 함수들은 계속 실험이며
`sipi`에서 내보내지 않고, 이 문서 경로가 아이를 저장하고 실행하는 지원 방법입니다.

## 필드

정규 형태에서는 모든 필드가 명시됩니다(`null`이면 선택 단계를 끕니다). JSON
이름에 단위가 붙고, Python 열은 각 필드가 되는 실험 함수의 SI 인자입니다.

| 구역 | JSON 필드 | 의미·단위 | Python 인자 |
|---|---|---|---|
| `network` | `sipi.circuit/1` 네트워크 객체 | `rlgc`, `touchstone`, `lumped-network`, `transmission-line`, `volume-line`, `network-transform`, `network-assembly`(새 중첩 버전 포함); 단일 종단 포트 | `LineNetwork` |
| `signal` | `bit_rate_bps` | 비트율[bit/s], UI당 1비트 | `unit_interval = 1/bit_rate_bps` |
| | `modulation` | `"nrz"` 또는 `"pam4"` | NRZ 또는 PAM4 함수 |
| | `pam4` | PAM4에서만(NRZ에는 없음): `{"inner_level"}` (0, 1), 1/3이면 등간격; 공격자도 같은 변조 | `inner_level` |
| | `samples_per_ui` | 2..64 | `samples_per_ui` |
| | `pattern` | `{"kind": "prbs", "order": 7..31, "bits": null 또는 개수}` 또는 `{"kind": "bits", "bits": "0110..."}`, 최대 2^20 비트 | `prbs(order, bits)` |
| | `swing_v` | 소스 기전력 peak-to-peak[V], 기호는 `+-swing_v/2` | `amplitude = swing_v/2` |
| `link` | `drive`, `observe` | 포트 이름별 실수 기전력·전압 가중치 | `drive`, `observe` |
| | `terminations_ohms` | 모든 포트, 유한 수동[ohm], 소스 임피던스이기도 함 | `terminations` |
| | `aggressors` | `[{"name", "drive", "pattern", "offset_ui", "swing_v"}]`, offset은 정수 표본 | `Aggressor(pulse, bits, offset, swing_v/2)` |
| | 공격자 `bit_rate_bps` | 선택, 쓸 때만 존재: 공격자 자체 비트율. 그러면 `offset_ui`(임의 실수, 피해선의 UI)부터 비동기로 흐르며, 피해선과 같은 UI당 표본 수와 같은 창·앞 창 시간의 격자를 씁니다 | `AsyncAggressor` |
| | 공격자 `edge_jitter` | 선택, 쓸 때만 존재: `tx.edge_jitter`와 같은 `{"rj_ui", "dj_ui", "sj_ui", "sj_frequency_hz", "seed"}`, 공격자의 UI와 비트율 기준; `tx.edge_jitter` 필요; 레인마다 다른 seed; 한 번의 추출이므로 seed를 비교 ([공격자 지터](#공격자-지터)) | 에지 지터 아이 |
| | 공격자 `timing_jitter` | 선택, 쓸 때만 존재: `{"rj_ui", "dj_ui", "sj_ui"}`, 각각 0..1 [UI]; `statistical_eye` 필요 ([공격자 지터](#공격자-지터)) | `Aggressor(..., timing_jitter=(rj, dj, sj))` |
| `tx` | `model` | `"builtin"` | |
| | `rise` | `{"kind": "gaussian", "t20_80_s"}`[s] | `gaussian_limit(f, t20_80)` |
| | `ffe` | `null` 또는 `{"taps": [...], "main"}`(탭 1..64) | `tx_ffe` |
| | `edge_jitter` | 선택, 쓸 때만 존재: `{"rj_ui", "dj_ui", "sj_ui", "sj_frequency_hz", "seed"}` | `edge_jitter_waveform` |
| `rx` | `ctle` | `null` 또는 `{"dc_gain_db", "fz_hz", "fp1_hz", "fp2_hz"}`. 선택 `"dc_gain2_db"`와 `"f_lf_hz"`(함께만)는 저주파 극·영점 쌍을 더함 | `ctle_spectrum` |
| | `dfe` | `null` 또는 `{"taps": n, "phase": "main-cursor"}`, 가중치는 주 커서 위상의 후행 커서. 선택 `"limit"`: 수 하나 또는 `taps`개(0 이상), 주 커서 기준 각 가중치 상한(b_max). `dfe_taps` 탐색 목록과 함께면 수 하나여야 함 | `dfe_taps`, `dfe_limit` |
| `time_domain` | `window_ui`, `pre_ui` | 변환 주기와 t = 0 이전 부분[UI] | `TimeGrid` |
| | `post_cursors` | 사용할 후행 커서 0..1000 | `post_cursors` |
| | `dc` | 데이터에 0 Hz가 있으면 `"given"`, 없으면 `"extrapolate"`, 중첩 모델을 0 Hz에서 평가하려면 `"model"`([`dc` 고르기](#dc-고르기)) | `dc` |
| | `band_taper` | 데이터 대역의 raised-cosine 비율 [0, 1) | `band_taper` |
| | `causality`, `passivity` | `"report"`만, 보정 없음 | |
| `analysis` | `bit_eye` | `null` 또는 `{"voltage_bins": 2..1024, "block_bits"}` | `bit_eye` |
| | `statistical_eye` | `null` 또는 `{"target_ber", "noise_sigma_v", "rj_ui", "dj_ui", "sj_ui", "voltage_bins", "isi_oversample"}` | `statistical_eye` |
| | `mask` | 선택, 쓸 때만 존재: `{"shape": {"kind": "hexagon", "width_ui", "height_v", "flat_ui"} 또는 {"kind": "polygon", "points": [[ui, v], ...]}, "centre_ui"}`, 요청한 모든 아이에 적용 | `EyeMask`, `mask_centre_ui` |
| | `equalization_search` | 선택, 쓸 때만 존재: `{"ctle_dc_gain_db": [..] 또는 null, "ffe": [{"taps", "main"}, ...] 또는 null, "objective": "peak-distortion" 또는 "statistical"}`. 이득 목록은 `rx.ctle`, 통계 목적은 `statistical_eye`가 필요하고 후보는 최대 256개. 공격자는 후보마다 다시 등화되어(모든 레인이 CTLE·FFE 공유) 누화가 목적에 들어감. 선택 목록 `"ctle_dc_gain2_db"`, `"ctle_fz_hz"`, `"ctle_fp1_hz"`, `"ctle_fp2_hz"`(모두 `rx.ctle` 필요, 첫째는 두 번째 형태 필요)는 이득 목록과 함께 CTLE를 격자로 탐색하고(반복 순서: gain, gain2, fz, fp1, fp2, 그다음 FFE), `"dfe_taps"`(0..`post_cursors`, 가장 안쪽)는 DFE를 탐색함. 256 상한은 모든 목록 길이의 곱으로 셈. 최적 설정이 모든 아이의 CTLE, FFE, DFE를 대신함 | `search_equalization` |
| `budgets` | `max_waveform_samples` | 최대 2^25, `bits*samples_per_ui`와 `window_ui*samples_per_ui`가 들어가야 함 | |
| | `max_seconds` | (0, 3600], 해석 시작부터 잼(추출 포함), 비트 블록·통계 위상 사이에서 확인 | `max_seconds` |

## 검증과 예산

파싱은 메시하거나 전계를 풀지 않습니다. 중복 키, 유한하지 않은 수, 모르거나 빠진
필드, 수 자리의 불리언, 모르는 포트, 데이터와 맞지 않는 `dc`, 정수 표본이 아닌
공격자 offset, `post_cursors`를 넘는 DFE 탭을 거부합니다. 계산 전에 파형 표본
예산과 아이 함수 상한을 확인합니다. 공통 실행에서 전계 추출 네트워크
(`transmission-line`, `volume-line`, 변환, 조립)는 메시 전에 주파수 수가
`max_evaluations` 안이어야 합니다. 정규 형태(정렬 키, 두 칸 들여쓰기, 수는 float)는
바이트 단위로 왕복합니다.

`max_seconds`는 비트 블록이나 통계 위상 사이에서 실행을 멈춥니다. 그러면 실행은
`status: "failed"`, `error.type: "EyeCancelled"`이고 `sipi run`은 종료 코드 1입니다.

## 송신 에지 지터

`tx.edge_jitter`가 있으면 패턴 한 주기 전체의 수신 파형을 에지마다 정확히(에지별 스펙트럼
위상) 옮겨 만들고 `edge_jitter_eye`를 보고합니다. 기호 k로 들어가는 에지는
`rj_ui*z_k + dj_ui/2*s_k + sj_ui*sin(2 pi sj_frequency_hz k/bit_rate_bps)` UI만큼
움직이며, `z_k`는 `numpy.random.default_rng(seed).standard_normal(n)`, 이어서 같은
생성기의 `s_k = 2*rng.integers(0, 2, n) - 1`입니다. 같은 seed는 같은 아이를 줍니다. FFE는
기호 준위에 적용하고 DFE 가중치는 다른 아이와 같습니다. 동기 공격자는 같은 패턴 주기
격자에 정확히 중첩하며(피해선 패턴 한 주기가 정상 상태가 되도록 피해선의 기호 수가 공격자
기호 수의 배수여야 함), 자유 진행 공격자(`bit_rate_bps`)는 비트 아이처럼 피해선 표본
시각에서 계산합니다. 공격자는 자기 `edge_jitter`가 있을 때만 자기 에지를 옮깁니다
([공격자 지터](#공격자-지터)).
비용은 (기호 수) x (기호 수 x samples_per_ui / 2) 지수 함수이고 작업 전에 2^30으로
제한합니다(PRBS7–PRBS11은 되고 PRBS15는 안 됨).

이는 통계 아이의 `rj_ui`/`dj_ui`/`sj_ui`와 다릅니다. 그쪽은 수신 표본화 순간을 옮기므로
파형의 모든 표본이 함께 움직이고 BER 지도를 위상 이동에 대해 평균합니다. 에지 지터는
송신 천이를 하나씩 옮기므로 채널이 이를 걸러 내고, 효과가 패턴과 펄스 모양에 따라
달라집니다. 지터가 없으면 `window_ui`가 패턴 길이와 같을 때 에지 지터 아이는 비트 아이와
같습니다.

## 공격자 지터

공격자는 피해선과 같은 두 가지 지터를 가질 수 있고, 각각 한 아이가 씁니다. 레인마다 지터는
피해선과 다른 모든 레인의 지터와 독립입니다. 레인 사이에 공유된 지터(공통 클록)는
모델링하지 않습니다.

- `edge_jitter`는 에지 지터 아이에서 공격자 자신의 송신 에지를 옮깁니다. 피해선과 똑같이
  `numpy.random.default_rng(seed)`에서 뽑으며, 공격자의 UI와 비트율을 씁니다. 동기 공격자의
  에지는 공유된 패턴 주기 격자에서 스펙트럼 위상으로 움직입니다. 자유 진행 공격자의 파형은
  옮겨진 에지의 계단 응답 합이며, 자기 격자에서 선형 보간해 피해선 표본 시각에서 계산합니다.
  추출은 피해선 주기에 닿을 수 있는 가장 이른 에지부터 차례로 합니다. 두 레인(피해선 포함)의
  seed가 같으면 지터가 똑같이 뽑히므로 거부합니다. `tx.edge_jitter`가 없으면 에지 지터 아이가
  없으므로 거부합니다. 값이 모두 0인 `tx.edge_jitter`는 지터 없는 피해선입니다.
  `edge_jitter_eye`는 패턴 한 주기에 대한 한 번의 추출입니다. 자유 진행 공격자는 천이가 이미
  피해선 UI 전체에 흩어져 있으므로, 그 지터가 seed에 따라 측정한 아이를 열 수도 닫을 수도
  있습니다. RJ 0.05 UI에서 seed 30개로 보면 NRZ 높이가 -10에서 +15 mV까지 움직였고 그중
  16개에서 낮아졌습니다. 여러 seed를 비교하고, 높이 하나를 한계로 읽지 마십시오.
  seed에 대해 평균하면 지터가 공격자 누화를 조금 매끄럽게 하므로 평균 높이가 약간 오를 수
  있습니다(PAM4 예에서 RJ 0.15 UI일 때 약 1–2 mV). seed 사이 흩어짐보다 훨씬 작습니다.
- `timing_jitter`는 피해선 표본 클록에 대한 그 레인의 시각이며 펄스 한 길이 동안 일정합니다.
  송신 지터의 저주파 부분입니다. 통계 아이는 자기 `rj_ui`/`dj_ui`/`sj_ui`와 같은 커널(정수 표본
  이동)로 씁니다. 피해선 위상마다 동기 공격자의 ISI 분포는 offset을 각 이동만큼 옮긴 분포의
  커널 가중 혼합입니다. 자유 진행 공격자는 위상이 이미 UI 위에서 균일하므로 `timing_jitter`가
  효과가 없습니다. `statistical_eye`가 없으면 거부합니다.

비트 아이와 최대 왜곡에는 어느 레인에도 지터가 없습니다. 통계 아이의 에지마다(고주파) 공격자
지터는 모델링하지 않습니다. 옮겨진 에지가 이웃 기호를 묶어 정확한 분포에 이전 기호와 에지
이동에 대한 트렐리스가 필요하기 때문입니다. 이 필드가 있는 공격자마다 `diagnostics.notes`에
그 필드를 쓰는 아이 또는 효과가 없다는 메모가 들어갑니다.

## 결과

파이썬에서 `EyeDocument.loads(text).analyze()`는 모든 단계(망, 격자, 펄스, 커서, 아이)를 담은
`EyeResult`를 돌려주며, 그 `to_dict()`가 아래 `result`입니다. `EyeDocument`, `EyeResult`,
`EyeCancelled`는 `sipi`에서 내보냅니다.

`result`에는 다음이 있습니다.

- `grid`: `unit_interval_s`, `dt_s`, `samples_per_ui`, `window_ui`, `pre_ui`, `nyquist_hz`
- `diagnostics`: `passivity_max_sigma`, `reciprocity_max`, `dc_value`,
  `dc_method`, `fitted_delay_s`, `data_band_hz`, `nyquist_hz`,
  `band_edge_fraction`, `precursor_energy_fraction`, `precursor_area_fraction`,
  `window_tail_energy_fraction`, `terminal_condition_max`, `max_abs_scd21`·
  `max_abs_sdc21`(`near:a, near:b, far:a, far:b`로 이름 붙은 4포트 쌍일 때만, 아니면
  `null`), `corrections_applied`(항상 비어 있음, 보정 없음), `notes`, `warnings`
- `pulse`: `time_s`, `response_v_per_v`(FFE 후), `main_cursor_index`, 주 위상 `cursors`
- `peak_distortion`, `bit_eye`(`histogram`, `voltage_edges_v` 포함),
  `statistical_eye`(`phase_ui` x `voltage_v`의 `ber` 지도 포함): 각각 위상별 높이
  또는 BER 지도, 최적 위상, 높이[V], 폭[UI], 사용한 DFE 가중치[V]. `aggressors`는
  공격자 이름 목록입니다.
- PAM4에서는 `peak_distortion`·`bit_eye`에 `eyes`(아래·가운데·위, 각각 NRZ 지표
  필드)가 있고 비트 아이에 `symbols`·`levels_v`가 더해지며, `statistical_eye`에는
  `ber[eye][phase][voltage]`(문턱별 Gray 부호 비트 오류율), `target_ber`에서의 최적
  위상·높이·폭을 담은 `eyes`, `levels_v`가 있습니다. NRZ 문서와 결과는 바뀌지 않습니다.
- `analysis.equalization_search`가 있으면 `equalization_search`에 평가 순서대로 모든
  후보(`ctle_dc_gain_db`, `ffe_taps`, `ffe_main`, `height_v`, `width_ui`)와 다른 아이가 쓴
  설정의 `best` 번호가 있습니다. 저장 입력은 원래 값을 유지합니다. 영점·극·두 번째 형태를
  탐색하면 후보마다 `ctle` 전체가, DFE를 탐색하면 `dfe_taps`가 더해집니다.
- `analysis.mask`가 있으면 `bit_eye`·`statistical_eye`에 `mask`(NRZ) 또는
  `masks`(PAM4)가 더해집니다: `centre_phase_ui`, `centre_v`, `violations`(통계 아이는
  `null`), `margin_v`, `passed`.
- `tx.edge_jitter`가 있으면 `edge_jitter_eye`에 `eyes`(NRZ 하나, PAM4 셋, 각각 지표
  필드), `symbols`, `rms_jitter_ui`, `peak_jitter_ui`, `method: "exact-edge-phase"`가 있고,
  없으면 이 키가 없습니다.

`band_edge_fraction`은 대역 테이퍼가 시작하는 곳에서 성형된 전달 함수 크기를
최댓값으로 나눈 값입니다. 1e-3을 넘으면 대역 끝이 창 전체에 울린다고 경고합니다.
20 GHz에서 잘린 30 ps 가우스는 0.16-0.18이었고 창 꼬리 에너지가 1.5e-8이었습니다.
같은 쌍을 격자 위에서 계산하면 5e-25, 50 GHz까지 데이터가 있으면 8.8e-7입니다.

`dc: "extrapolate"`에서 첫 주파수 f0가 기호율의 0.02(`EXTRAPOLATED_BAND_WARNING`)를
넘으면, [0, f0]가 측정이 아니라 외삽이며 대역 통과 자료는 기저대역 채널을 나타내지
못한다는 경고를 더합니다. 결과의 다른 부분은 바뀌지 않습니다. 임계값과 측정은
[엔진 문서](eye_engine.md)에 있습니다.

## `dc` 고르기

- 모델 네트워크에는 `"model"`: 중첩 모델을 0 Hz에서도 평가하고(주파수 하나 추가,
  `max_evaluations`에 셈) 그 표본을 주어진 값처럼 씁니다. `rlgc`, `lumped-network`,
  `volume-line`(정확한 DC 분기가 있는 전류 확산: 유한 두께 DC 저항과 DC 인덕턴스),
  `perfect` 도체 전송 선로, ideal junction, 그리고 이들로 만든 변환·조립에서 됩니다.
  그 밖은 계산 전에 경로와 이유를 밝혀 거절합니다. 목록이 이미 0 Hz로 시작하면
  `"given"`과 결과가 같습니다.
- 0 Hz 표본이 있는 자료에는 `"given"`.
- 0 Hz가 없는 측정 자료에는 `"extrapolate"`. DC는 처음 두 표본 실수부의 짝함수
  맞춤으로 구하며([엔진](eye_engine.md)), 믿을 수 없거나 잘렸을 때 메모가 알립니다.

표면 임피던스 도체(`surface`, `surface-boundaries`, `surface-faces`, 모든 거칠기)에는
DC가 없습니다. Rs는 0에서 sqrt(f)로 자라고 내부 인덕턴스는 1/sqrt(f)로 끝없이 커지며,
표피 깊이 검사가 35 um 구리를 약 90 MHz 아래에서 이미 거절합니다. 이런 선로는
`"model"`이 거절하고, `"extrapolate"`에서는 메모가 대안을 알려 줍니다. 시간 영역 결과에
정확한 DC가 필요하면 같은 단면의 `volume-line`이나 0 Hz 표본이 있는 자료를 쓰십시오.
표면 도체의 DC 모델(0 Hz와 표피 효과 구간 연결)은 후속 후보이며 이번 배포에는 없습니다.

실제 입력 표의 결합 마이크로스트립을 `volume-line`으로 잰 값(트레이스 0.12 mm, 간격
0.15 mm, 구리 35 um, tan(delta) 0, 상자 1.5 mm, 5 cm; 금속 메시 1.4 um라 대역은
1 GHz까지), 500 Mb/s, 상승 1.2 ns, 128 UI 창, 차동 근단 TDR:

| 자료 | `dc` | 아이 DC 전달 | 아이 precursor 면적 | TDR 끝값 | 실행 시간 |
|---|---|---|---|---|---|
| 40 MHz..1 GHz, 주파수 25개 | extrapolate | 0.498086(-8.9e-4) | 2.2e-4 | 0.00384(+1.8e-3) | 46 s |
| | model | 0.498976 | 1.8e-4 | 0.00205 | 45 s |
| 100 MHz..1 GHz, 주파수 10개 | extrapolate | 0.496998(-2.0e-3), DC 신뢰 불가 메모 | 5.2e-5 | 0.00607(+4.0e-3) | 25 s |
| | model | 0.498976 | 5.6e-4 | 0.00205 | 25 s |

모델의 DC는 자료가 어디서 시작하든 같습니다. 외삽한 DC 반사는 실제의 1.9배와 3배였습니다.
0 Hz 풀이 추가 비용은 약 1.4 s(확산 1회, 정전용량 1회)로 여기서는 실행 간 잡음 안입니다.
`"model"`이 precursor 경고를 없애지는 않습니다. 남은 precursor는 첫 자료 구간의 선형
보간에서 오며, 100 MHz 자료에서는 정확한 DC를 100 MHz와 직선으로 이어 오히려 커졌습니다
(5.2e-5에서 5.6e-4). 저주파 응답이 빨리 변하면 DC 근처도 촘촘히 표본하십시오.

## 예

```python
import json
import numpy as np
from sipi.eye_document import EyeDocument
from sipi.execution import execute_saved

network = dict(kind='rlgc', frequency_hz=(np.arange(1, 1001)*50e6).tolist(),
               R=[[8., 1.], [1., 8.]], L=[[300e-9, 60e-9], [60e-9, 300e-9]],
               G=[[1e-3, -1e-4], [-1e-4, 1e-3]], C=[[110e-12, -20e-12], [-20e-12, 110e-12]],
               length_m=0.1, reference_ohms=50., names=['p', 'n'])
doc = EyeDocument(network,
    signal=dict(bit_rate_bps=10e9, modulation='nrz', samples_per_ui=16,
                pattern=dict(kind='prbs', order=9, bits=None), swing_v=0.8),
    link=dict(drive={'near:p': 0.5, 'near:n': -0.5}, observe={'far:p': 1., 'far:n': -1.},
              terminations_ohms={'near:p': 50., 'near:n': 50., 'far:p': 50., 'far:n': 50.},
              aggressors=[]),
    tx=dict(model='builtin', rise=dict(kind='gaussian', t20_80_s=30e-12), ffe=None),
    rx=dict(ctle=dict(dc_gain_db=-3., fz_hz=2e9, fp1_hz=8e9, fp2_hz=20e9),
            dfe=dict(taps=2, phase='main-cursor')),
    time_domain=dict(window_ui=64, pre_ui=4, post_cursors=50, dc='extrapolate',
                     band_taper=0.1, causality='report', passivity='report'),
    analysis=dict(bit_eye=dict(voltage_bins=128, block_bits=4096),
                  statistical_eye=dict(target_ber=1e-12, noise_sigma_v=1e-3, rj_ui=0.01,
                                       dj_ui=0.05, sj_ui=0., voltage_bins=256,
                                       isi_oversample=16)),
    budgets=dict(max_waveform_samples=2**20, max_seconds=30.))
text = doc.dumps()                          # canonical sipi.eye/1 JSON
output = execute_saved(text)                # the same path as `sipi run`
result = output['result']
print(output['status'], result['bit_eye']['height_v'], result['statistical_eye']['width_ui'])
# complete, about 0.628 V and 0.50 UI; result['diagnostics']['warnings'] == []
```

`text`를 `eye.json`에 쓴 뒤:

```sh
sipi validate eye.json --output canonical.json
sipi run eye.json --output receipt.json
```

## 검증

`tests/sipi/test_eye_document.py`: 바이트 동일 왕복과 등록, 계산 전에 거부되는
엄격성 사례 34개와 중복 키·NaN, 메시를 금지한 채 검증되고 메시 전에 `max_evaluations`로 주파수
수가 거부되는 `transmission-line` 네트워크, 실험 함수로 쓴 같은 계산과 비트 단위로
같은 실행 결과(공격자 유무), 이름 붙은 쌍에서만 보고되는 모드 변환, 대역 끝 경고,
요청 영수증·`sipi run`/`validate`·시간 예산. 레지스트리 전체 시험(CLI 검증, 요청,
기록, 프로젝트)에도 아이 문서가 들어갑니다.

## 실제 입력

Linux(4코어, Python 3.13, numpy 2.5.3, scipy 1.18.1)에서 결합 마이크로스트립
(`coupled_microstrip`, 트레이스 0.12 mm, 간격 0.15 mm, 기판 0.1 mm, eps_r 3.7, 구리 35 um,
5 cm), 패널 전류 `transmission-line/8`, 16 Gb/s, UI당 32 표본, PRBS9, 128 UI 창으로 잰 값:

| 네트워크 | 실행 시간 | 경고 | 원인 |
|---|---|---|---|
| 전계 선로, 거친 구리, tan(delta) 0.01, 주파수 32개 0.2-25 GHz, 상승 25 ps | 18 s | precursor 5.6e-4, 꼬리 2.9e-7, 대역 끝 0.083; DC 신뢰 불가 메모 | 25 ps 상승에 25 GHz 데이터, 0.8 GHz 간격, 일정 손실 탄젠트 |
| 전계 선로, 완전 도체, tan(delta) 0, 0.05 GHz부터 주파수 32개, 45 ps | 17 s | 꼬리 2.3e-7(precursor 8.6e-5), 거친 간격·DC 신뢰 불가 메모 | 0.8 GHz 간격이 반사 물결을 충분히 표본하지 못함 |
| 같은 경우 주파수 128개 | 59 s | 없음(1.9e-6, 4.2e-12) | |
| 거친 구리, tan(delta) 0, 0.2 GHz부터 주파수 125개, 45 ps | 58 s | precursor 1.6e-4, 꼬리 2.0e-8; DC 신뢰 불가 메모 | 표면(sqrt f) 도체 손실은 DC 근처에서 f의 짝함수가 아니라 DC 맞춤이 놓침(아래) |
| tan(delta) 0.01 선로를 SIPI가 쓴 .s4p(85 kB) | 0.23 s | precursor 1.0e-4, DC 신뢰 불가 메모 | 일정 손실 탄젠트: 비인과, 올바르게 경고 |
| network-assembly: 그 .s4p + 5 cm RLGC 쌍 | 0.45 s | 없음(4.1e-5, 4.8e-9) | |

실행 시간은 처음 잰 값입니다. 진단은 DC 외삽 규칙을 바꾼 뒤(`eye_engine`) 다시 쟀습니다.
이전의 크기 선형 규칙에서는 각 행이 precursor 7.8e-4 / 꼬리 2.5e-7, 9.3e-5 / 2.3e-7,
5.3e-6 / 1.8e-11, 1.8e-5 / 1.4e-10(경고 없음), 3.2e-4 / 1.3e-8, 3.1e-4 / 5.8e-8이었습니다.
거친 구리 행은 나빠졌습니다. sqrt(f) 저항은 0 Hz에서 짝 전개가 없어, R = R0 + Rs sqrt(f)인
닫힌 답 선로에서 두 규칙 모두 DC를 1e-3~5e-2 놓쳤고 짝함수 맞춤이 약 1.4배 더 놓쳤습니다.
이런 채널에는 0 Hz 데이터(DC 저항)를 주십시오.

전계 추출이 대부분을 차지하고(여기서는 주파수당 약 0.47 s) 아이 자체는 1초보다 훨씬
짧습니다. `budgets.max_seconds`는 해석 시작부터 재며 추출 시간을 포함합니다. 기본
`max_input_bytes`(262144)보다 큰 Touchstone 텍스트는 더 큰 한도가 필요합니다
(`execute_saved(..., max_input_bytes=...)`, `sipi run --max-input-bytes`). 아이 해석에는
일정 손실 탄젠트 대신 인과 분산이 있는 유전체 모델(예: Debye), 반사 물결당 4표본 이상
촘촘한 데이터, 상승 필터가 충분히 줄어든 데이터 대역을 쓰십시오.

## 성능

아이 단계만(채널은 이미 재표본), 같은 스크립트를 네이티브와 Node 22의 Pyodide 0.29.5
(numpy 2.2.5, scipy 1.14.1)에서 두 번 실행한 최솟값, 최대 메모리는 `tracemalloc`:

| 사례 | 네이티브 | 최대 | Pyodide | 배율 |
|---|---|---|---|---|
| NRZ 비트 아이, PRBS15, UI당 32 표본, 후행 커서 100, DFE 2 | 0.049 s | 11.8 MB | 0.079 s | 1.6 |
| NRZ 통계, 후행 커서 300, 512칸, RJ/DJ | 0.076 s | 4.7 MB | 0.143 s | 1.9 |
| PAM4 비트 아이, PRBS15(기호 32767) | 0.049 s | 11.7 MB | 0.087 s | 1.8 |
| PAM4 통계, 후행 커서 100, 512칸 | 0.54 s | 11.0 MB | 0.79 s | 1.5 |
| 정확 에지 지터, PRBS9(기호 511) | 0.10 s | 42.5 MB | 0.12 s | 1.2 |
| 정확 에지 지터, PRBS11(기호 2047) | 1.84 s | 44.2 MB | 1.83 s | 1.0 |
| 등화 탐색, 후보 64, 최악 목적 | 0.021 s | 0.45 MB | 0.046 s | 2.2 |
| 정확 에지 지터, PRBS9, 동기 공격자 | 0.11 s | 42.5 MB | 0.13 s | 1.2 |
| 정확 에지 지터, PRBS9, 자유 진행 공격자(속도 0.77배) | 0.12 s | 42.5 MB | 0.13 s | 1.1 |
| 등화 탐색, 후보 64, 공격자 포함 | 0.11 s | 0.53 MB | 0.23 s | 2.1 |
| NRZ 비트 아이, PRBS15, 비볼록(I-beam) 마스크 | 0.072 s | 13.3 MB | 0.129 s | 1.8 |
| NRZ 비트 아이, 2^20 비트(1단계 측정) | 1.8 s | 21 MB | | |

통계 비용은 무시할 수 없는 커서 수와 촘촘한 ISI 격자에, 에지 지터 비용은 기호 수의 제곱에
비례합니다. 한 컨테이너에서 잰 값이며 비용 등급의 길잡이이지 보장이 아닙니다.

## 조합

(가) 정의가 분명하고 전수 열거·닫힌 답·독립 경로로 확인함, (나) 모델 선택이 필요함,
(다) 비용 예산 밖으로 나눕니다. (가)는 지원하고 (나)·(다)는 작업 전에 이유를 담은
메시지로 거부합니다.

| 조합 | 분류 | 상태 | 확인 또는 메시지 |
|---|---|---|---|
| 동기 공격자와 `tx.edge_jitter` | 가 | 지원, 피해선의 기호 수가 공격자 기호 수의 배수여야 함 | 지터 0이면 공격자 포함 비트 아이와 같음(1e-15 수준) |
| 자유 진행 공격자와 `tx.edge_jitter` | 가 | 지원 | 지터 0이면 비트 아이와 같음; RJ가 있으면 닫힌 형태 계단·상자와 1.4e-4 V 이내(공격자 보간) |
| 공격자와 `equalization_search` | 가 | 지원, 후보마다 공격자 재등화 | 각 후보가 그 설정을 적어 넣은 문서와 정확히 같음 |
| 비볼록(단순 다각형) 마스크 | 가 | 지원, 짝홀 규칙 | 위반 수가 광선 투사와 같음, 여유 1e-12 |
| 에지 지터가 있고 피해선의 기호 수가 공격자 기호 수의 배수가 아닌 동기 공격자 | 나 | 거부 | 피해선 패턴 한 주기에서 정상 상태가 성립하지 않음; 공격자 패턴을 반복·단축하거나 `bit_rate_bps`를 지정 |
| 동기 공격자 `timing_jitter` | 가 | 지원, 통계 아이 | offset 이동에 대한 혼합을 전수 열거한 값과 같음; 몬테카를로 99.9 % 구간 안 |
| 자유 진행 공격자 `timing_jitter` | 가 | 받되 효과 없음(위상이 이미 균일), 결과에 메모 | 통계 아이가 비트까지 같음 |
| 공격자 `edge_jitter`(동기·자유 진행) | 가 | 지원, 에지 지터 아이 | 직접 조합과 같음; 자유 진행은 닫힌 형태 계단과 계단 보간 한계 안 |
| `tx.edge_jitter` 없는 공격자 `edge_jitter`, `statistical_eye` 없는 `timing_jitter` | 나 | 거부 | 쓰는 아이가 없음 |
| 두 레인의 같은 `edge_jitter` seed, 레인 사이 공유 지터 | 나 | 거부 | 레인이 독립이 아님; 레인마다 다른 seed |
| 통계 아이의 에지마다 공격자 지터 | 나 | 모델링하지 않음 | 이전 기호와 에지 이동에 대한 트렐리스 필요 |
| `rx.ctle` 없는 CTLE 이득 탐색 | 나 | 거부 | fz/fp1/fp2 필요 |
| CTLE 영점·극 또는 DFE 탭 수 탐색 | 가 | 지원, 각 후보가 그 설정을 적어 넣은 문서와 정확히 같음 | 격자 탐색, 후보 최대 256개 |
| DFE 탭 크기 한계, 적응 등화, CDR, COM, IBIS-AMI | - | 모형 없음 | 이 모듈 범위 밖 |
| `statistical_eye` 없는 통계 목적 | 나 | 거부 | 잡음·지터·목표 BER 필요 |
| 아이 없는 마스크 | 나 | 거부 | 판정 대상 없음 |
| 에지-주파수 항 2^30 초과 에지 지터(PRBS15) | 다 | 작업 전 거부 | 더 짧은 패턴 |
| 자기 교차 마스크, 구멍 있는 마스크 | - | 거부 | 중심을 품는 단순 다각형 하나 |

## 상태

저장 문서 `sipi.eye/1`(`EyeDocument`, `EyeResult`, `EyeCancelled`)과 아래 안정 함수, 그 결과 형이
지원 인터페이스이며 `sipi`에서 내보냅니다. 다른 Python 이름(PAM4 함수, 누화 레인, 에지 지터, 등화
탐색)은 각 모듈에서 실험 단계로 남고, 그 승격은 별도 결정입니다.

- **동작·이름이 안정적(`sipi`에서 내보냄):** `TimeGrid`(`from_bit_rate` 포함), `terminated_transfer`,
  `resample_transfer`(`dc`, `band_taper`), `gaussian_limit`, `pulse_response`,
  `impulse_response`, `network_diagnostics`, `causality_report`, `mode_conversion`, `prbs`,
  `cursors`, `bit_eye`, `peak_distortion`, `statistical_eye`, `tx_ffe`, `ctle_spectrum`,
  `EyeMask`, 그리고 `sipi.eye/1`의 필드와 결과 키.
- **바뀔 수 있음:** 측정 채널이 늘면 경고 임계값(`PRECURSOR_AREA_WARNING`,
  `WINDOW_TAIL_WARNING`, `BAND_EDGE_WARNING`, `EXTRAPOLATED_BAND_WARNING`), `isi_oversample` 기본값, `AsyncAggressor`
  비트 아이 보간(선형, 2차), `search_equalization`의 호출 가능 객체 인터페이스, UI 단위만
  받는 `edge_jitter_waveform`의 지터, 결과 데이터클래스의 선택 필드(`mask`/`masks`).
- **이름:** PAM4 함수 이름은 그대로 두고, NRZ 결과도 `eyes`(아이 하나)로 같은 방식으로
  읽습니다. `load_network`가 `network_input`을 대신하며, 옛 이름은 경고를 내고 지금부터
  두 번째로 나오는 출시에서 지웁니다. 에지 지터 함수는 `sipi.eye_diagram`에 있고, 옛 모듈
  `sipi.eye_edge_jitter`는 다시 내보내기만 하며 경고를 냅니다. `mask_centre_ui`가 쓰는
  저장소의 영국식 철자(`centre`)는 그대로입니다.

[비트·통계 아이](eye_diagram.md) · [시간 영역 엔진](eye_engine.md) · [명령](cli.md)
