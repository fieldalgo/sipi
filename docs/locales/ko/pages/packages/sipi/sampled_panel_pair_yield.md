# 유한 주파수 전체의 공동 iid 판정

[English](../../../../../packages/sipi/sampled_panel_pair_yield.md)

[유한주파수 고정 후보](sampled_panel_pair_selection.md)는 미리 선언한 후보군 전체에 동시 경계를 더합니다.

[다주파수 제조 표본](sampled_panel_pair_study.md) · [단일 주파수 공동 판정](panel_pair_yield.md)

`assess_sampled_panel_pair_yield`는 제조한 iid 표본 하나를 Bernoulli 시행 하나로
다룹니다. 완료된 행은 이름이 붙은 두 전방 임피던스가 주어진 모든 주파수의 포함 한계를
만족할 때만 통과합니다. 한계를 하나라도 벗어나면 그 행은 실패하며, 원자적으로 처리되는
주파수 묶음 계산이 실패하면 그 행은 미해결입니다. 주파수 점들과 두 물리량은 서로 상관될
수 있습니다. 그 개수가 제조 시편 수를 늘리지는 않으며, 각각의 주변 통과 비율을 곱하지도
않습니다.

`SampledPanelForwardPairYieldDocument`는 이를
`sipi.sampled-panel-forward-pair-yield/1`로 저장하며, 키는 정확히 `schema`, `study`,
`acceptance`, `confidence`, `minimum_yield`입니다. 중첩 문서는 iid uniform 또는 normal
표집을 사용하는 유한 주파수 쌍 연구 하나이며, sweep과 corners는 거부합니다. 행 안의
매개변수 상관은 기존 의미를 그대로 유지합니다. 연구의 양수 주파수 격자와 기준 주파수
규칙도 바뀌지 않습니다.

acceptance는 정확히 `differential_forward_impedance_real`과
`common_forward_impedance_real`을 가집니다. 각각은 주파수마다 원소가 하나씩 있는 ohm
단위의 `minimum` 배열과 `maximum` 배열을 가집니다. 원소는 null이거나 유한한 0 이상의
수입니다. 모든 물리량/주파수에서 적어도 한쪽 경계가 있어야 하며, 하한은 상한을 넘으면
안 됩니다. 스칼라 자동 확장은 없습니다. 판정 기준과 표집 설계는 평가할 자료를 관찰하기
전에 고정해야 합니다.

이 하나의 공동 사건에 대해 양쪽 꼬리가 같은 Clopper-Pearson 구간을 계산합니다. 미해결
행이 있으면 그 라벨의 가능한 모든 배정을 감싸는 구간을 계산하며 원래 분모를 유지합니다.
미리 선언한 사건 하나이므로 주파수 다중성 보정은 필요하지 않습니다. 이것은 주파수별로
따로 보고한 확률에 대한 동시 포함이나, 기준·모델·설계를 적응적으로 고르는 경우를
보장하지 않습니다. 표본 비율 경계는 기술적인 값이며 신뢰구간과 따로 보고합니다.

`minimum_yield`를 요청하면 신뢰 하한이 목표 이상일 때 `pass`, 상한이 목표보다 낮을 때
`fail`, 그 밖의 경우는 `undetermined`입니다. 목표를 생략하면 `not-requested`입니다.
이 판정은 선언한 iid 분포와 고정된 수치 사건에 관한 것입니다. 솔버, 재료, 메시, 분포
모델의 불확실성은 포함하지 않으며, 실측 생산 수율이나 연속 대역에서의 동작을 입증하지
않습니다.

평가는 저장된 원본을 재구성하고 정확한 주파수 벡터, 변수와 행의 순서, 계획된 모든 표본
벡터, 그리고 완전한 양의 유한 `(N, 2)` 값 또는 일관된 미해결 행을 검사합니다. 평가 중에는
장 계산을 하지 않습니다. 이 구조 검사는 수동으로 만든 장 값을 인증하지 않습니다. 불변
결과는 원래 행 전부, 이름 있는 한계 배열, 라벨, 개수, 표본 비율 경계, 구간을 보존합니다.
원래 입력과 실패 원인도 그대로 남습니다.

