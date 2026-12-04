# 시작하기

[English](getting-started.md)

[첫 마이크로스트립 튜토리얼](locales/ko/pages/packages/sipi/tutorials/01-first-microstrip.md)부터
시작하세요. 개발 소스와 대응하는 엔진 의존성을 설치하는 방법, 처음부터 끝까지
실행할 수 있는 첫 계산을 설명합니다. 다른 예제를 실행하기 전에 이 설치 절차를
따르세요.

## 계산 방법 선택하기

| 사용 방법 | 이런 경우에 사용 | 안내 |
| --- | --- | --- |
| Python | 모델을 만들고 배열을 살펴보거나 스터디를 자동화할 때 | [첫 마이크로스트립](locales/ko/pages/packages/sipi/tutorials/01-first-microstrip.md) |
| 로컬 작업 화면 | 설치한 개발 휠의 입력을 브라우저에서 편집할 때 | [로컬 작업 화면](locales/ko/pages/packages/sipi/local_ui.md) |
| 저장 입력과 명령줄 | 계산을 재현하고 입력·실행 영수증을 보존할 때 | [저장 입력 튜토리얼](locales/ko/pages/packages/sipi/tutorials/05-saved-inputs-and-receipts.md), [명령줄 참고](locales/ko/pages/packages/sipi/cli.md) |
| CSV 표 | 적층 표를 저장 입력으로, 계산 결과를 표로 바꿀 때 | [적층·결과 표 교환](locales/ko/pages/packages/sipi/table_exchange.md) |

로컬 작업 화면에는 설치된 Python 엔진이 필요합니다. 이 기능이 있다는 것이
공개 웹 계산기나 독립 실행 파일의 배포를 뜻하지는 않습니다. 각 배포 경로의
상태는 [릴리스 준비 상태](release.ko.md)에서 따로 관리합니다.

## 첫 단계

튜토리얼 1–6은 모델, 단위, 범위가 정해진 설계 탐색, 수치 검사를 소개합니다.
실행 가능한 Python 코드는 기존 문서 예제 검사에 포함되어 있습니다.

```{toctree}
:maxdepth: 1

packages/sipi/tutorials/README
packages/sipi/tutorials/01-first-microstrip
packages/sipi/tutorials/02-differential-pair
packages/sipi/tutorials/03-materials-and-loss
packages/sipi/tutorials/04-tolerance-and-yield
packages/sipi/tutorials/05-saved-inputs-and-receipts
packages/sipi/tutorials/06-reading-accuracy
```

## 손실과 채널

튜토리얼 3의 재료·전송선 모델에서 이어집니다. 네트워크를 비교할 때는 기준
임피던스, 포트 순서, 소스·부하 조건을 지정하세요.

```{toctree}
:maxdepth: 1

packages/sipi/tutorials/07-line-s-parameters
packages/sipi/tutorials/08-touchstone
packages/sipi/tutorials/09-mixed-mode-and-crosstalk
packages/sipi/tutorials/10-cascading-a-channel
packages/sipi/tutorials/11-periodic-response
```

## 아이와 신호 품질

튜토리얼 12–18은 실험 단계의 아이 분석 함수를 사용합니다. 입력과 결과를
보존할 때는 지원되는 저장 형식인
[`sipi.eye/1` 문서](locales/ko/pages/packages/sipi/eye_document.md)를 사용하세요.
BER이나 아이 개구를 해석하기 전에 진단 결과와 모델의 한계를 읽으세요.

```{toctree}
:maxdepth: 1

packages/sipi/tutorials/12-channel-pulse-response
packages/sipi/tutorials/13-bit-and-statistical-eyes
packages/sipi/tutorials/14-equalization
packages/sipi/tutorials/15-crosstalk-aggressors
packages/sipi/tutorials/16-saved-eye-documents
packages/sipi/tutorials/17-pam4
packages/sipi/tutorials/18-materials-and-the-eye
```

다음에는 [사용 가이드](guide.ko.md)에서 작업 흐름을 찾거나,
[참고 문서 목록](reference.ko.md)에서 입력·단위·한계를 확인하세요.
