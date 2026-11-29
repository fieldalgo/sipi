# 출시 준비 상태와 점검표

[English](release.md)

SIPI의 출시 경로는 세 가지이며 같은 엔진과 같은 JSON 문서를 씁니다: PyPI의 `sipi`
배포판(파이썬 패키지와 `sipi` 명령), `sipi.fieldalgo.com`용 정적 브라우저 번들,
설치 없는 Windows x64 실행 파일입니다. 아직 어느 것도 출시되지 않았습니다. 이 문서는
준비된 것, 남은 것, 유지보수자가 따를 절차를 적습니다. 이 저장소의 어떤 것도 스스로
패키지를 게시하거나 태그·릴리스를 만들거나 사이트를 배포하거나 DNS를 바꾸지 않습니다.
아래의 그런 단계는 모두 유지보수자가 직접 합니다.

## 준비 상태

이 문서를 추가한 브랜치 기준(main `8f08849`, 엔진 고정점 openphysics `96aad05f`).
**됨**: 갖춰져 있고 확인함. **지금 고칠 수 있음**: 아무것도 게시하지 않고 이 저장소에서
바꿀 수 있음. **외부**: 유지보수자 결정, 계정 또는 제3자가 필요함.

### PyPI 배포판 `sipi`

| 항목 | 상태 | 내용 |
| --- | --- | --- |
| 프로젝트 이름 | 됨 | `sipi`, `galerkin`, `meshine`은 FieldAlgo가 PyPI에 0.0.1 자리표시 릴리스로 확보해 두었습니다. 현재 요구 범위 `>=0.0.2`는 그 자리표시를 제외합니다. |
| 메타데이터 | 됨 | PEP 639 `License-Expression: Apache-2.0`, `License-File` LICENSE·NOTICE, `Requires-Python >=3.12`, 분류자, `sipi` 진입점, 키워드, Documentation·Changelog URL. sdist와 wheel 모두 `twine check --strict` 통과. |
| PyPI 설명 | 됨 | README 링크를 절대 주소로 바꿔 PyPI에서도 열립니다(`tools/check_release.py`가 상대 링크를 거절). |
| 라이선스·NOTICE | 됨 | wheel(`dist-info/licenses/`)과 sdist 최상위에 바이트 단위로 같은 LICENSE·NOTICE. wheel의 `sipi/_workbench/ui/notices.txt`에 LICENSE, NOTICE, `workbench/PYTHON_NOTICES.md`가 들어 있습니다. |
| wheel 내용 | 됨 | 순수 `py3-none-any`, `sipi/`와 그 `dist-info`만: `sipi/` 아래 파일 309개(그중 24개가 로컬 workbench), 시험·바이트코드 없음. |
| sdist 내용 | 됨 | `src/sipi`, wheel이 복사하는 workbench 파일, `tests/sipi/reference_data` 아래 기준 데이터 5개, 빌드 파일, LICENSE, NOTICE, README. `.github`·`.validation`·`.git` 없음. |
| 설치본 검사 | 됨 | wheel과 고정 커밋으로 만든 엔진 wheel을 체크아웃 밖 새 환경에 설치해 `tests/wheel/test_sipi_wheel.py` 통과. 전체 설치본 시험은 Validate에서 `tools/check_installed.py`로 실행합니다. |
| 출시 규칙 | 됨 | `tools/check_release.py`(시험은 `tools/tests/test_check_release.py`). |
| 출시 워크플로 | 됨(초안) | `.github/workflows/release.yml`: 이미 있는 태그로 수동 실행만, 빌드·검사 후 검토용 산출물을 올립니다. 게시 작업은 꺼져 있습니다. |
| wheel 재현성 | 됨 | 같은 `SOURCE_DATE_EPOCH`로 두 번 빌드한 wheel의 SHA-256이 같았습니다. |
| sdist 재현성 | 지금 고칠 수 있음 | 같은 트리의 sdist 두 개가 다릅니다(아카이브 시각). 올리는 sdist의 해시를 기록하며, 바이트 재현성은 주장하지 않습니다. |
| 파이썬 버전 | 지금 고칠 수 있음 | Validate는 CPython 3.12만 실행하므로 3.12만 표기합니다. Validate가 3.13을 돌린 뒤 3.13 분류자를 더합니다. |
| 엔진 요구 | 외부 | wheel은 아직 `galerkin>=0.0.2,<0.2`, `meshine>=0.0.2,<0.2`로, 고정 커밋으로 만든 개발 wheel에 맞춰져 있습니다. 출시에는 게시된 엔진 버전이 필요합니다. [엔진 요구](#엔진-요구) 참고. |
| 게시 엔진 회귀 | 외부 | 엔진 게시 후 Linux·macOS·Windows에서 게시 wheel로 전체 회귀가 통과해야 합니다. |
| 게시 | 외부 | `fieldalgo/sipi`·`release.yml`용 PyPI trusted publisher, 필수 검토자가 있는 GitHub `pypi` 환경, 검토한 게시 액션의 커밋 고정, 2단계 인증을 켠 유지보수자 계정. |
| 버전·저자 | 외부 | 첫 버전 번호(현재 `0.1.0`), PyPI에 표시할 저자·유지보수자(`pyproject.toml`은 Yongha Kim, 확보용 자리표시는 FieldAlgo), 0.0.1 자리표시 처리(유지 또는 yank). |

### 정적 브라우저 번들

| 항목 | 상태 | 내용 |
| --- | --- | --- |
| 스테이징 | 됨 | `workbench/packaging/browser.py`가 UI, Pyodide 0.29.5(아카이브 SHA-256), Pyodide lock의 numpy/scipy/shapely(각 lock SHA-256), 정확한 고정점의 깨끗한 체크아웃으로 만든 순수 galerkin/meshine/sipi wheel을 모읍니다. 현재 `engine-ref.txt`로 실행하면 파일 36개, 34.3 MB이고 가장 큰 파일은 16.4 MB SciPy wheel입니다. |
| 다운로드 무결성 | 됨 | 모든 다운로드를 해시로 고정했습니다. Pyodide·CPython 라이선스 문서와 array-api-compat wheel은 전에는 고정 없이(마지막은 실시간 PyPI 색인에서) 받았습니다. |
| 실행 시 무결성 | 됨 | Worker가 `runtime-manifest.json`의 모든 파일을 불러오기 전에 크기와 SHA-256을 확인합니다. |
| 고지 | 됨 | 모든 wheel의 상류 고지와 검토한 보충 고지(`workbench/packaging/notices/manifest.json`, 해시 확인). |
| 엔진 참조 | 지금 고칠 수 있음 | `workbench/packaging/engine-ref.txt`가 main보다 오래된 sipi `bcff695`를 가리킵니다. 출시 때는 출시 커밋을 가리켜야 하고, 그 커밋의 `dependencies.json`이 엔진을 정합니다. |
| manifest 신뢰 | 지금 고칠 수 있음 | manifest는 같은 출처에서 왔다는 것만으로 믿습니다. 페이지에 SHA-256을 고정하거나 버전 경로의 불변 파일로 두면 바뀐 manifest를 알아챌 수 있습니다. |
| CI 빌드 | 지금 고칠 수 있음 | 브라우저 번들을 만드는 워크플로가 없습니다. `workbench/README.md`의 node/Chromium 브라우저 검사는 로컬에서 돌립니다. |
| 출시 상태 | 외부 | manifest가 `local validation candidate`, `redistribution_review: incomplete`입니다. Pyodide 런타임(MPL-2.0)과 그 패키지의 네이티브 라이브러리(GEOS LGPL-2.1 포함) 재배포 검토 완료는 유지보수자·법무 결정입니다. |
| 호스팅 | 외부 | `sipi.fieldalgo.com`의 정적 호스트, TLS, DNS. `.wasm`에 `application/wasm`, 파일당 16.4 MB 이상 허용, 캐시 규칙(버전 경로는 불변, `index.html`과 manifest는 재검증), Worker와 WebAssembly 컴파일을 허용하는 Content-Security-Policy, 분석 도구 사용 여부. |

### Windows 단일 실행 파일

| 항목 | 상태 | 내용 |
| --- | --- | --- |
| 빌드 | 됨 | `workbench/packaging/windows.py`: CPython 3.13.17, Visual Studio 2022, `requirements-windows.txt`로 고정한 빌드 도구의 Nuitka onefile. 동결 전에 1차 wheel을 바이트 단위로 감사하고 inventory와 컴파일 보고서를 남깁니다. |
| 스모크 | 됨 | `workbench/packaging/smoke.py`가 실제 실행 파일의 시작, 계산, 과대 요청 거절, 종료, 정리를 잽니다. |
| CI | 됨 | `workbench-candidate.yml`이 `windows-2022`에서 빌드·스모크하고 보고서만 올립니다(실행 파일 없음). 이제 수동 실행도 있어 main을 확인할 수 있습니다. |
| 버전 리소스 | 됨 | 파일·제품 버전을 고정 문자열 대신 동결하는 sipi wheel에서 가져옵니다(`0.1.0` → `0.1.0.0`). |
| 고지 | 됨 | CPython, Nuitka의 zstd, 런타임 wheel 고지와 보충 고지가 실행 파일 안 `ui/notices.txt`에 들어갑니다. |
| 재현성 | 지금 고칠 수 있음 | 두 빌드를 비교한 적이 없습니다. 서명한 빌드의 실행 파일 해시를 기록하며, 바이트 재현성은 주장하지 않습니다. |
| 엔진 참조 | 지금 고칠 수 있음 | 브라우저 번들과 같은 `engine-ref.txt`. |
| 코드 서명 | 외부 | Authenticode 인증서(조직 검증 또는 확장 검증), 키 보관 위치(하드웨어 토큰 또는 서명 서비스), 타임스탬프 서버, SmartScreen 평판. |
| 배포 | 외부 | 내려받는 곳(GitHub Releases 또는 웹사이트), 지원 Windows 버전, 동봉 네이티브 파일(OpenBLAS, Microsoft C 런타임 등 `inventory.json` 목록)의 재배포 검토. |

## 버전과 변경기록

- 출시마다 SIPI 버전 하나를 PyPI 배포판, 브라우저 번들, 실행 파일이 함께 씁니다.
  `pyproject.toml`과 `sipi.__version__`은 같아야 합니다(`tools/check_release.py`와
  설치본 wheel 시험이 확인).
- 버전은 PEP 440 `MAJOR.MINOR.PATCH`, 사전 출시는 `aN`·`bN`·`rcN`. 주 버전이 0인
  동안 기본 동작 변경, 공개 이름 제거, 저장 문서 거절이 있는 출시는 MINOR를,
  나머지는 PATCH를 올립니다.
- 저장 JSON 스키마 버전(예: `sipi.template-section/2`)은 패키지 버전과 따로 움직이며
  문서 계약이 바뀔 때만 바뀝니다.
- 출시 사이에는 다음 계획 버전을 유지합니다. 개발 빌드는 버전이 아니라 커밋과 wheel
  SHA-256으로 식별합니다.
- 새 CHANGELOG 항목은 맨 위 `## Unreleased` 아래에 영어·한국어로 적습니다. 출시 때
  유지보수자가 그 제목을 `## X.Y.Z - YYYY-MM-DD`로 바꾸고 위에 빈 `## Unreleased`를
  새로 둡니다. `tools/check_release.py --release`는 `## X.Y.Z` 제목을 요구합니다.
- 출시 태그는 Validate가 통과한 main 커밋의 주석 태그 `vX.Y.Z`입니다. 유지보수자만
  만들며, 태그를 만드는 워크플로는 없습니다.

## 엔진 요구

개발 중에는 `dependencies.json`이 CI가 galerkin·meshine을 빌드할 openphysics 커밋을
가리키고 `published_release_compatibility`는 문자열 `"not yet verified"`입니다. 출시는
게시된 엔진 버전에 의존합니다:

1. galerkin과 meshine을 고정 커밋이 주는 것을 모두 담은 커밋(보통 고정 커밋 그 자체)에서
   게시합니다.
2. 확인한 버전을 `dependencies.json`에 적고 `development_source`는 유지합니다:

   ```json
   "published_release_compatibility": {
     "galerkin": {"requirement": ">=0.1.0,<0.2", "verified": "0.1.0"},
     "meshine": {"requirement": ">=0.1.0,<0.2", "verified": "0.1.0"}
   }
   ```

3. `pyproject.toml`에 같은 지정자를 둡니다(`galerkin>=0.1.0,<0.2`). 하한은 확인한
   버전, 상한은 다음 minor 버전입니다. 0.x 엔진 출시는 API가 바뀔 수 있기 때문입니다.
4. 게시 wheel로 전체 회귀를 Linux·macOS·Windows에서 돌립니다(`pip download
   galerkin==0.1.0 meshine==0.1.0 --no-deps` 후 그 wheel과 맞는 simcase wheel로
   `tools/check_installed.py`). 게시 wheel 해시를 기록한 커밋으로 만든 wheel과 비교합니다.
5. 그러면 `tools/check_release.py --release`가 wheel의 `Requires-Dist`가 기록한 요구와
   같은지 확인합니다.

## 점검표: PyPI

1. 엔진 요구 완료(위).
2. 버전과 CHANGELOG 제목을 정하고, README와 문서가 출시 내용을 설명하는지 확인.
3. 깨끗한 트리에서 로컬로:

   ```sh
   SOURCE_DATE_EPOCH=$(git log -1 --format=%ct) python -m build --no-isolation --outdir dist .
   python tools/check_release.py --dist dist --tag vX.Y.Z --release
   python -m twine check --strict dist/*
   ```

   wheel을 새 환경에 설치하고 `tests/wheel/test_sipi_wheel.py`를 체크아웃 밖으로
   복사해 `PYTHONPATH` 없이 실행합니다.
4. 출시 커밋에서 Validate 통과 후 main에 병합.
5. 유지보수자가 주석 태그 `vX.Y.Z` 생성.
6. 유지보수자가 그 태그로 **Release (draft)**를 실행하고 올라온 `release-check.json`,
   `SHA256SUMS`, 설치본 `pip freeze`를 검토.
7. 게시(켠 뒤): `pypi` 환경 승인. 그 전에는 검토한 산출물을 유지보수자 계정으로 직접
   올립니다.
8. 게시 후: Linux·macOS·Windows 새 환경에서 `pip install sipi==X.Y.Z`, 설치본 wheel
   시험 실행, 해시 기록.

## 점검표: 브라우저 번들

1. `engine-ref.txt`가 출시 커밋을 가리킴.
2. 깨끗한 체크아웃으로 새 디렉터리에 스테이징:
   `python workbench/packaging/browser.py --engine ENGINE --shared SHARED --output OUT`.
3. `workbench/README.md`의 브라우저 검사를 `OUT`에 대해 실행.
4. 재배포 검토를 마치고 manifest 상태를 그에 맞게 변경.
5. 유지보수자가 정한 호스트에 `OUT`을 그대로 올리고 manifest SHA-256과
   `staged_bytes`를 기록.

## 점검표: Windows 실행 파일

1. `engine-ref.txt`가 출시 커밋을 가리킴.
2. 출시 커밋에서 **Workbench candidate**를 수동 실행하고 보고서 검토.
3. 검토된 Windows 빌드 장비에서 `workbench/packaging/windows.py`로 빌드, `smoke.py`
   실행, `inventory.json` 보관.
4. 조직 인증서와 타임스탬프로 서명하고 서명된 해시 기록.
5. 유지보수자가 정한 곳에 `notices.txt`, 해시와 함께 게시.
