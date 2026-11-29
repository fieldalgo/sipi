# 정확도 추정 차수 검증

[English](README.md)

배포하지 않는 개발 연구로, `sipi.accuracy`가 가정한 차수(`ASSUMED_ORDER = 1`:
추정 오차는 기본 메시에서 한 번 세분할 때 변화의 2배)를 그 값을 정한 두께 0
Cohn 스트립라인 밖의 템플릿 계열에서 확인합니다. 아래 판정 기준은 첫 실행
전에 커밋했으며, 실행 후 기준을 바꾸면 새 연구입니다.

## 방법

`cases.json`은 v2 기본 상자의 템플릿 단면 12개입니다: 마이크로스트립(35 µm,
두께 0, layered), 결합 마이크로스트립, grounded coplanar, 결합 grounded
coplanar, unbacked coplanar, coated·conformal coated 마이크로스트립,
스트립라인, offset 스트립라인, broadside 스트립라인. 각 경우를 레벨 0–3에서
풉니다. 레벨 0은 기본 메시, 레벨 k는 `edge_size`·`far_size`·`grade`를
2^k로 나눈 메시입니다(추정이 쓰는 세분). 메시 점 한도는 이 연구에서만
올립니다.

임피던스 양 q(Z0와 `eps_eff`, 또는 쌍의 Zdiff·Zcommon·odd/even `eps_eff`)의
레벨 변화를 d1, d2, d3라 할 때:

- 추정 E = |d1 / q0| · 2 (제품이 차수 1로 보고하는 값);
- 관측 차수 log2|d1/d2|, log2|d2/d3|를 보고합니다;
- 참조 R: d2와 d3 부호가 같고 |d3| < |d2|이면 R = q3 + d3 / (2^p − 1),
  p = log2|d2/d3|를 [0.5, 3]으로 자릅니다. 아니면 R = q3이고 비점근으로
  표시합니다;
- 실제 오차 e = |q0 / R − 1|; q3만 기준으로 한 오차도 함께 보고합니다.

세 변화가 모두 상대 2·10⁻⁵ 미만인 양은 `below-noise`로 판정하지 않습니다
(예: 균질 스트립라인의 `eps_eff`).

## 판정 기준

- A(덮음): 판정한 모든 양에서 E ≥ e, 덮는 비율 100 %.
- B(과대 추정): e ≥ 0.01 %인 모든 양에서 E / e ≤ 4.

A가 어떤 계열에서 실패하면 그 계열에 안전 계수 F = 1.25 × 계열 안 가장 큰
e / E(0.05 단위로 올림)를 두고 그 계열 추정을 차수 1 추정의 F배로 합니다.
계열 절반 이상에서 실패하면 같은 방식으로 전체 계수 하나를 정합니다. B
실패는 수치와 함께 보고하며, 이번에는 어떤 추정도 작게 바꾸지 않습니다.

## 실행

```sh
python tools/accuracy_order/run.py run tools/accuracy_order/cases.json OUT.json
python tools/accuracy_order/run.py judge OUT.json
```

한 대에서 약 한 시간 걸립니다(가장 세분한 레벨은 기본 절점의 약 40배).

## 첫 실행 결과(2026-11-29)

원자료: `run-2026-11-29.json`(Linux, Python 3.13, BLAS 스레드 2개, 가장 세분한 메시는 절점 17만~148만).
`judge` 결과:

| 양 | 판정 | 덮음(A) | 관측 차수 | 차수 1 추정 / 실제 |
|---|---:|---:|---:|---:|
| Z0, Zdiff, Zcommon | 15 | 15 | 1.25–1.95 | 1.25–1.48 |
| `eps_eff`, odd/even `eps_eff` | 11 | 6 | 0.11–2.09 | 0.48–1.45 |

5개는 `below-noise`(균질 스트립라인 `eps_eff`)입니다. A 실패: 덮는 비율 26개 중 21개(80.8 %).
덮지 못한 것은 마이크로스트립, 결합 마이크로스트립, grounded coplanar, 결합 grounded coplanar 계열의
`eps_eff` 양이며, 가장 나쁜 것은 두께 0 마이크로스트립 `eps_eff`(실제 / 추정 2.10)입니다. B는
통과입니다. 계열 8개 중 4개가 실패했으므로 규칙에 따라 전체 계수 하나, 1.25 × 2.10을 0.05 단위로
올린 2.65(`sipi.accuracy.SAFETY_FACTOR`)를 둡니다. 이 계수로 판정한 모든 양이 덮이고 가장 큰
추정 / 실제는 3.91로 B 안입니다. Z0는 모든 경우 낮았습니다.
