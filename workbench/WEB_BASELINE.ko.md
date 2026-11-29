# 브라우저 런타임 기준 실측

[English](WEB_BASELINE.md)

`tests/web-baseline-browser.mjs`는 스테이징한 브라우저 작업 공간(`packaging/browser.py`
출력)을 헤드리스 Chrome/Chromium에서 측정한다. 시간을 기록할 뿐 수치 결과를
검사하지 않으며 수락 시험이 아니다.

```sh
node workbench/tests/web-baseline-browser.mjs STAGED_DIR OUTPUT.json [--design] [--mobile]
```

Chrome/Chromium이 `PATH`에 없으면 `CHROME`을, 정적 서버용 Python은 `SIPI_PYTHON`을
지정한다. 스크립트는 페이지의 `BrowserTransport`로 다음을 실행한다.

- pair preview 프리셋 네 개의 `analyze`
- 프리셋마다 미리보기와 같은 도체 손실 요청 두 개(`document` 다음, 1·5·10 GHz와
  `modes`를 쓰는 `sipi.transmission-line/8` 선로의 `saved-analyze`)
- `--design`이면 표면 프리셋의 100 Ω 선폭 찾기 한 번과 그 뒤 계산 한 번
- 계산 도중 취소, 이어서 엔진 재적재를 포함하는 계산 한 번

`OUTPUT.json`(`sipi.web-baseline/1`)은 모든 행 옆에 manifest SHA-256, 엔진·공유
커밋, Pyodide·브라우저 버전을 남긴다. 행마다 경과 시간과 Worker `runtime`
필드(초기화, 계산, WebAssembly 힙)가 있다. `transfers`는 같은 출처 경로별 요청
수와 네트워크 바이트를, `repeated`는 두 번 이상 요청한 경로를 적는다.
`--mobile`은 390×844 모바일 화면 크기만 설정한다.

## 이 측정의 한계

- 기록 하나는 기계 하나, 브라우저 하나다. Firefox·Safari·실제 휴대폰은 따로 기록한다.
- Chrome의 CPU 감속은 전용 Worker에 적용되지 않으므로 느린 휴대폰을 대신할 수
  없다. 실기기를 쓴다.
- 시간은 스테이징한 엔진 커밋에 따라 다르다. manifest 해시가 같은 기록끼리만 비교한다.

## 첫 기록: 런타임만 (2026-11-29)

이 컨테이너에는 galerkin/meshine 빌드가 없어 엔진을 스테이징하지 못했다.
아래는 Pyodide 0.29.5와 numpy·scipy·shapely 파일을 `packaging/browser.py`와 같은
방식으로 스테이징해 측정했다(Chromium 1243 헤드리스, 4코어 2.3 GHz Xeon, 로컬 정적 서버).

| 항목 | 값 |
|---|---|
| Pyodide 런타임 + numpy/scipy/shapely 파일 | 32,369,355 바이트 (gzip -6: 25,301,176) |
| 큰 파일 | scipy wheel 16.4 MB, `pyodide.asm.wasm` 8.6 MB, numpy wheel 2.8 MB, stdlib 2.4 MB |
| SIPI 소스 zip | 약 0.75 MB (여기서 wheel 미빌드, galerkin/meshine 미측정) |
| Pyodide 적재 | 1.36–1.61 s (3회) |
| numpy/scipy/shapely `loadPackage` | 1.94–2.23 s |
| `import numpy, scipy.sparse.linalg, shapely` | 1.07–1.11 s |
| 엔진 import 전 합계 | 4.43–4.77 s |
| import 뒤 WebAssembly 힙 | 90,439,680 바이트 |
| CSP `script-src 'self' 'wasm-unsafe-eval'`(`'unsafe-eval'` 없음) | 적재됨 (Chromium만) |

배관만 확인하는 모의 엔진으로 돌려 보니, 현재 Worker는 엔진을 한 번 적재할 때마다
런타임 파일을 두 번 요청한다. SHA-256 검사에 한 번, Pyodide 적재에 한 번이다.
캐시를 허용하는 서버는 두 번째를 HTTP 캐시로 처리하지만 `Cache-Control: no-store`를
보내는 서버에서는 전송량이 두 배가 된다. 정적 사이트 빌드에서 두 번째 요청을 없앴다. 이제 Worker가 검사한 바이트를 Pyodide에 넘긴다([STATIC_SITE.ko.md](STATIC_SITE.ko.md)). 엔진 시간(첫 엔진 적재 약 7.5 s, 손실
프리셋당 3.3–3.7 s, 선폭 찾기 약 2분·1.3 GB)은 이전 세션의 값이며 여기서 다시 재지 않았다.
