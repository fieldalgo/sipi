# 명시 전압원·전류원을 섞는 다신호 Debye 회로

[English](../../../../../packages/sipi/multiconductor_debye_mixed_startup.md)

`psd_multiconductor_debye_mixed_reactive_ladder_response`는 3/4신호, PSD Debye 분극,
외부 커패시터/직렬 RL 부하에 대해 명시적인 전압원/전류원 혼합을 지원합니다. 별도의
`MixedSourceMulticonductorDebyeReactiveLadderResponse`를 반환합니다. 바뀌지 않은
[전류원 회로](multiconductor_debye_norton_startup.md)가 한 번 전파하며, 이 경계
어댑터는 각 소스의 원래 값과 단위를 보존합니다.

```python
import numpy as np
from sipi import psd_multiconductor_debye_mixed_reactive_ladder_response
t=np.linspace(0.,4e-9,41)
drive=np.minimum(t/1e-9,1.)
sources=[dict(kind='current',current_a=(.02*drive).tolist(),shunt_conductance_s=0.),
         dict(kind='voltage',voltage_v=(-.4*drive).tolist(),series_resistance_ohm=50.),
         dict(kind='current',current_a=(.004*drive).tolist(),shunt_conductance_s=.01)]
r=psd_multiconductor_debye_mixed_reactive_ladder_response(
    t,sources,signals=3,
    R=np.diag([20.,0.,26.]),L=np.diag([450.,480.,510.])*1e-9,
    G=np.diag([.002,.0022,0.]),C_inf=np.diag([210.,220.,230.])*1e-12,
    delta_C=np.array([np.diag([150.,0.,0.]),np.zeros((3,3))])*1e-12,
    relaxation_hz=[8e7,7e8],length=.1,cells=4,load_resistance=[100.]*3,
    load_capacitance=np.diag([30.,0.,20.])*1e-12,
    load_branch_resistance=np.diag([30.,0.,40.]),
    load_branch_inductance=np.diag([180.,200.,220.])*1e-9)
assert r.source_kinds==('current','voltage','current')
assert r.source_units==('A','V','A')
assert r.inputs['sources']==sources
assert r.voltage.shape==r.current.shape==(41,6)
assert r.source_values.shape==(41,3)
```

`sources`는 정확히 `signals`개의 객체를 담은 list/tuple이며, 각 객체는 정확히 세 개의
키를 가집니다. 종류(kind)는 문자열이어야 하며, NumPy 배열은 전파 전에 거부합니다.
전압 객체는 `kind='voltage'`, `voltage_v`(시간 행마다 V 값 하나), 유한한
`series_resistance_ohm>0`을 씁니다. 전류 객체는 `kind='current'`, `current_a`(A),
유한한 `shunt_conductance_s>=0`(S)을 씁니다. 컨덕턴스 0은 이상 전류원입니다. 이
API에는 전류원 병렬 소자의 저항 alias, 스칼라 파형 broadcast, 암묵적인 단위 추론,
이상 전압원, Dirichlet near 끝, 단락이 없습니다.

모든 열은 0에서 시작하는 균일한 시간 2–10000행을 공유하며 초깃값은 0입니다.
유한한 양의 1/Rs와 Vs/Rs로 전압 경계를 기존 Norton 회로에 대응시킵니다. 유한하지
않은 변환, 또는 0이 아닌 전압이 underflow로 0 전류가 되는 경우는 전파 전에
실패합니다. 등가 전류 alias가 아니라 원래의 형식 지정 소스를 내보냅니다.
`source_values`의 열은 `source_units`의 단위를 씁니다.

```python
near_v=r.voltage[:,:3];near_i=r.current[:,:3]
np.testing.assert_allclose(near_i[:,0],r.source_values[:,0],rtol=1e-13,atol=1e-15)
np.testing.assert_allclose(near_i[:,1],(r.source_values[:,1]-near_v[:,1])/50.,rtol=1e-13,atol=1e-15)
np.testing.assert_allclose(near_i[:,2],r.source_values[:,2]-.01*near_v[:,2],rtol=1e-13,atol=1e-15)
np.testing.assert_allclose(r.source_series_resistor_loss,50.*near_i[:,1]**2,rtol=1e-13,atol=1e-15)
np.testing.assert_allclose(r.source_shunt_resistor_loss,.01*near_v[:,2]**2,rtol=1e-13,atol=1e-15)
np.testing.assert_allclose(r.source_power-r.source_series_resistor_loss-r.source_shunt_resistor_loss,
    np.sum(near_v*near_i,axis=1),rtol=1e-10,atol=1e-12)
np.testing.assert_array_equal(r.total_energy,r.line_energy+r.load_capacitor_energy+r.load_branch_energy)
assert max(r.power_balance_relative_error,r.total_power_balance_relative_error)<=1e-10
assert 'source_currents_a' not in r.inputs and 'source_voltages_v' not in r.inputs
out=r.to_dict(include_states=True)
assert out['source_units']==['A','V','A'] and not r.source_values.flags.writeable
```

전압원 전력은 Vs*Iterminal이고 전류원 전력은 Iinjected*Vnear입니다. 직렬 저항
손실은 전압원에 대해서만, 병렬 저항 손실은 전류원에 대해서만 합산합니다. 양쪽 단자
전류는 모두 선로 안으로 들어갑니다. near 단자 전력은 두 소스 손실을 모두
제외합니다. far 전력은 병렬 R, 커패시터, 직렬 RL 항을 따로 유지합니다. 내부
`line_energy`는 순간 저장과 분극 저장을 포함하고, `total_energy`는 외부 C/L도
포함합니다. 원래의 선로 수지와 형식 지정 소스의 전체 수지는 상대 1e-10 이내여야
합니다. 유한하지 않은 진단값과 음의 수동 손실은 실패하며 clipping은 적용하지
않습니다.

