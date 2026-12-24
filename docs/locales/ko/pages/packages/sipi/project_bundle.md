# 첨부를 나눠 담는 프로젝트 묶음(실험, 3단계)

[English](../../../../../packages/sipi/project_bundle.md) · [노드와 설계로 된 프로젝트](graph_project.md) · [프로젝트 명령](project_cli.md) · [로컬 파일](project_io.md) · [실행 결과 기록](execution_record.md)

[노드와 설계로 된 프로젝트](graph_project.md)는 큰 측정 회로망을 그것을 쓴 모든 기록에
되풀이해 담습니다. 원문, 요청과 실행의 정규 입력, 결과에 한 번씩 들어갑니다.
`sipi.project_bundle`은 이런 프로젝트를 디렉터리로 저장하면서 큰 값을 SHA-256 이름의 파일에
한 번만 담고, 읽을 때는 정확히 같은 `sipi.project/2` 스냅숏으로 되돌립니다.

`sipi` 패키지에서 내보내지 않으며 바뀔 수 있습니다. `sipi.project/2`, `SavedGraphProject`,
`sipi.project/1`, `sipi.project_io`는 그대로이고, 아무것도 암묵적으로 변환하지 않습니다.

```python
import hashlib, json
from pathlib import Path
import numpy as np
from sipi import LumpedNetworkDocument
from sipi.execution_record import SavedExecutionRecord
from sipi.graph_project import SavedGraphProject
from sipi.project_bundle import read_bundle, save_bundle

# Synthetic example metadata; the application must check actual build artifacts.
engine = [dict(component='sipi', version='example-only', kind='wheel',
               sha256=hashlib.sha256(b'demonstration artifact').hexdigest())]
channel = LumpedNetworkDocument(list(np.linspace(0, 1e10, 3000)), resistance=10,
                                inductance=2e-9).dumps()
load = json.dumps({
    'schema': 'sipi.circuit/4',
    'network': {'$ref': {'node': 'channel', 'mode': 'result'}},
    'excitation': {'kind': 'sources', 'voltages': {'near': 1}},
    'terminations': {'far': 50}})
project = SavedGraphProject(
    [dict(node_id='channel', label='Channel', source_text=channel),
     dict(node_id='load', label='Load', source_text=load,
          controls=dict(max_input_bytes=2 * 1024 * 1024))],
    project_id='demo:board', design_id='a', title='Bundle', label='Baseline')
for node_id in project.plan('a', ['load'], artifacts=engine):
    request = project.prepare('a', node_id, artifacts=engine)
    record = SavedExecutionRecord(request, request.run(), run_id=f'a:{node_id}',
                                  artifacts=engine)
    project = project.attach_record('a', node_id, record)

receipt = save_bundle('board', project)           # creates board/ (create only)
loaded = read_bundle('board')
assert loaded.project.dumps() == project.dumps()  # the same sipi.project/2 bytes
size = sum(p.stat().st_size for p in Path('board').rglob('*') if p.is_file())
assert size < len(project.dumps().encode('utf-8'))

edited = loaded.project.select_record('a', 'channel', 'a:channel')
save_bundle('board', edited, expected_sha256=loaded.index_sha256)  # replace
```

## 구성

```text
board/
  project.json                 sipi.project-bundle/1 색인
  attachments/<sha256>         정규 JSON 문자열 또는 배열 하나씩
```

`project.json`에는 정확히 `schema`(`sipi.project-bundle/1`), `project_sha256`과
`project_bytes`(정규 `sipi.project/2` 텍스트의 SHA-256과 길이), `attachments`(각각 `sha256`과
`bytes`, 해시 순), `project`가 있습니다. `project`는 `sipi.project/2` 내용에서 모든 문자열과 어느 깊이에도 객체가 없는
모든 배열 가운데 정규 JSON이 65536 UTF-8 바이트 이상인 것을 다음으로 바꾼 것입니다.

```json
{"$attachment": {"sha256": "<64 hex>", "bytes": 1386866}}
```

