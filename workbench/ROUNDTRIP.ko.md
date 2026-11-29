# 웹 앱과 명령줄 사이의 파일 왕복

[English](ROUNDTRIP.md)

웹 앱은 엔진 파일 형식만 쓰므로, 웹 파일은 설치 패키지·Windows 앱·`sipi`에서 열리고 그 반대도
된다. 아래 검사가 이를 지킨다.

| 검사 | 필요 | 시간 | 확인 내용 |
|---|---|---|---|
| `python -m pytest -q workbench/tests/test_roundtrip.py` | SIPI import | 약 2 s | 웹 파일 각각(안내 쌍 v1/v2, 카탈로그 설계, 선폭 찾기, 연구, 모델 선로, 케스케이드, 프로젝트)을 `sipi validate`가 받아들임; 어댑터 파일은 이미 정규형 바이트; 어댑터가 CLI 출력을 그대로 다시 엶; Touchstone 케스케이드의 CLI 영수증이 일치하게 열리고 네트워크 보기와 같음 |
| `python -m pytest -q workbench/tests/test_roundtrip_run.py -m "not slow"` | 전계 풀이 | 약 5 s | v1/v2 단면과 모델 선로의 `sipi run` 결과가 어댑터 결과와 같음(상대 1e-6, S는 1e-7 이내)과 일치하는 영수증 |
| `… test_roundtrip_run.py -m slow` | 전계 풀이 | 약 2분 | 저장한 선폭 찾기의 `sipi run`이 어댑터와 같은 선폭·임피던스를 찾음 |
| `node workbench/tests/roundtrip-browser.mjs STAGED_DIR` | 스테이징, Chrome | 약 1분 | 브라우저 엔진이 저장한 파일이 `sipi validate` 출력과 바이트 단위로 같음(모델 선로는 브라우저 엔진 자신의 정규형과 같음) |
| `… roundtrip-browser.mjs STAGED_DIR --run` | 위와 같음, 전계 풀이 | 약 1분 추가 | `sipi run` 결과가 브라우저 계산과 네이티브/Worker 일치 기준 안에서 같음 |

`sipi.project/1`은 `sipi validate` 입력이 아니므로 프로젝트 검사는 다시 열기와 각 설계 입력의
검증으로 한다. 영수증은 요청을 식별할 뿐 실행한 엔진 빌드는 기록하지 않으므로, 웹은 연 영수증
옆에 자기 엔진을 보여 줄 뿐 일치한다고 주장하지 않는다. 엔진 정보는 앱의 결과 옆(엔진 칩)과
내보낸 계산 기록에 나타난다.

CLI가 `python -m sipi`가 아니면(예: 설치된 `sipi` 명령) `SIPI_CLI`를 지정한다.
