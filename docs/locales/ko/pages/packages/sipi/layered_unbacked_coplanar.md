# 두 기판층 unbacked coplanar 단면

[English](../../../../../packages/sipi/layered_unbacked_coplanar.md)

세 기하 팩토리는 서로 독립적인 두 기판층 위에서 신호선 옆에 유한 측면 접지를
두고, 유한 기판 아래에는 공기를 두며 아래 접지면은 두지 않습니다.

- `layered_unbacked_coplanar`: 신호선 하나. `gap`은 신호선 바닥 모서리와
  직사각형 접지 사이 간격입니다. 신호선과 접지는 구리 두께를 공유합니다.
- `coupled_layered_unbacked_coplanar`: 같은 신호선 두 개. `gap`은 두 신호선 사이
  간격이고 `ground_gap`은 바깥 모서리와 접지 사이 간격입니다.
- `asymmetric_coupled_layered_unbacked_coplanar`: 신호선 바닥 폭, 두께와
  중앙 정렬 상부 폭을 각각 지정하고, 직사각형 접지 두께를 명시합니다.
  양의 신호선은 왼쪽, 음의 신호선은 오른쪽입니다.

두 기판 높이는 모두 구리를 제외합니다. 하부 공기는 두 층과 모든 구리를 함께
이동시키므로 모든 구리 바닥은
`lower_air_height + lower_height + upper_height`에 놓입니다. 그 기본값은 기판 높이
**합의** 10배입니다. 상부 공기는 기판 표면에서 시작하며 구리를 포함합니다.
전기 문제에서 모든 외곽 경계는 절연이며, 두 유한 접지만 기준 전위를 고정합니다.
공기를 늘리는 것은 독립적인 영역 검사이지 물리적 기판 두께의 변경이 아닙니다.
중앙 접지, 아래 접지면, 추정된 3D 접지 연결은 없습니다.

```python
from sipi import layered_unbacked_coplanar, CrossSectionDocument
section = layered_unbacked_coplanar(
    width=.5e-3, gap=.2e-3, ground_width=1e-3,
    lower_height=.3e-3, upper_height=.7e-3,
    lower_eps_r=3., upper_eps_r=5.,
    lower_tan_delta=.01, upper_tan_delta=.03,
    thickness=35e-6, top_width=.4e-3,
    lower_air_height=.01, air_height=.01, box_width=.02)
text = CrossSectionDocument(section).dumps()
```

이 페이지의 팩토리는 메시나 풀이 없이 CrossSection을 만듭니다. 아래 블록은 `coupled_layered_unbacked_coplanar`,
`asymmetric_coupled_layered_unbacked_coplanar`를 밀리미터 크기 값으로 만들고, 돌려받은 신호·접지 도체와 쌍이면 두 신호
바닥 모서리 사이 간격을 확인합니다:

```python
from sipi import (
    coupled_layered_unbacked_coplanar,
    asymmetric_coupled_layered_unbacked_coplanar,
)

mm = 1e-3

section = coupled_layered_unbacked_coplanar(
    width=0.2*mm, gap=0.15*mm, ground_gap=0.2*mm, ground_width=0.5*mm,
    lower_height=0.1*mm, upper_height=0.12*mm, lower_eps_r=3.6, upper_eps_r=4.2,
    thickness=0.035*mm)
assert [t.name for t in section.traces if not t.ground] == ['positive', 'negative']
assert [t.name for t in section.traces if t.ground] == ['ground_left', 'ground_right']
left, right = sorted((t for t in section.traces if not t.ground), key=lambda t: t.x)
assert abs((right.x - right.width/2) - (left.x + left.width/2) - 0.15*mm) < 1e-12

section = asymmetric_coupled_layered_unbacked_coplanar(
    left_width=0.2*mm, right_width=0.25*mm, gap=0.15*mm, ground_gap=0.2*mm,
    ground_width=0.5*mm, lower_height=0.1*mm, upper_height=0.12*mm, lower_eps_r=3.6,
    upper_eps_r=4.2, left_thickness=0.035*mm, right_thickness=0.035*mm)
assert [t.name for t in section.traces if not t.ground] == ['positive', 'negative']
assert [t.name for t in section.traces if t.ground] == ['ground_left', 'ground_right']
left, right = sorted((t for t in section.traces if not t.ground), key=lambda t: t.x)
assert abs((right.x - right.width/2) - (left.x + left.width/2) - 0.15*mm) < 1e-12
```

단일선 `z0`, 같은 쌍의 even/odd 요약, 비대칭 쌍의 Icommon=0에서의 실수
무손실 `z_diff_forward` 여기는 기존 의미를 유지합니다.
신호선이 같지 않다고 해서 독립적인 대칭 모드가 있다는 뜻은 아닙니다. 이 API 팩토리는
단면 또는 이름 있는 템플릿 입력으로 저장할 수 있습니다. 연구와 폭 목표
문서도 같은 팩토리를 쓰며, 전용 편집 폼은 별도 단계입니다.

대표 쌍은 0.3 mm 신호선 간격과 0.2 mm 바깥 접지 간격을 더합니다.
비대칭 경우는 0.4/0.7 mm 신호선 폭, 25/45 µm 두께,
0.32/0.55 mm 상부 폭과 35 µm 접지를 씁니다. 시험은 scikit-fem 12.0.2 P1 에너지
계산에서 하부·상부 공기를 포함해 높이에 따라 복소 재료를 독립적으로 배정하며,
정규화 행렬 기준은 1e-10입니다. 메시 변경은 1% 이하로 제한하고, 상자 폭,
상부 공기, 하부 공기를 하나씩 2배로 했을 때의 변화는 이 기하에서 0.5% 이하로
제한합니다. 같은 재료로 원래 unbacked 팩토리와 비교한 차이는 0.5% 이하입니다.
진공 항등식, 상반성, 양의 에너지와 평행 이동 검사가 이 기준을 보완합니다.
이 검사는 모든 기하나 실측 보드를 검증하지 않습니다. 기존 템플릿, 허용오차와
고정된 입력 스냅숏은 바뀌지 않습니다.


## 공차·목표 저장

단일선은 z0을 받고, 같은 쌍은 z_diff 또는 명시적인 순방향 여기 진단값을 받으며,
비대칭 쌍은 z_diff_forward만 받습니다. 고정 피치는 신호선 폭에서 신호선 사이
간격을 구합니다. 유한 접지는 바깥 신호선 모서리를 따라 움직여 ground_gap을 유지하고,
하부 공기와 기판 높이는 명시적으로 유지됩니다. 접지 폭이 유효하지 않은 정규 표본은
전계를 풀지 않고 실패 행으로 남습니다. 표면 적층은 fixed_plane_spacing_m을 받지 않습니다.

대표 저장·직접 목표는 단일선 60 Ω, 각 쌍 100 Ω이며, 폭 범위는 0.4–0.7 mm,
비대칭 경우는 왼쪽 폭 0.32–0.8 mm입니다. 시작 메시는 edge 5 µm, far 0.25 mm,
grade 0.2이고, 별도 세분은 세 설정을 모두 절반으로 줄입니다. 탐색 문턱값은
0.05 Ω이며 두 최종 잔차는 모두 0.5 Ω을 만족해야 합니다. 이는 선택된 기하에서의
검사이며 명목 단면의 수렴 보고와는 별개입니다. 더 촘촘한 시작 메시도 별도 세분이
필요하며 기존 메시 점 예산을 넘을 수 있습니다. 그런 실패가 목표 기준을 완화하지는
않습니다. 저장 입력은 기존 스키마 버전을 재사용합니다.
