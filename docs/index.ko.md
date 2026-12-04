# SIPI 사용 안내서

[English](index.md)

:::{container} sipi-lead

**첫 계산 · 전송선 임피던스**

접지면 위의 배선 하나로 시작하세요. 기판은 그대로 두고 선폭만 넓혀, 50 Ω에 가깝던 배선의 임피던스가 어떻게 달라지는지 확인합니다.

[브라우저로 첫 계산 따라 하기](getting-started.ko.md)

![계산기에서 선폭 W를 선택한 모습. 유전체와 접지면 위로 신호선이 보입니다.](figures/microstrip-browser.png)
:::

## 어떤 설계 문제를 풀고 있나요?

:::{container} sipi-paths

- [목표 임피던스에 맞는 선폭 찾기](trace-width.ko.md)
  적층과 배선 간격이 정해진 차동 쌍
- [채널의 전달 손실 읽기](channel-loss.ko.md)
  배선 길이가 있는 선로 모델 또는 측정한 Touchstone 파일
- [수신단 아이 열림 확인하기](receiver-eye.ko.md)
  채널과 심볼률이 정해진 디지털 링크
- [전원망의 목표 초과 구간 찾기](power-target.ko.md)
  전원면, 디커플링 커패시터, 부하의 목표 임피던스
:::

## 작업 중 찾아보기

[결과의 정확도 판단](interpretation.ko.md) · [설계 저장과 재실행](reproduce.ko.md) · [모델·단위·API 찾기](reference.ko.md) · [로컬 설치](local-install.ko.md)


```{toctree}
:hidden:
:maxdepth: 1

첫 계산 <getting-started>
분석별 안내 <guide>
결과 해석 <interpretation>
저장과 자동화 <reproduce>
기술 레퍼런스 <reference>
```
