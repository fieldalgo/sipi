# 유손실 공통 전류 순방향 임피던스 목표

[English](../../../../../packages/sipi/common_forward_line_goal.md)

[두 변수 전방 목표](pair_line_goal.md)는 차동 실수 임피던스와 공통 실수 임피던스를 함께 맞춥니다.

[저장 목표 /3](common_forward_goal_document.md)은 지원하는 기하·재료 원본을 이 API에 연결합니다.

`common_forward_impedance_real`은 순서가 있는 두 신호에 대해 고정된 양수 주파수 하나에서
ohm 단위의 Re(Zcc)를 목표로 합니다. 비대칭 기하, 유전체 법칙, 도체 법칙을 포함한 유손실
순방향 Zc 전체를 사용합니다. u=[.5,.5]일 때 Zcc=u Zc u^T입니다. 좌표는
Vd=V1−V2,Vc=(V1+V2)/2,Id=(I1−I2)/2,Ic=I1+I2입니다. 입력면에서 Id=0이므로
Vc=Zcc Ic이고 Vd=Zdc Ic입니다. 차동 전압은 일반적으로 0이 아니며, 하류에서 Id가 0으로
유지될 필요도 없습니다.

기존 [순방향 행렬](characteristic.md)의 상반성/수동성/조건수 검사는 그대로
유지됩니다. 이 물리량은 지정한 전류 입력 조건이며, 결합되지 않은 고유모드, 크기, 유한 단자
입력 임피던스가 아닙니다. 실수부 목표는 허수부를 제약하지 않습니다. 대칭 투영이나 모드
추적은 도입하지 않습니다.

예제는 중심 피치 .95mm를 유지하면서 왼쪽 폭을 바꿉니다. 두 신호의 두께, 전도도,
거칠기는 서로 다릅니다. 고정 주파수는 1GHz입니다.

```python
from sipi import asymmetric_coupled_microstrip, CrossSectionDocument
from sipi.line_model import TransmissionLineDocument
from sipi.line_goal import seek_line_quantity

def pair(width):
    section = asymmetric_coupled_microstrip(left_width=width, right_width=.5e-3,
        gap=.95e-3-(width+.5e-3)/2, substrate_height=.5e-3, eps_r=4., tan_delta=.02,
        left_thickness=35e-6, right_thickness=50e-6, air_height=10e-3, box_width=24e-3)
    def metal(sigma, rms):
        return dict(conductivity=sigma, relative_permeability=1.,
                    roughness=dict(kind='hammerstad', rms_m=rms))
    cross = CrossSectionDocument(section,
        mesh=dict(edge_size=2.5e-6, far_size=.25e-3, grade=.075))
    return TransmissionLineDocument(cross, [1e9], materials={}, length=0.,
        schema='sipi.transmission-line/3', conductor=dict(kind='surface-boundaries',
            conductors={'positive': metal(58e6, .5e-6), 'negative': metal(35e6, 1e-6)},
            reference=metal(58e6, 0.), ground_thickness=35e-6))

goal = seek_line_quantity(pair, [.2e-3, 1e-3], 40.,
    quantity='common_forward_impedance_real', tolerance=.125, max_evaluations=24)
assert max(abs(goal.residual), abs(goal.refined_residual)) <= .125
mixed = goal.result.characteristic().mixed_mode()
assert goal.value == mixed.z_characteristic[0, 1, 1].real
assert abs(mixed.z_characteristic[0, 0, 1]) > 1e-3
selected_input = goal.document.dumps()
```

양수 범위, 정확한 순서의 이름/주파수, 길이 0, factory/검증/장/진단 시도의 계수, 원래 실패
스냅숏은 [목표 API](line_goal.md)를 따릅니다. 시도 하나는 factory를 다시 호출하지 않고,
동결된 선택 입력에서 edge size, far size, grade를 반으로 줄이는 데 예약됩니다. 요청 값과
세분 값은 같은 절대 허용오차를 만족해야 합니다. 이분법은 연속성, 단조성, 유일성, 전역
최적성의 증명이 아닙니다. 외곽 영역의 적절성은 별도 검사로 남습니다.

