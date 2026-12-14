# 두 신호 시작 회로의 명시적 용량성 부하

[English](../../../../../packages/sipi/coupled_capacitive_startup.md)

`coupled_capacitive_ladder_response`는 [혼합 경계 유한 회로](coupled_boundary_startup.md)에
수동 **F 단위의 far 부하 정전용량 행렬**을 더합니다. 이 행렬은 선로의 단위 길이당
C [F/m]와 별개입니다. 소스, 선로, 외부 커패시터는 처음에 저장 에너지가 0입니다.
커패시터 값을 기하, 파형 대역폭, 저항에서 추론하지 않습니다.

```python
import numpy as np
from sipi import coupled_capacitive_ladder_response

t = np.linspace(0., 12e-9, 121)
drive = np.column_stack((np.minimum(t/2e-9, 1.), -.4*np.minimum(t/3e-9, 1.)))
r = coupled_capacitive_ladder_response(t, drive,
    R=[[25., 2.], [2., 17.]], L=np.array([[510., 70.], [70., 430.]])*1e-9,
    G=[[.003, -.0002], [-.0002, .0015]],
    C=np.array([[230., -30.], [-30., 190.]])*1e-12,
    length=.1, cells=32, source_resistance=[0., 37.], load_resistance=[91., None],
    load_capacitance=np.array([[20., -4.], [-4., 30.]])*1e-12)
assert r.power_balance_relative_error <= 1e-10
assert r.total_power_balance_relative_error <= 1e-10
np.testing.assert_array_equal(r.total_energy, r.energy+r.load_capacitor_energy)
assert r.load_capacitor_current.shape == (121, 2)
record = r.to_dict()
assert 'load_capacitance_f' in record['input'] and not record['states_included']
```

## 모델과 경계

`load_capacitance`는 유한한 실수이며 정확히 대칭인 양의 준정부호 2x2 행렬입니다.
0 행렬과 rank-one 행렬은 허용합니다. 음의 고유값, 숫자형 bool, 유한하지 않은 값,
스칼라 축약, 비대칭 행렬은 거부합니다. 음의 고유값 보정이나 소자 연결 구조 추출은
하지 않습니다. 행렬은 상수이며 선형 수동 구성 관계를 나타냅니다.

혼합 경계 선로의 모든 제어 조건은 그대로입니다: 정확히 대칭인 상수 2x2 PSD R/G,
조건을 만족하는 SPD L/C, 명시적인 1..128 cells, 0에서 시작하는 균일한 2..10000개
시간, 첫 행이 0인 `(samples,2)` PWL 소스와 마지막 값 유지. 소스 저항 항목은 유한한
>=0 값이며 0은 이상 소스입니다. 각 부하 항목은 유한한 >=0 값이며 0은 단락, None은
개방입니다. 여기서 개방은 **병렬 부하 저항이 없음**을 뜻하며, 명시적으로 준
커패시터에는 여전히 전류가 흐릅니다. 단락은 커패시터가 연결되어 있어도 그 도체의
전압을 고정합니다. 이 API에는 임의의 유도성, 비선형, 능동, 분산 외부 부하가 없으며,
기존 양저항/혼합 저장 버전을 확장하지 않습니다.

Cload는 고정 전압 제거 전에 far 노드 전체 질량 블록에 더합니다. 같은 자유 상태
변환이 선로와 부하의 상호 정전용량을 유지합니다. 유한/개방 far 포트에서 선로로
들어가는 전류는 -V/R-Cload*V_dot입니다(개방이면 V/R 생략). 단락에서 선로 포트
전류는 결합을 포함해 선로 내부 끝점 C/G와 구간 flux에서 나옵니다. 커패시터 전류는
따로 보고하며, **선로에서 외부 커패시터 행렬로** 흐르는 방향이 양수입니다. 개별
커패시터 전류는 어느 부호든 될 수 있습니다. 오른쪽 PWL 기울기/마지막 0 기울기 규약과
선로 안쪽을 향하는 네 포트 부호는 바뀌지 않습니다.

## 내부와 외부 에너지 구분

`CapacitiveRLGCLadderResponse`는 복사된 읽기 전용 포트·내부 상태 배열과 선택적인
내부 상태 직렬화를 상속합니다. 입력에는 `load_capacitance_f`가 남고, scope는
커패시터 부하 모델을 나타냅니다. 상속한 `energy`, `energy_rate`, `series_loss`,
`shunt_loss`, `line_power`는 내부 선로만 가리킵니다. 새 배열은
`load_capacitor_current`(두 열), `load_capacitor_energy`와 `load_capacitor_power`
(합계)입니다.

Eload=.5*Vfar^T*Cload*Vfar이고 Pload=Vfar^T*Cload*Vfar_dot입니다. 읽기 전용
`total_energy`와 `total_energy_rate` 속성은 이 외부 항을 선로 값에 더합니다. 저항
부하 손실은 용량성 전류를 제외한 sum(V**2/R)입니다. 전체 포트 전류의 제곱에 R을
곱하면 무효 전류를 소산으로 잘못 세게 됩니다. 단락/개방 분기는 저항 전력을 소산하지
않습니다.

