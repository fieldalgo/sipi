# 모든 브라우저 드라이버 실행

[English](BROWSER_DRIVERS.md)

`workbench/tests`의 실제 브라우저 드라이버(모든 `*-browser.mjs`와 `browser.mjs`)는 각각 헤드리스
Chrome에서 워크벤치의 한 부분을 확인한다. `workbench/tests/browser-drivers.json`은 각 드라이버를
안내서에 적힌 방식으로 모두 나열한다: 스테이징한 브라우저 앱, 네이티브 앱(`workbench/desktop/main.py`,
`python -m sipi gui`, 또는 빌드한 wheel의 `sipi gui` 명령), 같은 스테이징 앱을 쓰는 Worker 방식, 쌍
변형, 확장·층 표면 사례 묶음, 기록 무결성 검사, 정적 사이트. `workbench/tests/browser-drivers.test.mjs`가
이 목록이 빠짐없는지 지킨다.

`workbench/tests/run-browser-drivers.mjs`는 목록을 드라이버 하나씩 차례로 돌리고 보고서를 쓴다.
저장소 루트에서 실행한다:

```sh
python workbench/packaging/browser.py --engine . --shared <openphysics> \
  --output .validation/sipi-web --allow-engine-ref "$(git rev-parse HEAD)"
python workbench/packaging/static_site.py --staged .validation/sipi-web --output .validation/site
# SIPI_PYTHON: 빌드한 엔진·SIPI wheel이 설치된 Python(validate.yml과 같게);
# SIPI_CONSOLE: 그 설치본의 sipi 명령; CHROME: 브라우저.
CHROME=<chrome> SIPI_PYTHON=<python> SIPI_CONSOLE=<sipi> \
  node workbench/tests/run-browser-drivers.mjs --staged .validation/sipi-web \
  --site .validation/site --out .validation/browser-drivers [--shard I/N] [--only ID,ID]
```

실행기는 사례 파일(`extended_form_cases.py`, `layered_surface_cases.py`)과 무결성 검사용으로
`recording.py`를 바꾼 별도 스테이징 사본을 만들고, 실행마다 새 출력 폴더와 목록의 시간 한도를 주며,
한도가 지나면 프로세스 트리 전체를 멈추고, 실행이 끝날 때마다 보고서(기본 `OUT/report.json`)를 다시
쓴다: 상태(통과·실패·시간 초과), 종료 코드, 걸린 시간, 출력 끝부분, 그리고 운영체제·Node·Chrome
버전·커밋. 실행 전에는 모든 드라이버가 띄우는 것들의 시작 시간을 한 번 기록한다(`environment.startup`:
맨 Python 시작, `http.server`의 bind가 부르는 `socket.getfqdn('127.0.0.1')`, 주소를 출력할 때까지의
`python -m http.server`와 드라이버 자체 `static_server.py`; `environment.chrome_launch_s`). 실행마다 끝난 뒤 기계에 남은 것을 기록한다(`left`: 상태별 TCP 소켓, Chrome·
Python·Node·`sipi` 프로세스 수; 실행 전 한 번 `environment.before_runs`, Windows 동적 TCP 포트 범위는
`environment.dynamic_tcp_ports`). 드라이버가 실패한 네트워크 요청을 처음 적는 순간에도 같은 것을
기록한다(`at_network_failure`, 드라이버가 아직 실행 중일 때). 실행마다 `waits`도 있다. 드라이버의
`until(...)` 기다림마다(`workbench/tests/waits.mjs`, `SIPI_DRIVER_WAITS`로) 시작할 때 한 줄, 끝날 때 한
줄이며, 이름표, 드라이버 시작 뒤 초 단위 시각, 한도, 그리고 끝에는 걸린 시간과 값을 얻고 끝났는지를
적는다(1000줄이 넘으면 처음과 마지막 500줄과 빠진 줄 수; 실행이 멈출 때 아직 기다리던 것은 시작 줄만 있다). 통과하지 않은 실행에는
`failures`도 있다. 드라이버가 출력 폴더에 쓴 `failure.json`(화면 상태, 오류, 서버 기록; 하나에
20000자까지)이다. 원인을 찾기 위한 기록이며 기다림과 한도는 바뀌지 않는다. 통과하지 않은 실행이 있으면 1로 끝나고, 선택이 아무 실행도 가리키지 않으면(목록에 없는 `--only` id,
또는 0 ≤ I < N인 `I/N`이 아닌 `--shard`) 실행 전에 2로 끝난다.
보고만 하며 드라이버·한도·허용치는 바꾸지 않는다.

