# 앱 껍데기

[English](SHELL.md)

**손실 & 채널**에서는 선로 길이를 바꾸면 개략도의 길이 표시가 바뀝니다. **아이 & 신호 품질**에서는 선택한 변조 방식의 송신 레벨 예시를 봅니다. **전원 공급**에서는 입력한 전원면 외곽, 구멍과 포트 배치를 보고, 그림 아래의 포트를 선택해 해당 행을 편집합니다. 각 그림 옆에서 세부 설정을 펼칠 수 있습니다.

`ui/sipi.html`은 하나의 SIPI 앱의 시작점이다. 모듈 탭, 계산 엔진 하나, 상태줄이 있는
한 페이지다. 로컬 서버는 `/sipi.html`(출력된 실행 URL의 출처 뒤, `#token=…` 앞)로
제공하고, 브라우저 스테이징은 다른 페이지와 함께 복사한다. `index.html`, `saved.html`,
`pair-preview.html`은 바뀌지 않았고 그대로 쓸 수 있다.

## 모듈과 경로

| 탭 | 경로 | 내용 |
|---|---|---|
| 1 Impedance & stackup | `#/impedance`(기본) | `pair-preview.html`의 차동 쌍 작업 공간 |
| 2 Loss & channel | `#/channel` | 모델 선로, Touchstone, 혼합 모드, 케스케이드([CHANNEL.ko.md](CHANNEL.ko.md)) |
| 3 Eye & signal quality | `#/eye` | 저장형 NRZ·PAM4 아이 분석([EYE.ko.md](EYE.ko.md)) |
| 4 Power delivery | `#/power` | 목표와 비교한 평면 쌍 PDN 임피던스([POWER.ko.md](POWER.ko.md)) |

