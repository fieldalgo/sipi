# 선형 전류 면별 금속 단일 변수 설계 저장 입력

[English](../../../../../packages/sipi/two_ground_linear_corner_face_line_goal_document.md)

`TwoGroundLinearCornerFaceLineQuantityDesignDocument`는
`sipi.two-ground-linear-corner-face-line-quantity-design/1`을 저장한다. 이 문서는 중첩된
[면별 물리량 연구](two_ground_linear_corner_face_line_study.md), 목표, 절대 허용오차,
최대 시도 횟수를 담는다. callable을 직렬화하지 않고
[직접 면별 목표](two_ground_linear_corner_face_line_goal.md)를 위한 재현 가능한 factory를
묶는다. 기존 저장 입력은 자체 계약과 수치 기준을 그대로 유지한다.

다음 예제는 장 계산 없이 입력을 준비하고 정규화한다.

```python
from sipi.study import ImpedanceStudyDocument
from sipi.two_ground_linear_corner_face_line_study import TwoGroundLinearCornerFaceLineQuantityStudyDocument
source = ImpedanceStudyDocument('offset_stripline',
    dict(width=.0006, plane_spacing=.002, trace_height=.0007, eps_r=4.,
         thickness=.00005, tan_delta=.003, box_width=.008),
    quantity='z0', frequency=2e9, materials={},
    sampling=dict(kind='sweep', count=2, variables=[
        dict(name='width', lower=.00055, upper=.00065)]),
    mesh=dict(edge_size=5e-6, far_size=.0001, grade=.05))
metal = dict(conductivity=58e6, relative_permeability=1., roughness=dict(kind='smooth'))
study = TwoGroundLinearCornerFaceLineQuantityStudyDocument(source, quantity='impedance_real',
    conductors=dict(signal=dict(zip(('bottom','top','left','right'),
        [dict(metal,conductivity=sigma) for sigma in (58e6,35e6,21e6,45e6)]))),
    reference=dict(kind='surfaces', bottom=metal, top=dict(metal, conductivity=21e6), sides=None, conductors={}),
    ground_thickness=35e-6, panels_per_edge=32, ground_modes=256, interpolation_degree=24)
assert TwoGroundLinearCornerFaceLineQuantityStudyDocument.loads(study.dumps()).dumps() == study.dumps()
assert len(study.samples()) == 2

from sipi.two_ground_linear_corner_face_line_goal_document import TwoGroundLinearCornerFaceLineQuantityDesignDocument
design = TwoGroundLinearCornerFaceLineQuantityDesignDocument(study, target=58., tolerance=.05,
                                            max_evaluations=40)
assert TwoGroundLinearCornerFaceLineQuantityDesignDocument.loads(design.dumps()).dumps() == design.dumps()
```

엄격한 루트 키는 schema, study, target, tolerance, max_evaluations이다.
중첩된 면별 연구는 count=2인 sweep과, 양수이며 퇴화하지 않은 구간 하나를 제공해야 한다.
Count=2는 경계를 정할 뿐이며, 탐색 전에 그 표본을 실행하지 않는다. Study/3 또는 /4는
기하/재료 바인딩, 고정 피치, 평면 간격 변환을 유지한다. 물리량이 스칼라/쌍 입력 조건과
단위를 정한다. 실수 특성 임피던스는 ohms, 감쇠는 Np/m이다. 목표 0은 감쇠만 허용하며,
절대 허용오차는 양수여야 한다.

사전 검사는 기준(nominal)값, 양 끝점, 중점을 그 체적·패널·공동 세분 입력까지 포함해
확인한다. 이것이 구간 내부의 실행 가능성이나 목표 도달 가능성을 증명하지는 않는다.
구문 분석은 누락/추가, 중복, 유한하지 않은 필드를 거부한다. 전체 경계 연구 객체는
거부한다. 값은 분리된 스냅샷이다.

`design.solve()`와 `execute_saved(design.dumps(), max_evaluations=40)`는 같은 직접
알고리즘을 쓴다. 호스트 예산은 장 계산 전에 저장된 5..10000 시도 예산을 포함해야 한다.
세 번의 평가는 세분용으로 예약되며, 실패한 시도도 모두 센다. 원래 절대 목표와 모든
0.005 상대 기준은 그대로이다. 고정된 입력은 물리 면, 코팅, 거칠기, 기준 금속, 유전체
바인딩을 유지한다. 숨은 예비 연구, 대체 경로, 재시도는 도입하지 않는다. 실패는 형식이
있는 원인, 이력, 확보한 전류/메시 관측을 보존하며, 인터럽트는 전파된다.

요청, 기록, 프로젝트는 다시 풀지 않고 입력/결과를 묶고 다시 연다. 기존 CLI는 이
스키마를 검증하고 실행하며, 입력 바이트를 보존하고 결과 영수증을 쓴다. 브라우저 UI,
Worker 일치, 실행 파일 패키징은 별도 검증이다.

물리 저장 사례는 직접 사례의 편심 기하를 2 GHz, 58 ohms ±0.05, 폭 0.55–0.65 mm,
32→64 분할, 시도 40회로 사용한다. 실제 장 결과마다 복소 sqrt(Z/Y)와 sqrt(ZY)를 1e-12에서
대조하고, 저장 결과를 이전 직접 결과 및 정확한 설치본 영수증과 비교한다. 별도 CLI 사례는
기록된 선택 폭 0.000590625 m를 하한으로, 0.00065 m를 상한으로 하고 시도 다섯 번(끝점
두 개와 세분 세 번)을 쓴다. 이것이 전체 저장 탐색 시험을 대신하지는 않는다. 다른 검사는
네 물리량 모두, 엄격한 중첩, 입력 검사, 재료, 고정 피치, 실패 단계, 예산, 인터럽트,
프로젝트 복원을 다룬다. 이 검사들이 실측 정확도, 생산 수율, 임의 외곽 영역의 적합성을
입증하지는 않는다.

`panels_per_edge`는 변마다의 cubic 분할 수이다. 변마다 물리 패널 수는 그 값에서 6을 뺀 수이며, 물리 패널마다 밀도 모드가 두 개 있다. 물리 패널 512개와 밀도 모드 1024개 한도는 그대로이다.
