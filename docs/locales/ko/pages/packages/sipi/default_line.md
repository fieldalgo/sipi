# 기본 panel 전류의 저장 선로

[English](../../../../../packages/sipi/default_line.md)

단면, 재료, 도체 표면을 함께 저장하고 주파수별 R, L, G, C와 S를 계산할 때 쓰는 선로
문서입니다. 일반적인 `surface`·`surface-boundaries` 입력은 패널 전류를 선택하고 그 선택을
저장합니다. 입력을 만들기 전에 [모델 선택 안내](../../../../../choose-model.ko.md)에서
형상, 유전체 자료, 표면 전류와 금속 내부 전류 확산의 차이를 확인하세요.

면마다 거칠기가 다르면 면별 모델이 필요합니다. 버전 10은 옆 경계가 열린 두 접지 평면
사이에서 이를 지원합니다. 다른 형상의 지원 경로와 조건은 아래에서 설명합니다. 패널
계산이 실패해도 다른 방법으로 자동 전환하지 않습니다.

## 저장 입력과 기본값

`sipi.transmission-line/8`(`sipi.default_line`의 `DefaultPanelTransmissionLineDocument`)은
[transmission-line/7](line_model.md)의 필드에 도체 전류 방법을 더한 문서입니다.
`surface`와 `surface-boundaries` 도체는 기본으로 panel 방법을 씁니다. 정규화할 때
`current_method`와, panel 방법이면 `panel`까지 항상 저장 문서에 적습니다. 그래서 기본값이
바뀌어도 저장한 선로의 방법과 제어값은 그대로입니다. transmission-line/1–/7 문서와 결과는
바뀌지 않습니다.

| 필드 | 규약 |
|---|---|
| `schema`, `cross_section`, `frequency_hz`, `materials`, `conductor`, `length_m`, `reference_ohms` | transmission-line/7과 같음 |
| `current_method` | `"panel"` 또는 `"volume-p1"`. 입력에서 생략할 수 있고 저장본에는 항상 있음 |
| `panel` | panel 방법에서만. 입력에서 생략할 수 있고 저장본에는 항상 있음: `panels_per_edge`, `ground_modes`, `interpolation_degree`(아래·위·옆이 모두 열린 단면은 `ground_modes` 없음) |

`current_method`를 생략하면 `surface`·`surface-boundaries` 도체는 `panel`을 씁니다.
`perfect` 도체에는 기본값이 없으므로 방법을 적어야 합니다. P1 부피 메시 표면 전류를
쓰려면 `current_method: "volume-p1"`을 적습니다. 이때는 `panel`을 둘 수 없습니다.

`panel`을 생략하면 단면에 따라 다음 기본값을 씁니다.

| 단면 | 기본 `panel` |
|---|---|
| 아래 접지, 열린 위·옆 | `panels_per_edge` 64, `ground_modes` 512, `interpolation_degree` 14 |
| 위아래 접지, 열린 옆 | `panels_per_edge` 64, `ground_modes` 512, `interpolation_degree` 14 |
| 아래·위·옆 모두 열림 | `panels_per_edge` 64, `interpolation_degree` 12 |

아래 접지에 위·옆이 열린 경우, 넓은 상자에서 도체가 낮게 있으면 `ground_modes`를 높입니다. 5 × (상자 폭 /
접지 위 가장 낮은 도체 아래 면 높이) 이상인 2의 거듭제곱 중 가장 작은 값을 512–4096 범위에서 씁니다
(`sipi.default_line.default_panel_controls(section)`). 풀이기는 M개와 2M개 모드의 접지 전류가 1e-10 안에서
일치해야 하는데, 비율이 클수록 이 급수가 느리게 수렴합니다. 비율 80에서 512 모드가 약 1e-15로 통과했고,
200에서는 1024, 400에서는 2048이 필요했습니다. 모든 템플릿의 전형 입력은 비율 80 이하(v2 상자, v1은 50 이하)라
512를 유지하며, `cutout_reference_microstrip`(비율 200, 1024)만 다릅니다. 명시한 제어는 그대로 씁니다. 최대
4096으로도 모자라면(비율 약 2000 이상) panel 선로는 `PanelCurrentError`로 거부되므로 `volume-p1`을 쓰세요.