수동 워크플로 **Browser drivers**(`.github/workflows/browser-drivers.yml`)는 같은 일을
`ubuntu-latest`, `macos-15`, `windows-latest`에서 운영체제마다 여덟 부분으로 나눠 하고 부분마다 보고서
하나(`browser-drivers-<OS>-<part>`)를 올린다. `main`에서 직접 실행할 때만 돌며(Actions → Browser
drivers → Run workflow, 또는 `gh workflow run browser-drivers.yml --ref main`), push나 풀 요청에는
돌지 않고 필수 검사도 아니다. `runner` 입력(기본 `all`, 또는 `ubuntu-latest`, `macos-15`,
`windows-latest`)으로 운영체제 하나만 돌려 실패한 플랫폼에서 고침을 확인할 수 있다. 결과는 실제로 돈
운영체제의 것으로만 기록한다.

## 결과

Linux, 로컬(2026-12-09, `fedf8424`(여덟 부분으로 나누기 전의 접근성 변경)의 개발 스테이징과 빌드한
wheel, openphysics `ee736650`, 헤드리스 Chrome 158.0.8127.88, Linux x86_64 Xeon 2.10 GHz vCPU 4개):
121회 모두 통과, 실패·시간 초과 없음, 차례로 돌린 드라이버 시간 3.85시간. 가장 긴 것은
`browser:worker` 623 s, `cost` 575 s, `browser:native` 433 s, `pair-preview:worker` 380 s,
`catalog-tools` 346 s. 세 번에 나눠 실행했다(첫 실행은 68회 뒤 세션의 2시간 제한에서 멈췄고 나머지는
`--only`로). 워크플로의 여덟 부분은 이 기계에서 각각 18–42분이 걸린다.

첫 워크플로 실행, 2026-12-10, `main` `b83ac4ec`(실행 48501817265, openphysics는 그 커밋의 고정인
`7175a878`, 러너마다 목록 1회, 부분당 14–42분인 여덟 부분):

| 러너(이미지) | Chrome | 통과 | 실패 | 시간 초과 | 드라이버 시간 |
|---|---|---|---|---|---|
| `ubuntu-latest` (ubuntu26 20261129.15.1) | 158.0.8127.88 | 121 | 0 | 0 | 2.82 h |
| `windows-latest` (win25-vs2026 20261129.326.1) | 158.0.8127.89 | 117 | 4 | 0 | 3.41 h |
| `macos-15` (macos15 20261130.0572.1, arm64) | 158.0.8127.89 | 92 | 29 | 0 | 3.92 h |

결과는 각각 그 결과가 나온 러너의 것이다. 실패는 일어난 그대로 기록하며, 아래 원인은 출력이 보여 주는
것이다. 드라이버·한도·허용치는 바꾸지 않았다.

- macOS, 스테이징·사이트 드라이버 12개(`a11y`, `catalog-tools`, `channel`, `cost`, `eye`, `i18n`,
  `network-comparison`, `power`, `roundtrip`, `roundtrip-run`, `static-site`, `tdr`): 30 s에서 `Timed out: server launch`. 이 드라이버들은 `python -m http.server`가
  주소를 출력하기를 30 s 기다린다. 120 s 기다리는 스테이징 드라이버(`catalog`, `project-workspace`,
  `shell`, `worker-protocol`, `web-baseline`)는 통과했고 전체 72–149 s가 걸렸다. 이 러너에서 서버
  시작이 30 s를 넘었으며, 그때는 이유를 확인하지 않았다(두 번째 dispatch: 35 s 역방향 조회).
