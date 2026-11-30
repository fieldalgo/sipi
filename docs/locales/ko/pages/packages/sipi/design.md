# 단면 템플릿·문서·목표 임피던스 설계

[English](../../../../../packages/sipi/design.md)

[법선 두께 코팅 단면](conformal_coating.md): 단일선·쌍과 저장형 공차·역산.

[SIPI 개요](overview.md)

기존 준정적 엔진에 입력 재현성과 제한 있는 탐색을 더합니다. 새로운 물리 모델은 아닙니다.
모든 길이는 m, 임피던스와 잔차 허용값은 Ω입니다. 물리적 한계는 개요를 참조하세요.

## 템플릿

각 함수는 `CrossSection`을 반환하고 필수 인자는 키워드로 받습니다.

| 함수 | 필수 입력 | 형상 |
|---|---|---|
| `microstrip` | `width`, `substrate_height`, `eps_r` | 아래 접지면 위 표면 신호선 |
| `stripline` | `width`, `plane_spacing`, `eps_r` | 균일 유전체 안 두 접지면 중앙의 신호선 |
| `coupled_microstrip` | `width`, `gap`, `substrate_height`, `eps_r` | 같은 폭의 표면 신호선 쌍; `gap`은 가장자리 사이 거리 |
| `grounded_coplanar` | `width`, `gap`, `ground_width`, `substrate_height`, `eps_r` | 유한 폭의 양옆 접지와 아래 접지면을 가진 표면 신호선 |
| `coupled_grounded_coplanar` | `width`, `gap`, `ground_gap`, `ground_width`, `substrate_height`, `eps_r` | 두 신호선과 양옆 유한 접지; 신호 사이 간격과 외측 접지 간격을 분리 |

모두 `thickness=0`, `tan_delta=0`, `box_width=None`을 받습니다. 표면 템플릿은
`air_height=None`도 받으며 기본값은 v1 상자 규칙에서 `10 * substrate_height + thickness`,
기본 v2 규칙에서 그 4배(unbacked 템플릿은 2배)입니다(아래).
스트립라인의 접지면 간격에는 도체 두께가 포함됩니다. 옆벽은 모두 open(법선 전기변위 0),
스트립라인 위벽은 ground, 나머지 위벽은 open입니다.

**기본 상자가 2026-11-28에 바뀌었습니다.** `box_width=None`, `air_height=None`,
`lower_air_height=None`은 상자 규칙 `sipi.templates.box_rule('v1' | 'v2')`을 따르며 새 호출은 **v2**를 씁니다.

| 규칙 | 접지면 있는 표면 템플릿(마이크로스트립, 결합, coated, conformal, grounded coplanar, 적층·비대칭 변형) | unbacked coplanar 템플릿 | 스트립라인 계열 |
|---|---|---|---|
| `v1` (2026-11-28 이전) | 폭 `max(20*h, 4*w)`(결합 `4*(2*w+gap)`, 코플래너 `w+2*gap+2*ground_width+4*h` 및 쌍·비대칭 식도 max에 포함), 공기 `10*h + t` | grounded coplanar와 같고 아래 공기 `10*h` | `max(12*b, 4*w)` 및 쌍·offset 식 |
| `v2` (기본) | v1 폭 항마다 ×4(마이크로스트립 `max(80*h, 16*w)`), 공기 `4*(10*h + t)` | 폭·공기·아래 공기 ×2 | 그대로 |

