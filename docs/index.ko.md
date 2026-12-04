# SIPI 문서

[English](index.md)

SIPI는 PCB 연결 구조의 신호 무결성과 전원 무결성을 해석합니다. 단면에서
전송선 매개변수를 추출하고, 재료·도체·종단 모델을 지정해 채널을 분석할 수
있습니다. Python, 저장한 JSON 입력, 로컬 작업 화면은 같은 계산 엔진을 사용합니다.

## 필요한 문서부터 시작하기

| 하고 싶은 일 | 시작할 문서 |
| --- | --- |
| SIPI를 설치하고 첫 전송선 계산하기 | [시작하기](getting-started.ko.md) |
| 예제를 순서대로 따라 하기 | [튜토리얼 18편](locales/ko/pages/packages/sipi/tutorials/README.md): 마이크로스트립, 차동 쌍, 손실, 채널, 아이 |
| 설계 과제에 맞는 계산 흐름 찾기 | [사용 가이드](guide.ko.md) |
| 입력·결과·모델의 규약 확인하기 | [참고 문서](reference.ko.md), [공개 API](locales/ko/pages/packages/sipi/api.md), [JSON 스키마](locales/ko/pages/packages/sipi/json_schemas.md) |
| 정확도 결과의 의미 이해하기 | [정확도 읽기](locales/ko/pages/packages/sipi/tutorials/06-reading-accuracy.md), [선택적 정확도 추정](locales/ko/pages/packages/sipi/accuracy.md) |

```{toctree}
:hidden:
:maxdepth: 2
:caption: SIPI 사용

getting-started
guide
reference
```

## 모델의 조건과 함께 결과 읽기

별도 설명이 없으면 길이는 미터이고 결과는 SI 단위입니다. 준정적 단면 계산은
일반적인 3차원 전파 해석 모델과 다릅니다. 메시 세분, 외부 경계, 재료와 도체
모델의 가정이 결과에 영향을 줍니다. 설계에 계산값을 사용하기 전에 무엇을
확인해야 하는지는 [정확도 튜토리얼](locales/ko/pages/packages/sipi/tutorials/06-reading-accuracy.md)을
참고하세요.

이 문서는 개발 중인 소스를 설명합니다. [첫 튜토리얼](locales/ko/pages/packages/sipi/tutorials/01-first-microstrip.md)에
따라 대응하는 엔진 의존성을 설치하세요. 아직 릴리스하지 않은 빌드는 패키지
버전만으로 구분할 수 없습니다. 저수준 아이 분석 API와 전원·접지 평면 쌍 API를
포함한 실험 기능은 해당 참고 문서에 한계를 명시합니다. 패키지·브라우저·실행 파일
배포 상태는 [릴리스 준비 상태](release.ko.md)에서 확인할 수 있습니다.

## 개발과 검증

[문서 빌드와 기여 방법](documentation.ko.md), [제품 구조](architecture.ko.md),
[개발·검증 절차](development.ko.md)를 확인하세요.
[릴리스 점검표](release.ko.md), [분리 검증 기록](migration-validation.ko.md),
[제3자 소프트웨어 고지](third-party.md)는 배포 조건과 출처를 설명합니다.

```{toctree}
:hidden:
:maxdepth: 1
:caption: 개발

documentation
architecture
development
release
migration-validation
third-party
```
