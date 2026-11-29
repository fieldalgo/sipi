# Dual stripline: 유전체 세 층 안의 선로 하나

[English](../../../../../packages/sipi/dual_stripline.md)

Dual stripline은 두 기준면 사이에 신호층이 둘 있는 구조입니다:
plane / core / 신호 / prepreg / 신호 / core / plane. 두 신호층의 배선은 보통
직각으로 지나가므로, 한 층의 단면에서는 다른 층 동박을 빼고 유전체 세 층을
그대로 둡니다. `dual_stripline`이 이 단면을, `coupled_dual_stripline`이 같은
층의 edge-coupled 쌍을 만듭니다. 모든 길이는 m입니다.

- `lower_height`: 아래 기준면부터 선로 아랫면까지(아래 core).
- `middle_height`: 선로 아랫면부터 중간/위 계면까지이며 동박을 **포함**합니다
  (prepreg). `thickness`는 이보다 작아야 합니다.
- `upper_height`: 계면부터 위 기준면까지(위 core).

층 이름은 `lower`, `middle`, `upper`이고 유전율과 손실 탄젠트를 따로 가지며
평균하지 않습니다. 두 기준면은 접지, 옆 벽은 절연 경계입니다. 기본 상자는
평면 간격 `b`에 대해 `max(12 b, 4 w)`이고(쌍은 `4 (2 w + gap)`까지 넓힘), 다른
스트립라인 계열처럼 두 상자 규칙에서 같으며 같은 방식의 폭 수렴 확인이
필요합니다. `top_width`는 가운데 맞춘 사다리꼴을 만들고, `gap`은 아랫면 가장자리
사이 거리이며, 쌍의 이름은 `positive`(왼쪽), `negative`(오른쪽)입니다.

위 신호층의 선로는 적층을 뒤집어 넣습니다. 위 core를 `lower_height`로 주고,
식각면(넓은 면)이 이제 아래를 향하므로 그 폭을 `width`로 줍니다. `middle`과
`upper` 재료가 같으면 `upper_height = middle_height + upper_height`인 2층
`layered_stripline`과 같고, 재료가 하나뿐이면 `offset_stripline`과 같습니다.

```python
from sipi import CrossSectionDocument, coupled_dual_stripline, dual_stripline

stack = dict(lower_height=.2e-3, middle_height=.15e-3, upper_height=.25e-3,
             lower_eps_r=3.5, middle_eps_r=4.2, upper_eps_r=3.8,
             lower_tan_delta=.005, middle_tan_delta=.02, upper_tan_delta=.01,
             thickness=18e-6)
mesh = dict(edge_size=5e-6, far_size=.1e-3, grade=.2)
single = dual_stripline(width=.15e-3, **stack)
pair = coupled_dual_stripline(width=.15e-3, gap=.15e-3, **stack)
document = CrossSectionDocument(pair, mesh=mesh)
assert CrossSectionDocument.loads(document.dumps()).dumps() == document.dumps()
print(single.analyze(**mesh).z0, pair.analyze(**mesh).even_odd()['z_diff'])
```

두 템플릿 모두 템플릿 목록에 있습니다. `TemplateSectionDocument`(/1, /2),
임피던스 연구와 설계 목표에서 단일 선로는 `z0`, 쌍은 `z_diff` 또는
`z_diff_forward`를 받습니다. 고정 평면 간격 제약(`fixed_plane_spacing_m`)은
2층 스트립라인 전용이라 여기서는 거부합니다.

## 검증

`tests/sipi/test_dual_stripline.py`가 확인하는 내용:

- 재료가 하나인 두께 0 중앙 선로를 Cohn 등각사상(Z0 50.216 Ω)과 비교: 세 번
  세분한 오차 0.98 %, 0.24 %, 0.057 %로 줄어들고 마지막은 0.5 % 이하,
  `eps_eff`는 `eps_r`와 1e-12까지 같음;
- `middle`/`upper` 재료가 같을 때 `layered_stripline`·`coupled_layered_stripline`,
  재료가 하나일 때 `offset_stripline`·`coupled_stripline`과 비교: 정규화 C,
  C_loss, C0 차이 최대 1.8e-4(기준 1e-3);
- 쌍의 C, C_loss, C0를 지정한 높이로 재료를 배정한 독립 scikit-fem 조립과
  비교: 최대 7.3e-15(기준 1e-10);
- C, C0, C_loss, L의 대칭·양의 정부호, even·odd `eps_eff`가 최저·최고 유전율
  사이, 균일 재료 불변식;
- 기하, JSON 왕복, v1·v2 상자 동일, 잘못된 입력 거부.

이 확인은 얇은 층, resin-rich·유리섬유 직조 효과, 동박 거칠기에 대한 절대
정확도를 보장하지 않습니다.
