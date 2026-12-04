# 분석별 안내

[English](guide.md)

<span id="user-guide"></span>

설계 질문에 맞는 실습 하나를 고르세요. 각 실습에서 계산기를 열어 입력을 바꾸고 결과를 해석할 수 있습니다.

## 단면과 임피던스

**[100 Ω 차동 쌍의 선폭 찾기](trace-width.ko.md)**

고정할 간격과 바꿀 선폭을 정한 뒤 목표가 제조 범위 안에 들어오는지 확인합니다.

## 네트워크, 채널, Touchstone

**[채널의 전달 손실 읽기](channel-loss.ko.md)**

선로 모델이나 측정 파일을 열고 관심 주파수에서 S21과 S11을 구별합니다.

## 시간 응답과 아이

**[수신단 아이 열림 확인하기](receiver-eye.ko.md)**

채널을 선택하고 아이 높이(V)와 폭(UI)을 같은 신호 조건에서 비교합니다.

## 전원 무결성

**[전원망의 목표 초과 구간 찾기](power-target.ko.md)**

부하가 보는 임피던스와 목표 mΩ을 비교하고 초과 주파수를 그래프에서 찾습니다.

[직류 전압 강하 실습](power-plane-drop.ko.md)에서는 평면에 전류가 흐를 때 두 부하에 걸리는 전압을 비교합니다.

## 실습 전체 목록

[18개 수치 예제](locales/ko/pages/packages/sipi/tutorials/README.md) · [입력 저장과 재실행](reproduce.ko.md)

```{toctree}
:hidden:
:maxdepth: 1

trace-width
channel-loss
receiver-eye
power-target
packages/sipi/tutorials/README
power-plane-drop
```
