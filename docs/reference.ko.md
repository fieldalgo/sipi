# API 레퍼런스

[English](reference.md)

[공개 Python API](locales/ko/pages/packages/sipi/api.md)에서 함수와 인자를 찾고, [단위와 용어](locales/ko/pages/packages/sipi/glossary.md) 또는 [저장 형식](locales/ko/pages/packages/sipi/json_schemas.md)에서 입력과 결과의 의미를 확인하세요.

[모델 선택 안내](choose-model.ko.md)는 적층과 주파수 조건에 맞는 계산 방법을 설명합니다. 특정 입력값이나 결과의 정의가 필요하면 아래에서 해당 주제를 선택하세요.

## 단면과 재료

- **[형상과 단면 템플릿](reference/geometry.ko.md)** — 접지면, 유전체 층과 배선 배치
- **[재료와 도체 손실](reference/materials.ko.md)** — 유전율, 손실 탄젠트와 동박 특성
- **[전송선 추출](reference/extraction.ko.md)** — 단위 길이당 RLGC와 계산 방법
- **[설계와 제조 공차](reference/design.ko.md)** — 목표값, 허용오차와 수율

## 채널과 전원망

- **[네트워크와 주파수 응답](reference/networks.ko.md)** — S 파라미터, Touchstone, 손실과 지연
- **[시간 응답과 아이](reference/time.ko.md)** — 펄스, TDR와 통계 아이
- **[전원 무결성과 비아](reference/power.ko.md)** — 직류 전압 강하와 주파수별 평면 임피던스

## 검증과 자동화

- **[정확도와 검증](reference/accuracy.ko.md)** — 메시 세분, 수렴과 판정 기준
- **[API, 단위와 저장 형식](reference/api.ko.md)** — 함수 인수, 물리량과 파일 버전
- **[저장과 실행](reference/workflows.ko.md)** — 저장 입력과 실행 기록, 앱과 SDK

[개발·문서 작성 안내](documentation.ko.md)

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
reference/workflows
```
