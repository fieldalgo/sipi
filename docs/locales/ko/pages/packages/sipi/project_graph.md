# 프로젝트 그래프(실험, 0·1단계)

[English](../../../../../packages/sipi/project_graph.md) · [A/B 프로젝트 저장](project.md) · [노드와 설계로 된 프로젝트(2단계)](graph_project.md) · [실행 요청](execution_request.md) · [실행 결과 기록](execution_record.md)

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
  확인하고 정의 해시를 함께 보관합니다. 묶음(`NodeResult`)은 이 방법으로만 만듭니다. 결과를
  소비하는 노드에서는 `consumed`가 실행이 쓴 상류 결과마다 노드·request ID·run ID·선언된
  아티팩트를 담습니다. 이 기록은 요청 안이 아니라 옆에 있으므로, 같은 바이트를 내보내는 상류
  재실행은 소비자의 요청을 바꾸지 않습니다.
- `graph.status(results, artifacts=...)`는 노드마다 `current`, `stale`, `none`을 줍니다.
  `stale`의 이유는 `definition-changed`(현재 정의의 결과가 없음), `engine-changed`(있지만
  호스트가 선언한 아티팩트가 `artifacts`와 다름, 실행 기록의 item 형식),
  `upstream-result-changed`, `upstream-not-current`, `upstream-result-refused`(아래 결과
  참조), `run-not-complete`(맞는 기록이 모두 실패하거나 완료되지 않은 실행)입니다. 완료된 실행만
  결과입니다. 실패한 실행은 묶여 이력에 남지만, 노드는 다시 계획되고 하류는 그것을 소비하지
  않습니다. 뒤의 완료된 실행이 current가 되고, 실패 앞의 완료된 실행은 계속 current입니다. 결과는
  지우지 않으므로 편집을 되돌리면 옛 결과가 다시 current가 됩니다.
- `graph.plan(targets, results, artifacts=...)`는 모든 목표가 current가 되도록 실행할 노드를
  상류부터 나열합니다. `definition` 상류는 하류 실행 안에 펼쳐지므로 따로 실행하지 않고,
  `result` 상류는(펼친 정의 안의 것도) 먼저 current여야 합니다. 나열된 순서로 실행하고 다음
  노드 전에 기록을 묶으세요. `inlined_definitions(node)`는 실행 한 번에 상류 문서가 몇 번
  펼쳐지는지 셉니다(둘 이상이면 그 계산을 되풀이하며, result 참조면 한 번만 실행).

<!-- example: not run, fragment, cross_section_document, line_document, circuit_document, results and engine are prepared elsewhere -->
```python
from sipi.project_graph import ProjectGraph

graph = ProjectGraph({
    'section': cross_section_document,
    'line': dict(line_document, cross_section={'$ref': {'node': 'section', 'mode': 'definition'}}),
    'circuit': dict(circuit_document, network={'kind': 'transmission-line',
        'document': {'$ref': {'node': 'line', 'mode': 'definition'}}}),
})
request = graph.request('circuit')          # same request ID as the nested circuit
graph.plan(['circuit'], results, artifacts=engine)
```

## 결과 참조(1단계)

`result` 참조는 네트워크 객체를 뜻하므로 `network` 키의 값이어야 합니다(회로의 network,
조립의 network나 연결 network, 변환의 network나 fixture, 대역의 network). 다른 자리면
그래프를 만들 때 거절합니다.

```json
{"schema": "sipi.circuit/4", "network": {"$ref": {"node": "line", "mode": "result"}}, "...": "..."}
```

선언된 엔진에서 상류 노드의 **current** 결과(아래 상태)로 풉니다. 그 결과의 네트워크를 기존
`LineNetwork.touchstone`이 Touchstone 2.0으로 씁니다(Hz, S, 실수/허수, 포트마다 기준 임피던스,
`%.17g`라 표본이 그대로 다시 읽힘). 그리고 새 네트워크 종류에 넣습니다.

```json
{"kind": "network-result",
 "touchstone": {"text": "[Version] 2.0 ...", "ports": 2, "port_names": ["near:signal", "far:signal"]},
 "provenance": {"node": "line", "definition_sha256": "...", "request_id": "..."}}
```