기본값은 상수 `sipi.default_line.DEFAULT_PANEL_CONTROLS` 한 곳에 있고, 저장 문서에는 쓴
값이 기록됩니다. 전형 입력과 템플릿 기본 상자로 템플릿 72개 모두를 측정해 정했습니다.
변 하나당 패널을 64에서 128로 늘리면 C0는 최대 1.5e-6, 전류 Gram 행렬은 각 최대 원소의
최대 5.2e-3만큼 바뀌었고, panel 시간 중앙값은 P1 기본 메시 시간의 1.05배였습니다. 사다리꼴
(식각) 도체가 가장 느리게 수렴하며, 64 패널에서 남은 Gram 오차는 약 1–2%로 추정됩니다.
정밀 계산에는 `panels_per_edge: 128`을 명시하세요. 시간은 약 2배 걸리고 Gram 변화는 약 2.5배 줄어듭니다. 이 측정은 v1 템플릿 상자로
했습니다. 기본 v2 상자에서 위가 열린 템플릿 54개를 다시 재어 같은 제어값이 맞음을 확인했습니다(패널
64→128에서 C0 변화 1.49e-6 이하, 전류 부분 4.0e-3 이하, `ground_modes` 512→1024 비트 동일, v2/v1 시간
중앙값 0.97). 위아래 접지 사이의 적층 coplanar stripline은 보간 상자 37개가 필요해 패널 수와
상관없이 약 150–200 s 걸렸습니다.

**정밀 도체 손실: `panels_per_edge`를 128–256으로 쓰세요.** 2026-11-28 독립 비교에서 두 단면의 panel 도체
손실을 독립 유한요소 해와 비교했습니다. 기본값인 변당 64 패널에서 panel 손실은 0.46 %와 0.23 % 높았습니다.
변당 128, 256 패널에서 차이는 단조롭게 줄었고, 패널 수 무한대로 외삽한 차이는 +0.008 %와 +0.005 %였습니다.
따라서 기본 64는 손실이 수 0.1 % 높게 나오며, 128–256은 panel 시간 약 2배(128) 또는 그 이상(256)으로
수렴값에 더 가깝게 갑니다. 저장 문서는 쓸 때의 panel 설정을 그대로 지니므로 값을 명시하세요. 두 단면의
관측이며 오차 한계가 아닙니다. 기본 설정은 바뀌지 않습니다.

계산은 같은 내용의 [방법 명시 선로](method_line.md)가 하는 계산입니다.
`method_document()`는 그 `sipi.method-transmission-line/1` 문서를, `equivalent_document()`는
실제로 실행되는 panel·두 접지 panel·open panel·transmission-line/7 문서를 돌려줍니다.
새 수치 경로는 없습니다. R, L, G, C, S는 그 문서와 비트 단위로 같고, 결과는 이 입력을
`input_json`으로 유지합니다. `sipi run`과 `execute_saved`는 동등 결과에
`current_method = {method, equivalent_schema}`를 더합니다.

```python
from sipi import CrossSectionDocument, microstrip
from sipi.default_line import DefaultPanelTransmissionLineDocument

geometry = CrossSectionDocument(microstrip(width=.5e-3, substrate_height=1e-3,
                                           thickness=35e-6, eps_r=4.))
conductor = dict(kind='surface', conductivity=58e6, ground_thickness=35e-6,
                 relative_permeability=1., roughness=dict(kind='smooth'))
saved = DefaultPanelTransmissionLineDocument(geometry, [1e9, 5e9], materials={}, length=.02,
    conductor=conductor)
saved.to_dict()['current_method']   # 'panel', with the default panel controls saved
result = saved.analyze()
```

저장 문서에는 `current_method: "panel"`이 기본 panel 제어값과 함께 기록됩니다.

## 거절하는 것

거절해도 P1 방법으로 바꾸지 않습니다. panel 거절 메시지는 `current_method: "volume-p1"`로
P1을 명시해 고를 수 있다고 알려 줍니다.

