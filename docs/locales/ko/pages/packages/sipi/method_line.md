# 전류 방법을 명시한 저장 선로

[English](../../../../../packages/sipi/method_line.md)

`MethodTransmissionLineDocument`(`sipi.method-transmission-line/1`)는 정규
[전송선 문서](line_model.md)를 감싸고, 도체 표면 전류를 어느 기존 계산이 구할지
밝힙니다. 필드는 정확히 `schema`, `line`, `current_method`이고, panel 방법일 때만
`panel`(`panels_per_edge`, `ground_modes`, `interpolation_degree`; 아래·위·옆이 모두 열린
단면은 `ground_modes` 없음)이 더해집니다.
`current_method`에는 기본값이 없습니다. [transmission-line/8](default_line.md)은 같은 선택을
선로 안에 저장하고, `surface`·`surface-boundaries` 도체의 기본값을 `panel`로 하며, 이 문서를
거쳐 실행됩니다.

| `current_method` | 단면 | 실행하는 문서 | 도체 |
|---|---|---|---|
| `volume-p1` | 선로가 받는 모든 단면 | 감싼 선로 그대로(P1 부피 메시 표면 전류) | 선로와 같음 |
| `panel` | 아래 접지, 열린 위·옆 | [`sipi.panel-transmission-line`](panel_line.md) /1(선로 /1–/6) 또는 /2(/7) | perfect, surface, surface-boundaries |
| `panel` | 위아래 접지, 열린 옆 | [`sipi.two-ground-panel-transmission-line/1`](two_ground_panel_line.md) | surface, surface-boundaries |
| `panel` | 아래·위·옆 모두 열림(접지 트레이스만) | [`sipi.open-panel-transmission-line/1`](open_panel_line.md) | perfect, surface, surface-boundaries |

panel 방법에서 `surface` 도체는 모든 경계에 같은 금속을 준 것으로 넘깁니다. 각 신호와
기준에 그 금속을 준 `surface-boundaries`이며(전송선 /1·/2는 /3이 되고, /1의
`roughness_rms`는 `{"kind": "hammerstad", "rms_m": ...}`가 됩니다), 위아래 접지에서는
아래·위 평면과 접지 트레이스가 기준 금속을, 열린 옆면은 금속 없음을 받습니다. 접지 평면이
없으면 접지 트레이스들이 기준 금속을 함께 받습니다.
`equivalent_document()`가 실행되는 문서를 돌려줍니다.

```python
from sipi import CrossSectionDocument, microstrip
from sipi.line_model import TransmissionLineDocument
from sipi.method_line import MethodTransmissionLineDocument

geometry = CrossSectionDocument(microstrip(width=.5e-3, substrate_height=1e-3,
                                           thickness=35e-6, eps_r=4.))
conductor = dict(kind='surface', conductivity=58e6, ground_thickness=35e-6,
                 relative_permeability=1., roughness=dict(kind='smooth'))
line = TransmissionLineDocument(geometry, [1e9, 5e9], materials={}, length=.02,
    schema='sipi.transmission-line/2', conductor=conductor)
saved = MethodTransmissionLineDocument(line, current_method='panel',
    panel=dict(panels_per_edge=64, ground_modes=512, interpolation_degree=14))
result = saved.analyze()
```

## 검사하는 것

- 생성할 때 선로, 방법, 정확한 키를 검사하고, panel 방법이면 panel 문서가 필드 계산
  없이 하는 검사(단면 경계, 양의 도체 두께, 도체 종류, panel 설정, 도체·패널 수 한도)를
  모두 합니다. 공유 panel 커널의 나머지 조건(벽 거리, 가로세로비, 볼록성, 적분 수렴)은
  `analyze()`에서 검사합니다.
- 거절된 panel 계산을 부피 방법으로 바꾸지 않습니다.
- R, L, G, C, S는 동등 문서와 비트 단위로 같고, 결과는 이 입력을 `input_json`으로
  유지합니다. `sipi run`과 `execute_saved`는 동등 문서의 결과에
  `current_method = {method, equivalent_schema}`를 더해 돌려줍니다.

## 명시해서 고르는 이유

