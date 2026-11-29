# 선택 정확도 추정

[English](../../../../../packages/sipi/accuracy.md) · [저장 입력 명령](cli.md) · [템플릿 상자](design.md)

단면 결과에 자체 오차 추정을 붙일 수 있습니다. 기본은 꺼져 있습니다. 요청하지 않으면 결과·영수증·저장
문서는 그대로이며, 요청하면 더 큰 해석을 한 번 더 합니다.

```sh
sipi run section.json --diagnostic accuracy
```

<!-- example: not run, fragment, text is the JSON text of a saved section and document a prepared section document -->
```python
from sipi.execution import execute_saved
out = execute_saved(text, diagnostics=['accuracy'])
out['result']['accuracy']

from sipi.accuracy import estimate_accuracy
estimate_accuracy(document)          # CrossSectionDocument 또는 TemplateSectionDocument
```

workbench에서는 **Saved analysis**를 열고 **Estimate mesh and box error**를 선택한 뒤 **Run analysis**를
누르세요(프로젝트나 기록 실행에서는 쓸 수 없음).

최상위 `sipi.cross-section/N` 또는 `sipi.template-section/N` 입력에만 적용되며 다른 진단과 함께 쓸 수
없습니다. 저장 실행 요청(`sipi.execution-request/1`)에 넣을 수 있으며, 이 변경 이전 엔진은 그런 요청을
거부합니다.

## 보고 내용

`discretization`은 단면을 자체 메시와, `edge_size`·`far_size`·`grade`를 함께 반으로 줄인 메시(문서에서
쓰는 세분)에서 한 번씩 풉니다. 임피던스 양마다(신호 하나: `z0`, `eps_eff`; 대칭 쌍: `z_diff`, `z_common`,
`eps_eff_odd`, `eps_eff_even`) 다음을 줍니다.

| 필드 | 뜻 |
|---|---|
| `value`, `refined` | 기본·세분 결과. `value`는 결과 필드와 같음 |
| `difference_relative` | (세분 − 기본) / 기본 |
| `estimated_error_relative` | \|차이\| · 2^p / (2^p − 1) · `safety_factor`, 가정 차수 p |
| `extrapolated` | 세분 + (세분 − 기본) / (2^p − 1) |

`assumed_order`는 1, `safety_factor`는 2.65이므로 추정은 세분 변화의 5.3배입니다. 차수 1은 Cohn
두께 0 스트립라인에서 정했으며, 거기서 기본 메시의 실제 오차는 변화의 1.47–1.67배(독립 비교
1.4–1.8배)였고 Z0는 낮은 쪽이었습니다. 계수는 실행 전에 판정 기준을 고정한 템플릿 단면 12개의 차수
검증(`tools/accuracy_order`)에서 왔습니다.

| 양 | 관측 차수 | 차수 1 추정 / 실제 오차 | 차수 1이 덮음 |
|---|---:|---:|---:|
| Z0, Zdiff, Zcommon (15) | 1.25–1.95 | 1.25–1.48 | 15 / 15 |
| `eps_eff`, odd/even `eps_eff` (11) | 0.11–2.09 | 0.48–1.45 | 6 / 11 |

덮지 못한 5개는 계열 8개 중 4개(마이크로스트립, 결합 마이크로스트립, grounded·결합 grounded
coplanar)에 있었고, 가장 나쁜 것은 두께 0 마이크로스트립 `eps_eff`(실제 0.020 %, 추정 0.009 %)입니다.
등록한 규칙에 따라 가장 큰 과소 추정 비(2.10)의 1.25배를 0.05 단위로 올린 계수 하나를 둡니다. 그
결과 그 단면들에서 Z0류 추정은 실제 오차의 3.3–3.9배입니다. 실제 오차는 레벨 2–3을 관측 차수로
외삽한 값 기준이며 Z0는 모든 경우 낮았습니다. 나열한 단면에서의 관측이며 한계가 아닙니다.
`matrices`는 C·L의 최대 상대 변화, `mesh`는 두 설정과 절점 수입니다.

`box_truncation`은 열린 벽 템플릿의 기록된 한쪽 상한입니다.

| 상태 | 조건 |
|---|---|
| `recorded-bound` | 상자가 그 상자 규칙의 기본값(/1: v1, /2: v2)이고 연구한 계열인 템플릿 단면. 양마다 `bound_percent`, Z0·`eps_eff`·공통/짝수 모드는 높은 쪽 |
| `not-applicable` | 일반 단면이거나 기본값이 아닌 상자의 템플릿. 상자를 키워 확인하세요 |
| `not-studied` | offset, broadside, 적층, coplanar 스트립라인 템플릿 |

상한은 2026-11-28 템플릿 상자 연구(h 0.2 mm, t 0·35 µm, 계열마다 w/h 3종)에서 외삽한 무한 상자 대비
최대 오차입니다. 적층·비대칭 변형은 기본 계열의 상한을 쓰고 그렇다고 표시합니다
(`family_measured_directly: false`). 그 범위 밖의 상한은 아닙니다.

## 검사와 비용

`tests/sipi/test_accuracy_estimate.py`: 추정이 Cohn 스트립라인(w/b 0.25, 0.5, 1)과 결합 스트립라인 Zdiff·
Zcommon의 정확해 대비 오차, 마이크로스트립·결합 마이크로스트립의 두 번 세분한 메시 대비 변화를 덮는지;
v1, v2, 넓힌 상자, 일반 단면, 연구하지 않은 템플릿, 적층 템플릿의 상자 상태; 꺼짐 상태 불변; 세분 메시가
300,000점 한도를 넘으면 `status: failed`이고 기본 결과는 유지; CLI 영수증. 옵션이 없으면 시험한 입력의
`execute_saved` 출력, 요청 id, 영수증이 이전 엔진과 바이트 단위로 같습니다.

옵션 사용 시 실행 시간(Linux, 1 스레드, 기본 템플릿 상자 v2):

| 템플릿 | 일반 실행 | 정확도 포함 | 절점 기본 → 세분 |
|---|---:|---:|---:|
| 마이크로스트립 w 0.3, h 0.2 mm, 35 µm | 0.80 s | 3.48 s (4.3배) | 5,500 → 17,979 |
| 결합 마이크로스트립, gap 0.2 mm | 1.26 s | 6.04 s (4.8배) | 8,372 → 28,910 |
| grounded coplanar, gap 0.15 mm | 2.98 s | 16.10 s (5.4배) | 21,073 → 77,191 |
| 스트립라인 w 0.2, b 0.5 mm | 0.53 s | 2.20 s (4.1배) | 4,448 → 12,645 |
| conformal coated 마이크로스트립 | 4.46 s | 24.32 s (5.5배) | 26,615 → 95,917 |

기본은 한 번 풀어 추정에도 그대로 쓰고 세분 메시를 한 번 더 풉니다. 여기서 일반 실행의 4.1–5.5배이며,
대부분 절점이 2.8–3.7배인 세분 메시 비용입니다.
