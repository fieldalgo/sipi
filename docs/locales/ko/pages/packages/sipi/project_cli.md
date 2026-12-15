# 프로젝트 명령(실험, 3단계)

[English](../../../../../packages/sipi/project_cli.md) · [저장 입력 명령](cli.md) · [프로젝트 묶음](project_bundle.md) · [노드와 설계로 된 프로젝트](graph_project.md)

`sipi project`는 [프로젝트 묶음](project_bundle.md)으로 저장한
[노드와 설계로 된 프로젝트](graph_project.md)를 편집하고, 계획하고, 실행합니다. 명령마다 묶음을
읽고, 편집 하나를 하고, 읽은 색인의 해시를 붙여 저장합니다. 그래서 그 사이에 다른 명령이 바꾼
것은 덮어쓰지 않고 거절합니다. 명령과 출력은 바뀔 수 있습니다.

```sh
sipi project init board channel.json --project-id demo:board --title "Board" --node channel
sipi project node add board load load.json
sipi project plan board load                  # channel, then load
sipi project run board load --select          # runs both, saves after each
sipi project design add board b --label "75 ohm"
sipi project design override board b load load75.json
sipi project status board --design b          # channel current (reused), load stale
sipi project run board load --design b        # runs only load
sipi project show board --json
```

## 명령

| 명령 | 하는 일 |
|---|---|
| `init BUNDLE SOURCE --project-id ID --title T [--node main] [--node-label L] [--design-id baseline] [--design-label L]` | 노드 하나와 설계 하나로 묶음을 만듭니다(새 묶음만). |
| `upgrade OLD NEW [--node-id main] [--node-label L]` | `sipi.project/1` 파일을 새 묶음으로 변환합니다. 파일은 바뀌지 않습니다. |
| `node add BUNDLE NODE SOURCE [--label L]`, `node set BUNDLE NODE SOURCE [--label L]`, `node rm BUNDLE NODE` | 공유 노드를 더하거나, 바꾸거나, 지웁니다. |
| `design add BUNDLE DESIGN [--label L] [--copy-from DESIGN]` | 설계를 더합니다. 다른 설계의 덮어쓰기를 복사할 수 있습니다. |
| `design override BUNDLE DESIGN NODE SOURCE`, `design clear BUNDLE DESIGN NODE`, `design rm BUNDLE DESIGN` | 설계에 노드의 자기 정의를 주거나, 공유 정의로 되돌리거나, 설계를 지웁니다. |
| `select BUNDLE DESIGN NODE RUN_ID`, `select BUNDLE DESIGN NODE --clear` | 설계에서 노드의 기록을 선택하거나 선택을 지웁니다. |
| `status BUNDLE [--design D]` | 모든 노드의 상태, 이유, 실행 ID. |
| `plan BUNDLE TARGET... [--design D]` | 실행할 노드, 상류부터. |
| `run BUNDLE TARGET... [--design D] [--select]` | 계획을 실행하고 기록마다 붙여 저장합니다. |
| `show BUNDLE [--design D] [--node NODE \| --run RUN_ID]` | 요약, 설계가 보는 노드 텍스트, 저장된 기록. |
| `gc BUNDLE` | 묶음이 더는 참조하지 않는 첨부를 지웁니다. |

`SOURCE`는 저장 문서입니다(경로, 또는 표준 입력이면 `-`). 쓴 그대로 보관합니다.
`--max-input-bytes`, `--max-evaluations`, `--diagnostic characteristic|modes`는 노드의 요청 제어를
정합니다(기본값은 [`sipi run`](cli.md)과 같음). `node set`과 `design override`는 주지 않으면 지금
제어를 유지합니다. `--design`의 기본은 첫 설계입니다. 모든 명령이 `--json`을 받습니다.

## 엔진 artifacts

