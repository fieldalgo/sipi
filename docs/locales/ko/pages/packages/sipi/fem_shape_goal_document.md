# 저장형 FEM 전류 목표 역산

[English](../../../../../packages/sipi/fem_shape_goal_document.md)

`FEMShapeLineQuantityDesignDocument`는 [유계 FEM 목표](fem_shape_goal.md)를 위한
재현 가능한 단일 변수 생성기를 저장합니다. 엄격한 다섯 키는 `schema`, `study`,
`target`, `tolerance`, `max_evaluations`이며, 스키마는
`sipi.fem-shape-line-quantity-design/1`입니다. 안에 든
`FEMShapeLineQuantityStudyDocument`가 목표량, 기하, 고정된 양의 주파수, 유전체 모델,
고정된 경계 금속, 메시 제어값을 제공합니다.

```python
from sipi.study import ImpedanceStudyDocument
from sipi import FEMShapeLineQuantityStudyDocument, FEMShapeLineQuantityDesignDocument

source = ImpedanceStudyDocument(
    'stripline', dict(width=.0004, plane_spacing=.002, eps_r=4.,
                     thickness=.00005, box_width=.008),
    quantity='z0', frequency=2e9, materials={},
    mesh=dict(edge_size=5e-6, far_size=.0002, grade=.1),
    sampling=dict(kind='sweep', count=2,
                  variables=[dict(name='width', lower=.00039, upper=.00041)]))
metal = dict(conductivity=58e6, relative_permeability=1.,
             roughness=dict(kind='smooth'))
study = FEMShapeLineQuantityStudyDocument(
    source, conductors={'signal': metal}, reference=metal,
    ground_thickness=35e-6, quantity='impedance_real')
goal = FEMShapeLineQuantityDesignDocument(study, target=70.35,
                                        tolerance=.2, max_evaluations=12)
assert FEMShapeLineQuantityDesignDocument.loads(goal.dumps()).dumps() == goal.dumps()
# design = goal.solve()
```

count=2인 스윕과 양의 경계를 가진 변수 정확히 하나를 요구합니다. 이 경계는 탐색
구간을 정의할 뿐, 예비 장 계산 두 번을 뜻하지 않습니다. 목표 계산 전에 원래 연구를
해석하지 않습니다. 기존의 고정 피치·적층 높이 변환과 유전체 숫자 leaf 변환으로 각
후보를 만듭니다. 금속은 고정되며, 50Ω 기준의 길이 0 선로는 원래 연구의 단일 또는
명시적 차동·공통 구동 해석을 유지합니다. 정규화는 장 계산 없이 수행합니다.

목표와 허용오차는 선택한 양의 단위를 가집니다. Re Zc, Re Zdd, Re Zcc는 ohm, 감쇠는
Np/m입니다. 목표 0은 감쇠에만 허용하며, 허용오차는 모두 양수입니다. 시도 예산은
3부터 10000까지의 정수이며, 동결 입력 메시 세분 한 번을 예약분으로 포함합니다. 내부
정전용량·속도 풀이가 아니라 시도를 셉니다. 공통 실행 예산이 저장된 예산보다 작으면
풀기 전에 요청을 거부합니다.

선택한 결과와 세분한 결과는 모두 같은 절대 목표 허용오차를 만족해야 하며, FEM 상대
메시 변화 한계 0.005는 그대로입니다. 기존 전류 미분, 원래 기울기 플럭스, 금속 허용
기준은 바뀌지 않습니다. 이분 탐색과 그 유일성·전역 보장의 부재, 별도의 외곽 영역·물리
유효성 요건은 직접 API와 정확히 같습니다.

공통 저장 실행은 두 전류 기록을 포함한 전체 설계를 돌려줍니다. 형식이 있는 목표
실패는 `status: failed`, null 결과, 전체 오류 사전을 남깁니다. 오류 사전에는 시도 수,
성공 이력, 실패한 매개변수·입력, 단계, 완료되었거나 부분적인 전류 근거가 들어갑니다.
실행 기록 /1, /2와 프로젝트는 계산을 다시 하지 않고 이 영수증을 보존합니다. 취소는
전파됩니다. 이 래퍼는 실패를 부분적으로 수락된 설계로 바꾸지 않습니다.

검증은 직접 API와 맞춘 실제 단일·차동 저장 폭 목표, 독립 특성량 제곱근, 장 계산 없는
재료·피치 매핑, 완료·실패 기록과 프로젝트의 정확한 왕복을 씁니다. 전달 전용 시험은
이미 계산한 설계를 명시적으로 다시 씁니다. 별도의 실제 저장 목표로 직접 API 문서에 있는
유계 유전체 손실 감쇠 예와 공통 구동 폭 예도 검증하며, 절대 목표와 0.005 메시 변화
기준은 바뀌지 않습니다. 이것으로 새 플랫폼 지원, 런타임 보장, 경험적 정확도가
확립되지는 않습니다. 기존 스키마와 기본값은 바뀌지 않습니다.
