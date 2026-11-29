# TDR/TDT와 임피던스 프로파일 (실험)

[English](../../../../../packages/sipi/tdr.md) · [아이 해석 시간 영역 엔진](eye_engine.md) · [네트워크 연결](connection.md)

`sipi.tdr`는 S 파라미터를 받으면 SI 실무에서 가장 먼저 보는 계단 응답을 줍니다. 포트의 반사
ρ(t)와 임피던스 프로파일 Z(t) = Zref·(1 + ρ)/(1 − ρ)(TDR), 그리고 투과 계단(TDT)이며 차동·공통
모드 항목도 됩니다. 예제는 [영문 문서](../../../../../packages/sipi/tdr.md)와 같습니다(50 Ω 선로
뒤 75 Ω 선로, 끝 정합, 75 Ω 평탄부 확인).

## 입력

- `tdr(network, port, *, t20_80, dt, duration, pre_time=0, dc='given', mixed_mode=False,
  band_taper=0.1, velocity=None, eps_eff=None)`와 `tdt(network, input_port, output_port, ...)`는
  `LineNetwork`를 받습니다. RLGC·추출 선로 네트워크, `loads_touchstone`으로 읽은 Touchstone,
  케스케이드·조립 결과 모두 됩니다.
- 입사 계단은 포트 기준에 정합된 전원에서 나오며 가우스 20–80 % 상승 `t20_80`을 가집니다.
  `dt`와 `duration`이 균일 시간 격자를 정하고 그중 `pre_time`은 t = 0 앞입니다. t = 0은 포트에서
  입사 계단의 50 % 지점입니다.
- `mixed_mode=True`이면 near+, near−, far+, far− 4포트 네트워크를 먼저 `LineNetwork.mixed_mode`로
  바꿉니다. 포트는 `d_near`, `d_far`, `c_near`, `c_far`이고 기준은 2·Zref(차동) 또는 Zref/2(공통)라,
  차동 프로파일은 Zdiff를 바로 읽습니다.
- 거리는 `velocity`[m/s]나 `eps_eff`(v = c/√εeff)를 줄 때만 줍니다. TDR은 x = v·t/2, TDT는 v·t이며
  자동 추정은 하지 않습니다.

## 저장 문서 `sipi.tdr/1`

`TdrDocument`(`sipi.tdr_document`)는 TDR이나 TDT 하나를 저장해 `sipi.eye/1`처럼 검증·실행·다시
열기를 할 수 있게 합니다. `sipi validate`, `sipi run`, `SavedExecutionRequest`가 받고 영수증에 결과가
담깁니다. 예제는 [영문 문서](../../../../../packages/sipi/tdr.md)와 같습니다.

- `network`: `sipi.eye/1`과 같은 `sipi.circuit/1` 네트워크 객체(RLGC, Touchstone, lumped, 선로 추출,
  변환, 조립). 장 추출 주파수 수는 `max_evaluations`와 먼저 비교합니다.
- `measurement`: `kind` `tdr`와 `port`, 또는 `tdt`와 `input_port`·`output_port`. `basis`는
  `single-ended` 또는 `mixed-mode`(이때 네트워크는 4포트이고 포트는 `d_near`, `d_far`, `c_near`,
  `c_far`).
- `rise`: `kind` `gaussian`과 `t20_80_s`.
- `time_domain`: `dt_s`, `duration_s`, `pre_time_s`(< duration), `dc`(`given`은 0 Hz 표본 필요,
  `extrapolate`는 0 Hz 없는 자료 필요), [0, 1) 범위의 `band_taper`.
- `distance`: `null` 또는 `velocity_m_per_s`·`eps_eff` 중 정확히 하나.
- `budgets`: `max_waveform_samples`(시간 격자 표본 수가 넘지 않아야 함)와 `max_seconds`. 시간이 다하면
  `TdrCancelled`로 실패 영수증이 됩니다.

