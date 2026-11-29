# 정적 사이트 빌드

[English](STATIC_SITE.md)

`packaging/static_site.py`는 스테이징한 브라우저 작업 공간(`packaging/browser.py` 출력)을
버전별 정적 사이트로 배치한다. 디렉터리만 쓴다. 업로드, 호스트 설정, 도메인 등록,
텔레메트리 전송은 하지 않는다.

```sh
python workbench/packaging/browser.py --engine ENGINE --shared SHARED --output .validation/web
python workbench/packaging/static_site.py --staged .validation/web --output .validation/site
node workbench/tests/static-site-browser.mjs .validation/site
```

`browser.py`는 `packaging/engine-ref.txt` 커밋의 깨끗한 엔진 체크아웃만 스테이징한다. 개발 시험용으로
브랜치 머리를 스테이징하려면 그 전체 커밋을 `--allow-engine-ref <40자 sha>`로 명시한다. 이때
manifest에 `engine_ref: {pinned, staged}`와 상태 "development staging: engine commit differs from
engine-ref.txt"가 기록되며, 기본 동작은 바뀌지 않는다. wheel은 실행 중인 Python의 setuptools로
만들며, `pyproject.toml`의 PEP 639 license 필드 때문에 77 이상이어야 한다(예: 가상 환경에서
`pip install 'setuptools>=77'`). 더 오래된 버전이면 그 안내와 함께 스테이징을 멈춘다.

| 경로 | 내용 | 캐시 |
|---|---|---|
| `index.html` | `#/경로`를 유지한 채 현재 앱으로 넘김 | `no-cache` |
| `app/<app-id>/` | 페이지, 스크립트, 스타일, `worker.js`, 고지 | 불변 |
| `engine/<engine-id>/` | `runtime-manifest.json`과 거기 적힌 파일만 | 불변 |
| `headers.json` | 경로별 의도한 응답 헤더 | — |
| `THIRD-PARTY.json` | 번들된 제3자 파일, 출처, SHA-256, 검토 상태 | — |
| `build-report.json` | 앱·엔진 식별자, manifest SHA-256, CSP, 크기 | — |

`<app-id>`는 앱 파일에서 계산하고, `<engine-id>`는 엔진 커밋 앞 12자와 Pyodide 버전이다.
엔진이 같은 새 앱 빌드는 같은 엔진 디렉터리를 쓰므로 재방문자는 엔진을 다시 받지 않는다.
공개할 때는 새 빌드를 기존 트리에 합치고 `index.html`만 바꾼다. 열린 페이지가 쓸 수 있는
동안 이전 `app/`·`engine/` 디렉터리는 남겨 둔다.

## 무결성

- 모든 페이지는 엔진 manifest의 SHA-256(`<meta name="sipi-runtime-manifest">`)과 엔진
  디렉터리(`<meta name="sipi-engine-base">`)를 고정한다. Worker는 해시가 다른 manifest를
  목록 파일을 받기 전에 거부하고, 목록의 모든 파일을 SHA-256과 크기로 검사한다.
- Worker는 목록의 각 파일을 한 번만 받는다. Pyodide는 검사한 바로 그 바이트만 받는다.
  `pyodide.js`와 `pyodide.asm.js`는 그 바이트에서 실행되고, WebAssembly 모듈·표준
  라이브러리·lock 파일·패키지는 메모리에서 제공된다. Worker 안의 다른 엔진 요청은
  거부한다. 검사 뒤 서버에서 바뀐 파일은 더 이상 적재될 수 없다.
- 페이지 스크립트와 스타일에는 하위 자원 무결성(`sha384`)이 붙는다. import map은 브라우저가
  지원하면 가져오는 모듈에도 무결성을 더한다.

## Content-Security-Policy

페이지에는 meta 태그가 있고 `headers.json`은 헤더를 설정하는 호스트용으로 같은 정책을 적는다:
`default-src 'self'; script-src 'self' 'sha256-…' 'wasm-unsafe-eval';
style-src 'self'; img-src 'self' data: blob:; connect-src 'self' blob:;
worker-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'`.
해시는 import map만 허용한다. Chromium에서는 `'unsafe-eval'`과 `'unsafe-inline'`이 필요
없으며 다른 브라우저는 아직 확인하지 않았다. meta 정책은 Worker에 미치지 않는다. 헤더를
설정하는 호스트는 `worker.js`에 `headers.json`의 정책을 주어야 하며, 이 정책은 Worker 자신의
`blob:` 스크립트도 허용한다.

## 제3자 파일

`THIRD-PARTY.json`은 번들된 모든 엔진 파일과 출처·해시, Pyodide 패키지, 고지 파일을 적는다.
`browser.py`가 기록한 `redistribution_review`를 그대로 복사하며, 이 빌드는 제3자 파일을
검토 완료로 표시하지 않는다. 공개 호스팅은 그 검토를 기다린다.

아직 없는 것: 오프라인 Service Worker, Firefox·Safari·휴대폰 실측, 배포.
