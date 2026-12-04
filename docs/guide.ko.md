# 사용 가이드

[English](guide.md)

아래에서 할 일을 고르고 연결된 튜토리얼이나 규약을 읽으세요. 처음 설치한다면
[시작하기](getting-started.ko.md)를 먼저 따라 하세요. 여기서 다루는 대표 흐름
이외의 세부 모델은 [참고 문서 목록](reference.ko.md)에 있습니다.

## 단면과 임피던스

[마이크로스트립](locales/ko/pages/packages/sipi/tutorials/01-first-microstrip.md)이나
[차동 쌍](locales/ko/pages/packages/sipi/tutorials/02-differential-pair.md)부터 시작하세요.
[단면 개요](locales/ko/pages/packages/sipi/overview.md)는 형상과 단위를,
[템플릿과 설계](locales/ko/pages/packages/sipi/design.md)는 저장 입력과 범위가 정해진
목표 탐색을 설명합니다. 사다리꼴 배선과 평면 코팅에는
[제조 단면](locales/ko/pages/packages/sipi/manufacturing_sections.md)을,
국소 형상을 직접 지정할 때는 [다각형 단면](locales/ko/pages/packages/sipi/polygon_sections.md)을
참고하세요.

[메시와 상자 민감도](locales/ko/pages/packages/sipi/tutorials/06-reading-accuracy.md)는
따로 확인하세요. [선택적 정확도 추정](locales/ko/pages/packages/sipi/accuracy.md)은
가정과 측정 범위를 명시하며, 모든 경우에 성립하는 오차 상한은 아닙니다.

## 재료, 손실, 제조 편차

[재료 튜토리얼](locales/ko/pages/packages/sipi/tutorials/03-materials-and-loss.md)은
유전체·도체 모델을 전송선 손실과 연결합니다.
[분산 유전체](locales/ko/pages/packages/sipi/dielectrics.md),
[Debye 피팅](locales/ko/pages/packages/sipi/dielectric_fit.md),
[도체 표면 손실](locales/ko/pages/packages/sipi/conductor.md),
[표면 거칠기](locales/ko/pages/packages/sipi/roughness.md)로 이어서 읽으세요.
각 모델의 주파수, 표피 깊이, 형상 조건은 서로 다릅니다.

제조 편차는 [공차와 수율 튜토리얼](locales/ko/pages/packages/sipi/tutorials/04-tolerance-and-yield.md)부터
살펴보세요. [스터디](locales/ko/pages/packages/sipi/study.md)는 실패한 행과 상관된
표본을 보존하고, [수율 계산](locales/ko/pages/packages/sipi/yield.md)은 신뢰구간의
가정을 명시합니다.

## 네트워크, 채널, Touchstone

[전송선 S-매개변수](locales/ko/pages/packages/sipi/tutorials/07-line-s-parameters.md)를
계산한 뒤 [Touchstone 데이터 교환](locales/ko/pages/packages/sipi/tutorials/08-touchstone.md)을
따라 하세요. 혼합 모드와 잡음 선택은
[Touchstone 2.0 규약](locales/ko/pages/packages/sipi/touchstone2.md)을, 포트 대응과
주파수 정렬은 [네트워크 비교](locales/ko/pages/packages/sipi/network_comparison.md)를
참고하세요.

차동 채널에는 [혼합 모드와 누화](locales/ko/pages/packages/sipi/tutorials/09-mixed-mode-and-crosstalk.md)를,
소자 연결에는 [채널 조립](locales/ko/pages/packages/sipi/tutorials/10-cascading-a-channel.md)을,
소스·부하 전압과 전류, NEXT/FEXT에는 [종단](locales/ko/pages/packages/sipi/termination.md)을
사용하세요. [비아](locales/ko/pages/packages/sipi/via.md)와
[차동 비아](locales/ko/pages/packages/sipi/via_pair.md) 모델은 각각 단면 가정과
주파수 한계를 명시합니다.

## 시간 응답과 아이

[주기 응답](locales/ko/pages/packages/sipi/tutorials/11-periodic-response.md)은 DC와
고조파를 지정해 계산합니다. [무손실 기동](locales/ko/pages/packages/sipi/startup.md)과
[유한 RLGC 회로](locales/ko/pages/packages/sipi/rlgc_startup.md)는 서로 다른 초기값
모델입니다. 가진과 경계 조건에 맞는 모델을 고르세요.

표본화한 채널의 아이 분석은
[펄스 응답](locales/ko/pages/packages/sipi/tutorials/12-channel-pulse-response.md)부터
시작해 [비트·통계 아이](locales/ko/pages/packages/sipi/tutorials/13-bit-and-statistical-eyes.md),
[등화](locales/ko/pages/packages/sipi/tutorials/14-equalization.md),
[PAM4](locales/ko/pages/packages/sipi/tutorials/17-pam4.md)로 이어집니다.
이 실험 단계 계산은 진단 결과와 가정을 제공합니다. 재현할 입력은
[저장 아이 문서](locales/ko/pages/packages/sipi/eye_document.md)로 보존하세요.

## 전원 무결성

[단면 개요의 DC 평면 부분](locales/ko/pages/packages/sipi/overview.md)은 `PowerPlane`,
전압 강하, 단자 전류를 설명합니다.
[평면 쌍 임피던스](locales/ko/pages/packages/sipi/plane_pair.md)와
[전원 분배망 모델](locales/ko/pages/packages/sipi/pdn.md)은 하나의 평면 쌍을 다루는
실험 기능입니다. 보드에 적용하기 전에 가진, 경계, 모델의 한계를 확인하세요.

## 저장, 실행, 비교

[저장 입력 튜토리얼](locales/ko/pages/packages/sipi/tutorials/05-saved-inputs-and-receipts.md)은
버전이 있는 문서와 실행 영수증을 소개합니다.
[명령줄](locales/ko/pages/packages/sipi/cli.md),
[JSON 스키마](locales/ko/pages/packages/sipi/json_schemas.md),
[실행 기록](locales/ko/pages/packages/sipi/execution_record.md),
[프로젝트](locales/ko/pages/packages/sipi/project.md),
[표 교환](locales/ko/pages/packages/sipi/table_exchange.md)으로 이어서 읽으세요.
[로컬 작업 화면](locales/ko/pages/packages/sipi/local_ui.md)은 설치된 엔진을 그래픽
화면에서 사용하게 해 줍니다. [웹 계산 비용](locales/ko/pages/packages/sipi/web_cost.md)은
계산 예산과 브라우저의 한계를 설명합니다.

정확한 이름과 단위는 [공개 API](locales/ko/pages/packages/sipi/api.md)와
[영한 용어집](locales/ko/pages/packages/sipi/glossary.md)에서 확인하세요.