`status`, `plan`, `run`에는 결과가 묶이는 엔진 artifacts가 필요합니다. 기본은 설치된 `sipi`,
`galerkin`, `meshine` 배포입니다. 각각 `kind: runtime`, 배포 버전, 설치된 모든 파일의 해시를 적은
`RECORD` 파일의 SHA-256으로 된 항목 하나입니다. 배포가 설치되지 않은 소스 체크아웃은
`pass --artifacts FILE`이라는 오류와 함께 거절합니다. `--artifacts FILE`은 대신 JSON 항목 목록이나
`sipi.artifact-declaration/1` 객체 전체를 읽습니다. 모든 artifact 선언처럼 호스트가 선언한
것입니다. 설치된 것을 식별할 뿐 실행된 것을 증명하지 않습니다. 다른 artifacts로 실행한 결과는
이유 `engine-changed`로 `stale`입니다.

## 실행

`run`은 대상의 계획을 받아 노드마다 요청을 준비하고, 실행하고, 기록을 붙이고(`--select`면
선택도) 묶음을 저장합니다. 그래서 뒤 노드가 실패하거나 명령이 중단되어도 끝난 노드는 저장되어
있습니다. 실행 ID는 `<design>:<node>:<UTC 시각>-<16진 8자>`이고(예:
`b:load:20261208T134111Z-a520cfa4`), 128자를 넘으면 `<UTC 시각>-<16진 16자>`입니다.

실패하거나 완료되지 않은 실행은 종료 코드 1로 실행을 멈추고 오류와 함께 보고합니다. 그 기록은
이력으로 저장하지만(선택하지 않음) 현재 결과가 아니므로, `status`는 노드를 이유
`run-not-complete`의 `stale`로 보이고 다음 `run`이 다시 실행합니다. 예외는 영수증이 없으므로 아무것도
저장하지 않습니다. 진행 줄은 표준 오류로 갑니다.

## 출력과 종료 코드

텍스트 출력은 사람이 읽는 용도입니다. `--json`은 표준 출력에 JSON 객체 하나를 씁니다.

| 명령 | JSON |
|---|---|
| `status` | `{"design", "nodes": [{"node", "label", "state", "reason", "run_id", "definition_sha256", "overridden"}]}` |
| `plan` | `{"design", "plan": [노드 ID]}` |
| `run` | `{"design", "planned": [...], "runs": [{"node", "run_id", "status", "saved", "error"?}]}` |
| `show` | 요약(`project_id`, `title`, `nodes`, `designs`), 정의, 또는 `{"design", "node", "record"}` |
| 편집, `init`, `upgrade` | `{"ok": true, "index_sha256", "message"?}` |
| `gc` | `{"removed": [해시]}` |

| 종료 코드 | 뜻 |
|---|---|
| 0 | 끝남. |
| 1 | 계산이 실패했거나, 완료되지 않았거나, 예외를 냈습니다. 그 실행의 앞 노드는 저장되어 있습니다. |
| 2 | 사용법, 읽기(묶음, 문서, artifacts) 또는 거절된 편집. 아무것도 저장하지 않았습니다. |
| 3 | 저장 실패. 오류가 새 색인이 이미 게시되었을 수 있는지 알려 줍니다. |
| 4 | 이 명령이 읽은 뒤 묶음이 바뀌었거나 저장 잠금이 있습니다. 아무것도 저장하지 않았습니다. |
| 130 | 중단됨. |

오류는 표준 오류에 `sipi: project: ...`로 씁니다. 잠금은 자동으로 지우지 않습니다. 쓰는 명령이
돌고 있지 않을 때만 `.sipi-project-bundle.lock`을 지우세요.

## 시험

`tests/sipi/test_project_cli.py`(시험 11개)는 모든 명령을 `sipi.cli.main`으로 실행합니다. 계획,
실행, 다른 설계의 상류 결과 재사용, 상태 이유(엔진이 바뀐 뒤 포함), JSON·텍스트 출력, 편집,
선택, `gc`, 버전 1 파일 변환, 거절(종료 코드 2, 저장 없음), 잠금과 동시 변경(종료 코드 4), 저장
실패(종료 코드 3), 실패하거나 예외를 낸 계산(종료 코드 1, 실패 기록은 stale 이력으로 남음, 이어서 재시도 성공), 설치 artifact 선언,
실행 ID 규칙, `sipi` 파서를 만들 때 프로젝트 모듈을 가져오지 않는지 확인합니다. 계산은 집중 소자
회로망만 실행합니다.
