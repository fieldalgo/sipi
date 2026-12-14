# PSD 강도를 갖는 두 신호 Debye 시작 응답

[English](../../../../../packages/sipi/psd_debye_startup.md)

`psd_coupled_debye_rlgc_ladder_response`는 명시적으로 지정한 유한 회로에서 특이한
양의 준정부호(PSD) 완화 강도를 받습니다. rank-one 강도는 한 가지 전압 조합에만
작용할 수 있습니다. 이것은 별도의 API와 응답 클래스이며,
[엄격한 양의 강도 API](coupled_debye_startup.md)와 그 저장 문서는 원래 제한을 그대로
유지합니다.

## 물리 계약

모든 행렬은 정확히 대칭인 실수 2x2 행렬입니다. R/G와 1..4개(저장 문서는 1..2개)의
DeltaC 강도는 각각 PSD여야 합니다. 계산한 고유값이 음수이면 clipping이나 대칭 보정
없이 거부합니다. L과 C_inf는 계속 양의 정부호이며 정규화 고유값 비율이 1e-12보다
커야 합니다. DeltaC에는 양의 rank 임계값이 없습니다. 작은 양의 고유값은 양수로
남고, 정확히 0인 고유값은 허용합니다.
0이 아닌 cell 완화 컨덕턴스를 유도하면 입력 강도와 같은 무차원 PSD 부호 검사를
적용합니다. 즉 고유값을 계산하기 전에 절댓값이 가장 큰 원소로 나눕니다. 이렇게 하면
null 고유값의 부호가 스케일에 따라 달라지는 일을 피할 수 있습니다. 정규화한 음의
고유값은 여전히 허용오차나 clipping 없이 거부합니다. 0으로 underflow되거나 유한하지
않은 계수도 여전히 거부합니다. 저장된 행렬과 전파 연산은 바뀌지 않았습니다.
선언한 정전용량은 C_inf+sum(DeltaC/(1+j*f/relaxation_hz))입니다.
입력 단위는 ohm/m,H/m,S/m,F/m,Hz,m입니다. 소스와 부하는 각각 유한한 양의 저항
두 개를 가집니다. 이상/개방/단락, 리액티브, 전류원 종단은 지원하지 않습니다.

명시적인 1..128 cells는 양 끝에 절반 병렬 소자를 둡니다. 균일한 2..10000개 시간
표본은 0에서 시작하며, 두 열 전압 구동은 0인 행으로 시작합니다. SciPy lsim은 0
상태에서 PWL 보간을 전파합니다. 개수 제한은 자원 한계이며 수렴이나 실행 시간을
보장하지 않습니다. 관측 구간을 자동으로 늘리지 않습니다.

## 특이 강도의 역행렬 없는 전파

0이 아닌 선언 극점마다 정규 보조 전압 w는 `tau*w'=V-w`를 따르며,
tau=1/(2*pi*relaxation_hz)입니다. 이 동역학은 DeltaC의 역행렬을 쓰지 않습니다.
전하는 노드에 집중한 `weight*dx*DeltaC*w`이고 전류는 그 시간 미분입니다. w의 null
방향 성분은 선택한 0 상태 저역통과 실현일 뿐 관측 가능한 재료 분극이 아닙니다. 그
방향에서는 전하, 에너지, 완화 손실이 모두 0입니다. 정확히 0인 행렬은 보조 상태를
생략하고 출력 열을 0으로 유지하며, 극점 순서와 중복은 그대로 보존합니다.

저장 에너지는 .5*weight*dx*w.T*DeltaC*w이고 완화 손실은
weight*dx*(V-w).T*DeltaC*(V-w)/tau입니다. 순간 C_inf/L 에너지는 별도로 둡니다.
유한하고 음수가 아닌 저장/손실과 상대 1e-10 이내의 선로/소스 전력 수지를 clipping
없이 요구합니다. 표현할 수 없는 cell 계수, underflow된 0이 아닌 강도, 유한하지 않은
전파, 0이 아닌 초기 상태는 거부합니다. 원래의 엄격한 SPD 경로는 전파 bookkeeping을
공유하지만 원래의 mass/coupling 연산과 허용 검사는 그대로 유지합니다.

