# 패널 전류를 명시하는 저장 선로

[English](../../../../../packages/sipi/panel_line.md)

[항별 해상도 검사](panel_resolution.md)는 패널, 체적과 외곽 영역의 일치를 구분합니다.

[버전 2](layered_panel_line.md)는 고정 금속 코팅이 있는 내포 line/7을 명시적으로 받습니다.

[명시적 두 매개변수 순방향 목표](panel_pair_goal.md)는 체적, 패널과 동시 세분 검사를 각각 더합니다.

`PanelTransmissionLineDocument`는 공유 경계 패널 진공 전류와 기존 유전체
전계 추출의 명시적 조합을 기술합니다. 그 `sipi.panel-transmission-line/1` 입력은
정확히 `schema`, `line`, `panel`을 담습니다. 내포된 `line`은 정규형
`TransmissionLineDocument`이고, `panel`은 `panels_per_edge`, `ground_modes`,
`interpolation_degree`를 저장합니다. 생성자 기본값을 써도 세 제어값을 모두 저장합니다.

내포된 도체는 `perfect` 또는 `surface-boundaries`여야 합니다. 다른 표면
모델을 암묵적으로 변환하지 않습니다. 기존 전송선로 버전 1–6과
그 기본 계산 방법은 원래 계약을 유지합니다. 패널 선로를 일반 전송선로
문서로 읽어서 선택한 전류 계산 방법을 조용히 잃을 수는 없습니다.

생성과 정규화는 메시를 만들거나 전계를 풀지 않습니다. 기존 선로 입력,
엄격한 키, 주파수·재료·금속 규칙, 아래 접지·열린 위쪽·열린 옆면 조건,
양의 도체 두께와 정수 패널 제어값을 검증합니다. 중복 키와 비유한 JSON 수는
거부합니다. 문서는 복사본을 저장하므로 입력 사전, 반환된 사전이나 내포된 선로
접근자를 바꿔도 보관된 계산 입력은 바뀌지 않습니다.

공유 패널 커널은 계산할 때 여전히 볼록성, 간격, 종횡비, 조건수와 수치 세분
검사를 수행합니다. JSON 정규화가 성공했다고 그 검사나 물리적 유효성이 통과한다는
증거는 아닙니다. [패널 도체 손실](panel_conductor.md)에 설명한 대로 정확한 공유
의존성 산출물이 필요합니다.

## 일치하는 입력으로 한 번의 계산

1. 진공 패널 전류 계수를 계산합니다. 명시적 접지 트레이스는 전압 0을
   유지합니다. `surface-boundaries`에서는 기존 금속별 표면 법칙과 표피 깊이
   제한을 적용합니다. 패널 실패는 체적 메시를 만들기 전에 전파됩니다.
2. 저장된 기하 메시 제어값으로 유전체 메시 하나를 만듭니다.
3. 기존 재료 표집과 유전체 추출을 재사용하되, 패널 C0를 진공 기준으로
   넘깁니다. 공간적으로 균일한 스칼라 유전체에서는 C와 G가 같은 C0의
   정확한 복소 유전율 배율을 따릅니다. 비균일하거나 텐서인 유전체 전계는
   기존 체적 풀이를 씁니다.
4. 표면 법칙에서 R과 내부 L을, mu_0 epsilon_0 inverse(C0)에서 외부 L을
   조립합니다. 그 결과 RLGC 행렬로 기존 균일 선로 네트워크와 선택적인 특성·모드
   진단을 계산합니다.

결과에는 패널 선로 JSON 전체, 해석된 체적 메시 제어값, 패널 설정과 전류
진단이 남습니다. R/L/G/C는 주파수별 SI 행렬입니다. 완전 도체는 명시적으로
R=0과 내부 L=0을 주면서 패널 외부 인덕턴스는 유지합니다. `characteristic()`과
기존 선로 결과 연산도 같은 행렬을 씁니다.

대체 솔버, 자동 기하 변경, 요청하지 않은 패널 세분은 없습니다. 패널 분해능,
체적 분해능과 유한 외곽 영역 크기는 서로 다른 수렴 요건입니다. 유한 패널 경계는
아래에서 접지되고 나머지 외곽 벽에서 법선 도함수가 0이므로, 정확한 무한 열린
영역이 아닙니다.

## 검증과 한계

검사는 엄격한 왕복, 바뀌지 않은 이전 저장 입력, 입력 격리,
전계 없는 정규화, 일치하는 C0와 인덕턴스, 균일 유전체 배율,
금속 조합, 단일 체적 메시, 수동·상반 네트워크를 갖는 독립 2N 특성 풀이를
다룹니다. 비균일 두 선로 연구는 원래의 세 체적 분해능과 세 외곽 크기에서
유전체 전계를 다시 계산하고, 대응하는 명시적 패널 분해능을 씁니다. 그러면
행렬 재조합으로 체적 축과 패널 축을 분리할 수 있으며, 그 조합을 추가 전계
풀이로 나타내지 않습니다.

이것은 고정 입력의 검증과 수렴 검사입니다. 역산 탐색의 성공, 임의 배치의
정확도, 재료 피팅의 유효성이나 실측 하드웨어와의 일치를 입증하지 않습니다.
기존 준 TEM과 일차 표면 임피던스 한계는 그대로입니다. 도체 내부 전류 확산,
독립적인 동박 면, 임의 비볼록 패널 기하와 분포 3D 전이는 이 경로의 범위 밖입니다.

## 사용 예

```python
from sipi import CrossSection, CrossSectionDocument, Layer, Trace
from sipi.line_model import TransmissionLineDocument
from sipi.panel_line import PanelTransmissionLineDocument
from sipi.execution import execute_saved

section = CrossSection(
    [Layer("uniform", .002, 4.2, tan_delta=.02)],
    [Trace("left", -.0003, .0005, .0002, thickness=35e-6),
     Trace("right", .0003, .0005, .0002, thickness=35e-6)],
    .004,
)
metal = dict(conductivity=58e6, relative_permeability=1.,
             roughness={"kind": "smooth"})
line = TransmissionLineDocument(
    CrossSectionDocument(section, mesh=dict(
        edge_size=10e-6, far_size=.2e-3, grade=.1)),
    [1e9, 2e9], materials={},
    conductor=dict(kind="surface-boundaries",
        conductors={"left": metal, "right": metal}, reference=metal,
        ground_thickness=35e-6),
    length=.02, schema="sipi.transmission-line/3",
)
document = PanelTransmissionLineDocument(line, panels_per_edge=16)
text = document.dumps()
assert PanelTransmissionLineDocument.loads(text).dumps() == text
output = execute_saved(text, max_evaluations=2,
                       diagnostics=["characteristic"])
assert output["status"] == "complete"
assert output["result"]["current_solver"]["settings"]["panels_per_edge"] == 16
```
