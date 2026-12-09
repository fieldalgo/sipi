# 노드와 설계로 된 프로젝트(실험, 2단계)

[English](../../../../../packages/sipi/graph_project.md) · [프로젝트 그래프](project_graph.md) · [A/B 프로젝트 저장](project.md) · [실행 요청](execution_request.md) · [실행 결과 기록](execution_record.md)

`SavedGraphProject`(`sipi.graph_project`)는 [프로젝트 그래프](project_graph.md)와 그 결과를
불변 JSON 스냅숏 하나, `sipi.project/2`로 저장합니다. 공유 **노드**(서로를 참조할 수 있는 저장
문서)와 **설계**를 담습니다. 설계는 what-if입니다. 일부 노드를 덮어쓰고 자기 결과 이력을
가집니다. 설계가 바꾸지 않은 노드는 모든 설계에서 정의가 같으므로, 한 번 계산한 결과를 다시
실행하지 않고 씁니다.

`sipi` 패키지에서 내보내지 않으며 바뀔 수 있습니다. 파일을 읽거나 쓰지 않고, 프로세스를
시작하지 않으며, 필드를 계산하지 않습니다. `sipi.project/1`, `SavedProject`, 모든 문서
스키마는 그대로이고, 버전 1은 명시적 호출로만 변환합니다.

```python
import hashlib, json
from sipi import LumpedNetworkDocument
from sipi.execution_record import SavedExecutionRecord
from sipi.graph_project import SavedGraphProject

# Synthetic example metadata; the application must check actual build artifacts.
engine = [dict(component='sipi', version='example-only', kind='wheel',
               sha256=hashlib.sha256(b'demonstration artifact').hexdigest())]
channel = LumpedNetworkDocument([0, 1e9], resistance=10, inductance=2e-9).dumps()
load = json.dumps({
    'schema': 'sipi.circuit/4',
    'network': {'$ref': {'node': 'channel', 'mode': 'result'}},
    'excitation': {'kind': 'sources', 'voltages': {'near': 1}},
    'terminations': {'far': 50}})
project = SavedGraphProject(
    [dict(node_id='channel', label='Series channel', source_text=channel),
     dict(node_id='load', label='50 ohm load', source_text=load)],
    project_id='demo:board', design_id='a', title='Load comparison', label='Baseline')

def run(project, design_id, run_tag):
    for node_id in project.plan(design_id, ['load'], artifacts=engine):
        request = project.prepare(design_id, node_id, artifacts=engine)
        record = SavedExecutionRecord(request, request.run(),
                                      run_id=f'{run_tag}:{node_id}', artifacts=engine)
        project = project.attach_record(design_id, node_id, record)
    return project

project = run(project, 'a', 'demo:a')                  # runs channel, then load
project = project.add_design('b', '75 ohm load',
                             overrides={'load': load.replace('50', '75')})
assert project.plan('b', ['load'], artifacts=engine) == ('load',)   # channel is reused
project = run(project, 'b', 'demo:b')
assert project.status('b', artifacts=engine)['channel'].run_id == 'demo:a:channel'

saved_text = project.dumps()        # the application chooses where to keep this
restored = SavedGraphProject.loads(saved_text)
assert restored.dumps() == saved_text
assert all(s.state == 'current' for s in restored.status('b', artifacts=engine).values())
```

## 저장 내용

`sipi.project/2`는 정확히 `schema`, `project_id`, `title`, `nodes`, `designs`,
`content_sha256`을 가집니다.

```json
{"schema": "sipi.project/2", "project_id": "board-x", "title": "...",
 "nodes": [
   {"node_id": "channel", "label": "...", "source_text": "{...}",
    "controls": {"max_input_bytes": 262144, "max_evaluations": 128, "diagnostics": []}}],
 "designs": [
   {"design_id": "b", "label": "...",
    "overrides": {"load": {"source_text": "{...}", "controls": {"...": "..."}}},
    "records": [
      {"node_id": "load",
       "consumed": [{"node": "channel", "request_id": "...", "run_id": "...", "artifacts": ["..."]}],
       "record": {"schema": "sipi.execution-record/1", "...": "..."}}],
    "selected": {"load": "<run_id>"}}],
 "content_sha256": "..."}
```

