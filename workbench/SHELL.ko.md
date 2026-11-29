# 앱 껍데기

[English](SHELL.md)

`ui/sipi.html`은 하나의 SIPI 앱의 시작점이다. 모듈 탭, 계산 엔진 하나, 상태줄이 있는
한 페이지다. 로컬 서버는 `/sipi.html`(출력된 실행 URL의 출처 뒤, `#token=…` 앞)로
제공하고, 브라우저 스테이징은 다른 페이지와 함께 복사한다. `index.html`, `saved.html`,
`pair-preview.html`은 바뀌지 않았고 그대로 쓸 수 있다.

## 모듈과 경로

| 탭 | 경로 | 내용 |
|---|---|---|
| 1 Impedance & stackup | `#/impedance`(기본) | `pair-preview.html`의 차동 쌍 작업 공간 |
| 2 Loss & channel | `#/channel` | 아직 없음 |
| 3 Eye & signal quality | `#/eye` | 아직 없음 |
| 4 Power delivery | `#/power` | 아직 없음 |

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
않으므로 설계를 바꾸거나 다시 불러온 뒤에는 다시 계산한다.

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

## 검사

```sh
node --test workbench/tests/jobs.test.mjs
node workbench/tests/shell-browser.mjs STAGED_DIR
```

브라우저 검사는 경로와 방문 기록, 자리 화면, 적재·계산 상태, 결과 옆의 엔진 정보와
manifest 해시, 오래됨 표시, 데스크톱 선폭 찾기, 휴대폰 넘기기와 저장 파일, 휴대폰 계산,
휴대폰 화면 넘침, 원격 요청 없음을 확인한다.
