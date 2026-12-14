# 여러 주파수에서 두 접지면 고정 후보 비교

[English](../../../../../packages/sipi/two_ground_sampled_pair_selection.md)

`TwoGroundSampledForwardPairSelectionDocument`는
`sipi.two-ground-sampled-forward-pair-selection/1`을 저장합니다. 미리 정한 1..32개의
이름 있는 후보마다 완전한 [주파수 격자 연구](two_ground_sampled_pair_study.md)와 하나의
명시된 단위로 나타낸 음이 아닌 비용을 지정합니다. 모든 후보는 정확히 같은 순서의 주파수
벡터와 이름 있는 포함 수락 배열을 공유합니다. 기하, 재료, 금속, 패널, iid 표집 선택은
후보마다 명시적으로 남습니다.

```python
from sipi.study import ImpedanceStudyDocument
from sipi.two_ground_sampled_pair_study import TwoGroundSampledForwardPairStudyDocument

source = ImpedanceStudyDocument('coupled_stripline',
    dict(width=.00038, gap=.00028, plane_spacing=.002, eps_r=4.,
         thickness=.00005, tan_delta=.003, box_width=.008, trace_height=.000975),
    quantity='z_diff_forward', frequency=2e9, materials={},
    sampling=dict(kind='uniform', count=4, seed=17, variables=[
        dict(name='width', lower=.00043, upper=.00044),
        dict(name='gap', lower=.00028, upper=.00030)]),
    mesh=dict(edge_size=5e-6, far_size=.0001, grade=.05))
metal = dict(conductivity=58e6, relative_permeability=1., roughness=dict(kind='smooth'))
study = TwoGroundSampledForwardPairStudyDocument(source, frequencies=[2e9,3.5e9,5e9],
    conductors=dict(positive=metal, negative=metal),
    reference=dict(kind='surfaces', bottom=metal, top=metal, sides=None, conductors={}),
    ground_thickness=35e-6, panels_per_edge=64, ground_modes=128,
    interpolation_degree=12)
assert TwoGroundSampledForwardPairStudyDocument.loads(study.dumps()).dumps() == study.dumps()
assert len(study.samples()) == 4

from sipi.two_ground_sampled_pair_selection import TwoGroundSampledForwardPairSelectionDocument
other = study.to_dict()
other['study']['parameters']['plane_spacing'] = .0022
other['study']['parameters']['trace_height'] = .001075
acceptance = dict(
    differential_forward_impedance_real=dict(minimum=[89.]*3, maximum=[91.]*3),
    common_forward_impedance_real=dict(minimum=[44.]*3, maximum=[46.]*3))
selection = TwoGroundSampledForwardPairSelectionDocument([
    dict(name='first', cost=1., study=study.to_dict()),
    dict(name='second', cost=1.2, study=other)], cost_unit='relative',
    acceptance=acceptance, minimum_yield=.8, confidence=.95)
assert TwoGroundSampledForwardPairSelectionDocument.loads(selection.dumps()).dumps() == selection.dumps()
```

준비와 정규화에는 장 계산이 없습니다. `selection.analyze(max_evaluations=8)`는 계획한
여덟 행을 모두 평가합니다. 후보당 네 행은 작은 입력 예시일 뿐이며 충분한 생산 추정이
아닙니다. 후보는 결과를 관찰하기 전에 고정해야 하며, 적응형 탐색이나 재표집은 하지
않습니다. 모든 표본 생성은 첫 장 계산 전에 검사합니다. 앞 후보가 통과하거나 어떤 풀이가
미확정으로 남더라도 모든 행은 후보군 예산에 포함됩니다. 중단은 성급히 선택한 설계를
반환하지 않고 그대로 전파됩니다.

각 행은 두 임피던스와 주어진 모든 주파수에 걸친 [공동 사건](two_ground_sampled_pair_yield.md)
하나입니다. 바뀌지 않은 보수적인 정확 부동소수점 Bonferroni 배분은 후보군 오류 예산을
주파수 수나 물리량 수가 아니라 후보 수로 나눕니다. 후보끼리 서로 독립일 필요는 없지만,
각 후보 안의 행은 그 후보에 명시된 iid 모델을 따라야 합니다. 각 후보는 정확한
Clopper–Pearson 미확정 포락을 그대로 보존합니다.

인증된 후보 가운데 비용이 가장 낮은 후보를 선택하며, 동률이면 원래 순서를 따릅니다.
더 저렴한 미확정 후보는 보고서에 남으며 실제로는 적합할 수도 있습니다.
`none-certified`는 모든 후보가 요청 확률 경계를 통과하지 못했다는 뜻이고,
`undetermined`는 미확정 통계 판정이 남아 있다는 뜻입니다. 선택 결과는 전역 최적이나
연속 최적을 입증하지 않습니다. 확률 목표가 0이면 전부 unknown인 후보도 인증될 수
있으며, 그 unknown 행과 [0,1] 구간은 그대로 표시됩니다.

공유 실행, 저장 기록, 프로젝트는 모든 후보, 입력, 분류, 전류/메시 관측, 타입이 있는
실패를 보존합니다. 후보가 선택되더라도 unknown 행이 하나라도 있으면 실행은 미완료입니다.
주파수 보간, 연속 대역 보장, 실측 수율, 수치 오차 범위를 함축하지 않습니다. 물리적
정확도와 해상도는 이 선택 계약과 별개입니다.

검사는 지원하는 모든 후보 수에서의 정확한 후보군 오류 배분, 독립 이항 경계, 동률,
더 저렴한 unknown 후보, 서로 다른 표본 수, 사전 검사 실패, 엄격한 입력, 기록/프로젝트
재생을 다룹니다. 등록된 2/3.5/5 GHz Debye 사례는 고정된 폭 구간 두 개에서 각각 네 번
추출해 평가하며, 선택과 근거 보존을 확인하려고 의도적으로 넓은 [1,1000] ohm 한도를
사용합니다. 이 넓은 한도는 공학적 임피던스 사양이나 정확도 시험이 아닙니다. 기존의 물리
격자 검사는 별도로 유지됩니다. 소스와 정확한 설치 산출물을 각각 독립적으로 검사하며,
Linux 관찰 결과는 다른 플랫폼을 검증하지 않습니다.
