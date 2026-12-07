# 코너 멱 패널로 푸는 저장 마이크로스트립 면별 선로

[English](../../../../../packages/sipi/grounded_corner_face_panel_line.md)

`GroundedCornerFacePanelTransmissionLineDocument`는
[마이크로스트립 면별 panel 선로](grounded_face_panel_line.md)와 같고, 도체 전류만 galerkin의
코너 멱 패널 풀이에서 받습니다. 명시 스키마는 `sipi.grounded-corner-face-panel-transmission-line/1`입니다.
상수 패널 문서와, 그 문서를 실행하는 버전 11 저장 선로의 스키마와 의미는 바뀌지 않습니다.
거친 면 옆에 매끈한 면이 있는 경우처럼 면별 값이 중요할 때 이 문서를 씁니다.

```python
from sipi import CrossSectionDocument
from sipi.grounded_corner_face_panel_line import GroundedCornerFacePanelTransmissionLineDocument
from sipi.templates import coupled_microstrip

smooth = {"conductivity": 58e6, "relative_permeability": 1.0, "roughness": {"kind": "smooth"}}
rough = dict(smooth, roughness={"kind": "hammerstad", "rms_m": 1e-6})
pair = coupled_microstrip(width=0.3e-3, gap=0.2e-3, substrate_height=0.2e-3, eps_r=4.0,
                          thickness=35e-6, box_width=6e-3, air_height=2.8e-3)
doc = GroundedCornerFacePanelTransmissionLineDocument(
    CrossSectionDocument(pair, mesh={"edge_size": 2e-5, "far_size": 0.4e-3, "grade": 0.3}),
    [1e9, 10e9], materials={},
    conductors={name: {"bottom": rough, "top": smooth, "left": smooth, "right": smooth}
                for name in ("positive", "negative")},
    reference={"kind": "surfaces", "bottom": smooth, "top": None, "sides": None, "conductors": {}},
    ground_thickness=35e-6, length=0.02,
)   # panels_per_edge=64, ground_modes=512, interpolation_degree=24, extrapolate=True
result = GroundedCornerFacePanelTransmissionLineDocument.loads(doc.dumps()).analyze()
```

필드, 금속, 단면 규칙은 `sipi.grounded-face-panel-transmission-line/1`과 같습니다. `panel`에는 코너
제어값이 들어갑니다.

- `panels_per_edge`: 짝수. 외삽하면 16..256, 외삽하지 않으면 16..512.
- `ground_modes`: 짝수, 64..4096.
- `interpolation_degree`: 24로 고정.
- `extrapolate`: 참 또는 거짓. 기본값은 참.

