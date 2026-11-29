# 내층 기준면을 잘라 낸 마이크로스트립

[English](../../../../../packages/sipi/cutout_reference_microstrip.md)

바깥 유전체가 얇은 기판에서 넓은 RF 선로나 선로에 맞춰야 하는 패드는 더 깊은
기준면을 씁니다. 첫 내층 기준면(L2)을 선로 아래만 잘라 내고 그다음 기준면(L3)을
기준으로 삼습니다. `cutout_reference_microstrip`이 이 단면을 만듭니다. 모든
길이는 m입니다.

- 아래 경계가 더 깊은 기준면(L3)입니다.
- `lower_height`: L3부터 내층 기준면(L2) 아랫면까지.
- `upper_height`: L2 아랫면부터 선로 아랫면까지이며 L2 동박을 **포함**하므로
  `plane_thickness`는 이보다 작아야 합니다.
- `cutout_width`: L2의 가운데 개구 폭. 남은 L2 동박은 접지 띠 두 개
  `plane_left`, `plane_right`이고 각각 폭 `plane_width`, 두께 `plane_thickness`
  (0이면 두께 0 띠)입니다.
- `lower`, `upper` 층은 유전율·손실 탄젠트를 따로 가지며, 선로는 `thickness`와
  선택적인 가운데 맞춘 `top_width`를 가집니다.

위와 옆은 열린 경계입니다. 기본 상자는 `layered_microstrip` 상자를
`cutout_width + 2 plane_width + 4 h`(h는 두 높이의 합)까지 넓힌 것이고, 상자 규칙
v2에서는 두 항과 공기가 모두 ×4입니다. `plane_width`는 L2를 물리적으로 자른
길이이므로 열린 상자처럼 따로 수렴을 확인해야 합니다.

부동소수점에서는 cutout 가장자리를 선로 가장자리에 정확히 둘 수 없고(띠는
중심과 폭으로 저장), 메시 생성기는 상자 대각선의 1e-9보다 가까운 가장자리를
거부합니다. 그래서 `cutout_width`가 그 거리 안에서 `width`나 `top_width`와
같으면 `ValueError`로 거부합니다. 구분할 수 있을 만큼 넓히거나 좁히세요(이
크기에서는 1 nm면 충분합니다). 중심에서 `cutout_width/2 + plane_width`에 있는 띠의 바깥
가장자리도 같습니다. 예를 들어 `width` 0.3 mm에 `cutout_width`와 `plane_width`가 0.1 mm이면 바깥
가장자리가 선로 가장자리 아래에 오므로 메시 전에 거부하며, 메시지가 해당 가장자리와 바꿀 거리를 알려 줍니다.

cutout이 넓어지면 단면은 `layered_microstrip`(L3 기준)에, 좁아지면 L2를
기준으로 하는 마이크로스트립에 가까워집니다.

```python
from sipi import CrossSectionDocument, cutout_reference_microstrip

section = cutout_reference_microstrip(
    width=.3e-3, cutout_width=.6e-3, plane_width=1e-3,
    lower_height=.1e-3, upper_height=.1e-3, lower_eps_r=3.6, upper_eps_r=3.9,
    thickness=18e-6, plane_thickness=18e-6, lower_tan_delta=.01, upper_tan_delta=.02,
)
mesh = dict(edge_size=4e-6, far_size=.4e-3, grade=.2)
document = CrossSectionDocument(section, mesh=mesh)
assert CrossSectionDocument.loads(document.dumps()).dumps() == document.dumps()
print(section.analyze(**mesh).z0)
```

이 템플릿은 템플릿 목록에 있습니다. `TemplateSectionDocument`(/1, /2), `z0`
임피던스 연구, 설계 목표(예: `cutout_width`를 목표 변수로)에서 쓸 수 있습니다.

## 도체 손실: ground mode