P1 부피 메시 표면 전류는 느리게 수렴합니다. 두 microstrip, grounded coplanar,
stripline에서 기본 메시 설정의 P1은 panel 값보다 12–19% 낮았고 C0는 4e-4 안에서
일치했습니다([도체 손실](conductor.md)). panel 방법은 모든 단면에 쓸 수 있지는 않지만,
전형 입력과 템플릿 기본 상자에서는 고정한 공유 리비전으로 템플릿 72개 모두가 panel
전류를 계산합니다(보간 상자·범위 변경 전에는 20개였고, 그 변경으로 결합·적층·broadside
stripline 10종, 벽에 자신의 크기보다 가까운 grounded coplanar·coplanar stripline 21종,
폭/높이 64까지의 적층 coplanar stripline 3종이 계산됩니다). 접지 평면이 없는 단면 18종은
[open-box panel 선로](open_panel_line.md)를 씁니다. 다른 경계 조합(예: 접지된 옆면)은
거절됩니다. 기존 전송선 문서와 결과는 바뀌지 않습니다.

## 버전 2: 복원 전류

`sipi.method-transmission-line/2`는 같은 `panel`·`volume-p1` 값을 같은 의미와 같은
대응 문서로 받고, `volume-p1-recovered`를 더 받습니다. 버전 1은 두 값만 그대로 받고
세 번째 값은 버전 2를 안내하며 거절합니다. 공개한 스키마는 받는 값을 정합니다. 새
값을 가진 버전 1 문서는 이미 배포된 읽기에서 거절되고, 스키마만으로는 그 값이 어떤
계산인지 알 수 없습니다. 그래서 `CURRENT_METHODS`(그대로 `('panel', 'volume-p1')`)를
넓히지 않고 새 버전으로 값을 늘렸습니다. `METHODS_BY_SCHEMA`에 버전별 값이 있습니다.

`volume-p1-recovered`는 (0, 0.5) 안의 `support_fraction`을 가진 `recovery`가 필요하며
`sipi.recovered-transmission-line/1`(`sipi.recovered_line`의
`RecoveredTransmissionLineDocument`)을 실행합니다. 이 문서는 감싼 transmission-line/1–/7과
그 저장 메시를 그대로 쓰고, 그 메시에서 표면 전류 계수만
[`recovered_surface_current_factors`](conductor.md)로 바꿉니다(같은 P1 기저와 C0). 그래서
C, G, 외부 L은 `volume-p1`과 비트 단위로 같고, R과 내부 L은 같은 표면 임피던스 법칙에
복원 계수를 씁니다.

| 도체 | `volume-p1-recovered` |
|---|---|
| `surface` | 모든 표면에 행렬 하나, `volume-p1`과 같은 방식 |
| `surface-boundaries` | 경계별 계수에 각 신호·기준 금속 |
| `perfect` | 거절: 표면 전류 손실이 없음, `volume-p1` 사용 |
| `surface-faces` | 거절: 복원은 면별 계수를 주지 않음 |

볼록 직각이 아닌 모서리(사다리꼴·예각·오목), 다른 도체에 닿거나 법선 성분을 가진 채
열린 벽에 닿는 지지, 5%를 넘는 경계 기울기 플럭스 오차는 `analyze()`에서 사유와 함께
거절합니다. 거절을 다른 방법으로 바꾸지 않습니다. `sipi run`과 `execute_saved`는
`current_method`와 `current_solver`(`kind`, `settings`, `support_width`·`clearance`·
`support_triangles`·`corners`·`gradient_current_error`가 든 `diagnostics`, 계수와 전류
적분)를 더합니다.

```python
saved = MethodTransmissionLineDocument(line, current_method='volume-p1-recovered',
    recovery=dict(support_fraction=0.4), schema='sipi.method-transmission-line/2')
result = saved.analyze()
```

## 버전 3: 두 접지 사이의 면별 금속

