# SIPI 후보의 제3자 구성 목록

[English](THIRD_PARTY.md)

정확한 pin은 `packaging/requirements-windows.txt`에 있습니다. 확인일: 2026-11-07.
독립 저장소의 SIPI는 `packaging/engine-ref.txt`로 고정하며,
galerkin·meshine은 그 커밋의 `dependencies.json`에 있는 공유 소스 pin을 사용합니다.
후보 workflow는 텍스트 보고서만 업로드합니다. frozen EXE나 브라우저 런타임은
업로드하지 않습니다. 내부 빌드 성공이 재배포를 허용하는 것은 아닙니다.
UI는 시스템 폰트와 브라우저 API를 쓰는 자체 JavaScript/CSS입니다. UI
framework, 웹 폰트, CDN 스크립트, 브라우저 엔진을 포함하지 않습니다.

| 구성 | 용도 | 버전 / 조건 / 근거 |
|---|---|---|
| SIPI, galerkin, meshine | 실행 엔진 | `packaging/engine-ref.txt`, Apache-2.0; 각 배포물의 LICENSE와 NOTICE 보존 |
| CPython | 내장 인터프리터 | 3.13.17, PSF/Python 라이선스와 포함 구성 조건; 설치된 `LICENSE.txt` 보존 |
| NumPy | 실행 배열 | 2.5.4; BSD-3-Clause와 wheel 안의 구성 라이선스 |
| SciPy | 실행 수치 루틴 | 1.18.1; BSD-3-Clause와 wheel 안의 구성 라이선스 |
| Shapely | 기하 연산 | 2.2.0; BSD-3-Clause, LGPL-2.1인 내장 GEOS 3.14.1과 Microsoft runtime 고지; 구성 전체·재링크 검토 미완료 |
| array-api-compat | 실행 배열 호환 | 1.16.0, MIT |
| Nuitka | 빌드 도구와 컴파일 지원 runtime | **2.8.10**, Apache-2.0; PyPI 버전 metadata와 sdist `LICENSE.txt` 확인. 다른 major 버전으로 바꾸지 않음 |
| ordered-set | 빌드 전용 | 4.1.0, MIT; wheel에 라이선스 전문이 없어 같은 버전 sdist의 `MIT-LICENSE`로 확인, Elia Robyn Lake 2012–2022 |
| zstandard | 빌드 압축 | 0.25.0, BSD-3-Clause; Windows cp312 wheel 라이선스 확인 |
| pefile | 빌드 전용 DLL 검사 | 2024.8.26, MIT; Nuitka의 `force-dependencies-pefile` 옵션과 함께 써서 검토하지 않은 의존성 scanner 다운로드를 피함 |
| setuptools, wheel | 빌드 전용 | 84.1.0 / 0.46.2, MIT; 엔진 빌드 기반 |
| pytest | 배포하지 않는 검증 | 9.0.3, MIT |
| MSVC | 설치된 compiler와 runtime 구성 | Windows runner의 Visual Studio 2022; 실제 compiler와 복사한 runtime DLL을 컴파일 보고서에 기록. 배포 DLL의 재배포 조건 검토 필요 |

Nuitka 2.8.10 sdist SHA-256:
`03e4d0756d8a11cb2627da3a2d9b518c802d031bf4f2c629e0a7b8c773497452`.
onefile runtime에 내장된 zstd는 수정하지 않았으며, Nuitka의 Apache 고지와 함께
그 BSD 고지도 보존합니다. 그 밖의 빌드 전용 inline utility가 자동으로 배포되는
실행 구성이 되지는 않으므로 실제 컴파일 보고서를 확인합니다.

NumPy/SciPy Windows wheel에는 최상위 BSD 라이선스 외에 OpenBLAS, 정적 GCC
runtime/libquadmath, Qhull, Microsoft runtime DLL 같은 native 구성이 들어 있습니다.
기존 upstream/OpenPhysics 목록은 이 검토의 입력일 뿐, 새 frozen 앱이 고지나
바이너리 재배포 의무를 생략해도 된다는 근거가 아닙니다. 특히 GPL runtime
exception과 LGPL libquadmath 조건을 혼동하지 않아야 합니다. 정확한 wheel 고지를
보존하고 내장된 native 파일과 정적으로 연결된 구성을 하나씩 검토합니다. 바이너리
묶음 전체가 허용형 라이선스라고 일괄 주장하지 않습니다.

외부 배포 전에 native/정적 목록을 완성하고, 빠진 upstream 고지와 해당하는
source/relinking 의무를 해소하고, 재배포 조건을 검토하고, 실제 onefile runtime
구성을 확인하고, Windows 10/11 대화형·오프라인 수락을 기록해야 합니다. 현재
workflow는 공개 릴리스가 아닌 내부 검증 artifact를 만듭니다. 소스 UI/API 개발과
내부 빌드 검증만으로 그 출시 수락이 성립하지는 않습니다.

