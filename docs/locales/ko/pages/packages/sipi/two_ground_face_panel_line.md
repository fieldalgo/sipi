# 두 접지면 면별 선로 저장

[English](../../../../../packages/sipi/two_ground_face_panel_line.md)

`TwoGroundFacePanelTransmissionLineDocument`는 직접
[면별 도체 모델](two_ground_face_conductor.md)을 동일 기하의 유전체 추출 및
기존 RLGC 네트워크와 함께 저장한다. 명시적 스키마는
`sipi.two-ground-face-panel-transmission-line/1`이다. 기존
[전체 표면 문서](two_ground_panel_line.md)의 스키마와 의미는 유지한다.

```python
from sipi import CrossSection, CrossSectionDocument, Layer, Trace
from sipi.two_ground_face_panel_line import TwoGroundFacePanelTransmissionLineDocument

metal = {"conductivity": 58e6, "relative_permeability": 1.0,
         "roughness": {"kind": "smooth"}}
section = CrossSection(
    [Layer("substrate", 0.002, 4.0, tan_delta=0.003)],
    [Trace("signal", x=0.0, width=0.0006, y=0.0007, thickness=0.00005)],
    width=0.008, top="ground",
)
doc = TwoGroundFacePanelTransmissionLineDocument(
    CrossSectionDocument(section, mesh={"edge_size": 5e-6,
                         "far_size": 0.0001, "grade": 0.05}),
    [1e9, 3e9, 10e9], materials={},
    conductors={"signal": {face: metal for face in ("bottom", "top", "left", "right")}},
    reference={"kind": "surfaces", "bottom": metal, "top": metal,
               "sides": None, "conductors": {}},
    ground_thickness=35e-6, length=0.02,
    panels_per_edge=64, interpolation_degree=16,
)
text = doc.dumps()
restored = TwoGroundFacePanelTransmissionLineDocument.loads(text)
result = restored.analyze()
```

최상위 필드는 정확히 `schema`, `cross_section`, `frequency_hz`, `materials`,
`conductors`, `reference`, `ground_thickness_m`, `length_m`, `reference_ohms`,
`panel`이다. 패널 제어는 명시적 `panels_per_edge`, `ground_modes`,
`interpolation_degree`이다. SI 단위·기존 메시 자원 한도·직접 면별 모델의
허용 조건을 적용한다. 신호는 네 이름의 면별 금속 기록을 정확히 포함한다.
접지 도체는 전체 표면 법칙 또는 `kind: "faces"`와 네 법칙을 선택한다.
기존 bulk·거칠기·평면 코팅 기록을 재사용한다.

정규화는 장을 풀지 않고 선택적 공유 모서리 기능의 설치도 요구하지 않는다.
중복 키·알 수 없거나 누락된 중첩 키·비유한 JSON·미지원 도체 형상·잘못된
신호/기준면 매핑·재료·표피 깊이/잔여 코어 위반을 거부한다. 접근자와 저장
입력은 분리된 스냅샷이다. 공유 기능과 수치 수렴은 실제 해석할 때 검사한다.

한 번의 공유 전류 풀이에서 면별 계수와 원래 전체 경계 근거를 얻는다.
같은 단면으로 저장된 유전체 메시를 만들고 신호 순서를 검사한 뒤 C/G를
전류 모델의 진공 C0·외부 인덕턴스·면별 가중 도체 손실과 결합한다. 이후
기존 전송선 네트워크를 구성한다. 모든 제어와 실제 메시 식별 정보를
보존하며 전류 계산 방법을 다른 장 방식으로 자동 전환하지 않는다.

`result.current_record()`는 `kind: "two-ground-rectangle-face-panels"`이고
면 라벨·부호 전류·전류 Gram 및 내장된 `whole_current` 기록을 포함한다.
`result.mesh_record()`는 실제 유전체 메시 관측을 반환한다. 둘 다 분리된
SI 딕셔너리이다.

공통 저장 실행·요청·기록·프로젝트·CLI 경로가 이 스키마를 받는다. 주파수
개수 예산은 장을 풀기 전에 검사한다. 완료 기록은 정확한 입력·RLGC·네트워크·
선택적 특성 임피던스/모드 진단·면별 표면 법칙·전류/메시 정보를 보존한다.
단계별 `TwoGroundFacePanelLineError`는 재료 검사·도체 검사·전류 풀이·메시·
유전체 추출·네트워크 구성에서의 실패에 대해 원입력·원인과 완료된 전류나
메시를 보존한다. 기록과 프로젝트를 다시 열 때 장을 재계산하지 않는다.

