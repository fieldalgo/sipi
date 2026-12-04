# 4. 제조 공차로 임피던스 수율 추정하기

[English](../../../../../../packages/sipi/tutorials/04-tolerance-and-yield.md)

<span id="4-공차-연구와-수율"></span>

[안내서](README.md) · 이전: [3. 재료·금속 손실 계산](03-materials-and-loss.md) ·
다음: [5. 계산 저장·재실행](05-saved-inputs-and-receipts.md)

공칭 50 Ω 트레이스에서 식각 선폭과 기판 두께가 각각 표준편차 10 µm로 독립적으로 변할 때를
계산합니다. 시드를 고정한 작은 연구로 임피던스 표본 8개와 47.5–52.5 Ω 안에 드는 비율의
신뢰구간을 얻습니다. 표본 8개가 모두 통과해도 높은 양산 수율을 입증하지 못하는 이유를
확인할 수 있습니다. 실제 설계에서는 [6편](06-reading-accuracy.md)으로 공칭 설계의 메시를
먼저 점검하세요. 여기서는 실습 시간을 줄이기 위해 거친 메시를 씁니다.

## 제조 편차 표집

식각 폭과 유전체 두께는 기판마다 다릅니다. 임피던스 연구는 고른 템플릿 매개변수를 표집하고
표본마다 풀며, 실패한 행까지 모든 행을 남깁니다.

```python
from sipi.study import ImpedanceStudyDocument

study = ImpedanceStudyDocument("microstrip",
    dict(width=0.35e-3, substrate_height=0.2e-3, eps_r=4.3, thickness=35e-6,
         air_height=2e-3, box_width=4e-3),
    quantity="z0",
    sampling=dict(kind="normal", count=8, seed=7, correlation=[[1, 0], [0, 1]],
                  variables=[dict(name="width", mean=0.35e-3, std=0.01e-3),
                             dict(name="substrate_height", mean=0.2e-3, std=0.01e-3)]),
    mesh=dict(edge_size=20e-6, far_size=0.2e-3, grade=0.2))
result = study.analyze()
for row in result.rows:
    print(f"w {row.parameters['width'] * 1e3:.4f} mm  "
          f"h {row.parameters['substrate_height'] * 1e3:.4f} mm  Z0 {row.impedance:.2f} ohm")
print({key: round(value, 2) for key, value in result.summary.items()})
assert len(result.rows) == 8
```

연구는 저장 문서입니다. 템플릿, 고정 매개변수 전부, 시드를 포함한 표집 모델, 물리량, 메시를
기록하므로 같은 행을 다시 계산할 수 있습니다. 다른 표집 방식은 한 변수 `sweep`, 상자의 모든
`corners`, 독립 `uniform` 표집입니다([공차 연구](../study.md)).

이 예제의 세 가지 선택은 의도한 것입니다.

- 상자(`box_width`, `air_height`)를 명시했습니다. 그러지 않으면 상자가 표집한 기판 높이를
  따라 바뀌어, 산포의 일부가 기판이 아니라 수치 상자의 변화가 됩니다.
- 예제를 빠르게 하려고 메시를 거칠게 고정했습니다. 실제 작업에는 공칭 설계에서 확인한 메시를
  쓰세요(6편). 연구는 모든 표본에 그 메시를 다시 쓰며 표본마다 세분하지 않습니다.
- 표본 8개는 인터페이스를 보여 주기 위한 것입니다. 쓸모 있는 연구에는 훨씬 많이 필요하며,
  아래 신뢰 한계가 그 이유를 보여 줍니다.

## 신뢰 한계가 있는 수율

수율 평가는 각 행을 한계 안, 한계 밖, 미해결(풀이 실패나 무효 표본)로 나누고 수율에 대한
정확한(Clopper–Pearson) 이항 구간을 줍니다.

```python
from sipi.yield_assessment import assess_impedance_yield

assessment = assess_impedance_yield(result, minimum=47.5, maximum=52.5,
                                    confidence=0.95, minimum_yield=0.5)
print("pass/fail/unresolved:", assessment.passed, assessment.failed, assessment.unresolved)
print("95 % interval for the yield:", [round(x, 3) for x in assessment.confidence_interval])
print("goal:", assessment.goal_status)
```

표본 8개가 모두 ±5 % 안이라 관측 수율은 100 %이지만 95 % 하한은 약 0.63뿐입니다. 표본
8개로는 높은 수율을 보일 수 없습니다. 하한이 50 %보다 높으므로 50 % 목표는 통과합니다.
미해결 행은 버리지 않고 구간을 넓힙니다. 구간은 표집만 다루며 메시 오차, 재료 불확실성,
잘못된 입력 분포는 포함하지 않습니다([임피던스 수율](../yield.md)).

`assess_impedance_yield`는 계산된 연구를 다시 씁니다. 연구와 한계를 한 입력으로 저장하려면
`ImpedanceYieldDocument`를 쓰세요. 저장 입력을 실행하는 방법은 5편에 있습니다.
