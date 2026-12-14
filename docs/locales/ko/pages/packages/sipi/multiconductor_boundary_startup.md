# 다신호 상수 RLGC 혼합 종단

[English](../../../../../packages/sipi/multiconductor_boundary_startup.md)

`multiconductor_boundary_ladder_response`는 이상/저항 전압원과 개방/단락/
저항 부하를 쓰는 별도의 3·4신호 상수 유한 회로를 더합니다. 기존
[양저항 모델](multiconductor_startup.md)과
[두 신호 혼합 종단 모델](coupled_boundary_startup.md)은 그대로 유지합니다.

```python
import numpy as np
from sipi import multiconductor_boundary_ladder_response
t=np.linspace(0.,4e-9,41)
drive=np.minimum(t[:,None]/1e-9,1.)*np.array([1.,-.4,.2])
r=multiconductor_boundary_ladder_response(t,drive,signals=3,
    R=np.array([[20.,-20.,0.],[-20.,20.,0.],[0.,0.,0.]]),
    L=np.array([[450.,60.,0.],[60.,480.,60.],[0.,60.,510.]])*1e-9,
    G=np.array([[0.,0.,0.],[0.,.002,.002],[0.,.002,.002]]),
    C=np.array([[210.,-20.,0.],[-20.,220.,-20.],[0.,-20.,230.]])*1e-12,
    length=.1,cells=8,source_resistance=[0.,25.,0.],
    load_resistance=[None,0.,75.])
assert r.voltage.shape==r.current.shape==(41,6)
assert r.node_voltage.shape==(41,9,3) and r.segment_current.shape==(41,8,3)
np.testing.assert_array_equal(r.voltage[:,[0,2]],drive[:,[0,2]])
assert not np.any(r.current[:,3]) and not np.any(r.voltage[:,4])
assert r.current[0,0]!=0.  # A prescribed ramp includes endpoint displacement current.
```

입력은 명시한 signals 3/4, cells 1–128, 0에서 시작하는 균일한 시간 2–10000행,
첫 행이 0인 (times,signals) 형태의 PWL 전압 표본입니다. 상수 SI
R[ohm/m]과 G[S/m]는 정확히 대칭인 PSD이고, L[H/m]과 C[F/m]는 정확히 대칭인
SPD이며 정규화 고유값 비율이 1e-12보다 커야 합니다. 0이거나 특이한 R/G는
허용합니다. 음의 정규화 고유값은 clipping, 대칭 보정, 숨은 rank 기준 없이
거부합니다. 부동소수점 고유값 부호의 모호성 때문에 수학적으로 PSD인 행렬을
보수적으로 거부할 수 있습니다.

각 소스 저항은 유한한 >=0 값이며, 0은 지정한 이상 전압을 뜻합니다. 각 부하
항목은 None=개방, 0=단락, 또는 유한한 >0 값입니다. 벡터는 정확히 signals개의
항목을 가져야 하며 스칼라 broadcast나 소스 None alias는 없습니다. 외부 리액티브
부하, 전류원, 분산은 이 계약 밖입니다.

끝에 절반 가중치를 두는 pi 회로는 끝점의 전체 상호 C/G를 유지합니다. 고정
전압 좌표는 mass 행렬에서 제거하고, 자유 상태 변환으로 지정 전압 도함수
forcing을 없앤 뒤 SciPy lsim을 실행합니다. 복원에는 knot에서 오른쪽 PWL
기울기를 쓰고 마지막 기울기는 0으로 둡니다. 이상 단자와 단락 단자 전류에는
구간 전류만이 아니라 끝점의 전체 변위 전류와 병렬 전류가 포함됩니다. near N개와
far N개 전류는 모두 선로 안으로 들어가는 방향입니다. 초기 저장 에너지가 0인
상태에서도 이상 소스의 초기 변위 전류는 0이 아닐 수 있습니다.

```python
import json
np.testing.assert_allclose(r.energy_rate,
    r.line_power-r.series_loss-r.shunt_loss,rtol=1e-10,atol=1e-12)
np.testing.assert_allclose(r.source_power,
    r.source_resistor_loss+r.load_resistor_loss+r.line_power,rtol=1e-10,atol=1e-12)
assert max(r.power_balance_relative_error,r.total_power_balance_relative_error)<=1e-10
assert r.port_names==('near_0','near_1','near_2','far_0','far_1','far_2')
assert not r.current.flags.writeable
out=r.to_dict(include_states=True)
assert out['input']['source_resistance_ohm']==[0.,25.,0.]
assert out['input']['load_resistance_ohm']==[None,0.,75.]
json.dumps(out,allow_nan=False)
```

저장 에너지와 모든 수동 손실은 유한하고 음수가 아니어야 합니다. 선로 전력
수지와 소스 전력 수지는 각각 따로 상대 1e-10 합격 기준을 유지합니다. 출력은
분리된 읽기 전용 배열이며, 소스/부하 항목과 선언한 PSD 행렬은 바뀌지 않습니다.
표현할 수 없는 cell/소스 규모와 전파 실패는 명시 오류입니다. 작은 저항으로 이상
종단을 대신하지 않습니다.

독립 기준은 원래의 노드별 전하 KCL을 직접 자유 전압, 지정 전압 도함수,
DOP853으로 풀고 소스 knot에서 구간을 나눕니다. 변환한 상태, mass 행렬, 전파
계수는 재사용하지 않습니다. 3·4신호의 비가환 PSD/조건부 저장 ramp·pulse 사례는
1e-8V/1e-9A 기준을 만족합니다. 1 cell 이상/단락 ramp의 RL 해와 순수 L 해에는
상호 끝점 C 전류가 포함됩니다. 모든 1512개 종단 조합(3신호 216개, 4신호 1296개)이
경계 확인과 전력 확인을 통과합니다. 기존 양저항 종단, Debye 강도 0, 스칼라
대각, 2+1/2+2 기준과도 일치합니다.

무손실 모드 픽스처는 길이 .1m, 2ns ramp, 12ns 관측, 1201표본,
Rs 0/25ohm, 부하 0/개방/100ohm을 씁니다. 12개 조건 모두에서 32/64/128 cell로
갈수록 단자 오차가 줄어들고(정확한 지정 전압은 제외), 최종 오차는 .02V 이하,
.0005A 이하입니다. 관측된 최악의 최종 오차는 .00646841224V와
.000157794877A입니다. 동일한 PWL knot로 601/1201/2401표본을 쓰면 공통 표본의
값이 유지됩니다. 이것은 명시한 1차원 공간/표본화 검사이며 임의 소스, 추출한
field, 실측 인터커넥트의 정확도를 뜻하지 않습니다.

기존 144개 전체 상태 출력은 소스와 설치본 산출물에서 그대로 정확하며, 기존
수치 소스와 시험은 모두 바뀌지 않았습니다. 별도 결과는 저장 API나 단자 파동
API가 암묵적으로 받아들이지 않습니다. 레지스트리는 90개 스키마/37개 템플릿을
유지합니다. 새 의존성, 브라우저/데스크톱 업데이트, 플랫폼 지원은 추가하지
않습니다. [개발 검증](../../../../../development.ko.md)을 참고하세요.


[명시 혼합 종단 저장 입력](multiconductor_boundary_startup_document.md)은 수치 모델을 바꾸지 않고 이상/개방/단락 값을 보존합니다. 명시 단자 파동 변환도 지원합니다.


[명시 혼합 종단 단자 파동](multiconductor_boundary_startup_waves.md)은 이상/개방/단락의 단자 전류와 전력을 보존합니다.