- macOS, Worker 실행 15개(`browser`, `extended-forms` ×2, `goal-failure`, `material-*-form` 일곱,
  `pair-failure`, `saved-controls` ×2, `study-csv`): Worker 결과가 macOS arm64 설치본이 계산한
  기준과 드라이버의 일치 허용치(상대 1e-9–1e-10)를 넘게 다르다(예: 정전용량 항목 −2.07317e-11 대
  −2.07310e-11, 상대 약 3e-5). 같은 비교가 Linux·Windows 러너에서는 통과한다. 더 조사하지 않았다.
- macOS, `saved:native`와 `saved:worker`: 처음 제시되는 예시가 `rlc`인데 드라이버는
  `constant-target`을 기대한다. 원인(실행 뒤 확인): 드라이버가 닫힌 예시 목록에서 ArrowDown을
  눌렀는데, macOS의 Chrome은 화살표 키에 값을 바꾸지 않고 목록 메뉴를 연다(Blink
  `LayoutThemeMac::PopsMenuByArrowKeys()`; 다른 플랫폼은 false). 예시 순서는 그대로이며, 드라이버가
  이제 macOS에서 그 동작을 기대한다.
- Windows, `record-ui:worker`: 내보낸 기록의 `sipi-browser-runtime` 해시가 드라이버가 읽은 글자로
  계산한 해시(`hashlib.sha256(text.encode())`)와 다르다. 원인(실행 뒤 확인, Windows에서 스테이징이
  쓰듯 `runtime-manifest.json`의 줄 끝이 CRLF인 스테이징으로 Linux에서 재현): 기록은 제공된
  매니페스트를 CRLF까지 그대로 해시하는데, 드라이버는 CRLF를 LF로 바꾸는 `read_text()`로 읽었다.
  기록이 맞았고, 드라이버가 이제 내려받은 바이트를 해시한다.
- Windows, `browser:worker`(`CDP timeout Page.navigate`), `coated-unbacked:native`(저장 때
  `Failed to fetch`), `pair-preview:native`(110행 단언): 각 1회, 다시 돌리지 않았다. Linux에서
  재현되지 않았고 원인은 찾지 못했다. 110행 단언은 이제 화면의 상태 글자를 보고한다.

두 번째 dispatch, 2026-12-11, `main` `6c0e5eee`(openphysics `7175a878`), 러너 하나씩, 시작 시간 기록과
위 두 드라이버 고침 포함:

| 러너(이미지) | 실행 | Chrome | 통과 | 실패 | 시간 초과 | 드라이버 시간 |
|---|---|---|---|---|---|---|
| `macos-15`(macos15 20261207.0585.1, arm64) | 48795813839 | 158.0.8127.108 | 93 | 28 | 0 | 3.63 h |
| `windows-latest`(win25-vs2026 20261207.335.1) | 48795817879 | 158.0.8127.108 | 120 | 1 | 0 | 3.43 h |

- 시작 시간, 여덟 부분 모두: macOS에서 `socket.getfqdn('127.0.0.1')` 35.01–35.05 s, `python -m
  http.server`가 주소를 출력하기까지 35.12–35.22 s(맨 Python 시작 0.02–0.08 s); Windows는 0.01 s와
  0.10–0.17 s. Python `HTTPServer`는 bind하면서 그 역방향 조회로 이름을 정하므로, 이 macOS 러너에서는
  서버를 띄울 때마다 35 s를 기다렸다. 같은 12개 드라이버가 30 s에서 시간 초과됐다. 그 뒤로 드라이버는
  `workbench/tests/static_server.py`(표준 처리기·출력, 조회 없이 bind)로 스테이징을 제공하고, 네이티브
  작업대 서버도 조회 없이 bind한다. 30 s 대기는 그대로다.
- macOS `saved:native`는 통과했고, `saved:worker`는 화살표 키 단계를 지나 뒤의 Worker 일치 비교에서
  실패했다(위 Worker 실행 15개와 같은 차이, 15개 모두 다시 실패).