객체가 든 배열(노드, 설계, 기록)은 통째로 담지 않고 그 안을 찾습니다. 첨부 파일에는 바뀐 값의
정규 JSON(정렬 키, 압축 구분자, 이스케이프하지 않은 UTF-8)이 들어가므로 파일 이름이 그 바이트의
SHA-256이고, 같은 값은 파일 하나를 함께 씁니다. 경로는 저장하지 않습니다. 이름이 해시라서
디렉터리 밖을 가리킬 수 없습니다. 문턱은 쓰는 쪽 선택이 아니라 버전 1의 일부라서 색인은
프로젝트만으로 정해지고(`bundle_index(project)`가 I/O 없이 돌려줌), 같은 프로젝트를 두 번
저장하면 같은 바이트가 됩니다. 어디든 `$attachment`라는 객체 키가 있는 프로젝트(예: 그런 이름의
포트)는 묶음으로 저장할 수 없어 거절합니다.

## 읽을 때 모두 검사

`read_bundle(path, max_index_bytes=64 MiB, max_project_bytes=512 MiB)`는

1. `project.json`(심볼릭 링크가 아닌 일반 파일)을 `max_index_bytes` 안에서 읽고, 알 수 없는
   키·중복 키·비유한 수를 거절합니다.
2. `attachments` 목록이 참조 집합과 정확히 같은지, `project_bytes`와 첨부 합이
   `max_project_bytes` 안인지 확인합니다.
3. 첨부마다(기록된 크기의 일반 파일) SHA-256과, 정규 JSON 문자열이나 배열 하나인지 확인합니다.
4. 프로젝트를 다시 만들어 `SavedGraphProject`로 전부 검증하고(자기 `content_sha256` 포함)
   `project_sha256`과 `project_bytes`를 확인합니다.
5. 그 프로젝트에 대해 `save_bundle`이 쓰는 색인과 정확히 같지 않은 색인(공백 추가, 다르게
   넣거나 뺀 값)을 거절합니다.

결과에는 `project`, `index_sha256`(색인 원본 바이트의 해시), `attachments`가 있습니다. 없거나,
손상되거나, 잘리거나, 심볼릭 링크인 첨부는 해시를 밝혀 `BundleAttachmentError`(`ValueError`)를
냅니다. 아무것도 고치지 않습니다. 모든 저장 기록과 마찬가지로 해시는 변경을 찾을 뿐 작성자를
증명하지 않습니다.