원래의 행렬·자원 규칙은 그대로입니다: signals 3/4, cells 1–64, Hz 단위의 양의
완화 주파수 1–2개, 정확히 대칭인 실수 PSD R/G/DeltaC/Cload/Rbranch, 고유값 비율이
>1e-12인 SPD L/C_inf/Lbranch. 계산한 PSD 부호의 보수적인 거부도 유지합니다. 원래
배열, 극점 순서, null 방향, 유한 스케일 실패는 보존합니다. 개수는 자원을 제한할 뿐
정확도를 보장하지 않습니다.

검증은 3/4신호에 걸친 24개 전압/전류 마스크 전부, 동종 Thevenin/Norton 전체 상태
축소, 강도 0의 상수 두 신호 혼합 회로 블록 극한 네 가지를 다룹니다. 독립적인 비가환
전하/분기 KCL 시스템을 입력 knot에서 나누어 SciPy DOP853으로 적분하며, 기준은
1e-8V와 1e-9A입니다. 엄격한 형식/키/단위/유한 변환, 전파 실패, 읽기 전용/복사,
선형성, 시간/임피던스 스케일링, 도체 순열, 극점 순서 검사도 포함합니다. 기존 전체
상태 내보내기 128개는 소스/설치본에서 정확한 해시를 유지합니다.

별도의 스펙트럼 검증은 uniformGs=.02S, 번갈아 둔 형식 지정 소스, 감쇠 modal
픽스처(R/G를 원래 저손실 픽스처의 10배로 둔 것)를 씁니다. 100MHz에서는
16/18/19주기 관측 구간에 주기당 512표본을, 500MHz에서는 64/72/76주기 관측 구간에
128표본을 씁니다. 마지막 4주기 phasor 변화는 <=1e-8V여야 합니다. 입력 세분
128/256/512에서 오차가 감소해야 합니다. Cells 16/32/64는 같은 PWL 연속 기준 오차를
엄격히 줄이고 <=1e-3V로 끝나야 합니다. scikit-rf2.2.0 연속 ABCD는 주기적 PWL alias
8192/16384/32768을 합산하며, 기준과 상수 전달 계수 기준은 1e-8입니다. 독립
finite-pi KCL alias 32/64/128도 각 시간 결과와 1e-8V 이내로 일치합니다. 이것은
명시한 픽스처에 대한 검증이며 임의의 대역폭이나 관측 구간을 검증하지 않습니다.
이전의 저손실 PWL/짧은 관측 구간 실패는 계속 허용 범위 밖에 있습니다.

장 추출, 임의 분산/초기 에너지, 실측 정확도, 자동 시간 선택, 새 의존성, 응용
프로그램/플랫폼 연동은 추가하지 않습니다.
[엄격한 형식 지정 소스 문서](multiconductor_debye_mixed_startup_document.md)를 이제
사용할 수 있으며, 명시적인 6/8포트 단자 파동 변환도 지원합니다. 이 저장 기능 추가로
레지스트리는 89개 스키마/37개 템플릿이 되었습니다.
앞선 [두 신호 상수 혼합 API](mixed_startup.md)는 별도의 경계 계약을 가지며, 그
API의 이상 전압/단락 옵션은 여기서 추론하지 않습니다.


[형식 지정 소스 다신호 단자 파동](multiconductor_debye_mixed_startup_waves.md)은 단자 전류를 보존하고 소스 직렬 손실과 병렬 손실을 모두 제외합니다.


## 수치 상태 스케일과 분기 없는 극한

저장 기반의 대각 상태 스케일링을 전파 전에 적용하고, 모든 출력은 물리 단위로
복원합니다. 분극 전압은 대응하는 노드 전압의 스케일을 공유합니다. 이렇게 하면
소스 형식, 물리 행렬, JSON 버전, 전력 검사를 바꾸지 않고도 큰 유한 분기
인덕턴스에서 아주 작은 분기 전류를 보존합니다.

큰 인덕턴스 회귀는 전하 KCL, 직렬 RL, Debye 분극 방정식으로 분기 없는 finite-pi
회로를 독립적으로 구성합니다. DOP853이 그 far 끝 전압을 적분하며, 파형의
breakpoint는 명시적으로 처리합니다. 두 기준 허용오차(1e-9와 1e-11)의 자속은 상대
1e-7 이내로 일치해야 합니다. 양의 소스 컨덕턴스에서는 별도의 용량성 회로 Thevenin
검사도 할 수 있으며, Simpson 적분한 자속이 1e-5 이내로 일치해야 합니다.

3/4신호, ramp/pulse 입력, 양수 또는 0인 전류원 병렬 컨덕턴스, 전압원과 전류원을
번갈아 둔 경우를 1e6, 1e7, 1e8 H와 분기 저항 0, 부하 정전용량 0에서 시험합니다.
`Lbranch * Ibranch`와 예측한 1/L 분기 에너지는 각각 상대 오차 1e-5 이하를
요구합니다. 기존 KCL, 전력, 소스 등가성, 순열, 저장 파동 기준은 유지합니다.
이 수치 스트레스 값은 PCB 부품을 정하거나 임의 회로 또는 실측 정확도를 검증하지
않습니다.
