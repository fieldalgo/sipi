# 3·4신호 Debye 시작 응답

[English](../../../../../packages/sipi/multiconductor_debye_startup.md)

`multiconductor_debye_rlgc_ladder_response`는 3개 또는 4개 신호, 양의 저항 종단,
1개에서 4개까지의 Debye 강도(저장 문서와 capacitive, reactive, Norton, mixed 변형은
1개 또는 2개)를 가진 명시적인 유한 0 상태 회로를 전파합니다. 별도의 API/결과
클래스로 [상수 다신호 회로](multiconductor_startup.md)의 모델 범위를 넓힙니다. 기존
[두 신호 Debye 계약](coupled_debye_startup.md)은 원래 허용하던 입력과 결과를 그대로
유지합니다.

```python
import numpy as np
from sipi import multiconductor_debye_rlgc_ladder_response

n = 3
time = np.linspace(0., 12e-9, 121)
drive = np.minimum(time / 2e-9, 1.)[:, None] * [1., -.4, .2]
result = multiconductor_debye_rlgc_ladder_response(
    time, drive, signals=n, R=np.diag([20., 23., 26.]),
    L=np.diag([450., 480., 510.]) * 1e-9,
    G=np.diag([.002, .0022, .0024]),
    C_inf=np.diag([210., 220., 230.]) * 1e-12,
    delta_C=np.array([np.diag([130., 143., 156.]),
                      np.diag([50., 55., 60.])]) * 1e-12,
    relaxation_hz=[8e7, 7e8], length=.1, cells=4,
    source_resistance=[25.] * n, load_resistance=[100.] * n)
assert result.voltage.shape == (121, 6)
assert result.polarization_charge.shape == (121, 5, 2, 3)
assert result.power_balance_relative_error <= 1e-10
assert result.total_power_balance_relative_error <= 1e-10
```

양의 exp(jωt) 주파수 규약에서 주어진 정전용량은
`C(f) = C_inf + sum(DeltaC[p] / (1 + j*f/relaxation_hz[p]))`입니다.
R[ohm/m], L[H/m], G[S/m], C_inf와 DeltaC[F/m]는 유한한 실수이며 정확히 대칭인
N×N 행렬입니다. L/C_inf는 양의 정부호여야 합니다. R/G와 각 DeltaC는 양의
정부호이거나 정확히 0이어야 합니다. 0이 아닌 모든 행렬은 정규화 고유값 비율이
1e-12보다 커야 합니다. 대칭 보정, clipping, 특이 PSD 허용은 없습니다. 강도가 0인
극점을 포함해 선언한 모든 극점은 양의 유한한 Hz입니다. 소스/부하 저항은 양의
유한한 실수 N개(ohm)입니다.

`signals`는 명시적으로 3 또는 4여야 하며, cells 1..64, times 2..10000, 상대 1e-10
이내의 균일한 간격, 0에서 시작하는 시간, 첫 행이 0인 (times,N) 형상의 구동이
필요합니다. 구간 선형 소스는 모든 회로 상태가 0인 상태에서 시작합니다. 개수는
자원의 상한이며 실행 시간이나 정확도를 보장하지 않습니다. 각 cell은 직렬 R/L과
양 끝에 절반 가중치를 둔 C_inf/G를 가집니다. 활성 Debye 극점은
`tau*w' = V-w`를 만족하는 정규 보조 벡터를 더하며, tau=1/(2π fp)입니다. 정확히 0인
강도는 내부 상태를 생략하되 선언한 극점 순서와 0인 출력 열은 유지합니다. 전체 상태
수는 N*(2*cells+1) + active_poles*N*(cells+1)이며 최대 1036입니다.

노드/구간 배열은 (time,node_or_segment,signal)을 씁니다. 단자 순서는 모든 near
신호 다음에 모든 far 신호이며, 양쪽 단자 전류는 모두 선로 안으로 들어가고 구간
전류는 far 쪽을 향합니다. 분극 배열은 (time,node,declared_pole,signal)을 씁니다.
전하와 전류에는 cell 길이와 양 끝 절반 가중치가 포함됩니다:
q=dx*weight*DeltaC*w, iq=dx*weight*DeltaC*w'. 순간 에너지/변화율은 분극
에너지/변화율과 따로 둡니다. 완화 손실, R/G 손실, 소스/부하 저항 손실은 선로 전력
수지와 소스 전력 수지 검사 양쪽에 들어가며, 각각 상대 1e-10을 요구합니다. 저장과
손실은 유한하고 음수가 아니어야 합니다.

