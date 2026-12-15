# 단면 템플릿·문서·목표 임피던스 설계

[English](../../../../../packages/sipi/design.md)

[법선 두께 코팅](conformal_coating.md)은 단일선·쌍 단면, 저장된 연구와 목표를 지원합니다.

[SIPI 개요](overview.md)

이 API는 일반 준정적 엔진을 씁니다. 입력 재현성과 범위가 정해진 탐색을 더할 뿐
새로운 물리를 더하지 않습니다. 모든 길이는 미터, 임피던스와 잔차 허용오차는 옴입니다.
물리적 한계는 개요를 참조하세요.

## 템플릿

각 함수는 `CrossSection`을 반환합니다. 필수 인자는 키워드로만 받습니다.

| 함수 | 필수 입력 | 형상 |
|---|---|---|
| `microstrip` | `width`, `substrate_height`, `eps_r` | 아래 접지면 위의 표면 신호선 |
| `stripline` | `width`, `plane_spacing`, `eps_r` | 한 유전체 안에서 두 접지면 사이 중앙에 놓인 신호선 |
| `coupled_microstrip` | `width`, `gap`, `substrate_height`, `eps_r` | 같은 폭의 표면 신호선 두 개; `gap`은 가장자리 사이 거리 |
| `grounded_coplanar` | `width`, `gap`, `ground_width`, `substrate_height`, `eps_r` | 유한 폭 접지 사이의 표면 신호선과 아래 접지면 |
| `coupled_grounded_coplanar` | `width`, `gap`, `ground_gap`, `ground_width`, `substrate_height`, `eps_r` | 두 유한 접지 사이의 같은 폭 신호선 쌍; 신호선 사이 간격과 바깥 접지 간격을 따로 지정 |

모두 `thickness=0`, `tan_delta=0`, `box_width=None`을 받습니다. 표면 템플릿은
`air_height=None`도 받으며, 기본값은 v1 상자 규칙에서 `10 * substrate_height + thickness`,
기본 v2 규칙(아래)에서는 그 4배(unbacked 템플릿은 2배)입니다.
스트립라인의 접지면 간격에는 도체 두께가 포함됩니다. 옆벽은 모두 열린 벽(법선 전기변위 0)이고,
스트립라인 위쪽은 접지 벽, 나머지 템플릿의 위쪽은 열린 벽입니다.

**기본 상자가 2026-11-28에 바뀌었습니다.** `box_width=None`, `air_height=None`,
`lower_air_height=None`은 상자 규칙 `sipi.templates.box_rule('v1' | 'v2')`을 따릅니다.
새 호출은 **v2**를 씁니다.

| 규칙 | 접지면이 있는 표면 템플릿(마이크로스트립, 결합, coated, conformal, grounded coplanar, 적층·비대칭 변형) | unbacked coplanar 템플릿 | 스트립라인 계열 |
|---|---|---|---|
| `v1` (2026-11-28 이전) | 폭 `max(20*h, 4*w)`(결합 `4*(2*w+gap)`, 코플래너 `w+2*gap+2*ground_width+4*h`와 쌍·비대칭 식도 max에 포함), 공기 `10*h + t` | grounded coplanar와 같고, 아래 공기 `10*h` 추가 | `max(12*b, 4*w)`와 쌍·offset 식 |
| `v2` (기본) | v1 폭 항마다 ×4(마이크로스트립 `max(80*h, 16*w)`), 공기 `4*(10*h + t)` | 폭·공기·아래 공기 ×2 | 그대로 |