두 수지는 모두 상대 잔차 <=1e-10으로 검사합니다:
선로 E_dot = 선로 포트 전력 - 내부 R/G 손실;
전체 E_dot = 소스 전력 - 소스/부하 저항 손실 - 내부 R/G 손실.
각 잔차는 변화율/입력/전체 손실 항 가운데 가장 큰 크기로 정규화하며, 모두 0인
응답의 상대 잔차는 0입니다. 내부/외부 저장 에너지와 내부 손실은 음수가 아닙니다.
음의 귀환 전력은 그대로 둡니다. 유한하지 않은 질량 행렬, 상태, 진단값은 부분 결과
없이 오류를 냅니다. 수지 검사만으로 수렴이나 실제 재료 정확도를 인증하지 않습니다.

## 독립 근거와 정착 시간

Cload0은 혼합 회로 상태를 재현합니다. 두 far 노드를 모두 단락하면 어떤 행렬을 주어도
전압, 전류, 에너지가 0이고 선로 상태는 바뀌지 않습니다. 한쪽만 단락한 rank-one 행렬은
단자 간 용량성 전류를 유지합니다. 시간/임피던스 스케일링, 도체 순열, 0 입력, 따로
둔 저항 손실, 무손실 포획 에너지 교환도 검사합니다. 원래 API의 전체 상태 ramp/pulse
재생 12개는 이전 설치 빌드와 정확히 일치합니다.

독립적인 1 cell LC ramp 해는 길이 1m, L=I H/m, C=.4I F/m, R=G=0, 이상 소스, 부하
저항 없음, Cload=diag(.3,.7)F를 씁니다. 각 far 노드 정전용량은 .2+Cload이므로
omega**2=1/(L*(.2+Cload))입니다. 0..4s 구간의 401표본에서 0..1s 동안 [1,-.4]까지
올라가는 ramp는 포트 전압/전류와 따로 둔 선로/부하 에너지가 rtol1e-10/atol1e-12
이내로 일치합니다. 이 검사는 소스 쪽 절반 커패시터 전류도 확인합니다.

독립적인 scikit-rf2.2.0 연속 modal ABCD에 Yload=1/100+jw*Cload_mode를 더해 500MHz에서
교환 대칭 행렬을 검사합니다. 양저항 API의 RLGC 예제, .1m, 각각 Rs25/RL100,
Cload[[30,-5],[-5,30]]pF, 첫 소스 사인파, 20주기/주기당 256표본, 마지막 4주기 phasor
조건에서 32/64/128 cell 오차는 .002345/.000593/.000154V입니다. 오차는 감소하며 128
cells에서 .001V를 만족합니다. PWL 보간 오차는 그대로 남습니다. 별도의 비대칭 노드별
KCL/DOP853은 코드 예제의 행렬/종단/Cload로 16 cells에서 1e-8V/1e-9A를 통과합니다
(rtol1e-10, atol1e-12, 최대 step은 최소 선로 모드 지연/(5*cells)). 이것은 같은 회로에
대한 전파 알고리즘 비교이며 서로 다른 공간 이산화의 비교가 아닙니다.
기존 SciPy1.18.1과 시험 전용 scikit-rf2.2.0은 BSD-3-Clause 사용을 유지합니다.

DC 검사는 처음에 200ns에서 1.515e-8V 잔차로 실패했습니다. 시간 세분과 독립적인 상태
좌표 변환으로도 그 잔차는 바뀌지 않았으며, 안정한 느린 모드의 감쇠 시간은
26.24ns입니다. 300/400/500ns에서 잔차는 3.724e-10/2.514e-12/9.515e-14V로 줄고,
커패시터 전류는 9.895e-12/9.575e-14/2.577e-15A로 줄어듭니다. 400/500ns 출력은 바뀌지
않은 DC rtol1e-10/atol1e-12 기준과 커패시터 전류 1e-13A 기준을 만족합니다. 원래의
200ns 실패 기록은 남겨 두었고, 시험은 이제 명시적으로 500ns까지 갑니다. API는 사용자가
요청한 관측 구간을 절대 늘리지 않습니다. 이후 600/1000ns 전압은 반올림 수준에서
평탄해지므로, 엄격한 꼬리 감쇠는 그 바닥 이전에서 검사합니다. 수식이나 허용오차는
바뀌지 않았습니다.

이것은 여전히 유한한 상수 두 신호 회로입니다. 입력마다 공간/소스/시간 수렴과 정착을
확인하세요. 커패시터 저장 입력, 응용 프로그램 폼, 브라우저/Windows 연동, 실측 기판
정확도는 별도 작업입니다.

[혼합 저항 경계](coupled_boundary_startup.md) · [양저항 두 신호 회로](coupled_startup.md)

[용량성 저장 v3](coupled_capacitive_startup_document.md)

[외부 직렬 RL 분기](coupled_reactive_startup.md)
