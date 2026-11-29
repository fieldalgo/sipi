# 웹 계산 비용 표

[English](../../../../../packages/sipi/web_cost.md)

웹 앱은 계산 전에 예상 시간을 보여 주려 합니다. 이 문서는 등록된 모든 템플릿에서 웹 계산 세 가지의 비용을
Linux 단일 코어에서, 대표 사례는 Pyodide에서도 잰 결과와 비용 등급 제안입니다. 측정값이며 보장이 아닙니다.
입력·기기·브라우저가 다르면 달라집니다.

원자료·표·도구는 `tools/web_cost/`에 있습니다(`results/cost-table.json`이 아래 표의 기계 판독용 형태).

## 측정 방법

사례마다 CPU 하나·BLAS 스레드 하나로 고정한 새 프로세스에서, 웹 브랜치의 workbench 어댑터
(`aaa036f`의 `workbench/desktop/engine.py`)로 카탈로그 시작값(`workbench/ui/catalog.js`에서 옮김: 자동 상자,
`thickness`는 팩토리 기본값, 선폭 0.3 mm, 높이 0.2 mm, εr 4)을 씁니다.

- **계산(analyze)**: `catalog-analyze`, `sipi.template-section/2`, 기본 메시.
- **손실 선로**: 같은 단면의 `sipi.transmission-line/8` 문서를 `saved-analyze`. 0.1–10 GHz 로그 간격 11점,
  매끈한 구리(58 MS/m, 접지 35 µm), 0.1 m, 기본 패널 전류. 표면 손실은 유한 두께 도체가 필요하므로 도체 두께
  시작값이 0이면 여기서는 35 µm입니다.
- **선폭 찾기**: workbench 양식이 있는 48개 템플릿에서 카탈로그 화면이 보내는 그대로 `design`. 범위
  0.1–0.6 mm, 허용오차 0.1 Ω(기본값), 목표는 시작값 자신의 임피던스라 모든 검색의 범위가 목표를 감쌉니다.

기록: 실제·CPU 시간, 가장 큰 메시의 점 수와 메시 개수, 최대 상주 메모리. 템플릿 72개는 main(`77ea601`),
열린 배치 브랜치(`1d0b647`)의 새 템플릿 4개는 그 브랜치에서 쟀습니다. 엔진: openphysics `96aad05f`.
기기: Intel Xeon @ 2.10 GHz, Python 3.13, NumPy 2.5.3, SciPy 1.18.1.

## Pyodide와 네이티브 비교

웹 앱과 같은 Pyodide 0.29.5를 node 22에서(NumPy 2.2.5, SciPy 1.14.1, array-api-compat 1.16.0), 같은 소스와
사례 코드로 사례마다 새 인스턴스에서 실행했습니다. 모든 사례의 메시 점 수가 네이티브와 같았습니다.

| 템플릿 | 동작 | 네이티브 s | Pyodide s | 배율 | WebAssembly 힙 MiB |
|---|---|---:|---:|---:|---:|
| `stripline` | analyze | 0.33 | 1.39 | 4.21 | 149 |
| `microstrip` | analyze | 0.47 | 0.92 | 1.97 | 152 |
| `coupled_microstrip` | analyze | 0.78 | 1.81 | 2.31 | 179 |
| `asymmetric_coupled_stripline` | analyze | 1.06 | 1.92 | 1.81 | 179 |
| `coupled_grounded_coplanar` | analyze | 2.72 | 4.36 | 1.60 | 258 |
| `layered_conformal_coated_grounded_coplanar` | analyze | 32.79 | 43.37 | 1.32 | 762 |
| `stripline` | lossy | 1.05 | 2.06 | 1.96 | 179 |
| `coupled_microstrip` | lossy | 3.32 | 6.41 | 1.93 | 258 |
| `layered_conformal_coated_grounded_coplanar` | lossy | 51.28 | 71.44 | 1.39 | 1441 |
| `stripline` | search | 26.18 | 36.54 | 1.40 | 560 |
| `microstrip` | search | 51.09 | 75.90 | 1.49 | 766 |

