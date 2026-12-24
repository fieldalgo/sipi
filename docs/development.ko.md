# 개발

[English](development.md)

[제품과 계산 영역의 경계](architecture.ko.md)에 책임 범위와 화면 없는 전송선
라이브러리 추출 순서를 정리했습니다. 현재 패키지/API는 바꾸지 않습니다.

PyPI·브라우저·Windows 출시 경로의 상태, 버전·변경기록 규칙과
`tools/check_release.py`는 [출시 준비 상태와 점검표](release.ko.md)를 참고하세요.

원본·후보의 정확한 소스, 설치 payload와 플랫폼별 세분 기록은
[격리된 메시 후보 진단](../tools/mesh_diagnostics/README.ko.md)을 참고하세요.
해당 진단의 소스 manifest와 runtime 기준은 과거 기록으로 유지합니다.
준비 명령은 현재 제품 의존성을 선택하지 않으며 기존 수치 기준도 바꾸지 않습니다.

SIPI는 외부 설치된 galerkin·meshine을 사용합니다. 공동 개발 시 dependencies.json의
커밋으로 만든 휠을 설치하고 `python -m pip install --no-deps .`로 SIPI를 설치합니다.
이 커밋은 개발 기준선이며 PyPI 게시 완료를 의미하지 않습니다.

미출시 개발 커밋은 같은 패키지 버전을 쓸 수 있습니다. 수치 결과와 함께 정확한
SIPI 커밋·wheel SHA-256·의존 패키지 산출물을 기록하세요. 버전 문자열만으로
해당 개발 빌드를 식별할 수 없습니다.

`PYTHONPATH=src python -m pytest -q tests/sipi`로 소스 시험을 실행합니다.
PowerShell에서는 먼저 `$env:PYTHONPATH="src"`를 설정합니다. 휠을 만들어 별도 환경에 설치한 뒤
시험을 체크아웃 밖으로 복사해 동일한 전체 시험을 실행합니다. 독립 네트워크 비교에는
scikit-rf 2.2.0, 독립 유한요소 비교에는 scikit-fem 12.0.2가 필요합니다.
둘 다 `sipi[test]`의 시험 전용 의존성이며 CI에서도 명시적으로 설치합니다.
일반 galerkin 휠 설치만으로 비교 도구 extra가 설치되지는 않습니다.
`OPENPHYSICS_REQUIRE_CROSSCHECK=1`로 누락된 도구를 skip 대신 오류로 처리합니다.
기하 계약은 해당 simcase reader와 함께
`integration/test_geometry_adapters.py`를 명시적으로 실행합니다.

`tests/docs/test_examples.py`는 README.md와 `docs/`(영어·한국어)의 모든 `python` 코드
블록을 실행합니다. 한 문서의 블록은 차례대로 한 이름공간에서, 새 임시 디렉터리에서
실행하며 문서 하나가 시험 사례 하나입니다. `PYTHONPATH=src python -m pytest -q tests/docs`로
실행하고, Linux 코어 하나에서 약 50분이 걸립니다. 코드가 영어 문서와 블록마다 같은 한국어
문서는 다시 실행하지 않습니다. 혼자 실행할 수 없는 블록(다른 곳에서 준비한 이름을 쓰는 조각,
셸 명령 다음 단계)은 펜스 바로 앞 줄에 `<!-- example: not run, <이유> -->`로 표시하며
영어·한국어 문서에 같게 둡니다. 필드 풀이에 몇 분이 걸리는 블록은 대신
`<!-- example: slow, <이유> -->`로 표시합니다. 이 블록은 `SIPI_SLOW_EXAMPLES=1`일 때만 앞선
블록들에 이어 실행되며, CI는 이를 수동 dispatch된 전체 검증(매일 실행)에서만 설정하므로 PR 비용이
늘지 않습니다. 뒤의 표시 없는 블록은 slow 블록의 이름을 쓰면 안 됩니다. 같은 모듈이 `examples/sipi`의 각 스크립트를 새 임시
디렉터리에서 `__main__`으로 실행합니다. 설치 산출물 실행기가 README.md·`docs/`·`examples/`를 시험 옆에
복사하므로 CI에서는 분할된 설치 시험 집합에서 플랫폼마다 한 번, 설치된 휠로 예제를
실행합니다. 소스 시험 집합(`tests/sipi`)은 이를 수집하지 않습니다.

`src/sipi`에서는 `scipy.signal`, `scipy.optimize`, `scipy.integrate`,
`scipy.interpolate`, `scipy.stats`, `scipy.ndimage`를 모듈 수준에서 import하지
말고, 그것을 호출하는 함수 안에서 import합니다. 그래야 브라우저 엔진이 첫 계산 전에
매번 적재하는 `import sipi`가 작게 유지됩니다(`scipy.signal` 하나가 stats,
interpolate, ndimage, integrate를 끌어옵니다). `tests/sipi/test_import_footprint.py`가
새 인터프리터에서 이를 확인합니다. 이런 함수를 바꿔 끼우는 시험은 scipy 속성을
패치합니다(예: `monkeypatch.setattr(scipy.signal, 'lsim', fake)`).

provenance.json은 최초 이전 스냅샷의 파일과 상류 SHA-256을 기록합니다. 그 스냅샷은
수치 구현·기준값을 보존했고 이후 커밋은 독립 엔진을 확장합니다. 원본 출처 기록을
고쳐 쓰지 않고 정확한 커밋·wheel hash로 후속 빌드를 구분합니다. 원본 이력은 기록된
상류 커밋에 남습니다. 최초 이전은 웹 배포·Windows EXE 생성·새 플랫폼 지원을 뜻하지 않습니다.

## 설치 아티팩트 대조