판독기는 `provenance`(노드 ID와 SHA-256 두 개, 형식만 확인하고 검증하지 않음)를 기록하고,
네트워크는 `touchstone` 입력과 똑같이 읽습니다. 같은 문서를 `touchstone` 네트워크로 쓰면 결과가
비트 단위로 같습니다. `sipi.circuit/4`, `sipi.network-assembly/5`, `sipi.network-transforms/5`,
`sipi.network-band/4`만 읽고, 이전 버전은 `network-result requires circuit/4,
network-assembly/5, network-transforms/5 or network-band/4`로 거절합니다. 각각 이전 버전에 이
종류를 더한 것이며, circuit/4·network-transforms/5·network-band/4는 network-assembly/4·/5와
network-transforms/5도 중첩하므로, 비아는 조립 안에서만 그곳에 들어갑니다(비아 문서 자체는
network-assembly/4·/5만 받음). 길이 설계는 RLGC를 추출할 필드 선로가 필요하므로 새 버전이
없습니다.

저장된 주파수 격자와 포트는 그대로 넘깁니다. 하류 판독기가 받지 않으면(예: 다른 구성 요소가
다른 주파수를 쓰는 조립) 상류의 격자와 판독기의 이유를 밝혀 거절하며, 보간하거나 순서를 바꾸지
않습니다.

결과를 소비하는 노드(직접이든 펼친 정의를 거쳐서든, `consumes_results(node)`)에서는
`resolve`, `request`, `definition_sha256`, `bind`가 `results`와 `artifacts`를 받습니다. 그
정의 해시는 각 `network-result`를 상류 노드와 그 정의 해시로 바꾸므로, 결과를 준 실행이 아니라
상류 정의를 가리킵니다. 소비하는 상류가 모두 current가 될 때까지는 None입니다. 그때까지
`resolve`, `request`, `input_sha256`은 노드와 상류를 밝힌 `ValueError`(`node cr: upstream a has no
current result for the declared artifacts; run it first`)를 내고, `plan`은 상류를 먼저 넣습니다.

### 상류를 다시 실행할 때

소비자의 요청에는 상류가 내보낸 바이트가 들어가므로 상태 규칙이 요청에서 나옵니다.

- 같은 상류 정의, 같은 내보낸 바이트(예: 새 엔진에서 표본을 그대로 재현한 재실행): 소비자의
  request ID가 그대로이므로 결과를 계속 쓸 수 있고, 자기 엔진이 바뀐 경우에만 stale입니다.
- 같은 정의, 다른 바이트: 소비자는 `upstream-result-changed`로 `stale`이 되어 다시 실행합니다.
- 상류가 current가 아님: 소비자는 `stale`(`upstream-not-current`)이나 `none`이며, 상류가
  실행될 때까지 정의 해시가 없습니다.

다른 두 규칙도 검토했습니다. 바이트가 같아도 상류의 선택된 실행이 바뀌면 모든 소비자를 stale로
두는 것(늘 안전하지만 엔진을 올릴 때마다 모든 사슬을 다시 계산)과, 상류 정의만 보고 소비자를
current로 두고 경고만 붙이는 것(실행이 가장 적지만 소비자가 상류의 현재 결과와 조용히 다를 수
있음)입니다. 위 규칙은 바뀐 것이 없으면 다시 계산하지 않고, 다른 결과를 조용히 섞지 않습니다.
허용오차는 쓰지 않으며, 한 비트라도 다르면 stale입니다.

## 한도

그래프를 만들 때 검사하며, 메시지가 한도를 밝힙니다.

| 한도 | 값 | 메시지 |
|---|---|---|
| 노드 | 1–256 | `a project graph needs 1..256 nodes` |
| 모든 노드 문서의 정규 크기 | `max_graph_bytes`, 기본 16 MiB, 최대 64 MiB(저장 프로젝트와 같음) | `... more than max_graph_bytes ...` |
| 노드 문서 하나 | 그 노드의 `max_input_bytes`(기본 262144, 요청과 같음) | `node X: document of N canonical bytes exceeds its max_input_bytes` |
| 가장 긴 참조 경로 | 노드 32개(실제 중첩은 몇 단계) | `node X: reference path of N nodes exceeds 32` |

풀린 문서도 기존 판독기가 그 노드의 `max_input_bytes`로 제한합니다(`saved input exceeds
max_input_bytes`). 큰 상류 문서를 펼치는 노드는 제어값에서 한도를 키워야 합니다.

## 비용

그래프는 불변이므로 풀린 문서와 해시는 그래프마다 한 번 계산해 이후 호출이 다시 씁니다.
Linux(Python 3.13)에서 값싼 lumped-network 문서로 잰 값입니다. *사슬*은 lumped network →
network-assembly(참조 둘) → network-transforms → circuit 묶음(판독기가 받는 가장 깊은 중첩)의
반복, *부채꼴*은 노드 하나를 나머지가 모두 참조, *다이아몬드*는 노드 하나를 조립마다 두 번
참조하고 조립마다 변환 하나가 참조합니다. 모든 노드 해시는 풀린 문서 정규화를 포함하며, 그
뒤 상태·계획은 밀리초입니다.