10 s 넘는 계산은 배율 1.3–1.5, 1초 미만 계산은 최대 4.2입니다(Pyodide가 약 1초를 더함). 중앙값은 1.81입니다.
WebAssembly 힙은 늘기만 합니다. 가장 무거운 손실 선로는 1.4 GiB에 이르렀고, 휴대폰이나 메모리 4 GB로
보고하는 브라우저에서는 부족할 수 있습니다.

## 요약(네이티브, 단일 코어)

| 동작 | 사례 | 시간 s(최소 / 중앙 / 최대) | 가장 큰 메시 점(중앙 / 최대) | 최대 메모리 MiB(중앙 / 최대) |
|---|---:|---|---|---|
| 계산 | 76개 중 75 | 0.33 / 2.97 / 40.8 | 18,379 / 133,945 | 152 / 402 |
| 손실 선로(11점) | 76개 중 75 | 0.95 / 9.31 / 80.3 | 22,614 / 162,052 | 214 / 628 |
| 선폭 찾기(48개 제공) | 0.1 Ω에서 48개 중 17 성공 | 26 / 74 / 256(성공한 것) | 111,095 / 245,721 | 388 / 705 |

시간은 대략 메시 점 수에 비례합니다: 네이티브 중앙값으로 계산은 1만 점당 약 1.6 s, 손실 선로는 3.9 s.
가장 느린 템플릿은 conformal coated와 layered conformal coated coplanar 계열입니다.

## 비용 등급 제안

예상 브라우저 시간 = 네이티브 시간 × 1.8(중앙 배율; 표 JSON에는 상한 추정 × 4.2도 둡니다).

| 등급 | 예상 브라우저 시간 | 제안 |
|---|---|---|
| fast | < 2 s | 모든 기기에서 바로 실행 |
| moderate | 2–15 s | 모든 기기에서 실행, 예상 시간 표시 |
| heavy | ≥ 15 s | 예상 시간 표시. 제한 기기에서는 지금의 선폭 찾기처럼 컴퓨터로 넘김 |

시작값 기준 개수: 계산 fast 15, moderate 36, heavy 25; 손실 선로 fast 3, moderate 27, heavy 46; 선폭 찾기는
모두 heavy(예상 34–660 s). 지금 `costClass`는 `catalog-analyze`를 가볍다고 보고 일부 저장 스키마만 무겁다고
봅니다. 이 표로는 기본 계산의 4분의 1과 손실 선로 대부분이 heavy이고, 가장 큰 손실 선로는 WebAssembly
메모리도 약 1.4 GiB 필요합니다. `cost-table.json`을 템플릿·동작으로 찾는 것이 가장 간단하며, 입력을 바꾼
경우에는 템플릿보다 메시 크기가 더 나은 예측 변수입니다.

## 발견

- **기본 허용오차 0.1 Ω의 선폭 찾기가 이 시작값에서 48개 중 31개 템플릿에서 실패합니다.** 26개는
  "refined mesh misses target"으로 멈춥니다: 검색은 목표를 맞추지만 따로 세분한 메시가 임피던스를 0.1 Ω보다
  많이 움직입니다(한 기록: 101.708 → 101.915 Ω). 5개는 300,000점 한도에 닿습니다(`grounded_coplanar`,
  `layered_grounded_coplanar`, `coupled_layered_grounded_coplanar`, 비대칭 coated coplanar 쌍 두 개).
  0.5 Ω에서는 26개 중 25개가 성공하고 `coupled_conformal_coated_grounded_coplanar`는 여전히 못 맞추며, 점 한도
  사례는 그대로 한도를 넘습니다. v1 상자(시도한 8개 중 7개 실패)와 35 µm 도체(시도한 4개 모두 실패)로는
  설명되지 않습니다. 실패한 검색도 성공한 검색과 비슷한 비용이 듭니다.
  이 측정 뒤에 workbench 기본값을 바꿨습니다(0.5 Ω, 허용오차의 절반에서 멈추는 검색, 점 한도 다섯
  템플릿의 더 성긴 검색 메시). 이유는 `workbench/COST.ko.md`에 있습니다. 아래 표는 이전 기본값으로 잰
  결과입니다.