- Windows: `record-ui:worker`와 첫 dispatch의 1회 실패 3건은 통과했다. `unbacked:native`가 저장 때
  `Failed to fetch`로 1회 실패했다(첫 dispatch의 `coated-unbacked:native`와 같은 증상). 원인은 찾지
  못했다. 이제 드라이버는 실패한 `/api/` 요청을 Chrome의 네트워크 오류와 함께 출력에 적는다.

세 번째 dispatch, 2026-12-11, `main` `a8bcd286`(openphysics `7175a878`), 러너 하나씩, 조회 없는 정적
서버와 네이티브 bind 포함:

| 러너(이미지) | 실행 | Chrome | 통과 | 실패 | 시간 초과 | 드라이버 시간 |
|---|---|---|---|---|---|---|
| `macos-15`(macos15 20261207.0585.1, arm64) | 48836009887 | 158.0.8127.108 | 104 | 17 | 0 | 3.02 h |
| `windows-latest`(win25-vs2026 20261207.335.1) | 48836014067 | 158.0.8127.108 | 116 | 5 | 0 | 3.25 h |

- macOS: `static_server.py`는 여덟 부분 모두 띄운 뒤 0.11–0.22 s에 주소를 출력했다(비교용으로 계속
  재는 `python -m http.server`는 35.14–35.25 s). 서버 시작에서 시간 초과되던 12개 드라이버가 모두 그
  단계를 지났다. 11개는 통과했고, `roundtrip-run`은 이제 네이티브와 브라우저의 정전용량 비교(`C parity`,
  `roundtrip-browser.mjs` 89행)에서 실패한다. 나머지 16개 실패는 Worker 일치 차이다(위 15개와
  `saved:worker`). 전에 통과하던 실행 중 실패한 것은 없다.
- Windows: `unbacked:native`는 통과했다. 두 번째 dispatch에서 통과했던 5개가 실패했다.
  - `project-history:native`, `buried-coplanar:native`, `pair-preview:native-installed`: 화면의
    `/api/job` 조회가 `net::ERR_NO_BUFFER_SPACE`(Windows `WSAENOBUFS`, 소켓 자원 부족)로 실패했고, 화면은
    `Failed to fetch`를 보이거나 내려받기가 오지 않았다. 셋 다 부분 안에서 다른 실행들 뒤 683–1836 s에
    났다. 원인은 찾지 못했다. 이제 실행기가 실행마다 남은 소켓과 프로세스를 기록하므로(위) 다음
    dispatch에서 쌓이는지 볼 수 있다.
  - `material-correlated-form:native`는 검사를 마친 뒤 Chrome 프로필을 지우지 못했다(`EBUSY … lockfile`).
    멈춘 지 400 ms 뒤에도 Chrome이 잠금을 쥐고 있었고, Windows는 열린 파일을 지우지 않는다. 이제
    드라이버는 그 삭제를 다시 시도한다(Node `maxRetries: 5`).
  - `material-goal-form:worker` 71행: 드라이버가 Apply를 누른 뒤 별도 CDP 호출로 양식이 잠겼는지 읽었다.
    화면은 누를 때 잠그고 Worker 확인 두 번이 끝나면 다시 푸는데, 그것이 그 호출보다 먼저 끝날 수 있다.
    이제 누르기와 같은 호출에서 상태를 읽으며, 단언은 같다.

