# 유한 주파수의 면별 금속 제조 표본

[English](../../../../../packages/sipi/two_ground_face_sampled_pair_study.md)

`TwoGroundFaceSampledForwardPairStudyDocument`는
`sipi.two-ground-face-sampled-forward-pair-study/1`을 저장한다. 이 문서는 순서가 있는
기하·유전체 표본을 명시적으로 증가하는 2..64개의 양수 주파수에서
[면별 금속 선로](two_ground_face_panel_line.md)에 연결한다. 각 제조 행은 격자 전체에서
기하/재료 표본 하나를 유지하며, 물리적 면의 금속, 코팅, 거칠기, 기준 법칙은 고정된다.
Re(Zdd)와 Re(Zcc)는 별도의 Ic=0 전방 여기와 Id=0 전방 여기를 나타내며, 독립적인 전파
모드가 아니다.

다음 예제는 계산 없이 입력을 준비한다.

```python
from sipi.study import ImpedanceStudyDocument
from sipi.dielectric import DebyeDielectric
from sipi.two_ground_face_sampled_pair_study import TwoGroundFaceSampledForwardPairStudyDocument

source = ImpedanceStudyDocument('coupled_stripline',
    dict(width=.00043, gap=.00028, plane_spacing=.002, eps_r=4.,
         thickness=.00005, box_width=.008, trace_height=.000975),
    quantity='z_diff_forward', frequency=2e9,
    materials={'dielectric': DebyeDielectric(3., (.7,), (1e9,))},
    sampling=dict(kind='corners', variables=[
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
assert len(study.samples()) == 2
```

`study.analyze(max_evaluations=2)` 또는 공유 `execute_saved`가 계산을 수행한다. 길이는
미터, 주파수는 Hz, 결과는 ohm이다. 원본 연구가 첫 주파수를 고정한다. 기존 study/3 및
/4의 기하/재료 바인딩, 고정 피치, seed, corner/sweep/IID와 상관의 의미는 그대로 유지된다.
표집된 유전체 모델은 주파수 의존성을 유지한다. 주파수마다 따로 재표집하지 않으며,
자동 세분이나 실패 행 재시도도 없다.

예산은 개별 주파수가 아니라 실패를 포함한 전체 제조 행을 센다. 2..10000을 허용하며,
한도가 부족하면 장 계산 전에 거부한다. 공칭 전체 격자 정규화는 장 계산 없이 이루어지지만
모든 표본 입력이 실행 가능함을 증명하지는 않는다. 알 수 없는 필드, 빠진 필드, 중복 필드,
형식이 잘못된 필드, 유한하지 않은 필드는 거부한다. 한 주파수가 실패하면 그 행 전체가
unknown이 된다. 유효하지 않은 행, 중복 행, 상관된 행도 원래 순서와 표본 값을 유지한다.

각 행은 확정된 재료, 정확한 선로 입력, 실패 단계, 타입이 있는 원인과 얻을 수 있었던
전류/메시 근거를 보존한다. 이후 행은 계속 실행되며, 중단은 전파된다. 요약은 모든 행이
성공했을 때만 존재하며, 명시된 표본 집합을 기술한다. 요약은 생산 수율, 신뢰 경계,
연속 대역 성능을 입증하지 않는다. 성공한 유전체 메시는 이 요청 안에서 재사용될 수 있지만,
전체 경계 전류 캐시는 선택되지 않는다. 기존 단일 주파수 방법과 저장 스키마는 바뀌지 않는다.

공유 요청, 결과 기록, 프로젝트, CLI 파일은 완료 실행과 미완료 실행을 모두 보존한다.
결과를 복원할 때 계산하지 않는다. 호출자 예산, 입력 바이트 한도, 지원하지 않는 진단에
대한 장 계산 전 허용 검사는 그대로 유지된다.

물리 검사는 두 폭 끝점 0.43/0.44 mm와 간격 0.28mm, 평면 간격 2mm, 두께 50마이크로미터,
높이 0.975mm를 8mm 상자 안에서 사용한다. 2/3.5/5GHz에서 균일 유전체는 eps_inf 3,
강도 0.7, 극점 1GHz를 가진다. 두 신호의 면별 전도도 배치는 서로 반대이며, 두 접지 모두
58MS/m를 사용한다. 모든 격자를 별도의 단일 주파수 RLGC와 1e-12로, 그리고 전류/메시
식별 정보와 정확히 비교한다. 독립적인 복소 행렬 전방 값은 1e-10을 사용한다. 원래의
Debye C/G-to-C0 및 외부 L 항등식도 여전히 만족해야 한다.

두 끝점 모두 별도의 [유한 해상도 평가](two_ground_face_resolution.md)도 받는다.
64/128 패널, 128/256 모드, 차수 16, 각각 독립적으로 반으로 줄인 체적 설정, 결합 세분,
그리고 512/1024 모드의 16/32mm 상자를 사용한다. R, 내부/외부 L, C, G, C0의 모든 원소에
상대 0.01/절대 0을 적용한다. 관측은 판정보다 먼저 기록된다. 합성 검사는 독립적인
모드/통계 기준, 64개 주파수, 상관, 실패 단계, 보존된 면/코팅 법칙, 재료 바인딩, 예산,
CLI 복원을 다룬다. 이 검사는 임의 상자, 모든 재료, 연속 대역, 실측 정확도, 다른 플랫폼을
검증하지 않는다.

[격자 전체 공동 IID 판정](two_ground_face_sampled_pair_yield.md)