- **`cutout_reference_microstrip`**(배치 브랜치)은 카탈로그의 일반 시작값에서 실패합니다. `cutout_width`
  0.1 mm와 `plane_width` 0.1 mm가 길이 0인 메시 변을 만들고, 손실 선로는 "ground Fourier/quadrature refinement
  did not converge"로 멈춥니다. 카탈로그는 시작값이 모든 템플릿에서 유효한 단면을 만든다고 하므로, 이
  템플릿에는 전용 시작값이 필요합니다.
- 한 가지 입력 묶음에서의 관측입니다. 도구로 다시 잴 수 있습니다: `tools/web_cost/measure.py --help`.

## 재현

명령은 [영문 문서](../../../../../packages/sipi/web_cost.md#reproduce)와 같습니다.

## 템플릿별

네이티브 단일 코어 시간 · 가장 큰 메시(천 점) · 예상 브라우저 시간의 등급. 선폭 찾기는 평가 횟수를 보이고,
실패하면 이유(refine miss: 세분 메시 불일치, point limit: 점 한도)와 0.5 Ω 재시도 결과를 보입니다.
"–": 제공 안 함(workbench 양식 없음).

| Template | Analyze | Lossy line (11 f) | Width search |
|---|---|---|---|
| `asymmetric_coupled_coated_grounded_coplanar` | 12.4 s · 55k · heavy | 22.7 s · 61k · heavy | 348 s · – ev · heavy · **point limit** (0.5 Ω: error) |
| `asymmetric_coupled_coated_microstrip` | 2.8 s · 16k · moderate | 8.8 s · 24k · heavy | 110 s · 11 ev · heavy |
| `asymmetric_coupled_coated_unbacked_coplanar` | 12.9 s · 55k · heavy | 24.5 s · 61k · heavy | 364 s · – ev · heavy · **point limit** (0.5 Ω: error) |
| `asymmetric_coupled_conformal_coated_grounded_coplanar` | 27.7 s · 127k · heavy | 63.3 s · 155k · heavy | 109 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `asymmetric_coupled_conformal_coated_microstrip` | 6.7 s · 37k · moderate | 18.0 s · 49k · heavy | 58 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `asymmetric_coupled_conformal_coated_unbacked_coplanar` | 22.9 s · 127k · heavy | 59.1 s · 154k · heavy | 112 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `asymmetric_coupled_coplanar_stripline` | 2.6 s · 16k · moderate | 8.5 s · 19k · heavy | 58 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `asymmetric_coupled_grounded_coplanar` | 2.3 s · 17k · moderate | 9.0 s · 20k · heavy | 97 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `asymmetric_coupled_layered_coated_grounded_coplanar` | 10.2 s · 58k · heavy | 37.0 s · 74k · heavy | – |
| `asymmetric_coupled_layered_coated_microstrip` | 3.5 s · 19k · moderate | 11.7 s · 29k · heavy | – |
| `asymmetric_coupled_layered_coated_unbacked_coplanar` | 12.4 s · 57k · heavy | 31.3 s · 67k · heavy | – |
| `asymmetric_coupled_layered_conformal_coated_grounded_coplanar` | 38.1 s · 131k · heavy | 70.4 s · 159k · heavy | – |
| `asymmetric_coupled_layered_conformal_coated_microstrip` | 9.2 s · 42k · heavy | 23.0 s · 54k · heavy | – |
| `asymmetric_coupled_layered_conformal_coated_unbacked_coplanar` | 27.7 s · 130k · heavy | 63.6 s · 157k · heavy | – |
| `asymmetric_coupled_layered_coplanar_stripline` | 1.8 s · 15k · moderate | 6.7 s · 17k · moderate | 62 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `asymmetric_coupled_layered_grounded_coplanar` | 3.1 s · 19k · moderate | 12.3 s · 26k · heavy | 78 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `asymmetric_coupled_layered_microstrip` | 1.2 s · 8k · moderate | 5.9 s · 14k · moderate | 32 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `asymmetric_coupled_layered_stripline` | 0.7 s · 5k · fast | 2.6 s · 6k · moderate | 19 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `asymmetric_coupled_layered_unbacked_coplanar` | 3.0 s · 19k · moderate | 9.7 s · 22k · heavy | – |
| `asymmetric_coupled_microstrip` | 0.8 s · 6k · fast | 3.3 s · 8k · moderate | 38 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `asymmetric_coupled_stripline` | 1.1 s · 6k · fast | 1.9 s · 8k · moderate | 25 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `asymmetric_coupled_unbacked_coplanar` | 3.2 s · 18k · moderate | 8.4 s · 21k · heavy | 134 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `asymmetric_layered_broadside_stripline` | 1.3 s · 8k · moderate | 1.9 s · 8k · moderate | – |
| `broadside_stripline` | 1.2 s · 8k · moderate | 2.3 s · 8k · moderate | 107 s · 11 ev · heavy |
| `coated_grounded_coplanar` | 9.6 s · 48k · heavy | 15.5 s · 54k · heavy | 176 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `coated_microstrip` | 1.4 s · 10k · moderate | 5.0 s · 16k · moderate | 161 s · 11 ev · heavy |
| `coated_unbacked_coplanar` | 8.6 s · 49k · heavy | 16.1 s · 54k · heavy | 201 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `conformal_coated_grounded_coplanar` | 23.0 s · 114k · heavy | 42.5 s · 135k · heavy | 48 s · 10 ev · heavy |
| `conformal_coated_microstrip` | 4.1 s · 24k · moderate | 8.8 s · 30k · heavy | 34 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `conformal_coated_unbacked_coplanar` | 21.2 s · 114k · heavy | 41.0 s · 135k · heavy | 59 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `coplanar_stripline` | 2.1 s · 14k · moderate | 5.6 s · 17k · moderate | 57 s · 11 ev · heavy |
| `coupled_coated_grounded_coplanar` | 14.0 s · 55k · heavy | 26.0 s · 62k · heavy | 256 s · 12 ev · heavy |
| `coupled_coated_microstrip` | 2.7 s · 17k · moderate | 9.3 s · 24k · heavy | 74 s · 12 ev · heavy |
| `coupled_coated_unbacked_coplanar` | 14.0 s · 56k · heavy | 25.6 s · 62k · heavy | 264 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `coupled_conformal_coated_grounded_coplanar` | 29.2 s · 130k · heavy | 63.0 s · 157k · heavy | 71 s · – ev · heavy · **refine miss** (0.5 Ω: error) |
| `coupled_conformal_coated_microstrip` | 7.0 s · 39k · moderate | 16.9 s · 52k · heavy | 47 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `coupled_conformal_coated_unbacked_coplanar` | 24.2 s · 130k · heavy | 67.2 s · 157k · heavy | 73 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `coupled_coplanar_stripline` | 2.5 s · 16k · moderate | 8.9 s · 19k · heavy | 71 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `coupled_dual_stripline` | 1.7 s · 9k · moderate | 3.2 s · 11k · moderate | – |
| `coupled_grounded_coplanar` | 2.7 s · 17k · moderate | 9.8 s · 20k · heavy | 65 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `coupled_layered_coated_grounded_coplanar` | 10.7 s · 59k · heavy | 36.1 s · 75k · heavy | – |
| `coupled_layered_coated_microstrip` | 3.5 s · 20k · moderate | 13.8 s · 30k · heavy | – |
| `coupled_layered_coated_unbacked_coplanar` | 11.9 s · 58k · heavy | 29.5 s · 69k · heavy | – |
| `coupled_layered_conformal_coated_grounded_coplanar` | 40.8 s · 134k · heavy | 80.3 s · 162k · heavy | – |
| `coupled_layered_conformal_coated_microstrip` | 10.6 s · 44k · heavy | 23.7 s · 57k · heavy | – |
| `coupled_layered_conformal_coated_unbacked_coplanar` | 29.4 s · 132k · heavy | 64.4 s · 160k · heavy | – |
| `coupled_layered_coplanar_stripline` | 1.9 s · 15k · moderate | 7.1 s · 17k · moderate | 61 s · 11 ev · heavy |
| `coupled_layered_grounded_coplanar` | 3.1 s · 19k · moderate | 13.7 s · 26k · heavy | 213 s · – ev · heavy · **point limit** (0.5 Ω: error) |
| `coupled_layered_microstrip` | 1.3 s · 8k · moderate | 6.6 s · 14k · moderate | 95 s · 8 ev · heavy |
| `coupled_layered_stripline` | 1.0 s · 5k · fast | 2.7 s · 6k · moderate | 84 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `coupled_layered_unbacked_coplanar` | 3.0 s · 20k · moderate | 9.1 s · 23k · heavy | – |
| `coupled_microstrip` | 0.8 s · 7k · fast | 3.3 s · 8k · moderate | 113 s · 12 ev · heavy |
| `coupled_stripline` | 0.8 s · 6k · fast | 2.1 s · 8k · moderate | 78 s · 8 ev · heavy |
| `coupled_unbacked_coplanar` | 3.1 s · 19k · moderate | 10.2 s · 21k · heavy | 90 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `cutout_reference_microstrip` | **error** | **error** | not run |
| `dual_stripline` | 0.6 s · 5k · fast | 1.4 s · 6k · moderate | – |
| `grounded_coplanar` | 2.0 s · 15k · moderate | 5.6 s · 17k · moderate | 218 s · – ev · heavy · **point limit** (0.5 Ω: error) |
| `layered_broadside_stripline` | 1.3 s · 8k · moderate | 2.4 s · 8k · moderate | 98 s · 11 ev · heavy |
| `layered_coated_grounded_coplanar` | 8.4 s · 51k · heavy | 25.1 s · 66k · heavy | – |
| `layered_coated_microstrip` | 1.8 s · 12k · moderate | 10.1 s · 22k · heavy | – |
| `layered_coated_unbacked_coplanar` | 8.2 s · 51k · moderate | 18.8 s · 60k · heavy | – |
| `layered_conformal_coated_grounded_coplanar` | 32.8 s · 118k · heavy | 51.3 s · 140k · heavy | – |
| `layered_conformal_coated_microstrip` | 7.0 s · 28k · moderate | 10.5 s · 35k · heavy | – |
| `layered_conformal_coated_unbacked_coplanar` | 26.5 s · 116k · heavy | 43.1 s · 139k · heavy | – |
| `layered_coplanar_stripline` | 2.0 s · 13k · moderate | 4.7 s · 15k · moderate | 52 s · 11 ev · heavy |
| `layered_grounded_coplanar` | 2.6 s · 16k · moderate | 8.7 s · 23k · heavy | 166 s · – ev · heavy · **point limit** (0.5 Ω: error) |
| `layered_microstrip` | 0.7 s · 5k · fast | 4.3 s · 11k · moderate | 63 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
| `layered_stripline` | 0.3 s · 3k · fast | 1.0 s · 4k · fast | 36 s · 11 ev · heavy |
| `layered_unbacked_coplanar` | 1.9 s · 17k · moderate | 6.3 s · 21k · moderate | – |
| `microstrip` | 0.5 s · 4k · fast | 1.6 s · 6k · moderate | 51 s · 11 ev · heavy |
| `offset_stripline` | 0.4 s · 3k · fast | 0.9 s · 4k · fast | 29 s · 11 ev · heavy |
| `one_sided_grounded_coplanar` | 1.1 s · 9k · fast | 3.5 s · 11k · moderate | – |
| `split_gap_broadside_stripline` | 1.7 s · 11k · moderate | 2.4 s · 11k · moderate | – |
| `stripline` | 0.3 s · 3k · fast | 1.1 s · 4k · fast | 26 s · 8 ev · heavy |
| `tapered_layered_broadside_stripline` | 0.8 s · 7k · fast | 1.8 s · 7k · moderate | – |
| `unbacked_coplanar` | 2.4 s · 16k · moderate | 6.1 s · 18k · moderate | 67 s · – ev · heavy · **refine miss** (0.5 Ω: ok) |
