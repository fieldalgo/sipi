# 저장 아이 해석 `sipi.eye/1`

[English](../../../../../packages/sipi/eye_document.md)

`sipi.eye/1`은 NRZ 아이 해석 하나를 저장합니다: 네트워크, 단자 구동·관측·종단,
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
| | 공격자 `bit_rate_bps` | 선택, 쓸 때만 존재: 공격자 자체 비트율. 그러면 `offset_ui`(임의 실수, 희생 UI)부터 비동기로 흐르며, 희생과 같은 UI당 표본 수와 같은 창·앞 창 시간의 격자를 씁니다 | `AsyncAggressor` |
| `tx` | `model` | `"builtin"` | |
| | `rise` | `{"kind": "gaussian", "t20_80_s"}`[s] | `gaussian_limit(f, t20_80)` |
| | `ffe` | `null` 또는 `{"taps": [...], "main"}`(탭 1..64) | `tx_ffe` |
| | `edge_jitter` | 선택, 쓸 때만 존재: `{"rj_ui", "dj_ui", "sj_ui", "sj_frequency_hz", "seed"}` | `edge_jitter_waveform` |
| `rx` | `ctle` | `null` 또는 `{"dc_gain_db", "fz_hz", "fp1_hz", "fp2_hz"}` | `ctle_spectrum` |
| | `dfe` | `null` 또는 `{"taps": n, "phase": "main-cursor"}`, 가중치는 주 커서 위상의 post 커서 | `dfe_taps` |
| `time_domain` | `window_ui`, `pre_ui` | 변환 주기와 t = 0 이전 부분[UI] | `TimeGrid` |
| | `post_cursors` | 사용할 post 커서 0..1000 | `post_cursors` |
| | `dc` | 데이터에 0 Hz가 있으면 `"given"`, 없으면 `"extrapolate"` | `dc` |
| | `band_taper` | 데이터 대역의 raised-cosine 비율 [0, 1) | `band_taper` |
| | `causality`, `passivity` | `"report"`만, 보정 없음 | |
| `analysis` | `bit_eye` | `null` 또는 `{"voltage_bins": 2..1024, "block_bits"}` | `bit_eye` |
| | `statistical_eye` | `null` 또는 `{"target_ber", "noise_sigma_v", "rj_ui", "dj_ui", "sj_ui", "voltage_bins", "isi_oversample"}` | `statistical_eye` |
| | `mask` | 선택, 쓸 때만 존재: `{"shape": {"kind": "hexagon", "width_ui", "height_v", "flat_ui"} 또는 {"kind": "polygon", "points": [[ui, v], ...]}, "centre_ui"}`, 요청한 모든 눈에 적용 | `EyeMask`, `mask_centre_ui` |
| | `equalization_search` | 선택, 쓸 때만 존재: `{"ctle_dc_gain_db": [..] 또는 null, "ffe": [{"taps", "main"}, ...] 또는 null, "objective": "peak-distortion" 또는 "statistical"}`. 이득 목록은 `rx.ctle`, 통계 목적은 `statistical_eye`가 필요하고 후보는 최대 256개, 공격자는 아직 불가. 최적 설정이 모든 눈의 CTLE 이득과 FFE를 대신함 | `search_equalization` |
| `budgets` | `max_waveform_samples` | 최대 2^25, `bits*samples_per_ui`와 `window_ui*samples_per_ui`가 들어가야 함 | |
| | `max_seconds` | (0, 3600], 비트 블록·통계 위상 사이에서 확인 | `max_seconds` |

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
생성기의 `s_k = 2*rng.integers(0, 2, n) - 1`입니다. 같은 seed는 같은 눈을 줍니다. FFE는
기호 준위에 적용하고 DFE 가중치는 다른 눈과 같으며 공격자는 아직 허용하지 않습니다.
비용은 (기호 수) x (기호 수 x samples_per_ui / 2) 지수 함수이고 작업 전에 2^30으로
제한합니다(PRBS7–PRBS11은 되고 PRBS15는 안 됨).

이는 통계 아이의 `rj_ui`/`dj_ui`/`sj_ui`와 다릅니다. 그쪽은 수신 샘플링 순간을 옮기므로
파형의 모든 표본이 함께 움직이고 BER 지도를 위상 이동에 대해 평균합니다. 에지 지터는
송신 천이를 하나씩 옮기므로 채널이 이를 걸러 내고, 효과가 패턴과 펄스 모양에 따라
달라집니다. 지터가 없으면 `window_ui`가 패턴 길이와 같을 때 에지 지터 눈은 비트 아이와
같습니다.

## 결과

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
  후보(`ctle_dc_gain_db`, `ffe_taps`, `ffe_main`, `height_v`, `width_ui`)와 다른 눈이 쓴
  설정의 `best` 번호가 있습니다. 저장 입력은 원래 값을 유지합니다.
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

[비트·통계 아이](eye_diagram.md) · [시간 영역 엔진](eye_engine.md) · [명령](cli.md)
