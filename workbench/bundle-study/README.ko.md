# 브라우저 엔진 번들 크기 조사

[English](README.md)

이 디렉터리는 조사 기록이며 제품 변경이 아닙니다. 페이지, Worker, 스테이징
스크립트, 엔진 모듈은 하나도 바꾸지 않았습니다. 스크립트는 브라우저 엔진이 무엇을
import하고 호출하는지 측정합니다. 또 scipy wheel을 줄인 *측정용* 사본과 import를
미룬 `sipi`의 *측정용* 사본을 만들어, 적재 시간·전송 크기·결과를 비교합니다.

입력: 이 브랜치 `bb3709a`(엔진 소스와 어댑터), openphysics `96aad05f`(galerkin,
meshine), numpy 2.2.5·scipy 1.14.1·shapely 2.0.7을 담아 스테이징한 Pyodide 0.29.5.
네이티브 비교에는 Python 3.13과 scipy 1.18.1을 썼습니다. 적재 시간은 Linux(CPU
4개)의 Node 22에서 Pyodide를 로컬 파일로(네트워크 없이) 세 번 실행한 중앙값입니다.

## 바이트가 있는 곳

| 파일 | 바이트 | gzip -9 | brotli 11 |
| --- | ---: | ---: | ---: |
| scipy wheel | 16.43 MB | 16.21 | 16.16 |
| pyodide.asm.wasm | 8.65 MB | 2.82 | 2.12 |
| numpy wheel | 2.82 MB | 2.79 | 2.78 |
| python_stdlib.zip | 2.42 MB | 2.38 | 2.37 |
| pyodide.asm.js | 1.07 MB | 0.22 | 0.18 |
| sipi, galerkin, meshine, array-api-compat wheel | 1.36 MB | 1.32 | 1.31 |
| shapely wheel | 0.83 MB | 0.83 | 0.83 |
| 기타(pyodide.js, lock 파일) | 0.14 MB | 0.04 | 0.03 |
| **합계** | **33.73 MB** | **26.61** | **25.78** |

scipy wheel 안(압축 크기): special 2.96 MB, 함께 든 OpenBLAS(`scipy.libs`) 2.14,
misc 1.91(예제 이미지), stats 1.84, optimize 1.29, sparse 1.23, spatial 1.15,
linalg 1.13, interpolate 0.53, io 0.51, signal 0.42. `tests/` 디렉터리는 모두
합쳐 2.35 MB입니다.

## 엔진이 import하고 호출하는 것

`trace_imports.py`는 Worker의 import 줄을 실행한 뒤 웹 페이지가 쓰는 어댑터
액션을 차례로 실행합니다. `catalog`, 등록된 템플릿 72개 모두에 대한
`catalog-analyze`(카탈로그 시작값), `analyze`, `template-document`, `network`,
`study`, 도체 손실 `saved-analyze`(`modes` 진단이 붙은
`sipi.transmission-line/8`), 100옴 선폭 찾기(`design`)입니다.

- **Import.** Pyodide에서 `import sipi`는 numpy/scipy/shapely 모듈 668개를
  적재합니다. 여기에는 `scipy.stats`, `signal`, `interpolate`, `ndimage`,
  `integrate`, `optimize`가 모두 들어 있습니다. 그 뒤 어떤 액션도 모듈을 더
  import하지 않습니다(네이티브: 80단계 중 80단계 모두 새 모듈 없음).
- **이유.** 시간 영역 시작 모듈 16개가 모듈 수준에서 `scipy.signal.lsim`을
  import하는데, `scipy.signal` 하나가 stats, interpolate, ndimage, integrate를
  끌어옵니다. 모듈 8개는 `scipy.optimize` 함수를 모듈 수준에서 import합니다.
  galerkin과 meshine은 `scipy.special`, `scipy.spatial`, `scipy.constants`를
  모듈 수준에서 import합니다.
- **호출.** 네이티브 80단계 전체에 프로파일러를 걸었을 때 액션이 호출한 것은
  `scipy.linalg`, `scipy.sparse`(`csgraph`, SuperLU 포함), 손실 `modes` 진단의
  `scipy.optimize.linear_sum_assignment`뿐이었습니다. `lsim`은 한 번도 호출되지
  않았습니다. 프로파일러는 ufunc(`scipy.special`)와 클래스 생성(`cKDTree`)
  호출을 보지 못하므로, 이 패키지들은 필요한 것으로 취급했습니다.