macOS의 Worker 일치(원인은 아래 알려진 플랫폼 메시 차이): `coupled_coated_grounded_coplanar` 경우를 Linux에서 네이티브로 계산한 값은
macOS의 Worker 값과 비트까지 같다(`z_even` 70.19611176008112). 다른 쪽은 macOS 네이티브 기준값
(70.20293390290016)이다. 이전 메시 연구(`tools/mesh_diagnostics`)에서 macOS 네이티브 메시는 Delaunay
동점과 1-ULP 길이 차이로 갈라졌다. Linux에서 meshine `candidate_order: "canonical"`만 강제해도 이 값은
약 4e-5(상대) 움직인다. 수동 워크플로 **Platform fingerprint**(`.github/workflows/platform-fingerprint.yml`,
`workbench/tests/platform_fingerprint.py`)는 러너마다 다음을 정확한 이진 값으로 기록한다:
- 라이브러리 버전;
- 고정 입력에 대한 math·NumPy 결과;
- 그 경우의 메시와 선로 결과(배포된 그대로, 그리고 동점 순서 선택지마다).
- 같은 경우를 `stable` 선택지로 돌릴 때 `meshine.generate`의 모든 내부 단계(`workbench/tests/meshine_probe.py`):
  Delaunay, 삼각형 자료, 목표 크기, 분류, 침범, 이웃 질의, 후보 분리, 평활. 각 입력·출력의 SHA-256과 배열
  자체를 남긴다. 두 러너에서 입력은 같고 출력이 다른 첫 단계가 메시가 갈라지는 곳이다. meshine 자체는
  바꾸지 않는다.
- `probe_templates` 입력을 주면 고른 카탈로그 템플릿의 같은 단계(공백으로 나눈 이름; 점 수 한도 없는 세분 메시는
  `NAME:refined`, 해시만). 단면은 `tools/point_limit/measure.py`와 같게 만든다. 이름 `ir_drop_guide`는 대신
  DC 전압 강하 안내의 구리 전원면을 기록한다(기본 메시만).
- `plane-pair` 드라이버 문서(`workbench/tests/plane_pair_probe.json`)의 원형 구멍: `meshine.Circle`이
  `np.cos`·`np.sin`으로 만드는 꼭짓점, 현 중점을 원 위로 옮긴 투영, 그 문서의 메시(절점 좌표와 해시)와 가장 낮은
  모드 고유값.
- `parity_fixtures` 입력을 주면 Worker 일치 드라이버의 네이티브 fixture(`workbench/tests/parity_fingerprint.py`):
  fixture 스크립트마다 드라이버가 돌리는 그대로 바꾸지 않고 돌려, 호출 순서대로 모든 메시(절점·삼각형 수와 해시)와
  모든 수를 `float.hex`로 쓴 스크립트 출력의 해시를 기록한다. 한 러너에서 실패하는 드라이버는 두 파일을 비교하면
  메시부터 다른지, 결과만 다른지 알 수 있다.

기록은 러너를 비교하기 위한 것이다. 일치 허용치와 기준값은 바꾸지 않는다.

네 번째 dispatch, 2026-12-11, `main` `8204b817`, `windows-latest`(win25-vs2026 20261207.335.1, 실행
48858380980): 통과 119, 실패 2, 시간 초과 없음, 3.23 h.

- `material-correlated-form:native`는 `EBUSY` 없이 통과했다. 전에 한 번 실패했던 것이라 재시도의
  증거로는 약하다.
- `material-goal-form:worker`는 Apply 단계보다 앞에서 `CDP timeout Page.navigate`로 실패했다. 첫
  dispatch의 `browser:worker`와 같은 증상이다.
- `polygon:native`가 `net::ERR_NO_BUFFER_SPACE`(`Failed to fetch`)로 실패했다. 세 번째 dispatch에서
  이렇게 실패한 3개는 통과했다.
- 실행 뒤 기록으로 보면 소켓이 쌓이는 것은 아니다:
  - `TIME_WAIT`은 동적 포트 16384개 중 최대 약 400개였다;
  - 어느 실행 뒤에도 Chrome·Python 프로세스가 남지 않았다;
  - `ESTABLISHED`는 10–12로 일정했다.

Windows `net::ERR_NO_BUFFER_SPACE`와 `CDP timeout Page.navigate`: 원인 미상. 간헐적으로 나며(dispatch당
1–3건, 매번 다른 드라이버), 실행마다 소켓이 쌓이는 것은 아니다. 더 조사하지 않는다. 실행기는 실패 순간의
기록(`at_network_failure`)을 계속 남긴다. 판정과 한도는 바꾸지 않는다.

