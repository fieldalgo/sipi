# 웹 앱과 명령줄 사이의 파일 왕복

[English](ROUNDTRIP.md)

웹 앱은 엔진 파일 형식만 쓰므로, 웹 파일은 설치 패키지·Windows 앱·`sipi`에서 열리고 그 반대도
된다. 아래 검사가 이를 지킨다.

| 검사 | 필요 | 시간 | 확인 내용 |
|---|---|---|---|
| `python -m pytest -q workbench/tests/test_roundtrip.py` | SIPI를 import할 수 있음 | 약 2 s | 웹 파일 각각(안내 쌍 v1/v2, 카탈로그 설계, 선폭 찾기, 연구, 모델 선로, 케스케이드, 프로젝트)을 `sipi validate`가 받아들임; 어댑터 파일은 이미 정규형 바이트; 어댑터가 CLI 출력을 그대로 다시 엶; Touchstone 케스케이드의 CLI 영수증이 일치하게 열리고 네트워크 보기와 같음 |
| `python -m pytest -q workbench/tests/test_roundtrip_run.py -m "not slow"` | 전계 풀이 | 약 30 s | v1/v2 단면, 모델 선로, 종류마다(constant, wideband, Debye, 표, 주축) 저장한 층 재료를 쓴 모델 선로의 `sipi run`이 어댑터와 같은 결과(상대 1e-6, S는 1e-7 이내)와 일치하는 영수증을 냄 |
| `… test_roundtrip_run.py -m slow` | 전계 풀이 | 약 2분 | 저장한 선폭 찾기의 `sipi run`이 어댑터와 같은 선폭·임피던스를 찾음 |
| `node workbench/tests/roundtrip-browser.mjs STAGED_DIR` | 스테이징한 작업 공간, Chrome | 약 1분 | 브라우저 엔진이 저장한 파일이 `sipi validate` 출력과 바이트 단위로 같음(모델 선로들, 그중 저장한 재료 파일의 Debye 기판을 쓴 선로는 브라우저 엔진 자신의 정규형과 같음); 브라우저에서 저장한 재료 파일이 같은 바이트로 다시 열리고 네이티브 엔진의 정규 텍스트와 같음 |
| `… roundtrip-browser.mjs STAGED_DIR --run` | 위와 같음, 전계 풀이 | 약 1분 추가 | 재료 선로를 포함해 `sipi run` 결과가 브라우저 계산과 네이티브/Worker 일치 기준 안에서 같음 |
| `node workbench/tests/irdrop-browser.mjs STAGED_DIR` | 스테이징한 작업 공간, Chrome, 전계 풀이 | 약 1분 | 브라우저에서 저장·계산한 DC 전압 강하(`sipi.ir-drop/1`): 파일이 `sipi validate` 출력과 같고, 내보낸 영수증이 그 파일의 `sipi run`과 아래 영수증 비교로 일치([전원 공급](POWER.ko.md#dc-전압-강하)) |
| `node workbench/tests/irdrop-stack-browser.mjs STAGED_DIR` | 스테이징한 작업 공간, Chrome, 전계 풀이 | 약 30 s | 비아로 이은 세 층의 DC 전압 강하(`sipi.ir-drop/2`)를 브라우저에서 열고 계산: 내보낸 영수증이 그 파일의 `sipi run`과 아래 영수증 비교로 일치([전원 공급](POWER.ko.md#dc-전압-강하)) |
| `node workbench/tests/decap-browser.mjs STAGED_DIR` | 스테이징한 작업 공간, Chrome, CLI | 약 10 s | 브라우저에서 저장·실행한 디커플링 커패시터 선택(`sipi.decap-selection/1`): 파일이 `sipi validate` 출력과 같고, 내보낸 영수증이 그 파일의 `sipi run`과 아래 영수증 비교로 일치하며, 상태와 고른 개수가 같음([전원 공급](POWER.ko.md#디커플링-커패시터-선택)) |
| `node workbench/tests/com-browser.mjs STAGED_DIR` | 스테이징한 작업 공간, Chrome, CLI | 약 2.5분 | 브라우저에서 세 채널로 저장·실행한 COM 추정(`sipi.com-estimate/1`): 파일마다 `sipi validate` 출력과 같고, 내보낸 영수증마다 그 파일의 `sipi run`과 아래 영수증 비교로 일치하며, CTLE 이득·송신 FFE·설정 수가 같음([COM 추정](COM.ko.md)). 연 문서를 다시 저장하면 값은 모두 같지만 0의 부호(−0.0이 0.0으로)와 RLGC 네트워크 안의 0.0과 0의 구분은 남지 않아 바이트가 다를 수 있음 |
| `node workbench/tests/plane-pair-browser.mjs STAGED_DIR` | 스테이징한 작업 공간, Chrome, 전계 풀이 | 1분 미만 | 브라우저에서 계산한 `sipi.pdn/1` 문서의 맨 평면 네트워크: 그 Touchstone 파일이 같은 저장 파일의 네이티브 어댑터와 상대 1e-9 또는 절대 1e-12 안에서 일치하고, 내보낸 영수증이 아래 영수증 비교로 `sipi run`과 일치([전원 공급](POWER.ko.md#맨-평면-네트워크)) |
| `python -m pytest -q workbench/tests/test_ibis_table_adapter.py` | SIPI를 import할 수 있음 | 약 2 s | 웹의 `sipi table`: 적층 가져오기·내보내기·결과 표·IPC-2581 초안이 CLI와 바이트 단위로 같고, 가져오기 → 내보내기 → 가져오기가 문서를 유지함; IBIS 패키지 초안이 `sipi validate` 출력과 같음 |
| `node workbench/tests/table-browser.mjs STAGED_DIR` | 스테이징한 작업 공간, Chrome, `SIPI_PYTHON` | 약 30 s | 같은 것을 브라우저 엔진의 저장 분석 페이지로: 페이지가 저장하는 표와 초안 파일이 모두 CLI 바이트와 같음 |
| `python -m pytest -q workbench/tests/test_compare_receipts.py` | Python | 1 s 미만 | 아래 영수증 비교가 마지막 자리 차이는 받아들이고 실제 차이는 보고함 |
| `python workbench/packaging/compare_receipts.py BROWSER.json CLI.json` | 브라우저에서 내보낸 영수증과 같은 저장 파일의 `sipi run` 영수증 | 몇 초 | 선택 실엔진 검사: `request`가 바이트 단위로 같고 모든 수치가 상대 1e-9 또는 절대 1e-12 안에서 일치 |

`sipi.project/1`은 `sipi validate` 입력이 아니므로 프로젝트 검사는 다시 열기와 각 설계 입력의
검증으로 한다. 영수증은 요청을 식별할 뿐 실행한 엔진 빌드는 기록하지 않으므로, 웹은 연 영수증
옆에 자기 엔진을 보여 줄 뿐 일치한다고 주장하지 않는다. 엔진 정보는 앱의 결과 옆(엔진 칩)과
내보낸 계산 기록에 나타난다.

CLI가 `python -m sipi`가 아니면(예: 설치된 `sipi` 명령) `SIPI_CLI`를 지정한다.

영수증과 플랫폼: 브라우저에서 내보낸 영수증의 `request`는 같은 파일로 `sipi run`이 만드는 것과
바이트 단위로 같다. 같은 플랫폼에서는 결과도 바이트 단위로 같다. 브라우저 엔진(WebAssembly)과
네이티브 `sipi run` 사이에서는 수치 라이브러리 때문에 마지막 자리가 다르다. 41주파수 모델 선로를 거친 아이에서
수치 10,891개 중 2,268개가 상대 최대 1.4e-11, 절대 최대 6.1e-15만큼 달랐으므로, 두 파일은 바이트 단위로
같지 않다. 영수증을 다시 열 때는 요청 식별자와 입력만 자기 자신과 대조하고 결과를 다시 계산하지 않으므로,
이런 영수증은 어느 쪽에서 열어도 일치로 열린다.
