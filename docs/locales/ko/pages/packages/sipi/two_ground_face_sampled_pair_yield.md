# 면별 금속 주파수격자의 공동 IID 판정

[English](../../../../../packages/sipi/two_ground_face_sampled_pair_yield.md)

`TwoGroundFaceSampledForwardPairYieldDocument`는
`sipi.two-ground-face-sampled-forward-pair-yield/1`을 저장한다. 이 문서는
[면별 금속 제조격자](two_ground_face_sampled_pair_study.md)의 모든 주파수에서 두 전진파
임피던스 실수부에 대해 명시한 포함 경계를 평가한다. 제조한 행 하나가 시행 하나다.
모든 주파수/물리량 한도를 만족해야 한다. 주파수 점은 표본 수를 늘리지 않으며, 주변
수락 비율을 곱하지 않는다.

다음 예제는 계산 없이 입력을 준비하고 검사한다.

```python
from sipi.study import ImpedanceStudyDocument
from sipi.dielectric import DebyeDielectric
from sipi.two_ground_face_sampled_pair_study import TwoGroundFaceSampledForwardPairStudyDocument

source = ImpedanceStudyDocument('coupled_stripline',
    dict(width=.00043, gap=.00028, plane_spacing=.002, eps_r=4.,
         thickness=.00005, box_width=.008, trace_height=.000975),
    quantity='z_diff_forward', frequency=2e9,
    materials={'dielectric': DebyeDielectric(3., (.7,), (1e9,))},
    sampling=dict(kind='uniform', count=4, seed=19, variables=[
        dict(name='width', lower=.00043, upper=.00044)]),
    mesh=dict(edge_size=5e-6, far_size=.0001, grade=.05))
metal = dict(conductivity=58e6, relative_permeability=1., roughness=dict(kind='smooth'))
study = TwoGroundFaceSampledForwardPairStudyDocument(source,
    frequencies=[2e9, 3.5e9, 5e9],
    conductors=dict(
        positive=dict(zip(('bottom','top','left','right'),
            [dict(metal,conductivity=s) for s in (58e6,35e6,21e6,45e6)])),
        negative=dict(zip(('bottom','top','left','right'),
            [dict(metal,conductivity=s) for s in (45e6,21e6,35e6,58e6)]))),
    reference=dict(kind='surfaces', bottom=metal, top=metal, sides=None, conductors={}),
    ground_thickness=35e-6, panels_per_edge=64, ground_modes=128,
    interpolation_degree=16)
assert TwoGroundFaceSampledForwardPairStudyDocument.loads(study.dumps()).dumps() == study.dumps()
assert len(study.samples()) == 4

from sipi.two_ground_face_sampled_pair_yield import TwoGroundFaceSampledForwardPairYieldDocument
acceptance = dict(
    differential_forward_impedance_real=dict(minimum=[100.]*3, maximum=[103.]*3),
    common_forward_impedance_real=dict(minimum=[50.]*3, maximum=[52.]*3))
assessment = TwoGroundFaceSampledForwardPairYieldDocument(study,
    acceptance=acceptance, confidence=.95, minimum_yield=.8)
assert TwoGroundFaceSampledForwardPairYieldDocument.loads(assessment.dumps()).dumps() == assessment.dumps()
```

`assessment.analyze(max_evaluations=4)`는 세 주파수 모두에서 제조 행 네 개를
실행한다. 경계 단위는 ohm이며, 각 물리량에 minimum 배열과 maximum 배열을 명시해야
한다. 모든 위치에 유한 경계가 하나 이상 있어야 하며, `None`은 빠진 경계 하나를
나타낸다. 스칼라 자동 확장, 주파수 보간, 수치 솔버 기준 완화는 없다. 이 수락 한도는
명시한 공동 사건이며 장 정확도와는 별개다.

명시한 모델 아래의 IID uniform 또는 normal 추출만 허용하며, seed를 가진 변수는 한 행
안에서 상관될 수 있다. corners, sweep과 그 밖의 방법은 거부한다. 실패한 격자는 원래
분모 안의 미확정 시행 하나다. 기존의 정확한 Clopper–Pearson 포락은 unknown 라벨을
완성하는 모든 가능한 경우를 포함한다. 전부 unknown이면 [0,1]이 된다. 최소 확률은
신뢰 하한이 그 값 이상일 때만 통과하고, 상한이 그 값보다 작으면 실패하며, 그 밖에는
미결정으로 남는다. 네 개의 추출은 전달 과정을 보여 주는 예시일 뿐 생산 특성화가 아니다.

`assess_two_ground_face_sampled_pair_yield(result, acceptance=..., confidence=.95)`는
장 계산 없이 기존 면별 연구를 검사한다. source/grid, 행 순서, 표본 값, 물리량,
완료/실패 구조를 검증하며, 다른 연구 방법과 행 타입은 거부한다. 수동으로 만든 장 값을
인증할 수는 없다. 원래 행, 타입이 있는 원인, 확정된 재료, 전류/메시 근거는 결과에
그대로 남는다. 호출자 예산과 실패는 원래 연구를 따르며, 중단은 전파된다. 미확정 시행이
하나라도 있으면 저장 실행은 미완료다. 통계 실행이 완료되었다고 해서 최소 확률을
통과했다는 뜻은 아니다. CLI/요청/기록/프로젝트 복원은 다시 계산하지 않고 이 구분을
유지한다.

등록된 물리 예제는 앞 연구의 Debye 모델, 0.43–0.44 mm 폭, 0.28 mm 간격,
2/3.5/5 GHz를 사용한다. 시험 전에 공동 사건을 모든 주파수에서 Zdd 100–103 ohms,
Zcc 50–52 ohms로 고정했고, uniform 추출 네 개, seed 19, 신뢰도 0.95, 요청 확률 0.8을
사용했다. 독립적인 원소별 분류와 정확한 이항 구간이 출력을 확인한다. 앞서 수행한 끝점의
메시/패널/외곽 검사와 독립 장 검사는 별도의 근거로 남으며, 이 분류는 모든 무작위 행의
수치 불확도를 추정하지 않는다. 합성 검사는 포함 한도와 단측 한도, 임의의 행 내 상관,
unknown 라벨의 모든 완성, 잘못된 행, IID 허용 조건, 최소 확률 판정, 실패한 CLI 복원을
다룬다.

이 구간은 명시한 모델에서 IID로 추출했다는 조건 아래에서만 성립한다. 잘못된 분포,
장/모델 오차, 연속 주파수, 선택 편향, 실측 생산 수율, 브라우저/플랫폼 검증은 포함하지
않는다.

[고정 후보군 선택](two_ground_face_sampled_pair_selection.md)

[수치 해상도 교차 판정](two_ground_face_sampled_resolution_yield.md)