```python
from sipi import psd_coupled_debye_rlgc_ladder_response
import numpy as np

time = np.linspace(0., 12e-9, 121)
response = psd_coupled_debye_rlgc_ladder_response(time,
    np.minimum(time/2e-9, 1.)[:, None]*[1., -.4],
    R=[[20., 3.], [3., 20.]], L=np.array([[500., 100.], [100., 500.]])*1e-9,
    G=[[.002, -.0003], [-.0003, .002]], C_inf=np.array([[220., -40.], [-40., 220.]])*1e-12,
    delta_C=np.array([[[150., -150.], [-150., 150.]],
                      [[50., 50.], [50., 50.]]])*1e-12,
    relaxation_hz=[1e9, 1e8], length=.1, cells=16,
    source_resistance=[25., 25.], load_resistance=[100., 100.])
assert response.voltage.shape == (121, 4)
assert response.polarization_charge.shape == (121, 17, 2, 2)
assert response.power_balance_relative_error <= 1e-10
assert response.total_power_balance_relative_error <= 1e-10
np.testing.assert_allclose(response.line_power,
    response.total_energy_rate + response.series_loss + response.shunt_loss
    + response.relaxation_loss, rtol=1e-10, atol=1e-12)
assert response.to_dict()['scope'] == 'finite-passive-two-signal-psd-debye-ladder-startup'
```

## 출력·검증 범위

`PSDCoupledDebyeRLGCLadderResponse`는 유한한 읽기 전용 배열을 복사합니다. 네 단자는
near_0,near_1,far_0,far_1이며 전류는 선로 안으로 들어가는 방향입니다. 분극 전압,
노드 집중 전하, 전류의 모양은 (time,node,pole,conductor)입니다. 내부 상태는
`include_states=True`가 아니면 JSON에서 생략합니다. 이 독립 응답은 이전 계약에
암묵적으로 들어가지 않습니다. [단자 파동 어댑터](startup_waves.md)는 이제 이 응답을 명시적으로 받지만, 저장 파동 v1..5는 PSD 저장 입력을 계속 거부합니다.

독립적인 대각/교환 스칼라 모드, 강도 0의 상수 RLGC, 엄격한 SPD 전체 상태 극한을
검사합니다. 별도로 비가환 rank-one 전하 상태 KCL을 후보 회로 행렬이 아닌 DOP853으로
적분합니다. 그 단자 기준은 1e-8V/1e-9A이고 스칼라 기준은 1e-10V/1e-12A입니다.
명시한 교환 픽스처에서 100MHz 유한 pi 비교는 주기당 256/512/1024표본으로 갈수록
좋아지며, 7/8/9주기 phasor 차이는 1e-8V 미만입니다.
연속 modal ABCD 비교는 100MHz, 500MHz, 1GHz에서 32/64/128 cells로 갈수록 좋아지며,
가장 촘촘한 경우의 전압 오차는 1mV 미만입니다. 100MHz 사례는 8주기와 주기당
1024표본을, 500MHz/1GHz는 20주기와 주기당 256표본을 씁니다. 이 픽스처별 검사는
보편적인 이산화 규칙을 세우지 않습니다.

rank-one/거의 특이한/null 방향 사례, 스케일링, 순열, 엄격한 입력, 복사, 유한성 실패,
원래 전파 예외를 시험합니다. 원래의 엄격한 SPD 사례 16개는 물리/저장/파동 전체 JSON
해시를 그대로 유지합니다. 기존 NumPy/SciPy와 시험 전용 scikit-rf의 버전과
라이선스를 재사용하며 새 런타임 의존성은 없습니다. 기하·재료 추출, 일반 fitting,
실측 정확도, 브라우저나 Windows 연동은 확립하지 않습니다.

[별도 PSD 저장 입력](psd_debye_startup_document.md)은 특이 행렬과 원래 시간 표본을 보존합니다. 저장 파동은 별도입니다.

[외부 용량성 부하 API](debye_capacitive_startup.md)는 내부 분극과 외부 저장을 구분합니다.


[별도 3·4신호 PSD Debye 회로](psd_multiconductor_debye_startup.md)는 이 API를 바꾸지 않고 특이 강도와 수동 손실을 받습니다.