이전 상자를 재현하려면 `with sipi.templates.box_rule('v1'): ...`를 쓰고,
`sipi.templates.current_box_rule()`은 현재 규칙을 알려 줍니다. 명시한
`box_width`, `air_height`, `lower_air_height`는 두 규칙 모두에서 주어진 그대로 씁니다.
이 규칙은 연구한 단면(아래 표)에서 열린 벽 절단 오차가 `eps_eff`, Z0와 공통 모드에서
약 0.1 % 안에 들도록 정했으며, 메시 절점이 약 5–40 % 더 듭니다. 저장 문서는 자기 상자를 유지합니다.
템플릿 이름과 매개변수로 템플릿을 다시 만드는 모든 문서(template
section /1, 임피던스·쌍·sampled·corner·line-quantity 설계와 연구, panel forward-pair 문서,
FEM-shape, yield)와 워크벤치 폼은 여전히 v1 상자를 만들므로 결과가 바뀌지 않습니다.
[`sipi.template-section/2`](template_document.md#버전-2-v2-상자)는 v2 상자를 기록하고,
[`sipi.impedance-study/5`](study.md#v2-기본-상자버전-5)(`box_rule='v2'`)는 자기 표본과
이를 내포한 문서의 표본을 v2 상자로 만듭니다.
[`box_rule='v2'`인 설계 버전](#v2-상자로-저장하는-설계)도 마찬가지입니다.

**v2 상자에서 고정 메시 크기.** 기본 메시 규칙(`far_size` =
max(width, height) / 24)에서는 원격 영역 크기가 상자에 비례하므로 v2가 더하는 점은 적습니다.
절대 `far_size`와 `grade`를 주는 호출은 그 크기로 최대
16배 넓은 원격 영역을 메시하므로, 300,000점 메시 생성기 한도 근처이던 세분 연구가
한도를 넘을 수 있습니다. 측정한 절점 수(v1 → v2;
1 스레드, openphysics 60322040):

| 단면 | 기본 메시 | 기본을 절반으로 | 두 번 절반으로 | `edge_size` 2.5 µm, `far_size` 0.1 mm, `grade` 0.05 |
|---|---:|---:|---:|---:|
| 마이크로스트립, w 0.3, h 0.2 mm, 35 µm | 4,099 → 5,500 | 15,441 → 17,979 | 60,627 → 67,871 | 15,891 → 40,204 |
| 결합 마이크로스트립, w 0.5, gap 0.3, h 1 mm, 35 µm | 10,573 → 21,200 | 32,601 → 44,055 | 120,874 → 136,703 | 75,572 → 한도 초과 |
| grounded coplanar, w 0.3, gap 0.15, h 0.2 mm, 35 µm | 19,206 → 21,073 | 73,213 → 77,191 | 287,503 → 한도 초과 | 41,846 → 66,946 |
| unbacked coplanar, 같은 치수 | 20,501 → 21,598 | 78,429 → 81,813 | 두 규칙 모두 한도 초과 | 50,321 → 61,420 |

`far_size`를 상자에 비례해 키우거나, `box_width`와 `air_height`를 주거나,
`box_rule('v1')` 안에서 템플릿을 만드세요. `far_size`가 기본 규칙 값의 절반보다 작으면
점 한도 오류 메시지가 이 원인을 먼저 알려 줍니다.

이 기본값은 시작 영역일 뿐 절단 오차를 보장하지 않습니다. 절단 오차를 확인하려면 상자와
공기를 각각 따로 늘리고, 코플래너 접지 폭도 늘려 보세요.

측정한 마이크로스트립 절단 오차(두께 0, `h = 1 mm`, 열린 벽; 메시
`edge_size = min(w, h) / 100`, `grade = 0.15`, `far_size = 2 h`; Linux,
Python 3.13, NumPy 2.5.5, SciPy 1.18.1). 값은 폭
160h, 공기 80h인 상자에 대한 상대값입니다. 두 오차 모두 크기를 두 배로 할 때마다 4–5분의 1로 줄므로,
이 기준 자체도 `eps_eff`가 최대 약 0.02 % 높을 수 있습니다.

| 상자(폭 × 공기) | `w/h` 0.25 | `w/h` 1 | `w/h` 4 |
|---|---|---|---|
| v1 템플릿 기본, 20h × 10h | `eps_eff` +0.40/+0.45 %, Z0 +0.28/+0.26 % | +0.65/+0.73 %, +0.47/+0.43 % | +1.40/+1.60 %, +1.02/+0.92 % |
| 40h × 20h (검증 상자) | +0.10/+0.11 %, +0.07/+0.06 % | +0.16/+0.18 %, +0.11/+0.10 % | +0.34/+0.38 %, +0.23/+0.21 % |
| 80h × 40h | +0.02/+0.03 %, +0.01/+0.01 % | +0.03/+0.04 %, +0.03/+0.02 % | +0.07/+0.08 %, +0.05/+0.05 % |

각 칸은 `εr` 4.3/9.8의 값입니다. 열린 벽은 `eps_eff`와 Z0를 모두 높게 만들며,
`w/h`가 클수록 오차가 커집니다. 독립 비교에서도 40h × 20h 상자의 `eps_eff` 오차가
0.1–0.3 %로 이 표와 맞았습니다. 템플릿 기본 상자
v1 행은 이전 템플릿 기본값이며, 마이크로스트립의 v2 기본은
80h × 40h 행입니다. v1 상자는 시작 영역이므로, v1에서 절단 오차를 0.1 % 아래로 두어야 하면
`box_width`와 `air_height`(예: 80h, 40h)를 주거나 열린 벽과 접지 벽을 비교하세요.
템플릿 계열 9개, 두께 2종, `w/h` 3종(h = 0.2 mm)에서 v2 상자의 오차는 외삽한 무한 상자 대비
`eps_eff` 최대 +0.10 %, 결합 마이크로스트립 even 모드 `eps_eff` 최대 +0.12 %였고,
차동 모드는 0.03 % 미만으로 움직였습니다. 기본 패널 제어값도 v2 상자에서 다시 확인했습니다.
변당 패널을 64에서 128로 늘렸을 때 C0 변화는 최대 1.5e-6, 전류 Gram 부분 변화는
최대 4.0e-3으로 v1 상자와 같았습니다.
두께 0은 허용하지만 폭, 간격과 유전체 치수는 양수여야 합니다.
잘못되거나 겹치는 형상은 메시 전에 오류를 냅니다. 이름은
`signal` 또는 순서가 있는 쌍 `positive`, `negative`이고, 코플래너 기준 트레이스는
`ground_left`, `ground_right`입니다. 층 이름은 `substrate`, `air` 또는 `dielectric`입니다.

이 템플릿은 `top_width`도 받으며, `sipi.templates.coated_microstrip`은
평탄 코팅을 더합니다. 정확한 형상, 간격과 스키마 변경은 [제조 형상과 JSON v2](manufacturing_sections.md)를
참조하세요. v2에서는 모든 트레이스에 필수 `top_width`가 더해지며,
아래 표는 바뀌지 않은 v1 필드를 나열합니다.

추가 단면은 [다각형·국소 마스크·JSON v3](polygon_sections.md)를 참조하세요.
`offset_stripline`, `coupled_stripline`, `broadside_stripline`, `with_surface_mask`를
`sipi.templates`에서 쓸 수 있습니다.

표 다섯째 항목의 치수, 기본 상자, 독립 기준과 수렴 한계는
[결합 코플래너 기하와 검증](coupled_coplanar.md)을 참조하세요.

[두 유전체 스트립라인](layered_stripline.md)은 `layered_stripline`과
`coupled_layered_stripline`을 더하며, 아래·위 재료 특성을 각각 지정합니다.
경계면에서 접지면까지의 높이는 위층의 구리를 포함합니다.

## 입력 문서

```python
from sipi import CrossSectionDocument, microstrip

doc = CrossSectionDocument(microstrip(
    width=1e-3, substrate_height=1e-3, eps_r=4.3, thickness=35e-6),
    mesh={"edge_size": 3.5e-6, "far_size": 0.5e-3, "grade": 0.15})
text = doc.dumps()
restored = CrossSectionDocument.loads(text)
line = restored.analyze()
```

JSON 최상위에는 정확히 다음 필수 필드가 있습니다.

| 필드 | 계약 |
|---|---|
| `schema` | `"sipi.cross-section/1"` 또는 `"sipi.cross-section/2"`; [v3](polygon_sections.md) |
| `length_unit` | `"m"`; 암묵적 변환 없음 |
| `layers` | 비어 있지 않고 순서가 있는 `{name, thickness, eps_r, tan_delta}` 배열 |
| `traces` | 비어 있지 않고 순서가 있는 `{name, x, width, y, thickness, ground}` 배열 |
| `box` | `{width, bottom, top, sides}`; 경계는 `"open"` 또는 `"ground"` |
| `mesh` | 선택 필드 `edge_size`, `far_size`, `grade`, `min_angle`을 가진 객체 |

이름은 공백이 아닌 문자열이며 각 배열 안에서 유일해야 합니다. 수는 유한한 실수여야 하며
불리언이나 숫자 문자열은 안 됩니다. `ground`는 불리언이어야 합니다.
알 수 없거나 빠진 필드, 알 수 없는 버전, 중복 JSON 키와 비유한 수는
거부합니다. 형상은 `CrossSection` 계약을 따릅니다. 메시 길이는
양수이고, 기본값을 해석한 뒤 `edge_size <= far_size`, `grade >= 0`,
`0 < min_angle < 34`도(기본 28)여야 합니다. 메시 옵션의 null은 거부하며, 기본값을 쓰려면
옵션을 생략합니다. `section.mesh_settings(**options)`는 메시를 만들지 않고
모든 메시 기본값을 해석하고 검증합니다.

`from_dict`와 `to_dict`는 일반 객체를 다룹니다. 문서는 입력의 스냅숏을 만들며
`section`, `mesh_options`, `to_dict()`는 새 값을 반환합니다. `dumps()`는
결정적인 JSON을 반환하고 파일을 쓰지 않습니다. 결과는 이 입력 스키마에
저장하지 않습니다. 생략한 메시 설정은 설치된 엔진의 기본값을 씁니다. 명시적 설정을
보관하려면 `mesh=section.mesh_settings()`로 문서를 만들고 엔진 버전도 문서와 함께
기록하세요. 기본값과 수치 구현은 버전에 따라 바뀔 수 있습니다.

## 목표 임피던스

### 역산 요청 저장

`ImpedanceDesignDocument`는 결과 단면 입력과 별도로 목표와 탐색 설정을 저장합니다.
이름 있는 템플릿만 받으며 코드나 직렬화한 Python callable은 받지 않습니다.
읽을 때 매개변수와 끝점 형상을 검증하지만 메시를 만들거나 풀지는 않습니다.

```python
from sipi import ImpedanceDesignDocument

plan = ImpedanceDesignDocument('stripline',
    dict(width=.5e-3, plane_spacing=1e-3, eps_r=4),
    variable='width', bounds=[.3e-3, .8e-3], target=50,
    tolerance=.2, max_evaluations=20,
    mesh=dict(edge_size=.5e-6, far_size=.125e-3, grade=.075))
saved_goal = plan.dumps()
result = ImpedanceDesignDocument.loads(saved_goal).solve()
saved_section = result.document.dumps()
```

엄격한 `sipi.impedance-design/1`은 정확히 `schema`, `template`, `parameters`,
`variable`, `bounds`, `target_ohm`, `quantity`, `tolerance_ohm`, `max_evaluations`,
`mesh`, `fixed_pitch_m`, `fixed_plane_spacing_m`을 가집니다. 마지막 두 필드는 쓰지 않을 때
명시적 null입니다. bounds는 선택한 템플릿 매개변수 단위의 증가하는 양수 두 개이고,
목표와 허용오차는 양의 옴 값입니다. 기본 계산 예산은 40이며, 허용하는 정수 범위는
3–10000입니다. 생성자 인자 `target`과 `tolerance`는 명시적인 `_ohm` JSON 필드에
대응합니다. 템플릿 기본값과 해석한 명목 메시 설정을 모두 저장합니다.
계산을 보관할 때는 JSON과 함께 엔진 버전을 기록하세요.

`from_dict`, `loads`, `to_dict`, `dumps`는 입력의 스냅숏·복사본을 만들고, 알 수 없는
버전·필드, 빠진 필드, 중복 키, 비유한 수와 수치 필드의 불리언을 거부합니다.
이것은 단일 변수 요청이며, 형상과 quantity는
[연구 템플릿 계약](study.md)을 따릅니다. 폭 탐색은 고정
피치를, 층 높이 탐색은 고정 접지면 간격을 쓸 수 있습니다. 다른 독립 변수가
필요한 제약은 거부합니다. 탐색하지 않는 치수는 이미 저장된 값으로 고정되어 있습니다.

`solve()`는 저장된 후보 단면과 평가 이력을 포함한 기존 `ImpedanceDesign`을 반환합니다.
아래에서 설명하는 같은 범위 탐색과 별도 메시 확인을 호출합니다. `GoalSeekError`와
그 완료 이력은 그대로 전파되며, 실패한 탐색을 성공한 저장 설계로 나타내지 않습니다.
목표와 결과 입력을 모두 보관하려면 `plan.dumps()`와 `result.document.dumps()`를 함께
저장하세요. 두 문서 형식 모두 파일을 자동으로 쓰지 않습니다.

### 직접 factory 인터페이스

```python
from sipi import seek_impedance, stripline

result = seek_impedance(
    lambda w: stripline(width=w, plane_spacing=1e-3, eps_r=4),
    (0.3e-3, 0.8e-3), 50.0,
    mesh={"edge_size": 0.5e-6, "far_size": 0.125e-3, "grade": 0.075},
    tolerance=0.1, max_evaluations=20)
print(result.parameter, result.impedance, result.refined_impedance)
```

`result.history`는 풀이마다 `DesignEvaluation` 하나를 담습니다. 팩토리 단위의
`parameter`, `impedance`[ohm], `stage`(`'search'` 또는 `'refinement'`, `'root'`
세분 정책에서는 `'root'` 또는 `'root-search'`)입니다.

`factory(parameter)`는 유효한 `CrossSection`을 반환합니다. 범위는 매개변수 단위의
양수이며 유한하고 증가해야 합니다. `quantity="z0"`은 단일
신호선을, `"z_diff"`는 대칭 검사를 포함한 `even_odd()`로 대칭 쌍을
선택합니다. 명시적인 [`z_diff_forward`](asymmetric_pair.md)는 교환 대칭을 가정하지 않고
실수 순방향 전류 쌍 여기를 선택합니다.
목표와 허용오차는 양의 유한한 옴 값이어야 합니다.

탐색은 두 끝점을 모두 평가하고 허용오차 안에 드는 끝점이 있으면 받아들입니다.
그렇지 않으면 두 끝점의 잔차 부호가 반대여야 합니다. 이분법은 실제 임피던스 잔차가
허용오차 안에 들 때만 멈춥니다. 풀이 한 번은 `edge_size`, `far_size`,
`grade`를 절반으로 줄인 세분에 남겨 둡니다. 요청 메시와 세분 메시의 임피던스가
모두 목표 허용오차를 만족해야 합니다. `max_evaluations`는 마지막 세분을 포함한
모든 풀이를 세며 3 이상의 정수여야 합니다.


탐색 종료 잔차를 더 좁히려면 옴 단위의 `search_tolerance`를 줍니다.
예를 들어 `tolerance=0.5, search_tolerance=0.25`는 요청 메시 탐색이
0.25 Ω에 이르도록 요구한 뒤, 따로 세분한 결과를 0.5 Ω 기준으로 검사합니다.
이 문턱값은 양수이고 유한하며 `tolerance`보다 크지 않아야 합니다.
생략하거나 `None`을 주거나 `tolerance`와 같게 하면 원래 동작을 유지합니다.
끝점 수락에도 더 좁은 문턱값을 쓰며, 그렇지 않으면 여전히 실제 끝점 부호 변화가
필요합니다. 이렇게 하면 이산화 차이를 위한 여유가 생기지만 성공을 보장하거나
평가·메시 예산을 늘리지는 않습니다. 세분 검사 실패는 여전히 오류를 냅니다.

`ImpedanceDesignDocument`에 `search_tolerance`를 주면 필수
`search_tolerance_ohm` 필드를 쓰는 `sipi.impedance-design/4`로 이 설정을 저장합니다.
버전 4는 버전 1–3과 같은 형상, 고정 피치·접지면 제약, 선택적인
재료 평가·바인딩 필드를 유지합니다. `material_variables`에는
`material_evaluation`이 필요합니다. 양의 탐색 문턱값은
`tolerance_ohm`을 넘으면 안 되며, null, 알 수 없는 필드와 빠진 문턱값은 거부합니다.
읽기는 풀이를 하지 않습니다. 공통 저장 실행도 같은 세분 수락과
실패 이력을 유지합니다. 생성자 옵션을 생략하면 원래 버전과
정규 JSON을 유지하며, 버전 1–3은 여전히 추가 문턱값 필드를 거부합니다.

### 버전 5: 세분 메시에서 선폭 다시 잡기

세분 확인이 목표를 벗어나면 기본값(`refinement=None` 또는 `'check'`)은
전과 같이 `GoalSeekError`를 냅니다.
`refinement={'policy': 'root', 'max_refined_evaluations': 3}`(1–8, 기본 3)이면
`seek_impedance`는 대신 세분 메시에서 매개변수를 고쳐 잡습니다. 각
할선 단계는 탐색 근에 가장 가까운 두 탐색 점의 기울기에서 시작하며
원래 범위와 `max_evaluations` 안에 머뭅니다. 세분 임피던스가 `tolerance` 안에 들면
바로 멈춥니다. 각 세분 단계는 stage `root`로 기록됩니다. 그다음 고친
매개변수에서 요청 메시 풀이를 한 번 더 하므로(stage `root-search`), 결과에는
요청 메시 임피던스, 세분 임피던스와 매개변수가 움직인 거리가 남습니다.
이때 결과는 `basis == 'refined'`이고 `search_parameter`(탐색 메시 근)를 가집니다.
`refined_impedance`는 허용오차를 만족하지만 `impedance`(요청 메시)는 그렇지 않을 수
있습니다. 답은 세분 메시 기준 결과이지 수렴한 결과가 아닙니다.

거부는 완료된 이력과 함께 이유를 밝힙니다.

- "refined-mesh root correction did not reach the target within N refined evaluations"
- "refined-mesh root correction left the search bounds"
- "evaluation limit reached during refined-mesh root correction"
- "refined-mesh root correction has no usable slope from the search"
- 세분 메시가 점 한도를 넘으면 stage `refinement` 또는 `root`의
  `GoalMeshSizeLimitError`이며, 메시지에 "refined-mesh root correction needs
  the refined mesh: coarsen the search mesh (edge_size first)"가 더해집니다.

`ImpedanceDesignDocument`에 `refinement`를 주면
`sipi.impedance-design/5`로 저장합니다. 버전 5는 버전 4의 필드를 가지되
`search_tolerance_ohm`은 선택이고, 정규화가 항상 기록하는 선택 필드 `refinement`가
더해집니다. 값은 `{"policy": "check"}`(기본값, 버전 4와 같은 탐색과
실패이며 결과와 실패 영수증이 바이트 단위로 같음) 또는
`{"policy": "root", "max_refined_evaluations": 3}`입니다. 저장 실행은 고친 근일 때만
설계 결과에 `basis`와 `search_parameter`를 더합니다.
버전 1–4는 바뀌지 않으며 이 필드를 거부합니다.
`sipi.corner-impedance-design/1`은 내포된 버전 5를 거부합니다.
[corner design 버전 2](corner_goal_document.md#버전-2-세분-정책이-있는-설계-내포)는
`check` 정책으로 버전 5를 내포하고, 모서리 목표에 정의되지 않은 `root`는
거부합니다.

```python
from sipi.design_document import ImpedanceDesignDocument

doc = ImpedanceDesignDocument('stripline', dict(width=.5e-3, plane_spacing=1e-3, eps_r=4., box_width=6e-3),
    variable='width', bounds=[.3e-3, .7e-3], target=50., tolerance=.1,
    mesh=dict(edge_size=20e-6, far_size=.4e-3, grade=.4), refinement=dict(policy='root'))
result = doc.solve()
assert result.basis == 'refined' and abs(result.refined_impedance - 50.) <= .1
```

`ImpedanceDesign`은 매개변수, 목표, quantity, 요청·세분
임피던스, 입력 문서와 평가 이력을 담습니다. `residual`,
`refined_residual`, `mesh_change`는 목표 오차와 메시 변화를
구분합니다. 문서는 요청 메시 입력입니다. 구간, 평가 예산, 매개변수
분해능 또는 세분 검사가 실패하면 `GoalSeekError.history`에 완료된 평가가 기록됩니다.
전계 추출이 메시 생성기의 점 예산을 넘으면 `GoalMeshSizeLimitError`를 내며,
`GoalSeekError`와 `meshine.MeshSizeLimitError` 어느 쪽으로도 잡을 수 있습니다.
`__cause__`는 원래 메시 생성기 예외입니다. 완료된 `history`, 실패한 `parameter`(factory의
단위), `stage`(`search` 또는 `refinement`), `attempts`(완료된 풀이와 실패한 시도의 합),
`cause_type`을 유지합니다. `input_json`은 모든 메시 설정을 해석한 실패 형상을 담고,
`material_evaluation_json`은 재료 평가가 있으면 선택한 주파수·모델을 유지합니다.
실패한 풀이는 완료 이력 행이 되지 않으며, 재시도나 자동 메시 완화는 없습니다.

잘못된 입력, factory/material-factory 오류와 그 밖의 솔버 예외는 그대로
전파되며, 실패를 성공한 설계로 반환하지 않습니다. 세분 검사가 실패하면
메시 설정을 촘촘하게 하고 다시 실행하세요. 이것은 수치적 목표 검사이지
제조 공차 보장이나 임의 factory의 단조성 증명이 아닙니다. 상자·재료 불확실성은
별도 분석이 필요합니다.

### v2 상자로 저장하는 설계

`box_rule='v2'`를 주면 위의 v2 기본 상자로 모든 후보를 만드는 설계를 저장합니다.
`ImpedanceDesignDocument`는 `sipi.impedance-design/6`, `PairImpedanceDesignDocument`는
`sipi.pair-impedance-design/3`, `SampledImpedanceDesignDocument`는
`sipi.sampled-impedance-design/2`를 씁니다. 각각 `box_rule: "v2"`를 기록하고
[`sipi.impedance-study/5`](study.md#v2-기본-상자버전-5)
계획으로 검증하고 풀므로, 명목 메시는 v2 단면에서 해석되고 자동 상자
매개변수는 null로 남습니다. 임피던스 설계 /6은
[버전 5](#버전-5-세분-메시에서-선폭-다시-잡기)에
`box_rule`을 더한 것입니다. `material_evaluation`, `material_variables`,
`search_tolerance_ohm`은 줄 때만 있고, 정규화는 항상
`refinement`를 기록합니다(주지 않으면 `{"policy": "check"}`). 고친 근이면 버전 5처럼
결과에 `basis`와 `search_parameter`가 더해집니다. 쌍 설계 /3은
버전 1 필드를 유지하고 `material_variables`는 줄 때만 더합니다.
`sipi.corner-impedance-design/1`은 버전 5를 거부하듯 내포된 임피던스 설계 /6도
거부합니다. v2 상자를 쓰는 모서리 설계는 `check` 정책으로
[corner design 버전 2](corner_goal_document.md#버전-2-세분-정책이-있는-설계-내포)로
저장하세요. 기본값 `box_rule='v1'`은 이전 버전을 바이트 단위로 같게 쓰며,
그 버전들은 계속 v1 상자를 만듭니다. 읽기는
`sipi.templates.box_rule`을 따르지 않습니다. 읽을 때 다른 규칙은 거부하며, 이전 버전은
`box_rule` 필드를 거부합니다.

## 검증

행렬 후처리에는 `result, line = seek_impedance(..., return_line=True)`를 씁니다.
`line`은 선택한 **요청 메시**의 `LineParameters` 스냅숏이며, 주파수·재료 평가를
주었다면 선택한 평가를 반영합니다. C, C0, L, C_loss
배열은 독립적인 읽기 전용 복사본입니다. 추가 전계 풀이는 하지 않으며
전계 벡터나 요청 간 캐시를 보존하지 않습니다. 별도 세분 검사는 여전히
통과해야 하며, 실패하면 설계도 선로도 반환하지 않습니다. `return_line`은
불리언이어야 합니다. 기본값 `False`는 필드가 바뀌지 않은 원래 `ImpedanceDesign`을 반환하며,
저장 설계·실행 JSON에는 새 옵션이나 행렬 데이터가 더해지지 않습니다.
이 스냅숏은 실수 준정적 선로이며 복소 유손실 특성 임피던스가 아닙니다.

`tests/sipi/test_design_documents.py`는 네 템플릿을 명시적
형상과 비교하고, JSON 왕복이 C, C0, L과 유전 손실 행렬을 보존하는지 확인합니다.
잘못된 필드, 변경 격리와 탐색 실패 경로도 다룹니다.
실제 FEM의 50옴 스트립라인 탐색은 독립적으로 근을 구한
Cohn 등각사상 공식과 비교합니다. 폭은 1% 안에서 일치해야 하고, 두 메시 잔차는
모두 0.1옴 이하여야 합니다. 이 기준은 시험을 실행하기 전에 정했습니다.
47개 시험이 Linux, Python 3.12.14, NumPy 2.5.4, SciPy 1.18.1에서 통과했습니다.
플랫폼과 설치 패키지 수락은 필수 CI가 따로 다룹니다.
기존 물리 기준 허용값은 바뀌지 않았습니다. 템플릿 동등성으로 새 외부 의존성이나
코플래너 물리의 독립 검증을 주장하지 않습니다.

`tests/sipi/test_impedance_design_document.py`는 저장·복원한 50옴 Cohn
폭 비교(폭 1%, 두 메시 잔차 모두 0.2옴 이하), 풀이 없는 파싱,
스냅숏 격리, 엄격한 잘못된 입력 검사, 제약·메시·예산
전달과 실패 보존을 더합니다. 이는 요청 경로를 검증할 뿐 기반 모델의 물리적
유효 범위를 넓히지 않습니다.

[상관 공차 연구와 고정 피치 표집](study.md).

[지정 주파수 재료 연구와 목표](material_impedance.md)는 스칼라·주축 재정의를 형상과 함께 보존합니다.

[단일 재료 매개변수 목표(design v3)](material_goals.md)는 선택한 모델과 세분 메시 수락을 보존합니다.

[두 변수 차동·공통 임피던스 목표](pair_design.md)는 범위가 정해진 국소 탐색과 고정 입력 메시 검사를 씁니다.