```python
import json
import numpy as np
zc=goal.result.characteristic().z_characteristic[0]
u=np.array([.5,.5])
np.testing.assert_allclose(goal.value,(u@zc@u).real,rtol=1e-10)
current=np.array([.5,.5])  # Ic=1 A, Id=0 A at the launch plane.
voltage=zc@current
np.testing.assert_allclose((voltage[0]+voltage[1])/2,mixed.z_characteristic[0,1,1],rtol=1e-10)
np.testing.assert_allclose(voltage[0]-voltage[1],mixed.z_characteristic[0,0,1],rtol=1e-10)
report=goal.to_dict()
assert report['scope']=='bounded-single-parameter-common-forward-line-goal'
assert report['history'][-1]['stage']=='refinement' and report['evaluations']<=24
assert goal.unit=='ohm'
json.dumps(report,allow_nan=False)
```

알려진 비직교 전력 쌍대 변환을 적용한 독립적인 scikit-rf 2.2.0 DistributedCircuit 모드가
Zc/Zcc를 상대 1e-10 이내로 확인합니다. 별도의 균형 2N 전압/전류 telegrapher 고유공간은
양의 위상 근과 같은 1e-10 관문을 사용하며, 제품 코드의 Schur 제곱근과 독립적입니다. 이것은
같은 RLGC를 비교하는 것이며, 독립적으로 추출한 기하를 비교하는 것은 아닙니다. 대칭 공통
모드와 무손실 SPD 기하평균 극한, 결합된 차동 전압, 엄격한 식별 정보, 예산, 동결된 세분,
원래 오류도 검사합니다.

등록된 40ohm 사례는 요청/세분/확장 상자 잔차가 <=.125ohm이고 외곽 상대 변화가
<=.005일 것을 요구합니다. 요청 메시는 edge 2.5µm, far .25mm, grade .075를 사용하며, 세분할
때 셋 모두를 반으로 줄입니다. box/air는 고정된 세분 메시 설정으로 24/10mm에서 36/15mm와
48/20mm로 늘립니다. 두 확장 영역 모두 같은 관문을 통과해야 하며, 연속 절대 변화는 감소해야
합니다. 이 유한 영역 경향은 무한 영역에 대한 오차 상한이 아닙니다. 이전의 far .125mm(세분
.0625mm)를 사용한 별도의 24/10mm에서 48/20mm 시험은 외곽 메시 생성 중 바뀌지 않은
300000점 자원 한도를 넘었습니다.
그 원래 실패는 보존되며 그 전체 사례는 미검증으로 남습니다. 같은 이전 메시는
30/12.5mm에서 39.9711677365ohm에 도달했지만, 별도의 24에서 30, 36mm로 가는 연구는 36mm에서
같은 자원 한도에 걸려 실패했습니다. 이것은 완전한 외곽 영역 연구로서 미검증으로 남습니다.
새 원격 한도는 요청/세분 계산을 새로 수행해 확인하며, 어떤 정확도 관문이나 자원 관문도
완화하지 않습니다. 12/5mm에서 24/10mm로 가는 별도의 40ohm 시험은
미검증입니다. 거친 메시 40.0317696120ohm과 세분 40.0497475740ohm은 절대 관문을
만족했지만, 확장 영역 39.8487339556ohm은 잔차 −.1512660444ohm으로 이를 놓쳤습니다.
상대 변화 .00501909826도 .005를 넘었습니다. 실패한 두 관문 모두 보존됩니다. 12/5mm에서 폭
.2–1mm를 사용한 별도의 원래 25ohm 시험도 미검증입니다. 끝점 값 49.0350408845/36.8947052564ohm의
잔차 부호가 같아 두 번의 시도 뒤 원래 bracket 오류가 발생합니다. 이 거부는 보존되며, 구간
내부에 해가 없다는 전역 증명은 아닙니다. 이를 성공한 시험으로 바꾸기 위해 허용오차를
완화하지 않았습니다.

이전 스칼라/차동 목표 보고서 여섯 개와 전체 RLGC 배열은 소스/설치본의 정확한 해시를
보존합니다. 기존 수치 탐색, 추출, 행렬 식은 바뀌지 않으며, 명시적 물리량 선택에 공통 좌표
1이 추가됩니다. 저장 목표/연구 버전 1–2는 여전히 이 새 물리량을 거부합니다. 선택된 선로
입력은 저장할 수 있지만 Python factory는 직렬화하지 않습니다. 이름 있는 기하·재료 입력으로
탐색을 재현하려면 [저장 목표 /3](common_forward_goal_document.md)을 사용하세요. 위의 수치
검사는 명시한 모델과 주파수 표본에 적용됩니다.