경로는 URL 조각(#)을 쓰므로 정적 호스트에 재작성 규칙이 필요 없다. 경로는 화면만
가리키며 입력값은 URL에 넣지 않는다. 모르는 경로는 임피던스 모듈을 연다. 탭을
바꿔도 각 모듈의 상태는 유지된다.

임피던스 모듈은 `pair-preview.html`의 마크업을 읽어 같은 코드(`mountPairPreview`)를
붙이므로, 오래된 결과 처리(아래)를 빼면 두 페이지의 동작은 같다. 계산 요청·한계·저장
파일은 [PAIR_PREVIEW.ko.md](PAIR_PREVIEW.ko.md)와 같다.

## 엔진, 진행, 결과

- 머리글의 엔진 칩은 결과를 만든 엔진을 표시한다. SIPI 버전과, 브라우저에서는 엔진
  커밋이다. 누르면 공유 커밋, Pyodide 버전, 자산 manifest SHA-256, WebAssembly 힙
  (브라우저) 또는 빌드 정보(설치본·Windows 호스트)를 보여 준다. 브라우저의 첫 계산
  전에는 엔진이 적재되지 않으며, **Load the engine now**로 계산 없이 적재할 수 있다.
- 상태줄은 적재 단계(검사한 MB 포함), 계산 경과 시간, 마지막 계산 시간 또는 실패·취소를
  차례로 보여 준다. 취소는 여전히 Worker(브라우저)나 계산 프로세스(로컬 호스트)를 멈추며,
  다음 브라우저 계산은 엔진을 다시 적재한다.
- 입력을 고친 뒤에도 결과는 보이지만 **Out of date**로 표시되고 흐리게, 취소선으로
  나타나며, 다시 계산할 때까지 내보내기나 비교 A로 남기기를 할 수 없다. 단독
  `pair-preview.html`은 예전처럼 결과를 숨긴다.
- 작업 동안 키보드 포커스가 유지된다. 눈·TDR·전원 패널에서는 단면 양식처럼 작업 중
  포커스가 **Cancel**로 옮겨 가고, 모든 패널에서 작업이 끝나면 그 사이 다른 곳으로 옮기지
  않았다면 작업을 시작한 컨트롤로 돌아온다.

## 휴대폰의 선폭 찾기

제약 기기(휴대폰·태블릿 크기의 터치 화면, 메모리를 4 GB 이하로 알리는 브라우저, 모바일
사용자 에이전트)에서는 선폭 찾기와 연구를 시작하지 않는다. 모듈은 컴퓨터에서만 실행할
수 있다고 알리고, **Save input for a computer**는 찾기 입력을 저장 문서
(`sipi-width-search.json`, 엔진이 전계 풀이 없이 만듦)로 내려받는다. SIPI 데스크톱
앱에서 열거나 `sipi run sipi-width-search.json --output result.json`으로 실행한다.
단일 계산과 도체 손실은 기기에서 그대로 실행된다. 기기 판정은 경험칙이며 남은 메모리를
잰 것이 아니다.

## 브라우저의 프로젝트

모듈 위 프로젝트 줄은 한 프로젝트의 여러 설계를 이 브라우저(IndexedDB)에 보관하므로
다시 불러와도 남는다. **Copy as new design**은 현재 입력을 복제하고, 목록으로 설계를
바꾸며(설계마다 입력과 재료 라벨이 따로 있다), **Design name**으로 이름을 바꾸고,
**Delete design**은 아직 프로젝트 파일에 없는 설계를 확인 후 지운다. 결과는 저장하지
않으므로 설계를 바꾸거나 다시 불러온 뒤에는 다시 계산한다. 입력 중인 프로젝트 제목이나
설계 이름은 엔진 상태가 바뀌어도 그대로 남고, 칸을 벗어날 때 저장된다.

- **Export project**는 엔진의 프로젝트 동작으로 `sipi-project.json`(엔진 `sipi.project/1`
  파일)을 만든다. 처음에는 프로젝트를 만들고, 그 뒤로는 설계를 제자리에서 갱신하고 새
  설계를 더하므로 연 파일에 있던 기록이 유지된다. 데스크톱 앱과 `index.html`에서 열린다.
  파일에 든 설계는 지울 수 없고(엔진이 이력을 보존), 파일이 생긴 뒤에는 프로젝트 제목이
  고정된다.
- **Open file…**은 `sipi.project/1` 파일을 열거나(모든 설계가 편집 가능한 대칭
  microstrip·stripline 쌍이어야 하며, 아니면 아무것도 바뀌지 않는다)
  `sipi.template-section/1`·`/2` 설계를 더한다.
- 껍데기의 새 설계는 `sipi.template-section/2`다. 연 버전 1 설계는 내보낼 때도 버전 1로
  남는다. 선폭 찾기·연구 문서는 엔진처럼 버전 1 상자를 쓴다. 쌍 양식은 항상 상자를
  명시하므로 두 버전의 기하는 같다.
- 재료 라벨·메모와 현재 설계는 엔진 파일 형식에 자리가 없어 이 브라우저에만
  저장한다.
- 줄 아래 안내는 프로젝트가 이 브라우저에만 있는지, 마지막으로 언제 내보냈는지, 저장소를
  쓸 수 없는지(일부 비공개 창 등, 이때는 다시 불러오면 사라짐)를 알린다. 내보내지 않은
  변경이 있으면 다른 프로젝트를 열거나 새로 시작하기 전에 묻는다. 열린 껍데기 페이지 두
  개는 저장된 프로젝트 하나를 함께 쓰며 마지막 변경이 남는다.

계산 중에는 프로젝트 줄이 잠긴다. `node --test workbench/tests/workspace.test.mjs`와
`node workbench/tests/project-workspace-browser.mjs STAGED_DIR`로 확인한다.

## 등록된 모든 단면

정적 브라우저 사이트를 열면 단면 그림 목록이 바로 보인다. 사이트 주소에
`?lang=ko` 또는 `?lang=en`을 붙여 언어를 선택할 수 있다. 다시 방문하면
현재 프로젝트에서 편집하던 카탈로그 설계와 입력값을 이어서 사용한다.

프로젝트 줄의 **Add any cross-section**은 두 안내 쌍 양식이 아니라 엔진에 등록된 모든
템플릿(`sipi._template_registry`)의 카탈로그에서 설계를 시작한다. 레지스트리에 템플릿이
추가되면 workbench를 고치지 않아도 나타난다. **구조 찾아보기**에서 구조 계열과 신호선 배치를
고른 뒤 단면 그림을 누르면 해당 구조의 치수를 편집할 수 있다. 계열이나 배치만 바꾸거나 현재
그림을 다시 고르면 입력값과 결과가 유지된다. 그림의 색은 신호선·접지·유전체·코팅을 구별한다.
**계산 형상 보기**를 누르면 입력한 치수의 단면을 볼 수 있다. 화면은 카탈로그의 템플릿 인수마다 입력란을
만든다. 길이는 mm(`offset`은 부호 있음), 상대 유전율과 손실각은 그냥 수다. 엔진 기본값이
`None`인 인수(상자, 공기 높이, 위쪽 폭, 신호 높이)는 **Automatic**으로 시작한다. 시작값은
모든 템플릿에서 유효한 단면을 만드는 예시이며 공급사 적층이 아니다.

- **Calculate impedance**는 그 템플릿에 양식이 쓰는 값을 보여 준다. 단선은 특성 임피던스,
  대칭 쌍은 차동·공통 임피던스, 비대칭·broadside 계열 쌍은 정방향 차동 임피던스(Ic = 0)다.
  **Save design**이 쓰는 바로 그 문서의 준정적·무손실 결과이므로 자동 상자는 문서 버전을
  따른다(새 설계는 v2). 선폭 찾기와 연구는 안내 양식이 있는 48개 템플릿에만, 그 양식의 정책으로
  제공한다(아래).
- **계산 형상 보기**는 템플릿을 열면 바로 사용할 수 있다. 치수를 수정한 뒤 누르면 바뀐 형상이 표시된다. **구조 개략도 보기**를 누르면 치수가 표시된 도면으로 돌아간다.
- **Save design**과 **Open design**은 `sipi.template-section/2`를 쓴다(연 버전 1 파일은 `/1`
  유지). 연 뒤 고치지 않은 값은 파일의 정확한 수 그대로 저장한다. 입력을 고치면 결과가
  오래됨으로 표시된다.
- 프로젝트에서 카탈로그 설계도 쌍 설계처럼 내보내고 다시 연다. 안내 쌍 양식이 보여 줄 수
  없는 설계(다른 템플릿, 위쪽 폭이 있는 쌍)는 카탈로그 화면에서 열린다. `index.html`은 모든
  설계에 양식이 있을 때만 그런 프로젝트를 연다.

어댑터 동작은 `catalog`(인수 종류·기본값·요약·임피던스 양이 든 템플릿 목록),
`catalog-document`, `catalog-open`, `catalog-analyze`다. 등록된 모든 템플릿을 받으며 48개
workbench 양식은 바꾸지 않는다. `node --test workbench/tests/catalog.test.mjs`,
`node workbench/tests/catalog-browser.mjs STAGED_DIR`,
`python -m pytest -q workbench/tests/test_catalog.py`로 확인한다.

### 값 찾기, 공차 연구, 컴퓨터 결과

안내 workbench 양식이 있는 48개 단면과, 가장 가까운 양식의 탐색 정책으로 검증한 카탈로그
템플릿 23개(0.5 Ω 기본값, [CATALOG_TOOLS.ko.md](CATALOG_TOOLS.ko.md): 방법, 템플릿별 시간·메시 점 수)에서는
카탈로그 화면에 도구 세 가지가 더해진다. 나머지 등록 템플릿 1개는 탐색·연구 정책이 검증될
때까지 **Calculate**만 쓸 수 있다고 분명히 표시한다.

- **Find a value**는 명시한 범위 안에서 목표 임피던스가 되는 선폭(비대칭 쌍은 고른 왼쪽
  또는 오른쪽 선폭, 검증된 카탈로그 템플릿은 그 문서에 적힌 선폭만)을 찾는다. 그 템플릿에 대해 검토된 workbench 탐색을 쓴다. 처음 결과와
  따로 세분한 결과가 허용오차를 만족해야 하며(자동 메시에서는 첫 세분 확인이 빗나가면 세분 메시에서 최대 세 번
  보정하고, 고정 메시에서는 처음 결과도 만족해야 함; [COST.ko.md](COST.ko.md#선폭-찾기-기본값)), 32회 평가·300,000점 한계와 찾기의 15분 시간
  한계 안에서 동작한다. 범위가 목표를 감싸지 않으면 탐색 이력과 함께 실패한다. **Use this value**는 찾은
  값을 양식에 넣으며, 결과는 다시 계산해야 한다.
- **Tolerance study**는 그 템플릿에 검토된 입력 중 하나(sweep) 또는 한두 개(corners,
  독립 균등 표본)를 바꾸며, 모든 표본에 공칭 메시를 쓴다. 실패 표본은 표에 남고 요약은
  보류된다. 균등 표본은 제조 수율을 보증하지 않는다. **Export study**는 요청과 전체 응답을
  내려받는다.
- 탐색과 연구는 현재 설계의 엔진 확정 매개변수로 실행하므로 자동 상자는 문서 버전에
  기록된 상자다.
- 휴대폰 등 제약 기기에서는 둘 다 시작하지 않고, 껍데기가 탐색을 컴퓨터용 문서로 저장한다
  (`sipi run FILE --output result.json`).
- **Result from a computer**는 그 `sipi.execution-receipt/1`을 다시 실행하지 않고 연다. 어댑터의
  `receipt-open`은 영수증 자신의 입력과 제어값으로 요청 ID를 다시 계산해 ID·입력 해시·실행
  입력이 일치하는지 알린다. 고친 영수증은 경고와 함께 보이며 값을 적용할 수 없다. 현재
  템플릿의 일치하는 탐색 결과는 **Use this value**로 적용할 수 있다.

`node --test workbench/tests/catalog-tools.test.mjs`,
`node workbench/tests/catalog-browser.mjs STAGED_DIR`,
`node workbench/tests/catalog-tools-browser.mjs STAGED_DIR`(실엔진에서는 카탈로그의
`coupled_microstrip`을 100 Ω, 기본 허용오차 0.5 Ω으로 선폭 찾기를 두 번 실행한다. 같은 요청의
네이티브 실행은 세분 차이 0.054 Ω으로 통과한다), `python -m pytest -q workbench/tests/test_receipt_open.py`,
`python -m pytest -q workbench/tests/test_catalog_search.py`로 확인한다.

## 검사

```sh
node --test workbench/tests/jobs.test.mjs
node workbench/tests/shell-browser.mjs STAGED_DIR
```

브라우저 검사는 경로와 방문 기록, 모듈 화면, 적재·계산 상태, 결과 옆의 엔진 정보와
manifest 해시, 오래됨 표시, 데스크톱 선폭 찾기, 휴대폰 넘기기와 저장 파일, 휴대폰 계산,
휴대폰 화면 넘침, 원격 요청 없음을 확인한다.

`node workbench/tests/i18n-browser.mjs STAGED_DIR`는 브라우저가 계산한 접근 가능한 이름으로
언어 전환 단추와 예시 단추의 이름에 화면에 보이는 글자가 두 언어 모두 들어 있는지(WCAG 2.5.3),
`index.html` 머리글 링크의 명암비가 4.5:1 이상인지도 확인한다. 이는 헤드리스 Chromium의
자동 검사일 뿐이며, 실제 화면 낭독기(VoiceOver, NVDA, JAWS, TalkBack)로는 써 보지 않았다.

`node workbench/tests/a11y-browser.mjs STAGED_DIR`(약 1분)는 계산된 스타일로 1280 × 900에서
`sipi.html`(`#/impedance`, `#/channel`, `#/eye`, `#/power`, 영어·한국어), `index.html`,
`saved.html`을 확인한다: 보이는 글자마다 뒤 배경과의 명암이 WCAG 1.4.3 AA(4.5:1, 큰 글자 3:1)를
넘는지(비활성 컨트롤과 보조 기술에서 숨긴 글자는 예외), 보이는 `main` 랜드마크가 정확히 하나이고
다른 랜드마크 안에 있지 않은지, 보이는 1단계 제목이 정확히 하나인지. `#routes`가 모든 모듈을 감싸는
페이지의 유일한 `main`이며, 안내 쌍 양식은 일반 컨테이너(`#pair-view`)로 들어온다. 배경 그림 위에
그린 글자(단면 그림의 이름표)는 재지 않고 드라이버 출력에 목록으로 남긴다. 같은 페이지를 axe-core
4.14.1(2026-12-09, 의존성이 아닌 임시 사본)로 자동 검사하면 명암·랜드마크·제목 지적은 없고, 쌍 그림의
편집 가능한 치수 다섯 개(`g[data-dimension]`, 이름 «Edit trace width» 등)의 이름에 보이는 값이 들어
있지 않다는 지적(WCAG 2.5.3)은 남으며 이번에는 바꾸지 않았다.
