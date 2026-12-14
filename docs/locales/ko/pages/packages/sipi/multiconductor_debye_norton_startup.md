# 다신호 Debye 전류원 시작 응답

[English](../../../../../packages/sipi/multiconductor_debye_norton_startup.md)

`psd_multiconductor_debye_norton_reactive_ladder_response`는 별도의
`NortonMulticonductorDebyeReactiveLadderResponse`를 반환합니다. 이 함수는
[외부 C와 직렬 RL 부하를 가진 3·4신호 PSD Debye 회로](multiconductor_debye_reactive_startup.md)에
명시적인 주입 전류와 병렬 소스 컨덕턴스를 더합니다.

```python
import numpy as np
from sipi import psd_multiconductor_debye_norton_reactive_ladder_response
t=np.linspace(0.,4e-9,41)
drive=.02*np.minimum(t/1e-9,1.)[:,None]*[1.,-.4,.2]
r=psd_multiconductor_debye_norton_reactive_ladder_response(
    t,drive,signals=3,
    R=np.diag([20.,0.,26.]),L=np.diag([450.,480.,510.])*1e-9,
    G=np.diag([.002,.0022,0.]),C_inf=np.diag([210.,220.,230.])*1e-12,
    delta_C=np.array([np.diag([150.,0.,0.]),np.zeros((3,3))])*1e-12,
    relaxation_hz=[8e7,7e8],length=.1,cells=4,
    source_shunt_conductance=[0.,.02,0.],load_resistance=[100.]*3,
    load_capacitance=np.diag([30.,0.,20.])*1e-12,
    load_branch_resistance=np.diag([30.,0.,40.]),
    load_branch_inductance=np.diag([180.,200.,220.])*1e-9)
assert r.voltage.shape==r.current.shape==(41,6)
assert r.source_currents.shape==r.load_branch_current.shape==(41,3)
assert not np.any(r.polarization_voltage[:,:,1])
```

`source_currents`는 암페어 단위이고 형상은 (time,N)이며 첫 행은 0입니다.
`source_shunt_conductance`는 유한하고 음수가 아닌 지멘스 값의 N벡터이며, 0은 이상
전류원을 뜻합니다. 스칼라 broadcast, 추론한 Thevenin 입력, 이상 단락, 혼합 소스
형식은 받지 않습니다. `source_currents_a`와 `source_shunt_conductance_s`는 명시적인
정규 입력 필드입니다. 소스 전압, 소스 저항, 직렬 저항 손실 alias는 없습니다.

near에서 선로로 들어가는 전류는 `Iin-Gs*Vnear`입니다. 공급 소스 전력은
`sum(Iin*Vnear)`이고, `source_shunt_resistor_loss=sum(Gs*Vnear**2)`는 따로 둡니다.
양의 Gs는 선로에서 명시적인 `Vs=Iin/Gs, Rs=1/Gs`와 등가이지만, 소스 전력의 분할은
다릅니다. 시간/선로/부하 검증을 재사용하려고 내부에서 쓰는 양의 임시값은 전파나
내보낸 입력에 전혀 쓰이지 않습니다.

```python
near=r.voltage[:,:3]
np.testing.assert_allclose(r.current[:,:3],drive-near*[0.,.02,0.],rtol=1e-10,atol=1e-12)
np.testing.assert_allclose(r.source_power,np.sum(drive*near,axis=1),rtol=1e-10,atol=1e-15)
np.testing.assert_array_equal(r.total_energy,
    r.line_energy+r.load_capacitor_energy+r.load_branch_energy)
np.testing.assert_allclose(r.total_energy_rate,
    r.source_power-r.source_shunt_resistor_loss-r.load_resistor_loss
    -r.load_branch_resistor_loss-r.series_loss-r.shunt_loss-r.relaxation_loss,
    rtol=1e-10,atol=1e-15)
assert max(r.power_balance_relative_error,r.total_power_balance_relative_error)<=1e-10
assert not r.source_currents.flags.writeable
assert 'source_voltages_v' not in r.inputs
assert r.to_dict()['scope']=='finite-passive-multiconductor-psd-debye-norton-reactive-startup'
```

원래의 수동 선로·부하 계약은 그대로입니다: N=3 또는 4, cells 1–64, 양의 길이[m],
0에서 시작하는 균일한 시간 2–10000행, 양의 Debye 극점 주파수[Hz] 1개 또는 2개, 정확히
대칭인 실수 행렬. R[ohm/m], G[S/m], DeltaC[F/m], Cload[F], Rbranch[ohm]는
PSD입니다. L[H/m], C_inf[F/m], Lbranch[H]는 정규화 고유값 비율이 >1e-12인
SPD입니다. 부하 저항은 양의 유한 N벡터입니다. 계산한 PSD 고유값이 음수이면 대칭
보정, clipping, rank 기준 없이 보수적으로 거부합니다. 작은 양의 강도와 선언한 0
극점 열은 보존합니다.

