# 전압원·전류원 혼합 시작 응답

[English](../../../../../packages/sipi/mixed_startup.md)

`coupled_mixed_source_ladder_response(time, sources, ...)`는 기존 외부 C·직렬 RL 부하
구조를 가진 상수 수동 두 신호 선로에 대해, 형식을 명시한 소스 두 개를 받습니다. 별도의
`MixedSourceRLGCLadderResponse`를 반환합니다. 앞선 전압원 전용 API와 전류원 전용 API는
계약을 그대로 유지합니다.

```python
import numpy as np
from sipi import coupled_mixed_source_ladder_response

time = np.linspace(0., 12e-9, 121)
sources = [dict(kind='voltage', voltage_v=np.minimum(time/2e-9, 1.),
                series_resistance_ohm=0.),
           dict(kind='current', current_a=-.008*np.minimum(time/3e-9, 1.),
                shunt_resistance_ohm=None)]
response = coupled_mixed_source_ladder_response(time, sources,
    R=[[25., 2.], [2., 17.]], L=np.array([[510., 70.], [70., 430.]])*1e-9,
    G=[[.003, -.0002], [-.0002, .0015]], C=np.array([[230., -30.], [-30., 190.]])*1e-12,
    length=.1, cells=16, load_resistance=[91., None],
    load_capacitance=np.array([[20., -4.], [-4., 30.]])*1e-12,
    load_branch_resistance=[[13., 1.], [1., 9.]],
    load_branch_inductance=np.array([[12., 2.], [2., 8.]])*1e-9)
assert response.source_kinds == ('voltage', 'current')
assert response.source_units == ('V', 'A')
np.testing.assert_array_equal(response.voltage[:, 0], sources[0]['voltage_v'])
np.testing.assert_array_equal(response.current[:, 1], sources[1]['current_a'])
assert response.total_power_balance_relative_error <= 1e-10
assert not response.to_dict()['states_included']
assert np.all(response.source_series_resistor_loss == 0.)
assert np.all(response.source_shunt_resistor_loss == 0.)
```

## 단위가 명시된 입력과 경계

`sources`는 정확히 두 개의 dictionary를 담은 list/tuple입니다. 각 dictionary는 정확히 세 개의 키를 가집니다.

| kind | 파형 키와 단위 | 저항 키와 의미 |
|---|---|---|
| voltage | `voltage_v`, V | `series_resistance_ohm`, 유한한 >=0; 0은 지정한 근단 전압 |
| current | `current_a`, A | `shunt_resistance_ohm`, 유한한 >=0 또는 None; 0은 근단 노드 단락, None은 병렬 저항 제거 |

각 파형은 시간 행과 길이가 맞는 유한 실수 1차원 배열이며 첫 값은 0입니다. 종류에 맞지
않는 키, 추가/누락 키, 모호한 단위, bool, 복소수/유한하지 않은 값, 스칼라 broadcast는
거부합니다. 전압원 저항은 None일 수 없습니다. 두 소스가 같은 종류인 경우와 두 가지 혼합
순서를 모두 지원합니다.

원래의 선로/부하 조건이 모두 적용됩니다. 시간은 0에서 시작하는 균일한 2..10000행이고,
입력은 PWL이며 마지막 값을 유지합니다. cells는 명시적인 1..128이고 길이는 양수입니다.
선로 R/G는 정확히 대칭인 실수 PSD, 선로 L/C는 조건을 만족하는 SPD입니다. 집중
Cload[F]와 Rbranch[ohm]는 PSD이고 Lbranch[H]는 고유값 비율이 >1e-12인 조건을 만족하는
SPD입니다. 0/rank-one C/R은 허용하되 음의 고유값을 보정하지 않습니다. 도체별 부하
저항은 유한한 >=0 값 또는 None입니다. 이것은 초기 저장 에너지가 0인 기존 병렬 C/직렬
RL/저항 구조이며 임의의 netlist가 아닙니다.

이상 전압/전류 혼합 경계에서도 상호 끝점 C를 유지합니다. 지정 전압은 변환한 질량
상태로 제거하며, 단자 전류에는 끝점 C*dV/dt+G*V와 직렬 flux가 포함됩니다. 복원에는
오른쪽 PWL 기울기를 쓰고 마지막 기울기는 0으로 둡니다. 병렬 저항이 0인 전류원은
선로에 들어가지 않고 그 단락으로 전류를 주입할 수 있으며, 이때 공급 전력은 0입니다.
이상 경계에는 특이한 Thevenin/Norton 변환이 필요하지 않습니다.

