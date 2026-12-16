# 카탈로그 템플릿의 값 찾기·공차 연구

[English](CATALOG_TOOLS.md)

입력칸과 도면은 같은 치수 기호를 사용합니다. 입력칸을 선택하면 측정 구간이나 재료층이 강조되고 현재 값이 표시됩니다. 도면의 치수 기호를 클릭하면 해당 입력칸으로 이동합니다. 코플래너 쌍선에서 S는 두 신호선 사이, G는 신호선과 옆 접지 사이의 간격입니다.

단면 라이브러리에서 구조 계열과 신호선 배치를 고른 뒤 단면 그림을 선택합니다. 다른 그림을 연달아 선택할 수 있고, 목록을 접으려면 **단면 라이브러리** 제목을 누릅니다. 중앙 개략도의 **W**는 선폭, **S**는 같은 층의 쌍선 간격입니다. **단면 치수 및 재료**에서 값을 입력하고 **임피던스 계산**을 누르면 도면 아래에 결과가 표시됩니다. 자동으로 정하는 값은 **선택 치수**, 프로젝트와 설계 관리는 상단 **프로젝트**에서 엽니다.

임피던스 계산, 선폭 탐색, 공차 분석을 실행하면 현재 격자점 수와 세분 단계, 전기장 계산 단계를 표시합니다. 선폭을 찾을 때는 탐색과 검산도 구분합니다. 데스크톱 애플리케이션에서는 격자점이 30만 개를 넘으면 경고를 표시하고, 원래 해상도로 계산을 계속합니다. 검산이 끝나기 전에 취소하면 후보 선폭은 적용되지 않습니다. 사용 가능한 메모리, 작업 시간 한도, 격자 수렴 조건은 여전히 적용됩니다. 브라우저의 대화형 계산은 30만 점 한도를 지킵니다. 이 한도를 넘을 메시는 작업을 멈추고, 더 성긴 대체 찾기가 있는 두 템플릿은 그 메시로 찾기를 한 번 더 합니다(사용자 결정, 2026-12-15). 라이브러리를 기본 설정으로 직접 호출할 때는 30만 점 한도가 적용됩니다.