비배포 수치 runtime 관측용 `threadpoolctl==3.6.0`과 워크플로 점검용 `pyyaml==6.0.3`을 설치한 뒤 검증 도구를
`python -m pytest -q tools/tests`로 시험합니다. 여기에는 `schemas/`가
`PYTHONPATH=src python tools/json_schemas.py`의 결과와 같을 때까지 실패하는 `test_json_schemas.py`가
있습니다([저장 문서의 JSON Schema](locales/ko/pages/packages/sipi/json_schemas.md)). 저장 문서 버전을 추가하거나
바꾸면 다시 생성하세요. `test_api_reference.py`는 생성된 [API 참조](locales/ko/pages/packages/sipi/api.md)가
최신일 때까지 실패하고, `test_api_docstrings.py`는 공개 이름에 docstring이 없거나 물리량 매개변수의 단위가
없을 때, docstring에 적은 기본값(`x defaults to 3`, `x (default 3)`)이 시그니처의 기본값과 다를 때,
docstring이 철자가 틀린 매개변수 이름을 쓰거나 매개변수·필드 이름을 빠뜨릴 때, 자기 코드에서 예외를 던지는
공개 이름이 그 사실을 적지 않을 때, 호출하는 SIPI 함수에서 그대로 전해지는 예외 종류를 docstring이 적지 않을 때(호출을 세 단계까지 따라가는 휴리스틱), 공개 함수에 `Returns:` 문단이 없을 때, 공개 이름이 생성된 참조 밖의 `docs/packages/sipi` 어느 문서에도 나오지 않을 때(이유 있는 예외는 `WITHOUT_USER_PAGE`), 공개 클래스가 실행 예제에 나오지도 않고 `Example:` 문단으로 예제를 가리키지도 않을 때, 공개 함수가 `tests/docs`가 실행하는
어떤 예제에도 나오지 않을 때 실패합니다. 기본값의 의도한 차이는 그 시험의 `EXCEPTIONS`에, 어떤 호출자도 만날 수 없는 전달 예외는 이유와 함께 `UNREACHABLE`에 적습니다. 정확한 자체 패키지 휠을
설치한 뒤 `python tools/check_installed.py --wheels WHEEL_DIRECTORY`를 실행합니다.
이 폴더에는 sipi·galerkin·meshine·simcase 휠이 각각 하나 있어야 합니다. simcase는
기하 계약 통합 시험용입니다. 체크아웃 밖 새 프로세스에서 PYTHONPATH를 제거하고
실제 import 경로와 설치 파일을 휠 내용과 대조합니다. 같은 버전 번호만으로 올바른
코드를 시험했다고 판단하지 않습니다. 설치기가 재작성하는 RECORD를 제외하고
코드·메타데이터·라이선스 등 휠 내용을 대조하며 남아 있는 다른 Python 모듈도 거부합니다.

`.validation/installed.json`에 상태·실패 단계/원인·휠 SHA-256·검사 파일 수·런타임 버전을
기록합니다. 시작 시 이전 XML을 지우므로 실행/사전 검사 실패가 과거 성공 XML을 남기지
않습니다. 수치 시험 실패는 이번 실패 JUnit을 보존합니다. 이 검사는 아티팩트 일치 확인이며
물리 정확도나 임의 휠의 출처 보증은 아닙니다. 기존 수치/독립 비교 시험과 고정 빌드도 필요합니다.

현재 공동 개발 기준은 galerkin·meshine 0.0.2 개발 wheel을 사용한다. 선언 범위는
기존 0.1 개발 계열도 유지한다. 범위나 버전만으로 미출시 API의 존재를 확인할 수
없으므로 정확한 의존성 커밋으로 빌드하고 wheel 해시를 보존해야 한다. 경계 패널
API는 공유 galerkin 기능이며, 이 pin 변경만으로 기존 SIPI 계산이 이를 선택하지 않는다.

SIPI는 공유 경계 패널 해법을 공개 모듈 `galerkin.panel_electrostatics`로만 부른다.
인자는 SI이다: `box_size`는 직사각형의 (폭, 높이)(m)이고, 도체는 `ground_indices`,
`signal_indices`, `signal_index`로 고른다. `CrossSection` 길이가 이미 m이므로 SIPI는
같은 수를 변환 없이 넘기며, 결과는 내부 해법의 결과 객체와 비트 단위로 같다. 저장된
형상 panel 요청은 `width`·`height` 키를 그대로 둔다.

큰 매개변수 시험 입력에는 짧은 `ids`를 명시한다. pytest는 node ID를
`PYTEST_CURRENT_TEST`에 넣고 Windows 환경변수 값은 32767자로 제한된다.
실제 큰 입력과 거부 기준은 그대로 유지한다.

## 지속 검증

