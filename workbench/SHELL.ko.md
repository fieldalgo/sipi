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

## 검사

```sh
node --test workbench/tests/jobs.test.mjs
node workbench/tests/shell-browser.mjs STAGED_DIR
```

브라우저 검사는 경로와 방문 기록, 자리 화면, 적재·계산 상태, 결과 옆의 엔진 정보와
manifest 해시, 오래됨 표시, 데스크톱 선폭 찾기, 휴대폰 넘기기와 저장 파일, 휴대폰 계산,
휴대폰 화면 넘침, 원격 요청 없음을 확인한다.