`execute_saved()`는 호출자의 행 예산을 사용합니다. 모든 장이 성공적으로 계산되면 수율
목표가 실패하더라도 실행은 `complete`입니다. 미해결 행이 하나라도 있으면 수율 판정과
독립적으로 실행은 `incomplete`입니다. 예를 들어 목표가 0이면 판정은 통과하면서 실행은
미완료로 남을 수 있습니다. 잘못된 입력, iid가 아닌 표집, 연구 전체의 표본 생성/예산
오류는 장 계산 전에 예외를 냅니다.

## 재현 가능한 재료 예제

아래의 상관된 균일 재료 행 네 개는 설명을 위해 의도적으로 넓게 정한 한계를 모두
만족합니다. 그래도 네 번의 성공으로는 95% 신뢰수준에서 0.9 공동 확률을 인증할 수
없습니다. 하한은 약 0.397635입니다. 이것은 선언한 모의 분포이며 실측 제조 모집단이
아닙니다.

```python
from sipi.dielectric import DebyeDielectric
from sipi.study import ImpedanceStudyDocument
from sipi.sampled_panel_pair_study import SampledPanelForwardPairStudyDocument
from sipi.sampled_panel_pair_yield import SampledPanelForwardPairYieldDocument
from sipi.execution import normalize_saved, execute_saved

frequencies = [0.5e9, 1e9, 2e9]
material = DebyeDielectric(3.0, (0.7,), (1e9,))
source = ImpedanceStudyDocument("coupled_microstrip",
    dict(width=0.3e-3, gap=0.2e-3, substrate_height=0.5e-3, eps_r=4,
         thickness=35e-6, air_height=2e-3, box_width=6e-3),
    quantity="z_diff_forward", frequency=frequencies[0],
    materials=dict(substrate=material, air=material),
    mesh=dict(edge_size=10e-6, far_size=0.2e-3, grade=0.1),
    material_variables={
        "strength_substrate": dict(region="substrate", path=["strengths", 0]),
        "strength_air": dict(region="air", path=["strengths", 0])},
    sampling=dict(kind="normal", count=4, seed=3,
        correlation=[[1.0, 1.0], [1.0, 1.0]], variables=[
            dict(name="strength_substrate", mean=0.7, std=0.05),
            dict(name="strength_air", mean=0.7, std=0.05)]))
study = SampledPanelForwardPairStudyDocument(source,
    conductor=dict(kind="perfect"), frequencies=frequencies)
quantities = ("differential_forward_impedance_real", "common_forward_impedance_real")
request = SampledPanelForwardPairYieldDocument(study,
    acceptance={q: dict(minimum=[0.0] * 3, maximum=[1000.0] * 3) for q in quantities},
    confidence=0.95, minimum_yield=0.9)
text = request.dumps()
assert normalize_saved(text) == text
output = execute_saved(text, max_evaluations=4)
assert output["status"] == "complete"
assert output["result"]["count"] == output["result"]["passed"] == 4
assert output["result"]["goal_status"] == "undetermined"
assert output["result"]["confidence_interval"][0] < 0.9
```

## 검증과 유효 범위

독립적인 유한 이항 합과 실시간 SciPy 정확 구간으로 일반적인 개수와 극단적인 개수를
확인합니다. 시험은 미해결 행의 모든 완성, 서로 반대인 주파수 주변 사건, 격자를 늘려도
바뀌지 않는 시편 수, 포함/비대칭/단측 한계, 잘못된 수동 행, 실행 상태와 목표 상태의
구분을 열거합니다.

0.5/1/2 GHz의 고정된 네 행 uniform 기하 사례는 모든 주파수에서 차동 109.5..110.5 ohm,
공통 39.9..40.1 ohm 한계를 사용합니다. 독립적인 균형 2N 특성 행렬이 1e-10 이내로
일치하며 같은 fail/pass/fail/fail 라벨을 만듭니다. 95% 구간은 약 [0.006309, 0.805880]이므로
선언한 0.9 목표는 실패합니다. 상관된 네 행 uniform Debye 사례는 복소 재료 식과 1e-10
이내로 일치합니다. 네 행이 모두 통과하지만 같은 0.9 목표는 미결정으로 남습니다. 독립
구간 검사는 절대 허용오차 1e-12를 사용합니다.

장 계산 사례와 표본 단계 수렴 연구는 범위가 제한되어 있습니다. 이 통계 계층은 새로운
기하/외곽 수렴 인증을 더하지 않습니다. 브라우저/Worker/EXE 연결이나 플랫폼 보장도 더하지
않습니다. 기존 저장 스키마와 단일 주파수 추론은 각자의 계약을 유지합니다.
