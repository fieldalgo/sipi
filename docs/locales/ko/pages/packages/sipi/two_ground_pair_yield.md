# 양면 접지 제조 표본의 동시 규격 만족 평가

[English](../../../../../packages/sipi/two_ground_pair_yield.md)

`TwoGroundForwardPairYieldDocument`는 엄격한
`sipi.two-ground-forward-pair-yield/1` 입력을 저장합니다. 명시적인
[양면 접지 제조 공차](two_ground_pair_study.md)에 차동·공통 순방향 임피던스 실수부의
포함형 상·하한을 연결합니다. 한 표본에서 두 조건을 모두 만족해야 한 번의 성공입니다.
같은 기하·재료에서 나온 두 결과의 주변 만족률을 곱하지 않습니다. 단위는 Ω입니다.

아래 예제는 장 계산 없이 준비합니다. `assessment.analyze(max_evaluations=4)`는
표본 네 개를 순서대로 추출합니다. 공통 저장 실행도 같은 예산을 사용하고 모든 행을
남깁니다. 네 표본은 계약 예시이며 생산 특성을 통계적으로 충분히 평가했다는 뜻이
아닙니다. 입력 모델에서 독립·동일분포인 시드 지정 균등·정규 추출만 허용합니다.
한 행 안의 변수 상관은 허용하지만 모서리·스윕은 iid 확률 근거가 아니므로 장 계산
전에 거부합니다. 별도 금속 법칙과 패널 설정을 보존하며 다른 전류법으로 전환하지
않습니다. 각 결과에는 적어도 하나의 한계가 필요하고 신뢰수준은 0과 1 사이,
선택적 최소 만족 확률은 [0,1]입니다.

```python
from sipi.study import ImpedanceStudyDocument
from sipi.two_ground_pair_study import TwoGroundForwardPairStudyDocument

source = ImpedanceStudyDocument('coupled_stripline',
    dict(width=.00038, gap=.00028, plane_spacing=.002, eps_r=4.,
         thickness=.00005, tan_delta=.003, box_width=.008, trace_height=.000975),
    quantity='z_diff_forward', frequency=2e9, materials={},
    sampling=dict(kind='uniform', count=4, seed=17, variables=[
        dict(name='width', lower=.00043, upper=.00044),
        dict(name='gap', lower=.00028, upper=.00030)]),
    mesh=dict(edge_size=5e-6, far_size=.0001, grade=.05))
metal = dict(conductivity=58e6, relative_permeability=1., roughness=dict(kind='smooth'))
study = TwoGroundForwardPairStudyDocument(source,
    conductors=dict(positive=metal, negative=metal),
    reference=dict(kind='surfaces', bottom=metal, top=metal, sides=None, conductors={}),
    ground_thickness=35e-6, panels_per_edge=64, ground_modes=128,
    interpolation_degree=12)
assert TwoGroundForwardPairStudyDocument.loads(study.dumps()).dumps() == study.dumps()
assert len(study.samples()) == 4

from sipi.two_ground_pair_yield import TwoGroundForwardPairYieldDocument
acceptance = dict(
    differential_forward_impedance_real=dict(minimum=90., maximum=91.),
    common_forward_impedance_real=dict(minimum=44.4, maximum=44.6))
assessment = TwoGroundForwardPairYieldDocument(study, acceptance=acceptance,
                                             confidence=.95, minimum_yield=.8)
assert TwoGroundForwardPairYieldDocument.loads(assessment.dumps()).dumps() == assessment.dumps()
```

`assess_two_ground_pair_yield(study_result, acceptance=..., confidence=.95)`는
추가 풀이 없이 기존 행을 평가합니다. 원래 계획된 표본·행 순서·변수 이름과
성공·실패 메타데이터를 검사합니다. 미해결 행도 원래 분모에 남깁니다. 표본 만족률
구간은 성공/전체부터 (성공+미해결)/전체까지입니다. 신뢰구간은 미해결 행의 모든
가능한 분류를 감싸는 기존 정확 Clopper-Pearson 포락 구간입니다. 전부 미해결이면
[0,1]입니다. 최소 확률을 요청하면 하한이 이를 만족할 때 pass, 상한이 그보다
작으면 fail, 그 외에는 undetermined입니다. 계산 실패를 통계상 성공이나 실패로
바꾸지 않습니다. 구조 검사는 수동으로 만든 장 결과의 진위를 인증하지 못합니다.

미해결 행이 있으면 저장 실행은 `incomplete`입니다. 원래 실패·전류·메시 근거·표본·
분류를 기록·프로젝트에 보존하며 다시 읽을 때 계산하지 않습니다. 중단은 전파합니다.
신뢰구간은 명시한 분포 모델을 전제로 한 표본 불확실성만 다루며 수치 오차·모델
불일치·적응적 선택·측정 오차를 포함하지 않습니다. 실측 생산 수율이 아닙니다.

독립 유한 이항 꼬리 역산, 포함 경계, 동시 사건 진리표, 모든 미해결 분류,
손상된 행 거부, 소스·설치본 기록 및 등록된 2 GHz 유한 영역 네 추출로 검사합니다.
물리 정확도·패널·체적·외곽 수렴은 별도 기준입니다. Linux 검사로 브라우저·macOS·
Windows의 새 지원을 주장하지 않습니다.
