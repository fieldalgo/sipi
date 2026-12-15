# 마이크로스트립 면별 panel 선로 저장

[English](../../../../../packages/sipi/grounded_face_panel_line.md)

`GroundedFacePanelTransmissionLineDocument`는 아래 접지면 하나에 윗면·옆면이 열린 단면(단일
또는 결합 마이크로스트립, 접지 coplanar 선로)에서 도체의 면마다 다른 표면 금속을 쓰는 선로를
저장합니다. 명시적 스키마는 `sipi.grounded-face-panel-transmission-line/1`입니다.
[두 접지면 면별 panel 선로](two_ground_face_panel_line.md)에 대응하는, 아래 접지면만 있는 문서이며, 기존
[전체 표면 panel 선로](panel_line.md)의 스키마와 의미는 그대로입니다.
[버전 11 저장 선로](default_line.md#버전-11-마이크로스트립의-면별-거칠기)는 도체가
`surface-faces`일 때 이 문서를 실행합니다.

```python
from sipi import CrossSectionDocument
from sipi.grounded_face_panel_line import GroundedFacePanelTransmissionLineDocument
from sipi.templates import coupled_microstrip

smooth = {"conductivity": 58e6, "relative_permeability": 1.0, "roughness": {"kind": "smooth"}}
rough = dict(smooth, roughness={"kind": "hammerstad", "rms_m": 1e-6})
pair = coupled_microstrip(width=0.3e-3, gap=0.2e-3, substrate_height=0.2e-3, eps_r=4.0,
                          thickness=35e-6, box_width=2e-3, air_height=1e-3)
doc = GroundedFacePanelTransmissionLineDocument(
    CrossSectionDocument(pair, mesh={"edge_size": 5e-6, "far_size": 0.2e-3, "grade": 0.1}),
    [1e9, 10e9], materials={},
    conductors={name: {"bottom": rough, "top": smooth, "left": smooth, "right": smooth}
                for name in ("positive", "negative")},
    reference={"kind": "surfaces", "bottom": smooth, "top": None, "sides": None, "conductors": {}},
    ground_thickness=35e-6, length=0.02,
    panels_per_edge=64, ground_modes=512, interpolation_degree=14,
)
text = doc.dumps()
restored = GroundedFacePanelTransmissionLineDocument.loads(text)
result = restored.analyze()
result.conductor.boundary_labels   # 신호마다 네 면, 그다음 'reference:bottom'
```

엄격한 최상위 필드는 `schema`, `cross_section`, `frequency_hz`, `materials`, `conductors`,
`reference`, `ground_thickness_m`, `length_m`, `reference_ohms`, `panel`입니다. 단면은 아래
접지면과 열린 윗면·옆면을 가져야 하고, 모든 도체(신호와 접지)는 유한한 사각형 또는 경사
`Trace`여야 합니다. 다각형 도체는 거절합니다. 신호 기록은 `bottom`, `top`, `left`, `right` 네
면 금속만 가집니다(단면 전체 좌표 기준 방향, 경사 도체의 `left`·`right`는 기울어진 면).
`reference`는 `kind: "surfaces"`이고 `bottom` 평면 금속, `null`인 `top`·`sides`, 그리고 접지
도체마다 전체 금속(네 면에 같이 적용) 또는 네 면 금속을 정확히 대응시키는 `conductors`를
가집니다. 기존 bulk·거칠기·층 금속 기록을 그대로 씁니다. panel 제어값(`panels_per_edge`,
`ground_modes`, `interpolation_degree`)의 범위는 전체 표면 panel 선로와 같습니다. 정규화는 장을
풀지 않으며, 모든 면 금속의 표피 깊이·잔여 코어 규칙은 장을 풀기 전에 검사합니다.

해석은 `galerkin.panel_electrostatics.solve_grounded_rectangle_edges`를 한 번 풉니다. 그
`whole` 결과는 전체 표면 panel 선로가 푸는 결과와 비트 단위로 같고, 도체 전체 전류 계수도 같은
코드로 그 결과에서 줄입니다. 직선 변마다의 전류 Gram을 신호 단위 전류 기저로 바꾸고, 변의 끝점을
그 도체의 면과 맞춰 면 이름을 붙입니다. 아래 평면은 한 면으로 둡니다. 각 면의 표면 임피던스는 그
면의 몫에만 곱합니다: R = Σ_b Re Zs_b · parts_b, L_internal = Σ_b Im Zs_b / ω · parts_b. C·G와
외부 L은 전체 표면 panel 선로와 같은 저장 유전체 메시와 진공 C0에서 옵니다. 전류 풀이가 거절하면
(전체 표면 panel 선로처럼) `PanelCurrentError`를 내고, 다른 방법으로 바꾸지 않습니다.

`result.current_record()`는 `kind: "grounded-rectangle-face-panels"`이고 면 라벨, 부호 있는 전류,
면 전류 Gram, 측정한 변 분할 잔차, 그리고 전체 표면 panel 선로가 쓰는 것과 같은 `whole_current`
기록을 가집니다. 공통 저장 실행 경로가 이 스키마를 받습니다.

시험이 확인하는 것(`tests/sipi/test_default_line_faces.py`,
`tests/sipi/test_crosscheck_skfem_microstrip_faces.py`):

- 모든 면에 같은 금속을 주면 단일·결합 모두 전체 표면 panel 선로와 같습니다. C·G는 비트 단위로
  같고 R·L은 1e-12, S는 1e-12 안입니다. 도체마다 네 면의 합은 전체 전류 Gram과 1e-12 안에서
  같습니다.
- 이름 붙은 면은 그 면의 끝점을 가진 변이고, 접지 쪽 면이 가장 큰 전류를 가지며, 결합 쌍의
  면은 거울 대칭입니다(1e-9).
- 면 값은 패널 수에 1차로 수렴합니다. 변당 64패널에서 35 µm 옆면은 패널을 두 배로 할 때 약
  7e-3, 넓은 면은 약 2e-3 ~ 4e-3 움직입니다.
- 독립 2차 체적 해(scikit-fem, 면은 좌표로 찾음)와 비교하면 128패널에서 모든 면 성분이 1.1e-2
  안, 외삽 극한은 1.2e-3 안에서 맞습니다.

한계: 면 분할은 각 면의 1차 panel 수렴을 그대로 가집니다(변당 128패널은 정밀 선택지이고, [코너 멱 면별 선로](grounded_corner_face_panel_line.md)는 더 빨리 수렴합니다). 버전 1은 아래
평면을 나누지 않습니다(아래 버전 2는 나눕니다). 표면 법칙은 국소 섭동 법칙입니다(유한 금속 확산·코팅 모서리 없음). 실행
성공은 유전체 메시나 외곽 상자의 수렴 인증이 아닙니다.

## 버전 2: 아래 접지면의 금속 구간

`sipi.grounded-face-panel-transmission-line/2`는 버전 1에 필드 `ground_bands` 하나를 더한 것이고,
뜻은 [코너 면 선로 버전 3](grounded_corner_face_panel_line.md#버전-3-아래-접지면의-금속-구간)의 같은
필드와 같습니다. 안쪽부터 바깥쪽으로 최대 16개, 각각 `{"half_width_m", "metal"}`입니다. 구간 k는
신호 중심(신호들의 가장 왼쪽과 가장 오른쪽 x의 중점)에서 그 반폭 안이고 앞 구간 반폭 바깥인 아래
접지면이며 양쪽 모두입니다. 마지막 구간 바깥은 `reference.bottom`을 그대로 씁니다. 엔진은 자신의
상수 패널 아래 접지면 전류 코사인 급수를 구간마다 닫힌 꼴로 적분하고(galerkin
`solve_grounded_rectangle_ground_bands`), 나누지 않은 풀이의 변 전류 결과를 비트 단위로 그대로
돌려줍니다. 그래서 구간마다 전류 Gram이 면처럼 자기 표면 임피던스로 R과 내부 L에 들어갑니다. 면
기록의 라벨은 `reference:bottom` 앞에 `reference:bottom:band:1` … `reference:bottom:band:k`를
둡니다. 버전 2에서는 이 필드가 필수이고, 빈 목록이면 R, L, G, C가 버전 1과 정확히 같습니다. 버전 1은
이 필드를 읽지 않으며, 저장된 버전 1 문서(그것을 실행하는 `sipi.transmission-line/11` 선로 포함)는
바뀌지 않습니다.

```python
banded = GroundedFacePanelTransmissionLineDocument.from_dict(dict(
    doc.to_dict(), schema="sipi.grounded-face-panel-transmission-line/2",
    ground_bands=[{"half_width_m": 0.15e-3, "metal": smooth},
                  {"half_width_m": 0.35e-3, "metal": dict(smooth, conductivity=20e6)}]))
banded.to_dict()["ground_bands"][1]["half_width_m"]   # 0.00035; analyze()가 아래 접지면을 나눔
```

시험이 확인하는 것(`tests/sipi/test_grounded_face_panel_ground_bands.py`): 필드 풀이 없는 정규화와
거부(구간 16개 초과, 줄거나 같은 반폭, 상자 밖 구간 경계), 빈 목록은 버전 1과 비트 단위로 같음, 모든
구간 금속이 아래 접지면 금속과 같으면 R과 L이 버전 1과 1e-12 안이고 구간 부분의 합이 아래 접지면
전체 부분과 1e-12 안, 구간 금속이 자기 부분에만 가중됨, 상수 패널 구간 부분이 코너 면 선로 버전 3과
1e-3 안.

기본 transmission-line 버전 중 이 문서를 구간과 함께 실행하는 것은 없습니다.
`sipi.transmission-line/12` 이후 선로는 코너 면 선로를 쓰고, 그 버전 3에 같은 필드가 있습니다.
엔진의 상수 패널 구간 값은 엔진
[접지면 구간](https://github.com/fieldalgo/openphysics/blob/main/docs/locales/ko/pages/packages/galerkin/panel_electrostatics.md#접지면-구간)의
체적 비교에 포함됐습니다(상수 패널 128은 코너 계산기와 구간 척도의 2e-7 안에서 같음, 기준이 자체
검사를 맞추지 못해 사전 기준의 판정은 보류). 이 섭동 표면 법칙은 유한 접지면 안의 전류 몰림이나
접지면의 틈을 모델링하지 않습니다.
