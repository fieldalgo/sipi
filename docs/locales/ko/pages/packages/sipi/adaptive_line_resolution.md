# 예산을 제한한 메시 자동 세분

[English](../../../../../packages/sipi/adaptive_line_resolution.md)

[저장된 버전 2 요청](adaptive_resolution_document.md)은 같은 연산을 공통 실행으로 제공합니다.

`refine_line_resolution`은 기존 선로 계산을 점점 더 촘촘한 메시에 적용합니다.
제공한 더 큰 영역을 검사하기 전에, 연속한 원소별 비교 두 번이 명시적
허용오차를 만족해야 합니다. 실패한 비교도 보존하며, 수락을 얻으려고 허용오차를
바꾸지 않습니다.

```python
from sipi import stripline, CrossSectionDocument
from sipi.line_model import TransmissionLineDocument
from sipi.line_resolution import ResolutionTolerance
from sipi.adaptive_line_resolution import refine_line_resolution

section = stripline(width=.5e-3, plane_spacing=1e-3, thickness=50e-6,
                    eps_r=4., box_width=.008)
line = TransmissionLineDocument(CrossSectionDocument(section,
    mesh=dict(edge_size=5e-6, far_size=.2e-3, grade=.1)), [1e9],
    materials={}, conductor={'kind': 'perfect'}, length=.02)
larger = line.to_dict()
larger['cross_section']['box']['width'] = .016
for key in ('edge_size', 'far_size', 'grade'):
    larger['cross_section']['mesh'][key] *= .5
report = refine_line_resolution(line,
    outer_documents=[TransmissionLineDocument.from_dict(larger)],
    tolerances={'C': ResolutionTolerance(.005, 0.)}, max_levels=3, max_solves=6)
accepted_input = report.selected_evaluation
```

외곽 템플릿은 일반 [해상도 평가](line_resolution.md)의 수락 규칙에 따라 첫 번째
세분 메시 설정을 씁니다. 인접한 메시 비교 두 번이 통과하면 엔진은 그 템플릿의
메시 설정만 선택한 단계의 설정으로 바꿉니다. 그리고 각 외곽 결과를 원래 영역의
선택된 세분 결과와 비교합니다. 외곽 기준을 만족하지 못하면 `outer-unaccepted`로
멈춥니다. 영역 차이를 감추려고 물리 경계를 옮기거나 메시를 계속 줄이지 않습니다.

`max_levels`는 2에서 8, `max_solves`는 4에서 16입니다. 전체 선로 평가는
한 번씩 세고 기존 결과는 재사용합니다. 다음 세분 풀이 전에 그 비용과 필요한
모든 외곽 검사가 남은 예산 안에 들어야 합니다. 기반 메시 자원 한도도 그대로
적용됩니다. 솔버·준비 실패는 정확한 시도 입력과 단계를 보존합니다. 사용자
중단은 그대로 전파됩니다.

`stop_reason`을 읽으세요: `accepted`, `mesh-unaccepted`, `outer-unaccepted`,
`budget-exhausted` 또는 `field-failed`입니다. 뒤의 두 경우 `completed`는 거짓이며,
완료된 평가도 수락되지 않을 수 있습니다. `outer_completed`는 모든 외곽 비교가
실행됐는지 따로 알려 줍니다. `evaluations`와 `comparisons`는 완료된 모든 결과와
원소별 차이·허용량을 보존합니다. `mesh_levels`는 실패한 시도를 포함해 시도한
세분 단계 수를 셉니다. 수락되면 `selected_evaluation`은 원래 영역의 세분 결과를
가리키고, 그렇지 않으면 `None`이며 전체 이력은 그대로 남습니다.

수락은 선택한 물리량과 주어진 주파수에만 해당합니다.
유한한 비교 두 번은 절대 오차, 점근 수렴, 선택하지 않은 작은 상호 항이나
실측 정확도를 보증하지 않습니다. 원래 추출 방법, 물리 입력, 저장 요청 스키마와
수치 시험 기준은 바뀌지 않습니다. 이것은 명시적 예산을 쓰는 별도 Python API입니다.
