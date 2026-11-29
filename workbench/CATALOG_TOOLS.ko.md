# 카탈로그 템플릿의 값 찾기·공차 연구

[English](CATALOG_TOOLS.md)

카탈로그 화면은 안내 양식이 있는 48개 템플릿에 **Find a value**와 **Tolerance study**를
제공한다. 이 문서는 양식이 없는 등록 템플릿 24개를 같은 도구에 대해 어떻게 검사했는지와
통과한 템플릿을 기록한다. 통과한 템플릿은 `desktop/engine.py`의 `CATALOG_TOOLS`에 있고,
나머지는 **Calculate**만 제공한다.

## 웹 기본값 0.5 Ω에서 재검증: 기준(실행 전에 커밋)

사용자가 웹 선폭 찾기 기본값을 정했다: 허용오차 0.5 Ω, 모든 템플릿에서 허용오차의 절반에서
멈추는 탐색, 점 한도에 걸리던 양식 템플릿 5종의 더 거친 자동 탐색 메시(edge·far 크기 ×2)
([기본값](COST.ko.md#선폭-찾기-기본값)). 카탈로그 템플릿 24개를 이 기본값으로 다시 잰다.
기준은 아래 이전 실행과 같고, 사용자 결정에 따른 허용오차 하나만 다르다. 그 밖에는 바뀐 것이
없으며, 이 커밋 뒤에는 기준을 고치지 않는다.

- 경로: 카탈로그가 부르는 그대로의 실제 어댑터. 매개변수는 `catalog-document`(버전 2, 상자
  명시)로 확정하고, 메시를 주지 않으며, 가장 가까운 양식 템플릿의 자동 탐색 정책을 쓴다(이름에서
  `layered_`를 뺀 것, broadside 변형 셋은 `layered_broadside_stripline`). 요청은 카탈로그 화면처럼
  `tolerance` 0.5 Ω만 주고 탐색 허용오차는 주지 않으므로 탐색은 0.25 Ω에서 멈춘다.
- 값 찾기, 입력 A·B(이전과 같은 입력): 32회 평가. 처음 잔차와 따로 세분한 잔차가 모두 0.5 Ω
  이내, 300,000점 오류 없음, 네이티브 300 s 이내, 탐색 이력이 선폭에 대해 단조여야 통과다.
  목표는 이전과 같이 고른다(0.08–0.8 mm가 감싸면 단선 50 Ω·쌍 100 Ω, 아니면 0.3 mm에서의
  임피던스를 반올림한 값).
- 범위 처리(입력 A): 범위 밖 목표는 탐색 이력과 함께 실패해야 한다.
- 연구(입력 A): 탐색 변수와 적층 입력 하나의 ±10 % corners, 다른 연구 입력 둘의 ±10 % 독립
  균등 표본 8개(seed 1). 모든 행이 끝나야 하고 각 연구는 300 s 이내.
- 모든 항목을 통과해야 통과다. 선폭 변수가 둘인 템플릿은 둘째 변수도 같은 규칙으로 검사하고,
  통과한 변수만 제공한다.
- 대응 양식이 이제 더 거친 탐색 메시를 쓰는 템플릿
  (`asymmetric_coupled_layered_coated_grounded_coplanar`,
  `asymmetric_coupled_layered_coated_unbacked_coplanar`)은 결과에 표시한다.
- 기준선(판정 없이 보고): 같은 카탈로그 경로의 양식 템플릿 `layered_microstrip`,
  `coated_microstrip`, `grounded_coplanar`.
- 판정 없이 보고: 세분−처음 임피던스(Δ), 처음/세분 메시 점 수. 네이티브 Linux, 실행당 스레드
  하나, 네 개 병렬. 브라우저 시간은 재지 않는다.
- 이전 실행에서 통과했다가 이번에 실패한 템플릿은 목록을 바꾸기 전에 회귀로 보고한다.

## 방법(실행 전에 고정)

- 경로: 카탈로그가 부르는 그대로의 실제 어댑터. 매개변수는 `catalog-document`(버전 2,
  상자를 명시)로 확정하고 메시를 주지 않아 자동 탐색 정책이 적용된다. 템플릿마다 가장 가까운
  양식 템플릿의 정책을 쓴다(이름에서 `layered_`를 뺀 것, broadside 변형 셋은
  `layered_broadside_stripline`).
- 값 찾기, 입력 A·B(서로 다른 적층·재료): 허용오차 0.1 Ω, 32회 평가, 대응 양식의 탐색 기준.
  처음 잔차와 따로 세분한 잔차가 모두 0.1 Ω 이내, 300,000점 오류 없음, 네이티브 300 s 이내,
  탐색 이력이 선폭에 대해 단조여야 통과다. 목표는 0.08–0.8 mm가 감싸면 50 Ω(단선)·100 Ω(쌍),
  아니면 0.3 mm에서의 임피던스를 반올림한 값이다.
- 범위 처리(입력 A): 범위 밖 목표는 값을 돌려주지 않고 탐색 이력과 함께 실패해야 한다.
- 연구(입력 A): 탐색 변수와 적층 입력 하나의 ±10 % corners, 다른 연구 입력 둘의 ±10 % 독립
  균등 표본 8개(seed 1). 모든 행이 끝나야 하고 각 연구는 300 s 이내.
- 모든 항목을 통과해야 통과다. 결과를 본 뒤 완화한 것은 없다. 비대칭 쌍은 둘째 변수(오른쪽
  또는 위 선폭)도 같은 규칙으로 검사했고, 실패한 변수는 제공하지 않는다.
- 판정에 쓰지 않고 보고만: 세분−처음 임피던스(Δ), 처음/세분 메시 점 수.
- 네이티브 Linux, 실행당 스레드 하나, 네 개 병렬. 브라우저(Pyodide) 시간은 재지 않았고
  보통 몇 배 길다.

이 실행들은 지금의 [선폭 찾기 기본값](COST.ko.md#선폭-찾기-기본값)보다 앞선 것이다. 허용오차
0.1 Ω과 그때 대응 양식이 쓰던 탐색 기준(허용오차 전체, 비대칭 쌍과 코플래너 스트립라인은 그
절반)을 썼다. 새 찾기는 모든 템플릿에서 허용오차의 절반에서 멈추므로, 찾기가 멈출 수 있는 범위가
좁아지고 평가 횟수가 늘 수 있다. 검증된 템플릿 목록은 이 규칙으로 다시 재지 않았다.

## 결과

시간은 네이티브 벽시계 시간, 점은 찾은 값에서 처음/세분 메시 점 수, 연구는 corners / 균등
시간이다. "세분 미달"은 세분 풀이가 목표에서 0.1 Ω보다 멀었다는 뜻이고, "점 한도"는 세분이
300,000점을 넘었다는 뜻이다.

| 템플릿 | 탐색 정책 | 변수 | 입력 A | 입력 B | 연구 | 결과 |
|---|---|---|---|---|---|---|
| `asymmetric_coupled_layered_coated_grounded_coplanar` | `asymmetric_coupled_coated_grounded_coplanar` | left_width | **실패** 359 s (점 한도) | **실패** 451 s (점 한도) | 47 s / 117 s | Calculate만 |
| `asymmetric_coupled_layered_coated_microstrip` | `asymmetric_coupled_coated_microstrip` | left_width | 통과 120 s, 31k/117k 점, Δ 0.089 Ω | 통과 203 s, 55k/193k 점, Δ 0.095 Ω; right_width: A **실패** 178 s (세분 미달), B **실패** 220 s (세분 미달) | 14 s / 37 s | **검증됨** |
| `asymmetric_coupled_layered_coated_unbacked_coplanar` | `asymmetric_coupled_coated_unbacked_coplanar` | left_width | **실패** 317 s (점 한도) | **실패** 450 s (점 한도) | 50 s / 126 s | Calculate만 |
| `asymmetric_coupled_layered_conformal_coated_grounded_coplanar` | `asymmetric_coupled_conformal_coated_grounded_coplanar` | left_width | 통과 128 s, 42k/164k 점, Δ 0.106 Ω | **실패** 228 s (세분 미달) | 129 s / 264 s | Calculate만 |
| `asymmetric_coupled_layered_conformal_coated_microstrip` | `asymmetric_coupled_conformal_coated_microstrip` | left_width | 통과 94 s, 31k/114k 점, Δ 0.088 Ω | 통과 184 s, 49k/175k 점, Δ 0.094 Ω; right_width: A 통과 58 s, 31k/114k 점, Δ 0.090 Ω, B **실패** 168 s (세분 미달) | 36 s / 72 s | **검증됨** |
| `asymmetric_coupled_layered_conformal_coated_unbacked_coplanar` | `asymmetric_coupled_conformal_coated_unbacked_coplanar` | left_width | **실패** 164 s (세분 미달) | 통과 222 s, 61k/232k 점, Δ 0.132 Ω | 137 s / 268 s | Calculate만 |
| `asymmetric_coupled_layered_unbacked_coplanar` | `asymmetric_coupled_unbacked_coplanar` | left_width | **실패** 295 s (세분 미달) | **실패** 320 s (세분 미달) | 28 s / 55 s | Calculate만 |
| `asymmetric_layered_broadside_stripline` | `layered_broadside_stripline` | lower_width | 통과 133 s, 43k/165k 점, Δ 0.010 Ω | 통과 164 s, 48k/189k 점, Δ 0.011 Ω; upper_width: A 통과 160 s, 41k/159k 점, Δ 0.012 Ω, B **실패** 61 s (메시 좌표 겹침) | 5 s / 11 s | **검증됨** |
| `coupled_layered_coated_grounded_coplanar` | `coupled_coated_grounded_coplanar` | width | 통과 252 s, 58k/217k 점, Δ 0.092 Ω | **실패** 311 s (세분 미달) | 50 s / 122 s | Calculate만 |
| `coupled_layered_coated_microstrip` | `coupled_coated_microstrip` | width | 통과 69 s, 23k/85k 점, Δ 0.100 Ω | 통과 87 s, 36k/119k 점, Δ 0.103 Ω | 13 s / 44 s | **검증됨** |
| `coupled_layered_coated_unbacked_coplanar` | `coupled_coated_unbacked_coplanar` | width | 통과 207 s, 69k/267k 점, Δ 0.096 Ω | **실패** 204 s (점 한도) | 51 s / 105 s | Calculate만 |
| `coupled_layered_conformal_coated_grounded_coplanar` | `coupled_conformal_coated_grounded_coplanar` | width | 통과 78 s, 28k/108k 점, Δ 0.152 Ω | 통과 147 s, 40k/138k 점, Δ 0.139 Ω | 126 s / 273 s | **검증됨** |
| `coupled_layered_conformal_coated_microstrip` | `coupled_conformal_coated_microstrip` | width | 통과 75 s, 23k/86k 점, Δ 0.111 Ω | **실패** 124 s (세분 미달) | 33 s / 67 s | Calculate만 |
| `coupled_layered_conformal_coated_unbacked_coplanar` | `coupled_conformal_coated_unbacked_coplanar` | width | **실패** 81 s (세분 미달) | 통과 137 s, 45k/169k 점, Δ 0.142 Ω | 126 s / 274 s | Calculate만 |
| `coupled_layered_unbacked_coplanar` | `coupled_unbacked_coplanar` | width | 통과 170 s, 54k/211k 점, Δ 0.115 Ω | **실패** 192 s (세분 미달) | 26 s / 57 s | Calculate만 |
| `layered_coated_grounded_coplanar` | `coated_grounded_coplanar` | width | 통과 160 s, 54k/200k 점, Δ 0.034 Ω | 통과 215 s, 71k/252k 점, Δ 0.039 Ω | 39 s / 129 s | **검증됨** |
| `layered_coated_microstrip` | `coated_microstrip` | width | 통과 147 s, 68k/263k 점, Δ 0.010 Ω | **실패** 258 s (점 한도) | 7 s / 15 s | Calculate만 |
| `layered_coated_unbacked_coplanar` | `coated_unbacked_coplanar` | width | **실패** 185 s (세분 미달) | 통과 230 s, 72k/267k 점, Δ 0.072 Ω | 34 s / 75 s | Calculate만 |
| `layered_conformal_coated_grounded_coplanar` | `conformal_coated_grounded_coplanar` | width | 통과 61 s, 26k/98k 점, Δ 0.057 Ω | **실패** 102 s (세분 미달) | 94 s / 200 s | Calculate만 |
| `layered_conformal_coated_microstrip` | `conformal_coated_microstrip` | width | 통과 40 s, 20k/71k 점, Δ 0.039 Ω | 통과 77 s, 29k/98k 점, Δ 0.033 Ω | 25 s / 42 s | **검증됨** |
| `layered_conformal_coated_unbacked_coplanar` | `conformal_coated_unbacked_coplanar` | width | **실패** 56 s (세분 미달) | **실패** 91 s (세분 미달) | 102 s / 181 s | Calculate만 |
| `layered_unbacked_coplanar` | `unbacked_coplanar` | width | 통과 133 s, 44k/170k 점, Δ 0.101 Ω | 통과 115 s, 48k/177k 점, Δ 0.101 Ω | 21 s / 44 s | **검증됨** |
| `split_gap_broadside_stripline` | `layered_broadside_stripline` | lower_width | 통과 223 s, 76k/296k 점, Δ 0.010 Ω | **실패** 304 s (점 한도) | 9 s / 20 s | Calculate만 |
| `tapered_layered_broadside_stripline` | `layered_broadside_stripline` | lower_width | 통과 109 s, 43k/164k 점, Δ 0.015 Ω | 통과 121 s, 47k/183k 점, Δ 0.015 Ω; upper_width: A 통과 153 s, 40k/154k 점, Δ 0.016 Ω, B 통과 168 s, 45k/175k 점, Δ 0.017 Ω | 7 s / 12 s | **검증됨** |


범위 처리는 24개 모두 통과했고 연구의 모든 행이 끝났다.

검증됨(9): `layered_conformal_coated_microstrip`, `layered_coated_grounded_coplanar`,
`layered_unbacked_coplanar`, `coupled_layered_coated_microstrip`,
`coupled_layered_conformal_coated_grounded_coplanar`,
`asymmetric_coupled_layered_coated_microstrip`(왼쪽 선폭만),
`asymmetric_coupled_layered_conformal_coated_microstrip`(왼쪽 선폭만),
`asymmetric_layered_broadside_stripline`(아래 선폭만),
`tapered_layered_broadside_stripline`(아래·위 선폭).

## 발견

- 실패 대부분은 카탈로그가 쓰는 버전 2 상자에서의 세분 단계 실패다. 양식 정책은 버전 1
  상자에서 검토됐다. 기준선으로 같은 카탈로그 경로에 넣은 양식 템플릿 `layered_microstrip`도
  입력 A는 통과(119 s, 196k점)하지만 입력 B에서 점 한도를 넘는다. 안내 양식 자체는 버전 1
  상자를 유지하므로 영향이 없고, 양식 템플릿의 카탈로그 탐색은 영향을 받는다.
- `asymmetric_layered_broadside_stripline`의 위 선폭 탐색은 offset 0.1 mm에서 두 도체 모서리가
  3e-20 m 차이로 만나 메시 생성기가 거부했다. 아래 선폭 탐색은 두 입력에서 이를 만나지
  않았지만 다른 값에서는 만날 수 있다.
- conformal 코팅 coplanar 템플릿의 연구는 표본 8개에 네이티브 100–275 s가 걸린다.

## 검사

`python -m pytest -q workbench/tests/test_catalog_search.py`는 목록, 대응 양식 메시 정책으로의
연결, 템플릿마다 짧은 거친 메시 탐색 하나, 검증되지 않은 변수의 거부를 확인한다(약 2분).
전체 검증은 시험 모음에 들어 있지 않다.