이전 상자는 `with sipi.templates.box_rule('v1'): ...`로 재현하고, 현재 규칙은
`sipi.templates.current_box_rule()`로 확인합니다. 명시한 `box_width`·`air_height`·`lower_air_height`는
두 규칙 모두 그대로 씁니다. 이 규칙은 연구한 단면에서 열린 벽 절단 오차를 `eps_eff`·Z0·공통 모드 기준
약 0.1 % 안에 두도록 정했고(아래 표) 메시 절점이 약 5–40 % 늘어납니다. 저장 문서는 상자를 유지합니다.
템플릿 이름과 인자로 다시 만드는 문서(template section /1, 임피던스·쌍·sampled·corner·line-quantity 설계와
연구, panel forward-pair 문서, FEM-shape, yield)와 workbench 양식은 계속 v1 상자를 만들므로 결과가 같습니다.
[`sipi.template-section/2`](template_document.md#버전-2-v2-상자)는 v2 상자를 기록하고,
[`sipi.impedance-study/5`](study.md#v2-기본-상자버전-5)(`box_rule='v2'`)는 자기 표본과 이를 중첩한 문서의 표본을
v2 상자로 만듭니다. [`box_rule='v2'` 설계 버전](#v2-상자로-저장하는-설계)도 v2 상자를 씁니다.

**v2 상자에서 고정 메시 크기.** 기본 메시 규칙(`far_size` = max(width, height) / 24)에서는 원격 영역이 상자에
비례하므로 v2가 더하는 점은 적습니다. 절대 `far_size`와 `grade`를 주면 그 크기로 최대 16배 넓은 원격 영역을
메시하므로, 메시 생성기의 300,000점 한도 근처이던 세분 연구가 한도를 넘을 수 있습니다. 측정 절점 수(v1 → v2,
1 스레드, openphysics 60322040):

| 단면 | 기본 메시 | 기본 반으로 | 두 번 반으로 | `edge_size` 2.5 µm, `far_size` 0.1 mm, `grade` 0.05 |
|---|---:|---:|---:|---:|
| 마이크로스트립 w 0.3, h 0.2 mm, 35 µm | 4,099 → 5,500 | 15,441 → 17,979 | 60,627 → 67,871 | 15,891 → 40,204 |
| 결합 마이크로스트립 w 0.5, gap 0.3, h 1 mm, 35 µm | 10,573 → 21,200 | 32,601 → 44,055 | 120,874 → 136,703 | 75,572 → 한도 초과 |
| grounded coplanar w 0.3, gap 0.15, h 0.2 mm, 35 µm | 19,206 → 21,073 | 73,213 → 77,191 | 287,503 → 한도 초과 | 41,846 → 66,946 |
| unbacked coplanar 같은 치수 | 20,501 → 21,598 | 78,429 → 81,813 | 두 규칙 모두 한도 초과 | 50,321 → 61,420 |

`far_size`를 상자에 비례해 키우거나, `box_width`·`air_height`를 주거나, `box_rule('v1')` 안에서 템플릿을
만드세요. `far_size`가 기본 규칙 값의 절반보다 작으면 점 한도 오류 메시지가 이 원인을 먼저 알려 줍니다.

기본 영역은 시작값이며 절단 오차를 보장하지 않습니다. 상자 폭·공기 높이를 각각 늘려 확인하고,
코플래너 접지 폭도 별도로 늘리세요. 두께 0은 허용하나 폭·간격·유전체 치수는 양수여야 합니다.
잘못되거나 겹치는 형상은 메시 전에 거부합니다. 신호 이름은 `signal` 또는 순서대로
`positive`, `negative`, 코플래너 접지 이름은 `ground_left`, `ground_right`입니다.
층 이름은 `substrate`, `air` 또는 `dielectric`입니다.

측정한 마이크로스트립 절단 오차(두께 0, `h = 1 mm`, 열린 벽; 메시 `edge_size = min(w, h) / 100`,
`grade = 0.15`, `far_size = 2 h`; Linux, Python 3.13, NumPy 2.5.5, SciPy 1.18.1). 값은 폭 160h·공기 80h
상자 대비입니다. 상자를 두 배로 할 때마다 4–5분의 1로 줄므로 이 기준 자체도 `eps_eff`가 최대 약 0.02 %
높을 수 있습니다.

| 상자(폭 × 공기) | `w/h` 0.25 | `w/h` 1 | `w/h` 4 |
|---|---|---|---|
| v1 템플릿 기본, 20h × 10h | `eps_eff` +0.40/+0.45 %, Z0 +0.28/+0.26 % | +0.65/+0.73 %, +0.47/+0.43 % | +1.40/+1.60 %, +1.02/+0.92 % |
| 40h × 20h (검증 상자) | +0.10/+0.11 %, +0.07/+0.06 % | +0.16/+0.18 %, +0.11/+0.10 % | +0.34/+0.38 %, +0.23/+0.21 % |
| 80h × 40h | +0.02/+0.03 %, +0.01/+0.01 % | +0.03/+0.04 %, +0.03/+0.02 % | +0.07/+0.08 %, +0.05/+0.05 % |

각 칸은 `εr` 4.3/9.8입니다. 열린 벽은 `eps_eff`와 Z0를 모두 높게 만들며 `w/h`가 클수록 커집니다. 독립
비교에서도 40h × 20h 상자의 `eps_eff` 절단 오차가 0.1–0.3 %로 이 표와 맞았습니다. 템플릿 기본 상자는
v1 행이 이전 템플릿 기본값이고, 마이크로스트립의 v2 기본은 80h × 40h 행입니다. v1 상자는 시작값이므로
v1에서 절단 오차를 0.1 % 아래로 두려면 `box_width`와 `air_height`(예: 80h, 40h)를 주거나 열린 벽과 접지 벽을
비교하세요. 템플릿 계열 9개, 두께 2종, `w/h` 3종(h = 0.2 mm)에서 v2 상자의 절단 오차는 외삽한 무한 상자 대비
`eps_eff` 최대 +0.10 %, 결합 마이크로스트립 짝수 모드 `eps_eff` +0.12 %였고 차동 모드는 0.03 % 미만으로
움직였습니다. 기본 panel 제어값도 v2 상자에서 다시 확인했습니다. 변당 64→128 패널에서 C0 변화는 최대 1.5e-6,
전류 Gram 부분 변화는 최대 4.0e-3으로 v1 상자와 같았습니다.

위 템플릿은 `top_width`도 받으며 `sipi.templates.coated_microstrip`은 평탄 코팅을 더합니다.
[제조 형상과 JSONv2](manufacturing_sections.md)에 형상·간격·스키마 변경을 정의합니다.
v2에서는 모든 도체에 필수 `top_width`를 추가하며, 아래 표의 도체 필드는 기존v1 기준입니다.

추가 단면은 [다각형·국소 마스크·JSONv3](polygon_sections.md)를 참고하십시오.
`offset_stripline`, `coupled_stripline`, `broadside_stripline`, `with_surface_mask`는
`sipi.templates`에서 제공합니다.

표의 다섯 번째 항목의 치수·기본 영역·독립 기준·수렴 한계는
[차동 coplanar](coupled_coplanar.md)를 참조하세요.

[2유전체 stripline](layered_stripline.md)의 `layered_stripline`과
`coupled_layered_stripline`은 위아래 재료를 각각 지정합니다.
경계에서 위 접지면까지의 높이는 구리 두께를 포함합니다.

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

JSON 최상위에는 아래 필드가 모두 필요하며 다른 필드는 허용하지 않습니다.

| 필드 | 계약 |
|---|---|
| `schema` | `"sipi.cross-section/1"` or `"sipi.cross-section/2"`; [v3](polygon_sections.md) |
| `length_unit` | `"m"`; 암묵적 단위 변환 없음 |
| `layers` | 비어 있지 않은 순서 있는 `{name, thickness, eps_r, tan_delta}` 배열 |
| `traces` | 비어 있지 않은 순서 있는 `{name, x, width, y, thickness, ground}` 배열 |
| `box` | `{width, bottom, top, sides}`; 경계는 `"open"` 또는 `"ground"` |
| `mesh` | 선택 필드 `edge_size`, `far_size`, `grade`, `min_angle`을 가진 객체 |

이름은 공백만으로 이루어지지 않은 문자열이며 각 배열 안에서 유일해야 합니다. 수는 유한 실수이고
불리언·숫자 문자열을 허용하지 않으며 `ground`는 불리언이어야 합니다. 모르는 필드·빠진 필드·
지원하지 않는 버전·중복 JSON 키·비유한 수를 거부합니다. 형상은 `CrossSection` 계약을 따릅니다.
메시 길이는 양수이며 기본값 해석 후 `edge_size <= far_size`, `grade >= 0`,
`0 < min_angle < 34`도(기본 28)여야 합니다. 메시 값의 null은 거부하며 기본값을 쓰려면
필드를 생략합니다. `section.mesh_settings(**options)`는 메시 생성 없이 기본값과 유효성을 확인합니다.

`from_dict`, `to_dict`는 일반 객체를 사용합니다. 문서는 입력을 복사하고 `section`,
`mesh_options`, `to_dict()`는 새 값을 반환합니다. `dumps()`는 결정적인 JSON을 반환하며
파일을 자동으로 쓰지 않습니다. 결과는 이 입력 스키마에 저장하지 않습니다. 생략한 메시 설정은
설치된 엔진의 기본값을 따릅니다. 명시 설정을 보관하려면 `mesh=section.mesh_settings()`로
문서를 만들고 엔진 버전도 함께 기록하세요. 버전에 따라 기본값과 수치 구현이 달라질 수 있습니다.

## 목표 임피던스

### 역산 요청 저장

`ImpedanceDesignDocument`는 결과 단면과 별도로 목표·탐색 설정을 저장합니다.
등록된 템플릿만 받으며 코드나 직렬화한 Python callable은 받지 않습니다.
읽을 때 매개변수·끝점 형상을 검사하지만 메시·해석은 실행하지 않습니다.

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

strict `sipi.impedance-design/1`은 정확히 `schema`, `template`, `parameters`,
`variable`, `bounds`, `target_ohm`, `quantity`, `tolerance_ohm`, `max_evaluations`,
`mesh`, `fixed_pitch_m`, `fixed_plane_spacing_m`을 갖습니다. 마지막 두 필드는
미사용 시 명시적 null입니다. bounds는 선택한 템플릿 변수 단위의 양수 2개이며
증가해야 합니다. 목표·허용오차는 양의 Ω입니다. 기본 계산 예산은 40이고 정수
3–10000을 허용합니다. 생성기의 `target`, `tolerance`는 JSON의 `_ohm` 필드가 됩니다.
템플릿 기본값과 nominal에서 해결한 메시 설정을 저장합니다. 보관 시 JSON과 함께
엔진 버전도 기록하세요.

`from_dict`, `loads`, `to_dict`, `dumps`는 입력을 복사하고 미등록 버전/필드·필드
누락·중복 키·비유한 수·수치 필드의 bool을 거부합니다. 한 변수 역산이며 형상과
quantity는 [공차 템플릿 계약](study.md)을 따릅니다. 폭 역산은 고정 피치, 층 높이
역산은 고정 접지면 간격을 사용할 수 있습니다. 다른 독립 변수를 요구하는 제약은
거부하며 탐색하지 않는 치수는 이미 저장값으로 고정됩니다.

`solve()`는 후보 단면과 계산 이력을 가진 기존 `ImpedanceDesign`을 반환합니다.
아래의 동일한 유계 탐색·별도 메시 확인을 사용하며 `GoalSeekError`와 완료 이력을
그대로 전달합니다. 실패를 성공으로 저장하지 않습니다. 목표와 결과 입력을 모두
보관하려면 `plan.dumps()`와 `result.document.dumps()`를 함께 저장하세요.
두 문서 형식 모두 파일을 자동으로 쓰지 않습니다.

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

`factory(parameter)`는 유효한 `CrossSection`을 반환해야 합니다. 범위는 파라미터 단위의
양수·유한·오름차순 값입니다. `quantity="z0"`는 단일 신호, `"z_diff"`는 대칭 쌍을
`even_odd()`의 대칭 검사까지 포함해 사용합니다. 명시적
[`z_diff_forward`](asymmetric_pair.md)는 교환 대칭을 가정하지 않는 실수 전방 전류 쌍 입력입니다.
목표와 허용값은 양수·유한 Ω입니다.

양 끝점을 계산하고 허용값 안의 끝점이 있으면 선택합니다. 그렇지 않으면 양 끝 잔차 부호가
반대여야 합니다. 실제 임피던스 잔차가 허용값 안에 들어와야 이분법을 끝냅니다. 마지막 한 번은
`edge_size`, `far_size`, `grade`를 절반으로 줄인 메시로 계산합니다. 원 메시와 세분 메시
임피던스가 모두 목표 허용값을 만족해야 성공입니다. `max_evaluations`는 세분 계산까지
포함한 전체 계산 횟수 상한이며 3 이상의 정수입니다.

탐색 종료 잔차를 더 작게 설정하려면 Ω 단위의 `search_tolerance`를 지정합니다.
예를 들어 `tolerance=0.5, search_tolerance=0.25`는 요청 메시에서 0.25 Ω
이내까지 탐색한 뒤, 별도 세분 메시의 결과를 최종 0.5 Ω 기준으로 검사합니다.
탐색 기준은 양수·유한 값이며 `tolerance`보다 클 수 없습니다. 생략하거나 `None`
또는 `tolerance`와 같은 값을 지정하면 기존 동작을 유지합니다. 끝점 선택에도
더 작은 기준을 적용하며, 끝점을 선택하지 못하면 여전히 잔차 부호가 반대여야 합니다.
메시 차이를 위한 여유를 둘 수 있지만 성공을 보장하거나 평가·메시 예산을 늘리지
않습니다. 세분 검사 실패는 계속 오류로 반환합니다.

`ImpedanceDesignDocument`에도 `search_tolerance`를 지정하면 필수
`search_tolerance_ohm` 필드를 갖는 `sipi.impedance-design/4`로 저장합니다.
v4는 v1–3의 기하·고정 피치/평면 간격·선택 재료 평가/변수 바인딩 계약을
유지합니다. `material_variables`에는 `material_evaluation`이 필요합니다.
탐색 기준은 양수이며 `tolerance_ohm` 이하여야 합니다. null·누락·알 수 없는
필드는 거부합니다. 로드는 계산하지 않으며 공통 실행에서도 최종 세분 기준과
실패 이력을 유지합니다. 생성자 옵션을 생략하면 기존 버전과 canonical JSON을
유지하고, v1–3에는 새 필드를 추가할 수 없습니다.

### 버전 5: 세분 메시에서 선폭 다시 잡기

세분 확인이 목표를 벗어나면 기본값(`refinement=None` 또는 `'check'`)은 전과 같이 `GoalSeekError`를 냅니다.
`refinement={'policy': 'root', 'max_refined_evaluations': 3}`(1–8, 기본 3)이면 `seek_impedance`는 세분 메시에서
변수를 고쳐 잡습니다. 찾기 근에 가장 가까운 두 찾기 점의 기울기로 시작하는 할선 단계를 원래 범위와
`max_evaluations` 안에서 진행하고, 세분 임피던스가 `tolerance` 안에 들면 멈춥니다. 세분 단계는 이력에 stage `root`로
남고, 고친 변수에서 요청 메시를 한 번 더 풀어(stage `root-search`) 요청 메시 임피던스, 세분 임피던스, 변수가 움직인
거리를 모두 남깁니다. 이때 결과의 `basis`는 `'refined'`이고 `search_parameter`는 찾기 메시 근입니다.
`refined_impedance`는 허용오차를 만족하지만 `impedance`(요청 메시)는 그렇지 않을 수 있습니다. 답은 세분 메시
기준 결과이며 수렴한 값이 아닙니다.

거부는 완료된 이력과 함께 이유를 밝힙니다.

- "refined-mesh root correction did not reach the target within N refined evaluations"
- "refined-mesh root correction left the search bounds"
- "evaluation limit reached during refined-mesh root correction"
- "refined-mesh root correction has no usable slope from the search"
- 세분 메시가 점 한도를 넘으면 stage `refinement` 또는 `root`의 `GoalMeshSizeLimitError`이며, 메시지에
  "refined-mesh root correction needs the refined mesh: coarsen the search mesh (edge_size first)"가 붙습니다.

`ImpedanceDesignDocument`에 `refinement`를 주면 `sipi.impedance-design/5`로 저장합니다. v5는 v4의 필드에
`search_tolerance_ohm`을 선택으로 두고, 정규화가 항상 기록하는 선택 필드 `refinement`를 더합니다.
`{"policy": "check"}`(기본, v4와 같은 찾기·실패이며 결과와 실패 영수증이 바이트 단위로 같음) 또는
`{"policy": "root", "max_refined_evaluations": 3}`입니다. 공통 실행은 고친 근일 때만 설계 결과에 `basis`와
`search_parameter`를 더합니다. v1–4는 바뀌지 않으며 이 필드를 거부합니다. `sipi.corner-impedance-design/1`은
중첩된 v5를 거부합니다. [corner design 버전 2](corner_goal_document.md#버전-2-세분-정책이-있는-설계-내포)는
`check` 정책으로 v5를 내포하고, 모서리 목표에 정의되지 않은 `root`는 거부합니다. 예제는 [영문 문서](../../../../../packages/sipi/design.md#version-5-correcting-the-width-on-the-refined-mesh)를 보세요.

`ImpedanceDesign`은 파라미터·목표·선택량·원/세분 임피던스·입력 문서·평가 이력을 담습니다.
`residual`, `refined_residual`, `mesh_change`로 목표 오차와 메시 변화를 구분합니다.
문서는 원 메시 입력입니다. 구간·평가 상한·파라미터 분해능·세분 검사 실패 시
`GoalSeekError.history`에 완료된 평가가 남습니다. 전계 계산에서 메시 점수 상한을
넘으면 `GoalMeshSizeLimitError`를 반환하며, 기존 `GoalSeekError`와
`meshine.MeshSizeLimitError` 어느 쪽으로도 잡을 수 있습니다. `__cause__`는 원래
메시 예외입니다. 완료 `history`, 실패한 `parameter`(factory의 단위),
`stage`(`search` 또는 `refinement`), `attempts`(완료 풀이와 실패 시도 합),
`cause_type`을 보존합니다. `input_json`은 모든 메시 설정을 확정한 실패 기하이며,
재료 평가가 있으면 `material_evaluation_json`에 선택한 주파수·모델을 보존합니다.
실패한 풀이는 완료 이력에 넣지 않고 자동 재시도나 메시 완화를 하지 않습니다.

잘못된 입력, factory/material-factory와 그 밖의 솔버 예외는 원래대로 전파하며
실패를 성공 설계로 반환하지 않습니다. 세분 검사 실패 시 메시를 더 촘촘하게 설정해
다시 탐색하세요. 이는 수치적 목표 검사이지 제조 공차 보장이나 임의 factory의 단조성 증명이
아닙니다. 영역·재료 불확실성은 별도로 분석해야 합니다.

### v2 상자로 저장하는 설계

`box_rule='v2'`를 주면 위 v2 기본 상자로 모든 후보를 만드는 설계를 저장합니다.
`ImpedanceDesignDocument`는 `sipi.impedance-design/6`, `PairImpedanceDesignDocument`는
`sipi.pair-impedance-design/3`, `SampledImpedanceDesignDocument`는 `sipi.sampled-impedance-design/2`를
씁니다. 각각 `box_rule: "v2"`를 기록하고 [`sipi.impedance-study/5`](study.md#v2-기본-상자버전-5) 계획으로
검증·계산하므로, nominal 메시는 v2 단면에서 해결되고 자동 상자 인자는 null로 남습니다.
impedance design /6은 [버전 5](#버전-5-세분-메시에서-선폭-다시-잡기)에 `box_rule`을 더한 것입니다.
`material_evaluation`·`material_variables`·`search_tolerance_ohm`은 줄 때만 있고, 정규화는 `refinement`를
항상 기록합니다(주지 않으면 `{"policy": "check"}`). 고친 근이면 결과에 버전 5처럼 `basis`와
`search_parameter`가 더해집니다. pair design /3은 버전 1 필드를 유지하고 `material_variables`는 줄 때만
더합니다. `sipi.corner-impedance-design/1`은 버전 5처럼 중첩된 impedance design /6을 거부합니다.
v2 상자를 쓰는 모서리 설계는 `check` 정책으로 [corner design 버전 2](corner_goal_document.md#버전-2-세분-정책이-있는-설계-내포)로 저장하세요.
기본값 `box_rule='v1'`은 이전 버전을 바이트 단위로 같게 쓰고, 이 버전들은 계속 v1 상자를 만듭니다.
읽기는 `sipi.templates.box_rule`을 따르지 않습니다. 다른 규칙은 거부하며, 이전 버전은 `box_rule` 필드를
거부합니다.

## 저장 요청 검증

`tests/sipi/test_impedance_design_document.py`는 저장·복원한 50 Ω 목표를 독립 Cohn
폭과 비교합니다(폭 1%, 두 메시 잔차 0.2 Ω). 파싱 시 미해석, 입력 복사·격리,
잘못된 입력, 제약·메시·예산 전달과 실패 이력 보존도 검사합니다. 요청 경로 검증이며
기존 물리 모델의 유효범위를 확대하지 않습니다.

## 검증

행렬 후처리에는 `result, line = seek_impedance(..., return_line=True)`를 사용합니다.
`line`은 선택한 **요청 메시**의 `LineParameters`이며 지정했다면 선택 주파수·재료
평가를 반영합니다. C, C0, L, C_loss는 독립적인 읽기 전용 복사본입니다. 추가 전계
풀이 없이 반환하며 전계 벡터나 요청 간 캐시를 보존하지 않습니다. 별도 세분 검사는
여전히 통과해야 하며 실패 시 설계와 행렬을 반환하지 않습니다. `return_line`은
bool만 허용합니다. 기본 `False`는 기존 필드 그대로 `ImpedanceDesign`을 반환하며
저장 설계·실행 JSON에 옵션이나 행렬을 추가하지 않습니다. 이 행렬은 실수 준정적
선로이며 복소 유손실 특성 임피던스를 의미하지 않습니다.

`tests/sipi/test_design_documents.py`에서 네 템플릿과 직접 작성한 형상을 비교하고 JSON
왕복 후 C, C0, L, 유전 손실 행렬 보존을 검사합니다. 잘못된 필드·외부 변경 격리·탐색 실패
경로도 검사합니다. 실제 FEM의 50 Ω 스트립라인 탐색을 독립적으로 근을 구한 Cohn 등각사상
공식과 비교합니다. 폭 오차 1% 이내, 양쪽 메시 잔차 각각 0.1 Ω 이하가 실행 전 정한 기준입니다.
Linux, Python 3.12.14, NumPy 2.5.4, SciPy 1.18.1에서 47개 시험이 통과했습니다.
다른 플랫폼과 설치 패키지 수락은 필수 CI에서 별도로 다룹니다. 기존 물리 참조 허용값은 그대로입니다.
새 외부 의존성은 없으며 템플릿 동등성만으로 코플래너 구조 물리가 독립 검증됐다고 주장하지 않습니다.

[상관 공차 분석과 고정 피치 표집](study.md).

[지정 주파수 재료 공차·역산](material_impedance.md)은 스칼라·주축 재료 지정을 기하와 함께 보존합니다.

[단일 재료 파라미터 역산(design v3)](material_goals.md)은 선택 모델과 세분 메시 수락을 보존합니다.

[두 변수 차동·공통 임피던스 목표](pair_design.md)는 유한 범위의 국소 탐색과 동결 입력 메시 검사를 사용합니다.
