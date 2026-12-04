# SIPI 문서

[English](index.md)

**버전** {sub-ref}`release`

**바로가기**　[소스 저장소](https://github.com/fieldalgo/sipi) | [문제 제보](https://github.com/fieldalgo/sipi/issues) | [기여 안내](../CONTRIBUTING.md) | [FieldAlgo](https://fieldalgo.com)

SIPI는 PCB와 패키지의 신호·전원 무결성을 분석합니다. 배선의 단면에서 임피던스를 구하고, 채널을 지나는 신호의 손실과 아이 열림을 살펴보거나, 전원망의 임피던스를 부하의 목표값과 비교할 수 있습니다.

적층과 선폭을 알고 있다면 [첫 임피던스 계산](getting-started.ko.md)부터, 전원 리플이 궁금하다면 [첫 전원망 계산](power-target.ko.md)부터 시작하세요. [학습 교재](learn/index.ko.md)에서는 예제에 쓰인 물리량을 그림과 함께 설명합니다.

::::{grid} 1 2 2 3
:gutter: 3

:::{grid-item-card} 시작하기
:link: getting-started/index
:link-type: doc

브라우저에서 첫 단면이나 전원망을 계산하고 결과를 확인합니다.
:::

:::{grid-item-card} 배우기
:link: learn/index
:link-type: doc

배선 단면과 전원망 예제로 신호와 전원의 원리를 익힙니다.
:::

:::{grid-item-card} 사용자 가이드
:link: guide
:link-type: doc

선폭, 채널, 아이와 전원망을 설계 질문에 맞게 분석합니다.
:::

:::{grid-item-card} API 레퍼런스
:link: reference
:link-type: doc

함수 인자, 단위, 모델의 결과와 저장 형식을 찾습니다.
:::

:::{grid-item-card} 이론과 검증
:link: theory/index
:link-type: doc

모델의 가정과 수치 오차를 살펴보고 계산값을 검증합니다.
:::

:::{grid-item-card} 개발자 가이드
:link: development/index
:link-type: doc

소스를 설치하고 테스트를 실행하거나 문서를 수정합니다.
:::

::::

## 먼저 확인할 입력과 단위

| 항목 | SIPI에서의 의미 |
| --- | --- |
| 배선 치수 | 단면 계산기에는 mm로, Python 단면 함수에는 m로 입력합니다. 구리 두께 35 µm는 0.035 mm입니다. |
| 배선 간격 | 같은 층의 차동 쌍에서 S는 두 도체의 마주 보는 가장자리 사이 거리입니다. |
| 포트 순서 | S21은 포트 1에서 보낸 신호가 포트 2에 전달되는 비입니다. Touchstone 파일의 포트 순서를 확인하세요. |
| 전원망 목표 | 허용 전압 변동을 부하 전류 변화량으로 나눕니다. 50 mV / 2 A는 25 mΩ입니다. |

## 이어서 공부하기

[신호 경로 교재](learn/signal-path.ko.md)에서는 단면에서 구한 임피던스가 반사와 아이 열림에 어떻게 연결되는지 따라갑니다. [전원망 교재](learn/power-path.ko.md)에서는 부하의 전압 요구를 주파수별 임피던스 기준으로 바꾸고, 초과 구간을 그래프에서 읽습니다.

```{toctree}
:hidden:
:maxdepth: 1

시작하기 <getting-started/index>
배우기 <learn/index>
사용자 가이드 <guide>
API 레퍼런스 <reference>
이론과 검증 <theory/index>
개발자 가이드 <development/index>
```