## 알려진 플랫폼 메시 차이(macOS 네이티브)

**Platform fingerprint** 실행 48918798557(`main` `f5553b76`; 세 러너 모두 Python 3.13.17, NumPy 2.5.5,
SciPy 1.18.1)이 위 macOS Worker 일치 차이의 원인을 찾았다. 배포 순서(`candidate_order="stable"`)에서
Linux와 Windows는 `coupled_coated_grounded_coplanar`에 비트까지 같은 메시를 만든다(11253 노드, `z_even`
70.19611176008112). Windows의 일부 math 결과가 Linux와 1 ULP 달라도 그렇다. macOS arm64 네이티브는
Delaunay 동점을 다르게 골라 다른 메시를 만들고(11252 노드, 좌표는 1290번째에서 처음 달라짐) `z_even`
70.20293390290016, 상대 9.7e-5를 낸다. macOS의 Worker는 Linux 값을 낸다. 어느 메시도 물리적으로 더
맞지 않으며, 일치 드라이버는 양쪽이 같은 메시를 만든다고 전제한다.

`candidate_order="canonical"`이면 세 러너가 같은 메시를 만든다(11264 노드, `z_even`
70.19914087368778). 제품을 그것으로 바꾸는 Linux 로컬 측정(브랜치
`measure/canonical-candidate-order`에 보존, 병합 안 함) 결과:
- 허용치 그대로 판정이 바뀐 시험 8개: 6개가 메시 수렴 5 % 문턱을 넘고(시험 2개, 그리고 fixture 하나를
  쓰는 시험 4개), 거부 사례 하나가 거부 대신 해를 내며, 하나는 `stable` 계약을 단언한다;
- `generate` 시간이 호출 지점에 따라 1.2–4.9배;
- 정확도 추정 계수는 등록된 기준을 그대로 만족.

제품은 `stable`을 유지한다. macOS에서는 드라이버 17개가 실패하며 실패로 보이게 둔다: Worker 일치 실행
16개와 `roundtrip-run`(`C parity`)이고, 모두 이 차이 때문이다(아래 참고). 아래의 `irdrop`, `irdrop-stack`,
`plane-pair`도 macOS에서 실패해 모두 20개이며, `irdrop-stack`은 추정이다. 판정·허용치·기준값은 바꾸지
않는다. 순서에 관한 후속 작업은 메시 엔진(OpenPhysics) 몫이다.

Platform fingerprint 실행 51705672538(`main` `c8eb4c09`, `parity_fixtures: true`; 세 러너 모두 NumPy
2.5.5·SciPy 1.18.1)은 Worker 일치 드라이버 16개의 fixture 스크립트를 네이티브로 돌려 메시와 출력을 하나씩
기록했다. 스크립트 15개의 메시 162개가 macOS에서 모두 Linux와 다르고, 그중 159개는 절점이나 삼각형 수부터
다르며, 스크립트마다 첫 메시부터 다르다. 추적한 사례에서 입력이 같고 출력이 다른 첫 단계는 Delaunay
호출이다: 같은 점에서 다른 삼각형이 나온다. Delaunay는 덧셈·곱셈·비교만 쓰므로, 이것은 위에서 설명한
동률 선택이고 math 라이브러리 차이가 아니다. Windows는 math·BLAS 함수 24개의 마지막 자리가 달라도 메시
162개를 모두 Linux와 비트까지 같게 만든다. 스크립트 9개의 출력은 Linux와 마지막 자리가 다르지만 드라이버의
상대 허용치 1e-10 안이다. macOS의 Worker 차이는 메시 차이 크기다(Browser drivers 실행 51656682997의 `browser:worker`에서 상대 1.7e-5).
`roundtrip-run`은 추론으로 확인했다: fixture를 브라우저에서 만들므로 프로브로 돌릴 수 없지만, 같은 템플릿을
`sipi run`이 네이티브로 메시한다. 네이티브 메시를 모든 플랫폼에서 같게 하려면 메시 생성기를 바꿔야 하며,
그때까지 이 16개 드라이버와 `roundtrip-run`은 macOS의 알려진 실패다.