- **shapely.** `import sipi`(`sipi/polygons.py`)가 import합니다. 템플릿 72개
  중 18개(conformal-coated 전부)는 문서를 만들 때 shapely를 호출하고, 사각형
  쌍 해석은 0번 호출합니다. 다각형 가져오기(`sipi.cross-section/3`)도
  shapely에 의존합니다.

## 측정한 선택지

값: 빠른 단계(코팅 템플릿 3개, 쌍 analyze, document, network, study, 손실)는
모든 변형에서 결과 해시가 바이트 단위로 같았습니다. Pyodide에서 전체 실행(80단계: 템플릿 72개 전부, analyze, document, network,
study, 손실, 100옴 찾기)도 현재 빌드와 비교해 (a2)와 (b) + 코어 + optimize/fft
모두 결과 해시가 바이트 단위로 같았습니다.

| 변형 | scipy wheel | 엔진 준비까지 적재(Node) | import 뒤 힙 | 결과 |
| --- | ---: | ---: | ---: | --- |
| 현재 | 16.43 MB | 7.50 s (scipy 2.69 + import 3.10) | 109 MB | 기준 |
| (a1) `tests/`와 import되지 않는 하위 패키지 제거 | 11.49 MB | 7.40 s | 109 MB | 같음 |
| (a2) import된 파일만 유지 | 10.80 MB | 7.16 s | 109 MB | 같음 |
| (b) sipi import 지연, scipy는 그대로 | 16.43 MB | 6.45 s (import 1.97) | 90 MB | 같음 |
| (b) + 코어 wheel(import된 파일만) | 5.91 MB | 4.55 s (scipy 1.01 + import 1.94) | 75 MB | 같음. 손실은 아래 조각 필요 |
| (b) + 코어 + optimize/fft 조각 | 7.50 MB | — | — | 손실까지 같음 |

"엔진 준비까지 적재"는 런타임 시작 + numpy/shapely + scipy 패키지 적재 +
Worker의 import를 로컬 파일로 잰 시간입니다. 내려받기 시간, Worker의 SHA-256
검사, 자체 wheel의 압축 해제는 들어 있지 않습니다.

**(a) 축소 scipy wheel.** 소스를 바꾸지 않고 4.9–5.6 MB를 줄이지만, 큰 컴파일
모듈은 여전히 import되므로 적재 시간은 거의 줄지 않습니다. 이 wheel은
Pyodide의 수정하지 않은 패키지가 아니라 수정한 scipy 빌드(BSD-3-Clause)가
됩니다. 그래서 Pyodide lock 파일이 아니라 런타임 manifest에 자체 해시를 두고 URL로
적재해야 합니다. 지운 파일이 필요한 코드 경로는 `ModuleNotFoundError`로 실패하며,
값이 조용히 바뀔 수는 없습니다. 엔진을 갱신할 때마다 추적을 다시 돌려야 하며,
CI 검사로 두는 것이 좋습니다.

**(b) import 지연.** 시제품(`lazy_patch.py`)은 sipi의 모듈 수준
`from scipy.{signal,optimize,integrate,special,spatial} import …` 30줄을, 처음
호출될 때 import하는 함수로 바꿨습니다. 그러면 `import sipi`에는 `linalg`,
`sparse`, `special`, `spatial`, `constants`만 필요합니다. `optimize`와 `fft`는
손실 `modes` 진단 때만 적재됩니다. 시작 시간까지 줄이는 선택지는 이것뿐입니다
(코어 wheel과 함께 7.5 → 4.5 s, 약 40%). 실제 변경은 해당 sipi 모듈을 직접 고치는
방식이어야 합니다. 래퍼는 호출만 지원하고 `isinstance`나 속성 사용은 지원하지
않습니다. galerkin과 meshine은 그대로 둡니다. 페이지에는 7.50 MB wheel 하나가
필요하거나, 5.91 MB 코어와 손실 계산 전에 Worker가 풀어 넣는 1.59 MB 조각이
필요합니다. 두 번째 방식은 만들지 않았습니다.

**(c) shapely.** wheel은 0.83 MB(그중 GEOS 0.65 MB)로 전송량의 약 3%입니다.
빼면 conformal-coated 템플릿 18개와 다각형 가져오기를 잃거나, 필요할 때 적재하는
방식이 필요합니다. 사실만 적습니다. 재배포 검토는 따로 진행 중입니다.

