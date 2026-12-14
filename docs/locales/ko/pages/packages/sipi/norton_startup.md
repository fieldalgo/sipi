# 수동 리액티브 부하의 전류 구동 결합 시작 응답

[English](../../../../../packages/sipi/norton_startup.md)

`coupled_norton_reactive_ladder_response`는 명시적인 Norton 전류원 두 개로 상수 수동
두 신호 RLGC 선로와 기존의 병렬 커패시터/직렬 RL/병렬 저항 부하 구조를 구동합니다.
전류 단위와 병렬 소스 손실 이름을 가진 별도의 `NortonReactiveRLGCLadderResponse`를
반환합니다. 기존 [전압원 API](coupled_reactive_startup.md)는 계약을 그대로 유지합니다.

```python
import numpy as np
from sipi import coupled_norton_reactive_ladder_response

time = np.linspace(0., 12e-9, 121)
current = np.column_stack((.02*np.minimum(time/2e-9, 1.), -.01*np.minimum(time/3e-9, 1.)))
response = coupled_norton_reactive_ladder_response(time, current,
    R=[[25., 2.], [2., 17.]], L=np.array([[510., 70.], [70., 430.]])*1e-9,
    G=[[.003, -.0002], [-.0002, .0015]], C=np.array([[230., -30.], [-30., 190.]])*1e-12,
    length=.1, cells=32, source_shunt_resistance=[None, 37.], load_resistance=[91., None],
    load_capacitance=np.array([[20., -4.], [-4., 30.]])*1e-12,
    load_branch_resistance=[[13., 1.], [1., 9.]],
    load_branch_inductance=np.array([[12., 2.], [2., 8.]])*1e-9)
assert response.voltage.shape == (121, 4)
np.testing.assert_array_equal(response.current[:, 0], current[:, 0])
assert response.total_power_balance_relative_error <= 1e-10
assert np.all(response.source_shunt_resistor_loss >= 0)
assert 'source_currents_a' in response.inputs and 'source_voltages_v' not in response.inputs
assert not response.to_dict()['states_included']
```

## 전류원 경계 계약

`source_currents`는 단위가 **A**인 유한 실수 `(times,2)` 배열이며 첫 행은 0입니다.
시간은 0에서 시작하는 균일한 2..10000행(상대 간격 1e-10)이고, 전류는 PWL이며 마지막
값을 유지합니다. 초기 내부/외부 저장 에너지는 0입니다.
`source_shunt_resistance`는 명시적인 두 항목을 가지며, 각 항목은 유한한 >=0 값 또는
None입니다. None은 병렬 저항을 없애 이상 전류원으로 만들고, 0은 근단 노드를
단락합니다. 무한대, bool, 복소수, 스칼라 broadcast, 잘못된 형상은 거부합니다.

유한한 양의 병렬 저항이 있으면 근단 선로 포트 전류는 `Iinj-Vnear/Rsh`이고, 병렬
저항이 없으면 정확히 `Iinj`입니다. 근단 단락에서는 전압이 0이고, 선로 전류는 내부
끝점 C/G와 직렬 flux를 따릅니다. 주입 전류는 선로에 들어가지 않고 단락으로 흐를 수
있으며, 이때 공급 전력은 0입니다. 공통 질량 행렬 전파는 상호 끝점 정전용량과 고정
단락 노드를 유지합니다.

모든 선로·부하 계약은 리액티브 API를 따릅니다. 선로 R/G는 정확히 대칭인 실수
2x2 PSD, 선로 L/C는 조건을 만족하는 SPD, 길이는 양수, cells는 명시적인 1..128이며,
집중 Cload[F]/Rbranch[ohm]는 PSD, Lbranch[H]는 조건을 만족하는 SPD(고유값 비율
>1e-12)입니다. 부하별 저항은 유한한 >=0 값 또는 None이며, 0은 단락입니다. 음의
고유값은 보정하지 않으며 특이한 분기 L은 거부합니다. 이것은 명시적인 집중 부하이며
임의의 RLC 구조나 주파수 분산이 아닙니다.

## 소스 전력과 손실 구분

네 포트 전류는 모두 선로 안으로 들어가며, `source_currents`는 주입 소스 전류입니다.
소스 공급 전력은 `sum(Vnear*Iinj)`입니다. 별도의 `source_shunt_resistor_loss`는 양의
유한 병렬 저항에 대한 `sum(Vnear²/Rsh)`입니다. 이것은 Thevenin 소스의 직렬 저항
손실이 아닙니다. 응답은 단위가 모호한 `source_voltages`나 `source_resistor_loss`
alias를 일부러 두지 않습니다.