DC 전압 강하(`irdrop`, 2026-12-24 추가)는 알려진 차이(macOS 네이티브 메시, 원 패드 꼭짓점의 Qhull 근사 동률; 첫 갈림은 Delaunay 호출 0, 실행 51570484317)다.
Browser drivers 실행 51557315598(`main` `d25bd92d`)에서 안내 전원면의 브라우저 영수증과 네이티브
`sipi run` 영수증은 Linux·Windows에서 일치했다(수치 34,614개, 최대 상대 차이 4.5e-12·4.1e-12).
macOS에서는 비교된 수가 34,599개다: macOS 네이티브 메시의 절점이나 삼각형 수가 다르고, 요소 8부터
삼각형 순서가 다르다. 어디서 갈리는지는 Platform fingerprint 실행 51570484317(`main` `16d2c6d0`,
`probe_templates="ir_drop_guide"`; 세 러너 모두 NumPy 2.5.5·SciPy 1.18.1)이 보여 준다. 입력이 같고 출력이
다른 첫 호출은 macOS의 Delaunay 호출 0이다. 입력점 104개는 비트 단위로 같지만 삼각형 202개 중 30개가
다르다: `mem` 패드(중심 (50, 8) mm, 반지름 1.5 mm)의 32각형 안을 Linux는 한 꼭짓점에서, macOS는 그 옆
꼭짓점에서 부채꼴로 나눈다. 이 32점은 상대 1.2e-14 범위에서만 한 원 위에 있으므로, 동률은 정확하지 않고
근사다. Qhull은 모든 러너에서 이런 근사 동률을 동률로 다루므로, 그 출력에는 정확히는 Delaunay가 아닌 변
43–44개가 있다. 직사각형 슬롯 네 꼭짓점의 정확 동률은 세 러너가 같게 푼다. macOS 메시는 절점 3293개 대신
3292개이고, 전압 강하는 상대 9e-7과 1.4e-6 차이다. Windows는 모든 Delaunay 호출에서 Linux와 위상이 같다.
호출 14부터 일부 각도의 마지막 자리가, 뒤에는 외심과 무게중심의 마지막 자리도 달라 절점이 마지막 자리
한 단위쯤 움직인다. 전압 강하는 8e-15 안에서 일치한다. 이 드라이버는 macOS에서 계속 실패하며, 비교와
허용치는 바뀌지 않는다.

맨 평면 네트워크 드라이버(`plane-pair`)도 같은 Delaunay 동률 선택 때문에 macOS에서 알려진 차이다. Browser drivers
실행 52046772656(`main` `af5f140c`)에서 이 드라이버는 macOS에서만 실패한다: 문서의 macOS 네이티브 메시는 절점 4466개,
삼각형 8737개이고, 브라우저 메시는 4472개, 8749개로 Linux 네이티브 메시와 바이트까지 같다. 그래서 모드 고윳값은 상대
2.3e-5까지, 주어진 25개 주파수의 S는 상대 5.6e-5까지(절대 2.4e-7) 다르고, 공진 씨앗 둘은 상대 4.8e-7과 1.2e-7 다르다.
Platform fingerprint 실행 51705672538에 이미 이 macOS 메시(절점 4466개)가 기록되어 있었다. 문서의 네이티브 메시에서
Delaunay 호출을 모두 세 러너에서 추적한 기록(OpenPhysics 측정 실행 52058141452, pin의 엔진과 측정 가지; SIPI
`abb70736`)이 어디서 갈리는지 보여 준다: 첫 호출인 Delaunay 호출 0이 macOS와 Linux에서 비트까지 같은 입력점을 받고
다른 삼각형 집합을 낸다. 그 첫 라운드의 크기 목표는 macOS와 Windows 모두 Linux와 마지막 자리가 다르지만, Windows는
모든 호출에서 Linux 위상을 유지해 Linux 메시를 만든다. 이 드라이버는 macOS에서 계속 실패하며, 비교와 허용치는
바뀌지 않는다.

