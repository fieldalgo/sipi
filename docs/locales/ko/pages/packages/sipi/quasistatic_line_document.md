# 준정적 주파수 해석 입력 저장

[English](../../../../../packages/sipi/quasistatic_line_document.md)

`QuasistaticLineDocument`는 명시적이거나 편집 가능한 단면과 균일 선로 주파수
계산을 함께 저장합니다. 기존 준정적 전계·네트워크 엔진을 재사용합니다.
읽기는 메시를 만들거나 풀지 않고 입력을 검증합니다.
`analyze()`는 단면을 한 번 추출해 `line`, `network`와 정규형 `input_json`을
반환합니다. 파일은 쓰지 않습니다.

```python
from sipi.template_document import TemplateSectionDocument
from sipi.quasistatic_line_document import QuasistaticLineDocument
from sipi.execution import execute_saved

section = TemplateSectionDocument('stripline',
    dict(width=.5e-3, plane_spacing=1e-3, eps_r=4, tan_delta=.01),
    mesh=dict(edge_size=8e-6, far_size=.3e-3, grade=.25))
plan = QuasistaticLineDocument(section, [0, 1e8, 2e8],
    resistance=5.3, length=.075, z_ref=47)
text = plan.dumps()
result = QuasistaticLineDocument.loads(text).analyze()
receipt = execute_saved(text)
```

엄격한 `sipi.quasistatic-line/1`은 정확히 `schema`, `section`,
`frequency_hz`, `resistance_ohm_per_m`, `length_m`, `reference_ohms`를 담습니다.
`section`은 기존 cross-section 또는 template-section 문서이며,
`sipi.template-section/1` 또는 `/2`(해석된 상자를 담은 기본 `TemplateSectionDocument`)입니다.
내포된 단면이 자기 버전을 밝히므로 바깥 스키마는 `/1` 그대로이고, 이전 파일도
그대로 읽히며 같은 결과를 줍니다. 편집 가능한 입력은 팩토리 매개변수, 정확한
기하와 해석된 메시를 보존하고, 원시 기하는 원시 기하로 남습니다. 주파수는 비어 있지
않고 유한하며 음이 아니고 엄격히 증가하는 Hz 배열입니다. 저항과 길이는 ohm/m와
m 단위의 유한하고 음이 아닌 스칼라이고, 기준 임피던스는 ohm 단위의 유한한 양의
스칼라입니다. 빠지거나 남는 키, 중복 JSON 키, 알 수 없는 버전, 수치 필드의
불리언과 비유한 수는 거부합니다. 반환된 사전은 복사본입니다.

저항은 **사용자가 제공하며**, 모든 신호선에서 같고 도체 좌표에서 대각입니다.
호출자가 의도한 귀환 기여도 포함해야 합니다.
엔진은 추출한 C/L과 상수 손실 탄젠트의 G(f)를 씁니다. 구리 저항, 표피 효과,
거칠기, 내부 인덕턴스나 재료 분산을 추정하지 않습니다. 그런 모델이 필요하면
별도의 transmission-line 재료·금속 계약을 쓰세요. 주파수 격자를 받아들였다고
준 TEM 유효성이나 정확도가 인증되는 것은 아닙니다. 메시와 외곽 영역 수렴을 확인하세요.

공통 실행 결과는 C, C0, C_loss, L과 함께 근단 신호선, 그다음 원단 신호선 순서의
전체 복소 단일 종단 네트워크를 보존합니다. 쌍이 비대칭이어도 전체 행렬을 보존합니다.
주파수 의존 transmission-line 문서의 진단 옵션은 여기서 받지 않습니다.

검증은 행렬 지수를 쓰는 독립 V/I 경계 방정식, DC 직렬 저항과 길이 0 through 극한,
상반성·수동성, 직접·저장 행렬의 정확한 일치와 단일 전계 추출을 포함합니다.
이 검사는 이 직렬화·전파 계약에 관한 것이며 제조 실측 정확도에 관한 것이 아닙니다.
