# 두 기판층 위의 grounded coplanar 구리

[English](../../../../../packages/sipi/layered_grounded_coplanar.md)

세 팩토리는 유한 폭 측면 접지와 아래 기준면을 유지하면서 모든 구리 아래에
서로 다른 두 기판층을 지정합니다.

- `layered_grounded_coplanar`: 신호선 하나. `gap`은 신호선 바닥 모서리와 접지 사이 간격입니다.
- `coupled_layered_grounded_coplanar`: 같은 신호선 두 개. `gap`은 두 신호선 사이 간격이고
  `ground_gap`은 각 바깥 신호선 모서리와 인접 접지 사이 간격입니다.
- `asymmetric_coupled_layered_grounded_coplanar`: 왼쪽·오른쪽 신호선의 폭, 두께와
  선택적인 중앙 정렬 상부 폭을 각각 지정합니다. 접지 두께는 명시합니다.

`lower_height`와 `upper_height`는 모두 구리를 제외합니다. 모든 도체 바닥은
두 높이의 합에 놓입니다. 각 층은 유전율과 손실 탄젠트를 따로 가집니다. 아래
기준면과 두 유한 측면 접지는 같은 기준 전위를 공유하며, 상자의 위쪽과 측면 경계는
열린 벽입니다. 공기 높이는 구리를 포함합니다. 접지는 직사각형입니다.
단일선과 같은 쌍 팩토리는 신호선과 접지가 구리 두께를 공유합니다.
비대칭 팩토리는 신호선에서 접지 두께를 추정하지 않습니다. 신호선의 사다리꼴 폭은
위에서 정의한 바닥 모서리 간격을 바꾸지 않습니다. 신호선 사이에 중앙 접지는
없습니다. 신호선 바닥 전체 범위는 중앙에 놓입니다.

```python
from sipi import layered_grounded_coplanar, CrossSectionDocument
section = layered_grounded_coplanar(
    width=.5e-3, gap=.2e-3, ground_width=1e-3,
    thickness=35e-6, top_width=.4e-3,
    lower_height=.3e-3, upper_height=.7e-3,
    lower_eps_r=3., upper_eps_r=5.,
    lower_tan_delta=.01, upper_tan_delta=.03,
    box_width=.02, air_height=.01,
)
document = CrossSectionDocument(section,
    mesh=dict(edge_size=5e-6, far_size=.25e-3, grade=.2))
line = document.analyze()
```

이 페이지의 팩토리는 메시나 풀이 없이 CrossSection을 만듭니다. 아래 블록은 `coupled_layered_grounded_coplanar`,
`asymmetric_coupled_layered_grounded_coplanar`를 밀리미터 크기 값으로 만들고, 돌려받은 신호·접지 도체와 쌍이면 두 신호
바닥 모서리 사이 간격을 확인합니다:

```python
from sipi import (
    coupled_layered_grounded_coplanar,
    asymmetric_coupled_layered_grounded_coplanar,
)

mm = 1e-3

section = coupled_layered_grounded_coplanar(
    width=0.2*mm, gap=0.15*mm, ground_gap=0.2*mm, ground_width=0.5*mm,
    lower_height=0.1*mm, upper_height=0.12*mm, lower_eps_r=3.6, upper_eps_r=4.2,
    thickness=0.035*mm)
assert [t.name for t in section.traces if not t.ground] == ['positive', 'negative']
assert [t.name for t in section.traces if t.ground] == ['ground_left', 'ground_right']
left, right = sorted((t for t in section.traces if not t.ground), key=lambda t: t.x)
assert abs((right.x - right.width/2) - (left.x + left.width/2) - 0.15*mm) < 1e-12

section = asymmetric_coupled_layered_grounded_coplanar(
    left_width=0.2*mm, right_width=0.25*mm, gap=0.15*mm, ground_gap=0.2*mm,
    ground_width=0.5*mm, lower_height=0.1*mm, upper_height=0.12*mm, lower_eps_r=3.6,
    upper_eps_r=4.2, left_thickness=0.035*mm, right_thickness=0.035*mm)
assert [t.name for t in section.traces if not t.ground] == ['positive', 'negative']
assert [t.name for t in section.traces if t.ground] == ['ground_left', 'ground_right']
left, right = sorted((t for t in section.traces if not t.ground), key=lambda t: t.x)
assert abs((right.x - right.width/2) - (left.x + left.width/2) - 0.15*mm) < 1e-12
```

