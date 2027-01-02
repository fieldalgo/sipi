# 출시 준비 상태와 점검표

[English](release.md)

SIPI의 출시 경로는 세 가지이며 같은 엔진과 같은 JSON 문서를 씁니다: PyPI의 `sipi`
배포판(파이썬 패키지와 `sipi` 명령), `sipi.fieldalgo.com`용 정적 브라우저 번들,
설치 없는 Windows x64 실행 파일입니다. **다음 SIPI 제품 출시 버전은 0.0.3입니다**([출시 준비](#003-버전-출시-준비)). 이 저장소는 0.0.2를 게시하지 않았지만, 다른 곳에서 만든 `sipi` 0.0.2가 PyPI에 있습니다([프로젝트 이름](#pypi-배포판-sipi)).
이 문서는 준비 상태의 근거, 남은 작업과
유지보수자가 따를 절차를 적습니다. 아래의 패키지 게시,
태그·릴리스 생성, 계산 앱 호스팅과 DNS 변경은 유지보수자가 직접 진행합니다.
별도의 [문서 공개 워크플로](documentation.ko.md#공개-방식-pages와-제품-웹사이트)는
릴리스 게시 또는 수동 실행 시 정확히 같은 커밋의 검증이 성공했으면 GitHub
Pages를 배포할 수 있습니다. 위의 세 제품 배포판을 출시하는 작업은 아닙니다.

## 준비 상태

기술 빌드 목록은 이 문서를 추가한 브랜치(main `8f08849`, 엔진 고정점 openphysics
`96aad05f`)에서 기록했습니다. 현재 호스팅 주소는 아래 표에 있습니다.
**됨**: 갖춰져 있고 확인함. **지금 고칠 수 있음**: 아무것도 게시하지 않고 이 저장소에서
바꿀 수 있음. **외부**: 유지보수자 결정, 계정 또는 제3자가 필요함.

### PyPI 배포판 `sipi`

| 항목 | 상태 | 내용 |
| --- | --- | --- |
| 프로젝트 이름 | 외부 | `sipi`, `galerkin`, `meshine`은 PyPI에 0.0.1 자리표시 릴리스로 확보해 두었습니다. 2026-12-31(06:45 UTC)에 세 패키지의 0.0.2가 OpenPhysics 저장소(태그 `v0.0.2` = openphysics `c664cda3`)에서 올라갔습니다. 그 `sipi` 0.0.2는 이 저장소가 아니라 OpenPhysics의 `packages/sipi` 사본입니다: 모듈 21개, `sipi` 명령 없음, `galerkin==0.0.2`. OpenPhysics는 `sipi>=0.0.2,<0.1`을 요구하므로, 이 저장소에서 `sipi` 0.0.3을 게시하면 새 OpenPhysics 설치에도 들어갑니다. 이제 두 저장소가 한 프로젝트 이름으로 게시하며, 어느 쪽이 `sipi`를 게시할지는 유지보수자가 정합니다(PyPI에서 확인, 2027-01-02). |
| 메타데이터 | 됨 | PEP 639 `License-Expression: Apache-2.0`, `License-File` LICENSE·NOTICE, `Requires-Python >=3.12`, 분류자, `sipi` 진입점, 키워드, Documentation·Changelog URL. sdist와 wheel 모두 `twine check --strict` 통과. |
| PyPI 설명 | 됨 | README 링크를 절대 주소로 바꿔 PyPI에서도 열립니다(`tools/check_release.py`가 상대 링크를 거절). |
| 라이선스·NOTICE | 됨 | wheel(`dist-info/licenses/`)과 sdist 최상위에 바이트 단위로 같은 LICENSE·NOTICE. wheel의 `sipi/_workbench/ui/notices.txt`에 LICENSE, NOTICE, `workbench/PYTHON_NOTICES.md`가 들어 있습니다. |
| wheel 내용 | 됨 | 순수 `py3-none-any`, `sipi/`와 그 `dist-info`만: `sipi/` 아래 파일 383개(그중 54개가 로컬 workbench, 0.0.3 출시 커밋), 시험·바이트코드 없음. |
| sdist 내용 | 됨 | `src/sipi`, wheel이 복사하는 workbench 파일, `tests/sipi/reference_data` 아래 기준 데이터 5개, 빌드 파일, LICENSE, NOTICE, README. `.github`·`.validation`·`.git` 없음. |
| 설치본 검사 | 됨 | wheel과 고정 커밋으로 만든 엔진 wheel을 체크아웃 밖 새 환경에 설치해 `tests/wheel/test_sipi_wheel.py` 통과. 전체 설치본 시험은 Validate에서 `tools/check_installed.py`로 실행합니다. |
| 출시 규칙 | 됨 | `tools/check_release.py`(시험은 `tools/tests/test_check_release.py`). |
| 출시 워크플로 | 됨(초안) | `.github/workflows/release.yml`: 이미 있는 태그로 수동 실행만, 빌드·검사 후 검토용 산출물을 올립니다. 게시 작업은 꺼져 있습니다. |
| wheel 재현성 | 됨 | 같은 `SOURCE_DATE_EPOCH`로 두 번 빌드한 wheel의 SHA-256이 같았습니다. |
| sdist 재현성 | 지금 고칠 수 있음 | 같은 트리의 sdist 두 개가 다릅니다(아카이브 시각). 올리는 sdist의 해시를 기록하며, 바이트 재현성은 주장하지 않습니다. |
| 파이썬 버전 | 지금 고칠 수 있음 | Validate는 CPython 3.12만 실행하므로 3.12만 표기합니다. Validate가 3.13을 돌린 뒤 3.13 분류자를 더합니다. |
| 엔진 요구 | 외부 | wheel은 `galerkin>=0.0.2,<0.2`, `meshine>=0.0.2,<0.2`를 요구합니다. 게시된 galerkin·meshine 0.0.2(2026-12-31)는 이를 만족하지만, 고정 커밋 `51fa5e89`의 후손인 openphysics `c664cda3`에서 만들었고 둘 사이에 `packages/galerkin`·`packages/meshine` 커밋이 489개 있습니다. SIPI는 고정 커밋으로만 시험했고 `dependencies.json`에는 검증한 게시 버전이 없습니다. [엔진 요구](#엔진-요구) 참고. |
| 게시 엔진 회귀 | 외부 | 게시된 galerkin·meshine 0.0.2 wheel로 Linux·macOS·Windows 전체 회귀를 아직 돌리지 않았습니다. |
| 게시 | 외부 | `fieldalgo/sipi`·`release.yml`용 PyPI trusted publisher, 필수 검토자가 있는 GitHub `pypi` 환경, 검토한 게시 액션의 커밋 고정, 2단계 인증을 켠 유지보수자 계정. |
| 저자와 자리표시 | 외부 | 세 패키지의 0.0.2는 `pyproject.toml`과 같이 저자를 Yongha Kim으로 보입니다. 0.0.1 자리표시의 설명은 FieldAlgo를 적습니다. 0.0.1 자리표시 처리(유지 또는 yank)는 정하지 않았습니다. |

### 정적 브라우저 번들

| 항목 | 상태 | 내용 |
| --- | --- | --- |
| 스테이징 | 됨 | `workbench/packaging/browser.py`가 UI, Pyodide 0.29.5(아카이브 SHA-256), Pyodide lock의 numpy/scipy/shapely(각 lock SHA-256), 정확한 고정점의 깨끗한 체크아웃으로 만든 순수 galerkin/meshine/sipi wheel을 모읍니다. 아래에 기록한 과거 번들은 파일 36개, 34.3 MB였고 가장 큰 파일은 16.4 MB SciPy wheel이었습니다. |
| 다운로드 무결성 | 됨 | 모든 다운로드를 해시로 고정했습니다. Pyodide·CPython 라이선스 문서와 array-api-compat wheel은 전에는 고정 없이(마지막은 실시간 PyPI 색인에서) 받았습니다. |
| 실행 시 무결성 | 됨 | Worker가 `runtime-manifest.json`의 모든 파일을 불러오기 전에 크기와 SHA-256을 확인합니다. |
| 고지 | 됨 | 모든 wheel의 상류 고지와 검토한 보충 고지(`workbench/packaging/notices/manifest.json`, 해시 확인). |
| 엔진 참조 | 지금 고칠 수 있음 | 기본 SIPI 패키징 커밋은 [engine-ref.txt](../workbench/packaging/engine-ref.txt)에 기록되어 있습니다. 출시 때는 출시 커밋을 가리켜야 하고, 그 커밋의 `dependencies.json`이 엔진을 정합니다. |
| manifest 신뢰 | 지금 고칠 수 있음 | manifest는 같은 출처에서 왔다는 것만으로 믿습니다. 페이지에 SHA-256을 고정하거나 버전 경로의 불변 파일로 두면 바뀐 manifest를 알아챌 수 있습니다. |
| CI 빌드 | 지금 고칠 수 있음 | 브라우저 번들을 만드는 워크플로가 없습니다. `workbench/README.md`의 node/Chromium 브라우저 검사는 로컬에서 돌립니다. |
| 출시 상태 | 외부 | manifest가 `local validation candidate`입니다. `redistribution_review`에는 검토한 digest의 번들에만 내부 검토 문구(법무 검토 아님)가, 다른 번들에는 `incomplete; internal validation only`가 들어갑니다([0.0.3 버전](#003-버전-출시-준비)). 유지보수자는 2027-01-01에 Pyodide 런타임(MPL-2.0)과 그 패키지의 네이티브 라이브러리(GEOS LGPL-2.1 포함)에 대한 그 내부 검토를 별도 법무 검토 없이 0.0.3 브라우저 번들에 쓰기로 정했습니다. 법적 확인은 아닙니다. 사실과 선택지는 [재배포 검토 자료](#재배포-검토-자료-브라우저-번들)에 있습니다. |
| 호스팅 | 사용 가능 | [웹 계산기](https://sipi.fieldalgo.com/calculator/?lang=ko#/impedance/catalog)를 열 수 있습니다. [빌드 보고서](https://sipi.fieldalgo.com/calculator/build-report.json)에 배포된 앱, 엔진 커밋과 Pyodide 런타임이 기록되어 있습니다. |

### Windows 단일 실행 파일

| 항목 | 상태 | 내용 |
| --- | --- | --- |
| 빌드 | 됨 | `workbench/packaging/windows.py`: CPython 3.13.17, Visual Studio 2022, `requirements-windows.txt`로 고정한 빌드 도구의 Nuitka onefile. 동결 전에 1차 wheel을 바이트 단위로 감사하고 inventory와 컴파일 보고서를 남깁니다. |
| 스모크 | 됨 | `workbench/packaging/smoke.py`가 실제 실행 파일의 시작, 계산, 과대 요청 거절, 종료, 정리를 잽니다. |
| CI | 됨 | `workbench-candidate.yml`은 `windows-2022`에서 서로 독립된 작업 두 개를 돌립니다: `tests`(독립 비교 도구를 쓴 Windows adapter 수락 시험, 제한 150분)와 `build`(실행 파일 빌드·스모크, 제한 240분). 각 작업은 자기 보고서만 올리고(실행 파일 없음), 수동 실행도 있습니다. 이 워크플로는 `engine-ref.txt`의 커밋을 빌드하고, 그 커밋의 `dependencies.json`이 실행한 커밋의 openphysics 커밋을 고정하는지 확인합니다. `engine-ref.txt`는 0.0.3 출시 커밋 `524a466`을 가리키고 그 고정 `51fa5e8`은 main의 고정과 같으므로, main에서 실행하면 이 확인을 통과합니다. 나중에 고정이 바뀌면 `engine-ref.txt`가 새 고정의 커밋을 가리킬 때까지 실패합니다. 빌드와 시험이 제한 150분의 한 작업이던 run 53090487439는 C 컴파일 중 그 제한에 걸려 취소되었습니다. 나눈 워크플로의 run 53261113572(main `f34cc39`의 트리, 엔진 `524a466`, 공유 `51fa5e8`)는 두 작업 모두 통과했습니다. `tests`는 adapter 시험 2,068개를 건너뛴 것 없이 통과했고(70분), `build`는 `FieldAlgo-SIPI.exe`(63,064,064바이트, 파일 버전 0.0.3.0, SHA-256 `c38675ca5743fe01f07aaa382db07e274b4dadecd2b61534766a0dc6abb71e25`)를 98분에 빌드했으며 스모크는 2분에 통과했습니다: 시작 3.97초, 템플릿 10개·폭 목표·비대칭 쌍·저장된 분석·3D 정전용량·기록 실행, 지나치게 큰 요청 세 번에 413, 종료 코드 0과 남은 임시 파일 없음, `--allow-native-code`는 종료 코드 1과 문서에 적힌 이유로 거부. 실행 파일은 올리지 않았고 남기지 않았습니다. 스모크는 격리된 네트워크와 대화형 데스크톱 사용을 다루지 않으며, 서명·Windows 재배포 검토·빌드 재현성은 남아 있습니다. |
| 버전 리소스 | 됨 | 파일·제품 버전을 고정 문자열 대신 동결하는 sipi wheel에서 가져옵니다. `0.0.3` wheel은 `0.0.3.0`이 됩니다. |
| 고지 | 됨 | CPython, Nuitka의 zstd, 런타임 wheel 고지와 보충 고지가 실행 파일 안 `ui/notices.txt`에 들어갑니다. |
| 재현성 | 지금 고칠 수 있음 | 두 빌드를 비교한 적이 없습니다. 서명한 빌드의 실행 파일 해시를 기록하며, 바이트 재현성은 주장하지 않습니다. |
| 엔진 참조 | 지금 고칠 수 있음 | 브라우저 번들과 같은 [engine-ref.txt](../workbench/packaging/engine-ref.txt)를 사용합니다. |
| 코드 서명 | 외부 | Authenticode 인증서(조직 검증 또는 확장 검증), 키 보관 위치(하드웨어 토큰 또는 서명 서비스), 타임스탬프 서버, SmartScreen 평판. |
| 배포 | 외부 | 내려받는 곳(GitHub Releases 또는 웹사이트), 지원 Windows 버전, 동봉 네이티브 파일(OpenBLAS, Microsoft C 런타임 등 `inventory.json` 목록)의 재배포 검토. |

## 재배포 검토 자료 (브라우저 번들)

이 절은 브라우저 번들의 재배포 검토를 위한 사실을 모읍니다. 법률 자문이 아니며 법률
결론을 내리지 않습니다. 유지보수자는 2027-01-01에 별도 법무 검토 없이 내부 검토를 0.0.3
브라우저 번들에 쓰기로 정했습니다. `browser.py`는 검토한 digest에 그 문구를 쓰고
([0.0.3 버전](#003-버전-출시-준비)), 다른 번들의 `redistribution_review`는 `incomplete`로 둡니다. 정할 사항은
[유지보수자에게 묻는 질문](#유지보수자에게-묻는-질문)에 있습니다.

**측정한 번들.** Pyodide 0.29.5, `engine-ref.txt` sipi `bcff695`와 그 공유 커밋
openphysics `e7526cd`로 `workbench/packaging/browser.py`를 실행했습니다. 정적 사이트 빌드
(`workbench/packaging/static_site.py`, `THIRD-PARTY.json`)는 같은 파일의 경로·SHA-256·
크기·출처를 `runtime-manifest.json`에서 그대로 옮깁니다. 제3자 파일은 해시로 고정되어
있으므로 같은 고정점의 정적 사이트도 같은 바이트를 담습니다. 라이선스 문서는 패키지
색인이 아니라 표에 적은 파일에서 읽었습니다.

아래 구성요소 버전, 파일 이름과 해시는 당시 번들을 식별합니다.

### 구성요소

| 구성요소 | 버전 | 배포 형태 (바이트, SHA-256 앞부분) | 라이선스, 출처 | 고지 | 소스 |
| --- | --- | --- | --- | --- | --- |
| Pyodide 런타임 | 0.29.5 | `runtime/pyodide.js` (18,597, `7f832a35`), `pyodide.asm.js` (1,074,322, `356c42f6`), `pyodide.asm.wasm` (8,647,684, `54309a5a`), `pyodide-lock.json` (122,027, `14d2c2db`), npm 아카이브 그대로 | MPL-2.0, `runtime/LICENSE-PYODIDE.txt` (Pyodide 태그 0.29.5, `1f256eca`) | `runtime/`과 `notices.txt`에 라이선스 문서 유지 | MPL-2.0 §3.2는 실행 형태 배포자에게 수령자가 소스 코드 형태를 얻는 방법을 알리라고 합니다. 상류 소스는 `pyodide/pyodide` 태그 0.29.5 |
| hiwire (런타임 안) | `6a1e6728` | `pyodide.asm.wasm` 안 | MPL-2.0, 보충 고지 | `notices.txt`에 있음 | Pyodide와 같음 |
| CPython | 3.13.2 | `pyodide.asm.wasm` 안, 표준 라이브러리 `runtime/python_stdlib.zip` (2,424,003, `831fd1e5`) | PSF License 2.0과 포함 고지, `runtime/LICENSE-PYTHON.txt` (CPython 태그 v3.13.2, `78b12c3a`) | 라이선스 문서 유지 | PSF 라이선스에는 소스 제공 의무 없음 |
| CPython/Emscripten이 포함한 라이브러리 | Expat, HACL\*, libmpdec, zlib 1.3.1, bzip2 1.0.6(`pyodide.asm.wasm`의 버전 문자열 `1.0.6, 6-Sept-2010`), libffi, MiniLZ4, musl, libc++, libc++abi, compiler-rt, Emscripten 4.0.9 | 런타임 파일 안 | MIT, BSD-2-Clause, Zlib, bzip2, MIT OR NCSA, Apache-2.0 WITH LLVM-exception. 보충 고지(`workbench/packaging/notices/manifest.json`, 그 자체 상태는 "static closure audit incomplete") | `notices.txt`에 있음 | 소스 배포를 요구하는 라이선스 없음 |
| NumPy | 2.2.5 | `runtime/numpy-2.2.5-…wasm32.whl` (2,823,762, `800c98ed`) | BSD-3-Clause, wheel의 `numpy-2.2.5.dist-info/LICENSE.txt` (1,543바이트, 본 라이선스만) | wheel의 라이선스 파일은 `notices.txt`에 들어감. NumPy `LICENSES_bundled.txt`(v2.2.5: lapack-lite BSD-3-Clause, dragon4 MIT, libdivide Zlib. Meson·spin·tempita는 빌드 도구)는 wheel에 없어서, v2.2.5 태그의 원문을 해시로 고정한 보충 고지로 넣음 | 없음 |
| SciPy | 1.14.1 | `runtime/scipy-1.14.1-…wasm32.whl` (16,426,457, `7a60ad5e`) | BSD-3-Clause, `scipy-1.14.1.dist-info/LICENSE.txt` (1,536바이트, 본 라이선스만) | wheel에 있는 라이선스 파일(예: Qhull, ARPACK copying 파일)은 `notices.txt`에 들어감. SciPy `LICENSES_bundled.txt`(v1.14.1: SuperLU, ARPACK, Qhull, Cephes, HiGHS, Boost BSL-1.0, ryu, L-BFGS-B, Faddeeva, qd, UNU.RAN, Biasedurn 등, 모두 허용형)는 wheel에 없어서, v1.14.1 태그의 원문을 해시로 고정한 보충 고지로 넣음. 이제 SuperLU·Cephes·HiGHS·Boost·ryu가 `notices.txt`에 들어감 | 없음 |
| OpenBLAS와 LAPACK (SciPy BLAS) | 0.3.26 | SciPy wheel 안의 별도 WebAssembly 공유 모듈 `scipy.libs/libopenblas.so` | BSD-3-Clause, 보충 고지 | `notices.txt`에 있음 | 없음 |
| SciPy의 Fortran | — | SciPy 확장 모듈 안에 컴파일됨. wheel의 네이티브 파일 목록에 별도 Fortran 런타임 라이브러리 없음 | 소스는 SciPy의 번들 BSD 코드에 속함 | SciPy와 같음 | 없음 |
| Shapely | 2.0.7 | `runtime/shapely-2.0.7-…wasm32.whl` (832,503, `586daa72`) | BSD-3-Clause, `shapely-2.0.7.dist-info/licenses/LICENSE.txt` | `notices.txt`에 있음 | 없음 |
| **GEOS** | 3.12.1 (두 바이너리의 버전 문자열) | Shapely wheel 안의 별도 WebAssembly 공유 모듈 두 개: `shapely.libs/libgeos.so` (2,318,973바이트, `7fc37b3a`), `shapely.libs/libgeos_c.so` (199,145, `5aaa3ec2`) | **LGPL-2.1**, 보충 고지 `geos-3.12.1.txt`. Shapely wheel 자체에는 GEOS 라이선스가 없음 | `notices.txt`에 있음 | LGPL-2.1에는 결합 저작물에 대한 소스 제공·재링크/교체 조항이 있음. [GEOS](#geos-lgpl-21) 참고 |
| array-api-compat | 1.16.0 | `wheels/array_api_compat-1.16.0-py3-none-any.whl` (81,744, `0464934d`), 해시 고정 PyPI 파일 | MIT, wheel 라이선스 파일과 보충 고지 | `notices.txt`에 있음 | 없음 |
| galerkin, meshine | 0.0.2 (openphysics `e7526cd`) | `wheels/galerkin-0.0.2-…whl` (337,695), `wheels/meshine-0.0.2-…whl` (50,748) | Apache-2.0, wheel에 LICENSE·NOTICE | `notices.txt`에 NOTICE | 1차, 공개 저장소 |
| SIPI | 0.1.0 (sipi `bcff695`) | `wheels/sipi-0.1.0-…whl` (850,781)와 앱 파일 | Apache-2.0 | `notices.txt`에 NOTICE | 1차, 공개 저장소 |

Pyodide의 OpenBLAS 레시피는 CLAPACK 3.2.1의 libf2c를 SciPy wheel의
`libopenblas.so`에 정적으로 링크합니다. 브라우저 고지에는 고정한 CLAPACK 원본의
AT&T·Lucent·Bellcore 이용 조건, NumPy·SciPy 목록이 가리키는 개별 라이선스
전문과 GEOS가 포함한 Ryu의 저작권 표시가 있습니다. hiwire의 정확한 원본 소스
위치도 제공합니다.
[OpenBLAS 빌드 레시피](https://github.com/pyodide/pyodide-recipes/blob/fca76eb69471ea2eebdf50a217c7f2f2f80d5260/packages/libopenblas/meta.yaml).

### GEOS (LGPL-2.1)

검토용 사실:

- **Shapely에 정적 링크되지 않음.** Shapely wheel의 `dylink.0` 섹션을 보면 Shapely의
  확장 모듈 세 개(`lib`, `_geos`, `_geometry_helpers`)가 모두 `libgeos_c.so`를,
  `libgeos_c.so`는 `libgeos.so`를 필요로 합니다. Pyodide는 실행 중에 이를 별도 동적
  라이브러리로 불러옵니다. GEOS는 해시 검사를 받는 다운로드 하나인 Shapely wheel 파일
  안에 들어 있습니다.
- **lock에 별도 GEOS 패키지가 있음.** `pyodide-lock.json`에는 `libgeos` 3.12.1
  (`libgeos-3.12.1.zip`, 공유 라이브러리 패키지)도 있지만, 이 lock의 Shapely 2.0.7은
  NumPy에만 의존하고 자체 사본을 담습니다. 스테이징은 `libgeos-3.12.1.zip`을 받지
  않습니다.
- **호스팅된 사이트에서의 교체.** Worker는 manifest와 SHA-256·크기가 다른 파일을
  거절하고, 정적 사이트 페이지는 manifest 해시를 고정합니다. 따라서 방문자는 호스팅된
  사이트에서 `libgeos.so`를 바꿀 수 없습니다. 모든 파일이 평범한 정적 파일이므로,
  누구나 파일과 manifest 해시를 바꿔 직접 호스팅하면 다시 빌드한 GEOS로 실행할 수
  있습니다.
- **소스와 빌드.** Pyodide 0.29.5는 레시피 버전을 `0.29-20260507`로 고정합니다.
  GEOS 3.12.1과 Shapely 2.0.7의 소스 파일은 레시피에 기록된 해시와 일치합니다.
  GEOS는 위치 독립적인 공유 라이브러리로 빌드되고 Shapely는 `vendor-sharedlib: true`로
  이를 포함합니다. 두 패키지의 레시피에는 소스 패치가 없습니다.
  [Pyodide 버전 지정](https://github.com/pyodide/pyodide/blob/05804b32e55628ad2269655f3c5a097fb4a966ee/Makefile.envs#L18), [GEOS 레시피](https://github.com/pyodide/pyodide-recipes/blob/fca76eb69471ea2eebdf50a217c7f2f2f80d5260/packages/libgeos/meta.yaml), [Shapely 레시피](https://github.com/pyodide/pyodide-recipes/blob/fca76eb69471ea2eebdf50a217c7f2f2f80d5260/packages/shapely/meta.yaml).
- **로컬 교체 시험.** 별도 사이트에서 공식 배포된 GEOS 모듈 두 개를 Shapely wheel
  안의 새 위치에 넣고 라이브러리 검색 경로와 무결성 해시를 갱신했습니다. Chrome에서
  단면 76종이 표시됐고 기본 등각 코팅 마이크로스트립은 교체 전후 모두
  58.44685690154027 Ω이었습니다. 이 시험에는 미리 빌드된 모듈을 사용했습니다.

정적 사이트에 대응 소스와 빌드 자료를 포함하려면 `workbench/packaging/static_site.py`에
`--geos-source-kit /path/to/geos-source.zip`을 전달합니다. 압축 파일 안의
`source-info.json`에서 `shapely_wheel_sha256`이 원본 wheel을 식별합니다.
계산기 하단의 고지 옆에 다운로드 링크가 생기며 `THIRD-PARTY.json`에는
압축 파일의 경로와 해시가 기록됩니다. 배포 검토 상태는 원본 엔진 manifest를 따릅니다.

### 엔진의 Shapely 사용처

- **galerkin과 meshine**(openphysics `96aad05f`): Shapely import도, Shapely 요구도
  없습니다.
- **SIPI**는 모듈 세 개에서 Shapely를 import합니다: `polygons.py`와
  `aperture_section.py`는 import 시점에, `templates.py`는 함수 두 개 안에서.
  `sipi/__init__.py`가 앞의 둘을 import하므로, Shapely를 부르지 않는 계산에서도
  `import sipi`에 Shapely가 필요합니다.
- Shapely를 부르는 곳: 다각형 trace와 국소 유전체 영역(`PolygonTrace`,
  `DielectricRegion`, 영역 구성, 간격·검사), normal-film(conformal) 코팅,
  `with_surface_mask`, 금속 코어나 다각형 단면이 있는 도체 부피 메시, 개구 단면,
  geometry JSON v3 다각형. 등록된 템플릿 76개 중 conformal 18개(단층 9, 적층 9)가
  단면을 만들 때 Shapely를 부릅니다.
- **측정.** workbench 시험 사례 스크립트의 모든 `analyze`·study·design·network 요청을
  Shapely 프로파일러를 건 채 네이티브로 실행했습니다(스크립트당 240초). 템플릿 id 30개에
  걸쳐 계산 113건을 기록했고, Shapely를 부른 것은 비대칭 normal-film 템플릿 세 개
  (계산 10건)뿐이었습니다. 마이크로스트립, 스트립라인, 결합, coated(평면 막), coplanar,
  적층, broadside 양식은 부르지 않았습니다. 시간 안에 끝나지 않은 스크립트(대칭
  normal-film 사례 포함)는 이 집계에 없습니다. `layered_conformal_coated_microstrip`
  생성은 따로 확인했고 Shapely를 부릅니다. workbench에서 conformal 템플릿은
  **Normal-film** 양식 아홉 개입니다.

### 선택지

| 선택지 | 바뀌는 것 | 사용자 영향 | 대략의 비용과 위험 |
| --- | --- | --- | --- |
| 현재대로 Shapely+GEOS 유지 | 코드 변경 없음. LGPL 조건이 요구하는 것을 정함(예: 번들 옆에 GEOS 소스와 Pyodide 레시피 공개, 고지, 직접 호스팅을 통한 교체 방법 문서화) | 모든 양식 사용 가능 | 빌드 레시피와 대응 소스를 확인함. 동적으로 불러오고 해시로 고정한 WebAssembly 모듈에 LGPL-2.1을 어떻게 적용할지는 유지보수자·법무 판단에 달림 |
| (a1) Shapely 없는 브라우저 번들 | `polygons.py`·`aperture_section.py`의 Shapely import를 지연 import로 바꿈. 브라우저 스테이징에서 Shapely 제외. Shapely가 필요한 양식·저장 문서는 브라우저에서 분명한 메시지로 거절. 브라우저 집합에 Shapely가 들어오지 않게 하는 시험 추가 | 브라우저에서 normal-film 양식 9개, 다각형·개구 문서, surface mask, 금속 코어를 쓸 수 없음. 파이썬 패키지와 Windows 실행 파일에서는 그대로 | 시험 포함 며칠. 실행되는 계산은 같은 코드라 결과가 바뀌지 않음 |
| (a2) Shapely를 자체 다각형 코드로 대체 | 구멍·다중 조각을 포함한 합집합·차집합·교집합, 유효성·면적, 선분/다각형 거리, 마이터 오프셋 구현 | GEOS 없이 모든 양식 사용 가능 | 몇 주와 재검증. 꼭짓점 순서·좌표가 달라지면 메시가 바뀌므로 기록값, 저장 결과, 네이티브/브라우저 일치를 허용오차를 풀지 않고 다시 확인해야 함. 네이티브에서 Shapely를 유지하면 구현이 둘이 됨 |
| (c) GEOS를 별도 파일로 제공 | Shapely wheel에서 `shapely.libs/libgeos*.so`를 떼어 내거나(또는 lock의 `libgeos` 패키지를 쓰는 Shapely 빌드를 구해) 해시 검사를 받는 별도 파일로 제공 | 모든 양식 사용 가능 | 중간. 상류 산출물을 수정 없이 제공한다는 현재 규칙이 바뀜. 별도 `libgeos` 패키지에 링크한 Shapely 빌드는 이 Pyodide lock에 없음. GEOS는 이미 별도 동적 모듈이므로 링크 방식이 아니라 포장이 바뀌는 것 |

GEOS 결정과 별개로, Pyodide wheel에 빠진 NumPy·SciPy의 번들 구성요소 목록을 해시로
고정한 보충 고지로 넣었습니다(`numpy-2.2.5-LICENSES_bundled.txt`,
`scipy-1.14.1-LICENSES_bundled.txt`). 스테이징은 자기 목록이 없는 NumPy·SciPy 버전을
거절하고(`notice_inventory.require_bundled_lists`),
`workbench/tests/test_notice_inventory.py`가 목록, 이 검사, 스테이징한 wheel 안의 모든
license·copying·notice 파일이 `notices.txt`에 들어가는지를 확인합니다.

### 유지보수자에게 묻는 질문

1. 회사 규칙은 배포하는 웹 번들의 모든 LGPL 구성요소를 배제합니까, 아니면 정적 링크된
   것만입니까? 여기서 GEOS는 Shapely wheel 안의 별도 동적 WebAssembly 모듈로
   불러옵니다.
2. 어느 선택지입니까: Shapely+GEOS 유지, (a1) Shapely와 normal-film 양식 9개·다각형/개구
   문서를 뺀 브라우저 번들, (a2) 자체 구현으로 대체, (c) GEOS 별도 파일 제공?
3. GEOS를 유지한다면: 번들 옆에 GEOS 3.12.1 소스와 Pyodide 빌드 레시피를 공개할지, 서면
   제공 약속으로 할지? 호스팅된 Worker가 바뀐 파일을 거절하는 상황에서, 다시 빌드한
   번들을 직접 호스팅해 교체하는 방법이면 충분한지?
4. Pyodide(MPL-2.0)와 hiwire: 상류 0.29.5 소스 링크로 충분한지, 번들 옆에 소스를
   복제해 둘지?
5. 검토 완료는 누가 어디에 기록합니까(`redistribution_review` 필드는 `THIRD-PARTY.json`과
   `build-report.json`에 그대로 복사됩니다)?

## 0.0.3 버전 (출시 준비)

이 절은 0.0.3 출시를 준비하며, 여기 적은 것은 아무것도 출시되지 않았습니다. 출시 커밋은
`pyproject.toml`과 `sipi.__version__`을 `0.0.3`으로, CHANGELOG 제목을
`## 0.0.3 - 2027-01-01`로 바꿉니다. 태그와 GitHub Release는 없고, 그 커밋으로 PyPI,
실행 파일, 웹사이트에 게시하는 것도 없습니다.

- **버전 번호.** 유지보수자가 2026-12-14에 0.0.3으로 정했습니다. 0.0.2 이후 변경에는
  기본값 변경(템플릿 상자 규칙 v2, 새 저장 단면의 `sipi.template-section/2`, 단면에서
  정하는 `ground_modes`)이 있어 [버전과 변경기록](#버전과-변경기록)의 규칙대로라면
  MINOR를 올려야 합니다. 0.0.3은 초기 단계에 대해 기록한 예외입니다. 이 저장소는 0.0.2를
  게시하지 않았고(그 태그나 GitHub Release가 없음), 여기서 0.0.2라는 이름은 호스팅 계산기와
  패키징 기준선에만 쓰였습니다. 그렇게 정한 뒤 2026-12-31에 OpenPhysics 저장소가 자기 `sipi`
  0.0.2를 PyPI에 게시했습니다([프로젝트 이름](#pypi-배포판-sipi)).
- **순서.** 웹 계산기를 먼저 갱신합니다. SIPI의 PyPI 출시는 일정이 없습니다. galerkin·meshine
  0.0.2는 게시됐지만 SIPI 0.0.3을 그것으로 회귀 시험하지 않았고([엔진 요구](#엔진-요구)), 어느
  저장소가 `sipi`를 게시할지 정하지 않았습니다([프로젝트 이름](#pypi-배포판-sipi)).
  Windows 실행 파일은 코드 서명을 기다립니다.
- **출시 커밋에서 할 일.** `pyproject.toml`과 `sipi.__version__`의 버전을 0.0.3으로
  바꾸고, 그 값과 같아야 하는 문자열도 따라 바꿉니다: 브라우저 기록기가 기대하는 SIPI
  wheel 버전, Windows 스모크 시험, 기록 시험의 상수입니다(galerkin·meshine은 0.0.2
  그대로). CHANGELOG의 `## Unreleased`는 `## 0.0.3 - 2027-01-01`이 되고 그 위에 빈
  `## Unreleased`를 새로 둡니다. 출시 커밋은 main에 `524a466`으로 들어갔고,
  `workbench/packaging/engine-ref.txt`는 커밋이 생긴 뒤에야 그 커밋을 가리킬 수 있으므로
  후속 변경에서 그 커밋을 가리키게 합니다.
- **Wheel.** 출시 커밋에서 빌드: 순수 `py3-none-any`, 항목 390개, `sipi/` 아래 파일
  383개(그중 54개가 로컬 작업 화면), 시험과 바이트코드 없음.
- **최근 추가된 것.** 최근 네 가지이며 모두 실험 기능이고 한계는 다음과 같습니다. 0.0.2 이후의
  모든 변경은 [CHANGELOG](../CHANGELOG.md)에 있습니다.
  - *COM 추정*: 저장 문서 `sipi.com-estimate/1`과 웹 앱 아이 모듈의 화면
    ([COM 추정](locales/ko/pages/packages/sipi/com_estimate.md#저장-문서와-웹-앱)).
    기준 구현 하나와 합성 채널로만 대조한 추정치입니다. COM은 비교 12건 중 8건에서
    0.1 dB 안이고, 맞지 않은 4건은 모두 0.5 m 채널입니다. 손실이 더 큰 5건은 기준 도구가
    결과를 내지 않아 대조하지 못했고, COM이 맞는 경우에도 고른 등화 설정은 기준과 다를 수
    있습니다. 합격·불합격은 보이지 않으며
    `com_estimate`는 `sipi`에서 내보내지 않습니다.
  - *여러 층 DC 전압 강하*: 비아와 귀환 층을 담는 `sipi.ir-drop/2`를 `sipi run`과 웹 앱의
    DC 전압 강하 화면에서 씁니다([안내](power-plane-drop.ko.md#비아로-이은-여러-층)).
    DC만 다루며, 비아 접촉부 주변의 퍼짐 저항은 높게 잡은 추정치입니다(두 확인에서 독립
    3D 모델의 2.24배와 1.31배). 같은 비아를 대칭으로 놓아도 메시에 따라 전류를 약 1e-5까지만
    똑같이 나눕니다([검증](locales/ko/pages/packages/sipi/plane_stack.md)).
  - *공격자 송신 지터*: `sipi.eye/1`에서 에지 지터 아이에는 `edge_jitter`, 통계 아이에는
    `timing_jitter`를 씁니다([공격자 지터](locales/ko/pages/packages/sipi/eye_document.md#공격자-지터)).
    각 레인의 지터는 서로 독립이며(공통 클록 없음), 비트 아이와 최대 왜곡에는 지터가
    없고, 통계 아이에서 천이마다의 공격자 지터는 모델링하지 않습니다. 에지 지터 아이는
    한 번의 추출이므로 여러 시드를 비교하세요.
  - *IBIS-AMI 모델*: `sipi ami-eye`와 `sipi gui --allow-native-code --ami-ibs`가 일반
    Python 설치에서 별도 프로세스로 모델의 `AMI_Init`을 실행합니다
    ([IBIS 버퍼 자료](locales/ko/pages/packages/sipi/ibis.md#ami-모델로-본-아이-sipi-ami-eye-일반-python-설치),
    [로컬 작업 화면](locales/ko/pages/packages/sipi/local_ui.md#ibis-ami-모델-실험-일반-python-설치)).
    **모델의 네이티브 코드는 사용자 권한으로 실행되며, 별도 프로세스는 보안 격리가
    아닙니다.** 실행할 때마다 `--allow-native-code`가 필요하고, 브라우저 계산기와 Windows
    실행 파일은 AMI 실행을 거부합니다. `AMI_GetWave`는 부르지 않으며, 모델이 스스로
    불러오는 라이브러리는 해시하지 않습니다.
- **올리고 나서.** 0.0.2 개발 빌드로 저장한 receipt와 record는 0.0.3에서 열립니다.
  receipt는 일치한다고 표시되고, record는 작업 화면과 브라우저에서 프로젝트에 붙습니다.
  `sipi project status`는 프로젝트 번들의 저장 결과를 다시 실행하기 전까지 `stale`
  (`engine-changed`)로 보여 줍니다. 설치된 엔진이 바뀌면 언제나 그렇습니다. 저장한
  record는 그대로 열립니다(`sipi project show --run`).
- **웹 계산기.** 작업 화면 묶음이 착지했습니다(sipi#108, sipi#111). 임피던스 계산기는
  그림이 있는 단면 라이브러리와 도면을 중심으로 동작합니다. 도면에서 계산 형상을 바로
  열고, 대화형 계산은 메시 점 수와 진행 상황을 보여 주며 취소할 수 있습니다. 채널·아이·전원
  작업 화면은 주요 입력 옆에 모델 선로, 신호 레벨, 평면 배치를 보여 주고, PDN 목표 위반은
  주파수별로 나열하며 해당 그래프로 연결합니다. 자세한 내용은 [CHANGELOG](../CHANGELOG.md)
  항목에 있습니다.
- **76개 템플릿에 미치는 영향.** 2027-01-01에 Linux 네이티브(Python 3.13, NumPy 2.5.4,
  SciPy 1.18.1, Shapely 2.2.0)에서 호스팅 계산기의 엔진(운영 빌드 보고서의 sipi `fb722a3`,
  openphysics `3948357`)과 출시 커밋 `524a466`(openphysics `51fa5e8`)을 비교했습니다.
  2026-12-18과 같이 템플릿마다 카탈로그 시작값으로 엔진의 workbench 어댑터를 통해
  `catalog-analyze`를 돌렸습니다. 76개 템플릿 모두 두 엔진에서 계산되며, 비트 단위로 같은
  선로 결과는 없습니다. 템플릿별 임피던스·유효 유전율·지연의 가장 큰 상대 변화는 최대
  9.821879344318972e-5(`grounded_coplanar` z0: 호스팅 57.03410197695361 Ω, `524a466`
  57.028500156272315 Ω), 중앙값 8.92e-6이고, 1e-5를 넘는 템플릿은 33개, 1e-4를 넘는 것은
  없습니다. 솔버 소스·workbench 어댑터·엔진 고정이 `524a466`과 버전 문자열만 다른 main
  `7462ee1`로 같은 측정을 하면 76개 템플릿 모두 비트 단위로 같은 결과가 나옵니다.
  2026-12-18에 main `17ff688`(openphysics `668d7a5`)과 비교한 측정은 최대 9.19e-5, 1e-5를
  넘는 템플릿 34개였습니다. 측정 전에 등록한 합격 기준이 없으므로 이 수치는 판정하지 않고
  보고만 합니다. 호스팅 계산기는 Pyodide(WebAssembly)에서 돌며, 이 네이티브 측정은 그
  차이를 다루지 않습니다. `tools/web_cost/measure.py`의 일반 시작 폭 0.1 mm로는 두 엔진
  모두 `cutout_reference_microstrip`을 거부하므로, 위 수치는 이 템플릿에 카탈로그 자체
  시작값(cutout 0.6 mm, 평면 1 mm, 평면 두께 0.018 mm)을 썼습니다.
- **재배포 검토.** 법무 검토가 아닌 내부 검토이며 2027-01-01에 했습니다. main `7462ee10`과
  openphysics `51fa5e89`로 스테이징한 브라우저 번들을 호스팅 번들(runtime manifest
  `3d816eed`, 2026-12-04 내부 검토)과 파일 하나하나 비교했습니다. Pyodide 0.29.5 런타임과
  그 라이선스, 네이티브 파일 132개를 담은 NumPy 2.2.5·SciPy 1.14.1·Shapely 2.0.7 wheel,
  array-api-compat 1.16.0, 보충 고지 23개가 같으므로 그 Shapely wheel에 대해 검토한 GEOS
  소스 아카이브가 그대로 적용됩니다. SIPI·galerkin·Meshine wheel은 네이티브 파일이 없는
  순수 Python이고, galerkin의 NOTICE에는 PyAMG(MIT, 선택 설치 `amg`이며 번들에 없음)와
  FMI 3.0.2 함수 형식(BSD-2-Clause)이 더해졌습니다. `browser.py`는 스테이징한 번들이 이
  입력들의 기록된 digest와 같을 때만 이 검토 문구를 쓰고
  (`workbench/packaging/redistribution_review.py`), 다른 번들에는
  `incomplete; internal validation only`를 씁니다. 유지보수자는 2027-01-01에 별도 법무
  검토 없이 이 내부 검토를 0.0.3 브라우저 번들에 쓰기로 정했습니다. 법적 확인은
  아닙니다. Windows 실행 파일의 검토는 끝나지 않았습니다.
- **브라우저의 점 한도.** 브라우저의 대화형 임피던스 계산·선폭 찾기·공차 분석이 다시
  300,000점 메시 한도를 지킵니다(sipi#124). `coupled_coated_unbacked_coplanar`나
  `coupled_layered_grounded_coplanar`의 찾기에서 세분 확인이 한도에 걸리면 더 성긴 메시로
  한 번 더 찾고, 상태줄에 15분 한도 안내와 재시도 안내가 나옵니다. 데스크톱 애플리케이션은
  대화형 작업을 계속 한도 없이 돌립니다. [기본 메시 검증](locales/ko/pages/packages/sipi/default-mesh.md)과
  [비용 안내](../workbench/COST.ko.md)를 참고하세요.

## 버전과 변경기록

- 출시마다 SIPI 버전 하나를 PyPI 배포판, 브라우저 번들, 실행 파일이 함께 씁니다.
  `pyproject.toml`과 `sipi.__version__`은 같아야 합니다(`tools/check_release.py`와
  설치본 wheel 시험이 확인).
- 버전은 PEP 440 `MAJOR.MINOR.PATCH`, 사전 출시는 `aN`·`bN`·`rcN`. 주 버전이 0인
  동안 기본 동작 변경, 공개 이름 제거, 저장 문서 거절이 있는 출시는 MINOR를,
  나머지는 PATCH를 올립니다. 0.0.3은 이 규칙의 기록된 예외입니다([0.0.3 버전](#003-버전-출시-준비)).
- 저장 JSON 스키마 버전(예: `sipi.template-section/2`)은 패키지 버전과 따로 움직이며
  문서 계약이 바뀔 때만 바뀝니다.
- 출시 사이에는 다음 계획 버전을 유지합니다. 개발 빌드는 버전이 아니라 커밋과 wheel
  SHA-256으로 식별합니다.
- 새 CHANGELOG 항목은 맨 위 `## Unreleased` 아래에 영어·한국어로 적습니다. 출시 때
  유지보수자가 그 제목을 `## X.Y.Z - YYYY-MM-DD`로 바꾸고 위에 빈 `## Unreleased`를
  새로 둡니다. `tools/check_release.py --release`는 `## X.Y.Z` 제목을 요구합니다.
- 출시 태그는 main 푸시 Validate가 통과한 main 커밋의 주석 태그 `vX.Y.Z`입니다(풀 요청의 Validate는
  빠른 소스 부분집합만 돌리므로 해당하지 않습니다). 유지보수자만
  만들며, 태그를 만드는 워크플로는 없습니다.

## 엔진 요구

개발 중에는 `dependencies.json`이 CI가 galerkin·meshine을 빌드할 openphysics 커밋을
가리키고 `published_release_compatibility`는 문자열 `"not yet verified"`입니다. 출시는
게시된 엔진 버전에 의존합니다:

아래 엔진 버전 `0.1.0`은 예시이며 실제로 게시하고 시험한 버전으로 바꾸어 사용하세요.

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
4. 출시 풀 요청의 빠른 Validate 통과 후 main에 병합. 5단계 전에 그 main 커밋에서 main 푸시 Validate(Linux
   설치본 전체)와, macOS·Windows 집합을 위해 하루 전체 실행이 통과해야 합니다. 2026-12-23부터 풀 요청은
   빠른 Linux 소스 부분집합만 돌립니다.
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