가장 세밀한 풀이는 4096패널 이내여야 하며, 정규화가 이를 장 풀이 없이 검사합니다. 옆 벽이나
상자 위쪽에 자기 크기보다 가까운 트레이스(예: 2 mm 템플릿 상자의 결합 쌍)는 엔진의 벽 비례 상자가
처리합니다. 이 상자는 클러스터 가까이에서 벽의 영상을 따라갑니다. 이런 상자가 256개보다 많이
필요한 클러스터(벽에 거의 닿은 트레이스)는 해석 중에 엔진이 거절합니다.
[transmission-line/12](default_line.md#버전-12-마이크로스트립의-코너-멱-면-패널)는 마이크로스트립의 면별 금속에
이 문서를 기본으로 실행합니다.

**계산 방식.** 해석은 `galerkin.panel_electrostatics.solve_grounded_corner_rectangle_edges`를
한 번 부릅니다. 도체의 각 변 양 끝에는 코너 멱 밀도를, 그 사이에는 상수 패널을 둡니다. 기본값인
`extrapolate`에서는 엔진이 n과 2n 구간으로 풀고 2·값(2n) − 값(n)을 돌려줍니다. 면, 아래 평면,
접지 트레이스는 상수 패널 문서의 코드로 이름을 붙이고 축약합니다. C, G, 외부 L은 같은 저장
유전체 메시에서 오고, 표면 법칙은 면마다 적용됩니다. `result.current_record()`는
`kind: "grounded-corner-power-face-panels"`(도체 전체 전류는
`"grounded-corner-power-panels"`)를 쓰고 네 제어값을 기록합니다.

**정확도와 비용.** 엔진은 기본값을 0.3 mm × 35 µm 마이크로스트립과 결합 쌍의 저장된 체적
기준과 비교했습니다. 면 성분 28개가 모두 기준 불확도 안에 있었고 최대 오차는 5.8e-4였습니다. 상수 패널
64개의 옆면 오차는 약 7e-3이다
([엔진 문서](https://github.com/fieldalgo/openphysics/blob/main/docs/locales/ko/pages/packages/galerkin/panel_electrostatics.md#아래-접지-코너-패널)).
아래 SIPI 교차 검증에서는 같은 단면을 Trace 면 이름으로 붙였을 때 2단계 2차 체적 극한과
6.9e-4(단일), 1.3e-3(쌍) 안에서 맞습니다. 전류 풀이는 Linux 컨테이너에서 단일 스트립 약 8초,
쌍 약 15초가 걸리고, 상수 패널 64개는 1초 미만입니다.

시험이 확인하는 것(`tests/sipi/test_grounded_corner_face_panel_line.py`,
`tests/sipi/test_crosscheck_skfem_microstrip_faces.py`):

- 정규화가 장 풀이 없이 제어값, 여유 거리, 패널 예산을 허용하고, 잘못되거나 빠진 제어값을
  거절합니다.
- 단일 스트립의 면 값은 엔진의 변 값에 이름만 다시 붙인 것입니다.
- 접지 coplanar 선로는 전류를 접지 트레이스의 면까지 나눕니다.
- 변당 128패널인 상수 패널 문서와 비교하면 C·G는 비트 단위로 같고, L은 1e-4 안에서 맞으며,
  면 금속이 다를 때 R은 8.9e-4(단일), 1.3e-3(쌍) 다릅니다.
- 독립 scikit-fem 체적 해와 비교하면 기본값의 면 값은 체적 극한과 2e-3 안에서 맞고, 상수 패널
  128개보다 가깝습니다.

**한계.**

- 외삽은 한 번의 코너 풀이가 엔진의 사전 등록 기준에 실패한 뒤 고른 것이며, 엔진 문서에도
  그렇게 적혀 있습니다.
- 두 풀이를 조합한 값은 거친 설정에서 양의 준정부호를 잃을 수 있습니다. 접지 coplanar 선로는
  16구간에서 거절되고 32·64구간은 통과합니다.
- 아래 평면은 나누지 않습니다.
- 코너 지수는 균질한 바깥 매질을 가정합니다.
- 표면 법칙은 국소 섭동 법칙입니다.
- 실행에 성공했다고 유전체 메시나 바깥 상자의 수렴이 입증되지는 않습니다.

## 버전 2: 세 단계 외삽

`sipi.grounded-corner-face-panel-transmission-line/2`는 버전 1의 필드, 제어값, 기본값을 그대로 쓰고,
엔진에 2·값(2n) − 값(n) 대신 세 단계 외삽 (값(n/2) − 18·값(n) + 32·값(2n)) / 15를 요청합니다. 신호
옆 접지 스트립의 아랫면에서 64구간에도 아직 큰, 1/n⁴처럼 줄어드는 단계 오차 항을 없애며, 이로써
엔진의 벽 가까운 평가가 사전 등록한 기준을 모두 통과합니다([엔진 문서](https://github.com/fieldalgo/openphysics/blob/main/docs/packages/galerkin/panel_electrostatics.md#grounded-corner-panels-near-the-walls)).
`extrapolate`가 참이면 `panels_per_edge`는 32..256의 4의 배수여야 하며 정규화 단계에서 확인합니다.
실행 기록의 `current_solver.settings`에 `extrapolation_stages: 3`이 더해집니다. 버전 1은 두 단계를
유지하므로 저장 문서와 결과가 바뀌지 않습니다(SIPI가 엔진에 `extrapolation_stages=2`를 넘깁니다).
[transmission-line/13](default_line.md#버전-13-마이크로스트립의-세-단계-외삽)이 이 버전을 기본으로 실행합니다.