모든 필드는 명시적이며, 모르는 필드와 다른 스키마 버전은 계산 전에 거절하고, 정규 글자는 바이트
그대로 다시 열립니다. 결과에는 `time_s`, `values`(ρ 또는 투과 계단), `impedance_ohms`(TDR),
`distance_m`(또는 null), `reference_ohms`, `data_band_hz`, `notes`가 있고 `model`은
`first-order-reflection` 또는 `transmitted-step`입니다. 반사의 순 면적이 (거의) 0이면(DC 반사가 없는
선로 등) 선행 면적 검사 대신 선행 에너지 비율을 메모로 줍니다.

## 계산 방법

새 변환 코드는 없습니다. 아이 엔진의 `resample_transfer`가 S 항목을 격자로 옮기고(DC는 0 Hz
표본에서 `given` 또는 `extrapolate`, 자료 대역 위쪽 `band_taper` 비율에 올린 코사인 감쇠, 그 위는 0,
되감김 메모), `gaussian_limit`이 상승을 적용하고, `impulse_response`가 이산 임펄스 가중치를 주며
`causality_report`가 이를 검사합니다. 계단은 가중치의 사다리꼴 누적합(각 표본 가중치의 절반은
그 뒤에 속함)이며 `dt`에 대해 2차입니다. `network_diagnostics`의 수동성 경고, 재표본 메모, 인과성
경고는 `notes`로 돌려줍니다.

## 한계

- **Z(t)는 1차 반사 읽기입니다.** 다중 반사, 불연속까지 경로의 손실, 앞 불연속을 지난 투과를
  보정하지 않으므로 Z(t)는 첫 불연속까지만 정확합니다. 예를 들어 50–75–50 Ω 구간 뒤에서 ρ는
  0.008, 다시 0.00032로 가라앉아, 선로가 50 Ω인 곳에서 프로파일이 약 50.8 Ω을 보입니다. 모든
  TDR 결과에 이 메모가 붙습니다.
- **분해능**은 에지가 정합니다. 왕복 시간으로 상승 시간보다 가까운 특징은 합쳐지고, 느린 에지는
  L·C 피크도 낮춥니다.
- **창 길이.** `duration`은 자료 주파수 간격의 역수 1/Δf 이상이어야 합니다. 짧으면 응답이 창을
  돌아 겹치며(메모로 알림) 오차가 생깁니다. 측정: 60 Ω 선로, 100 MHz 자료, 30 ps 에지에서 4 ns
  창은 선로를 1.09 Ω 낮게 읽었고 10 ns(= 1/Δf)와 20 ns는 5e-6 Ω 안이었습니다. 10 MHz 자료의
  결합 쌍은 6 ns 창에서 0.0055 Ω, 100 ns에서 4e-6 Ω 차이였습니다.
- 제안만 하는 후속(구현 안 함): 다중 반사를 걷어내는 벗겨내기(layer peeling), 손실 보정 프로파일.

## 닫힌 식과의 비교

시험은 다음을 비교합니다. 정합 선로(Z(t) = Z0, 1e-9 Ω 안), 50→75 Ω 계단(ρ = 0.2를 1e-9 안,
도착 시각 = 편도 지연의 두 배를 1e-14 s 안, 반사 에지가 입사 20–80 % 상승 유지), 직렬 L·병렬 C
(ρ(t)가 가우스로 평활한 지수 exp(σ²/2τ² − t/τ)·Φ(t/σ − σ/τ), τ = L/2Z0 또는 Z0C/2와
dt = 0.5 ps에서 5e-5 안, 2차 수렴, 느린 에지에서 피크 감소), 결합 쌍(Zdiff = 90 Ω, Zcomm = 30 Ω
평탄부 1e-5 Ω 안, Sdd21 도착 = 선로 지연), 위의 창 길이 규칙, 짧은 구간의 다중 반사 준위와 10 ps·200 ps 에지의 분해능, 정합
선로의 TDT(지연에서 50 %, 최종값 1).