far에서 선로로 들어가는 전류는 계속 `-Vfar/Rload-Cload*dVfar/dt-Ibranch`이며,
`Lbranch*dIbranch/dt=Vfar-Rbranch*Ibranch`와 0 초기 상태를 따릅니다. 병렬 부하 저항
손실과 분기 저항 손실은 따로 둡니다. `line_energy/rate`는 순간 저장과 분극 저장을
포함하고, `total_energy/rate`는 외부 C/L 저장도 포함합니다. 상대 1e-10의 두 전력
검사, 유한하고 음수가 아닌 저장/손실 검사, 읽기 전용 배열, 분리된 입력/내보내기
복사본도 그대로 유지합니다. 개수는 자원을 제한할 뿐 정확도나 실행 시간을 보장하지
않습니다.

독립 물리 검사는 양의 Gs Thevenin 등가, Debye 강도 0의 두 신호 블록, 비가환
전하/분기 KCL DOP853(V1e-8/I1e-9/branchI1e-9), Gs→0 극한, 해석적인 짧은 선로 PWL
RL 극한을 다룹니다. 소스/설치본 회귀는 기존 전체 상태 해시 112개를 보존합니다.

주파수 근거와 과도 근거를 구분합니다. 순수 주파수 finite-pi KCL은 100/500MHz에서
16/32/64 cells로 갈수록 scikit-rf2.2.0 연속 modal ABCD에 수렴하며, 오차가 엄격히
감소하고 최종 <=1e-3V입니다. 주기당 N번 표본화한 주기적 PWL 입력에서 표본화한
기본파는 `k=1+m*N`의 고조파 전달을 `sinc(k/N)**2`로 가중해 합한 것입니다. 음의
주파수에는 켤레 전달을 씁니다. 이것은 보간한 입력을 연속 사인파로 다루지 않고 실제
입력과 맞춘 것입니다. 독립적인 finite-pi PWL KCL은 72주기 128표본에서 원래 픽스처의
과도 끝값과 1e-8V 이내로 일치합니다.
이 유한 회로 검사는 연속 선로의 공간 수렴을 입증하지 않습니다.

원래의 저손실 100MHz 16/18/19주기 정착 검사는 1e-8V 기준을 만족하지 못했습니다
(최대 8.889e-7V). 128표본에서 48/60/72주기로 늘리면 정착은 통과했지만, 연속 기준의
PWL 입력을 맞춘 뒤에도 공간 오차의 엄격한 감소에는 실패했습니다. 고정한 24조건
주파수 조사에서도 128/256표본의 100MHz 사례가 비단조로 남았습니다. 이 실패 조건은
검증되지 않은 상태로 남습니다.
별도의 스펙트럼 픽스처는 선로 R/G만 10배로 키웁니다. 이 픽스처의 짧은 100MHz
8/8.5/9주기와 500MHz 28/30/32주기 관측 구간도 실패했습니다(최대 1.259e-5V와
1.454e-7V). 허용오차를 바꿔서 이를 받아들이지 않습니다.

같은 감쇠 픽스처에서 검증된 더 긴 관측 구간은 512표본의 100MHz 16/18/19주기와
128표본의 500MHz 64/72/76주기입니다. 1e-8V 관측 구간 기준을 통과하며,
128/256/512표본의 입력 보간 오차는 감소합니다.
공간 16/32/64 cell 비교는 각각 19주기 512표본과 76주기 128표본을 씁니다. 맞춘 연속
PWL alias 8192/16384/32768은 1e-8V 이내로 수렴하며, 상수 전달 계수 검사는
1e-8입니다. 공간 오차는 엄격히 감소하고 가장 촘촘한 경우 <=1e-3V입니다. 모든 후보
공간 끝값은 독립 finite-pi PWL alias 32/64/128과도 1e-8V 이내로 일치하여 실제
정착을 확인합니다.
이 연구 동안 후보 방정식과 기준값은 바뀌지 않았습니다.
검증된 픽스처가 임의의 대역폭, 관측 구간, 실측 기판 정확도를 보장하지는 않습니다.
마지막 4주기 phasor 구간 자체도 정착해 있어야 합니다.

별도 결과는 엄격한 저장 입력 문서로 다시 실행할 수 있고, 명시적인 6/8포트 단자
파동으로 변환할 수 있습니다.
일반 SPICE 구조, 이상 소스 단락, 장 추출, FFT/TDR, 플랫폼 연동, 새 런타임 의존성은
추가하지 않습니다.


[전류원 입력 저장](multiconductor_debye_norton_startup_document.md)은 엄격한 버전 스키마로 명시적인 암페어와 소스 컨덕턴스를 보존합니다.


[다신호 전류원 단자 파동](multiconductor_debye_norton_startup_waves.md)은 단자 전류를 보존하고 near 전력에서 소스 병렬 손실을 제외합니다.


[형식을 지정한 전압원·전류원 혼합](multiconductor_debye_mixed_startup.md)은 소스 단위와 직렬/병렬 손실 분할을 구분하며 이 회로를 재사용합니다.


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
