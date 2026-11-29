# 프로젝트 그래프(실험, 0단계)

[English](../../../../../packages/sipi/project_graph.md) · [A/B 프로젝트 저장](project.md) · [실행 요청](execution_request.md) · [실행 결과 기록](execution_record.md)

`sipi.project_graph`는 프로젝트 안에서 저장 문서들을 잇는 순수 핵심입니다. `sipi`
패키지에서 내보내지 않고, 자기 저장 스키마가 없으며, 바뀔 수 있습니다.
`sipi.project/1`과 기존 문서 스키마는 모두 그대로입니다. 파일을 읽거나 쓰지 않고, 프로세스를
시작하지 않으며, 필드를 계산하지 않습니다. 노드 실행은 호스트가 기존
`SavedExecutionRequest`를 부르는 일입니다.

## 참조

노드는 저장 문서 하나를 가집니다. 중첩 저장 문서가 들어가는 곳 어디에서나 그 문서 대신 다른
노드에 대한 참조를 둘 수 있습니다.

```json
{"$ref": {"node": "line", "mode": "definition"}}
```

`"$ref"`는 그 객체의 유일한 키여야 하고, `node`는 노드 ID(`[A-Za-z0-9._:-]{1,128}`),
`mode`는 `definition`이나 `result`입니다. 노드 자체는 참조일 수 없습니다. 없는 노드, 순환
(`reference cycle: a -> b -> a`), 다른 mode, 형식이 틀린 참조는 그래프를 만들 때 거절합니다.
기존 문서 판독기는 계속 `$ref`를 거절하므로 엔진 스키마에 들어가지 않습니다.

## 참조가 놓이는 자리

SIPI는 문서를 두 가지 모양으로 중첩하며, 참조는 어느 쪽에서든 문서를 대신합니다.

| 자리 | 하류 노드가 적는 모양 |
|---|---|
| 네트워크 입력(회로, 네트워크 조립과 그 연결, 변환, 대역, 길이 설계) | `{"kind": "transmission-line", "document": {"$ref": ...}}` |
| 직접 필드(선로의 `cross_section`, panel·방법 선로의 `line`, `study`, `startup` 등) | `"cross_section": {"$ref": ...}` |

네트워크 `kind` 같은 자리의 겉모양은 하류 문서에 그대로 남고, 암묵적으로 감싸지 않습니다.
네트워크 kind는 기존 판독기의 것입니다: `transmission-line`, `volume-line`, `lumped-network`,
`network-assembly`, `network-transform`(`sipi.network-transforms/N`용 단수형). 잘못된 자리의
참조(단면을 `transmission-line` 네트워크로, 선로를 `volume-line`으로)는 노드를 풀 때 기존
판독기가 거절합니다.

## 풀기, 정체성, 상태

- `graph.resolve(node)`는 각 `definition` 참조 자리에 상류 노드의 정규 문서를 재귀적으로
  펼치고, 기존 판독기로 정규화합니다. 결과는 SIPI가 이미 받는 자기 완결 중첩 문서이며 `$ref`가
  남지 않습니다.
- `graph.request(node)`는 그 문서에 노드의 제어값(`max_input_bytes`, `max_evaluations`,
  `diagnostics`; 기본값은 `SavedExecutionRequest`의 것)을 붙인 `SavedExecutionRequest`입니다.
  request ID는 손으로 쓴 같은 문서의 request ID와 같습니다.
- `graph.definition_sha256(node)`는 정규 입력과, 참조마다 JSON 포인터·대상·mode·대상의 해시를
  담은 Merkle 해시입니다. 키 순서, 숫자 표기, 판독기가 적어 넣는 기본값은 바꾸지 않고, 상류의
  의미 있는 변경은 모든 하류 해시를 바꿉니다.
- `graph.bind(node, record)`는 `SavedExecutionRecord`가 노드의 현재 요청으로 실행됐는지
  확인하고 정의 해시를 함께 보관합니다.
- `graph.status(results, artifacts=...)`는 노드마다 `current`, `stale`, `none`을 줍니다.
  `stale`의 이유는 `definition-changed`(현재 정의의 결과가 없음)나 `engine-changed`(있지만
  호스트가 선언한 아티팩트가 `artifacts`와 다름, 실행 기록의 item 형식)입니다. 결과는 지우지
  않으므로 편집을 되돌리면 옛 결과가 다시 current가 됩니다.
- `graph.plan(targets, results, artifacts=...)`는 모든 목표가 current가 되도록 실행할 노드를
  상류부터 나열합니다. `definition` 상류는 하류 실행 안에 펼쳐지므로 따로 실행하지 않고,
  `result` 상류는 먼저 current여야 합니다.

```python
from sipi.project_graph import ProjectGraph

graph = ProjectGraph({
    'section': cross_section_document,
    'line': dict(line_document, cross_section={'$ref': {'node': 'section', 'mode': 'definition'}}),
    'circuit': dict(circuit_document, network={'kind': 'transmission-line',
        'document': {'$ref': {'node': 'line', 'mode': 'definition'}}}),
})
request = graph.request('circuit')          # 중첩 회로와 같은 request ID
graph.plan(['circuit'], results, artifacts=engine)
```

## 0단계의 한계

- `result` 참조는 검증·해시·계획까지만 하고 풀지 않습니다. `resolve`와 `request`는 거절합니다.
  저장된 결과를 담는 네트워크 형식은 다음 단계입니다. 그때까지 result 참조에 기대는 노드의
  해시는 적힌 필드(엄격한 JSON, 정렬된 키, 판독기 정규화 아님)를 쓰므로 숫자 표기가 영향을 주며,
  결과를 펼칠 수 있게 되면 그 해시는 바뀝니다.
- 등록된 스키마를 가진 저장 문서만 노드가 될 수 있습니다. 선로 안의 유전체 재료처럼 자기
  스키마 없이 중첩되는 기록은 아직 노드로 공유할 수 없습니다.
- `definition` 참조는 지금의 중첩 문서처럼 하류 실행마다 상류 계산을 되풀이합니다.

## 시험

`tests/sipi/test_project_graph.py`(20개)는 실제 사슬을 만듭니다: 단면 → transmission-line/7 →
circuit/1, 단면 → transmission-line/8 → circuit/2, 단면 → transmission-line/8 →
network-assembly/2(두 구성 요소 모두) → network-transforms/3. 풀린 문서마다 손으로 쓴 중첩
문서와 정규화 바이트·request ID가 같고 `$ref`가 남지 않습니다. 엄격한 참조 문법, 거절, 포인터
이스케이프, 키 순서·숫자 표기·적어 넣는 기본값에 대한 해시 불변, 편집·되돌리기 전파, 엔진
변경, 계획도 확인합니다. 무엇이든 실행하는 것은 상태 시험(lumped network)뿐이고, 필드를
계산하는 시험은 없습니다.