이들은 기하 팩토리이며, 결과는 `CrossSectionDocument`로 저장합니다.
이름 있는 팩토리는 TemplateSectionDocument, 임피던스 연구와 폭 목표 문서도
지원합니다. 로컬 워크벤치는 세 기하 모두에 전용 폼을 제공하며, 저장된 제어값과
native/Worker 네트워크 계산을 연결합니다. 스칼라 `z0`은 단일선에, even/odd 요약은
같은 쌍에 적용됩니다. 비대칭 쌍은 Icommon=0에서의 실수 무손실 `z_diff_forward` 여기를
쓰며 독립적인 대칭 모드를 가정하지 않습니다. 구리 손실, 거칠기,
주파수 의존 재료와 3D 접지 연결은 추정하지 않습니다.

대표 시험은 위 치수를 씁니다. 같은 쌍은 0.3 mm 신호선 간격과 0.2 mm 접지 간격을
더합니다. 비대칭 쌍은 0.4/0.7 mm 폭, 25/45 µm 두께, 0.32/0.55 mm 상부 폭과
35 µm 접지를 씁니다. 독립 scikit-fem 12.0.2 P1 에너지 계산은 같은 기하 메시에서
높이 기반 복소 재료 계수와 진공 계수를 따로 배정합니다. 사전 등록한 정규화
행렬 기준은 1e-10입니다. 메시 변경에 따른 C와 해당 임피던스 변화는 각각
1% 이하이고, 상자 폭이나 공기 높이를 하나씩 2배로 했을 때의 변화는 0.5% 이하입니다.
같은 재료를 단일 기판과 비교한 차이는 0.5% 이하입니다.
이 검사는 해당 기하를 검증할 뿐 모든 접지 폭이나 실측 보드를 검증하지 않습니다.

검증된 기준 환경에서
`PYTHONPATH=src OPENPHYSICS_REQUIRE_CROSSCHECK=1 python -m pytest -q tests/sipi/test_layered_grounded_coplanar.py`를
실행합니다. 실패한 시도는 보존하고, 다른 물리적 범위를 고를 때는 메시와 외곽을
따로 확인합니다.

## 저장 공차·목표 역산

저장된 연구는 기판과 접지 치수를 각각 보존합니다. 단일선은 `z0`을 받고,
같은 쌍은 `z_diff` 또는 명시적인 `z_diff_forward` 진단값을 받으며,
비대칭 쌍은 `z_diff_forward`만 받습니다. 고정 피치는 신호선 중심 사이의 상대 간격을
유지하고 폭에서 신호선 간격을 구합니다. 유한 측면 접지는 바깥 신호선 모서리를 따라
움직여 지정한 `ground_gap`을 유지하며, 절대 위치는 고정되지 않습니다. 표면 적층은
`fixed_plane_spacing_m`을 거부합니다. 접지 폭이 유효하지 않은 정규 표본은 전계를
풀지 않고 실패 행으로 남깁니다.

대표 저장 목표는 단일선 60 Ω, 각 쌍 100 Ω입니다. 폭 범위는 단일·같은 쌍 폼에서
0.4–0.7 mm, 비대칭 폼에서는 왼쪽 폭 0.32–0.8 mm입니다. 상부 폭과 접지 두께를
포함한 나머지 치수는 명시적으로 유지됩니다. 이 목표는 edge 크기 2.5 µm, far
크기 0.125 mm, grade 0.1, 탐색 잔차 0.1 Ω, 최종 허용오차 0.5 Ω을 씁니다.
크기와 grade를 절반으로 줄인 별도 메시도 최종 허용오차를 만족해야 합니다.
저장 실행과 직접 실행은 같은 평가 이력을 남기며, 입력을 읽고 정규화하는 단계에서는
전계를 풀지 않습니다. 기존 JSON 스키마 버전을 재사용합니다.