- **노드**는 정확히 `node_id`, `label`, `source_text`, `controls`를 가집니다. `source_text`는
  적힌 그대로의 문서이며 바이트 단위로 보존합니다. `{"$ref": {"node", "mode"}}`
  [참조](project_graph.md#참조)를 담을 수 있습니다. 참조는 프로젝트 안에서만 있고 풀린 문서에는
  남지 않습니다. `controls`는 정규형 요청 제어값이며, request ID가 이를 포함하므로 필수입니다.
  노드 순서는 보존합니다.
- **설계**는 정확히 `design_id`, `label`, `overrides`, `records`, `selected`를 가집니다.
  `overrides`는 기존 노드 ID를 그 설계만의 `source_text`와 `controls`에 대응시킵니다. 설계의
  그래프는 공유 노드에서 이것들만 바꾼 것입니다.
- **기록** 항목은 정확히 `node_id`, `consumed`, `record`를 가집니다. `record`는 바뀌지 않은
  [실행 결과 기록](execution_record.md)(버전 1 또는 2)입니다. `consumed`는 결과를 소비하는
  노드에서 그 기록이 함께 실행된 상류 실행을 하나씩 적습니다: `node`, `request_id`, `run_id`,
  선언된 `artifacts`(1단계 묶음의 `consumed` 행). 그 밖에는 비어 있습니다.
- `selected`는 노드 ID를 그 노드가 명시적으로 선택한 run ID에 대응시킵니다.

체크섬·정규형·엄격함은 `sipi.project/1`과 같습니다. 체크섬은 `content_sha256`을 뺀 모든 필드를
정렬된 키, 빈칸 없는 구분자, 이스케이프하지 않은 UTF-8로 해시하며, 읽을 때 고쳐 쓰지 않습니다.
모르는 키와 중복 키, 유한하지 않은 수, 지원하지 않는 버전, 손상된 중첩 기록은 거절합니다. 결과
없이 읽을 수 있는 노드는 프로젝트를 읽을 때 모든 설계에서 유효한 문서여야 하고, 없는 노드와
참조 순환은 설계 이름과 함께 거절합니다(`design b: reference cycle: a -> ca -> a`).

## 저장된 기록은 다시 묶습니다

기록을 노드 정의에 묶는 일(`NodeResult`)은 여전히 `ProjectGraph.bind`만 합니다. 그래서 파일은
정의 해시를 저장하지 않습니다. 프로젝트를 읽으면 각 기록을 각 설계의 그래프에서 다시 묶습니다.

- 결과를 소비하지 않는 노드의 기록은 그 요청이 그 설계에서 노드의 현재 요청일 때 묶입니다.
- 결과를 소비하는 노드의 기록은 `consumed`가 가리키는 상류 실행을 먼저 묶은 뒤, 그것들만을 상류
  결과로, 그 `artifacts`를 엔진 선언으로 하여 묶습니다. 묶음이 알려 주는 `consumed` 행이 저장된
  것과 정확히 같을 때만 인정합니다.

묶이지 않는 기록(다른 정의, 바뀌었거나 없어진 상류 실행, 위조된 노드 ID나 `consumed` 행)은
이력에 남고 current가 아닙니다. 아무것도 지우지 않으므로 이전 정의로 돌아가면 그 기록이 다시
current가 됩니다. 한 소비자의 사슬은 하나의 엔진 선언 아래에서 실행된 것이어야 다시 묶입니다.

## 결과는 설계 사이에서 공유됩니다

모든 설계의 기록이 하나의 풀을 이룹니다. `results(design_id)`는 그 설계에서 쓸 수 있는 묶음,
곧 프로젝트의 기록 가운데 그 설계의 그래프에서 묶이는 것 전부입니다.
`status(design_id, artifacts=...)`와 `plan(design_id, targets, artifacts=...)`는 이 결과로 구한
[프로젝트 그래프](project_graph.md#풀기-정체성-상태)의 상태와 계획입니다. 따라서

- 설계가 바꾸지 않았고 상류도 그대로인 노드는 어느 설계가 계산했든 그 실행으로 `current`이며
  다시 계획하지 않습니다.
- 설계가 덮어쓴 노드와 그 하류 전체는 그 설계에서 실행하기 전까지 `stale`입니다.

쓸 수 있는 결과가 없는 노드는, 프로젝트에 그 노드의 기록이 하나라도 있으면 `none`이 아니라
`stale`입니다. 현재 정의에 묶인 기록이 없으면(정의가 바뀌었거나 기록의 상류 실행이 없어졌거나
달라짐) `definition-changed`, 소비하는 상류 결과가 없으면 `upstream-not-current`입니다. 나머지
이유는 그래프의 것과 같습니다.

설계를 지우면 그 기록도 지워지며, 그것을 함께 쓰던 설계에서도 사라집니다.

## 선택은 명시적입니다

`current_record(design_id, node_id)`는 설계가 그 노드에 선택한 기록이나 `None`을 돌려줍니다.
가장 최근 기록을 돌려주는 일은 없습니다. `status`는 별개의 질문(이 설계가 쓸 수 있는 결과가
있는가)이며, 선택 없이 풀에서 답합니다.

설계에서 선택이 있는 노드는 그 설계에서 그 기록만 내놓습니다. 그래서 보이는 결과가 하류 노드로
넘어가는 결과입니다. 선택은 그 기록이 그 설계에서 묶이는 동안만 유효합니다. `select_record`와
`attach_record(..., select=True)`는 묶이지 않는 기록을 거절하고, 선택을 깨는 편집은 선택을
지우고 이력은 남깁니다. 다른 설계에 보관된 기록을 선택할 수 있습니다. 진행 중인 실행의 수락은
버전 1처럼 호스트의 일입니다.

## 편집

모든 편집은 새 스냅숏을 돌려주고 설정된 `max_project_bytes`를 유지합니다. 편집은 저장된 기록을
이미 검증된 그대로 넘기고 스냅숏의 나머지를 다시 검사합니다. 새 기록은 `attach_record`에 준 것뿐입니다.
크기, 체크섬, 본문은 기록 자신의 텍스트로 계산하므로, 스냅숏은 그 본문을 읽었을 때와 같습니다. 시험은
모든 편집(거절되는 편집 포함)을 무작위 순서로 적용하고, 결과를 파싱한 프로젝트 전체에 같은 편집을 한
것과 `from_dict(to_dict())`에 바이트 단위로 대조합니다.

| 편집(4포트 2000점 기록) | 기록 9개, 65 MB | 기록 40개, 286 MB | 2026-12-09 이전 기록 40개 |
|---|---|---|---|
| `select_record` | 0.6 s | 1.4 s | 17.1 s |
| `add_design` | 0.3 s | 1.1 s | 16.6 s |
| `set_override` | 0.3 s | 1.0 s | 15.4 s |
| `attach_record`(작은 기록) | 0.2 s | 1.0 s | 16.0 s |
| `add_node` | 0.6 s | 2.7 s | 17.1 s |

Linux, Python 3.13, CPU 4개에서 새로 읽은 프로젝트의 편집 하나를 새 프로세스로 쟀고, 세 번의
중앙값입니다. 이전 열은 main `43f6d4f`입니다.

| 호출 | 효과 |
|---|---|
| `add_node(id, label, text, controls=None)` | 공유 노드 추가(요청의 기본 제어값). |
| `update_node(id, text, controls=None, label=None)` | 공유 정의 교체. 제어값은 주지 않으면 그대로. |
| `remove_node(id)` | 노드와 그 덮어쓰기·기록·선택 제거. 참조되는 동안은 거절. |
| `add_design(id, label, overrides=None)` | 설계 추가. `overrides`는 노드 ID를 본문이나 `(본문, controls)`에 대응. |
| `duplicate_design(source, id, label)` | 덮어쓰기를 복사. 이력·선택은 없음. 공유 결과는 그대로 쓰임. |
| `remove_design(id)` | 설계와 그 기록 제거. 설계는 하나 이상 남아야 함. |
| `set_override(design, node, text, controls=None)`, `clear_override(design, node)` | 한 설계의 한 노드를 바꾸거나 공유 정의로 되돌림. |
| `attach_record(design, node, record, artifacts=None, select=False)` | 이력에 추가. 소비자는 상류 실행을 이때 기록(아래). |
| `select_record(design, node, run_id)` | 어느 설계에 있든 그 노드의 기록을 선택. `None`은 해제. |
| `remove_record(design, run_id)` | 이력 한 건 제거. |

결과를 소비하는 노드의 `attach_record`는 `artifacts`(기본값: 기록 자신이 선언한 artifacts)에서
current인 상류로 기록을 묶고, 소비한 실행을 저장합니다. 묶이지 않으면(상류가 바뀐 뒤 늦게 온
응답) `consumed`가 빈 이력으로 남고 나중에 current가 될 수 없습니다.

`node(id)`, `design(id)`, `to_dict()`는 분리된 사본을 돌려줍니다. `definition(design, node)`는
설계가 보는 노드, `graph(design)`은 설계의 `ProjectGraph`(정의가 같은 설계끼리는 하나를 공유),
`prepare(design, node, artifacts=None)`는 노드의 `SavedExecutionRequest`(소비하는 상류에 현재 결과가
없으면 그 상류를 밝힌 `ValueError`),
`find_record(run_id)`는 실행의 설계·노드·기록입니다. 참조가 없는 노드는 적힌 본문 그대로 요청을
만들므로, 정규형이 더 커지더라도 요청의 원문과 바이트 한도가 유지됩니다.

## 한도

| 한도 | 값 | 메시지 |
|---|---|---|
| 노드 | 1~256 | `project must contain 1..256 nodes` |
| 설계 | 1~64 | `project must contain 1..64 designs` |
| 기록(모든 설계 합) | 512 이하 | `project must contain at most 512 execution records` |
| 원문과 정규 JSON | `max_project_bytes`, 기본 16 MiB(버전 1과 같음), 1바이트~1 GiB | `saved project exceeds max_project_bytes` |
| 저장된 기록 하나 | 64 MiB, `max_project_bytes`가 더 작으면 그 값 | `saved result exceeds max_record_bytes` |
| 노드·덮어쓰기 본문 하나 | 자신의 `max_input_bytes` | `... source_text exceeds its max_input_bytes` |
| 제목, 라벨 | UTF-8 512·256바이트, 제어 문자 없음 | 버전 1과 같음 |

참조 경로는 그래프와 같이 32노드 이하입니다. 노드·설계·run ID는 `[A-Za-z0-9._:-]{1,128}`이며,
run ID는 프로젝트 전체에서 유일합니다.

## 버전 1 변환

`upgrade_project(project, node_id='main', node_label=None, max_project_bytes=None)`은 `SavedProject`를 받아 노드가
하나인 `SavedGraphProject`를 돌려줍니다. 노드는 첫 설계의 원문과 제어값을 가지고, 원문이나
제어값이 다른 설계는 그 노드를 덮어씁니다. 설계의 순서·ID·라벨, 기록(바이트 그대로, `consumed`는
빈 목록), 선택을 유지합니다. 원래 스냅숏은 바뀌지 않습니다. 결과는 `max_project_bytes`를 주지 않으면 원본의
바이트 한도를 유지합니다. 버전 2는 기록마다 겉을 한 겹 더하므로 한도에 꽉 찬 프로젝트는 몇 바이트가
더 필요할 수 있습니다.

손실 없음이란 버전 1 프로젝트의 모든 필드를 다시 읽어낼 수 있다는 뜻입니다. 시험은 변환된
프로젝트만으로 버전 1 JSON을 다시 만들어 원래 바이트와 체크섬을 얻고, 각 설계의 request ID가
그대로임을 확인합니다. 요청이 같은 설계들은 이제 결과를 공유합니다.

암묵적 변환은 없습니다. `SavedGraphProject.loads`는 버전 1 본문을 `sipi.project/1 is read by
SavedProject; convert it explicitly with upgrade_project`로 거절하고, `SavedProject`는 버전 2
본문을 전처럼 거절합니다. 버전 1의 쓰기·읽기는 바뀌지 않았으며, 시험이 버전 1 프로젝트의
바이트를 고정합니다.

## 크기와 비용

Linux(Python 3.13)에서 행마다 새 프로세스로, 값싼 lumped network 문서를 노드 네 개씩 묶어
측정했습니다. *정의*: lumped network → network-assembly/2(두 번 펼침) → network-transforms/3 →
circuit/2, 회로만 실행. *결과*: lumped network → network-assembly/5 → network-transforms/5 →
circuit/4, 각자 앞의 결과를 소비, 모든 노드 실행. 설계 1이 전부 실행하고, 나머지 일곱은 lumped
network 하나씩을 덮어써 그로 인해 stale이 된 것(한 개 또는 네 개)만 실행합니다.

| 프로젝트 | 노드 × 설계 | 기록 | 파일, MB | 읽기, s | 첫 상태: 첫 설계 / 전체, s | 상태(모든 설계), ms | 계획(모든 설계), ms | 편집(덮어쓰기), s | 기록 추가, s | 최대, MB |
|---|---|---|---|---|---|---|---|---|---|---|
| 정의 | 64 × 8 | 23 | 0.19 | 0.16 | 0.02 / 0.05 | 0.3 | 0.2 | 0.02 | 0.01 | 5 |
| 정의 | 256 × 8 | 71 | 0.60 | 0.50 | 0.09 / 0.25 | 0.9 | 0.6 | 0.09 | 0.05 | 19 |
| 결과 | 64 × 8 | 92 | 0.47 | 0.15 | 0.06 / 0.18 | 0.5 | 0.5 | 0.04 | 0.04 | 11 |
| 결과 | 256 × 8 | 284 | 1.46 | 0.51 | 0.33 / 0.80 | 2.1 | 1.5 | 0.14 | 0.11 | 42 |
| 결과 | 256 × 1 | 256 | 1.32 | 0.31 | 0.33 / 0.33 | 0.3 | 0.3 | 0.18 | 0.12 | 13 |

읽기는 모든 기록을 검증하고 모든 설계의 모든 노드를 정규화합니다. 설계의 첫 상태는 그 그래프에서
풀을 묶습니다. 설계들이 정규화 문서, 요청, 내보낸 결과를 함께 쓰므로 설계 일곱 개가 더해도 첫
설계 상태 시간의 한두 배가 늘 뿐 일곱 배가 되지 않습니다. 편집마다 스냅숏 전체를 다시 검증하되
앞선 스냅숏의 작업을 보관하므로, 결과 프로젝트의 256노드를 하나씩 실행해 추가하는 데 16 s가
걸립니다(노드당 평균 0.06 s, 끝에서는 0.11 s).

기록은 입력을 되풀이해 담습니다: 원문, 요청과 실행 출력에 든 정규 입력, 그리고 결과. 4포트
2000주파수 Touchstone 네트워크 1.41 MB가 노드일 때, 그 노드나 그 결과를 소비하는 노드의 기록
하나는 7.1 MB입니다(본문 1.42, 두 입력 각 1.41, 결과 2.8–2.9). 그 노드, 소비자 하나, 소비자를
덮어쓴 두 번째 설계로 된 프로젝트는 그런 기록 셋으로 22.8 MB가 되어 기본 16 MiB를 넘으므로 더
큰 `max_project_bytes`가 필요합니다. 첫 구현에서 읽기 3.0 s, 두 설계의 첫 상태 1.7 s, 이후 상태
0.1 ms, 편집 1.7 s, 본문 해시 21 ms, 추적된 최대 메모리 156 MB였습니다. 두 번째 설계는 상류 실행을
다시 쓰고 소비자만 실행합니다(두 노드 6.0 s에 비해 3.3 s).

2026-12-09의 메모리 변경 이후 64 MiB보다 큰 프로젝트를 읽습니다. 기록 본문은 그 기록 안에 한 번만
두고, 프로젝트 본문은 기록 본문들을 이어 만듭니다. Linux(Python 3.13, CPU 4개)에서 4포트 2000점
Touchstone 회로망 노드와, R − 1개 설계가 각각 덮어쓰는 그것의 소비 회로로 기록 R개를 만들어
쟀습니다. 매번 새 프로세스에서 프로젝트를 읽고 모든 설계의 상태를 물었고, 세 번의 중앙값입니다.
최대 RSS에는 SIPI를 불러오는 116 MB가 들어 있습니다. 이전 코드는 main `70b4e85`입니다.

| 기록 | project/2, MB | 저장 방식 | 이전: 읽기 + 상태, s | 이전: 최대 RSS, MB | 지금: 읽기 + 상태, s | 지금: 최대 RSS, MB |
|---|---|---|---|---|---|---|
| 3 | 22.5 | 파일 하나 | 4.4 + 2.6 | 299 | 2.8 + 1.6 | 215 |
| 3 | 22.5 | 묶음 | 4.7 + 2.0 | 324 | 2.5 + 1.7 | 213 |
| 9 | 65.2 | 파일 하나 | 12.8 + 11.1 | 665 | 7.8 + 6.4 | 362 |
| 9 | 65.2 | 묶음 | 13.7 + 10.6 | 717 | 8.2 + 6.7 | 407 |
| 20 | 143.7 | 파일 하나 | 거절(64 MiB 초과) | — | 17.7 + 16.2 | 616 |
| 20 | 143.7 | 묶음 | 거절 | — | 17.8 + 15.2 | 716 |
| 40 | 286.2 | 파일 하나 | 거절 | — | 35.8 + 31.4 | 1075 |
| 40 | 286.2 | 묶음 | 거절 | — | 41.9 + 31.8 | 1306 |

불러오기 위의 메모리는 프로젝트 본문의 약 3.4배(파일 하나)~4.2배(묶음)로, 이전의 8.2~10.4배보다
작습니다. 모든 설계의 첫 상태는 이제 기록 수에 비례해 늘어납니다(설계마다 자기 요청으로 실행된
기록만 엽니다). 이 프로젝트들의 묶음은 디스크에서 10.0, 27.9, 60.8, 120.4 MB(색인 0.7, 2.8, 6.6,
13.6 MB)이고, 40기록 묶음 저장은 11초입니다.

## 남은 한계

- 워크벤치는 아직 없습니다. [프로젝트 묶음](project_bundle.md)(3단계)이 프로젝트를 원자적·협력적
  쓰기로 디렉터리에 저장하고 읽으며, [`sipi project`](project_cli.md)가 명령줄에서 편집·계획·실행합니다.
  백업과 복구는 여전히 응용 프로그램의 일입니다.
- 큰 측정 네트워크는 기록 안에 여러 번 저장됩니다(위). [프로젝트 묶음](project_bundle.md)은 디스크에
  그런 값을 한 번만 담습니다. 메모리에는 프로젝트 본문 하나와 기록마다 본문 하나를 둡니다. 편집은
  저장된 기록을 다시 읽지 않고 넘깁니다(그런 기록 40개에서 약 1초, [편집](#편집) 참조).
- 덮어쓰기는 기존 노드를 바꿉니다. 설계가 노드를 더하거나 뺄 수는 없습니다.
- 상류가 바뀐 뒤 도착한 소비자 기록은 이력으로만 남습니다.
- 동시 편집·병합은 없습니다. 체크섬은 변경을 찾을 뿐 작성자를 증명하지 않으며, artifact 정체는
  호스트 선언으로 남습니다.

## 시험

`tests/sipi/test_graph_project.py`(31개)가 확인하는 것: 저장 후 다시 열면 같은 바이트; 바뀐
내용, 틀린 체크섬, 모르는 키와 중복 키, 유한하지 않은 수, 모든 한도의 거절; 덮어쓰기가 있는
설계의 정의 해시와 request ID가 같은 내용을 직접 쓴 그래프와 같음, 그리고 저장 프로젝트를 거친
실제 사슬 세 개의 0단계 고정 값; 한 설계에서 계산한 상류 결과가 그것을 바꾸지 않은 설계에서
`current`, 바꾼 설계에서 `stale`(다시 연 뒤에도); 위조된 노드 ID와 `consumed` 행이 결과를
current로 만들지 못하고 이력은 남음; 명시적 선택과 그것이 하류로 넘기는 것; 편집·되돌리기·이력; 실패·미완료 실행이 이력에 `stale`(`run-not-complete`)로
남고 다시 계획됨(다시 연 뒤와 선택했을 때도), 그 앞뒤의 완료된 실행은 current; 무작위 편집 열이 프로젝트 전체에 한 편집과 같은 바이트·거절을 줌; 상류에 현재 결과가 없는 소비 노드의 공개 `ValueError`;
request ID가 그대로인 버전 1의 손실 없는 변환; 암묵적 변환이 없음; 고정된 버전 1 바이트. lumped
network만 실행합니다.

```sh
python -m pytest -q tests/sipi/test_graph_project.py tests/sipi/test_project_graph.py tests/sipi/test_project.py
```