직접 모델의 표피 깊이·국소 평면 코팅·유한 외곽 한계는 그대로이다. 저장
실행 성공은 수렴·정확도 인증, 아이 다이어그램 계산, 새 브라우저 폼 완성을
뜻하지 않는다. 설계 판단 전에 기하·면별 양·유전체 메시·주파수 범위를
독립적으로 검증해야 한다. native/Worker 일치와 패키지 플랫폼 수락도
별도 검사이다.

[면별 금속을 유지하는 쌍 선로 역산](two_ground_face_pair_goal.md)

[유한 체적·패널·외곽 일치 평가](two_ground_face_resolution.md)

## 버전 2: 두 접지면의 금속 구간

`sipi.two-ground-face-panel-transmission-line/2`는 버전 1에 필드 `ground_bands` 하나를 더한 것입니다.
안쪽부터 바깥쪽으로 최대 16개이고, 각각 `{"half_width_m", "bottom", "top"}`으로 두 면의 표면 금속을
따로 줍니다. 구간 k는 신호 중심(신호들의 가장 왼쪽과 가장 오른쪽 x의 중점)에서 그 반폭 안이고 앞
구간 반폭 바깥인 두 접지면이며 양쪽 모두입니다. 아래 면 부분은 `bottom`, 위 면 부분은 `top`을
씁니다. 마지막 구간 바깥은 `reference.bottom`과 `reference.top`을 그대로 씁니다.

엔진은 두 면을 그 x 위치에서 나누고(galerkin `solve_two_ground_rectangle_ground_bands`, 구간마다 전체
면처럼 실공간에서 적분), 나누지 않은 풀이의 변 전류 결과를 비트 단위로 그대로 돌려줍니다. 그래서
구간마다 전류 Gram이 면처럼 자기 표면 임피던스로 R과 내부 L에 들어갑니다. 면 기록의 라벨 순서는
다음과 같습니다.

1. `reference:bottom:band:1` … `reference:bottom:band:k`
2. `reference:bottom`
3. `reference:top:band:1` … `reference:top:band:k`
4. `reference:top`
5. 접지 트레이스 면

버전 2에서 이 필드는 필수이고, 빈 목록이면 R, L, G, C가 버전 1과 정확히 같습니다. 버전 1은 이 필드를
읽지 않으며, 저장된 버전 1 문서는 바뀌지 않습니다.

```python
banded = TwoGroundFacePanelTransmissionLineDocument.from_dict(dict(
    doc.to_dict(), schema="sipi.two-ground-face-panel-transmission-line/2",
    ground_bands=[{"half_width_m": 0.3e-3, "bottom": dict(metal, conductivity=20e6),
                   "top": dict(metal, conductivity=30e6)}]))
banded.to_dict()["ground_bands"][0]["half_width_m"]   # 0.0003; analyze() splits both planes
```

시험이 확인하는 것(`tests/sipi/test_two_ground_face_panel_ground_bands.py`):

- 필드 풀이 없이 정규화하고, 구간 16개 초과·줄거나 같은 반폭·면 금속 누락·상자 밖 구간 경계를 거부합니다.
- 빈 목록이면 버전 1과 비트 단위로 같습니다.
- 모든 구간 금속이 그 면 금속과 같으면 R과 L이 버전 1과 1e-12 안이고 C와 G는 같습니다.
- 면마다 구간들과 바깥 부분의 합이 버전 1의 그 면 부분과 1e-12 안입니다.
- 구간 금속은 자기 부분에만 가중됩니다.

이 버전으로 가는 transmission-line 버전은 없습니다.

엔진의 양면 접지 구간 값은 체적 기준과 비교했습니다(openphysics-lab 연구 «ground bands of the two-ground
planes», 2026-12-09). 판정된 항목은 모두 통과했습니다(최대 구간 척도의 3.4e-4). 다만 기준이 자체
검사를 맞추지 못해(구간 합 1.6e-5, 좌우 대칭 1.2e-5, 기준 1e-6) 사전 기준의 판정은 보류했습니다.

상수 패널 구간 계산은 패널 풀이에 약 50–100 %의 시간을 더합니다. 이 섭동 표면 법칙은 유한 접지면 안의
전류 몰림이나 접지면의 틈을 모델링하지 않습니다.
