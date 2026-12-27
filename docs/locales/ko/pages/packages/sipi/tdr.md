# TDR/TDT와 임피던스 프로파일

[English](../../../../../packages/sipi/tdr.md) · [아이 해석 시간 영역 엔진](eye_engine.md) · [네트워크 연결](connection.md)

`sipi.tdr`는 S 파라미터를 받으면 SI 실무에서 가장 먼저 보는 계단 응답을 줍니다. 포트의 반사
ρ(t)와 임피던스 프로파일 Z(t) = Zref·(1 + ρ)/(1 − ρ)(TDR), 그리고 투과 계단(TDT)이며 차동·공통
모드 항목도 됩니다.

```python
import numpy as np
from sipi import rlgc_network
from sipi.connection import cascade_networks
from sipi import tdr, tdt

v = 1.5e8                                     # m/s, for the lines below
f = np.arange(0, 100e9 + 1, 0.1e9)
def line(z0, delay):
    return rlgc_network(f, R=[[0.]], L=[[z0/v]], G=[[0.]], C=[[1/(z0*v)]], length=delay*v,
                        names=['s'])

board = cascade_networks(line(50., 0.3e-9), line(75., 1e-9), port_names=('near', 'far'))
board = board.renormalized([50., 75.])        # far end matched
profile = tdr(board, 'near', t20_80=20e-12, dt=1e-12, duration=4e-9, velocity=v)
late = profile.time > 1e-9
assert np.allclose(profile.impedance[late & (profile.time < 2e-9)], 75.0)
assert any(note.startswith('Z(t) is a first-order') for note in profile.notes)
through = tdt(board, 'near', 'far', t20_80=20e-12, dt=1e-12, duration=4e-9, velocity=v)
# The transmitted power-wave step across the 50/75 ohm junction is 2 sqrt(50*75)/125.
assert np.allclose(through.values[through.time > 2e-9], 2*np.sqrt(50*75)/125)
```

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
담깁니다. 파이썬에서 `TdrDocument.loads(text).analyze()`는 평가한 망과 `StepResponse`를 담은
`TdrResult`를 돌려주며, 그 `to_dict()`가 그 결과입니다. `TdrDocument`, `TdrResult`, `TdrCancelled`는
`sipi`에서 내보냅니다.

```python
import json
import numpy as np
from sipi.execution import execute_saved
from sipi.tdr_document import TdrDocument

v = 1.5e8
line = dict(kind='rlgc', frequency_hz=(np.arange(0, 401)*0.1e9).tolist(), length_m=0.15,
            reference_ohms=50.0, names=['s'], R=[[0.]], L=[[60/v]], G=[[0.]], C=[[1/(60*v)]])
doc = TdrDocument(line,
    measurement=dict(kind='tdr', basis='single-ended', port='near:s'),
    rise=dict(kind='gaussian', t20_80_s=30e-12),
    # duration = 1/(data spacing) = 10 ns, so the response does not wrap around
    time_domain=dict(dt_s=2e-12, duration_s=10e-9, pre_time_s=0.2e-9, dc='given', band_taper=0.1),
    distance=dict(velocity_m_per_s=v),
    budgets=dict(max_waveform_samples=2**16, max_seconds=30.0))
result = execute_saved(doc.dumps())['result']
assert result['model'] == 'first-order-reflection'
assert abs(result['impedance_ohms'][300] - 60.0) < 1e-6        # t = 0.4 ns, inside the 60 ohm line
```

- `network`: `sipi.eye/1`과 같은 `sipi.circuit/1` 네트워크 객체(RLGC, Touchstone, lumped, 선로 추출,
  변환, 조립). 필드 추출 주파수는 `max_evaluations`에 포함되며 가장 먼저 확인합니다.
- `measurement`: `kind` `tdr`와 `port`, 또는 `tdt`와 `input_port`·`output_port`. `basis`는
  `single-ended` 또는 `mixed-mode`(이때 네트워크는 4포트이고 포트는 `d_near`, `d_far`, `c_near`,
  `c_far`).