카탈로그 화면은 안내 양식이 있는 48개 템플릿에 **Find a value**와 **Tolerance study**를
제공한다. 이 문서는 양식이 없는 등록 템플릿 24개를 같은 도구에 대해 어떻게 검사했는지와
통과한 템플릿을 기록한다. 통과한 템플릿은 `desktop/engine.py`의 `CATALOG_TOOLS`에 있고,
나머지는 **Calculate**만 제공한다. 지금 목록은 웹 기본값 0.5 Ω에서의 재검증 결과(24개 중 21개)와, 일곱 양식 템플릿의 더 거친
탐색 메시로 다시 실행한 결과(24개 중 23개)이고, 이전 0.1 Ω 실행은 아래 이전 기준 절에 남긴다. 그 뒤
`coupled_coated_unbacked_coplanar`는 더 거친 메시를 점 한도일 때의 재시도로만 쓴다([아래](#coupled_coated_unbacked_coplanar의-점-한도-재시도)).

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

## 재검증 결과(0.5 Ω)

시간은 네이티브 벽시계 시간, 점은 찾은 값에서 처음/세분 메시 점 수, 연구는 corners / 균등
시간이다. "이전"은 아래 0.1 Ω 실행의 결과다. ¹ 대응 양식이 이제 더 거친 탐색 메시(edge·far 크기
×2)를 쓴다.

| 템플릿 | 탐색 정책 | 변수 | 입력 A | 입력 B | 둘째 변수 | 연구 | 이전 | 결과 |
|---|---|---|---|---|---|---|---|---|
| `asymmetric_coupled_layered_coated_grounded_coplanar` ¹ | `asymmetric_coupled_coated_grounded_coplanar` | left_width | 통과 159 s, 52k/192k, Δ +0.092 Ω | 통과 218 s, 71k/250k, Δ +0.099 Ω | right_width: A 통과 168 s, 52k/192k, Δ +0.094 Ω; B 통과 195 s, 74k/259k, Δ +0.100 Ω | 46 / 107 s | 실패 | **검증됨** |
| `asymmetric_coupled_layered_coated_microstrip` | `asymmetric_coupled_coated_microstrip` | left_width | 통과 95 s, 31k/117k, Δ +0.089 Ω | 통과 141 s, 55k/194k, Δ +0.095 Ω | right_width: A 통과 123 s, 31k/118k, Δ +0.091 Ω; B 통과 96 s, 67k/237k, Δ +0.098 Ω | 14 / 38 s | 통과 | **검증됨** |
| `asymmetric_coupled_layered_coated_unbacked_coplanar` ¹ | `asymmetric_coupled_coated_unbacked_coplanar` | left_width | 통과 155 s, 61k/232k, Δ +0.099 Ω | 통과 198 s, 75k/280k, Δ +0.104 Ω | right_width: A 통과 176 s, 54k/206k, Δ +0.114 Ω; B 통과 189 s, 66k/245k, Δ +0.121 Ω | 46 / 114 s | 실패 | **검증됨** |
| `asymmetric_coupled_layered_conformal_coated_grounded_coplanar` | `asymmetric_coupled_conformal_coated_grounded_coplanar` | left_width | 통과 120 s, 42k/164k, Δ +0.104 Ω | 통과 179 s, 59k/213k, Δ +0.107 Ω | right_width: A 통과 102 s, 42k/164k, Δ +0.107 Ω; B 통과 181 s, 62k/223k, Δ +0.106 Ω | 126 / 249 s | 실패 | **검증됨** |
| `asymmetric_coupled_layered_conformal_coated_microstrip` | `asymmetric_coupled_conformal_coated_microstrip` | left_width | 통과 80 s, 31k/114k, Δ +0.089 Ω | 통과 141 s, 49k/174k, Δ +0.094 Ω | right_width: A 통과 51 s, 31k/114k, Δ +0.090 Ω; B 통과 112 s, 39k/138k, Δ +0.122 Ω | 33 / 68 s | 통과 | **검증됨** |
| `asymmetric_coupled_layered_conformal_coated_unbacked_coplanar` | `asymmetric_coupled_conformal_coated_unbacked_coplanar` | left_width | 통과 108 s, 50k/195k, Δ +0.131 Ω | 통과 149 s, 61k/233k, Δ +0.132 Ω | right_width: A 통과 110 s, 49k/194k, Δ +0.136 Ω; B 통과 153 s, 61k/230k, Δ +0.140 Ω | 136 / 290 s | 실패 | **검증됨** |
| `asymmetric_coupled_layered_unbacked_coplanar` | `asymmetric_coupled_unbacked_coplanar` | left_width | 통과 210 s, 74k/288k, Δ +0.133 Ω | 통과 256 s, 78k/296k, Δ +0.140 Ω | right_width: A 통과 264 s, 74k/286k, Δ +0.138 Ω; B 통과 244 s, 77k/291k, Δ +0.153 Ω | 28 / 62 s | 실패 | **검증됨** |
| `asymmetric_layered_broadside_stripline` | `layered_broadside_stripline` | lower_width | 통과 112 s, 42k/165k, Δ +0.010 Ω | 통과 120 s, 48k/190k, Δ +0.011 Ω | upper_width: A 통과 116 s, 41k/159k, Δ +0.012 Ω; B **실패** 45 s (메시 좌표 겹침) | 5 / 12 s | 통과 | **검증됨** |
| `coupled_layered_coated_grounded_coplanar` | `coupled_coated_grounded_coplanar` | width | 통과 202 s, 58k/217k, Δ +0.093 Ω | 통과 260 s, 76k/271k, Δ +0.102 Ω | — | 50 / 124 s | 실패 | **검증됨** |
| `coupled_layered_coated_microstrip` | `coupled_coated_microstrip` | width | 통과 71 s, 23k/85k, Δ +0.100 Ω | 통과 82 s, 36k/119k, Δ +0.103 Ω | — | 13 / 42 s | 통과 | **검증됨** |
| `coupled_layered_coated_unbacked_coplanar` | `coupled_coated_unbacked_coplanar` | width | 통과 193 s, 69k/267k, Δ +0.096 Ω | **실패** 215 s (점 한도) | — | 51 / 122 s | 실패 | Calculate만 |
| `coupled_layered_conformal_coated_grounded_coplanar` | `coupled_conformal_coated_grounded_coplanar` | width | 통과 55 s, 28k/108k, Δ +0.152 Ω | 통과 161 s, 40k/138k, Δ +0.139 Ω | — | 148 / 296 s | 통과 | **검증됨** |
| `coupled_layered_conformal_coated_microstrip` | `coupled_conformal_coated_microstrip` | width | 통과 58 s, 23k/86k, Δ +0.113 Ω | 통과 102 s, 33k/112k, Δ +0.105 Ω | — | 37 / 70 s | 실패 | **검증됨** |
| `coupled_layered_conformal_coated_unbacked_coplanar` | `coupled_conformal_coated_unbacked_coplanar` | width | 통과 97 s, 36k/142k, Δ +0.150 Ω | 통과 126 s, 45k/169k, Δ +0.146 Ω | — | 142 / 290 s | 실패 | **검증됨** |
| `coupled_layered_unbacked_coplanar` | `coupled_unbacked_coplanar` | width | 통과 167 s, 54k/211k, Δ +0.115 Ω | 통과 155 s, 57k/214k, Δ +0.127 Ω | — | 28 / 53 s | 실패 | **검증됨** |
| `layered_coated_grounded_coplanar` | `coated_grounded_coplanar` | width | 통과 163 s, 54k/200k, Δ +0.034 Ω | 통과 227 s, 71k/252k, Δ +0.039 Ω | — | 36 / 123 s | 통과 | **검증됨** |
| `layered_coated_microstrip` | `coated_microstrip` | width | 통과 150 s, 68k/263k, Δ +0.010 Ω | **실패** 252 s (점 한도) | — | 7 / 14 s | 실패 | Calculate만 |
| `layered_coated_unbacked_coplanar` | `coated_unbacked_coplanar` | width | 통과 172 s, 59k/231k, Δ +0.069 Ω | 통과 241 s, 72k/267k, Δ +0.072 Ω | — | 38 / 88 s | 실패 | **검증됨** |
| `layered_conformal_coated_grounded_coplanar` | `conformal_coated_grounded_coplanar` | width | 통과 44 s, 26k/98k, Δ +0.056 Ω | 통과 110 s, 36k/125k, Δ +0.053 Ω | — | 108 / 227 s | 실패 | **검증됨** |
| `layered_conformal_coated_microstrip` | `conformal_coated_microstrip` | width | 통과 40 s, 20k/71k, Δ +0.039 Ω | 통과 85 s, 29k/98k, Δ +0.033 Ω | — | 25 / 47 s | 통과 | **검증됨** |
| `layered_conformal_coated_unbacked_coplanar` | `conformal_coated_unbacked_coplanar` | width | 통과 56 s, 32k/126k, Δ +0.119 Ω | 통과 88 s, 39k/149k, Δ +0.104 Ω | — | 118 / 212 s | 실패 | **검증됨** |
| `layered_unbacked_coplanar` | `unbacked_coplanar` | width | 통과 97 s, 44k/170k, Δ +0.103 Ω | 통과 104 s, 48k/177k, Δ +0.101 Ω | — | 21 / 44 s | 통과 | **검증됨** |
| `split_gap_broadside_stripline` | `layered_broadside_stripline` | lower_width | 통과 209 s, 76k/296k, Δ +0.010 Ω | **실패** 194 s (점 한도) | upper_width: A 통과 248 s, 70k/274k, Δ +0.011 Ω; B **실패** 218 s (점 한도) | 9 / 18 s | 실패 | Calculate만 |
| `tapered_layered_broadside_stripline` | `layered_broadside_stripline` | lower_width | 통과 102 s, 43k/164k, Δ +0.015 Ω | 통과 104 s, 47k/183k, Δ +0.015 Ω | upper_width: A 통과 122 s, 40k/154k, Δ +0.016 Ω; B 통과 140 s, 45k/175k, Δ +0.017 Ω | 6 / 11 s | 통과 | **검증됨** |

범위 처리는 24개 모두 통과했고 연구의 모든 행이 끝났다.

- **검증됨(21).** 0.1 Ω에서 통과한 템플릿은 모두 다시 통과했고(회귀 없음), 12개가 더 통과했다.
  비대칭 표면 쌍은 모두 왼쪽 또는 오른쪽 선폭을 제공한다. 둘째 선폭을 이번에 재서
  `asymmetric_coupled_layered_coated_microstrip`와
  `asymmetric_coupled_layered_conformal_coated_microstrip`도 오른쪽 선폭을 제공한다.
  `asymmetric_layered_broadside_stripline`은 계속 아래 선폭만, `tapered_layered_broadside_stripline`은
  둘 다 제공한다.
- **계속 Calculate만(3), 모두 점 한도.** `layered_coated_microstrip`,
  `coupled_layered_coated_unbacked_coplanar`, `split_gap_broadside_stripline`은 입력 A는 통과하지만,
  입력 B에서 탐색이 목표에 닿은 뒤 세분 검사(edge·far 크기와 증가율 절반)가 300,000점을 넘는다.
  마지막 선폭에서의 처음 탐색 메시는 145,746, 82,622, 93,714점(상자 너비 26.4, 13.2, 6.9 mm)이다.
  세분 이동 0.5 Ω 초과나 시간으로 실패한 템플릿은 없다. 가장 큰 세분 이동은 +0.153 Ω이다.
- **둘째 선폭.** `asymmetric_layered_broadside_stripline`의 위 선폭 탐색은 offset 0.1 mm에서 다시 두
  도체 모서리가 3e-20 m 차이로 만나(메시 생성기가 거부) 위 선폭은 제공하지 않는다.
  `split_gap_broadside_stripline`의 위 선폭은 아래 선폭처럼 입력 B에서 점 한도로 실패한다.
- **한계 근처.** `asymmetric_coupled_layered_unbacked_coplanar`는 최대 264 s, 세분 296k점이 걸린다.
  conformal 코팅 coplanar 템플릿의 균등 연구는 표본 8개에 최대 296 s가 걸린다. 브라우저에서는 몇
  배 길다.

기준선(같은 카탈로그 경로의 양식 템플릿, 판정 없음):

| 템플릿 | 입력 A | 입력 B | 연구 |
|---|---|---|---|
| `layered_microstrip` | 통과 114 s, 50k/196k | **실패** 162 s (점 한도) | 5 / 9 s |
| `coated_microstrip` | 통과 170 s, 67k/260k | **실패** 262 s (점 한도) | 7 / 13 s |
| `grounded_coplanar` ¹ | 통과 149 s, 62k/244k | 통과 206 s, 78k/291k | 11 / 20 s |

26.4 mm 버전 2 마이크로스트립 상자의 같은 점 한도 실패가 카탈로그 화면의 양식 템플릿
`layered_microstrip`, `coated_microstrip`에서도 나타난다. 안내 양식은 버전 1 상자를 유지하므로
영향이 없다.

## 일곱 양식 템플릿의 더 거친 탐색 메시로 다시 실행(0.5 Ω)

사용자가 더 거친 자동 탐색 메시(가장자리·먼 쪽 크기 ×2)를 양식 템플릿 두 개,
`coated_microstrip`과 `coupled_coated_unbacked_coplanar`에도 적용해 모두 일곱 개가 됐다.
탐색 정책이 이 둘 가운데 하나인 카탈로그 템플릿을 위 기준 그대로 다시 실행했다. 다른 카탈로그
템플릿은 이 정책을 쓰지 않으므로 앞서 통과한 21개는 바뀔 수 없다. `split_gap_broadside_stripline`은
다른 정책을 써서 다시 돌리지 않았다. 실행 환경은 같다(실행마다 스레드 하나, 네 개 병렬).

| 템플릿 | 탐색 정책 | 입력 A | 입력 B | 연구 | 이전 | 결과 |
|---|---|---|---|---|---|---|
| `layered_coated_microstrip` | `coated_microstrip` | 통과 76 s, 38k/145k, Δ +0.011 Ω | 통과 205 s, 80k/296k, Δ +0.009 Ω | 7 / 15 s | 실패(점 한도) | **검증됨** |
| `coupled_layered_coated_unbacked_coplanar` | `coupled_coated_unbacked_coplanar` | 통과 89 s, 35k/132k, Δ +0.119 Ω | 통과 112 s, 42k/156k, Δ +0.120 Ω | 50 / 110 s | 실패(점 한도) | **검증됨** |

범위 처리는 둘 다 통과했다. 기준선(카탈로그 경로로 실행한 양식 템플릿, 판정 대상 아님):
`coated_microstrip` A 통과 95 s, 38k/144k, Δ +0.011 Ω; B 통과 212 s, 81k/299k(한도보다 1k 적음),
Δ +0.009 Ω; 연구 7 / 15 s. `coupled_coated_unbacked_coplanar` A 통과 86 s, 35k/132k, Δ +0.120 Ω;
B 통과 132 s, 42k/153k, Δ +0.126 Ω; 연구 45 / 104 s.

**24개 중 23개가 검증됐다.** `split_gap_broadside_stripline`만 Calculate만 제공한다(위의 입력 B 점 한도).

### 실엔진에서 본 두 추가 탐색 메시

카탈로그 시작값, 범위 0.1–0.6 mm, 허용오차 0.5 Ω(탐색은 0.25 Ω에서 멈춤), 일곱 템플릿 변경
전과 후의 양식 어댑터:

| 템플릿, 목표 | 이전 | 이후 |
|---|---|---|
| `coated_microstrip`, 50 Ω | 통과 143 s, 평가 7회, 찾기 − 세분 −0.012 Ω | 통과 67 s, 평가 7회, −0.015 Ω |
| `coupled_coated_unbacked_coplanar`, 100 Ω | **실패** 94 s, 세분 단계 점 한도 | 통과 62 s, 평가 3회(0.6 mm 경계에서 찾음), −0.169 Ω |
| `coupled_coated_unbacked_coplanar`, 140 Ω | 통과 311 s, 평가 11회, −0.229 Ω | **실패** 134 s: 세분 확인 미달(찾기 140.233 Ω, 세분 140.538 Ω) |

새 탐색 메시에서 세분 − 찾기 임피던스(괄호는 세분 점 수, 모든 선폭이 300,000점 아래):

| 선폭(mm) | 0.10 | 0.15 | 0.20 | 0.25 | 0.30 | 0.40 | 0.50 | 0.60 |
|---|---|---|---|---|---|---|---|---|
| `coated_microstrip` (Ω) | +0.048 (83k) | +0.035 | +0.027 | +0.022 | +0.020 | +0.015 | +0.011 | +0.009 (213k) |
| `coupled_coated_unbacked_coplanar` (Ω) | **+0.399** (119k) | **+0.307** | **+0.268** | +0.250 | +0.224 | +0.196 | +0.184 | +0.169 (151k) |

- 좋아진 점: 어느 선폭에서도 세분이 점 한도를 넘지 않는다. `coated_microstrip` 탐색 시간이
  절반이 됐고, 점 한도로 실패하던 100 Ω 쌍 탐색이 통과한다.
- 나빠진 점: `coupled_coated_unbacked_coplanar`의 세분 이동이 커졌다(0.1 mm에서 0.285 → 0.399 Ω,
  0.3 mm에서 0.166 → 0.224 Ω, 이전 값은 `meshes.json`/`drift.json`). 약 0.25 mm 아래에서는
  탐색 멈춤과 허용오차 사이의 여유 0.25 Ω를 넘는다. 그 범위에서는 탐색이 목표보다 0.5 Ω − 이동
  (0.1 mm에서 0.10 Ω)보다 높게 멈추면 세분 확인이 실패한다. 위의 140 Ω가 그 경우다. 130 Ω와
  150 Ω는 탐색이 +0.061, −0.071 Ω에서 멈춰 통과했다. 이 정책을 쓰는 카탈로그 템플릿은 두 입력
  모두 통과했고, 그 선폭(0.395, 0.328 mm)은 이 범위보다 넓다. 좁은 선폭 탐색은 재지 않았다.
  여기서는 바꾸지 않았다.
- 나빠진 점, 양식 시험: `test_coated_unbacked_forms.py::test_automatic_width_goal_against_independent_free_space_reference[coupled_coated_unbacked_coplanar]`는
  다섯 템플릿 어댑터에서는 통과하고 일곱 템플릿에서는 실패한다. 탐색(0.4–0.6 mm, 허용오차 1 Ω)은
  목표에 맞지만, 세분 임피던스가 더 이상 찾기 값보다 독립 자유공간 참조에 가깝지 않다(참조
  181.051 Ω, 찾기 181.141 Ω, 세분 181.545 Ω). 시험의 기대 문서 메시는 더 거친 메시로 고쳤고,
  이 참조 단언은 그대로 두어 실패한다.

## `coupled_coated_unbacked_coplanar`의 점 한도 재시도

위 재실행 뒤 사용자는(2026-11-30) `coupled_coated_unbacked_coplanar`가 이전의 더 촘촘한 자동 메시로
찾고, 세분 확인이 300,000점 한도에 걸렸을 때만 더 거친 메시로 한 번 더 찾도록 정했다
([기본값](COST.ko.md#선폭-찾기-기본값)). `coated_microstrip`은 늘 더 거친 메시를 쓴다. 카탈로그 템플릿
`coupled_layered_coated_unbacked_coplanar`가 이 정책을 따른다.

- 위에서 실패로 기록한 양식 시험
  `test_automatic_width_goal_against_independent_free_space_reference[coupled_coated_unbacked_coplanar]`은
  0.4–0.6 mm를 찾으며, 그 범위에서 촘촘한 메시는 점 한도 아래다. 재시도 정책에서는 다섯 템플릿
  어댑터에서 통과하던 때처럼 다시 촘촘한 메시로 돈다. 기대 문서 메시는 촘촘한 메시로 되돌렸고 참조
  단언과 허용오차는 그대로다. 실엔진에서 다시 통과한다(아래).
- `coupled_layered_coated_unbacked_coplanar`는 늘 거친 메시인 상태에서 검증됐다(입력 A, B는 0.395,
  0.328 mm). 재시도 정책에서는 두 입력 모두 먼저 촘촘한 메시로 찾으며, 다시 돌린 결과는 아래에 있다. 위 재실행
  전 촘촘한 메시에서는 결과가 "fail (point limit)"이었다.
- 위의 140 Ω·100 Ω 양식 찾기가 두 구간의 측정 사례다: 140 Ω(촘촘한 메시)는 311 s에 통과했고, 100 Ω는
  촘촘한 메시에서 94 s 만에 점 한도로 실패한 뒤 거친 메시에서 62 s에 통과했으므로 재시도한 찾기는 대략
  그 합만큼 걸린다. 재시도 경로의 실엔진 실행은 아래에 있다.

### 실엔진에서 본 재시도

이 브랜치(엔진 96aad05f)에서 네이티브로, 실행마다 스레드 하나, 서너 개 병렬로 돌렸다. 양식 찾기는 카탈로그
시작값, 범위 0.1–0.6 mm, 허용오차 0.5 Ω를 쓴다. "다시 열기"는 응답의 `search_mesh`로 설계 문서를
저장하고 `design-open`으로 연 뒤 양식이 보내는 찾기를 돌린 것이다.

| 목표 | 마지막 메시 | 재시도(첫 단계, 선폭, 평가 수) | 전체 | 선폭 | 세분 − 찾기 | 다시 열기 |
|---|---|---|---|---|---|---|
| 100 Ω | 거친 메시 | 세분, 0.600 mm, 2 | 156 s | 0.600 mm | +0.169 Ω | 같은 결과, 58 s, 재시도 없음 |
| 101 Ω | 거친 메시 | 세분, 0.584 mm, 7 | 296 s | 0.577 mm | +0.171 Ω | 같은 결과, 99 s, 재시도 없음 |
| 130 Ω | 촘촘한 메시 | — | 254 s | 0.205 mm | +0.197 Ω | 같은 결과, 239 s |
| 140 Ω | 촘촘한 메시 | — | 273 s | 0.157 mm | +0.229 Ω | 같은 결과, 264 s |
| 150 Ω | 촘촘한 메시 | — | 267 s | 0.121 mm | +0.256 Ω | 같은 결과, 257 s |
| 157 Ω | 촘촘한 메시 | — | 245 s | 0.102 mm | +0.281 Ω | 같은 결과, 247 s |

여섯 모두 두 잔차가 0.5 Ω 안이다. 늘 거친 메시일 때 빗나가던 140 Ω 찾기가 다시 통과한다. 재시도
경로는 처음부터 끝까지 돈다. 재시도한 찾기는 실패한 첫 시도와 두 번째 시도를 더한 만큼 걸린다
(101 Ω: 296 s, 기준의 300 s보다 4 s 적음). 다시 연 설계는 찾기에 쓴 메시를 지니고 결과를 그대로
되풀이하며, 다시 재시도하지 않는다.

재시도 정책에서의 카탈로그 템플릿(위 기준 그대로):

| 템플릿 | 입력 A | 입력 B | 연구 | 결과 |
|---|---|---|---|---|
| `coupled_layered_coated_unbacked_coplanar` | 통과 174 s, 촘촘한 메시, 70k/268k, Δ +0.096 Ω | 재시도로 통과 246 s(첫 시도: 0.328 mm에서 세분, 평가 7회), 42k/156k, Δ +0.120 Ω | 38 / 96 s | **검증됨** |
| `layered_coated_microstrip`(정책 그대로) | 통과 61 s, 38k/145k, Δ +0.011 Ω | 통과 176 s, 80k/296k, Δ +0.009 Ω | 6 / 12 s | **검증됨** |

범위 처리는 둘 다 통과했고, 24개 중 23개가 계속 검증된 상태다. 양식 시험
`test_automatic_width_goal_against_independent_free_space_reference[coupled_coated_unbacked_coplanar]`은
단언과 허용오차를 바꾸지 않고 실엔진에서 다시 통과한다.

## 이전 기준(0.1 Ω, 웹 기본값 이전)

### 방법(실행 전에 고정)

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
  또는 위 선폭)를 그다음 같은 규칙으로 검사했고, 실패한 변수는 제공하지 않는다.
- 판정에 쓰지 않고 보고만: 세분−처음 임피던스(Δ), 처음/세분 메시 점 수.
- 네이티브 Linux, 실행당 스레드 하나, 네 개 병렬. 브라우저(Pyodide) 시간은 재지 않았고
  보통 몇 배 길다.

이 실행들은 지금의 [선폭 찾기 기본값](COST.ko.md#선폭-찾기-기본값)보다 앞선 것이다. 허용오차
0.1 Ω과 그때 대응 양식이 쓰던 탐색 기준(허용오차 전체, 비대칭 쌍과 코플래너 스트립라인은 그
절반)을 썼다. 새 찾기는 모든 템플릿에서 허용오차의 절반에서 멈추므로, 찾기가 멈출 수 있는 범위가
좁아지고 평가 횟수가 늘 수 있다. 검증된 템플릿 목록은 그 규칙으로 다시 재지 않았으며, 위 재검증이 그것을
잰다.

### 결과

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

### 발견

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
연결, 템플릿마다 짧은 거친 메시 탐색 하나, 검증되지 않은 변수의 거부를 확인한다(약 7분).
전체 검증은 시험 모음에 들어 있지 않다.
