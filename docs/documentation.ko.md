# 문서 사이트 빌드와 유지보수

[English](documentation.md)

문서 사이트는 기존 영문·국문 Markdown 페이지를 사용합니다. Sphinx, MyST,
PyData 테마가 목차, 검색, 언어 전환을 제공합니다. 문서 빌드에는 SIPI 설치나
전자계 계산이 필요하지 않습니다.

## 두 언어 빌드하기

이 저장소를 내려받은 폴더에서 Python 3.12 이상으로 실행합니다.

```sh
python -m venv .venv-docs
```

가상 환경을 활성화합니다. Linux/macOS에서는 `source .venv-docs/bin/activate`,
PowerShell에서는 `.venv-docs\Scripts\Activate.ps1`을 사용한 뒤 실행합니다.

```sh
python -m pip install -r requirements-docs.txt
python tools/build_docs.py
```

영문 사이트는 `_build/docs/html/index.html`, 국문 사이트는
`_build/docs/html/ko/index.html`에 생성됩니다. 검색과 언어 간 이동을 확인하려면
출력 폴더를 정적 서버로 엽니다.

```sh
python -m http.server 3000 --directory _build/docs/html
```

같은 컴퓨터의 브라우저에서 `http://localhost:3000/` 또는
`http://localhost:3000/ko/`를 엽니다. 생성된 파일은 로컬 빌드 결과이며 공개된
서비스가 아닙니다. 서버는 Ctrl+C로 종료합니다.

빌드는 Sphinx 경고도 오류로 처리합니다. `_build/docs-source/` 아래에 언어별
임시 원문을 만들고, 두 언어에서 같은 문서 경로를 사용합니다. 언어 전환 링크와
저장소 파일 링크는 이 단계에서 사이트에 맞게 바꿉니다. 원본 Markdown은
GitHub에서도 읽을 수 있게 유지합니다. 문서 밖 소스 파일의 링크는 빌드한 Git
리비전을 가리킵니다. 생성 폴더는 문서 원문이 아니며 Git 추적에서 제외됩니다.

## 페이지 추가·수정

1. 제품 사용 문서는 `docs/packages/sipi/`에 둡니다. 같은 이름의 한국어 문서는
   `docs/locales/ko/pages/packages/sipi/`에 둡니다. 문서 루트의 탐색·기여 안내는
   나란히 놓인 `name.md`, `name.ko.md`를 사용합니다.
2. 제목 한 줄과 빈 줄 다음, 세 번째 줄에 다른 언어 원문의 상대 경로를 적습니다.
   기존 페이지와 [용어집](locales/ko/pages/packages/sipi/glossary.md)을 따릅니다.
3. [시작하기](getting-started.ko.md), [작업별 안내](guide.ko.md),
   [참고 문서](reference.ko.md)의 알맞은 목차에 두 언어 모두 추가합니다.
   toctree에는 한국어 원문에서도 `.md`를 뺀 영문 기준 문서 경로를 사용합니다.
   일반 Markdown 링크는 실제 원문 경로를 사용합니다.
4. 지원하는 동작과 한계를 함께 설명합니다. 수치 결과의 조건과 검증 범위를
   유지합니다. 사이트 빌드는 표시와 링크를 확인하며, 새 계산의 정확성을
   검증하거나 계산 엔진을 인증하지는 않습니다.

API 페이지는 `tools/api_reference.py`로 생성하므로 직접 편집하지 않습니다.
재생성과 예제 변경 시 필요한 실행 검사는 [개발 안내](development.ko.md)를
참고하세요.

## 검사와 CI

```sh
python tools/doc_relative_links.py --check
python tools/doc_language_links.py --check
python tools/doc_terms.py --check
python tools/build_docs.py
```

**Documentation** 워크플로가 두 언어를 빌드하고 정적 사이트 산출물을 올립니다.
사이트 배포나 Python 패키지 출시는 하지 않습니다. 산출물을 내려받아 정적
서버로 열면 같은 영문·국문 경로를 확인할 수 있습니다. 빌드 도구 변경은
`tools/tests/test_docs_site.py`로도 검사합니다.

## 문서 빌드 소프트웨어

다음은 SIPI 실행 의존성과 별개인 문서 빌드 도구입니다.
정확한 버전은 `requirements-docs.txt`에 있습니다.

| 구성 요소 | 라이선스 | 용도 |
|---|---|---|
| [Sphinx](https://www.sphinx-doc.org/) | BSD-2-Clause | HTML 생성, 검색, 코드 구문 강조 연동 |
| [MyST parser](https://myst-parser.readthedocs.io/) | MIT | Markdown과 수식 처리 |
| [PyData Sphinx theme](https://pydata-sphinx-theme.readthedocs.io/) | BSD-3-Clause | 목차, 검색 화면, 밝은·어두운 테마 |
| [Bootstrap 5.3.3](_static/notices/Bootstrap-5.3.3-LICENSE.txt) | MIT | 수정하지 않은 테마 스크립트와 스타일 |
| [Font Awesome Free 7.3.1](_static/notices/Font-Awesome-7.3.1-LICENSE.txt) | CC BY 4.0(아이콘), SIL OFL 1.1(글꼴), MIT(코드) | 수정하지 않은 테마 아이콘과 글꼴, © 2026 Fonticons, Inc. |

테마와 Sphinx는 자체 프런트엔드 자산을 생성된 사이트에 복사합니다. 결과를
호스팅하거나 복사할 때 해당 자산에 포함된 라이선스 고지를 유지하세요.
프로젝트의 의존성 정책은 [서드파티 소프트웨어](third-party.md), 공개 전 확인
사항은 [출시 준비](release.ko.md)를 참고하세요.