**한도.** `max_index_bytes`는 `project.json`을 제한합니다(기본이자 최대 64 MiB. 문턱보다 작은
값은 모두 색인에 남으므로 4포트 측정 기록 40개의 색인은 13.6 MB입니다). `max_project_bytes`는 다시
만든 `sipi.project/2` 텍스트와 첨부 합을 제한합니다(기본 512 MiB, 최대 1 GiB로 `SavedGraphProject`의
최대). 첨부는 몇 번이든 참조될 수 있으므로, 작은 묶음이 메모리에서 끝없이 커지는 것을 이 한도가
막습니다. 묶음은 파일을 작게 만들 뿐 메모리 안의 프로젝트는 작게 만들지 않습니다. 큰 프로젝트의
메모리는 [크기와 비용](graph_project.md#크기와-비용)을 보십시오.

## 저장

`save_bundle(path, project, expected_sha256=None)`은 [`save_project`](project_io.md)를 따릅니다.

- `None`은 생성입니다. 디렉터리가 없으면 만들고(부모는 있어야 함), 있는 `project.json`은 절대
  덮어쓰지 않습니다(`FileExistsError`).
- 교체에는 호출자가 읽은 `index_sha256`이 필요합니다(아니면 `ProjectConflictError`).
- 디렉터리 안의 협력 잠금 `.sipi-project-bundle.lock`이 이를 쓰는 저장끼리 순서를 정합니다.
  잠금이 있거나 Windows에서 삭제 대기 중이면 `ProjectBusyError`이고, 자동으로 지우지 않습니다.
  잠금 만들기와 지우기는 [프로젝트 파일](project_io.md#파일-공개와-충돌-경계)의 Windows 재시도
  한도(최대 8번, 기다림 1.38초)를 따릅니다.
- 첨부를 먼저 씁니다. 각각 임시 파일에 쓰고 fsync한 뒤 배타적 하드 링크로 게시합니다. 이미 있는
  첨부는 SHA-256을 확인한 뒤 다시 쓰고, 손상된 것은 거절하며 그대로 둡니다. 색인은 마지막에
  게시하고(생성은 하드 링크, 교체는 replace) POSIX에서는 디렉터리를 동기화합니다. 그래서
  읽는 쪽은 옛 색인이나 새 색인을 보고, 어느 쪽이든 그 첨부가 모두 있습니다.
- I/O 실패는 `save_project`처럼 `published`가 있는 `ProjectSaveError`입니다.

영수증에는 `index_sha256`, `attachments_written`, `attachments_reused`, `directory_synced`가
있습니다. 저장은 지우지 않으므로 이전 판의 첨부가 남습니다.
`remove_unreferenced(path, expected_sha256=...)`는 잠금 아래에서, 호출자가 읽은 색인일 때만,
색인이 참조하지 않는 해시 이름의 첨부 파일을 지우고 그 이름을 돌려줍니다. 다른 파일은 그대로
둡니다.

파일 시스템 동작은 Linux에서만 확인했습니다. Windows·macOS, 네트워크 파일 시스템, 전원 차단
내구성은 검증하지 않았습니다.

## 크기와 비용

4포트 2000점 Touchstone 회로망(1.39 MB)을 담은 `sipi.network-transforms/5` 노드, 그 결과를
소비하는 `sipi.circuit/4` 노드, 소비 노드를 덮어쓰는 두 번째 설계로 기록이 모두 세 개입니다.
Linux(Python 3.13, CPU 4개)에서 읽기마다 새 프로세스로 쟀습니다. 시간은 세 번의 중앙값이고,
최대 추적 메모리는 `tracemalloc`을 켠 별도 한 번입니다.

| 저장 방식 | 파일, MB | 색인, MB | 첨부 | 읽기, s | 최대 추적, MB |
|---|---|---|---|---|---|
| `sipi.project/2` 파일 하나 | 22.47 | — | — | 2.94 | 173 |
| 묶음 | 10.04 | 0.73 | 21 | 3.25 | 202 |

같은 Touchstone 텍스트를 여섯 번 대신 한 번, S 파라미터 배열을 네 번 대신 한 번 담습니다. 묶음은
어떤 기본 한도도 넘지 않지만, 파일 하나는 16 MiB보다 큰 `max_project_bytes`가 필요합니다. 묶음
저장은 0.7초였습니다. 이 행들은 첫 구현으로 잰 것입니다. 64 MiB보다 큰 프로젝트와 그 메모리는
[크기와 비용](graph_project.md#크기와-비용)에 있습니다(이런 기록 20개와 40개: 디스크 60.8 MB와
120.4 MB).

## 시험

`tests/sipi/test_project_bundle.py`(시험 22개)가 확인하는 것: 저장 후 읽기에서 같은 프로젝트
바이트·체크섬·request ID, 결정적 색인, 반복 값을 한 번만 담는지, 색인 한도보다 큰 프로젝트를 기본
한도로 읽는지, 손상·잘림·누락·심볼릭 링크·비정규 첨부(문자열과 배열)와 모든 색인 편집(해시, 크기, 목록, 키,
스키마, 프로젝트 내용, 다시 넣은 값, 공백, 중복 키, 잘못되거나 경로처럼 생긴 참조), 프로젝트의
`$attachment` 키 거절, 다시 만든 크기의 한도와 한도 값 자체, 생성·교체·충돌·잠금·첨부 재사용, 손상된 기존 첨부를 덮지 않음, 요청할
때만 참조 없는 첨부 삭제. 계산은 집중 소자 회로망만 실행합니다.

```sh
python -m pytest -q tests/sipi/test_project_bundle.py tests/sipi/test_graph_project.py tests/sipi/test_project_io.py
```
