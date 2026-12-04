# 참고 문서

[English](reference.md)

필요한 작업에 맞는 장을 고르세요. 각 장은 먼저 사용할 경로를 안내하고, 그 뒤에 전문
방법과 저장 형식을 모았습니다. 제품 참고 문서 전체를 여기서 찾을 수 있습니다.
처음 계산한다면 [시작하기](getting-started.ko.md)를, 실제 구조에 맞는 형상·유전체·도체 손실
선택은 [모델 선택 안내](choose-model.ko.md)를 보세요. 작업 전체 흐름은
[사용 가이드](guide.ko.md)에 있습니다.

문서가 있다는 것이 실험 기능의 상태나 릴리스 배포 여부를 바꾸지는 않습니다. 각 페이지의
입력, 단위, 결과, 검증과 적용 한계를 함께 확인하세요.

```{toctree}
:hidden:
:maxdepth: 1

choose-model
reference/api
reference/geometry
reference/materials
reference/extraction
reference/design
reference/networks
reference/time
reference/power
reference/accuracy
reference/workflows
```

## API, 단위, 저장 형식

공개 이름, 단위 또는 저장 입력의 버전별 형식을 찾습니다. [이 장 열기](reference/api.ko.md)

## 형상과 단면 템플릿

접지 평면, 유전체 층, 대칭·비대칭 쌍과 코팅을 선택합니다. [이 장 열기](reference/geometry.ko.md)

## 재료와 도체 손실

데이터시트, 유전체 측정값과 동박 자료를 명시적인 모델로 만듭니다. [이 장 열기](reference/materials.ko.md)

## 전송선 추출과 수치 방법

선로·전류 계산을 선택하고 단위 길이 RLGC 결과를 읽습니다. [이 장 열기](reference/extraction.ko.md)

## 설계, 공차, 수율

치수 목표에서 세분 검사, 제조 표본과 후보 선택으로 진행합니다. [이 장 열기](reference/design.ko.md)

## 네트워크와 주파수 응답

Touchstone을 읽고 채널을 연결하며 손실, 지연과 누화를 확인합니다. [이 장 열기](reference/networks.ko.md)

## 시간 응답과 아이

주기 응답, 시작 응답, 주파수 자료의 TDR 또는 저장 아이 연구를 선택합니다. [이 장 열기](reference/time.ko.md)

## 전원 무결성과 비아

DC 평면 전압 강하에서 시작하고 별도의 AC 평면, 비아와 유한 3D 정전용량 모델을 찾습니다. [이 장 열기](reference/power.ko.md)

## 정확도와 검증

사용한 물리량과 수치 방법을 평가하고 완료, 허용오차 충족과 판정 유보를 구분합니다. [이 장 열기](reference/accuracy.ko.md)

## 저장 작업 흐름과 응용 프로그램

저장 입력을 실행하고 실행 기록을 확인하며 지원되는 앱·SDK 경로를 찾습니다. [이 장 열기](reference/workflows.ko.md)

## 유지보수 자료

[문서 작성·빌드와 개발 자료](documentation.ko.md)에서 유지보수 경로를 확인하세요.

```{toctree}
:hidden:
:maxdepth: 1

documentation
```