여러 층 DC 전압 강하 드라이버(`irdrop-stack`, 2026-12-31 추가)는 Browser drivers 실행 52956417893(`main` `38084906`)에서
macOS에서 실패한다. 그곳의 비교는 수치 351,959개를 다루고, Linux에서는 352,311개를 다루며 브라우저와 네이티브 영수증이
상대 2.8e-12 안에서 일치한다. 이는 `irdrop`과 같은 증상으로, macOS 네이티브 메시의 절점 또는 삼각형 수가 다르다는 뜻이다.
메시를 직접 비교하지 않았으므로 공통 원인(원 패드의 Delaunay 동률 선택)은 추적한 것이 아니라 추정이다. 이 드라이버는
macOS에서 계속 실패하며, 비교와 허용치는 바뀌지 않는다.

## 해결된 플랫폼 메시 차이(Windows 네이티브, 평면 쌍)

엔진 pin OpenPhysics `51fa5e89`(openphysics#907)부터 **해결**되었다. `meshine.Circle`은 이제 꼭짓점과 투영을 libm의
`sin`, `cos`, `hypot`이 아니라 정수 연산으로 구해 binary64로 한 번, 정확하게 반올림한다. Windows에서는 libm `sin`이
π/4에 가장 가까운 꼭짓점 각에서 Linux보다 1 ulp 컸고, 그래서 구멍의 꼭짓점 4(메시 절점 20)가 1 ulp 옮겨져 그 절점부터
메시가 갈라졌다(Platform fingerprint 실행 51623547249). 고친 뒤 Platform fingerprint 실행 51636341692(고침에 pin을 둔
병합하지 않는 가지)는 Linux, macOS, Windows에서 같은 Circle 꼭짓점을 준다. Windows 네이티브는 브라우저처럼 Linux와
바이트까지 같은 평면 쌍 메시(`d6b9e6d2…`, `1791b3b1…`)를 만든다. 이 pin부터 드라이버는 Windows에서 통과한다(Browser
drivers 실행 52044780265, `main` `abb70736`). 아래 기록은 발견한 그대로 둔다.

맨 평면 네트워크 드라이버(`plane-pair`, 2026-12-24 추가)는 Windows에서만 실패한다. 이 드라이버 문서(모든 포트를
open으로 둔 예제 평면 쌍, 25점 훑기, (75, 20) mm·반지름 5 mm·32분할의 원형 구멍, `meshine.Circle`)의 Windows 네이티브
메시는 Linux와 브라우저의 메시와 다르다:
- 절점·삼각형 수는 같지만(4472, 8749) 해시가 다르다. Windows 네이티브는 `0a7aefed…`·`c725a259…`, 브라우저는
  `8fa1a93c…`·`1791b3b1…`이고, 브라우저 메시는 Linux 네이티브 메시와 바이트까지 같다(Browser drivers 실행 51597160140,
  `main` `74a8b015`).
- 그래서 가장 낮은 모드 고유값 14개가 최대 상대 9.3e-6, 주어진 주파수 25개에서 S가 최대 상대 2.0e-5(절대 1.6e-7),
  엔진이 더하는 공진 seed 두 개가 상대 9.3e-7·4.2e-7만큼 달라, 주파수 격자가 다르다.

차이는 모드 풀이나 seed 위치가 아니라 메시(meshine, OpenPhysics)에 있다. 원의 꼭짓점은 `np.cos`·`np.sin`으로
만들고 세분 절점은 원 위로 투영하는데, Windows는 이전에도 그런 곳에서 마지막 자리가 달랐다(위 `irdrop`). 그래서
메시가 갈라지는 곳은 원일 가능성이 높고, 원의 Platform fingerprint 기록이 그곳을 보여 준다. 드라이버의 사전 기준
(웹 대 네이티브 상대 1e-9 또는 절대 1e-12)은 Windows에서 충족되지 않으며 그대로 둔다. Linux는 충족한다. Windows에서
메시가 같아질 때까지 이 드라이버는 Windows에서 계속 실패한다.