- 버전 8·9에서 `surface-faces` 도체(면별 금속)에는 panel 기본값이 없고 panel 방법에서는
  거절됩니다. `volume-p1`을 적거나 면별 panel 선로 문서를 쓰세요.
  [버전 10](#버전-10-두-접지-사이의-면별-거칠기)은 옆면이 열린 두 접지 사이에서 받습니다.
- 위 세 가지 밖의 경계 조합(예: 접지된 옆면).
- 정규화에서는 panel 문서가 필드 계산 없이 하는 검사도 거칩니다. 단면에 맞는 도체 종류(두
  접지는 `surface`나 `surface-boundaries` 필요), 양의 도체 두께, panel 제어값, 도체·패널 수
  한도가 그것입니다.
- 공유 panel 커널의 나머지 한계는 `analyze()`에서 검사합니다. 볼록 다각형, 상자의
  폭/높이 범위(한 접지 [0.25, 4], 두 접지 [0.25, 64], 접지 없음 [0.25, 16]), 벽 거리,
  적분 수렴이 그것입니다.

panel 전류 단계(한 접지 또는 접지 없음)의 거부는 `sipi.panel_line.PanelCurrentError`로 올라옵니다.
`ValueError`이며 메시지는 풀이기 원문으로 시작해 대안을 말합니다("ground Fourier/quadrature refinement did
not converge"이면 `ground_modes`를 늘리거나 `current_method: "volume-p1"`). `execute_saved`와 `sipi run`은
이를 예외로 던지지 않고 실패 영수증으로 기록합니다(`status: "failed"`, 오류의 `type`, `message`,
`stage: "panel currents"`, `cause_type`, `cause_message`, panel 선로 `input`). `sipi run`의 종료 코드는
그대로 1입니다. 성공하는 선로는 바뀌지 않습니다.

전송선을 담는 문서(회로, 스터디, panel 선로, 방법 명시 선로 등)는 transmission-line/1–/7을
받고, 아래 새 버전이 아니면 /8·/9·/10은 거절합니다. P1으로 조용히 계산하지 않습니다. 새 컨테이너 버전은 /8·/9를 명시적으로
받습니다. [`sipi.circuit/2`](circuit_document.md#버전-2-기본-panel-선로)는 내부
transmission-line/8·/9를 그대로 실행하며 결과는 선로 단독 결과와 비트 단위로 같습니다.
[`sipi.network-assembly/2`](network_assembly.md#버전-2-기본-panel-선로)와
[`sipi.network-transforms/3`](network_document.md#버전-3-기본-panel-선로),
[`sipi.network-band/2`](band.md#버전-2-기본-panel-선로),
[`sipi.line-length-design/3`](extracted_length.md#버전-3-기본-panel-선로)도 같습니다.

## 버전 9: 이름으로 고르는 복원 방법

`sipi.transmission-line/9`(같은 클래스, `schema='sipi.transmission-line/9'`)는 버전 8의
필드에 선택 필드 `recovery`를 더합니다. `current_method: "volume-p1-recovered"`도 받지만
이름을 적을 때만입니다. 기본값은 계속 `panel`이고, panel·`volume-p1` 문서는 버전 8과
똑같이 실행됩니다. `recovery`(`support_fraction`, 생략하면 `DEFAULT_RECOVERY_CONTROLS`의
0.4)는 저장 문서에 적힙니다. 다른 방법에서는 `recovery`를, 복원 방법에서는 `panel`을
거절합니다. 버전 8은 두 값만 받고 `recovery`를 거절합니다. `method_document()`는
`sipi.method-transmission-line/2` 문서를 돌려주며, 이것이
[복원 선로](method_line.md#버전-2-복원-전류)를 실행합니다. 복원 방법에서 `perfect`·
`surface-faces` 도체는 거절합니다.

```python
saved = DefaultPanelTransmissionLineDocument(geometry, [1e9, 5e9], materials={}, length=.02,
    conductor=conductor, current_method='volume-p1-recovered',
    schema='sipi.transmission-line/9')
saved.to_dict()['recovery']   # {'support_fraction': 0.4}
```

## 버전 10: 두 접지 사이의 면별 거칠기

PCB 동박은 면마다 거칠기가 다른 경우가 많습니다. 처리된 동박 면, 프리프레그에 붙는 면,
식각된 옆면, 기준면이 각각 다른 거칠기 모델을 필요로 할 수 있습니다. 버전 8·9는 panel
경로에서 도체마다 금속 하나만 받으므로 그 경로로는 면마다 다른 표면 법칙을 표현할 수
없습니다. 전체 면이 매끈한 결과와 거친 결과의 평균은 일반적으로 올바르지 않습니다.
각 면의 기여는 임의의 1/2 비중이 아니라 전류 분포로 정해집니다. 아래의 지원되는 면별
계산 경로를 사용하세요.

`sipi.transmission-line/10`(같은 클래스, `schema='sipi.transmission-line/10'`)은 버전 9의
필드를 가집니다. 옆면이 열린 두 접지 사이(stripline)에서는 `surface-faces` 도체도 panel
방법으로 실행하며, 그곳에서는 같은 기본 제어값으로 panel이 기본값입니다. 신호의 각 면
(`bottom`, `top`, `left`, `right`)은 자기 표면 금속과 기존 거칠기 모델(`smooth`,
`hammerstad`, `groiss`, `causal-huray`, `cannonball-huray`) 또는 층 금속을 받습니다.
기준은 두 평면과 모든 접지 트레이스에 쓰는 금속 하나이거나, `bottom`·`top` 평면 금속을 따로
두고 `sides: null`, 접지 트레이스마다 금속(전체 또는 면별)을 주는 `kind: "surfaces"`입니다.
모두 기존 [transmission-line/7](line_model.md) 기록입니다.

`method_document()`는 `sipi.method-transmission-line/3` 문서를 돌려주고, 이것이 기존
[두 접지 면별 panel 선로](two_ground_face_panel_line.md)
(`sipi.two-ground-face-panel-transmission-line/1`)를 그대로 실행합니다. panel 풀이 한 번이
직선 면마다 전류 Gram(`parts_b`)을 주고, 모든 면별 문서처럼 각 면의 표면 임피던스가 자기
몫에 곱해집니다: R = Σ_b Re Zs_b · parts_b, L_internal = Σ_b Im Zs_b / ω · parts_b.
C·G·외부 L은 도체 전체 선로와 같은 유전체 메시에서 나옵니다.

버전 10의 다른 입력은 버전 9와 똑같이 실행됩니다. `surface`·`surface-boundaries` 도체는
같은 대응 문서를 주고, `volume-p1`·`volume-p1-recovered`도 그대로입니다. 아래 접지에 윗면·
옆면이 열린 단면이나 열린 상자는 버전 10에서도 panel 방법의 `surface-faces`를 거절합니다.
버전 10을 만들 때 그 공유 panel 풀이는 도체 전체 전류만 돌려주었기 때문입니다. 그곳에서는
`volume-p1`을 적거나, 아래 접지라면 [형상 면별 panel 선로](shape_face_panel_line.md)를 쓰세요.
다른 방법으로 바꾸지 않습니다. [버전 11](#버전-11-마이크로스트립의-면별-거칠기)이 아래 접지
경우를 더하며, 저장된 버전 10 문서의 의미는 그대로입니다.

시험이 확인하는 것(`tests/sipi/test_default_line_faces.py`, 0.5 mm 간격 평면 사이의
0.2 mm × 17.5 µm 대칭 stripline, 1·10 GHz):

- 모든 면에 같은 모델(smooth, Cannonball-Huray)을 주면 단일 모델 선로와 같습니다. C·G는
  비트 단위로 같고 R·L은 상대 1e-12, S는 1e-12 안입니다. 두 문서는 서로 다른 공유 풀이(전체
  표면, 같은 풀이의 변 분할)를 쓰므로 R·L은 비트 단위로 같지 않습니다.
- 한 면만 거칠게 하면 R이 그 면의 전류 비중만큼 늘어납니다. 증가량은 따로 적은
  Hammerstad 식과 그 면의 몫의 곱, 그리고 모든 면을 거칠게 한 증가량과 그 면 비중의 곱과
  같습니다(1e-10). 이 stripline에서 윗면·아랫면은 각각 신호 면 Gram의 31.4%, 옆면은 각각
  18.6%를 가집니다.
- 거친 윗면과 거친 아랫면, 거친 왼쪽과 오른쪽 옆면, 거친 아래 평면과 위 평면을 서로 바꿔도
  R·L이 같습니다(1e-12).
- 매끈한 신호 전체 풀이와 거친 신호 전체 풀이를 평균하면 각 면 비중을 0.5로 둔 셈입니다.
  면별 결과는 매끈한 풀이에 그 면의 비중 곱하기 (거친 것 − 매끈한 것) 차이를 더한 값과
  같습니다. 평균은 거친 윗면을 그 차이의 (0.5 − 0.314)만큼 과대평가합니다.

면 분할 자체는 두 접지 면별 시험에서 기록된 독립 기준과 비교합니다. 이 단면의 템플릿
메시에서 P1 부피 메시 면 비중은 다릅니다(윗면 34.4%, 옆면 15.6%). P1 전류는 모서리 근처에서
느리게 수렴하기 때문입니다([도체 손실](conductor.md)).

<!-- example: not run, fragment, stripline_geometry is a two-ground stripline section prepared elsewhere -->
```python
rough = dict(conductivity=58e6, relative_permeability=1.,
             roughness=dict(kind='cannonball-huray', rz_10point_m=5e-6))
smooth = dict(conductivity=58e6, relative_permeability=1., roughness=dict(kind='smooth'))
saved = DefaultPanelTransmissionLineDocument(stripline_geometry, [1e9, 1e10], materials={}, length=.02,
    conductor=dict(kind='surface-faces', ground_thickness=35e-6,
                   conductors={'signal': dict(top=rough, bottom=smooth, left=smooth, right=smooth)},
                   reference=dict(kind='surfaces', bottom=smooth, top=rough, sides=None, conductors={})),
    schema='sipi.transmission-line/10')
saved.to_dict()['current_method']   # 'panel'
result = saved.analyze()
result.conductor.boundary_labels    # signal faces, then reference:bottom and reference:top
```

`boundary_labels`는 신호 면을 먼저 나열하고, 그다음 `reference:bottom`과 `reference:top`을 나열합니다.

컨테이너는 새 버전에서만 /10을 받습니다. `sipi.circuit/3`, `sipi.network-assembly/3`,
`sipi.network-transforms/4`, `sipi.network-band/3`, `sipi.line-length-design/4`가 중첩 /10을
그대로 실행하고, 이전 버전은 계속 거절합니다.

## 버전 11: 마이크로스트립의 면별 거칠기

`sipi.transmission-line/11`(같은 클래스, `schema='sipi.transmission-line/11'`)은 버전 10과 같은
필드를 가집니다. 아래 접지면에 윗면·옆면이 열린 단면(단일·결합 마이크로스트립과 접지 coplanar
선로)에서도 `surface-faces` 도체를 panel 방법으로 풀고, 그곳에서는 그것이 기본값입니다. 제어값은
그 단면의 `default_panel_controls`입니다. 금속 기록은 버전 10과 같습니다. 기준면은 아래 평면과
모든 접지 도체에 쓰는 금속 하나, 또는 `bottom` 평면 금속, `top: null`, `sides: null`, 접지
도체마다 금속(전체 또는 면별)을 가진 `kind: "surfaces"`입니다.

`method_document()`는 `sipi.method-transmission-line/4` 문서를 돌려주며, 이 문서는
[마이크로스트립 면별 panel 선로](grounded_face_panel_line.md)
(`sipi.grounded-face-panel-transmission-line/1`)를 실행합니다. 아래 접지 panel 풀이 한 번이 직선
면마다의 전류 Gram을 주고, 그 도체 전체 결과는 버전 10이 쓰는 결과와 비트 단위로 같습니다.
버전 11의 다른 입력은 버전 10과 똑같이 실행되고, 버전 8 ~ 10은 이 조합을 예전 메시지 그대로
계속 거절하므로 이전 버전의 저장 문서는 전과 같이 읽고 실행됩니다. 열린 상자(접지 평면 없음)는
여전히 panel 방법의 `surface-faces`를 거절합니다.

```python
from sipi import CrossSectionDocument
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.templates import microstrip

smooth = dict(conductivity=58e6, relative_permeability=1., roughness=dict(kind='smooth'))
rough = dict(smooth, roughness=dict(kind='hammerstad', rms_m=1e-6))
strip = CrossSectionDocument(microstrip(width=.3e-3, substrate_height=.2e-3, eps_r=4, thickness=35e-6),
                             mesh=dict(edge_size=5e-6, far_size=.2e-3, grade=.1))
faces = DefaultPanelTransmissionLineDocument(strip, [1e9, 1e10], materials={}, length=.02,
    conductor=dict(kind='surface-faces', ground_thickness=35e-6, reference=smooth,
                   conductors={'signal': dict(bottom=rough, top=smooth, left=smooth, right=smooth)}),
    schema='sipi.transmission-line/11')
faces.to_dict()['current_method']                 # 'panel'
faces.equivalent_document().to_dict()['schema']   # 'sipi.grounded-face-panel-transmission-line/1'
result = faces.analyze()
parts = result.conductor.factors.parts[:4, 0, 0]
shares = parts/parts.sum()                        # bottom, top, left, right
```

`shares`는 아랫면, 윗면, 왼쪽 면, 오른쪽 면 순서입니다.

이 마이크로스트립(0.3 mm × 35 µm, 접지면 위 0.2 mm, 변당 64패널)에서 아랫면은 신호 면 전류
Gram의 46.9 %, 윗면은 17.3 %, 옆면은 각각 17.9 %를 가집니다. 그래서 거친 아랫면은 같은 거칠기의
윗면보다 R을 약 2.7배 더 올립니다. 예전 우회법(매끈한 전체 도체 풀이와 거친 풀이의 평균)은 모든
면의 비중을 0.5로 둡니다.

시험이 확인하는 것(`tests/sipi/test_default_line_faces.py`, 위 마이크로스트립과 0.2 mm 간격 결합
쌍, 각각 폭 2 mm의 열린 상자, 1·10 GHz):

- 모든 면에 같은 모델(smooth, Cannonball-Huray)을 주면 도체 전체 버전 10 선로와 같습니다. C·G는
  비트 단위로 같고 R·L은 상대 1e-12, S는 1e-12 안입니다.
- 윗면만 또는 아랫면만 거칠게 하면 R이 따로 적은 Hammerstad 식과 그 면의 몫의 곱만큼 늘어납니다
  (1e-10). 쌍에서는 두 신호의 그 면 몫을 더한 만큼입니다.
- 도체마다 네 면의 합은 전체 전류 Gram과 1e-12 안에서 같고, 아래 평면 몫은 전체 결과와 같으며,
  이름 붙은 면은 그 면의 끝점을 가진 변이고, 쌍의 면은 거울 대칭입니다.
- 면 값은 패널 수에 1차로 수렴하고, 독립 2차 체적 해
  (`tests/sipi/test_crosscheck_skfem_microstrip_faces.py`, scikit-fem)와 128패널에서 모든 면 성분이
  1.1e-2 안, 외삽 극한이 1.2e-3 안에서 맞습니다. 상류 연구의 더 정밀한 체적 기준과 비교하면 기본
  변당 64패널에서 35 µm 옆면은 약 1.3 % 크고 넓은 면은 0.5 ~ 0.8 % 작습니다(128패널에서는 그
  절반). 이 오차는 도체 전체에서 대부분 상쇄되어, 전체의 자기 항은 패널 수에 따라 약 10배 덜
  움직입니다.

컨테이너는 새 버전에서만 /11을 받습니다. `sipi.circuit/5`, `sipi.network-assembly/6`,
`sipi.network-transforms/6`, `sipi.network-band/5`, `sipi.line-length-design/5`가 중첩 /11을
그대로 실행하고, 이전 버전은 계속 거절합니다.

## 버전 12: 마이크로스트립의 코너 멱 면 패널

`sipi.transmission-line/12`(같은 클래스, `schema='sipi.transmission-line/12'`)는 버전 11의
필드를 가지며 `sipi.method-transmission-line/5`에 맡깁니다. 아래 접지면에 윗면·옆면이 열린
단면에서 panel 방법의 `surface-faces` 도체는 버전 11의 1차 상수 패널 대신 코너 멱 면 패널
([`sipi.grounded-corner-face-panel-transmission-line/1`](grounded_corner_face_panel_line.md))로
풉니다. 생략한 제어값은 `default_corner_face_controls(section)`입니다. `panels_per_edge` 64,
`default_panel_controls`의 `ground_modes`, `interpolation_degree` 24, `extrapolate` 참이므로
해석마다 64와 128구간으로 풀고 2·값(128) − 값(64)을 돌려줍니다. 명시하는 제어값은 이 네
가지여야 하며, 버전 11의 상수 패널 제어값은 거절합니다. 버전 12의 다른 입력은 버전 11과
똑같이 실행되고, 버전 11은 상수 패널을 그대로 쓰므로 그 저장 문서와 결과는 바뀌지 않습니다.
상수 패널이 필요하면 버전 11(또는 상수 패널 면 선로 문서)을 쓰세요.

코너 풀이가 거절하는 입력은 거절하며 상수 패널로 대신 실행하지 않습니다. 정규화에서 4096패널
예산을, `analyze()`에서 닫힌 검사(양의 준정부호가 아닌 외삽)와 벽 상자가 256개보다 많이 필요할
만큼 벽에 붙은 묶음을 거절합니다. 옆 벽이나 위쪽에 자기 크기보다 가까운 트레이스(2 mm 상자의
결합 쌍, 기본 상자의 접지 coplanar 선로)는 엔진의 벽 비례 상자로 풉니다. 이 경로는 사전 등록
기준 하나를 근소하게 통과하지 못했습니다(작은 접지 면 성분 네 개의 64 → 128 변화가 1e-3
기준에 대해 1.1e-3, 모든 성분은 체적 기준 불확도 안).
[엔진 문서](https://github.com/fieldalgo/openphysics/blob/main/docs/locales/ko/pages/packages/galerkin/panel_electrostatics.md#벽-가까운-아래-접지-코너-패널)에 적혀 있습니다.

시험 입력(매끈한 면에 Cannonball-Huray 윗면, 1·10 GHz)에서 버전 11과 비교한 측정값입니다.
Linux x86_64 컨테이너 하나(4 CPU, Python 3.12, NumPy 2.5.4)에서 해석 세 번의 중앙값이며, 고정한
엔진과 비교용으로 이전에 고정했던 엔진(`94636547`)으로 쟀습니다.

| 단면 | 버전 11 시간 | 버전 12 시간 | 버전 12, 이전 엔진 | R; L; C 최대 변화 |
|---|---|---|---|---|
| 마이크로스트립 0.3 mm × 35 µm, 2 mm 상자 | 0.6초 | 4.8초 | 7.3초 | 2.1e-4; 1.0e-5; 0 |
| 결합 쌍, 간격 0.2 mm, 2 mm 상자(벽 상자 2개) | 1.5초 | 10.5초 | 19.3초 | 2.9e-4; 1.2e-5; 0 |
| 접지 coplanar, 접지 폭 0.5 mm, v1 기본 상자(벽 상자 3개) | 2.6초 | 21.4초 | 35.8초 | 3.3e-4; 1.3e-5; 0 |

C와 G는 두 버전 모두 같은 저장 유전체 메시에서 오므로 바뀌지 않습니다. 면 전류는 상수 패널의
1차 오차만큼 바뀌고(64구간에서 옆면 약 1 %), 그 대부분이 R에서 상쇄되어 R의 최대 변화는
3.3e-4입니다. 기본값의 시간은 버전 11의 7 ~ 8배입니다. 고정한 엔진의 코너 풀이는 이전 엔진과
비트 단위로 같은 결과(이 해석들의 R, L, C가 마지막 자리까지 같음)를 0.55 ~ 0.65배 시간에 냅니다.
엔진의 목표 0.5배는 이루지 못했습니다([엔진 문서](https://github.com/fieldalgo/openphysics/blob/main/docs/packages/galerkin/panel_electrostatics.md#grounded-corner-solve-time)).

시험이 확인하는 것(`tests/sipi/test_default_line_corner_faces.py`): 기본 제어값이 저장 문서에
적히고 장 풀이 없이 정규화됩니다. 대응 문서는 같은 금속의 코너 면 선로입니다. 같은 입력에서
버전 11과 method-line 4는 여전히 상수 패널 문서를 줍니다. 다른 입력은 버전 11과 같이
실행됩니다. 상수 패널 제어값과 지원하지 않는 보간 차수는 거절하고, 패널 예산을 넘는 단면은
다른 방법으로 바꾸지 않고 거절합니다. 실행 기록에는 코너 종류가 적히고 코너 면 선로를 직접
실행한 결과와 같습니다. 버전 12는 상수 패널 오차 안에서 버전 11과 맞습니다(C·L 1e-3, R 2e-2).

컨테이너는 새 버전에서만 /12를 받습니다. `sipi.circuit/6`, `sipi.network-assembly/7`,
`sipi.network-transforms/7`, `sipi.network-band/6`, `sipi.line-length-design/6`이 중첩 /12를
그대로 실행하고, 이전 버전은 계속 거절합니다.

## 버전 13: 마이크로스트립의 세 단계 외삽

`sipi.transmission-line/13`(같은 클래스, `schema='sipi.transmission-line/13'`)은 버전 12의 필드와
기본값을 그대로 쓰고 `sipi.method-transmission-line/6`에 맡깁니다. 다른 점은 코너 멱 면 조합
하나입니다. 이 조합은
[`sipi.grounded-corner-face-panel-transmission-line/2`](grounded_corner_face_panel_line.md#버전-2-세-단계-외삽)로
실행하며, 기본 64구간에서 엔진에 2·값(128) − 값(64) 대신
(값(32) − 18·값(64) + 32·값(128)) / 15를 요청합니다. 이로써 버전 12의 엔진 경로가 통과하지 못한
벽 가까운 기준(신호 옆 접지 스트립 아랫면)의 원인 항이 없어지고, 엔진의 벽 가까운 평가가 사전
등록한 기준을 모두 통과합니다([엔진 문서](https://github.com/fieldalgo/openphysics/blob/main/docs/packages/galerkin/panel_electrostatics.md#grounded-corner-panels-near-the-walls)). `extrapolate`가 참이면 `panels_per_edge`는
32..256의 4의 배수여야 합니다. 버전 13의 다른 입력은 모두 버전 12와 똑같이 실행되고, 버전 12는 두
단계를 유지하므로 저장 문서와 결과가 바뀌지 않습니다.

위의 시간 측정 입력에서 버전 12와 비교했습니다(측정 전에 정한 기준: 주파수마다 그 행렬의 최대
성분 대비 R 1e-3, L 1e-4 이내, C와 G는 같음). Linux x86_64 컨테이너(4 CPU, Python 3.13, NumPy 2.5.3)
한 대에서 해석마다 별도 프로세스로 세 번 잰 중앙값입니다.

| 단면 | 버전 12 시간 | 버전 13 시간 | R; L; C와 G의 최대 변화 |
|---|---|---|---|
| microstrip 0.3 mm × 35 µm, 2 mm 상자 | 5.1초 | 5.4초 | 1.8e-5; 2.5e-7; 같음 |
| 결합 쌍, 간격 0.2 mm, 2 mm 상자(벽 상자 2개) | 12.8초 | 14.6초 | 1.8e-5; 2.6e-7; 같음 |
| 접지 coplanar, 접지 0.5 mm, v1 기본 상자(벽 상자 3개) | 24.8초 | 25.9초 | 1.8e-5; 2.0e-7; 같음 |

추가 단계(32구간)는 엔진에 캐시된 평활 커널을 다시 쓰므로 기본값은 버전 12보다 2 ~ 15 % 더
걸립니다. `tests/sipi/test_default_line_corner_faces.py`가 기본값, 대응 문서, 다른 입력은 버전 12와
같이 실행됨, 거절하는 구간 수, 실행 기록, 마이크로스트립과 결합 쌍의 R·L 기준을 확인합니다.

컨테이너는 새 버전에서만 /13을 받습니다. `sipi.circuit/7`, `sipi.network-assembly/8`,
`sipi.network-transforms/8`, `sipi.network-band/7`, `sipi.line-length-design/7`은 중첩 /13을 그대로
실행합니다. 이전 버전은 계속 거절합니다.

## 버전 14: 아래 접지면의 금속 구간

`sipi.transmission-line/14`(같은 클래스, `schema='sipi.transmission-line/14'`)는 버전 13의
필드와 기본값에 선택 필드 `ground_bands` 하나를 더하고 `sipi.method-transmission-line/7`에
맡깁니다. `ground_bands`가 없으면 버전 13과 정확히 같은 것을 실행합니다. `ground_bands`는 아래 접지,
위·옆 열림에서 `panel` 방법을 쓰는 `surface-faces` 도체에만 받고, 다른 곳에서는 무시하지 않고
거절합니다. 안쪽부터 바깥쪽 순서로 최대 16개 구간의 목록입니다.

```json
"ground_bands": [
  {"half_width_m": 1.5e-4, "metal": {"conductivity": 1e7, "relative_permeability": 1.0, "roughness": {"kind": "smooth"}}},
  {"half_width_m": 3.5e-4, "metal": {"conductivity": 2e7, "relative_permeability": 1.0, "roughness": {"kind": "smooth"}}}
]
```

구간 k는 신호 도체들의 중심(가장 왼쪽과 가장 오른쪽 x의 가운데)에서 거리가 앞 구간의 반폭(첫
구간은 0)보다 크고 자기 반폭 이하인 아래 접지면이며, 양쪽 모두 그 구간의 표면 법칙을 씁니다.
마지막 반폭 바깥은 도체의 `reference.bottom` 금속을 그대로 씁니다. 선로는
[`sipi.grounded-corner-face-panel-transmission-line/3`](grounded_corner_face_panel_line.md#버전-3-아래-접지면의-금속-구간)으로
실행합니다. 구간 경계는 모두 상자 안에 있어야 합니다(정규화 때 검사). /14를 받는 컨테이너는 새 버전뿐입니다:
`sipi.circuit/8`, `sipi.network-assembly/9`, `sipi.network-transforms/9`, `sipi.network-band/8`,
`sipi.line-length-design/8`. 이전 버전은 계속 거절합니다.

위의 0.3 mm 마이크로스트립(2 mm 상자, 기본값)에서 모든 구간 금속을 아래 접지면 금속과 같게 두면
R은 버전 13과 가장 큰 항목의 1.6e-16만큼 다르고 L은 같습니다. 해석 세 번은 Linux x86_64 컨테이너
한 대에서 3.7 – 5.0초(버전 13), 4.0 – 4.8초(버전 14, 구간 셋)였으므로 나누는 데 잴 만한 시간은
들지 않습니다. `tests/sipi/test_ground_bands_line.py`가 필드, 거절, 구간이 없을 때 버전 13과의
동일성, 컨테이너 관문을 검사합니다.
