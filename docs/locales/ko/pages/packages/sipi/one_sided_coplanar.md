# 한쪽에만 접지가 있는 grounded coplanar 선로

[English](../../../../../packages/sipi/one_sided_coplanar.md)

보드 가장자리나 한쪽에만 ground pour가 있는 곳의 표면 선로는 한쪽에만 coplanar
접지가 있습니다. `one_sided_grounded_coplanar`가 이 단면을 만들며, 왼쪽 접지를
뺀 `grounded_coplanar` 단면과 같습니다. 모든 길이는 m입니다.

`gap`은 하나뿐인 접지 `ground_right`까지의 아랫면 가장자리 거리이고, 접지는 폭
`ground_width`, 신호와 같은 `thickness`의 직사각형입니다. 신호만 사다리꼴
(`top_width`)이 될 수 있습니다. 신호는 x = 0 중앙에 있고 기본 상자는 두 상자
규칙 모두에서 `grounded_coplanar` 상자와 같아 두 단면이 외곽 영역을 공유합니다.
접지가 왼쪽에 있으면 단면을 좌우로 뒤집으면 되고 선로 정수는 같습니다. 아래
평면은 접지, 위와 옆은 열린 경계이며 `ground_width`와 열린 상자는 따로 수렴을
확인해야 합니다.

```python
from sipi import CrossSectionDocument, one_sided_grounded_coplanar

section = one_sided_grounded_coplanar(
    width=.35e-3, gap=.2e-3, ground_width=1.5e-3, substrate_height=.2e-3,
    eps_r=4.3, thickness=35e-6, tan_delta=.02, top_width=.3e-3,
)
mesh = dict(edge_size=4e-6, far_size=.4e-3, grade=.2)
document = CrossSectionDocument(section, mesh=mesh)
assert CrossSectionDocument.loads(document.dumps()).dumps() == document.dumps()
print(section.analyze(**mesh).z0)
```

이 페이지의 팩토리는 메시나 풀이 없이 CrossSection을 만듭니다. 아래 블록은 `grounded_coplanar`를 밀리미터 크기 값으로 만들고,
돌려받은 신호·접지 도체와 쌍이면 두 신호 바닥 모서리 사이 간격을 확인합니다:

```python
from sipi import grounded_coplanar

mm = 1e-3

section = grounded_coplanar(
    width=0.2*mm, gap=0.15*mm, ground_width=0.5*mm, substrate_height=0.2*mm, eps_r=4.2,
    thickness=0.035*mm)
assert [t.name for t in section.traces if not t.ground] == ['signal']
assert [t.name for t in section.traces if t.ground] == ['ground_left', 'ground_right']
```

이 템플릿은 템플릿 목록에 있습니다. `TemplateSectionDocument`(/1, /2), `z0`
임피던스 연구와 설계 목표에서 쓸 수 있습니다.

## 검증

`tests/sipi/test_one_sided_coplanar.py`는 하나의 명시 상자(폭 80 h, 공기 40 h;
w 0.35 mm, h 0.2 mm, εr 4.3, 두께 0)에서 다음을 확인합니다.

- 접지 하나가 더하는 정전용량은 접지 둘이 마이크로스트립에 더하는 양의 절반:
  gap 0.1, 0.2 mm에서 비율 0.503, 0.501(기준 0.45–0.55), Z0는 양쪽 접지 선로와
  마이크로스트립 사이(0.1 mm에서 46.74–53.00 Ω 사이의 49.61 Ω);
- gap 5 mm에서 마이크로스트립 Z0와 0.030 % 차이(기준 0.1 %);
- 좌우를 뒤집은 단면(왼쪽 접지)의 C, C0, C_loss 차이 1.2e-5 이하(기준 1e-3,
  메시는 좌우 대칭이 아님);
- 기하가 왼쪽 접지를 뺀 `grounded_coplanar`와 같음, v1·v2 상자 일치, JSON 왕복,
  문서·연구·목표 입력, 잘못된 입력 거부.

이 확인은 유전체의 보드 가장자리, via fence, 유한한 선로 길이의 효과를 보장하지
않습니다.
