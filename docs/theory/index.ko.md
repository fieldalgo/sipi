# 이론과 검증

[English](index.md)

설계값을 채택하기 전에 계산한 물리량, 수치 분해능, 비교 기준을 차례로 확인하세요.

| 확인할 점 | 읽을 문서 |
| --- | --- |
| 단면 임피던스와 포트에서 본 반사가 어떻게 다른가? | [임피던스·손실·아이 결과 해석](../interpretation.ko.md) |
| 메시를 세분하거나 외곽 경계를 멀리하면 결과가 얼마나 변하는가? | [메시와 계산 영역 실습](../locales/ko/pages/packages/sipi/tutorials/06-reading-accuracy.md), [정확도와 검증 방법](../reference/accuracy.ko.md) |
| 측정 채널과 모델을 어떤 조건에서 비교할 수 있는가? | [네트워크 비교](../locales/ko/pages/packages/sipi/network_comparison.md) |

예를 들어 선폭을 선택할 때는 같은 치수에서 메시만 바꿔 임피던스 변화를 기록하세요. 이어서 메시 조건을 고정하고 외곽 경계를 바꿉니다. 두 변화량을 설계 허용오차와 비교하면 무엇을 더 정밀하게 계산해야 하는지 판단할 수 있습니다.

```{toctree}
:hidden:
:maxdepth: 1

../interpretation
../reference/accuracy
```