근거: 정확 버전 [PyPI JSON](https://pypi.org/pypi/Nuitka/2.8.10/json),
해당 source/wheel 라이선스 파일, pin한 OpenPhysics `docs/third-party.md`의
native 구성 목록. Windows 후보에는 Pyodide가 포함되지 않습니다. 별도의 브라우저
미리보기는 아래 목록을 사용합니다.

## Windows wheel 확인

현재 Windows 후보는 공식 [Actions manifest](https://github.com/actions/python-versions/blob/main/versions-manifest.json)에
있는 CPython **3.13.17**을 사용합니다.
이전 3.12.14 후보는 해당 Windows 배포본이 없어 setup-python 단계에서 멈췄습니다.
정확한 [CPython 3.13.17 라이선스](https://github.com/python/cpython/blob/v3.13.17/LICENSE)를
확인했습니다. PSF-2.0이며 고지 보존과 포함 구성 조건이 있습니다.
Nuitka 2.8.10 metadata는 Python 3.13 지원을 명시합니다. 실제 컴파일과
Windows 실행으로 이 조합을 따로 검증해야 합니다.

다운로드한 현재 cp313/x64 wheel은 버전별 PyPI 해시와 일치합니다.

| Wheel | 바이트 | SHA-256 |
|---|---:|---|
| NumPy 2.5.4 cp313 | 12,566,113 | `8b4d2fd2d34e5f8c9235ee787de5631a37a28402b15cb80814df973d2be54129` |
| SciPy 1.18.1 cp313 | 36,622,841 | `559ed65f60c1af5a03f3912605a1b5114f522c7c32fb23c3376ae8f03219fe28` |
| Shapely 2.2.0 cp313 | 1,790,191 | `1eaa2cb64cdedaf65d6bc86f2819c9cd7d6d68f969aa3ebfdc93743ab581f437` |
| zstandard 0.25.0 cp313 | 506,232 | `1f830a0dac88719af0ae43b8b2d6aef487d437036468ef3c2ea59c51f9d55fd5` |

native 파일 수는 각각 21, 107, 6, 2개입니다. 구성 고지는 아래와 같은 BSD, LGPL,
runtime 구분을 유지합니다. 이 입력 크기도 EXE 크기를 나타내지 않습니다. 아래
cp312 목록은 과거 이력이며 현재 Windows 빌드 산출물의 식별 근거가 아닙니다.

정확한 CPython 3.12 / Windows x64 입력 wheel을 버전별 PyPI 기록에서 다운로드하고
게시된 SHA-256 값과 대조했습니다.

| Wheel | 바이트 | SHA-256 |
|---|---:|---|
| `numpy-2.5.4-cp312-cp312-win_amd64.whl` | 12,573,091 | `a7b1b6353e36a7e50de2973a38d705c88ee93adcf120673cee7f45a4a3fa223a` |
| `scipy-1.18.1-cp312-cp312-win_amd64.whl` | 36,658,278 | `5e4d44984abc0020154ea81b247adeddcc3ac5527b975ff798bd1ba0adc513c2` |

NumPy에는 DLL/PYD 파일 21개가 있으며 OpenBLAS DLL(20,589,056바이트)과
`msvcp140`(575,056바이트)을 포함합니다. SciPy에는 DLL/PYD 파일 107개가 있으며
OpenBLAS DLL(20,262,912바이트)을 포함합니다. 이는 입력 wheel의 목록과 크기이며,
frozen 앱의 의존성 전체나 EXE 크기가 아닙니다.

수집기는 이름에 LICENSE, COPYING, NOTICE가 들어 있는 파일을 포함합니다. 모든
항목을 검사해 NumPy 고지 파일 20개와 SciPy 고지 파일 5개를 찾았습니다. 여기에는
COPYING 완전일치 검색으로는 빠졌던 `scipy/spatial/qhull_src/COPYING_QHULL.txt`도
포함됩니다. Qhull은 이를 포함한 제품에 이 전문과 upstream 소스 안내를 요구하며,
원본 고지에 그 소스 위치가 있습니다. wheel의 GCC Runtime Library Exception은
LGPL libquadmath를 포괄하지 않습니다. Microsoft runtime 재배포 조건과 고지도
여전히 별도 검토 사항입니다. 수집한 wheel 고지만으로 정적 구성이나
source/relinking 검토가 끝나지는 않습니다.

## 브라우저 runtime

| 구성 | 정확한 버전과 조건 |
|---|---|
| Pyodide | 0.29.5, MPL-2.0, 원본 NPM 파일을 수정 없이 별도로 유지; 라이선스와 source tag 링크 포함 |
| CPython for WebAssembly | 3.13.2, 같은 source tag에서 복사한 Python/PSF 라이선스와 포함 고지 |
| NumPy WebAssembly wheel | 2.2.5, BSD-3-Clause와 wheel 구성 고지 |
| SciPy WebAssembly wheel | 1.14.1, BSD-3-Clause와 wheel 구성 고지; `scipy.libs/libopenblas.so` 포함 |
| Shapely WebAssembly wheel | 2.0.7, BSD-3-Clause; 내장 GEOS 3.12.1, LGPL-2.1; wheel에 빠진 upstream GEOS COPYING을 별도로 보존 |
| array-api-compat | 1.16.0, MIT, 원본 순수 Python wheel |
| SIPI, galerkin, meshine | native와 같은 고정 소스; 순수 Python wheel, Apache-2.0 |

Pyodide NPM archive SHA-256은
`6749b10ee515a1458ecea36d860c8ce2a48366e85b3f92d749ad1840e4aff181`입니다.
그 lock은 CPython 3.13.2, ABI 2025_0, emscripten 4.0.9를 지정합니다.
NumPy wheel SHA-256은
`800c98edc0c864dfa49f07005680c699b4b42b84eae1f8cb19d35b3634e7f05c`,
SciPy wheel SHA-256은
`7a60ad5e52acd8d8059f4acc0932d701c3e07723d82e567523dd1a6e0e85ec3e`입니다.
빌드는 변경 불가능한 runtime lock과 wheel 해시를 대조하고, 가져온 모든 파일과
native wheel 항목을 `runtime-manifest.json`에 기록합니다.
`notices.txt`에는 각 wheel의 읽을 수 있는 LICENSE/COPYING/NOTICE 파일과 정확한
Pyodide 라이선스, CPython 라이선스를 모읍니다. 이 자동 수집은 정적으로 연결된
CPython/Emscripten/Fortran 구성의 감사를 마친 것이 아닙니다. 그 구성 전체와
재배포 검토가 끝나지 않았으므로 공개 배포는 포함하지 않습니다. MPL 파일은
수정하지 않으며 우리 UI와 하나로 합치지도 않습니다.

근거: [Pyodide 0.29.5 소스와 라이선스](https://github.com/pyodide/pyodide/tree/0.29.5),
[CPython 3.13.2 라이선스](https://github.com/python/cpython/blob/v3.13.2/LICENSE),
archive의 `pyodide-lock.json`, 정확한 wheel 고지.

정확한 소스의 보완 고지와 그 SHA-256 값은
[`packaging/notices/manifest.json`](packaging/notices/manifest.json)에 들어 있으며, Windows
빌드와 브라우저 빌드는 고지를 모을 때 그 해시를 검사합니다. 대상은 libffi
`f08493d`, hiwire `6a1e672`(MPL-2.0, 변경하지 않은 Pyodide runtime 내부),
Emscripten 4.0.9와 그 안의 musl/libc++/libc++abi/compiler-rt/MiniLZ4 사본,
zlib 1.3.1, bzip2 1.0.6, CPython의 Expat/HACL*/libmpdec 사본, OpenBLAS 0.3.26과
그 LAPACK 사본입니다. Emscripten은 MIT 선택지를 택했으며, 복사한 라이선스 전문은
원래의 대안 조건을 그대로 유지합니다. array-api-compat wheel에는 라이선스 파일이
없으므로 native 빌드와 브라우저 빌드 모두 정확한 1.16.0 source distribution의
MIT 고지를 포함합니다.

소스 버전 근거는 Pyodide 0.29.5 `Makefile.envs`와 `cpython/Makefile`,
Emscripten 4.0.9 port recipe,
[pyodide-recipes 0.29-20260507](https://github.com/pyodide/pyodide-recipes/tree/0.29-20260507)입니다.
pyodide-recipes는 `NOFORTRAN=1` OpenBLAS에 CLAPACK 3.2.1의 libf2c를 연결하며,
그 소스 archive는 SHA-256
`6dc4c382164beec8aaed8fd2acc36ad24232c406eda6db462bd4c41d5e455fac`로 고정합니다.
그 정확한 고지는 아직 수집해야 하며, wheel 고지에 없는 나머지 정적 내장 구성도
마찬가지입니다. 확인한 보완 전문을 미리보기에 포함하더라도 이 목록은 명시적으로
미완성인 출시 목록입니다.

## 기하 wheel 확인

Windows Shapely 2.2.0 cp312/x64 wheel은 SHA-256
`90895df6542ae039fc6557dec6194e3509e883fbd6f5788e3c3e7a38fe46b257`,
1,791,280바이트이며 native 파일 6개(PYD 3개, GEOS, GEOS C, MSVC DLL)를 담고 있습니다.
GEOS C API 문자열은 3.14.1을 나타냅니다. wheel에는 BSD, LGPL-2.1, Windows runtime
라이선스 전문이 있습니다. Pyodide Shapely 2.0.7 wheel은 SHA-256
`586daa7290c2d309f9e8d14589d4aa940b1d84502defb3adecc23e17897e476d`,
832,503바이트이며 native object 5개를 담고 있습니다. 실제 Worker 실행은 GEOS
3.12.1을 보고합니다. 원본 [GEOS 3.12.1 COPYING](https://github.com/libgeos/geos/blob/3.12.1/COPYING)은
소스 해시·고지 해시와 함께 보완 manifest에 포함했습니다.
현재 recipe metadata는 과거 wheel의 전체 빌드 출처를 증명하지 않습니다. 라이선스
전문을 보존하는 것만으로 해당하는 source/relinking 의무가 모두 충족되지는 않습니다.
이 바이너리는 내부 검증 입력으로만 남습니다.