`sipi.method-transmission-line/3`은 버전 2의 값을 같은 의미와 같은 대응 문서로 받습니다.
그 `panel` 방법은 옆면이 열린 두 접지 사이에서 `surface-faces` 도체(면별 금속)도 같은 panel
제어값으로 `sipi.two-ground-face-panel-transmission-line/1`
([두 접지 면별 panel 선로](two_ground_face_panel_line.md))로 실행합니다. 신호의 각 면, 각
평면, 각 접지 트레이스가 자기 금속과 거칠기 모델을 가지며, panel 풀이 한 번의 전류 Gram 중
그 면의 몫에 적용됩니다. 두 평면과 모든 접지 트레이스에는 기준 금속 하나를 쓰고,
`kind: "surfaces"`는 그대로 넘깁니다. 버전 1·2는 panel 방법의 `surface-faces`를 계속
거절하고, 다른 경계는 버전 3에서도 거절합니다. 그 공유 panel 풀이는 도체 전체 전류만 돌려주기
때문입니다. `FACE_PANEL_SCHEMAS`에 이를 받는 버전이 있습니다.
[transmission-line/10](default_line.md#버전-10-두-접지-사이의-면별-거칠기)이 이 버전에
맡깁니다.

## 버전 4: 마이크로스트립의 면별 금속

`sipi.method-transmission-line/4`는 버전 3이 받는 것을 같은 의미와 같은 대응 문서로 받습니다.
그 `panel` 방법은 아래 접지면에 윗면·옆면이 열린 단면(단일·결합 마이크로스트립과 접지 coplanar
선로)에서도 `surface-faces` 도체를 같은 panel 제어값으로
`sipi.grounded-face-panel-transmission-line/1`
([마이크로스트립 면별 panel 선로](grounded_face_panel_line.md))로 실행합니다. 신호의 각 면, 아래
평면, 각 접지 트레이스가 자기 금속과 거칠기 모델을 가지며, 아래 접지 panel 풀이 한 번의 전류
Gram 중 그 면의 몫에 적용됩니다. 그 풀이의 도체 전체 결과는 전체 표면 panel 선로가 쓰는 결과와
비트 단위로 같습니다. 평면과 모든 접지 트레이스에는 기준 금속 하나를 쓰고, `kind: "surfaces"`는
그대로 넘깁니다. 버전 3은 이 조합을 예전 메시지로 계속 거절하고, 열린 상자(접지 평면 없음)는
여전히 panel 방법의 `surface-faces`를 거절합니다. `FACE_PANEL_BOUNDARIES`는 이런 버전마다 받는
경계(아래, 위, 옆)를 담습니다.
[transmission-line/11](default_line.md#버전-11-마이크로스트립의-면별-거칠기)이 이 버전에
맡깁니다.

## 버전 5: 마이크로스트립의 코너 멱 면 패널

`sipi.method-transmission-line/5`는 버전 4가 받는 것을 같은 의미와 같은 대응 문서로 받되, 한
조합만 다릅니다. 아래 접지면에 윗면·옆면이 열린 단면에서 `panel` 방법의 `surface-faces` 도체는
같은 금속으로 `sipi.grounded-corner-face-panel-transmission-line/1`
([마이크로스트립 코너 면 패널 선로](grounded_corner_face_panel_line.md))로 실행합니다. 그 panel
제어값은 `panels_per_edge`, `ground_modes`, `interpolation_degree`, `extrapolate`이며 모두
필수입니다. 코너 풀이의 거절은 그대로 보고하며 버전 4의 상수 패널로 대신하지 않습니다. 버전 4는
계속 상수 패널로 실행합니다. `CORNER_FACE_SCHEMAS`에 이렇게 하는 버전이 있습니다.
[transmission-line/12](default_line.md#버전-12-마이크로스트립의-코너-멱-면-패널)가 이 버전에
맡깁니다.

## 버전 6: 마이크로스트립의 세 단계 외삽

`sipi.method-transmission-line/6`은 버전 5가 받는 것을 같은 의미와 같은 대응 문서로 받되, 코너 멱
면 조합(아래 접지면에 윗면·옆면이 열린 단면에서 `panel` 방법의 `surface-faces` 도체)은
`sipi.grounded-corner-face-panel-transmission-line/2`로 실행합니다. 엔진의 두 단계 외삽 대신 세 단계
외삽을 씁니다. `extrapolate`가 참이면 `panels_per_edge`는 32..256의 4의 배수여야 합니다. 버전 5는
두 단계를 유지합니다. [transmission-line/13](default_line.md#버전-13-마이크로스트립의-세-단계-외삽)이 이 버전에 맡깁니다.

## 버전 7: 아래 접지면의 금속 구간

`sipi.method-transmission-line/7`은 버전 6이 받고 돌리는 것을 그대로 받고 돌리며, 코너 멱 면 조합
(아래 접지, 위·옆 열림에서 `panel` 방법을 쓰는 `surface-faces` 도체)에만 선택 목록
`ground_bands`를 더 받습니다. 있으면 선로는
[`sipi.grounded-corner-face-panel-transmission-line/3`](grounded_corner_face_panel_line.md#버전-3-아래-접지면의-금속-구간)으로,
아래 접지면을 신호 둘레의 금속 구간으로 나눠 돌고, 없으면 버전 7 문서는 버전 6과 정확히 같은 것을
돌립니다. [transmission-line/14](default_line.md#버전-14-아래-접지면의-금속-구간)가 이 버전에 맡깁니다.
