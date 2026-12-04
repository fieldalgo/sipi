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

## 공개 방식: Pages와 제품 웹사이트

SIPI는 Wavebit처럼 두 곳을 사용합니다. GitHub Pages는 GitHub Actions로
배포하고, 제품 웹사이트에는 같은 영·한 빌드를 `/docs/`에 별도로 동봉합니다.
커밋을 병합하는 것만으로 두 곳에 공개되지는 않습니다.

관리자가 GitHub 릴리스를 게시하면 **Documentation deploy**가 실행됩니다.
수동으로는 **Actions → Documentation deploy → Run workflow**에서 `main` 또는
`v<pyproject 버전>`과 일치하는 주석 있는 릴리스 태그를 선택합니다. 선택한
커밋은 `main`에 포함되어야 하고, 정확히 그 SHA의 **Validate**와
**Documentation** 검사가 성공해야 합니다. PR 검사 결과는 인정하지 않습니다.
검사가 없거나 아직 진행 중이면 업로드 전에 중단합니다. 해당 리비전에서
빠진 검사를 실행하고 성공한 뒤 다시 배포하세요. 문서 밖 코드만 바뀐 경우도
포함해 모든 main push에서 Documentation을 실행합니다.

첫 배포 전에 저장소 관리자가 다음을 설정합니다.

1. **Settings → Pages → Source: GitHub Actions**.
2. `main`과 릴리스 태그(`v*`)를 허용하는 `github-pages` 배포 환경.
   필요한 검토자 보호 설정은 유지합니다.

공개 `fieldalgo/sipi` 저장소에서만 배포할 수 있습니다. 이 워크플로는 릴리스
생성, Python 패키지 출시, DNS 변경, 계산 앱 공개를 하지 않습니다. 성공한
Pages 배포가 반환하는 URL을 사용하세요. 설정 파일이 있다는 것만으로
호스팅이 활성화됐거나 사이트가 공개됐다고 볼 수는 없습니다.

운영 제품 사이트는 [영어 사용 설명서](https://sipi.fieldalgo.com/docs/)와
[한국어 사용 설명서](https://sipi.fieldalgo.com/docs/ko/)를 제공합니다. 제품 사이트 빌드는
검토된 SIPI 커밋을 지정해 문서 빌드 기록을 확인하고, 두 언어의 페이지와 검색 색인을
사이트의 `docs/`에 복사합니다. 대상 커밋을 바꾼 뒤 SIPI 사이트를 다시 빌드하고 배포하세요.
[운영 빌드 기록](https://sipi.fieldalgo.com/docs/build-info.json)의 커밋을 확인하고 각 언어의
실습 페이지를 열어 보세요. 계산 엔진은 별도 절차로 배포합니다.

계산 앱 배포물에도 문서를 포함하려면 준비한 엔진과 같은 커밋에서 문서를 빌드하세요.
[정적 사이트 안내](../workbench/STATIC_SITE.ko.md)에 `--docs` 옵션과 앱 검증 절차가 있습니다.

## 문서 빌드 소프트웨어

다음은 SIPI 실행 의존성과 별개인 문서 빌드 도구입니다.
정확한 버전은 `requirements-docs.txt`에 있습니다.

| 구성 요소 | 라이선스 | 용도 |
|---|---|---|
| [Sphinx](https://www.sphinx-doc.org/) | BSD-2-Clause | HTML 생성, 검색, 코드 구문 강조 연동 |
| [MyST parser](https://myst-parser.readthedocs.io/) | MIT | Markdown과 수식 처리 |
| [PyData Sphinx theme](https://pydata-sphinx-theme.readthedocs.io/) | BSD-3-Clause | 목차, 검색 화면, 밝은·어두운 테마 |
| [Sphinx Design](https://sphinx-design.readthedocs.io/) | MIT | 문서 첫 화면의 탐색 카드 |
| [Bootstrap 5.3.3](_static/notices/Bootstrap-5.3.3-LICENSE.txt) | MIT | 수정하지 않은 테마 스크립트와 스타일 |
| [Font Awesome Free 7.3.1](_static/notices/Font-Awesome-7.3.1-LICENSE.txt) | CC BY 4.0(아이콘), SIL OFL 1.1(글꼴), MIT(코드) | 수정하지 않은 테마 아이콘과 글꼴, © 2026 Fonticons, Inc. |

테마와 Sphinx는 자체 프런트엔드 자산을 생성된 사이트에 복사합니다. 결과를
호스팅하거나 복사할 때 해당 자산에 포함된 라이선스 고지를 유지하세요.
프로젝트의 의존성 정책은 [서드파티 소프트웨어](third-party.md), 공개 전 확인
사항은 [출시 준비](release.ko.md)를 참고하세요.

## 유지보수 자료

[개발자 가이드](development/index.ko.md)에서 제품 구조, 검증, 외부 구성 요소와 릴리스 검사를 확인하세요.
