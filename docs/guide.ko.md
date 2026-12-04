# 설계 실습

[English](guide.md)

내가 결정해야 할 설계 문제에서 시작하세요. [첫 계산](getting-started.ko.md)에서는 로컬 Workbench와 Python으로 같은 단면을 다룹니다. 아래 실습은 각 문제에 필요한 입력과 결과에서 읽을 값을 안내합니다.

## 단면과 임피던스

**목표 임피던스를 얻으려면 배선 폭이 얼마여야 할까요?** 적층도에서 기준면의 위치, 유전체 높이, 구리 두께를 확인하세요. 선폭과 간격 중 무엇을 바꿀 수 있는지도 정합니다. 코팅·기준면 개구·비대칭 쌍처럼 형상이 다르면 [단면과 모델 선택](choose-model.ko.md)부터 보세요.

[100 Ω 차동 쌍의 선폭 찾기](locales/ko/pages/packages/sipi/tutorials/02-differential-pair.md)에서는 같은 폭의 배선 두 개를 놓고, 사이 간격을 고정한 채 폭을 바꿉니다. 찾은 값을 채택하기 전에 메시를 세분해도 허용 범위 안인지 확인합니다. 배선이 하나라면 [첫 마이크로스트립](locales/ko/pages/packages/sipi/tutorials/01-first-microstrip.md)에서 시작하세요.

### 재료, 손실, 제조 편차

공칭 치수에서 목표를 만족해도 제조 후에는 결과가 달라집니다. [제조 공차를 바꾸는 실습](locales/ko/pages/packages/sipi/tutorials/04-tolerance-and-yield.md)에서 어느 표본이 규격 안에 들어오는지 확인하고, 계산에 실패한 표본도 결과에 남기세요. 관심 대상이 손실이라면 선로를 채널로 변환하기 전에 [유전체와 도체의 손실 모델](locales/ko/pages/packages/sipi/tutorials/03-materials-and-loss.md)을 고릅니다.

## 네트워크, 채널, Touchstone

**관심 주파수에서 수신단에 신호가 얼마나 전달될까요?** 단면과 재료의 손실 특성을 알면 [선로를 2포트 네트워크로 계산](locales/ko/pages/packages/sipi/tutorials/07-line-s-parameters.md)해 설계 길이에서 전달과 반사를 읽습니다. 이미 측정한 S 파라미터가 있다면 [Touchstone 파일](locales/ko/pages/packages/sipi/tutorials/08-touchstone.md)부터 시작하세요. 두 곡선을 비교하기 전에 포트 순서, 기준 임피던스와 주파수 표본을 맞춥니다.

같은 포트 정의로 [차동 채널과 누화](locales/ko/pages/packages/sipi/tutorials/09-mixed-mode-and-crosstalk.md)를 계산하거나 [커패시터·선로·패드를 연결](locales/ko/pages/packages/sipi/tutorials/10-cascading-a-channel.md)할 수 있습니다. 반복 클록을 인가하려면 [주기 응답 실습](locales/ko/pages/packages/sipi/tutorials/11-periodic-response.md)으로 이어가세요.

## 시간 응답과 아이

**수신기가 비트를 읽는 순간에 두 신호 레벨을 구분할 수 있을까요?** 아이 다이어그램은 여러 비트 구간의 파형을 겹친 그림입니다. [25 Gb/s 예제 파일](locales/ko/pages/packages/sipi/tutorials/16-saved-eye-documents.md)을 실행해 한 채널의 아이 높이(V)와 폭(UI)이 무엇을 나타내는지 확인하세요. 예제 입력에는 같은 분석을 다시 실행하는 데 필요한 조건이 들어 있습니다.

직접 채널을 구성하려면 [채널의 펄스 응답](locales/ko/pages/packages/sipi/tutorials/12-channel-pulse-response.md), [비트 아이와 통계 아이](locales/ko/pages/packages/sipi/tutorials/13-bit-and-statistical-eyes.md) 순서로 진행합니다. 이어서 [등화](locales/ko/pages/packages/sipi/tutorials/14-equalization.md), [인접 선로의 누화](locales/ko/pages/packages/sipi/tutorials/15-crosstalk-aggressors.md), [PAM4](locales/ko/pages/packages/sipi/tutorials/17-pam4.md), [유전체 분산](locales/ko/pages/packages/sipi/tutorials/18-materials-and-the-eye.md) 중 한 조건씩 바꿔 보세요. 아이를 계산하는 저수준 함수는 실험 단계입니다. 통계 아이의 개구는 채널 대역폭과 등화 가정, 잡음, 지터, 목표 비트 오류율에 따라 달라집니다.

## 전원 무결성

**각 부하에 실제로 몇 V가 걸릴까요?** [구리 평면의 DC 전압 강하 실습](power-plane-drop.ko.md)에서는 전원 전압을 1 V로 두고 두 부하에 전류를 공급합니다. 전압 분포를 보고 두 접촉부의 전압과 전원이 공급한 총전류를 확인하세요. 주파수별 전원 임피던스를 보려면 [전원·접지 평면 쌍](locales/ko/pages/packages/sipi/plane_pair.md)과 [디커플링 및 목표 임피던스](locales/ko/pages/packages/sipi/pdn.md)로 이어집니다. 이 실험 모델은 지정한 평면 쌍과 주파수 표본에서 응답을 계산합니다.

## 저장, 실행, 비교

동료에게 계산 조건을 전달하거나 두 설계안을 비교하려면 [입력을 저장하고 다시 실행](reproduce.ko.md)하세요. 개별 예제의 입력과 결과는 [실습 전체 목록](locales/ko/pages/packages/sipi/tutorials/README.md)에서 찾아볼 수 있습니다.

```{toctree}
:hidden:
:maxdepth: 1

packages/sipi/tutorials/README
power-plane-drop
```