| 그래프 | 노드 | 전체 해시, s(첫 버전) | 전체 해시, s | 상태, ms | 계획, ms | 최대, MB |
|---|---|---|---|---|---|---|
| 사슬 | 16 / 64 / 256 | 1.7 / 75 / 미실행 | 0.05 / 0.25 / 1.0 | 0.3 / 0.6 / 1.0 | 0.3 / 0.6 / 2.1 | 0.6 |
| 부채꼴 | 16 / 64 / 256 | 1.2 / 56 / 미실행 | 0.03 / 0.13 / 0.6 | 0.2 / 0.4 / 1.2 | 0.2 / 0.7 / 2.1 | 0.6 |
| 다이아몬드 | 15 / 63 / 255 | 1.7 / 75 / 미실행 | 0.05 / 0.24 / 1.2 | 0.3 / 0.8 / 1.2 | 0.3 / 0.9 / 2.3 | 0.6 |

첫 버전은 호출마다 모든 노드와 상류를 다시 읽었습니다(이차, 64노드에서 상태·계획 한 번에
0.8–1.6 s). 1.34 MB 4포트 2600주파수 Touchstone 네트워크를 품은 조립을 변환이 참조하면 세
노드 해시에 1.9 s(판독기가 풀린 문서마다 Touchstone 본문을 한 번 해석), 요청 만들기에 1.1 s,
최대 메모리 17 MB입니다. 캐시는 해시와 request ID를 바꾸지 않으며 시험이 이를 고정합니다.

### 결과를 소비하는 그래프

같은 방식으로 재되, 모든 노드를 계획 순서대로 실행해 묶었습니다. *사슬*은 lumped network →
network-assembly/5(그 결과 소비) → network-transforms/5(그 결과 소비) → circuit/4(그 결과 소비)의
반복, *부채꼴*은 lumped network 하나를 모든 회로가 소비, *다이아몬드*는 lumped network 하나를
조립마다 두 번 소비하고 각 조립을 변환에 펼친 것입니다. *첫 상태*는 모든 결과를 묶은 새 그래프에서
잰 것이고 *계획*과 *전체 해시*는 그 뒤입니다. 첫 버전은 호출마다 소비하는 결과를 모두 다시
내보내고 다시 정규화했습니다.

| 그래프 | 노드 | 전체 실행·묶기, s(첫 버전) | 전체 실행·묶기, s | 첫 상태, ms(첫 버전) | 첫 상태, ms | 계획, ms(첫 버전) | 계획, ms | 전체 해시, s(첫 버전) | 전체 해시, ms |
|---|---|---|---|---|---|---|---|---|---|
| 사슬 | 16 / 64 / 256 | 1.5 / 20 / 미실행 | 0.24 / 1.1 / 5.8 | 65 / 270 / 미실행 | 78 / 250 / 1200 | 57 / 260 / 미실행 | 0.4 / 0.3 / 1.2 | 1.1 / 17 / 미실행 | 2.5 / 8.7 / 140 |
| 부채꼴 | 16 / 64 / 256 | 1.7 / 28 / 미실행 | 0.25 / 1.5 / 14* | 62 / 250 / 미실행 | 46 / 200 / 1030 | 63 / 250 / 미실행 | 0.2 / 0.4 / 0.7 | 1.0 / 18 / 미실행 | 1.6 / 8.1 / 90 |
| 다이아몬드 | 15 / 63 / 255 | 2.9 / 49 / 미실행 | 0.38 / 2.1 / 11 | 100 / 450 / 미실행 | 91 / 450 / 2070 | 100 / 450 / 미실행 | 0.3 / 0.7 / 0.8 | 1.7 / 31 / 미실행 | 1.4 / 10 / 88 |

\* 묶인 결과마다 네트워크 digest를 보관하는 마지막 변경 전에 잰 값입니다. 사슬·다이아몬드의
64·256노드는 그 뒤입니다. 첫 상태는 선형입니다(노드당 약 4–8 ms: 소비자마다 상류 결과를 내보내고
문서를 한 번 읽음). 그 뒤 결과는 상류 노드·정의 해시·request ID·run ID·저장 네트워크 digest를
열쇠로 그래프마다 보관하고, 최근 (결과, 엔진) 조합 여덟 개의 상태를 보관하므로 계획과 해시는
밀리초입니다. 추적된 최대 메모리는 1.5 MB 미만입니다. 전체 실행·묶기는 노드가 네 배일 때 약 다섯
배 늘어납니다. 묶을 때마다 그래프 전체를 한 번 확인하기 때문입니다.