내층 면 띠는 `lower_height`에 있고 상자는 전체 적층 기준이라, 0.2/0.3 mm 층의 기본(v2) 상자에서 상자 폭 / 띠
높이가 약 200입니다(같은 상자의 `layered_microstrip`은 80). panel 풀이기는 M개와 2M개 Fourier 모드의 아래 접지
전류가 1e-10 안에서 일치해야 하는데, 비율이 클수록 이 급수가 느리게 수렴합니다. 그래서
`sipi.transmission-line/8` 선로의 기본 panel 제어는 `ground_modes`를 그 비율의 5배 이상인 2의 거듭제곱(512–4096)으로
정합니다([기본 panel 선로](default_line.md)). 여기서는 1024라 기본 손실 선로가 완료됩니다. 이 템플릿 실측(주파수
1개, 스레드 하나):

| 아래 / 위 (mm) | 비율 | 기본 `ground_modes` | 결과 |
|---|---:|---:|---|
| 0.2 / 0.3 | 200 | 1024 | 완료, 11.6 s |
| 0.15 / 0.35 | 267 | 2048 | 완료, 11.9 s |
| 0.1 / 0.4 | 400 | 2048 | 완료, 15.1 s |
| 0.07 / 0.43 | 571 | 4096 | 완료, 16.0 s |
| 0.05 / 0.45 | 800 | 4096 | 완료, 18.8 s |
| 0.03 / 0.47 | 1333 | 4096 | 완료, 27.8 s |
| 0.02 / 0.48 이하 | ≥ 2000 | 4096 | 거부 |

1024·2048·4096 모드의 C0와 전류 Gram 행렬은 1e-16 안에서 같습니다. 최대 4096을 넘으면 `analyze()`가
`PanelCurrentError`(`ValueError`)로 거부하고, `execute_saved`와 `sipi run`은 실패 영수증을 기록합니다.

```text
ground Fourier/quadrature refinement did not converge. The panel current solve refused this input with these panel controls; nothing was computed. To proceed, set current_method "volume-p1" for the P1 volume-mesh surface currents; ground_modes is already at its 4096 maximum.
```

그때는 `current_method: "volume-p1"`을 쓰세요. 명시한 panel 제어는 그대로 쓰며, 이 템플릿에서 512 모드는
거부됩니다(6e-10–6e-9). 아주 넓은 cutout(예: cutout 10 mm, 띠 5 mm)은 panel 방법이 다른 이유
`box_size: width/height must lie in [0.25, 4]`로 거부하므로 그때도 `volume-p1`을 쓰세요.
`tools/cutout_panel/ground_modes.py`와 `ground_modes_rule.py`로 이 수치를 재현합니다.

## 검증

`tests/sipi/test_cutout_reference_microstrip.py`는 하나의 명시 상자(폭 320 h,
공기 160 h)와 단일 재료(εr 3.6, w 0.3 mm, h 0.1 + 0.1 mm)에서 다음을 확인합니다.

- 12 mm cutout을 `layered_microstrip`과 비교: Z0 차이 0.059 %, `eps_eff`
  0.019 %(기준 0.2 %);
- 같은 단면을 Hammerstad–Jensen 닫힌 식(62.93 Ω, 2.7354)과 비교: `eps_eff`는
  두 메시에서 0.069 %, 0.058 %(기준 0.3 %), Z0는 모든 메시 크기를 반으로 줄이면
  0.72 %에서 0.34 %로 줄고 세분한 값이 0.5 % 이하;
- 15 mm 띠와 20 µm cutout을 0.1 mm 위층 위 마이크로스트립과 비교: Z0 차이
  0.10 %(기준 0.5 %);
- cutout 폭에 따라 Z0가 증가: 40.81 Ω(20 µm), 58.11, 62.02, 62.42 Ω(0.5, 1,
  2 mm), 62.47 Ω(12 mm);
- 기하, v1·v2 기본 상자, JSON 왕복, 문서·연구·목표 입력, cutout 가장자리 규칙을
  포함한 잘못된 입력 거부.

이 확인은 유한한 cutout 길이, stitching via, 패드 전이 같은 3차원 효과를
보장하지 않습니다.