**(d) 압축과 캐시.** wheel과 `python_stdlib.zip`은 이미 deflate로 압축되어 있어
HTTP gzip·brotli로 약 1%만 줄어듭니다. HTTP 압축 이득의 대부분은
`pyodide.asm.wasm`(8.65 → brotli 2.12 MB, gzip 2.82 MB)과
`pyodide.asm.js`(1.07 → 0.18 MB)에서 나옵니다. 호스트가 이 파일들을
`Content-Encoding`으로 보내야 하는데, `headers.json`에는 아직 적혀 있지 않습니다.
wheel을 압축 없이(`ZIP_STORED`) 다시 묶고 brotli가 압축하게 하면 전체가
18.3 MB(scipy 11.31 MB)가 됩니다. (b)의 코어 wheel과 합치면 약 10.4 MB(손실
조각 포함 11.4 MB)입니다. 다시 묶는 방식은 호스트가 항상 brotli를 적용할 때만
이득입니다. 압축하지 않고 보내면 stored scipy wheel은 52 MB입니다.
`static_site.py`는 이미 `engine/<id>/`를 immutable로 표시하므로, 다시 방문하면
엔진이 바뀔 때까지 HTTP 캐시에서 읽습니다. Worker는 적재할 때마다 여전히 모든
파일의 해시를 검사합니다.

## 추천

1. `pyodide.asm.wasm`과 `pyodide.asm.js`를 brotli(또는 gzip)로 제공합니다. 코드
   변경 없이 전송량이 약 6.5 MB 줄어듭니다. 호스트 안내에 적습니다.
2. 웹 액션이 호출하지 않는 sipi의 scipy import를 미룹니다. 시작 모듈 16개의
   `lsim`이 먼저이고, 그다음이 `optimize`, `integrate`, sipi에서만 쓰는
   `special`·`spatial`입니다. 엔진의 작은 소스 변경입니다. scipy wheel을 그대로
   두어도 시작이 빨라지고, 훨씬 작은 wheel을 가능하게 하는 것도 이 변경입니다.
3. 그다음 Pyodide 추적으로 축소 scipy wheel(코어 + optimize/fft, 7.50 MB, 파일
   하나)을 만들고, 추적을 CI 검사로 둡니다.
4. stored wheel + brotli는 brotli를 보장하는 호스트가 정해진 뒤에 결정합니다.
5. shapely는 유지합니다.

## 확인하지 않은 것

- 축소 wheel로 Chromium 전체 흐름. Node의 Pyodide만 실행했고, Worker의
  `loadPackage` 호출과 manifest를 고쳐야 합니다.
- 실제 네트워크의 내려받기 시간, 다른 브라우저, 휴대폰.
- `unpackArchive`가 scipy 조각의 공유 라이브러리를 적재하는지. 시제품은 파일
  경로로 `loadPackage`를 썼습니다.
- (a1)과 (b) 코어 변형은 빠른 단계에서만 비교했습니다.
- 네이티브 프로파일러의 사각지대(ufunc, 클래스 생성)는 galerkin과 meshine이
  import하는 패키지를 남기는 것으로만 메웠습니다.

## 재현

```sh
python workbench/bundle-study/wheel_sizes.py STAGED/runtime/scipy-*.whl
python workbench/bundle-study/compression.py STAGED/runtime/* STAGED/wheels/*   # brotli 필요
PYTHONPATH=src:workbench/desktop python workbench/bundle-study/trace_imports.py --calls > native.json
node workbench/bundle-study/pyodide_trace.mjs STAGED/runtime WHEELS --out pyodide.json [--quick | --load-only] [--scipy REDUCED.whl]
python workbench/bundle-study/reduce_wheel.py SCIPY.whl OUT/SCIPY.whl --mode strip|imported --trace pyodide.json
python workbench/bundle-study/lazy_patch.py src/sipi COPY/src/sipi
```

`WHEELS`에는 sipi, galerkin, meshine, array-api-compat wheel이 들어 있습니다
(`browser.py`가 스테이징합니다). 축소 wheel은 scipy 파일 이름을 그대로 쓰는
측정 파일이며, 배포용 빌드가 아닙니다.