위의 1.34 MB Touchstone 조립을 변환이 소비하면, 두 노드의 계획·실행·묶기 4.6 s, 첫 상태 2.6 s
(내보낸 Touchstone은 1.73 MB이며 한 번 읽음), 그 뒤 계획·해시는 1 ms 미만, 새 그래프에서 소비자의
요청 만들기 3.3 s, 최대 24 MB입니다. 캐시는 고정 해시와 request ID를 바꾸지 않습니다.

## import 발자국과 Pyodide

`sipi.project_graph`는 정규화에 기존 문서 판독기가 필요하므로 numpy, scipy, shapely,
galerkin, meshine과 함께 패키지를 import합니다. Linux에서 약 1270개 모듈(scipy 534),
1.1 s입니다. Node 22 위 Pyodide 0.27.7(Python 3.12.7)에서 numpy·scipy·shapely는 Pyodide의
것, array-api-compat는 PyPI의 것, sipi·galerkin·meshine은 소스를 복사해 쓰면 import는
4.8 s(1306개 모듈)이고, 시험의 사슬 세 개가 Linux와 같은 정의 해시·request ID를 줍니다.
브라우저 빌드는 시험하지 않았습니다.

## 한 프로젝트의 그래프들(2단계)

[노드와 설계로 된 저장 프로젝트](graph_project.md)는 설계 변형마다 그래프를 하나씩 만듭니다. 이를
위해 선택 사항 세 가지를 더했으며, 어느 것도 풀린 문서·해시·request ID를 바꾸지 않습니다.

- `ProjectGraph(..., source_texts={node: text})`는 노드 문서의 원래 JSON 본문을 줍니다(주어진
  문서로 읽혀야 합니다). 그런 노드의 크기는 그 본문의 크기이고, 참조가 없는 노드는 그 본문으로
  읽고 요청을 만듭니다. 그래서 적힌 대로 받아들여진 입력은 정규형이 더 커도 계속 받아들여집니다.
  `SavedExecutionRequest`가 원문을 다루는 방식과 같습니다.
- `ProjectGraph(..., shared=mapping)`은 여러 그래프가 정규화 문서, 요청, 내보낸 결과를 함께 쓰게
  합니다. 모두 입력에만 달린 값입니다.
- `input_sha256(node)`는 풀어서 정규화한 문서의 SHA-256(요청의 `input_sha256`)이고,
  `consumed_nodes(node)`는 노드를 한 번 실행할 때 결과를 소비하는 노드들입니다.

`bind`는 이제 그래프 전체가 아니라 그 노드와 상류만 살피므로, 기록을 많이 묶는 일이 노드 수에
대해 이차가 아닙니다.

## 남은 한계

- 등록된 스키마를 가진 저장 문서만 노드가 될 수 있습니다. 선로 안의 유전체 재료처럼 자기
  스키마 없이 중첩되는 기록은 아직 노드로 공유할 수 없습니다.
- 결과는 single-ended 네트워크로만 넘깁니다. 네트워크가 없는 결과(스터디, 설계)는 소비할 수
  없습니다.
- 브라우저 Pyodide 빌드는 시험하지 않았습니다.

## 시험

`tests/sipi/test_project_graph.py`(30개)는 실제 사슬을 만듭니다: 단면 → transmission-line/7 →
circuit/1, 단면 → transmission-line/8 → circuit/2, 단면 → transmission-line/8 →
network-assembly/2(두 구성 요소 모두) → network-transforms/3. 풀린 문서마다 손으로 쓴 중첩
문서와 정규화 바이트·request ID가 같고 `$ref`가 남지 않습니다. 정의 해시와 request ID는
고정값이며, 모든 객체의 키를 뒤집어도, 캐시가 있든 없든 같습니다.

결과 참조에서는 lumped network와 필드를 푸는 마이크로스트립 선로를 실행해 묶고 넘깁니다. 소비자의
request ID·입력·영수증이 그 `network-result`를 손으로 넣은 같은 문서의 것과 같고,
`network-result`가 이전 회로의 `touchstone` 입력과 같은 실행 결과를 주며, 넘겨진 S가 상류의
것과 같습니다. 결과 참조가 놓일 수 있는 자리, current 상류 기다리기, 바이트가 다른 다른 실행,
바이트가 같은 새 엔진, 상류 편집과 되돌리기, 거절되는 주파수 격자, 이 종류를 읽는 컨테이너 버전,
펼친 정의를 거치는 계획과 펼침 횟수도 확인합니다. 0단계의 문법, 한도, 해시 불변도
그대로입니다. 푸는 것은 lumped network와 작은 마이크로스트립 하나뿐입니다.