```python
import json
saved_result = result.to_dict(include_states=True)
json.dumps(saved_result, allow_nan=False)
assert result.port_names == ('near_0', 'near_1', 'near_2',
                             'far_0', 'far_1', 'far_2')
assert not result.voltage.flags.writeable
np.testing.assert_allclose(result.total_energy,
                           result.energy + result.polarization_energy,
                           rtol=0., atol=0.)
```

복사된 읽기 전용 결과는 `MulticonductorDebyeRLGCLadderResponse`입니다.
`to_dict`는 결과 내보내기이며 버전이 있는 저장 요청이나 실행 가능한 스키마가
아닙니다. [명시적인 6/8포트 파동 변환](multiconductor_debye_startup_waves.md)은
호출자가 준 양의 실수 기준값과 함께 이 형식을 받습니다. 명시적인
[버전 저장 입력](multiconductor_debye_startup_document.md)은 이 API 계약을 보존합니다.
입력과 내보낸 사전은 분리되어 있습니다. 유한하지 않은 전파, 잘못된 초기 상태, 전력
검사 실패는 그럴듯한 결과를 돌려주는 대신 오류를 냅니다.

검증은 대각 모드·직교 모드 사례를 스칼라 Debye 응답과, 2+1/2+2 블록을 기존
스칼라/두 신호 식과 비교합니다(절대 V1e-10/I1e-12). 별도의 전하 상태 KCL DOP853
적분은 비가환 3/4신호 행렬을 V1e-8/I1e-9에서 시험합니다. 시험 계산의 최대 전압 차이는
1.14e-14V였습니다. 강도 0은 상수 다신호 회로를 복원하며, 시간, 임피던스, 소스
진폭, 신호/극점 순열, 집중 단위를 검사합니다.
10k/1k/100Hz의 별도 느린 극점은 상수 C_inf 응답에 접근하고, 10/100/1000GHz의
빠른 극점은 C_inf+sum(DeltaC)에 접근합니다. 선언한 유한 회로에서 전압 차이는
엄격히 감소하고 최종 오차는 1e-3V 미만입니다.
공유 helper의 기본 두 신호 차원 변경 뒤에도, 수정 전 두 신호 strict/PSD/외부 C/외부
RL 응답 내보내기 48개의 해시가 정확히 유지됩니다.

명시적으로 시험한 모드 모델에서, 독립적인 scikit-rf2.2.0 분포 ABCD 기준과 비교한
100/500MHz 전압 오차는 16/32/64 cells로 갈수록 감소합니다.
64 cells에서 3/4신호 전체의 최댓값은 각각 9.43e-6V와 2.68e-4V로, 바뀌지 않은 1e-3V
기준보다 작습니다. 같은 유한 회로로 주기당 128/256/512표본을 따로 비교하면 보간
오차가 감소합니다. 8/9/10주기 관측 구간의 마지막 4주기 phasor는 최대 1.51e-10V
차이로 1e-8V보다 작습니다.
이 기준은 입력별입니다. 다른 용도에서는 시간/소스/공간을 다시 세분하세요.
scikit-rf는 기존 BSD-3-Clause 고지를 가진 시험 전용이며, SciPy는 기존 전파기
의존성으로 남습니다. 새 런타임 의존성은 도입하지 않습니다.
새 3/4신호 경로에서는 빠른 극점에서의 상쇄를 피하도록 인수분해한 완화식과
노드/구간 보존식으로 도함수를 계산합니다. 처음의 빠른 극점 점별 전력 검사는 최대
1.9e-14W 차이로 실패했으며, 이 수정 뒤에는 바뀌지 않은 rtol1e-10/atol1e-15 검사를
통과합니다. 전후 6개 사례에서 전파 상태와 저장/손실 에너지는 정확히 같고, 기존
두 신호 연산은 바뀌지 않았습니다. 원래의 실패 근거는 그대로 남겨 둡니다.

이것은 집중 회로이며 Maxwell FDTD나 장 추출이 아닙니다. 일반적인 특이 PSD 강도/R/G,
이상/개방/단락/전류원/리액티브 종단, 임의 분산/fitting, 실측 기판 정확도, 응용
프로그램/플랫폼 지원, 자동 파동/저장 연동은 이 계약 밖입니다.


[별도 3·4신호 PSD Debye 회로](psd_multiconductor_debye_startup.md)는 이 API를 바꾸지 않고 특이 강도와 수동 손실을 받습니다.