유한한 양의 병렬 저항에서 등가 전압원 구동은 `Vs=Iinj*Rsh`이고 직렬 저항은
Rsh입니다. 선로 V/I와 내부/부하 에너지는 일치하지만, 공급 소스 전력과 소스 저항
손실은 일반적으로 다릅니다. 둘의 순전달 전력만 같습니다. 개방/단락 병렬 저항은
특이한 변환 없이 직접 처리합니다.

선로 `energy/energy_rate`, 내부 R/G 손실, 부하 커패시터 에너지/전류/전력, 부하 분기
에너지/변화율/저항 손실, 원래의 병렬 부하 저항 손실은 따로 유지합니다.
`total_energy`/`total_energy_rate`는 선로, Cload, Lbranch를 포함합니다. 소스 전력에서
모든 소스/내부/부하 손실을 빼면 합계 에너지 변화율과 같습니다. 선로 RHS 수지와 합계
RHS 수지는 상대 1e-10을 요구하며, 수동 에너지/손실은 음수가 아니고 연산은 유한해야
합니다. 소스 전력과 단자 전력은 음수일 수 있습니다.

모든 상태/진단 배열은 읽기 전용으로 복사합니다. `inputs`는 `source_currents_a`와
`source_shunt_resistance_ohm`을 포함한 SI 데이터 복사본을 반환합니다. 기본 유한 JSON은
선로 내부 상태를 생략하고, `to_dict(include_states=True)`는 포함합니다. scope는
`finite-passive-two-signal-norton-reactive-startup`입니다. [저장 입력](norton_startup_document.md)은 별도의 전류 단위 스키마를 씁니다.
[직접 포트 파동 진단](startup_waves.md)은 단자 V/I를 써서 이 응답을 받습니다.
[저장 파동](startup_waves_document.md)은 Norton에 명시적인 version2를 요구하며,
version1은 여전히 Norton 입력을 거부합니다.

## 독립 수락과 정착 한계

유한 25/37ohm 소스 등가성 검사는 선로 V<=1e-10V/I<=1e-12A와 에너지를 확인합니다.
이상 전류로 구동한 1 cell LC ramp/hold는 독립적인 닫힌 해가 있으며
rtol1e-10/atol1e-12로 검사합니다. 비대칭 노드별 KCL/DOP853은 near[None,37]과
far[91,None]에서 V<=1e-8V, I<=1e-9A를 검사합니다.

연속 scikit-rf modal ABCD는 500MHz 마지막 4주기 phasor를 검사합니다. 유한 50ohm
병렬 저항 사례는 20주기/주기당 256표본을 쓰며, 32/64/128 cell 오차는 약 81uV까지
줄어듭니다. 이상 전류 사례는 별도로 검증한 더 긴 관측이 필요합니다. 64주기/주기당
128표본, 8193행에서 32/64/128 cell 오차는 1.506/.545/.291mV입니다. 128 cells에서
20/40/64주기 오차 3.335/1.045/.291mV는 줄어들지만 마지막 구간만 1mV를 만족합니다.
독립적인 유한 pi-cell ABCD 곱은 공간 오차를 분리하며, 연속 기준 대비 128 cells에서
93.2uV까지 줄어듭니다. 원래의 20주기/256표본 이상 소스 사례는 1mV를
만족하지 못했고(3.357mV), 36주기는 가장 촘촘한 결과가 1mV 미만이었지만 단조로운
공간 세분 수렴에 실패했습니다. 이 실패 기록은 그대로 남기며, 격자나 관측 구간을
자동으로 바꾸지 않습니다.

near[None,37], far[91,113], G0, 8 cells의 DC 시험은 500ns에서 원래의 엄격한 전압 기준을
만족하지 못했습니다(3.109nV). 600/800/1000ns에서 고정 .2ns 표본으로 각 마지막 20ns
구간의 101개 표본 전체를 비교합니다. 전압/전류 구간 최댓값은 줄어들며, 800/1000ns
두 구간은 같은 rtol1e-10/atol1e-12 DC 기준을 만족합니다. 회로의 가장 느린 감쇠
시간은 약 34.6ns입니다. 이것은 이 사례에 한정한 정착 근거이며 보편적인 관측 구간
권장이나 허용오차 완화가 아닙니다.

그 밖의 검사는 혼합 병렬 저항/부하, 0/rank-one 항, 무손실 pulse 뒤 에너지, DC,
시간/임피던스/순열/중첩 불변성, 복사, 엄격한 제어값을 다룹니다. 혼합 V/I 소스 종류,
초기 에너지, 일반 TDR/아이/BER, 실측 기판 정확도, 브라우저/Windows 동등성, 최신 head
전체 검증은 추론하지 않습니다.

[전압 구동 리액티브 시작 응답](coupled_reactive_startup.md)

[전압원·전류원 혼합 시작 응답](mixed_startup.md)