## 단위·전력·출력

`source_values`는 `(times,2)`이며, 각 열에 대해 `source_kinds`와 `source_units`
(`V` 또는 `A`)를 명시합니다. 정규 `inputs['sources']`는 형식별 파형 키와 저항 키를
유지합니다. 모호한 소스 전압/전류 alias는 없습니다.
네 단자의 `current` 열은 모두 선로 안쪽을 향합니다.

소스 공급 전력은 전압원의 `Vs*Iterminal`과 전류원의 `Iinj*Vterminal`을 합한 것입니다.
`source_series_resistor_loss`에는 전압원의 직렬 R*Iterminal²만 들어가고,
`source_shunt_resistor_loss`에는 양의 유한 병렬 저항을 가진 전류원의 Vterminal²/Rsh만
들어갑니다. 둘은 음수가 아니며 서로 구분됩니다. 등가 유한 소스 변환은 단자 V/I와
순전달 전력을 보존하지만, 공급 전력과 개별 소스 손실은 일반적으로 바꿉니다.

선로 에너지/변화율, 직렬/병렬 손실, 외부 커패시터 전류/에너지/전력, 분기
전류/인덕터 에너지/변화율/저항 손실, 병렬 부하 저항 손실은 따로 유지합니다.
`total_energy`/`total_energy_rate`는 선로와 외부 C/L 기여를 더합니다. 선로 수지와
소스/손실/RHS를 합친 수지는 상대 1e-10을 요구합니다. 이것은 유한 회로의 보존을
검사할 뿐 공간/시간/정착 정확도를 검사하지 않습니다.

모든 배열과 유도한 에너지 배열은 분리된 읽기 전용 유한 값입니다. `to_dict()`는
기본적으로 선로 내부 상태를 생략하며, `include_states=True`는 포함합니다. scope는
`finite-passive-two-signal-mixed-source-reactive-startup`입니다.
[저장 입력](mixed_startup_document.md)은 별도 스키마에서 형식 지정 소스를 유지합니다.
[직접 포트 파동 진단](startup_waves.md)은 네 단자 V/I 열을 씁니다.
[저장 파동 version3](startup_waves_document.md)은 혼합 입력을 명시적으로 받으며,
version1/2는 이전 레지스트리를 유지합니다.

## 독립 검증과 한계

분리된 1 cell 이상 전압/전류 ramp/hold에는 독립적인 직렬 L 해와 LC 해가 있으며,
rtol1e-10/atol1e-12로 검사합니다. 조립한 후보 행렬을 재사용하지 않는 DOP853 기반의
비대칭 직접 노드 KCL 전체 계산으로 이상 소스 순열과 유한 25/37ohm 소스를
V<=1e-8V, 단자/분기 I<=1e-9A에서 검사합니다. 유한 소스 등가성은 V<=1e-10V/I<=1e-12A와
전력 분할을 검사합니다.

연속 scikit-rf modal ABCD를 4포트 어드미턴스로 바꾸고 같은 혼합 유한 소스와 외부
부하를 연결합니다. 500MHz, 20주기/주기당 256표본에서 마지막 4주기 phasor 전압 오차는
32/64/128 cells로 갈수록 1.753mV에서 .449mV, .120mV로 줄어 가장 촘촘한 경우 1mV
기준을 만족합니다. 이것은 검증된 유한 소스 사례 하나이며, 이것으로 이상 전류원의
정착을 추론하지 않습니다.

동종 극한, 혼합 경계 여섯 가지, 무손실 pulse 뒤 에너지, 0/rank-one 부하, 0 입력,
선형/시간/임피던스/순열 불변성, 복사, 엄격한 입력이 독립 기준을 보완합니다. 원래의 7개
API는 38개 ramp/pulse/경계 픽스처에서 전체 상태/JSON 출력을 정확히 유지합니다. 자동
관측 구간이나 메시 변경, 주파수 분산, 초기 에너지, 비선형 소자, 일반 TDR/아이/BER, 실측
기판 정확도, 브라우저/Windows 동등성은 뜻하지 않습니다.

[전압원 리액티브 시작 응답](coupled_reactive_startup.md) ·
[전류원 시작 응답](norton_startup.md) · [English](../../../../../packages/sipi/mixed_startup.md)