- `rise`: `kind` `gaussian`과 `t20_80_s`.
- `time_domain`: `dt_s`, `duration_s`, `pre_time_s`(< duration), `dc`(`given`은 0 Hz 표본 필요,
  `extrapolate`는 0 Hz 없는 자료 필요, `model`은 중첩 모델을 0 Hz에서 평가;
  [`dc` 고르기](eye_document.md#dc-고르기)), [0, 1) 범위의 `band_taper`.
- `distance`: `null` 또는 `velocity_m_per_s`·`eps_eff` 중 정확히 하나.
- `layer_peeling`(선택, TDR만): `{"peel_until_s": t}`이면 `peeled_impedance_ohms`를 더합니다. 층 수는 계산
  전에 확인하며, 이 필드가 없는 문서는 바이트가 그대로입니다.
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
- **창 길이.** `duration`은 자료 주파수 간격의 역수 1/Δf 이상이어야 합니다. 그렇지 않으면 응답이
  창을 돌아 겹칩니다(메모로 알림). 측정: 60 Ω 선로, 100 MHz 자료, 30 ps 에지에서 4 ns
  창은 선로를 1.09 Ω 낮게 읽었고 10 ns(= 1/Δf)와 20 ns는 5e-6 Ω 안이었습니다. 10 MHz 자료의
  결합 쌍은 6 ns 창에서 0.0055 Ω, 100 ns에서 4e-6 Ω 차이였습니다.
- 범위 밖(제안만): 손실 보정 프로파일. 벗겨내기(아래)는 다중 반사를 걷어내지만 무손실을 가정합니다.

## 벗겨내기 (무손실 가정)

`tdr(..., peel_until=t)`는 `peeled_impedance`를 더합니다. 대역 제한 반사를 정확히 재현하는, 길이 dt/2인
균일 층들의 무손실 선로 프로파일을 층마다 구합니다(Schur 재귀: 경계마다 k = b[0]/a[0], 무손실 전력파
관계로 파를 건너보내고 반사파를 한 표본 앞당김). 1차 읽기에 남는 다중 반사와 앞 계단의 투과 손실을
걷어냅니다. 첫 표본부터 `peel_until`까지, 최대 16384층(한 측정에서 0.39 s)이며 |k| ≥ 1인 층에서 메모와
함께 멈춥니다. 모든 벗겨낸 결과에 손실을 임피던스 변화로 읽는다는 메모가 붙습니다.

```python
import numpy as np
from sipi import rlgc_network
from sipi.connection import cascade_networks
from sipi.tdr import tdr

v = 1.5e8
f = np.arange(0, 150e9 + 1, 0.05e9)
def line(z0, delay):
    return rlgc_network(f, R=[[0.]], L=[[z0/v]], G=[[0.]], C=[[1/(z0*v)]], length=delay*v,
                        names=['s'])

board = cascade_networks(cascade_networks(line(50., 0.2e-9), line(75., 50e-12), port_names=('a', 'b')),
                         line(50., 0.5e-9), port_names=('near', 'far'))
r = tdr(board, 'near', t20_80=10e-12, dt=1e-12, duration=20e-9, peel_until=1.2e-9)
behind = (r.time > 0.53e-9) & (r.time < 0.57e-9)
print(r.impedance[behind].mean(), r.peeled_impedance[behind].mean())   # about 50.8 and 50.0
```

합성 무손실·손실 선로에서 잰 값(`tests/sipi/test_tdr.py`가 약 세 배 여유로 고정):

| 경우 | 1차 Z(t) 오차 | 벗겨낸 오차 |
|---|---|---|
| 50–75–50 Ω 구간(왕복 100 ps) 바로 뒤, 10 ps 에지 | 0.806 Ω | 0.006 Ω |
| 그보다 뒤(0.75–1.1 ns) | 1.3e-3 Ω | 7.6e-5 Ω |
| 네 계단 65/40/80/55 Ω, 각 0.3 ns, 10 ps 에지 | 최대 5.28 Ω | ≤ 0.0035 Ω |
| 같은 경우, 20 ps 에지 | 최대 5.28 Ω | 0.002, 0.015, 0.20, 0.24 Ω(선로를 따라 커짐) |

벗겨낸 프로파일은 에지로 평활된 선로의 것이므로 편향은 상승 시간과 지나온 계단 수에 따라 커집니다.

**손실.** 손실 있는 75 Ω 선로에서는 두 읽기 모두 지나온 거리 Δx에 대해 약 +R·Δx(직렬 손실)와
−G·Z0²·Δx(병렬 손실)만큼 기울며, 벗겨내기로 없어지지 않습니다.

| 75 Ω 선로의 손실 | 0.12 m에서 기울기, 벗겨냄 | 소손실 추정 |
|---|---|---|
| R = 10 Ω/m | +1.20 Ω | +1.20 Ω |
| R = 40 Ω/m | +4.80 Ω | +4.80 Ω |
| G = 2 mS/m | −1.32 Ω | −1.35 Ω |

**잡음.** S11 표본마다 복소 가우스 잡음을 더했을 때, 위 구간 뒤(0.75–1.1 ns):

| 표본당 잡음 | 10 ps 에지: 1차 / 벗겨냄 | 40 ps 에지: 1차 / 벗겨냄 |
|---|---|---|
| 0 | 0.0013 / 0.00008 Ω | 0.0018 / 0.0017 Ω |
| 1e-5 | 0.0015 / 0.0003 Ω | 0.0020 / 0.0015 Ω |
| 1e-4 | 0.0041 / 0.0041 Ω | 0.0035 / 0.0041 Ω |
| 1e-3 | 0.018 / 0.019 Ω | 0.0053 / 0.0058 Ω |

1.2 ns 안에서는 벗겨내기가 이 잡음을 1차 읽기보다 키우지 않았고, 느린 에지가 더 많이 평균합니다.

**분해능.** 벗겨내기가 에지를 날카롭게 하지는 않습니다. 75 Ω 구간의 최대 Z(20 ps 에지):

| 구간 왕복 / 상승 | 0.25 | 0.5 | 1 | 2 | 4 |
|---|---|---|---|---|---|
| 벗겨낸 최대 Z | 53.6 Ω | 57.2 Ω | 63.8 Ω | 72.1 Ω | 74.95 Ω |
| 1차 최대 Z | 53.6 Ω | 57.2 Ω | 63.8 Ω | 72.2 Ω | 74.98 Ω |

## 닫힌 식과의 비교

시험은 다음을 비교합니다. 정합 선로(Z(t) = Z0, 1e-9 Ω 안), 50→75 Ω 계단(ρ = 0.2를 1e-9 안,
도착 시각 = 편도 지연의 두 배를 1e-14 s 안, 반사 에지가 입사 20–80 % 상승 유지), 직렬 L·병렬 C
(ρ(t)가 가우스로 평활한 지수 exp(σ²/2τ² − t/τ)·Φ(t/σ − σ/τ), τ = L/2Z0 또는 Z0C/2와
dt = 0.5 ps에서 5e-5 안, 2차 수렴, 느린 에지에서 피크 감소), 결합 쌍(Zdiff = 90 Ω, Zcomm = 30 Ω
평탄부 1e-5 Ω 안, Sdd21 도착 = 선로 지연), 위의 창 길이 규칙, 짧은 구간의 다중 반사 준위와 10 ps·200 ps 에지의 분해능, 정합
선로의 TDT(지연에서 50 %, 최종값 1).

## scikit-rf와의 독립 비교

`tests/sipi/test_tdr_crosscheck.py`는 계단 응답을 scikit-rf 2.2.0(`Network.step_response`, BSD-3-Clause,
시험 전용 의존성)과 조건을 맞춰 비교합니다. 0 Hz부터 균일한 자료(100 MHz부터 19.9 GHz까지), 격자
주파수가 자료 표본과 같도록 창 = 1/(자료 간격) = 10 ns, 대역 감쇠와 scikit-rf 창 없음, 양쪽 S 자료에
같은 가우스 상승을 곱함, 같은 표본 수 n = 10000, 두 적분이 모두 −n/2·dt에서 시작하도록
`pre_time` = 창의 절반.

| 경우 | 원래 최대 차이, 20 ps / 60 ps 에지 | 시작 관례 반영 후 |
|---|---|---|
| 정합 50 Ω 선로 S11 | 9.1e-20 / 1.7e-19 | ≤ 4e-31 |
| 60 Ω 선로 S11 | 1.05e-6 / 6.9e-11 | ≤ 2.6e-16 |
| 50–75–50 Ω 구간 S11 | 4.7e-7 / 3.1e-11 | ≤ 5.0e-16 |
| 60 Ω 선로 S21 (TDT) | 1.16e-5 / 2.5e-9 | ≤ 4.0e-15 |
| 결합 쌍 Sdd11 | 6.0e-7 / 3.9e-11 | ≤ 1.2e-16 |

다르지만 반영한 관례:

- **적분 시작.** scikit-rf 계단은 표본 단위 `cumulative_trapezoid`라 첫 표본의 절반을 뺍니다. 우리는
  빼지 않으므로 우리 값 = scikit-rf 값 + y[0]/2이며, 이것이 원래 차이의 전부입니다(20 GHz 대역 끝이
  창 시작까지 울리는 20 ps 에지에서 더 큼). 시험은 원래 차이가 |y[0]|/2와 같고 나머지가 1e-13 미만인지
  확인합니다.
- **시간 라벨.** 짝수 n에서 scikit-rf는 −n/2·dt부터 +n/2·dt까지 n점으로 라벨을 붙여 간격이 dt의
  n/(n−1)배(여기서 1.0001)입니다. 표본은 번호로 비교합니다.
- **혼합 모드.** scikit-rf 2.2.0 `se2gmm(p=2)`는 포트 (1, 2)와 (3, 4)를 쌍으로 묶고 d1, d2, c1, c2 순으로
  두어, near+, near−, far+, far−에 대한 `LineNetwork.mixed_mode`와 같습니다. S는 4.4e-16 안에서 같고 기준은
  100/100/25/25 Ω입니다.
- **DC가 없을 때.** 맞춘 비교에는 넣지 않았습니다. 아이 엔진은 지연을 제거한 처음 두 표본의 실수부를
  a + b f^2로 맞춥니다([자세히](eye_engine.md)). 0 Hz 표본을 뺀 60 Ω 선로(0.1 GHz부터, 반사 물결 주기
  0.5 GHz의 1/5)에서 DC 반사가 0.0303이 되었고(실제 0, 이전의 크기 선형 규칙 0.0425, scikit-rf 선형
  `extrapolate_to_dc` 4.6e-4), 계단 전체가 약 0.0303 옮겨졌습니다. 이렇게 거친 데이터에서는 어느 두 표본
  규칙도 DC를 복원하지 못합니다. 표본 2-3으로는 DC가 0.133 어긋나며, 외삽을 믿을 수 없다는 메모가 나옵니다.
  TDR에는 0 Hz 표본을 주십시오.


## 상태

저장 문서 `sipi.tdr/1`(`TdrDocument`, `TdrResult`, `TdrCancelled`)과 함수 `tdr`, `tdt`, 그 결과
`StepResponse`가 지원 인터페이스이며 `sipi`에서 내보냅니다.

- **동작과 이름이 안정:** `tdr(network, port, ...)`와 `tdt(network, input_port, output_port, ...)`의
  `t20_80`, `dt`, `duration`, `pre_time`, `dc`, `mixed_mode`, `band_taper`, `velocity`, `eps_eff`.
  1차 임피던스 읽기 Z = Zref (1 + rho)/(1 - rho), 입사 50 % 점을 시간 0으로 하는 것, `sipi.tdr/1`의
  필드와 결과 키.
- **바뀔 수 있음:** `peel_until`과 `peeled_impedance`(무손실 균일 층만, 최대 `MAX_PEEL_LAYERS`),
  `FIRST_ORDER_NOTE`·`PEELING_NOTE`와 다른 안내 문구, 맨 튜플인 `StepResponse.entry`와 `notes`.
- **모형 없음:** 불연속까지 경로의 손실 보정, 1차 프로파일의 다중 반사, 속도나 유효 유전율을 주지
  않은 거리.
