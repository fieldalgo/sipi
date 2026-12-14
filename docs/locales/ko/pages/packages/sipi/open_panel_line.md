# 접지 평면 없는 저장 panel 선로

[English](../../../../../packages/sipi/open_panel_line.md)

`OpenPanelTransmissionLineDocument`(`sipi.open-panel-transmission-line/1`)는
아래, 위, 옆이 모두 열린 단면(예: unbacked coplanar 템플릿)을 위한
[panel 선로](panel_line.md)입니다. 접지 평면이 없으므로 접지 트레이스가 기준이며
귀환 전류 전체를 나릅니다. 필드는 정확히 `schema`, `line`, `panel`입니다. `panel`은
`panels_per_edge`(1–256)와 `interpolation_degree`(10, 12, 14 또는 16)를 담으며,
접지 모드는 없습니다. 내포된 선로는 전송선로 /1부터 /7까지이며, 도체는
`perfect` 또는 `surface-boundaries`이고 도체 두께는 양수여야 합니다.

```python
from sipi import CrossSectionDocument
from sipi.templates import unbacked_coplanar
from sipi.line_model import TransmissionLineDocument
from sipi.open_panel_line import OpenPanelTransmissionLineDocument

metal = dict(conductivity=58e6, relative_permeability=1., roughness=dict(kind='smooth'))
line = TransmissionLineDocument(CrossSectionDocument(unbacked_coplanar(width=.3e-3, gap=.2e-3,
    ground_width=1e-3, substrate_height=.2e-3, eps_r=4, thickness=35e-6)), [1e9, 5e9],
    materials={}, length=.02, schema='sipi.transmission-line/3',
    conductor=dict(kind='surface-boundaries', ground_thickness=35e-6,
                   conductors={'signal': metal}, reference=metal))
saved = OpenPanelTransmissionLineDocument(line, panels_per_edge=64, interpolation_degree=12)
result = saved.analyze()
```

진공 전류는 공유 열린 상자 panel 해법
(`galerkin.panel_electrostatics.solve_open_rectangle`)에서 나옵니다. 이 해법은 상자 네
벽 모두에서 법선 플럭스 0, 즉 체적 메시와 같은 열린 경계를 쓰고, 모든 접지
트레이스를 전압 0으로 유지합니다. 이 전류가 진공 정전용량과 외부 L을 줍니다.
기존 유전체 해법은 저장된 체적 메시에서 C와 G를 주고, 기존 경계별 표면 법칙은
R과 내부 L을 주며, 모든 접지 트레이스가 기준 금속 하나를 공유합니다.
`ground_thickness`는 체적 경로와 같은 기준 표피 깊이 검사에 들어갑니다. 생성과
정규화는 전계를 풀지 않습니다. 공유 커널의 수락 검사(볼록 다각형, 폭/높이
[0.25, 16], 벽 거리에 비례하는 보간 상자)와 1e-10 세분 검사는
`analyze()`에서 실행됩니다. 거부된 계산을 체적 방법으로 대체하지 않습니다.

`execute_saved`와 `sipi run`은 선로 결과를 반환합니다. 여기에
`current_solver.kind = "open-rectangle-panels"`, 설정, 접지
트레이스 이름, 진공 정전용량, 표면 전류 계수와 해법 진단이 더해집니다.
진단에는 `smooth_interpolation_boxes`와 `charge_sum_error`가 포함됩니다.

unbacked coplanar 템플릿 세 가지(단일, 결합, 비대칭)에서 panel 진공 정전용량은
기본 메시의 독립 scikit-fem P2 해와 5e-4 안에서 일치합니다(측정값 1.1e-4,
`tests/sipi/test_open_panel_line.py`). 같은 단면의 P1 체적 표면 전류는 접지된 panel
경로에서처럼 panel 전류보다 낮습니다. 공유 해법의 해석해·급수 기준은 그 해법의
문서에 있습니다. 이는 유한한 비교이며 일반적인 정확도 검증이 아닙니다.
[전류 방법 명시](method_line.md)는 열린 단면에서 이 문서를 선택합니다.