전체 검증은 수동 실행에서 돌며, 그중 하나가 `main`의 하루 한 번 실행입니다(17:41 UTC;
`validate-daily.yml`이 마지막으로 성공한 수동 실행 뒤 `main`이 바뀐 경우만 실행시킴): Linux·macOS·Windows에서 소스 회귀와 설치 산출물 회귀를 별도 작업으로
실행하며 각 시험 집합을 스물네 묶음으로 나눕니다(작업 144개, 러너 약 67시간). `main` 푸시는
더 작은 집합을 돌립니다(사용자 결정, 2026-12-05): Linux 설치 시험 집합 전체(휠 빌드,
모든 시험, 문서 예제, 스물네 묶음)와 macOS·Windows의 빠른 설치 검사 하나씩입니다. 빠른 검사는
설치한 휠로 그 플랫폼에서 기록 시간이 5초 이하인 단위만 돌립니다(`tools/check_installed.py
--quick-seconds 5`, `tools/pytest_shard.py --sipi-quick-seconds`를 거침; macOS·Windows에서
1105개 단위 중 663개·644개, 기록 시간 약 7.5분). 이때 범위 확인 작업은 Linux 설치 묶음 전체를 요구합니다.
Ready 풀 요청은 이보다 더 적게 돌립니다(사용자 결정, 2026-12-23,
`decisions/2026-12-23-sipi-pr-fast-tests-main-full.md`): Linux 소스 시험 집합만, 여덟 묶음으로,
`durations-linux.json`에 30초 이하로 기록된 단위, 표에 없는 단위(새 시험), 풀 요청이 바꾼 시험
모듈의 모든 단위만 실행합니다(`tools/pytest_shard.py --sipi-fast-seconds=30
--sipi-changed-files=PATH`; 바뀐 파일은 merge 커밋에서 `git diff --name-only HEAD^1 HEAD`로 구함).
2026-12-22 표로는 소스 단위 685개 중 473개(30초 이하로 기록된 469개와 아직 표에 없는 4개), 시험 사례 27,011개 중 19,417개, 기록 시간 약 43분, 묶음당 4–6분입니다. 첫 실행(풀 요청 #149, 실행 51514664875)은 처음부터 끝까지 14.5분, 시험 작업 8개, 러너 84분이었습니다.
이전 풀 요청 집합은 32–39분, 작업 27개, 러너 약 600분이었습니다. 풀 요청은 휠을 빌드하지 않고
설치본 시험·문서 예제·macOS·Windows 검사를 돌리지 않으며, 각 묶음은 고정된 엔진과 SIPI를 소스에서
설치합니다. 범위 확인 작업은 `tools/check_shards.py --fast`로 여덟 묶음이 그 부분집합의 모든 사례를
정확히 한 번씩 실행했는지 요구하고, main 푸시와 수동 실행은 여전히 수집한 모든 사례를 요구합니다.
따라서 30초를 넘는 시험은 그 모듈이 바뀌지 않았다면 병합 뒤 `main`에서 처음 돌고, 그 시험·설치본
시험·문서 예제·macOS·Windows 검사에서만 드러나는 실패는 main 푸시 실행에서, macOS·Windows 전체
집합에서만 드러나는 실패는 병합 뒤 다음 하루 실행(최대 하루 뒤)에서 발견해 `main`에서 고칩니다. 플랫폼에 민감한 변경(경로, 시계, 인코딩, 바이너리, 설치)은 병합 전에
`gh workflow run validate.yml --ref <브랜치>`로 전체 행렬을 돌립니다. `slow`로 표시한 문서 예제는 이
전체 검증에서만 돌며, 실패도 같은 방식으로 `main`의 하루 실행 Validate 실패로 드러나고 `main`에서 고칩니다. 각 작업의 제한은
6시간입니다. 같은 시험도 러너마다 시간이 달라 플랫폼마다 표
`tools/shards/durations-<linux|darwin|win32>.json`(그 플랫폼에서 완전한 CI 실행의 JUnit
XML로 모은 단위별 초)을 따로 둡니다. 단위는 모듈 전체여서 모듈 fixture가 같은 묶음에
남습니다. 다만 표의 `split`에 적힌 모듈은 시험 사례 하나하나가 단위입니다. 비싼 사례들이
모듈 fixture를 공유하지 않는 모듈만 나눕니다(지금은 harmonic 모서리 면 panel 선로 모듈 둘,
각각 서로 독립인 5–14분 선로 풀이 여섯 개). guard 모서리 도체 모듈은 한 단위로 둡니다. 모듈
fixture는 32 패널 전계 풀이 하나이고, 세분 시험은 같은 32 패널 전계와 48 패널 전계를 다시
풉니다(fixture 시간의 약 1배, 1배, 2.5배로 모듈 시간 거의 전부). 그래서 어떻게 나누어도
fixture를 다시 계산해 시간이 늘 뿐, 세분 시험이 든 단위는 짧아지지 않습니다. 기록된 단위는 큰 것부터 기록 시간이 가장 적은
묶음에 넣고, 표에 없는 단위는 모듈 경로(나눈 모듈에서는 node ID)의 SHA-256으로 배정합니다. 모든 시험을 먼저 수집한 뒤 나누며, 수치 기준을 완화하거나
다른 묶음의 시험을 skip으로 처리하지 않습니다. 준비된 PR, main 푸시, 현재
independent-repository 개발 브랜치의 푸시에서 실행하므로 PR을 만들지 않고도
병합 전 검증을 할 수 있습니다. 각 작업은 고정된 독립 참조 도구, wheel/sdist
빌드(main 푸시와 수동 실행에서만), 검증 도구 시험과 실패 보고서를 유지합니다. 설치본 시험에는 기하 계약
검증도 포함됩니다. 이 검증은 패키지·실행 파일·웹사이트를 공개 배포하지 않습니다.

검증 보고서 업로드는 숨김 폴더 `.validation`을 명시적으로 허용하고,
경로를 `.validation/*.xml`, `.validation/installed.json`,
`.validation/*-shard.json`으로 제한합니다. 플랫폼·시험 집합·분할 번호마다
별도 아티팩트를 사용합니다.
이 옵션이 없으면 시험에서 보고서를 생성해도 업로드 동작이 제외합니다.
소스 체크아웃·휠·다른 숨김 파일은 수집 경로에 포함하지 않습니다.

개발 브랜치 푸시는 진행 중인 검증을 유지하고 최신 대기 실행을 남깁니다.
커밋을 원격에 보존하면서 기존 플랫폼 검증을 취소하지 않기 위한 설정입니다.
PR 갱신은 이전 실행을 취소합니다. `main`에서는 진행 중인 검증을 취소하지 않고 대기 실행은 최신
하나만 남깁니다. 새 푸시가 대기 중인 실행을 대체합니다(`queue: single`, 사용자 결정, 2026-12-23;
그 전에는 대기 중인 main 실행을 모두 유지). 따라서 검증되는 main head는 실행이 시작될 때 가장 새 것입니다.
이전 커밋의 검증 완료가 새 브랜치 head의 검증 완료를 뜻하지 않습니다.

`tools/pytest_shard.py`는 선택적으로 사용하는 검증 플러그인이며 런타임 의존성이
아닙니다. 기존 로컬 pytest·설치 검사 명령은 기본적으로 분할하지 않습니다.
소스 명령에 `-p tools.pytest_shard --sipi-shard-count=24 --sipi-shard-index=0
--sipi-shard-report=.validation/source-shard.json`을 덧붙여 한 묶음을 실행할 수
있습니다. 0부터 23까지 각각 새 보고서 경로로 실행하세요. 실행 중인 플랫폼의 표를
쓰며, `--sipi-shard-durations=<linux|darwin|win32>`로 다른 표를 지정할 수 있습니다.
설치 검사 명령에는 `--shard-count=24 --shard-index=0`을 사용합니다. 플러그인과 시간
표들도 체크아웃 밖으로 복사하며, 네 휠 대조와 PYTHONPATH 제거는 유지합니다.

`tests/docs/test_examples.py`의 표 항목은 CI가 기록한 시간입니다. Linux·macOS·Windows에서 느린
예제를 포함해 합계 약 43, 48, 54분, 가장 긴 문서는 4.0, 4.1, 4.5분입니다(2026-11-29 표는 37, 47,
48분, 그 전 로컬 추정치 합계는 65, 74, 85분). 기록 기준 가장 큰 묶음은 Linux/macOS/Windows에서
22.7/24.7/30.4분이며, 큰 단위가 실행마다 달라서 실제 실행의 묶음은 더 들쭉날쭉합니다.

표는 한 달에 한 번쯤, 또는 범위 확인 작업이 빠진 단위를 경고할 때 갱신합니다(사용자 결정,
2026-12-22; 사람이 돌리며 워크플로가 돌리지 않음). 저장소 루트에서 `gh`에 로그인한 채, 최근 완료된
일일 Validate 실행 여러 개(다섯 개쯤)를 각각 `python tools/refresh_durations.py download --run <id>
--dir <빈 디렉터리>`로 받은 뒤 `python tools/refresh_durations.py build --dir <디렉터리> <디렉터리>
...`를 실행하고, 바뀐 표 세 개로 풀 요청을 엽니다. 큰 단위는 실행마다 시간이 절반쯤까지 달라서,
실행 하나로는 다음 실행의 묶음을 잘 예측하지 못합니다. 여러 실행의 평균(사용자 결정,
2026-12-23)으로 만들면 표에 쓰지 않은 실행의 가장 긴 묶음이 평균 1.8–3.3분 짧았습니다.
`download`는 `validation-<os>-<source|installed>-<0..23>` 아티팩트가 하나라도 없는 실행을
`--allow-incomplete` 없이는 거부합니다(예: 러너 하나가 시작하지 못한 경우). 보고 파일만 풀며,
실행·이벤트·브랜치·커밋·날짜·엔진 고정·빠진 아티팩트를 `run.json`에 적습니다. `build`는 그
디렉터리들만 읽습니다. 플랫폼마다(`ubuntu-latest`와 `linux`, `macos-15`와 `darwin`,
`windows-latest`와 `win32`) 각 실행의 완전한 시험 집합 하나가 `tools/pytest_shard.py`의
`--update` 묶음 하나이므로, 단위 시간은 그 단위가 있는 시험 집합 실행들의 평균입니다. 묶음이
빠졌거나 수집 오류가 있는 시험 집합은 그 실행에서만 빼고 표의 출처 줄에 적습니다. 수집 node ID는
가장 최근 실행 manifest의 `all_nodeids`, 나눌 모듈은 지금 표의 것입니다. 같은 디렉터리들은
바이트까지 같은 표를 냅니다. 손으로 하면 `python
tools/pytest_shard.py --table <표> --update <os>-source-*/source.xml --update
<os>-installed-*/installed.xml --split <나눌 모듈> --collected collected.txt --source "<실행,
커밋, 날짜, 파일>"`입니다. 단위 시간은 그 단위가 있는 실행들의 평균이며, 더 이상 수집되지 않는
사례는 뺍니다. 표마다 출처와 명령이 남습니다.
`tools/tests/test_shard_durations.py`는 형식, 결정적 배정, 균형 상한, 어떤 단위도 자기
표 전체의 1/24의 1.1배를 넘지 않음을 검사합니다.

manifest(`sipi.pytest-partition/3`)에는 전체 원본 node ID·수집 해시·사용한 시간 표의
이름과 정규화한 SHA-256·배정 ID·실행 완료 ID·종료 상태를
남깁니다. 기존 manifest를 덮어쓰지 않으며 부분 실행을 전체 통과로 인정하지
않습니다. `tools/check_shards.py`는 모든 분할 번호, 동일한 원본 수집 결과,
모든 묶음이 같은 표를 쓰고(`--durations-table`이면 그 표) 그것이 체크아웃의 표와 같음,
그 표로 계산한 배정과의 일치, 누락·중복 없는 배정, 모든 배정 시험의 성공적인 완료를
요구합니다. 플랫폼마다 배정은 다르지만 플랫폼·시험 집합별 증거는 여전히 수집된 모든
시험을 정확히 한 번 포함해야 합니다.
명시적인 `--collect-only` 모드는 수집만 검사하고 `executed: false`를 표시합니다.
워크플로의 마지막 검사는 여섯 플랫폼·시험 집합을 각 플랫폼의 표로 확인하고 소스/설치본
공통 제품 시험의 일치를 대조합니다. 한 묶음이라도 실패하거나 중단되면 나머지가 통과해도 실패입니다.
그 작업의 마지막 단계는 실행된 플랫폼의 설치 manifest로 `tools/check_shards.py --warn-missing`을
돌려, 시간 표에 기록되지 않은 수집 단위를 실패 없이 경고합니다. 표마다 GitHub 경고 하나에 처음
열 개를 적고, 전체 목록은 로그에, 표별 개수는 작업 요약에 남깁니다(사용자 결정, 2026-12-22).
그런 단위도 경로 해시로 배정되어 포함되지만 그 플랫폼의 빠른 확인에서는 빠집니다. 경고가
나오면 표를 갱신합니다(아래).
검사 이름에 분할 번호가 추가되므로 통합 전 필수 검사 설정을 검토해야 합니다.
이 변경은 기존 수치 실패 해결이나 새 플랫폼 지원, 앞으로의 시간 제한 준수를
보증하지 않습니다. 세 묶음일 때 가장 큰 묶음의 기록된 시험 시간은 Linux에서
4.7시간이었고, 러너 속도 차이로 Linux·Windows 작업이 6시간을 넘겨 취소됐습니다.
여덟 묶음이면 같은 모듈 시간으로 묶음당 최대 2.1시간입니다. Validate 실행
45965021952에서는 Linux 소스 시험 시간이 854분, 해시로 나눈 여덟 묶음이 84–148분,
세 플랫폼 작업이 72–210분이었습니다. 같은 모듈 시간을 열여섯 묶음으로 균형 배정하면
묶음당 53분입니다. 러너 속도는 여전히 다르고 표에 없는 모듈은 균형 배정되지
않으므로 시험이 늘면 다시 확인해야 합니다.

그 뒤 Validate 실행 46099046636은 108분 걸렸습니다. 그 Linux 표로 정한 열여섯 묶음의 작업 시간이
Linux·macOS·Windows에서 중앙/최대 50/85, 47/104, 63/108분이었는데, macOS·Windows 시간이 Linux와
다르고 34–84분짜리 panel 선로 모듈 두 개를 나눌 수 없었기 때문입니다. 그 실행에서 만든 플랫폼별
표, 나눈 모듈, 수동 실행 작업으로 옮긴 연구를 반영하면 기록 기준 가장 큰 묶음은 열여섯 묶음에서
45/48/57분, 스물네 묶음에서 30/34/38분입니다(스물: 36/39/45, 스물여덟: 25/34/32). 스물넷을
씁니다. macOS의 하한은 모듈 fixture를 공유하는 33.6분짜리 도체 모듈 하나라 그보다 늘려도 나아지지
않고, 같은 시험도 실행마다 최대 약 1.5배 달랐습니다. 스물네 묶음 실행의 실제 시간과 작업
144개(macOS 48개)가 동시에 시작되는지는 아직 측정하지 않았습니다.

결합 표면 도체와 Cannonball 세분 시험은 수렴 판정 전에 JUnit testcase 속성의
`conductor_refinement` JSON에 기하, 원·세분 메시, 주파수, R/내부L/C0 행렬,
경계별 손실 계수, 전류 적분과 수치 라이브러리 버전을 기록합니다. 이미 계산한
결과를 직렬화하므로 추가 전계 풀이가 없습니다. 플랫폼 대조 시 실패 XML도
보존합니다. 작은 전류 플럭스 오차만으로 저항 오차의 상한을 보장하지 않습니다.
기존 메시 fixture, 저항 변화 5% 기준과 귀환 전류 검사는 그대로 유지합니다.

브라우저 저장 공차 검사는 수치 일치 단언 전에 `study-N.json`을 기록합니다.
정확한 입력·내려받은 결과·네이티브 기준을 실패 행까지 보존합니다.
실패 실행 디렉터리는 그대로 두고 재실행은 새 디렉터리에 저장합니다.
진단 기록은 일치 기준을 바꾸거나 실패 런타임을 수락하지 않습니다.

`dependencies.json`의 고정값으로 fieldalgo/openphysics를 받아 빌드하는 수동 워크플로(예: `Browser
drivers`, `Browser search timing`)는 `tools/tests/test_dispatch_workflows.py`에 목록으로 들어 있습니다.
목록에 있는 워크플로는 다음 조건을 지켜야 하며, 매 PR에서 이를 검사합니다:
- 트리거는 `workflow_dispatch`뿐입니다;
- 모든 작업은 `main`에서만 돕니다;
- `permissions`는 `contents: read`입니다;
- secret과 캐시를 쓰지 않고(`actions/setup-node` 단계는 모두 `package-manager-cache: false`),
  로컬 action이나 재사용 워크플로를 부르지 않습니다;
- 다른 저장소 checkout은 자격 증명을 남기지 않고, ref는 고정값 단계의 출력입니다. 그 단계의
  스크립트는 시험에 적힌 것과 글자까지 같아야 합니다.

action 이름은 대소문자를 가리지 않고 비교합니다. 이런 새 워크플로는 같은 PR에서 그 목록에
추가합니다. 트리거가 `workflow_dispatch`뿐인데 목록에도 예외 목록(각각 이유를 적고, 예외
워크플로는 다른 저장소를 checkout하지 않음)에도 없는 워크플로가 있으면 시험이 실패합니다.

별도 `Numerical platform checks` 워크플로는 지정된 개발 브랜치 경로가 바뀌면
Linux·macOS·Windows의 설치 wheel에서 집중 검증을 실행합니다. 자체 패키지 4개의
실제 import 파일을 wheel 내용과 대조하고, 빌드된 모든 wheel 해시·정확한 커밋/tree·
수치 라이브러리 버전을 기록합니다. reactive 상태 극한·기존 불변식과 기존 도체
수렴 검사를 두 그룹으로 실행하며 첫 그룹이 실패해도 두 번째 그룹을 실행합니다.
실패는 작업 실패로 남깁니다. 전체 회귀를 보완하는 검사이며 릴리스나 실행 파일의
지원 완료를 뜻하지 않습니다.

`SIPI_NUMERICAL_MESH_OUTPUT`에 새 출력 디렉터리를 지정하면
`tests/sipi/test_crosscheck_conductor_p2.py`가 실제로 푸는 원·세분 진공 메시를
보존합니다. 이 선택적 시험 기록은 메시를 다시 만들지 않고 노드·삼각형·순서 있는
신호 이름·신호 노드 집합·접지 노드를 압축 NPZ로 저장합니다.
`numpy.load(path, allow_pickle=False)`로 읽습니다. 재계산 시
`galerkin.Mesh(nodes, triangles, {})`를 구성하고 저장된 신호·접지 집합을
`sipi.conductor.surface_current_factors`에 전달합니다. 유전체 모델은 포함하지
않습니다. 기존 파일은 덮어쓰지 않으며 JUnit 속성에 파일 SHA-256과 계산한 경계
물리량을 기록합니다. CI는 실패한 경우에도 두 그룹의 원본 XML·환경 JSON·메시를
보존합니다.

`8694e70`의 설치본 집중 검증은 동일한 reactive 상태 220건이 세 운영체제에서
모두 통과했습니다. 도체·참조 7건은 Linux·Windows에서 통과했고 macOS에는 기존
PCB 세분 실패 3건이 남았습니다. 실제 메시 재계산과 한계는
[도체 관측 기록](locales/ko/pages/packages/sipi/conductor.md)을 참고하세요.
이 결과는 선택한 시험과 정확한 해당 커밋의 근거이며 이후 커밋의 전체 회귀
상태를 뜻하지 않습니다.

### 유한 해상도 연구(수동 실행 전용)

모서리 면 유한 해상도 연구는 사례마다 완전한 선로 여섯 개(기본, 더 촘촘한 유전체 메시,
더 촘촘한 패널, 둘 다, 더 넓은 바깥 상자 두 개)를 풀며 러너 한 대에서 사례당 6–60분
걸렸습니다. 이 연구는 `SIPI_RESOLUTION_STUDIES=1`일 때만 정의되고, 검증 워크플로의 수동
실행 전용 작업 `resolution-studies`(`gh workflow run validate.yml --ref <브랜치> -f
resolution_studies=true`)가 Linux·macOS·Windows에서 실행합니다. 평소 분할 실행에서는 각
연구의 기본 선로를 풀어 `tests/sipi/reference_data/resolution_studies/finite-resolution-studies.json`에
연구와 함께 기록한 값을 행렬 상대 1e-9 이내로 재현해야 합니다. 메셔가 정확한 cocircular
동점을 플랫폼마다 다르게 삼각분할할 수 있으므로(기록된 실행에서는 macOS) 기록은 유전체
메시(절점·삼각형의 SHA-256)마다 변형 하나를 둡니다. 변형과 같은 메시는 1e-9 이내로 일치해야
하고, 새 러너 이미지의 삼각분할처럼 어느 변형과도 맞지 않는 메시는 가장 가까운 변형과 행렬
상대 1e-4 이내로 비교합니다. 이 값은 기록된 두 메시 사이 최대 차이(2.2e-5)보다 크고 연구 기준
1%보다 백 배 작습니다. 어느 경로였는지는 JUnit 속성 `resolution_study_reproduction`에 남습니다. 따라서 정확도·수렴 검사는 연구한 해상도의 재현으로 평소 시험에 남고, 연구 판정
기준 자체는 바뀌지 않습니다.

| 모듈 | 연구 시험(사례) | Linux CI 시간 | 판정 기준(연구 작업이 돌 때 확인) | 평소 분할 실행 |
| --- | --- | --- | --- | --- |
| `test_two_ground_harmonic_three_active_corner_face_resolution` | `test_actual_layered_three_signal_finite_comparisons` [0] | 40.0분 | 선로 여섯 개, 전류 풀이 네 번. 모든 비교에서 각 R, L_internal, L_external, C, G, C0 항목이 모든 주파수에서 큰 쪽 크기의 1% 이내 | 기본 선로가 기록을 재현(1e-9) |
| `test_two_ground_harmonic_guard_corner_face_resolution` | `test_actual_layered_two_signals_and_guard_finite_comparisons` [0] | 39.3분 | 같음 | 같음 |
| `test_two_ground_linear_corner_face_resolution` | `test_actual_layered_one_and_two_signal_finite_comparisons` [0], [1] | 5.8, 22.1분 | 같음 | 두 사례 모두 같음 |

`tests/sipi/test_resolution_study_record.py`는 전계 풀이 없이 기록이 모든 사례에 대해 세
플랫폼 모두의 승인된 결과를 담는지, 기록된 모든 사본이 메시 변형에 배정됐는지, 연구 시험이
게이트가 켜졌을 때만 있는지 확인합니다. 연구 작업 후에는 그 JUnit XML(또는 게이트를 켠
Validate 실행의 XML)로 `PYTHONPATH=src python
tests/sipi/reference_data/resolution_studies/generate_finite_resolution_studies.py --junit
<플랫폼>/<시험 집합>=<xml> ... --source "<실행>"`을 실행해 기록을 다시 만듭니다. 생성기는 각
기본 선로를 로컬에서 다시 풀어 자기 메시의 변형과 일치하는지도 요구합니다.

시간 표는 연구 사례를 뺍니다(지금 수집되는 node ID를 `--collected`로 지정). 재현 시험은 자기
모듈 시간에 기록됩니다. 현재 표(`tools/shards/durations-<linux|darwin|win32>.json`, 2026-12-18–12-22
일일 전체 Validate 실행들의 평균)에서 계산하면 설치 시험 집합의 기록 시간은 Linux·macOS·Windows에서
약 545, 593, 730분, 스물네 묶음의 묶음당 평균은 22.7, 24.7, 30.4분입니다. 여기에는 일일 실행만
돌리는 느린 문서 예제 약 12, 11, 18분이 들어 있습니다. 소스 시험 집합이 돌리지 않는 문서 예제를
모두 빼면 약 502, 545, 676분입니다. 이전 수치는 변경 기록에 있습니다.

여러 해상도를 비교하거나 연구를 다른 경로로 다시 실행하던 무거운 시험 다섯 개를 각각 읽고
아래처럼 정했습니다. 시간은 Validate 실행 46099046636(main `b2cbb002`)의 소스/설치본 분이며
Linux, macOS, Windows 순입니다.

| 시험 | 검증 내용 | 시간(분) | 결정 | 지금 평소 시험 |
| --- | --- | --- | --- | --- |
| `test_two_ground_linear_corner_face_line_study.py::test_actual_scalar_sweep_refinement_and_complex_closed_forms` | 변당 패널 32개에서 실제 세 표본 스윕, 표본마다 패널 64·128개에서 R·L·C0를 다시 풀어 이웃 단계가 상대 1% 이내, 모든 단계의 닫힌 형태 특성 임피던스·전파 상수(상대 1e-12), 행 값이 Z0와 같음 | 20/35, 22/21, 45/35 | 나눔. 패널 64·128 세분은 해상도 연구이므로 바꾸지 않은 시험을 `SIPI_RESOLUTION_STUDIES=1`일 때만 실행 | `test_actual_scalar_sweep_closed_forms_and_recorded_base`: 패널 32개에서 같은 스윕·닫힌 형태·값 검사, 그리고 연구와 함께 기록한 표본별 R·L·C0·Z0 재현(`linear-line-study-base.json`, 로컬 86초) |
| `test_two_ground_harmonic_three_active_corner_face_resolution_document.py::test_actual_saved_finite_resolution_receipt` | 기록된 three-active 연구의 선로 여섯 개(같은 입력, 같은 1% 기준)를 `SavedExecutionRequest`로 실행해 완료·승인된 receipt 요구 | 39/29, 33/32, 59/51 | 연구를 한 번 더 실행하는 것이므로 수동 실행 전용. 저장 경로의 완료·실패·불일치·중단·CLI·기록 동작은 같은 모듈에서 전계 없이 이미 검사 | `test_saved_document_runs_the_recorded_study`(전계 없음): 저장 문서의 기본 선로가 기록된 연구의 기본 입력이고 바깥 선로·세분 패널·예산이 연구와 같음. 그 기본 선로는 해상도 모듈이 재현 |
| `test_two_ground_harmonic_guard_corner_face_resolution_document.py::test_actual_saved_finite_resolution_receipt` | guard 연구에 대해 같음 | 25/25, 34/37, 46/30 | 같음 | 같음 |
| `test_two_ground_harmonic_guard_corner_conductor.py::test_real_physical_faces_and_whole_currents_refine_without_floor[0]` | 패널 32·48개에서 물리 면·전체 전류 인자(C0, 면별·전체 부분)가 1% 이내, 모듈 자체 32개 경로가 공유 풀이와 정확히 같음 | 9/15, 12/12, 23/18 | 남김. 이 모듈들의 전류 경로를 실제 전계로 검사하는 유일한 시험(다른 시험은 stub로 공유 풀이를 재사용)이고 재현할 기록이 없음 | 그대로. 시간 검토: 32개 호출이 모듈 fixture의 풀이를 반복하지만 그 반복이 공유 풀이의 정확한 일치 검사이고, 48개 단계가 판정 기준이므로 검사 내용을 바꾸지 않고는 줄일 수 없음 |
| `test_two_ground_harmonic_three_active_corner_conductor.py::test_real_physical_faces_and_whole_currents_refine_without_floor[0]` | 능동 도체 셋에 대해 같음 | 7/10, 30/21, 12/23 | 위와 같이 남김 | 위와 같이 그대로 |

선로 연구 기록은 표본마다 기본 단계를 유전체 메시당 한 번 남깁니다. Linux와 Windows가 한
메시, macOS가 다른 메시입니다(R·L·C0는 경계 패널에서 나오므로 여섯 사본 모두 1.4e-14 이내로
같음). 재현은 모서리 면 연구와 같은 정확(1e-9)·가장 가까운 변형(1e-4) 경로를 따르고
`resolution_study_reproduction`을 기록합니다. 연구 실행 뒤 `PYTHONPATH=src python
tests/sipi/reference_data/resolution_studies/generate_linear_line_study_base.py --junit
<플랫폼>/<시험 집합>=<xml> ... --source "<실행>"`으로 다시 만들며, 생성기는 기본 스윕을 로컬에서
풀어 자기 메시의 변형과 일치하는지도 요구합니다. `resolution-studies` 작업은 저장 문서
receipt 두 개와 선로 연구 세분도 실행합니다.

## 명시적 양면 접지 개발 기능

`dependencies.json`의 공유 리비전은 범용 양면 Laplace 경계 기능을 제공합니다.
금속 법칙·유전체 추출·[저장 선로](locales/ko/pages/packages/sipi/two_ground_panel_line.md)·
[쌍 역산](locales/ko/pages/packages/sipi/two_ground_pair_goal_document.md)·
[제조 공차](locales/ko/pages/packages/sipi/two_ground_pair_study.md)는 SIPI가 소유합니다.
현재 개발 리비전은 로컬 공동 개발 브랜치에만 있을 수 있으므로 해당 패키지 wheel을
명시적으로 빌드합니다. 공유 브랜치가 공개되기 전에는 공개 CI가 이를 가져올 수 있다고
가정하지 않습니다. 기존 계산이 이 방법으로 자동 전환되지 않습니다. 소스·설치본 검증은
명시한 조건과 플랫폼만을 다룹니다.

## 스칼라 메시 길이와 의존 산출물 식별

`dependencies.json`의 개발 기준선은 작은 각도 격자 연산 네 곳에서
스칼라 `math.hypot` 길이를 사용합니다. 해당 연산에서 BLAS의 CPU 경로별
축약 차이를 피하며 기존 좌표, 후보 순서 계약, 메시 설정과 수치 기준은
유지합니다. 두 접지 경계 기능은 외부 galerkin API이고 SIPI는 공유 개별
패키지 wheel을 사용하는 독립 제품입니다.

모든 플랫폼에서 같은 메시를 보장하거나 같은 원 위 삼각분할 문제 및 기존
macOS 도체 사례의 수렴을 해결하는 변경은 아닙니다. 각 소비자는 정확한
의존 산출물을 다시 검증해야 합니다. 선택된 CPU 경로나 브라우저 대조는
전체 회귀나 물리 기준을 대신하지 않습니다. 기록된 커밋으로 공유 wheel을
빌드하고 버전 문자열이 같아도 각 해시를 보존하세요. 로컬 개발 커밋은
패키지 게시나 원격 빌드 가능성의 근거가 아닙니다. 이 의존성 갱신은 기존
메시 fixture, runtime 기준값과 수치 수락 한도를 다시 생성하지 않습니다.

## 고정한 의존 패키지의 짧은 패널 산술

공동 개발 기준은 길이가 다른 패널의 로그 적분에서 이미 수락한 값을 그대로
보존합니다. 기존 32/64점 적분 검사를 실패한 항은 국소 좌표로 다시 계산하며
같은 `1e-12` 기준을 통과해야 합니다. 큰 좌표 원점에서 매우 짧은 타깃의
이동량이 반올림으로 사라지는 일을 피합니다. 기존 솔버 설정, 보간 차수,
패널 분할 방식과 저장 문서 계약은 유지됩니다. 공유 패키지의 독립 검증은
짧은 패널과 긴 패널 한 쌍의 두 소스 순서, 60/80자리 기준 적분 및 기하
불변식을 다룹니다. 이 산술 수정은 새로운 물리 모델, 임의 단면 정확도 또는
추가 플랫폼을 수락하는 근거가 아닙니다.

## 저장 문서의 두 단계 코너 외삽

OpenPhysics `12c97b47`부터 엔진의 아래 접지 코너 풀이는 기본으로 세 단계 외삽
((값(n/2) − 18·값(n) + 32·값(2n)) / 15)을 한다. 두 단계 조합 2·값(2n) − 값(n)은
`extrapolation_stages=2`로 비트 단위 그대로 남아 있다. `sipi.transmission-line/12`와
`sipi.grounded-corner-face-panel-transmission-line/1`은 두 단계로 측정했으므로 SIPI는 두 단계를
명시해 요청한다. `extrapolation_stages`는 `grounded_corner_face_current_factors`와
`grounded_corner_conductor_loss_by_face`의 인자(기본값 2)이며 저장되는 패널 제어가 아니고, 두 문서의
결과는 바이트 단위로 바뀌지 않는다. 이 인자가 없는 엔진은 SIPI가 거부한다.

## 고정한 의존 패키지의 접지면 구간

OpenPhysics `ee736650`(`7175a878` 전의 고정 리비전)은 `sipi.grounded-corner-face-panel-transmission-line/3`이 쓰는
아래 접지면 구간 계산기(`solve_grounded_corner_rectangle_ground_bands`, openphysics#665)와 코너
풀이의 선택적 작업 스레드(`OPENPHYSICS_GALERKIN_THREADS`, 설정하지 않으면 스레드 하나)를 더한다.
이전 고정 리비전 `12c97b47`과 비교해 `sipi.transmission-line/12`와 `/13`(마이크로스트립, `/13`은
결합 쌍도), 코너 면 선로 버전 1(결합 쌍), 상수 패널 면 선로의 R, L, G, C가 바이트 단위로 같으므로
(네 배열의 SHA-256) 저장된 문서와 결과는 바뀌지 않는다.

## 고정한 의존 패키지의 양면 접지 구간

OpenPhysics `7175a878`(`4155d576` 전의 고정 리비전)은 양면 접지 면 패널 선로 버전 2가 쓰는 양면 접지 구간 계산기
(`solve_two_ground_rectangle_ground_bands`, `solve_two_ground_corner_rectangle_ground_bands`,
openphysics#677)를 더한다. `ee736650` 이후 그 밖의 galerkin 변경은 3차원 열 균형 거부 문구뿐이다.
`ee736650`과 비교해 양면 접지 면 패널 선로 버전 1(상수 패널), 양면 접지 코너 면 패널 선로 버전
1(단일·쌍), 아래 접지 코너 면 선로 버전 1(쌍), 상수 패널 아래 접지 면 선로의 R, L, G, C가 바이트
단위로 같으므로(네 배열의 SHA-256) 저장된 문서와 결과는 바뀌지 않는다.

## 고정한 의존 패키지의 층 적층 리더

고정한 OpenPhysics `38b01574`는 [`sipi.stack`](locales/ko/pages/packages/sipi/stack.md)이 부르는 `simcase.stack`과,
그 적층이 읽는 physmat의 구리·알루미늄 온도 표를 더합니다. `668d7a53` 이후의 다른 변경은 엔진 모듈입니다:
SIPI가 부르지 않는 galerkin의 반복 3D 풀이 경로(GMRES, MINRES)와 simcase의 3D 접촉·소성·초탄성 문서 등이며, meshloom 소스는 같습니다.
같은 SIPI 소스로 계산한 SIPI 결과 아홉 가지가 `668d7a53`과 바이트 단위로 같습니다(배열 SHA-256, Linux x86_64,
Python 3.12.3, 한 스레드).
- 마이크로스트립과 결합 마이크로스트립의 C, L
- 4층 비아의 S(비아 모델과 `sipi.via_tm0` 둘 다)
- 비아 문서의 6층 스텁 비아와 보드 위 비아의 S
- 전원면의 손실과 네 전압 강하

저장 문서나 결과는 바뀌지 않습니다.

## 고정한 의존 패키지의 플랫폼 독립 원

고정한 OpenPhysics `51fa5e89`(`38b01574`에서)는 openphysics#907을 담습니다. `meshine.Circle`은 꼭짓점과 원 위로 투영한 점을
플랫폼마다 마지막 비트가 다른 libm의 `sin`, `cos`, `hypot`이 아니라 정수 연산으로 구해 binary64로 한 번, 정확하게 반올림합니다.
Windows에서는 π/4에 가장 가까운 각의 구멍 꼭짓점이 1 ulp 옮겨져, 원형 구멍이 있는 평면 쌍의 네이티브 메시가 Linux·브라우저 메시와
달랐습니다. 이 pin으로 Platform fingerprint(실행 51636341692, 고침에 pin을 둔 가지)는 Linux, macOS, Windows에서 같은 Circle
꼭짓점을, Windows에서 Linux·브라우저와 같은 평면 쌍 메시를 줍니다. Linux에서는 이 고침이 SIPI 메시를 바꾸지 않습니다. 엔진
`38b01574`와 거기에 고침만 더한 엔진으로 잰 결과, 평면 쌍 드라이버 문서, DC 전압 강하 안내, 접지 비아 고리 반지름 셋이 같은 메시
SHA-256과 같은 수치를 줍니다.

이 pin은 `38b01574` 이후 OpenPhysics main의 다른 변경(커밋 2101개)도 함께 가져옵니다. 그 가운데 meshine 세분 변경(다듬기 중에도
최종 메시를 conforming Delaunay로 유지 등)은 그것만으로 SIPI 메시를 바꿉니다(이 경우들에서 절점 수는 같음). 같은 SIPI 소스로
`38b01574`와 비교한 상대 차이(Linux x86_64, Python 3.13.2, NumPy 2.2.5, SciPy 1.14.1, 한 스레드):
- Platform fingerprint의 피복 결합 코플래너 쌍(11253절점): `stable`·`canonical` 순서에서 Z와 ε_eff 최대 3.9e-7
- 평면 쌍 드라이버 문서(4472절점): 가장 낮은 모드 고유값 14개 최대 1.2e-6, 엔진이 더하는 주파수 최대 4.6e-8, S 절대 최대 1.1e-7
- DC 전압 강하 안내(3293절점): 강하와 저항 최대 2.7e-7, 최대 전류 밀도 1.0e-6
- FEM 접지 비아 고리 등가 반지름(비아 4개, 6개, 1개): 최대 8.5e-7

메시 수준의 변화이며 각 결과의 문서화된 정확도보다 훨씬 작습니다. 저장 문서의 스키마는 그대로이고, 저장된 결과는 바이트 단위가
아니라 이 차이 안에서 다시 나옵니다.

## 고정한 의존 패키지의 모드 포트와 주파수 스윕

OpenPhysics `668d7a53`(`38b01574` 전의 고정 리비전)은 `galerkin.maxwell3d`에 호출자가 준 TEM 포트 모드로 구동하는 풀이
(`solve_modal_ports_3d`, `tangential_face_mass_3d`)와 축소 모델 주파수 스윕(`sweep_scattering_3d`)을 더하며,
`sipi.ports3d`가 이를 쓸 수 있습니다. 다른 변경은 SIPI가 부르지 않는 엔진 모듈입니다. `4155d576` 대비
마이크로스트립과 결합 마이크로스트립의 C, L, 비아 문서의 4층 비아(비아 모델과 `sipi.via_tm0` 둘 다)·6층 스텁
비아·보드 위 비아의 S가 바이트 단위로 같습니다(배열 SHA-256, Linux x86_64, Python 3.13, NumPy 2.5.5,
SciPy 1.18.1). 저장 문서나 결과는 바뀌지 않습니다.

## 고정한 의존 패키지의 축대칭 전자기 문서

OpenPhysics `4155d576`(`668d7a53` 전의 고정 리비전)은 `sipi.via_tm0`가 `simcase.run`으로 쓰는 simcase 문서 종류
`em.tm0_axisymmetric`와 `em.eddy_current_axisymmetric`(openphysics#719)를 더한다(simcase는 통합 전용
의존 패키지로 남고, TM0 비아를 풀 때만 가져온다). SIPI가 부르지 않는 엔진 모듈도 더하며, 선택자가 아무것도
가리키지 않는 메시 제어를 거부한다. `7175a878`과 비교해 마이크로스트립과 결합 마이크로스트립의 C, L, 비아
문서의 4층 비아·6층 스텁 비아·보드 위 비아의 S가 바이트 단위로 같으므로(배열의 SHA-256) 저장된 문서와 결과는
바뀌지 않는다.

## 고정한 의존 패키지의 아래 접지 코너 풀이 시간

공유 리비전 OpenPhysics `45aaaaf9`(그리고 두 단계 경로가 같은 코드인 고정 리비전 `12c97b47`)는 버전 12 기본값 뒤의 아래 접지 코너 풀이를 이전
시간의 0.55 ~ 0.65배에 비트 단위로 같은 결과로 계산한다. 외삽의 두 단계가 평활 상 커널을 다시 쓰고,
상수 반공간 구적의 두 차수가 한 번에 계산되며, 잔차 합은 `math.fsum`에 Python float를 넘긴다.
SIPI의 결과, 문서, 기준값, 참조는 바뀌지 않으며, [기본 선로](packages/sipi/default_line.md) 표의 버전 12
시간은 이 리비전으로 다시 쟀다.

## 고정한 의존 패키지의 벽 거리 패널 상자

고정한 공유 리비전은 옆·윗벽에 자신의 크기보다 가까운 패널 도체 군집을 더는 거부하지 않는다.
아래 접지·두 접지 해법 모두 이런 군집은 벽·평면 영상까지의 거리보다 넓지 않은 상자에서 같은 1e-10
검사로 보간하고, 상자가 256개를 넘으면 필드 계산 전에 거부한다. 전에 허용되던 군집은 결과가 비트
단위로 같다. 패널 진단은 상자를 쓴 경우에만 `smooth_interpolation_boxes`를 더한다. 시험의 벽 근접
실행 선로에서 panel C0와 독립 P2 부피 해의 차이는 저장된 731노드 메시에서 4.4e-4, 3076노드 기본
메시에서 5.8e-5였다.

## 고정한 의존 패키지의 두 접지 보간 상자

고정한 공유 리비전은 두 접지 패널 해법의 단일 상자 보간 검사가 실패하면 같은 설정과 1e-10
한도로 평면 거리 기준 상자에서 한 번 다시 검사한다. 전에 통과하던 입력은 결과가 비트 단위로
같고, 거절되던 결합·적층·broadside stripline이 계산된다. SIPI 두 접지 전류 진단은 이 재검사를
쓴 경우에만 `smooth_interpolation_boxes`와 `single_box_matrix_error`를 더하므로 이전 출력의
키는 그대로다.

## 고정한 의존 패키지의 단위·이름 변경

고정한 공유 리비전은 기존 공유 개발 브랜치에 단위·이름 배치 L2·L3가 들어간
OpenPhysics main을 병합한 것이다. 이전 공유 커밋과 SIPI의 이전 고정 커밋은 모두
조상으로 남는다. SIPI는 조립·풀이 커널(`assemble_stiffness`, `assemble_mass`,
`assemble_load`, `solve_dirichlet`, 3D 강성·모서리 행렬)을 `galerkin.kernels`에서
가져온다. IR drop 풀이는 SI 인자 이름을 쓰고 각 싱크를 들어오는 전류 밀도, 즉 이전
나가는 값의 정확한 부호 반전으로 넘긴다. galerkin 정전용량 교차 검사는
`relative_permittivity`를 넘긴다. SIPI 계산 공개 이름·입력·결과는 바뀌지 않는다. 형상 어댑터 `to_geometry_v1`만 고정한 simcase가 읽는 형식 0.3 부분을 쓴다([개요](locales/ko/pages/packages/sipi/overview.md)).

이전·새 고정 wheel에서 예제 스크립트 16개의 출력은 바이트 단위로 같았고 시험 수집
node ID도 같았다. 저장된 scikit-fem 비교 스크립트는 기록된 해시를 유지하며 기록된
제품 커밋에서 실행한다. 이 의존 갱신은 새 물리 모델·플랫폼·게시 패키지를 수락하는
근거가 아니다.
