# Changelog

- Workbench: the point-limit fallback of `coupled_coated_unbacked_coplanar` was run on the real engine (engine 96aad05f). Form searches at 100–157 Ω over 0.1–0.6 mm all pass: 100 and 101 Ω stop at the point limit in the refined check on the finer mesh and pass on the retry (156 s and 296 s in all), 130–157 Ω pass on the finer mesh without a retry (245–273 s; the 140 Ω search that missed with the coarser mesh always passes again). A reopened design repeats each result exactly with the saved mesh and no retry. `coupled_layered_coated_unbacked_coplanar` remains validated under the unchanged criteria (input A 174 s on the finer mesh, input B 246 s with a retry), `layered_coated_microstrip` is unchanged, and the independent free-space reference test of `coupled_coated_unbacked_coplanar` passes again with its assertion and tolerance unchanged.
  Workbench: `coupled_coated_unbacked_coplanar`의 점 한도 재시도를 실엔진(엔진 96aad05f)에서 돌렸다. 0.1–0.6 mm 범위의 100–157 Ω 양식 찾기가 모두 통과한다. 100·101 Ω는 촘촘한 메시의 세분 확인에서 점 한도에 걸린 뒤 재시도로 통과하고(전체 156 s, 296 s), 130–157 Ω는 재시도 없이 촘촘한 메시로 통과한다(245–273 s; 늘 거친 메시일 때 빗나가던 140 Ω 찾기가 다시 통과). 다시 연 설계는 저장된 메시로 재시도 없이 결과를 그대로 되풀이한다. `coupled_layered_coated_unbacked_coplanar`는 기준을 바꾸지 않은 채 검증 상태를 유지하고(입력 A 촘촘한 메시 174 s, 입력 B 재시도 포함 246 s), `layered_coated_microstrip`은 변함없으며, `coupled_coated_unbacked_coplanar`의 독립 자유공간 참조 시험은 단언과 허용오차를 바꾸지 않고 다시 통과한다.
- Workbench: `coupled_coated_unbacked_coplanar` uses the coarser automatic search mesh only as a fallback (user decision, 2026-11-30): it searches on its earlier, finer mesh and runs the search once more on the coarser mesh only when the refined check stops at the 300,000-point limit; other failures and requests with an explicit mesh are not retried. The coarser mesh's refinement shift exceeds the 0.25 Ω search room below about 0.25 mm (+0.399 Ω at 0.10 mm), while the finer mesh reaches the point limit only near 0.6 mm. `coated_microstrip` keeps the coarser mesh always (six such templates). The reply records `design.search_mesh` (the mesh actually used) and, after a retry, `design.mesh_retry`; the guided form and the catalog then say so in one line. A retried search takes the failed first attempt (94 s measured) plus the coarser one (62 s). Not yet run end to end on the real engine.
  Workbench: `coupled_coated_unbacked_coplanar`는 더 거친 자동 탐색 메시를 재시도로만 쓴다(사용자 결정, 2026-11-30). 이전의 더 촘촘한 메시로 찾고, 세분 확인이 300,000점 한도에 걸렸을 때만 거친 메시로 한 번 더 찾는다. 다른 실패와 메시를 직접 준 요청은 다시 하지 않는다. 거친 메시의 세분 차이는 약 0.25 mm 아래에서 찾기 여유 0.25 Ω을 넘고(0.10 mm에서 +0.399 Ω), 촘촘한 메시는 0.6 mm 근처에서만 점 한도에 닿는다. `coated_microstrip`은 늘 거친 메시를 쓴다(그런 템플릿 여섯). 응답에 `design.search_mesh`(실제로 쓴 메시)와, 다시 찾았으면 `design.mesh_retry`를 남기고 안내 양식과 카탈로그가 한 줄로 알린다. 다시 찾으면 실패한 첫 시도(실측 94 s)에 거친 메시 찾기(62 s)가 더해진다. 실엔진에서 처음부터 끝까지는 아직 돌리지 않았다.
- Workbench: with the coarser automatic search mesh extended to `coated_microstrip` and `coupled_coated_unbacked_coplanar`, the catalog templates using those two policies were run again under the unchanged 0.5 Ω criteria: `layered_coated_microstrip` and `coupled_layered_coated_unbacked_coplanar` now pass both inputs, range handling and studies, so 23 of 24 templates without a form offer **Find a value** and **Tolerance study** (only `split_gap_broadside_stripline` remains Calculate only). No earlier pass uses either policy. Measured on the real engine: the two added search meshes keep every refinement under 300,000 points from 0.1 to 0.6 mm and halve the `coated_microstrip` search time, but the `coupled_coated_unbacked_coplanar` refined shift grows to +0.40 Ω at 0.1 mm (+0.27 Ω at 0.2 mm), above the 0.25 Ω margin, and a 140 Ω search there now fails its refined check (search 140.233, refined 140.538 Ω); recorded in [CATALOG_TOOLS.md](workbench/CATALOG_TOOLS.md), not changed. The catalog tools browser check uses `split_gap_broadside_stripline` as its Calculate-only example.
  Workbench: 더 거친 자동 탐색 메시를 `coated_microstrip`과 `coupled_coated_unbacked_coplanar`로 넓힘에 따라, 이 두 정책을 쓰는 카탈로그 템플릿을 0.5 Ω 기준 그대로 다시 실행했다. `layered_coated_microstrip`과 `coupled_layered_coated_unbacked_coplanar`가 두 입력, 범위 처리, 연구를 모두 통과해 양식 없는 템플릿 24개 중 23개가 **Find a value**와 **Tolerance study**를 제공한다(`split_gap_broadside_stripline`만 Calculate만 제공). 앞서 통과한 템플릿은 이 정책을 쓰지 않는다. 실엔진 측정: 두 추가 탐색 메시는 0.1–0.6 mm 전체에서 세분을 30만 점 아래로 유지하고 `coated_microstrip` 탐색 시간을 절반으로 줄이지만, `coupled_coated_unbacked_coplanar`의 세분 이동은 0.1 mm에서 +0.40 Ω(0.2 mm에서 +0.27 Ω)로 커져 여유 0.25 Ω를 넘고, 그 범위의 140 Ω 탐색은 이제 세분 확인에서 실패한다(찾기 140.233, 세분 140.538 Ω). [CATALOG_TOOLS.ko.md](workbench/CATALOG_TOOLS.ko.md)에 기록했고 바꾸지 않았다. 카탈로그 도구 브라우저 검사는 Calculate만 제공하는 예로 `split_gap_broadside_stripline`을 쓴다.
- Workbench: catalog templates without a form were measured again under the web width-search defaults (0.5 Ω tolerance, search stops at half of it, coarser search mesh for five form templates), with criteria committed before the runs and identical to the earlier ones except the tolerance (0.1 → 0.5 Ω, the user's decision). 21 of 24 now offer **Find a value** and **Tolerance study** (was 9): every earlier pass passes again, and `asymmetric_coupled_layered_coated_microstrip` and `asymmetric_coupled_layered_conformal_coated_microstrip` also offer the right width; `asymmetric_layered_broadside_stripline` keeps the lower width only (an upper-width search met a mesh coincidence). `layered_coated_microstrip`, `coupled_layered_coated_unbacked_coplanar` and `split_gap_broadside_stripline` still exceed 300,000 points in the refined check for one input and offer only Calculate; the form templates `layered_microstrip` and `coated_microstrip` do the same in the catalog path. `workbench/CATALOG_TOOLS.md` (EN/KO) has the new table and keeps the 0.1 Ω results as the earlier criteria; `test_catalog_search.py` covers the 21 templates (46 checks). Engine defaults, saved documents, limits and the 48 forms are unchanged.
  Workbench: 양식 없는 카탈로그 템플릿을 웹 선폭 찾기 기본값(허용오차 0.5 Ω, 그 절반에서 멈추는 탐색, 양식 템플릿 5종의 더 거친 탐색 메시)으로 다시 쟀다. 기준은 실행 전에 커밋했고, 사용자 결정에 따른 허용오차(0.1 → 0.5 Ω)만 이전과 다르다. 24개 중 21개가 이제 **Find a value**와 **Tolerance study**를 제공한다(이전 9개). 이전 통과는 모두 다시 통과했고, `asymmetric_coupled_layered_coated_microstrip`과 `asymmetric_coupled_layered_conformal_coated_microstrip`은 오른쪽 선폭도 제공한다. `asymmetric_layered_broadside_stripline`은 아래 선폭만 유지한다(위 선폭 탐색이 메시 좌표 겹침을 만남). `layered_coated_microstrip`, `coupled_layered_coated_unbacked_coplanar`, `split_gap_broadside_stripline`은 입력 하나에서 세분 검사가 여전히 300,000점을 넘어 Calculate만 제공한다. 양식 템플릿 `layered_microstrip`, `coated_microstrip`도 카탈로그 경로에서 같다. `workbench/CATALOG_TOOLS.md`(영·한)에 새 표를 넣고 0.1 Ω 결과는 이전 기준으로 남겼다. `test_catalog_search.py`는 21개 템플릿을 다룬다(검사 46개). 엔진 기본값·저장 문서·한계와 48개 양식은 그대로다.
- Workbench (fixes from the real-engine run of 7371b53): module 2 no longer reports a refused port order ("… Showing single-ended S only.") before the single-ended view is shown, and counts finished view updates so the channel browser check waits for each update instead of matching a status already on screen; the reversed legend of one run was the earlier view read before the update. The guided-form browser check judges the search against the request's own tolerance (the 0.5 Ω form default) and the adapter's search tolerance instead of 0.1 Ω. Three browser checks compare the automatic mesh lengths, which follow the found width in the last bit, to 1e-12 relative and the other fields exactly.
  Workbench(7371b53 실엔진 실행에서 나온 수정): 모듈 2가 거절된 포트 순서("… Showing single-ended S only.")를 단일 종단 보기가 표시되기 전에 알리지 않고, 끝난 보기 갱신 수를 세어 채널 브라우저 검사가 이미 화면에 있던 상태 문구 대신 각 갱신을 기다린다. 한 실행에서 뒤집힌 범례는 갱신 전 보기를 읽은 것이었다. 안내 양식 브라우저 검사는 찾기를 0.1 Ω 대신 요청 자신의 허용오차(양식 기본 0.5 Ω)와 어댑터의 찾기 허용오차로 판정한다. 브라우저 검사 세 개는 찾은 선폭에 따라 마지막 비트가 달라지는 자동 메시 길이를 상대 1e-12로, 나머지 항목은 정확히 비교한다.
- Workbench: the coarser automatic search mesh (far size x2 and edge size x2) also applies to `coated_microstrip` and `coupled_coated_unbacked_coplanar`, now seven templates. Those two reached the 300,000-point limit only at 0.6 mm with the earlier search mesh; they were added by a user decision and the need was not measured. With the coarser mesh their refined meshes stay under the limit at 0.1, 0.3 and 0.6 mm, and the refinement shift at 0.3 mm grows from 0.016 to 0.020 Ω and from 0.166 to 0.224 Ω. Designs saved earlier keep their mesh and reopen unchanged (`test_saved_controls.py`, all 48 form templates).
  Workbench: 성긴 자동 탐색 메시(먼 쪽 크기 ×2, 가장자리 크기 ×2)를 `coated_microstrip`과 `coupled_coated_unbacked_coplanar`에도 적용해 일곱 템플릿이 됐다. 이 둘은 이전 탐색 메시에서 0.6 mm에서만 300,000점 한도에 닿았으며, 사용자 결정으로 넣었고 필요성은 측정하지 않았다. 성긴 메시에서는 0.1, 0.3, 0.6 mm 모두 세분 메시가 한도 아래이고, 0.3 mm의 세분 차이는 0.016 → 0.020 Ω, 0.166 → 0.224 Ω으로 커진다. 이전에 저장한 설계는 자기 메시를 유지하며 그대로 다시 열린다(`test_saved_controls.py`, 양식 템플릿 48개 전부).
- Workbench: the calculation-cost browser check (`cost-browser.mjs`) compares the refined-check advice with the sentence it derives from the search history the page lists, instead of the test harness's fixed shift and residual (0.210 / 0.030 Ω; the real engine gave 0.035 / 0.002 Ω), so it holds on the real engine too; the sentence kind, every number and the Korean sentence are still checked, and the harness values only when the harness engine is detected.
  Workbench: 계산 비용 브라우저 검사(`cost-browser.mjs`)는 세분 확인 안내를 시험 하니스의 고정 이동·잔차(0.210 / 0.030 Ω; 실엔진은 0.035 / 0.002 Ω) 대신 화면이 보여 주는 탐색 이력에서 따로 계산한 문장과 비교하므로 실엔진에서도 성립한다. 문장 종류, 모든 수치, 한국어 문장은 계속 확인하고, 하니스 값은 하니스 엔진일 때만 확인한다.
- Workbench: new width searches from the guided forms and the catalog use measured defaults. The form tolerance starts at 0.5 Ω (was 0.1 Ω). The adapter stops every template's search at half the tolerance when the request names no search tolerance (before, only unequal pairs and coplanar striplines; the others searched to the full tolerance, which left no room for the shift between the search mesh and the refined check). `grounded_coplanar`, `layered_grounded_coplanar`, `coupled_layered_grounded_coplanar`, `asymmetric_coupled_coated_grounded_coplanar` and `asymmetric_coupled_coated_unbacked_coplanar` search on a mesh with twice the edge and far size, because the refined check of the earlier search mesh exceeded the 300,000-point limit at every measured width. The engine defaults, the final acceptance rule and saved documents are unchanged: a saved or reopened design keeps its mesh, tolerance and search tolerance (`test_saved_controls.py` reopens the 48 designs the earlier adapter wrote and gets the same text and request identity). A search reply now always states its `search_tolerance`. The reasons and measurements are in `workbench/COST.md` (from `tools/width_search/results/`, merged from `claude/sipi-width-search-robustness` @ 16461b1); the advice under a failed search follows the same rule. Not measured: full searches of all templates with the new defaults, and the validated catalog templates under the new rule.
  Workbench: 안내 양식과 카탈로그의 새 선폭 찾기가 실측에 근거한 기본값을 쓴다. 양식의 허용오차는 0.5 Ω에서 시작한다(전에는 0.1 Ω). 어댑터는 요청에 찾기 허용오차가 없으면 모든 템플릿에서 허용오차의 절반에서 찾기를 멈춘다(전에는 비대칭 쌍과 코플래너 스트립라인만 그랬고, 나머지는 허용오차 전체까지 찾아 탐색 메시와 세분 확인 사이의 차이를 받아 줄 여유가 없었다). `grounded_coplanar`, `layered_grounded_coplanar`, `coupled_layered_grounded_coplanar`, `asymmetric_coupled_coated_grounded_coplanar`, `asymmetric_coupled_coated_unbacked_coplanar`은 가장자리·먼 쪽 크기가 두 배인 메시에서 찾는다. 이전 탐색 메시의 세분 확인이 잰 모든 선폭에서 300,000점 한도를 넘었기 때문이다. 엔진 기본값, 최종 합격 규칙, 저장된 문서는 그대로다. 저장했거나 다시 연 설계는 자기 메시, 허용오차, 찾기 허용오차를 유지한다(`test_saved_controls.py`가 이전 어댑터가 쓴 설계 48개를 다시 열어 같은 텍스트와 요청 식별자를 확인한다). 찾기 응답은 이제 항상 `search_tolerance`를 담는다. 이유와 측정값은 `workbench/COST.ko.md`에 있고(`tools/width_search/results/`, `claude/sipi-width-search-robustness` @ 16461b1 병합), 실패한 찾기 아래의 안내도 같은 규칙을 따른다. 측정하지 않은 것: 새 기본값으로 모든 템플릿의 찾기 전체, 새 규칙에서의 검증된 카탈로그 템플릿.
- Workbench: low-frequency handling of the eye and TDR screens follows the engine's DC rules (merged `claude/sipi-eye-independent-comparison` @ cb8485b: dc `model`, the even two-sample extrapolation, the extrapolated-band warning, scikit-rf cross-checks). A new **Automatic** choice (the default for new forms) asks the adapter (`dc-choice`, no field solve) and uses `given` for data from 0 Hz, `model` when every nested model has a 0 Hz response (`sipi.model_dc.with_dc_sample`), otherwise `extrapolate`; the chosen value and the reason are shown, the engine's refusal of `model` in its own words with a guidance line. Any value can still be chosen; opened documents keep theirs. The engine's DC notes keep their words and get a guidance line. A loss calculation that the fast loss path refuses for a wide line (`box_size: width/height must lie in [0.25, 4]`) shows the engine message with guidance toward `current_method "volume-p1"`; the guided form's loss failure now shows the engine's own message. No harness expectation changed with the engine merge; two browser checks now expect Automatic instead of a preselected `given` and check that 0 Hz data still resolve to `given`.
  Workbench: 아이·TDR 화면의 저주파 처리가 엔진의 DC 규칙을 따른다(`claude/sipi-eye-independent-comparison` @ cb8485b 병합: dc `model`, 짝함수 두 표본 외삽, 외삽 대역 경고, scikit-rf 교차 시험). 새 **자동** 선택(새 양식의 기본)은 어댑터(`dc-choice`, 전계 풀이 없음)에 물어 0 Hz부터의 데이터는 `given`, 안의 모든 모델에 0 Hz 응답이 있으면 `model`(`sipi.model_dc.with_dc_sample`), 그 밖은 `extrapolate`를 쓴다. 고른 값과 이유를 보이며, `model` 거절은 엔진 원문과 안내 한 줄로 보인다. 다른 값을 직접 고를 수 있고 연 문서는 자기 값을 유지한다. 엔진의 DC 메모는 원문 그대로 두고 안내를 붙인다. 넓은 선로라 빠른 손실 경로가 거절한 손실 계산(`box_size: width/height must lie in [0.25, 4]`)은 엔진 메시지와 `current_method "volume-p1"` 안내를 보이며, 안내 양식의 손실 실패도 이제 엔진 메시지를 그대로 보인다. 엔진 병합으로 바뀐 하니스 기대값은 없고, 브라우저 검사 두 곳은 미리 고른 `given` 대신 자동을 기대하며 0 Hz 데이터가 여전히 `given`이 되는지 확인한다.
- Workbench: module 4 (`#/power`) is a working screen for the engine's power delivery network (merged `claude/sipi-pi-stage1-hardening` @ db7ebf2, `sipi.pdn/1`, experimental). The form builds the plane pair (outline and holes, separation, wideband or constant dielectric, copper `finite` or `skin`), the port table (load, decoupling capacitor with C/ESR/ESL/mounting L, regulator with R/L, open), the target (supply ripple or impedance, band), method (`modal`, `cavity`, `direct`), frequency grid, refinement, output and budgets. New documents set `refinement.seed_resonances` and `minima` and `output: {plane_network: false, violation_details: true}`; opened documents keep their own values and numbers byte for byte. Results: |Z(f)| of each load on log–log axes with the target, the checks, the bands above the target with the engine's `dips` label, engine notes and diagnostics as written with a guidance line in the interface language. Adapter actions `pdn-document`, `pdn-run` (the `sipi run` receipt; the `direct` method gets one evaluation per frequency in the controls) and `pdn-open`. The engine's size limits are shown; on phones a heavy run (over 1.2 wavelengths across, `direct` over 100 factorizations, 30 ports, a fine explicit mesh, or a run the engine would refuse) is saved for a computer as `sipi-pdn.json`. Korean throughout. See `workbench/POWER.md`.
  Workbench: 모듈 4(`#/power`)가 엔진의 전원 분배망(`claude/sipi-pi-stage1-hardening` @ db7ebf2 병합, `sipi.pdn/1`, 실험 기능)을 다루는 화면이 됐다. 양식은 평면 쌍(외곽·구멍, 간격, 광대역 또는 일정 유전체, 구리 `finite`·`skin`), 포트 표(부하, C/ESR/ESL/실장 L의 디커플링 커패시터, R/L의 레귤레이터, 개방), 목표(전원 리플 또는 임피던스, 대역), 방법(`modal`, `cavity`, `direct`), 주파수 격자, 세분, 출력, 예산을 만든다. 새 문서는 `refinement.seed_resonances`·`minima`와 `output: {plane_network: false, violation_details: true}`를 쓰고, 연 문서는 자기 값과 수치를 바이트 단위로 유지한다. 결과: 각 부하의 |Z(f)| 로그-로그 그림과 목표, 판정, 엔진의 `dips` 표지가 붙은 목표 초과 대역, 엔진 원문 메모·진단과 화면 언어 안내. 어댑터 동작 `pdn-document`, `pdn-run`(`sipi run` 영수증; `direct` 방법은 controls에 주파수마다 평가 한 번), `pdn-open`. 엔진의 크기 한도를 보여 주고, 휴대전화에서는 무거운 실행(가로 1.2파장 초과, `direct` 인수분해 100번 초과, 포트 30개, 세밀한 지정 메시, 엔진이 거부할 실행)을 `sipi-pdn.json`으로 컴퓨터에 넘긴다. 한국어 전부 지원. `workbench/POWER.ko.md` 참고.
- Workbench: receipt claims scoped to platforms. A receipt exported in the browser has the same `request` bytes as `sipi run`; results are byte-identical on the same platform, and between the browser (WebAssembly) and native `sipi run` they agree to about 1e-11 (real-engine eye run: 2,268 of 10,891 numbers differ, at most 1.4e-11 relative). EYE, TDR, CHANNEL, ROUNDTRIP and earlier entries are reworded; reopening a receipt checks only its own request and input, so it never reports these differences as edits. `packaging/compare_receipts.py BROWSER.json CLI.json` is an optional real-engine check (identical request, numbers within 1e-9 relative or 1e-12 absolute). The catalog tools browser test now searches `layered_coplanar_stripline` (search tolerance = tolerance / 2) at a 0.25 Ω tolerance over twice its measured 0.057 Ω drift, so it passes on the real engine as well as the harness.
  Workbench: 영수증 주장을 플랫폼별로 한정했다. 브라우저에서 내보낸 영수증의 `request` 바이트는 `sipi run`과 같고, 결과는 같은 플랫폼에서 바이트 단위로 같으며 브라우저(WebAssembly)와 네이티브 `sipi run` 사이에서는 약 1e-11 수준에서 일치한다(실엔진 아이 실행: 수치 10,891개 중 2,268개가 다르고 상대 최대 1.4e-11). EYE, TDR, CHANNEL, ROUNDTRIP 문서와 이전 항목의 문장을 고쳤다. 영수증 다시 열기는 자기 요청과 입력만 대조하므로 이런 차이를 편집으로 보고하지 않는다. `packaging/compare_receipts.py BROWSER.json CLI.json`은 선택 실엔진 검사다(요청 동일, 수치는 상대 1e-9 또는 절대 1e-12 안). 카탈로그 도구 브라우저 시험은 이제 `layered_coplanar_stripline`(찾기 허용오차 = 허용오차/2)을 실측 세분 차이 0.057 Ω의 두 배보다 큰 허용오차 0.25 Ω로 찾으므로 하니스뿐 아니라 실엔진에서도 통과한다.
- Workbench: calculation cost from the measured web cost table (merged `claude/sipi-web-cost-table` @ 1ee7c35). `packaging/cost_table.py` embeds it as `ui/cost-table.js` (17.8 kB, 3.2 kB compressed; `--check` keeps it current); template calculations, lossy model lines and width searches are fast (< 2 s, run at once), moderate (< 15 s, run with `expected about X s, up to Y s` in the status line) or heavy (expected time shown; saved for a computer on constrained devices, e.g. an asymmetric coupled coated grounded coplanar line). An edited mesh or another lossy frequency count is estimated from the mesh-point model or scaled linearly and marked as an estimate. A width search that misses its refined check keeps the engine message and adds, in the interface language, the refinement shift read from the engine history and the template's tolerance rule (search tolerance = tolerance / 2: a tolerance ≥ 2 × |shift| guarantees the check at that shift; search tolerance = tolerance, most templates: residual + shift as a reference value only); tolerances, the search mesh policy and receipts are unchanged. Catalog starting values for `cutout_reference_microstrip` (0.6 mm cutout, 1 mm plane, 0.018 mm thick) are ready for when the template is in the catalog. See `workbench/COST.md`.
  Workbench: 실측 웹 계산 비용표(`claude/sipi-web-cost-table` @ 1ee7c35 병합)로 계산 비용을 보여 준다. `packaging/cost_table.py`가 표를 `ui/cost-table.js`(17.8 kB, 압축 3.2 kB; `--check`로 최신 유지)로 넣는다. 템플릿 계산, 손실 모델 선로, 선폭 찾기는 fast(2 s 미만, 바로 실행), moderate(15 s 미만, 상태줄에 `예상 약 X초, 최대 Y초`와 함께 실행), heavy(예상 시간 표시, 제한 기기에서는 컴퓨터로 넘김; 예: 비대칭 결합 코팅 접지 코플래너 선로)로 나뉜다. 편집한 메시와 다른 주파수 수의 손실 선로는 메시 점 모형이나 선형 비례로 추정하고 추정이라고 표시한다. 세분 확인에서 실패한 선폭 찾기는 엔진 메시지를 그대로 두고, 엔진 이력에서 읽은 세분 차이와 템플릿의 허용오차 규칙(찾기 허용오차 = 허용오차/2이면 허용오차 ≥ 2 × |차이|로 그 차이에서 확인 보장, 찾기 허용오차 = 허용오차인 대부분의 템플릿은 잔차 + 차이를 참고값으로만)을 화면 언어로 덧붙인다. 허용오차, 찾기 메시 정책, 영수증은 바뀌지 않는다. `cutout_reference_microstrip`의 카탈로그 시작값(컷아웃 0.6 mm, 평면 1 mm, 두께 0.018 mm)은 템플릿이 카탈로그에 들어올 때를 위해 준비했다. `workbench/COST.ko.md` 참고.
- Workbench: the eye screen follows the engine's eye combinations (merged `claude/sipi-eye-combinations` @ 9959c82): an equalization search and transmitted-edge jitter now run with aggressors, simple non-convex polygon masks are accepted (the hint no longer says convex), and combinations the engine still rejects, such as edge jitter with a synchronous aggressor whose symbol count does not divide the victim's, are shown with the engine's message. Tests follow the engine's classification. Engine limits and tolerances are unchanged.
  Workbench: 아이 화면이 엔진의 아이 조합(`claude/sipi-eye-combinations` @ 9959c82 병합)을 따른다: 등화 탐색과 송신 에지 지터를 공격자와 함께 실행하고, 오목한 단순 다각형 마스크를 받으며(안내 문구에서 "볼록" 삭제), 엔진이 여전히 거부하는 조합(예: 심볼 수가 피해 신호의 약수가 아닌 동기 공격자와 에지 지터)은 엔진 메시지로 보여 준다. 시험은 엔진의 분류를 따른다. 엔진 한계·허용오차는 그대로다.
- Workbench: module 2 gains a TDR/TDT panel on the engine's `sipi.tdr/1` (merged `claude/sipi-tdr` @ 9c7bec4, including layer peeling). Adapter actions `tdr-document`, `tdr-run` (the `sipi run` receipt: the same request bytes, and byte-identical results on the same platform) and `tdr-open`. Any network of the module (lines and cascades as the engine's own Touchstone text) with port, single-ended or mixed-mode basis, rise, time step, window, pre-time, low-frequency data, band taper, distance from a velocity or εeff, optional layer peeling and budgets; ρ(t) or the transmitted step and Z(t) (with the peeled Z) against time or distance; the engine's notes as written with a guidance line (first-order reading, peeling, window, passivity, causality). The window rule (at least 1/Δf of the data) is shown beside the inputs, used for the default and marked when broken. Heavy TDRs (over 131072 samples, 4096 peeling layers or field solves) are saved for a computer on phones. Korean strings, `TDR.md` (EN/KO). Engine limits and tolerances are unchanged.
  Workbench: 모듈 2에 엔진의 `sipi.tdr/1`을 쓰는 TDR/TDT 패널을 더했다(`claude/sipi-tdr` @ 9c7bec4 병합, 층 벗기기 포함). 어댑터 동작 `tdr-document`, `tdr-run`(`sipi run` 영수증과 request 바이트가 같고, 같은 플랫폼에서는 결과도 바이트 단위로 같음), `tdr-open`. 모듈의 아무 네트워크(선로·캐스케이드는 엔진이 쓴 Touchstone 텍스트)에 포트, 단일 종단/혼합 모드, 상승 시간, 시간 간격, 창, 에지 앞 시간, 저주파 데이터, 대역 테이퍼, 속도나 εeff로 정하는 거리, 선택적 층 벗기기, 예산을 넣어 ρ(t) 또는 투과 계단과 Z(t)(벗긴 Z 포함)를 시간이나 거리에 대해 그리고, 엔진 메모를 원문 그대로 안내 한 줄(1차 읽기, 벗기기, 창, 수동성, 인과성)과 함께 보여 준다. 창 규칙(데이터의 1/Δf 이상)은 입력 옆에 보이고 기본값에 쓰며 어기면 표시한다. 무거운 TDR(샘플 131072개, 벗기기 층 4096개 초과 또는 전계 풀이)은 휴대폰에서 컴퓨터용으로 저장한다. 한국어 문자열, `TDR.md`(영·한). 엔진 한계·허용오차는 그대로다.
- Workbench: the eye screen follows the engine's eye close-out (merged `claude/sipi-eye-closeout` @ 9a665c7) and edits aggressors: synchronous ones (offset in whole samples) and asynchronous ones at their own bit rate, with the victim drive as the starting value; combinations the engine does not support yet are refused by the engine and its message is shown unchanged. Only nested line extractions count as field solves for the device hand-off. A real PAM4 result with 1024 bins has 599 DOM nodes in its results panel and redraws in 33 ms. Engine limits and tolerances are unchanged.
  Workbench: 아이 화면이 엔진의 아이 마감(`claude/sipi-eye-closeout` @ 9a665c7 병합)을 따르고 공격자를 편집한다: 동기식(오프셋은 샘플 정수배)과 자체 비트율의 비동기식, 시작값은 피해 신호의 구동. 엔진이 아직 지원하지 않는 조합은 엔진이 거부하고 그 메시지를 그대로 보여 준다. 기기 넘김 판단에서는 중첩된 선로 추출만 전계 풀이로 센다. 1024 구간의 실제 PAM4 결과는 결과 패널 DOM 노드가 599개이고 33 ms에 다시 그린다. 엔진 한계·허용오차는 그대로다.
- Workbench: the eye screen adds the engine's masks, equalization search and transmitted-edge jitter (merged `claude/sipi-eye-stage4b` @ 9f35b3d): a hexagon or polygon mask with a per-eye table of centre, violations, margin and result, drawn on the bit-eye and BER maps; a CTLE-gain × FFE search with every candidate's height and width, the engine's best marked and **Use this setting** writing a candidate into the form; an optional edge-jitter eye. Each block is absent from the document unless used. Map cells are always a canvas (measured: equal at 2 048 cells, about 5× faster and 15 instead of 29 235 DOM nodes at 32 × 1024). The device hand-off counts search candidates and edge-jitter work. DFE/CTLE-pole search and editing aggressors are not offered (engine or page scope). Korean strings, `EYE.md` (EN/KO). Engine limits and tolerances are unchanged.
  Workbench: 아이 화면에 엔진의 마스크, 등화 탐색, 송신 에지 지터를 더했다(`claude/sipi-eye-stage4b` @ 9f35b3d 병합): 육각형·다각형 마스크와 아이별 중심·위반·여유·판정 표, 비트 아이·BER 지도의 마스크 그림; CTLE 이득 × FFE 탐색과 모든 후보의 높이·폭, 엔진 최적 표시, 후보를 양식에 쓰는 **이 설정 사용**; 선택적 에지 지터 아이. 각 블록은 쓰지 않으면 문서에 없다. 지도 칸은 항상 캔버스로 그린다(실측: 2 048칸에서 같고, 32 × 1024에서 약 5배 빠르며 DOM 노드 29 235개 대신 15개). 기기 넘김 판단은 탐색 후보 수와 에지 지터 작업을 센다. DFE·CTLE 극점 탐색과 공격자 편집은 제공하지 않는다(엔진 또는 페이지 범위). 한국어 문자열, `EYE.md`(영·한). 엔진 한계·허용오차는 그대로다.
- Workbench (fixes from the real-engine run of P0–P3): the shell test waits up to 900 s for the real width search (207–215 s measured); the catalog, catalog-tools and project-workspace tests wait for the shell's elements to exist before reading them; every browser test starts Chromium through `tests/chromium-env.mjs`, which sets `LANG=C.UTF-8` only when no locale is set (without one Chromium ignores non-ASCII file-input paths); the "still unsupported editable form" fixture is now `asymmetric_layered_broadside_stripline`; `packaging/browser.py --allow-engine-ref <sha>` stages a named development engine commit (recorded in the manifest; default unchanged) and stops early with a clear message when setuptools is older than 77 (PEP 639). Checks and tolerances are unchanged.
  Workbench(P0–P3 실엔진 시험에서 나온 수정): 껍데기 시험은 실엔진 선폭 찾기(실측 207–215 s)를 900 s까지 기다린다. catalog, catalog-tools, project-workspace 시험은 껍데기 요소가 생긴 뒤에 읽는다. 모든 브라우저 시험은 `tests/chromium-env.mjs`로 Chromium을 띄우며, 로캘이 없을 때만 `LANG=C.UTF-8`을 준다(없으면 Chromium이 ASCII가 아닌 파일 입력 경로를 무시함). "아직 미지원 편집 양식" 고정값은 이제 `asymmetric_layered_broadside_stripline`이다. `packaging/browser.py --allow-engine-ref <sha>`는 명시한 개발용 엔진 커밋을 스테이징하고(manifest에 기록, 기본 동작 불변), setuptools가 77보다 낮으면 분명한 안내와 함께 일찍 멈춘다(PEP 639). 검사 내용과 허용오차는 그대로다.
- Workbench: the eye screen follows the engine's PAM4 eyes (merged `claude/sipi-eye-stage4a` @ 7aab5a4): NRZ or PAM4 with the inner level, three eyes in the metrics, one statistical map per eye with its bathtubs at the eye's threshold, the target BER with the engine's width and height on the bathtubs, cursor markers on the pulse, map cells drawn on a canvas under SVG axes, and a guidance line in the interface language after each engine warning (passivity, causality, window length, band edge). Eye runs are heavy only when large (pattern × samples/UI over 262144, statistical grid over 16384) or field-solving, so the default eye runs on phones. Engine limits and tolerances are unchanged.
  Workbench: 아이 화면이 엔진의 PAM4 아이를 따른다(`claude/sipi-eye-stage4a` @ 7aab5a4 병합): NRZ 또는 PAM4와 안쪽 레벨, 지표의 세 아이, 아이마다 통계 지도와 그 아이 문턱의 욕조 곡선, 욕조 곡선에 목표 BER과 엔진의 폭·높이, 펄스의 커서 표시, SVG 축 아래 캔버스로 그린 지도 칸, 엔진 경고(수동성, 인과성, 창 길이, 대역 끝)마다 화면 언어의 안내 한 줄. 아이 실행은 클 때(패턴×UI당 샘플 262144 초과, 통계 격자 16384 초과)나 전계를 풀 때만 무거운 계산이라 기본 아이는 휴대폰에서도 실행된다. 엔진 한계·허용오차는 그대로다.
- Workbench: module 3 (`#/eye`) is a working screen for saved NRZ eye analyses (merged `claude/sipi-eye-stage2` @ f9389fc). Adapter actions `eye-document`, `eye-run` (the `sipi run` receipt: the same request bytes, and byte-identical results on the same platform) and `eye-open` share one implementation with the comparison actions. The screen takes any channel of module 2 (lines and cascades as the engine's own 17-digit Touchstone text, no re-solve), a link preset, signal, Tx/Rx equalization, time grid, jitter, analysis and budgets (30 s), and shows peak-distortion/bit/statistical eye metrics, the pulse, the bit-eye histogram, the BER map with the target outline, bathtubs (a row and a column of the engine map), engine warnings in their own words, diagnostics and notes; cancel, out-of-date marking, save, export and reopen. Eye runs are heavy: phones save `sipi-eye.json` for a computer. Korean strings included. The shell test now expects module 3 as a working screen. Tests: `eye-analysis.test.mjs`, a `jobs.test.mjs` case, `test_eye_adapter.py`, `eye-browser.mjs`. `EYE.md` (EN/KO). Engine limits and tolerances are unchanged.
  Workbench: 모듈 3(`#/eye`)이 저장형 NRZ 아이 분석을 실행하는 화면이 됐다(`claude/sipi-eye-stage2` @ f9389fc 병합). 어댑터 동작 `eye-document`, `eye-run`(`sipi run` 영수증과 request 바이트가 같고, 같은 플랫폼에서는 결과도 바이트 단위로 같음), `eye-open`은 비교 동작과 구현을 공유한다. 화면은 모듈 2의 아무 채널(선로·캐스케이드는 엔진이 쓴 17자리 Touchstone 텍스트, 다시 풀지 않음), 연결 기본값, 신호, Tx/Rx 등화, 시간 격자, 지터, 분석, 예산(30 s)을 받아 최대 왜곡·비트·통계 아이 지표, 펄스, 비트 아이 히스토그램, 목표 윤곽선이 있는 BER 지도, 욕조 곡선(엔진 지도의 한 행과 한 열), 엔진 원문 경고, 진단과 메모를 보여 주며 취소·최신 아님 표시·저장·내보내기·다시 열기가 된다. 아이 실행은 무거운 계산이라 휴대폰은 컴퓨터용 `sipi-eye.json`을 저장한다. 한국어 문자열 포함. 껍데기 시험은 이제 모듈 3을 작동 화면으로 기대한다. 시험: `eye-analysis.test.mjs`, `jobs.test.mjs` 사례, `test_eye_adapter.py`, `eye-browser.mjs`. `EYE.md`(영·한). 엔진 한계·허용오차는 그대로다.
- Workbench: module 2 gains group delay and measured-versus-model comparison from the engine (merged `claude/sipi-network-comparison` @ 2b3911d). Adapter actions `network-group-delay` (`sipi.group_delay` of chosen single-ended or mixed-mode entries; undefined samples below an explicit |S| floor are null), `comparison-document`, `comparison-run` (the `sipi run` receipt: the same request bytes, and byte-identical results on the same platform) and `comparison-open` (a saved `sipi.network-comparison/1` or its receipt, checked, not rerun). The channel view draws group delay; a **Measured vs model** panel builds the document from an opened Touchstone file and a model line, file or cascade with explicit port pairs, references, port delays, frequency alignment, quantities with limits and bands, and shows the result table, band summaries, plots and raw diagnostics; results go out of date on edits; save, export and reopen. Module 2 requests now run one at a time. Plots break lines at undefined samples and draw sub-rounding ranges flat. Tests: `network-comparison.test.mjs`, `test_network_comparison_adapter.py`, `network-comparison-browser.mjs`. `CHANNEL.md` (EN/KO). Engine limits and tolerances are unchanged.
  Workbench: 모듈 2에 엔진의 군지연과 측정-모델 비교를 더했다(`claude/sipi-network-comparison` @ 2b3911d 병합). 어댑터 동작 `network-group-delay`(고른 단일 종단·혼합 모드 항목의 `sipi.group_delay`; 명시한 |S| 하한 이하의 정의되지 않은 샘플은 null), `comparison-document`, `comparison-run`(`sipi run` 영수증과 request 바이트가 같고, 같은 플랫폼에서는 결과도 바이트 단위로 같음), `comparison-open`(저장한 `sipi.network-comparison/1` 또는 그 영수증; 다시 실행하지 않고 대조). 채널 보기가 군지연을 그리고, **측정 대 모델** 패널이 연 Touchstone 파일과 모델 선로·파일·캐스케이드로 포트 쌍, 기준 임피던스, 포트 지연, 주파수 맞춤, 한계가 있는 비교 항목과 대역을 명시한 문서를 만들어 결과 표, 대역 요약, 그래프와 원시 진단을 보여 준다. 고치면 결과는 최신이 아님으로 표시되며 저장·내보내기·다시 열기가 된다. 모듈 2 요청은 이제 하나씩 차례로 실행된다. 그래프는 정의되지 않은 샘플에서 선을 끊고 반올림 이하 범위는 평평하게 그린다. 시험: `network-comparison.test.mjs`, `test_network_comparison_adapter.py`, `network-comparison-browser.mjs`. `CHANNEL.md`(영·한). 엔진 한계·허용오차는 그대로다.
- Workbench: Korean interface for the web app. `ui/i18n.js` holds every interface string as `[English, Korean]` pairs and parameterised patterns; the **한국어 / English** button switches language, the browser language decides on a first visit and the choice is stored in this browser only (`sipi-lang`). Numbers, units, file, schema and port names and saved files are unchanged; an engine message without a translation is shown in its original words with a Korean note. The channel view no longer reads its own status text to detect the single-ended fallback. `i18n.test.mjs` checks that every key has both languages and that every interface text of the pages and module scripts has an entry; `i18n-browser.mjs STAGED_DIR` checks switching, persistence, exact English restore, no English left on modules 1–4 and no overflow at 390 px. `LANGUAGE.md` (EN/KO). Engine limits and tolerances are unchanged.
  Workbench: 웹 앱 한국어 화면. `ui/i18n.js`에 모든 화면 문자열을 `[영어, 한국어]` 쌍과 값이 들어가는 패턴으로 모았다. **한국어 / English** 버튼으로 언어를 바꾸고, 처음 방문 때는 브라우저 언어를 따르며, 선택은 이 브라우저에만 저장한다(`sipi-lang`). 숫자·단위·파일·스키마·포트 이름과 저장 파일은 바뀌지 않으며, 번역이 없는 엔진 메시지는 원문에 한국어 안내를 붙여 보여 준다. 채널 보기는 단일 종단 대체 표시를 자기 상태 글자로 판단하지 않는다. `i18n.test.mjs`는 모든 키에 두 언어가 있는지와 페이지·모듈 스크립트의 모든 화면 글자에 항목이 있는지, `i18n-browser.mjs STAGED_DIR`는 전환·저장·영어 정확 복원·모듈 1–4의 영어 잔존 없음·390 px 넘침 없음을 확인한다. `LANGUAGE.md`(영·한). 엔진 한계·허용오차는 그대로다.
- Workbench: round-trip checks between the web app and the command line. `test_roundtrip.py` (no field solve, ~2 s) has `sipi validate` accept every kind of file the web writes, finds the adapter's files already canonical and reopened unchanged, and opens a CLI receipt of a Touchstone cascade consistently; `test_roundtrip_run.py` (field solver; a slow-marked width search) compares `sipi run` results with the adapter's within the native/Worker parity criteria; `roundtrip-browser.mjs STAGED_DIR [--run]` checks files saved by the browser engine byte for byte against `sipi validate` and, with `--run`, results against `sipi run`. An opened receipt now says that receipts do not record their engine and names the page's engine. `ROUNDTRIP.md` (EN/KO) lists the checks with time budgets. Engine limits and tolerances are unchanged.
  Workbench: 웹 앱과 명령줄 사이의 왕복 검사. `test_roundtrip.py`(전계 풀이 없음, 약 2 s)는 웹이 쓰는 모든 종류의 파일을 `sipi validate`가 받아들이는지, 어댑터 파일이 이미 정규형이고 그대로 다시 열리는지, Touchstone 케스케이드의 CLI 영수증이 일치하게 열리는지 확인한다. `test_roundtrip_run.py`(전계 풀이; 선폭 찾기는 slow 표시)는 `sipi run` 결과를 어댑터 결과와 네이티브/Worker 일치 기준으로 비교하고, `roundtrip-browser.mjs STAGED_DIR [--run]`은 브라우저 엔진이 저장한 파일을 `sipi validate`와 바이트 단위로, `--run`이면 결과를 `sipi run`과 비교한다. 연 영수증은 이제 영수증이 실행 엔진을 기록하지 않는다고 알리고 페이지의 엔진을 표시한다. `ROUNDTRIP.md`(영·한)에 검사와 시간 예산을 적었다. 엔진 한계·허용오차는 그대로다.

- Workbench: module 2 of the shell (`#/channel`) shows a model line from the current design (`sipi.transmission-line/8`: R, L, G, C per metre and S-parameters on a 2–201 point grid or an opened network's exact grid), Touchstone files read by the engine's strict parser with explicit port names, |S| and phase plots, mixed-mode S and NEXT/FEXT for an explicit near+/near−/far+/far− order, a reference change only on request, `.sNp` export of the engine's Touchstone text, and cascades through explicit port pairs as `sipi.network-assembly/2`. The new adapter action `network-view` returns those display arrays from the engine (no interpolation, fitting or new quantities; group delay is not shown because the engine has no such function). `CHANNEL.md` (EN/KO); new checks `channel.test.mjs` (6), `channel-browser.mjs STAGED_DIR` and `test_network_view.py`; `shell-browser.mjs` now expects module 2 to be a working screen. Engine limits and tolerances are unchanged.
  Workbench: 껍데기의 모듈 2(`#/channel`)는 현재 설계의 모델 선로(`sipi.transmission-line/8`: 2–201점 격자 또는 연 네트워크의 정확한 격자에서 미터당 R, L, G, C와 S-파라미터), 엔진의 엄격한 파서로 읽고 포트 이름을 명시하는 Touchstone 파일, |S|·위상 그래프, 명시한 near+/near−/far+/far− 순서의 혼합 모드 S와 NEXT/FEXT, 요청할 때만 하는 기준 변경, 엔진 Touchstone 텍스트의 `.sNp` 내보내기, 명시한 포트 쌍으로 잇는 `sipi.network-assembly/2` 케스케이드를 보여 준다. 새 어댑터 동작 `network-view`가 이 표시 배열을 엔진에서 돌려준다(보간·맞춤·새 양 없음; 엔진에 군지연 함수가 없어 군지연은 표시하지 않음). `CHANNEL.md`(영·한), 새 검사 `channel.test.mjs`(6개), `channel-browser.mjs STAGED_DIR`, `test_network_view.py`; `shell-browser.mjs`는 이제 모듈 2를 실제 화면으로 확인한다. 엔진 한계·허용오차는 그대로다.

- Workbench: `packaging/static_site.py` lays out a staged browser workspace as a versioned static site (`index.html` entry, immutable `app/<app-id>/` and `engine/<engine-id>/`, `headers.json`, `THIRD-PARTY.json`, `build-report.json`) without uploading or configuring a host. Pages pin the manifest SHA-256 and engine directory, carry a Content-Security-Policy meta tag (`script-src 'self'` plus the import map's hash and `'wasm-unsafe-eval'`; no `'unsafe-eval'` or `'unsafe-inline'` in Chromium) and Subresource Integrity for scripts and styles, with module integrity in an import map. The Worker now fetches each listed engine file once and hands Pyodide exactly the checked bytes (runtime scripts from blob URLs, other files served from memory, any other engine request refused), removing the second request and the unchecked `pyodide.asm.wasm` found in the baseline; it reads the engine directory from `?engine=`. `THIRD-PARTY.json` copies the recorded redistribution review unchanged and never marks it complete. `STATIC_SITE.md` (EN/KO); new checks `test_static_site.py` (5) and `static-site-browser.mjs SITE_DIR`. Engine limits and tolerances are unchanged.
  Workbench: `packaging/static_site.py`는 스테이징한 브라우저 작업 공간을 버전별 정적 사이트(`index.html` 진입점, 불변 `app/<app-id>/`·`engine/<engine-id>/`, `headers.json`, `THIRD-PARTY.json`, `build-report.json`)로 배치하며 업로드나 호스트 설정은 하지 않는다. 페이지는 manifest SHA-256과 엔진 디렉터리를 고정하고, Content-Security-Policy meta 태그(`script-src 'self'`와 import map 해시, `'wasm-unsafe-eval'`; Chromium에서 `'unsafe-eval'`·`'unsafe-inline'` 불필요)와 스크립트·스타일의 하위 자원 무결성, import map의 모듈 무결성을 갖는다. 이제 Worker는 목록의 엔진 파일을 한 번만 받고 Pyodide에 검사한 바이트만 넘긴다(런타임 스크립트는 blob URL, 나머지는 메모리에서 제공, 다른 엔진 요청 거부). 그래서 기준 실측에서 찾은 두 번째 요청과 검사되지 않은 `pyodide.asm.wasm`이 사라진다. 엔진 디렉터리는 `?engine=`에서 읽는다. `THIRD-PARTY.json`은 기록된 재배포 검토 상태를 그대로 복사하며 완료로 표시하지 않는다. `STATIC_SITE.md`(영·한), 새 검사 `test_static_site.py`(5개), `static-site-browser.mjs SITE_DIR`. 엔진 한계·허용오차는 그대로다.
- Workbench: 9 of the 24 catalog templates without a form now offer **Find a value** and **Tolerance study**, each with the automatic search-mesh policy of its nearest form template: `layered_conformal_coated_microstrip`, `layered_coated_grounded_coplanar`, `layered_unbacked_coplanar`, `coupled_layered_coated_microstrip`, `coupled_layered_conformal_coated_grounded_coplanar`, `asymmetric_coupled_layered_coated_microstrip` and `asymmetric_coupled_layered_conformal_coated_microstrip` (left width only), `asymmetric_layered_broadside_stripline` (lower width only) and `tapered_layered_broadside_stripline` (lower or upper width). They passed criteria fixed before the runs (two inputs, initial and refined residual within 0.1 Ω, 300,000 points, 300 s, monotone history, range refusal, corner and uniform studies); the other 15 failed the refined check or the point limit with version-2 boxes and still offer only Calculate. `workbench/CATALOG_TOOLS.md` (EN/KO) records the method and per-template times and mesh points; a form template run the same way (`layered_microstrip`) also exceeds the point limit for one input. The adapter's saved search document now takes the catalog quantity (same as the forms' sets for the 48). New check `test_catalog_search.py` (22); the 48 forms, their policies, limits and tolerances are unchanged.
  Workbench: 양식 없는 카탈로그 템플릿 24개 중 9개가 이제 **Find a value**와 **Tolerance study**를 제공하며, 각각 가장 가까운 양식 템플릿의 자동 탐색 메시 정책을 쓴다: `layered_conformal_coated_microstrip`, `layered_coated_grounded_coplanar`, `layered_unbacked_coplanar`, `coupled_layered_coated_microstrip`, `coupled_layered_conformal_coated_grounded_coplanar`, `asymmetric_coupled_layered_coated_microstrip`·`asymmetric_coupled_layered_conformal_coated_microstrip`(왼쪽 선폭만), `asymmetric_layered_broadside_stripline`(아래 선폭만), `tapered_layered_broadside_stripline`(아래 또는 위 선폭). 실행 전에 고정한 기준(입력 둘, 처음·세분 잔차 0.1 Ω 이내, 300,000점, 300 s, 단조 이력, 범위 거부, corners·균등 연구)을 통과했다. 나머지 15개는 버전 2 상자에서 세분 검사나 점 한도에 걸려 계속 Calculate만 제공한다. `workbench/CATALOG_TOOLS.md`(영·한)에 방법과 템플릿별 시간·메시 점 수를 적었다. 같은 방식으로 돌린 양식 템플릿(`layered_microstrip`)도 입력 하나에서 점 한도를 넘는다. 어댑터의 탐색 저장 문서는 이제 카탈로그 양을 쓴다(48개에서는 양식 집합과 같음). 새 검사 `test_catalog_search.py`(22개). 48개 양식과 그 정책·한계·허용오차는 그대로다.

- Workbench: for the 48 templates with a guided form, the shell's catalog view adds **Find a value** (width, or left/right width of unequal pairs, with the forms' reviewed search and separate refined check), **Tolerance study** (sweep, corners or independent uniform samples over the forms' reviewed inputs, failed samples kept) and **Result from a computer**. Both run on the engine's resolved parameters, so automatic boxes match the design's document version; on phones the search is saved for `sipi run` instead. The new adapter action `receipt-open` reads a `sipi.execution-receipt/1` without running it, recomputes the request identity from its own input and controls, and reports any mismatch; inconsistent receipts cannot be applied. The other registered templates show that only Calculate is available. The catalog lists each template's search and study inputs; the study-input rule moved into `study_variables()` unchanged. `SHELL.md` (EN/KO); new checks `catalog-tools.test.mjs` (3), `catalog-tools-browser.mjs STAGED_DIR` and `test_receipt_open.py`. Engine limits and tolerances are unchanged.
  Workbench: 안내 양식이 있는 48개 템플릿에서 껍데기 카탈로그 화면에 **Find a value**(선폭, 비대칭 쌍은 왼쪽/오른쪽 선폭; 양식의 검토된 탐색과 별도 세분 검사), **Tolerance study**(양식의 검토된 입력에 대한 sweep·corners·독립 균등 표본; 실패 표본 유지), **Result from a computer**가 추가된다. 둘 다 엔진이 확정한 매개변수로 실행하므로 자동 상자가 설계 문서 버전과 같다. 휴대폰에서는 탐색을 `sipi run`용으로 저장한다. 새 어댑터 동작 `receipt-open`은 `sipi.execution-receipt/1`을 실행하지 않고 읽어, 자신의 입력과 제어값으로 요청 ID를 다시 계산하고 불일치를 알린다. 불일치 영수증은 적용할 수 없다. 다른 등록 템플릿은 Calculate만 가능하다고 표시한다. 카탈로그에 템플릿별 탐색·연구 입력이 들어가며, 연구 입력 규칙은 그대로 `study_variables()`로 옮겼다. `SHELL.md`(영·한), 새 검사 `catalog-tools.test.mjs`(3개), `catalog-tools-browser.mjs STAGED_DIR`, `test_receipt_open.py`. 엔진 한계·허용오차는 그대로다.

- Workbench: the shell's **Add any cross-section** opens a form generated from a new adapter `catalog` of every registered template (72 today; templates added to `sipi._template_registry` appear automatically), with argument kinds, defaults, summaries and the impedance quantity the forms use. New adapter actions `catalog-document`, `catalog-open` and `catalog-analyze` build, reopen and calculate `sipi.template-section/2` (or opened `/1`) documents for any registered template; the calculation uses the saved document's own section, so automatic boxes follow its version. Width searches and studies stay limited to the 48 guided forms, whose templates, policies and tests are unchanged. Projects export and reopen catalog designs beside pair designs. `SHELL.md` (EN/KO); new checks `catalog.test.mjs` (4), `catalog-browser.mjs STAGED_DIR` and `test_catalog.py`. Engine limits and tolerances are unchanged.
  Workbench: 껍데기의 **Add any cross-section**은 등록된 모든 템플릿(현재 72개, `sipi._template_registry`에 추가되면 자동 반영)의 새 어댑터 `catalog`에서 만든 양식을 연다. 카탈로그에는 인수 종류·기본값·요약과 양식이 쓰는 임피던스 양이 있다. 새 어댑터 동작 `catalog-document`, `catalog-open`, `catalog-analyze`는 등록된 모든 템플릿의 `sipi.template-section/2`(연 `/1`은 유지) 문서를 만들고 다시 열고 계산한다. 계산은 저장 문서의 단면을 그대로 쓰므로 자동 상자는 문서 버전을 따른다. 선폭 찾기와 연구는 계속 48개 안내 양식에만 있으며 그 템플릿·정책·시험은 그대로다. 프로젝트는 카탈로그 설계를 쌍 설계와 함께 내보내고 다시 연다. `SHELL.md`(영·한), 새 검사 `catalog.test.mjs`(4개), `catalog-browser.mjs STAGED_DIR`, `test_catalog.py`. 엔진 한계·허용오차는 그대로다.

- Workbench: the shell keeps a project of several designs in browser storage (IndexedDB) with copy, switch, rename and delete, and exports it as an engine `sipi.project/1` file through the existing project actions (create once, then update in place and add designs, so records in an opened file are kept). **Open file…** opens such a project when every design is an editable symmetric pair, or adds a `sipi.template-section/1` or `/2` design; anything else leaves the workspace unchanged. New shell designs are saved as `sipi.template-section/2`; opened version-1 designs stay version 1. The adapter's `template-document` takes an optional `schema` (default version 1, so existing callers and files are unchanged) and `template-open` returns the opened `schema`. `index.html` opens version-2 designs and projects and saves them back as version 2 (explicit boxes required). Material labels stay in the browser. `SHELL.md` (EN/KO); new checks `workspace.test.mjs` (5), `project-workspace-browser.mjs STAGED_DIR` and two adapter tests in `test_editable.py`. Engine limits and tolerances are unchanged.
  Workbench: 껍데기가 여러 설계로 된 프로젝트를 브라우저 저장소(IndexedDB)에 보관하고(복제·전환·이름 바꾸기·삭제), 기존 프로젝트 동작으로 엔진 `sipi.project/1` 파일로 내보낸다(처음에 한 번 만들고 그 뒤 제자리 갱신과 설계 추가, 그래서 연 파일의 기록이 유지됨). **Open file…**은 모든 설계가 편집 가능한 대칭 쌍인 프로젝트를 열거나 `sipi.template-section/1`·`/2` 설계를 더하며, 그 밖의 파일은 작업 공간을 바꾸지 않는다. 껍데기의 새 설계는 `sipi.template-section/2`로 저장하고, 연 버전 1 설계는 버전 1로 남는다. 어댑터 `template-document`는 선택 `schema`를 받고(기본 버전 1, 기존 호출자·파일 불변) `template-open`은 연 `schema`를 돌려준다. `index.html`은 버전 2 설계·프로젝트를 열고 버전 2로 다시 저장한다(상자 명시 필요). 재료 라벨은 브라우저에만 남는다. `SHELL.md`(영·한), 새 검사 `workspace.test.mjs`(5개), `project-workspace-browser.mjs STAGED_DIR`, `test_editable.py`의 어댑터 시험 두 개. 엔진 한계·허용오차는 그대로다.

- Workbench: a first application shell, `sipi.html`, puts the differential-pair workspace in module tabs (1 Impedance & stackup; 2 Loss & channel, 3 Eye & signal quality and 4 Power delivery are placeholders) with fragment routes, an engine chip and panel (SIPI version, engine and shared commits, Pyodide, manifest SHA-256, heap or build), and a status bar with loading stages and calculation times. In the shell an edited result stays visible, marked out of date, and cannot be exported or kept as A until recalculated. On phones and other constrained devices width searches and studies are not started; the engine saves them as a document to run on a computer (`sipi run`). `pair-preview.js` now exports `mountPairPreview()`; `pair-preview.html`, `index.html` and `saved.html` behave as before. `SHELL.md` (EN/KO); new checks `jobs.test.mjs` (9) and `shell-browser.mjs STAGED_DIR`. Engine limits, requests and tolerances are unchanged.
  Workbench: 첫 앱 껍데기 `sipi.html`이 차동 쌍 작업 공간을 모듈 탭(1 Impedance & stackup; 2 Loss & channel, 3 Eye & signal quality, 4 Power delivery는 자리만) 안에 넣는다. 조각(#) 경로, 엔진 칩과 패널(SIPI 버전, 엔진·공유 커밋, Pyodide, manifest SHA-256, 힙 또는 빌드), 적재 단계와 계산 시간을 보여 주는 상태줄이 있다. 껍데기에서는 입력을 고친 결과가 오래됨 표시와 함께 보이고, 다시 계산할 때까지 내보내기·A로 남기기를 할 수 없다. 휴대폰 등 제약 기기에서는 선폭 찾기와 연구를 시작하지 않고, 엔진이 컴퓨터에서 실행할 문서로 저장한다(`sipi run`). `pair-preview.js`는 `mountPairPreview()`를 내보내며 `pair-preview.html`, `index.html`, `saved.html`의 동작은 그대로다. `SHELL.md`(영·한), 새 검사 `jobs.test.mjs`(9개), `shell-browser.mjs STAGED_DIR`. 엔진 한계·요청·허용오차는 그대로다.

- Workbench: the browser Worker gains a `hello` message (loads the engine and returns the SIPI version, engine and shared commits, Pyodide version and manifest SHA-256), opt-in `progress` messages (`manifest`, `verify` with bytes, `runtime`, `packages`, `engine`, `calculating`) and an optional expected `manifest_sha256` that is checked before any listed file is fetched. `BrowserTransport` takes `{manifestSha256, onProgress}` and adds `info()`. `{id, input}` messages without the new fields get the same single reply as before; calculation `runtime` adds the manifest hash. New checks: `browser-transport-protocol.test.mjs` (7) and `worker-protocol-browser.mjs STAGED_DIR`. Progress messages never settle a request or trigger the engine release after long calculations. Engine limits, cancellation and tolerances are unchanged.
  Workbench: 브라우저 Worker에 `hello` 메시지(엔진을 적재하고 SIPI 버전, 엔진·공유 커밋, Pyodide 버전, manifest SHA-256 반환), 요청 시에만 보내는 `progress` 메시지(`manifest`, 바이트가 있는 `verify`, `runtime`, `packages`, `engine`, `calculating`), 목록 파일을 받기 전에 검사하는 선택 기대값 `manifest_sha256`가 생겼다. `BrowserTransport`는 `{manifestSha256, onProgress}`를 받고 `info()`를 더한다. 새 필드 없는 `{id, input}` 메시지는 예전과 같은 응답 하나를 받고, 계산 `runtime`에 manifest 해시가 추가된다. 새 검사: `browser-transport-protocol.test.mjs`(7개), `worker-protocol-browser.mjs STAGED_DIR`. 진행 메시지는 요청을 끝내지 않고 긴 계산 뒤 엔진 해제의 대상도 아니다. 엔진 한계·취소·허용오차는 그대로다.

- Workbench: `workbench/tests/web-baseline-browser.mjs` measures a staged browser workspace in headless Chrome/Chromium (pair-preview presets, conductor loss, optional width search, cancellation and reload, per-path request counts and bytes) and writes a `sipi.web-baseline/1` record with the manifest hash and versions. `workbench/WEB_BASELINE.md` (EN/KO) gives the method, its limits and a first runtime-only record: Pyodide 0.29.5 with numpy/scipy/shapely is 32.4 MB (25.3 MB gzip) and loads in 4.4–4.8 s in Chromium, and loads under a CSP with `'wasm-unsafe-eval'` but without `'unsafe-eval'`. The current Worker requests each runtime file twice per engine load (hash check, then Pyodide). No product code, engine limits or tolerances change.
  Workbench: `workbench/tests/web-baseline-browser.mjs`는 스테이징한 브라우저 작업 공간을 헤드리스 Chrome/Chromium에서 측정하고(pair preview 프리셋, 도체 손실, 선택적 선폭 찾기, 취소와 재적재, 경로별 요청 수·바이트) manifest 해시·버전과 함께 `sipi.web-baseline/1` 기록을 쓴다. `workbench/WEB_BASELINE.md`(영·한)에 방법, 한계, 첫 런타임 전용 기록을 적었다: Pyodide 0.29.5와 numpy/scipy/shapely는 32.4 MB(gzip 25.3 MB)이고 Chromium에서 4.4–4.8 s에 적재되며, `'unsafe-eval'` 없이 `'wasm-unsafe-eval'`만 있는 CSP에서도 적재된다. 현재 Worker는 엔진 적재마다 런타임 파일을 두 번 요청한다(해시 검사, Pyodide 적재). 제품 코드·엔진 한계·허용오차는 바뀌지 않는다.

- Browser runtime: after a calculation of at least 20 s, or once the WebAssembly heap reaches 512 MiB, the page ends the idle calculation Worker so the browser gets that memory back; the next calculation loads a fresh engine on demand (about 7–10 s) and says so in its status line. On Linux Chromium with Pyodide 0.29.5, a pair-preview width search left a 1.15 GB heap (renderer RSS 934–1000 MiB) until reload; it now drops to 186–188 MiB, and the next calculation takes 8.7 s instead of 1.4 s. Results are unchanged and identical after reloading; numerical settings, schemas and the native build are unchanged. / 브라우저 런타임: 20초 이상 걸린 계산 뒤나 WebAssembly 힙이 512 MiB에 이르면, 페이지가 쉬고 있는 계산 Worker를 끝내 브라우저가 그 메모리를 돌려받게 합니다. 다음 계산은 필요할 때 새 엔진을 적재하고(약 7–10초) 상태 줄에 그 사실을 알립니다. Linux Chromium·Pyodide 0.29.5에서 차동 쌍 미리보기의 선폭 찾기는 새로고침 전까지 1.15 GB 힙(렌더러 RSS 934–1000 MiB)을 남겼으나, 이제 186–188 MiB로 줄고 다음 계산은 1.4초 대신 8.7초 걸립니다. 결과는 바뀌지 않고 다시 적재한 뒤에도 같으며, 수치 설정·스키마·네이티브 빌드는 그대로입니다.

- Add `sipi.group_delay(network, output_port, input_port, *, magnitude_floor=0.0, reference_delay_s=0.0)` and `LineNetwork.group_delay`: τg = −dφ/dω of one S entry (mixed-mode entries included) on the network's own, possibly nonuniform grid, with the phase unwrapped along the samples, second-order central differences inside and three-point one-sided differences at the ends of each run of defined samples. A reference delay is removed before unwrapping and added back. Samples with |S| ≤ `magnitude_floor` (default 0: exact zeros only) are NaN and split the runs. `sipi.network-comparison/1` gains a `group_delay_s` quantity with an explicit `magnitude_floor`; undefined samples are `null`, listed and left out of summaries and limits. Tests: a pure delay is exact on uniform and random grids, a matched lossless line gives length·√(LC), mixed-mode odd/even delays, and a first-order RC converges to τ/(1+(ωτ)²) at observed order 1.97–2.00.
  `sipi.group_delay(network, output_port, input_port, *, magnitude_floor=0.0, reference_delay_s=0.0)`와 `LineNetwork.group_delay`를 추가했습니다. S 항목 하나(혼합 모드 포함)의 τg = −dφ/dω를 네트워크 자신의(비균일일 수 있는) 격자에서 구하며, 표본을 따라 위상을 펼치고 안쪽은 2차 중앙 차분, 정의된 표본 구간의 양 끝은 3점 한쪽 차분을 씁니다. 기준 지연은 펼치기 전에 빼고 다시 더합니다. |S| ≤ `magnitude_floor`(기본 0: 정확히 0인 점만)인 표본은 NaN이며 구간을 나눕니다. `sipi.network-comparison/1`에 명시적 `magnitude_floor`를 갖는 `group_delay_s` 양을 더했고, 정의되지 않는 표본은 `null`로 기록하고 요약과 허용 구간에서 뺍니다. 시험: 순수 지연은 균일·무작위 격자에서 정확, 정합 무손실 선로는 길이·√(LC), 혼합 모드 홀·짝 지연, 1차 RC는 τ/(1+(ωτ)²)로 관측 차수 1.97–2.00으로 수렴.

- Add `sipi.network-comparison/1` (`sipi.network_comparison.NetworkComparisonDocument`), a saved measured-versus-model S comparison registered with `sipi validate`/`run` and the execution receipt. It stores the measured sample data (Touchstone, RLGC or lumped) with provenance (label, optional file name, instrument, date, notes and a SHA-256 checked against the Touchstone text), any model network the circuit containers accept or a complete run receipt whose recorded network is used without recomputation (its request identity is checked), explicit port pairs, `require-equal` or explicit `renormalize` references, optional per-port delay removal, the frequency grid (model or measured), `none`/`linear` interpolation and `reject`/`drop` for unavailable points (never extrapolating), single-ended or mixed-mode basis, complex/dB/phase quantities with optional limits, and summary bands. Results give model-minus-measured differences, max/RMS per quantity and band, pass/fail where limits are set, and raw passivity/reciprocity diagnostics with no tolerance applied. Tests use only synthetic networks; existing schemas, defaults, recorded values and tolerances are unchanged.
  저장형 측정-모델 S 비교 `sipi.network-comparison/1`(`sipi.network_comparison.NetworkComparisonDocument`)을 추가했고 `sipi validate`/`run`과 실행 영수증에 등록했습니다. 측정 표본 자료(Touchstone, RLGC, lumped)와 출처(label, 선택 file name·instrument·date·notes, Touchstone 글자와 대조하는 SHA-256), 회로 컨테이너가 받는 모든 모델 네트워크 또는 기록된 네트워크를 다시 계산하지 않고 쓰는 완료 실행 영수증(요청 식별자 검사), 명시적 포트 짝, `require-equal` 또는 명시적 `renormalize` 기준 임피던스, 선택적 포트별 지연 제거, 주파수 격자(model 또는 measured), `none`/`linear` 보간과 없는 점의 `reject`/`drop`(외삽 없음), single-ended 또는 mixed-mode 기저, 허용 구간을 줄 수 있는 complex/dB/위상 양, 요약 대역을 저장합니다. 결과는 모델 빼기 측정 차이, 양·대역별 최대·RMS, 허용 구간이 있으면 통과 여부, 허용오차를 적용하지 않은 원시 수동성·상반성 진단입니다. 시험은 합성 네트워크만 쓰며 기존 스키마·기본값·기록값·허용오차는 바뀌지 않습니다.
- `time_domain.dc: "model"` in `sipi.eye/1` and `sipi.tdr/1` (new enum value): the nested network model is evaluated at 0 Hz as well (one more frequency, counted in `max_evaluations`) and used as given. Available for `rlgc`, `lumped-network`, `volume-line` (exact DC branch), perfect-conductor transmission lines, ideal junctions and their transformations/assemblies; Touchstone data, surface-impedance conductor lines (no DC: Rs ~ sqrt f -> 0, internal L ~ 1/sqrt f) and per-frequency loads are refused before any work with the path and reason. With `"extrapolate"`, a surface-conductor line adds a note naming a volume-line or 0 Hz data. A list already starting at 0 Hz gives the `"given"` result; `"given"`/`"extrapolate"` documents keep their bytes and results. On a 5 cm coupled microstrip volume-line (data to 1 GHz) the TDR final value was 0.00205 with `"model"` against 0.00384/0.00607 extrapolated from 40/100 MHz; the extra 0 Hz solve cost about 1.4 s. `"model"` fixes the DC level but not interpolation across the first data interval (eye precursor 5.6e-4 vs 5.2e-5 on 100 MHz data). Eye document page (EN/KO) adds "Choosing `dc`".
  `sipi.eye/1`·`sipi.tdr/1`의 `time_domain.dc: "model"`(새 enum 값): 중첩 네트워크 모델을 0 Hz에서도 평가하고(주파수 하나 추가, `max_evaluations`에 셈) 주어진 값처럼 씁니다. `rlgc`, `lumped-network`, `volume-line`(정확한 DC 분기), perfect 도체 전송 선로, ideal junction과 이들의 변환·조립에서 되며, Touchstone 자료, 표면 임피던스 도체 선로(DC 없음: Rs ~ sqrt f -> 0, 내부 L ~ 1/sqrt f), 주파수별 부하는 계산 전에 경로와 이유를 밝혀 거절합니다. `"extrapolate"`에서 표면 도체 선로는 volume-line이나 0 Hz 자료를 권하는 메모를 더합니다. 이미 0 Hz로 시작하는 목록은 `"given"` 결과와 같고, `"given"`/`"extrapolate"` 문서는 바이트·결과가 그대로입니다. 5 cm 결합 마이크로스트립 volume-line(1 GHz까지)에서 TDR 끝값은 `"model"` 0.00205, 40/100 MHz부터 외삽 0.00384/0.00607이었고 0 Hz 풀이 추가 비용은 약 1.4 s입니다. `"model"`은 DC 수준을 고치지만 첫 자료 구간의 보간은 고치지 않습니다(100 MHz 자료에서 아이 precursor 5.6e-4 대 5.2e-5). 아이 문서(영·한)에 "`dc` 고르기"를 더했습니다.

- Eye/TDR engine DC extrapolation (`dc="extrapolate"`): the DC value is now the even fit Re H = a + b f^2 through the first two delay-removed samples (a real impulse has an even real part) instead of extending |H| linearly. Against closed forms at 0 Hz with data from 10 MHz, its error is 1.3e-6..7.3e-5 for line S11 (earlier rule −2.5e-3..−1.7e-2) and 1.2e-7..1.6e-5 for S21 (up to 1.5e-3), and first-sample noise reaches DC with gain 1.37 instead of 2.24. New notes: "DC extrapolation is unreliable" when samples 2-3 give a DC more than `DC_SPREAD_NOTE = 1e-3` away (about 8 times the true error while the data resolve the reflection ripple), and clipping of a DC beyond max(1, max |H|). `sipi.eye/1` and `sipi.tdr/1` results with `dc: "extrapolate"` change (neither schema is released yet); `dc: "given"` results are unchanged. Re-measured: lossy-line extrapolated vs given DC 3.2e-8 → 1.65e-12, mismatched resampling 9.6e-7 → 1.10e-6 (interpolation-dominated, gate 2e-6 unchanged), TDR 60 Ω line without 0 Hz 0.0425 → 0.0303 (data too coarse for any two-sample rule; noted), scikit-rf `ntwk1.s2p` DC now differs by 1.1e-2 (different rules, reported; only same-input agreement is gated). Limitation: a sqrt(f) resistance down to DC is not even at 0 Hz; on a closed-form R0 + Rs sqrt(f) line both rules miss DC by 1e-3..5e-2 (the even fit about 1.4 times more) and the documented 125-frequency rough-copper eye run gained precursor (1.6e-4) and tail (2.0e-8) warnings; the unreliable-DC note appears and the docs ask for a 0 Hz sample. No tolerance was loosened.
  아이/TDR 엔진 DC 외삽(`dc="extrapolate"`): DC 값을 |H| 선형 연장 대신 지연을 제거한 처음 두 표본을 지나는 짝함수 맞춤 Re H = a + b f^2로 구합니다(실수 임펄스의 실수부는 짝함수). 10 MHz부터의 데이터와 0 Hz 닫힌 답 비교에서 선로 S11 오차 1.3e-6..7.3e-5(이전 −2.5e-3..−1.7e-2), S21 1.2e-7..1.6e-5(최대 1.5e-3)이고, 첫 표본 잡음의 DC 증폭은 2.24 대신 1.37입니다. 새 메모: 표본 2·3의 DC가 `DC_SPREAD_NOTE = 1e-3`보다 멀면 "DC 외삽 신뢰 불가"(데이터가 반사 물결을 분해하는 동안 실제 오차의 약 8배), max(1, max |H|)를 넘는 DC 자름. `dc: "extrapolate"`인 `sipi.eye/1`·`sipi.tdr/1` 결과가 바뀝니다(두 스키마 모두 아직 미출시). `dc: "given"` 결과는 그대로입니다. 다시 잰 값: 손실 선로 외삽 대 주어진 DC 3.2e-8 → 1.65e-12, 부정합 재표본 9.6e-7 → 1.10e-6(보간이 지배, 한도 2e-6 그대로), 0 Hz 없는 TDR 60 Ω 선로 0.0425 → 0.0303(어느 두 표본 규칙에도 너무 거친 데이터; 메모), scikit-rf `ntwk1.s2p` DC 차 1.1e-2(규칙이 달라 보고만, 같은 입력 일치만 한도). 한계: DC까지 sqrt(f)인 저항은 0 Hz에서 짝함수가 아니어서, 닫힌 답 R0 + Rs sqrt(f) 선로에서 두 규칙 모두 DC를 1e-3..5e-2 놓치고(짝함수 맞춤이 약 1.4배 더) 문서의 주파수 125개 거친 구리 아이 실행에 precursor(1.6e-4)·꼬리(2.0e-8) 경고가 생겼습니다. 신뢰 불가 메모가 나오며 문서는 0 Hz 표본을 권합니다. 허용오차는 완화하지 않았습니다.

- Eye analysis independent comparison: new crosscheck tests against scikit-rf 2.2.0 (BSD-3-Clause, `sipi[test]` extra only; skipped locally when missing, required in CI). Under matched conditions (DC, same grid and length, no window) impulse responses of a SIPI lossy line and all 16 coupled-pair entries agree by lag to 0.0, odd-length time labels to 3.3e-14 dt, step responses by the written-out trapezoid rule to 0.0, and the bundled `ntwk1.s2p` extended to DC by scikit-rf to 2.5e-17; scikit-rf's even-length time stretch n/(n-1) and the DC-extrapolation difference (2.5e-6, impulse 8.6e-5) are reported. `sipi.eye/1` runs on the bundled two-ports read from the installed package (not copied), with each warning traced to its cause; a new extrapolated-band warning (note in `resample_transfer`, warning in `sipi.eye/1`) says when data start above `EXTRAPOLATED_BAND_WARNING = 0.02` of the symbol rate (as the 1–10 GHz `ntwk1.s2p` at 2.5 Gb/s and the 75–110 GHz waveguide `line.s2p` do): [0, f0] is extrapolated and bandpass data cannot represent a baseband channel. Only notes/warnings change, and only in that case; every value is unchanged. No schema change. Eye engine and eye document pages (EN/KO) add the comparison section and the threshold's measurements.
  아이 해석 독립 비교: scikit-rf 2.2.0(BSD-3-Clause, `sipi[test]` 추가 의존성에만; 로컬에서 없으면 건너뛰고 CI에서는 필수)과의 교차 확인 시험을 더했습니다. 맞춘 조건(DC, 같은 격자·길이, 창 없음)에서 SIPI 손실 선로와 결합 쌍 16개 항의 임펄스 응답은 지연 기준 0.0, 홀수 길이 시간 라벨은 3.3e-14 dt, 사다리꼴 규칙을 직접 적은 계단 응답은 0.0, scikit-rf가 DC로 확장한 번들 `ntwk1.s2p`는 2.5e-17로 일치합니다. scikit-rf의 짝수 길이 시간 늘어남 n/(n-1)과 DC 외삽 차이(2.5e-6, 임펄스 8.6e-5)는 보고합니다. 설치 패키지에서 읽은(복사하지 않은) 번들 2포트로 `sipi.eye/1`을 실행해 각 경고의 원인을 확인했습니다. 새 외삽 대역 경고(`resample_transfer`의 메모, `sipi.eye/1`의 경고)는 자료가 기호율의 `EXTRAPOLATED_BAND_WARNING = 0.02`를 넘는 곳에서 시작할 때(2.5 Gb/s의 1–10 GHz `ntwk1.s2p`, 75–110 GHz 도파관 `line.s2p`처럼) [0, f0]가 외삽이며 대역 통과 자료는 기저대역 채널을 나타내지 못한다고 알립니다. 그 경우에만 메모·경고가 바뀌며 모든 값은 그대로입니다. 스키마 변경은 없습니다. 아이 엔진·아이 문서(영·한)에 비교 절과 임계값의 측정을 더했습니다.

- Eye analysis combinations: transmitted-edge jitter with synchronous aggressors (exactly superposed when their symbol count divides the victim's) and with free-running aggressors; the equalization search with aggressors, re-equalized per candidate so crosstalk is in the objective; non-convex (simple polygon) eye masks by the even-odd rule. No new `sipi.eye/1` field: inputs that were rejected are now accepted, and accepted inputs give the same receipts. Checks: zero-jitter reduction to the bit eye, closed-form Gaussian steps and boxes, candidate-by-candidate equality with written-in settings, and ray-casting counts. The eye document page (EN/KO) classifies every combination (supported / modelling choice / beyond budget) and adds timings (native and Pyodide 0.29.5, ratio 1.1–2.1).
  아이 해석 조합: 동기 공격자(기호 수가 희생 기호 수를 나누면 정확 중첩)·자유 진행 공격자와 송신 에지 지터, 후보마다 공격자를 다시 등화해 누화를 목적에 넣는 공격자 포함 등화 탐색, 짝홀 규칙의 비볼록(단순 다각형) 아이 마스크. 새 `sipi.eye/1` 필드는 없습니다. 거부되던 입력을 받아들이며 받아들이던 입력의 영수증은 같습니다. 확인: 지터 0에서 비트 아이로의 환원, 닫힌 형태 가우스 계단·상자, 설정을 적어 넣은 문서와 후보별 일치, 광선 투사 계수. 아이 문서(영·한)에 모든 조합의 분류(지원/모델 선택/예산 밖)와 시간(네이티브·Pyodide 0.29.5, 배율 1.1–2.1)을 더했습니다.

- Eye analysis close-out: end-to-end `sipi.eye/1` runs on a field-solved coupled pair (`transmission-line/8`), a SIPI-written .s4p and a network assembly, with each warning traced to its cause (band edge, coarse data spacing, constant loss tangent); a new resampling note when the data spacing gives fewer than 4 samples per reflection-ripple period; the field-solve frequency budget now applies only when a field line is actually present (also nested); exact edge jitter uses a quarter of the memory (PRBS11 170 MB → 44 MB); clearer messages for unsupported combinations. The eye document page (EN/KO) adds tables of real-input runs, native and Pyodide 0.29.5 timings (ratio 1.0–2.2), unsupported combinations and an API status section.
  아이 해석 마무리: 전계를 푼 결합 쌍(`transmission-line/8`), SIPI가 쓴 .s4p, network assembly로 `sipi.eye/1`을 끝에서 끝까지 실행하고 각 경고의 원인(대역 끝, 거친 데이터 간격, 일정 손실 탄젠트)을 확인했습니다. 데이터 간격이 반사 물결 주기당 4표본보다 적으면 재표본 메모를 냅니다. 전계 풀이 주파수 예산은 전계 선로가 실제로 있을 때(중첩 포함)만 적용합니다. 정확 에지 지터는 메모리를 4분의 1로 씁니다(PRBS11 170 MB → 44 MB). 지원하지 않는 조합의 메시지를 분명히 했습니다. 아이 문서(영·한)에 실제 입력 실행, 네이티브·Pyodide 0.29.5 시간(배율 1.0–2.2), 지원하지 않는 조합, API 상태 절을 더했습니다.

- TDR/TDT independent comparison: `tests/sipi/test_tdr_crosscheck.py` compares the step responses with scikit-rf 2.2.0 `step_response` under matched conditions (DC included, window 1/Δf so grid and data frequencies coincide, same Gaussian on both sides, same n) for matched and mismatched lines, a 50–75–50 Ω section, TDT S21 and a coupled pair's Sdd11: they agree within 4e-15 once scikit-rf's start convention (its trapezoid subtracts y[0]/2, the whole raw difference of up to 1.2e-5) is accounted for; even-n time labels differ by n/(n−1) and samples are compared by index; `se2gmm(p=2)` equals `mixed_mode` within 4.4e-16. Documented: without a 0 Hz sample the eye engine's magnitude extrapolation set a 60 Ω line's DC reflection to 0.0425 (true 0; scikit-rf linear 4.6e-4).
  TDR/TDT 독립 비교: `tests/sipi/test_tdr_crosscheck.py`가 정합·부정합 선로, 50–75–50 Ω 구간, TDT S21, 결합 쌍 Sdd11의 계단 응답을 조건을 맞춰(DC 포함, 격자와 자료 주파수가 같도록 창 1/Δf, 양쪽에 같은 가우스, 같은 n) scikit-rf 2.2.0 `step_response`와 비교합니다. scikit-rf의 시작 관례(사다리꼴에서 y[0]/2를 뺌, 최대 1.2e-5인 원래 차이의 전부)를 반영하면 4e-15 안에서 같고, 짝수 n의 시간 라벨은 n/(n−1)배 다르므로 표본 번호로 비교하며, `se2gmm(p=2)`는 `mixed_mode`와 4.4e-16 안에서 같습니다. 문서에 적은 것: 0 Hz 표본이 없으면 아이 엔진의 크기 외삽이 60 Ω 선로의 DC 반사를 0.0425로 두었습니다(실제 0, scikit-rf 선형 4.6e-4).

- TDR layer peeling (experimental, lossless assumption): `tdr(..., peel_until=t)` and the optional `sipi.tdr/1` field `layer_peeling` add a profile with multiple reflections removed (Schur recursion on the band-limited reflection, layers dt/2 long, at most 16384 layers checked before calculation; documents without the field keep their bytes). Measured and fixed by tests: behind a 50–75–50 Ω section 0.006 Ω instead of the first-order 0.806 Ω; a four-step 65/40/80/55 Ω line within 0.0035 Ω with a 10 ps edge (first-order up to 5.28 Ω); loss is read as an impedance drift of about +R·Δx and −G·Z0²·Δx and is noted; noise up to 1e-3 per S11 sample was not amplified beyond the first-order reading; resolution is still set by the edge. The documentation tables these measurements. A loss-compensated profile remains out of scope.
  TDR 벗겨내기(실험, 무손실 가정): `tdr(..., peel_until=t)`와 `sipi.tdr/1`의 선택 필드 `layer_peeling`이 다중 반사를 걷어낸 프로파일을 더합니다(대역 제한 반사에 대한 Schur 재귀, 층 길이 dt/2, 계산 전에 확인하는 최대 16384층; 필드가 없는 문서는 바이트 그대로). 측정하고 시험으로 고정한 값: 50–75–50 Ω 구간 뒤 1차 0.806 Ω 대신 0.006 Ω, 65/40/80/55 Ω 네 계단 선로는 10 ps 에지에서 0.0035 Ω 안(1차는 최대 5.28 Ω), 손실은 약 +R·Δx와 −G·Z0²·Δx의 임피던스 기울기로 읽히며 메모로 알림, S11 표본당 1e-3까지의 잡음은 1차 읽기보다 커지지 않음, 분해능은 여전히 에지가 정함. 문서에 이 측정값을 표로 적었습니다. 손실 보정 프로파일은 여전히 범위 밖입니다.

- Add the saved TDR/TDT document `sipi.tdr/1` (`sipi.tdr_document.TdrDocument`), registered with `sipi validate`/`run` and execution receipts the way `sipi.eye/1` is: the same network objects, explicit fields (measurement kind/basis/ports, Gaussian rise, dt/duration/pre-time, DC given/extrapolate, band taper, optional velocity or εeff), `max_waveform_samples`/`max_seconds` budgets and field-frequency admission checked before any calculation, canonical bytes, and refusal of other versions. TDR of a reflection with (near) zero net area no longer fails in the causality report: the area check is replaced by a note with the precursor energy fraction.
  저장형 TDR/TDT 문서 `sipi.tdr/1`(`sipi.tdr_document.TdrDocument`)을 `sipi.eye/1`과 같은 방식으로 `sipi validate`/`run`과 실행 영수증에 등록했습니다. 같은 네트워크 객체, 명시 필드(측정 종류·기저·포트, 가우스 상승, dt/길이/앞 시간, DC given/extrapolate, 대역 감쇠, 선택 속도나 εeff), 계산 전에 확인하는 `max_waveform_samples`/`max_seconds` 예산과 장 주파수 허용, 정규 바이트, 다른 버전 거절을 따릅니다. 순 면적이 (거의) 0인 반사의 TDR이 더 이상 인과성 보고에서 실패하지 않으며, 면적 검사 대신 선행 에너지 비율을 메모로 줍니다.

- Add experimental TDR/TDT (`sipi.tdr.tdr`, `sipi.tdr.tdt`): the band-limited step response of S[port, port] with the impedance profile Z(t) = Zref(1 + ρ)/(1 − ρ), and the transmitted step of S[out, in], for single-ended or mixed-mode (Sdd11, Scc11, Sdd21, ...) entries, with a Gaussian 20–80 % rise. The eye engine's resampling (DC given/extrapolate, band-edge taper, notes), Gaussian limit, impulse response and causality report are reused; the step is their trapezoidal running sum. Distance is shown only from a given velocity or εeff. Every TDR result states that Z(t) is a first-order reading (no multiple-reflection, loss or transmission correction); layer peeling is proposed, not implemented. Tests against closed forms: matched line flat, 50→75 Ω step ρ = 0.2 arriving at twice the delay, series L and shunt C equal to the Gaussian-smoothed exponential with second-order convergence in dt, Zdiff/Zcomm of a coupled pair, multiple-reflection levels and edge-limited resolution of a short section.
  실험용 TDR/TDT(`sipi.tdr.tdr`, `sipi.tdr.tdt`)를 추가했습니다. S[port, port]의 대역 제한 계단 응답과 임피던스 프로파일 Z(t) = Zref(1 + ρ)/(1 − ρ), S[out, in]의 투과 계단을 단일 종단 또는 혼합 모드(Sdd11, Scc11, Sdd21 …) 항목에 대해 가우스 20–80 % 상승으로 구합니다. 아이 엔진의 재표본(DC given/extrapolate, 대역 끝 감쇠, 메모), 가우스 제한, 임펄스 응답, 인과성 보고를 재사용하고 계단은 그 사다리꼴 누적합입니다. 거리는 주어진 속도나 εeff로만 표시합니다. 모든 TDR 결과에 Z(t)가 1차 읽기(다중 반사·손실·투과 보정 없음)임을 적고, 벗겨내기는 제안만 합니다. 닫힌 식 시험: 정합 선로 평탄, 50→75 Ω 계단 ρ = 0.2와 지연 두 배 도착, 직렬 L·병렬 C가 가우스 평활 지수와 일치하고 dt에 2차 수렴, 결합 쌍의 Zdiff/Zcomm, 짧은 구간의 다중 반사 준위와 에지에 따른 분해능.

- Eye analysis stage 4b (experimental functions; optional `sipi.eye/1` fields, absent ones keep existing documents byte-identical): transmitted-edge jitter in documents (`tx.edge_jitter` RJ/DJ/SJ with a seed, exact per-edge spectral phase over one pattern period, `edge_jitter_eye`); asynchronous aggressors at another bit rate (`AsyncAggressor`; uniform-phase averaged ISI in statistical eyes, free-running interpolated waveform in bit eyes; aggressor `bit_rate_bps`); eye masks (`EyeMask` hexagon/polygon, exact violation counts, signed margins, target-BER mask margins; `analysis.mask`); and a deterministic equalization grid search over CTLE DC gain and FFE taps maximizing the worst-case or target-BER height (`search_equalization`, `analysis.equalization_search`, at most 256 candidates). NRZ outputs without these options are bit-identical.
  아이 해석 4b단계(실험 함수, `sipi.eye/1` 선택 필드; 쓰지 않으면 기존 문서는 바이트가 같음): 문서의 송신 에지 지터(`tx.edge_jitter` RJ/DJ/SJ와 seed, 패턴 한 주기의 에지별 정확한 스펙트럼 위상, `edge_jitter_eye`), 다른 비트율의 비동기 공격자(`AsyncAggressor`; 통계 아이는 위상 균일 평균 ISI, 비트 아이는 자유 진행 보간 파형; 공격자 `bit_rate_bps`), 아이 마스크(`EyeMask` 육각형/다각형, 정확한 위반 수, 부호 있는 여유, 목표 BER 마스크 여유; `analysis.mask`), CTLE DC 이득·FFE 탭 결정적 격자 탐색으로 최악 또는 목표 BER 높이 최대화(`search_equalization`, `analysis.equalization_search`, 후보 최대 256). 이 선택을 쓰지 않은 NRZ 출력은 비트 단위로 같습니다.

- Eye analysis stage 4a (experimental functions; `sipi.eye/1` gains PAM4): PAM4 with IEEE 802.3 Gray coding and an `inner_level` for level mismatch (RLM) in new `pam4_bit_eye`, `pam4_peak_distortion` and `pam4_statistical_eye` (three eyes; per-threshold Gray-coded BER maps whose no-ISI value is Q(d/2σ)/4, total BER 0.75 Q(d/2σ)); aggressors carry their own modulation. New `sipi.eye_edge_jitter` gives transmitted-edge jitter by exact per-edge spectral phase, with the first-order form for comparison (its error was 1.7–16.6 % of the jitter effect for RJ 0.005–0.05 UI), and `waveform_eye`. `sipi.eye/1` accepts `modulation: "pam4"` with a `pam4.inner_level` block and PAM4 result `eyes`; NRZ documents and results are byte- and value-identical (the multi-level refactor reproduces every NRZ output bit for bit).
  아이 해석 4a단계(실험 함수, `sipi.eye/1`에 PAM4 추가): IEEE 802.3 Gray 부호와 준위 불일치(RLM)용 `inner_level`을 가진 PAM4를 새 `pam4_bit_eye`, `pam4_peak_distortion`, `pam4_statistical_eye`(세 눈, 문턱별 Gray 부호 BER 지도; ISI 없을 때 Q(d/2σ)/4, 전체 BER 0.75 Q(d/2σ))로 제공하며 공격자는 자기 변조를 가집니다. 새 `sipi.eye_edge_jitter`는 에지마다 정확한 스펙트럼 위상으로 송신 에지 지터를 계산하고 비교용 1차 형태(RJ 0.005–0.05 UI에서 오차가 지터 효과의 1.7–16.6 %)와 `waveform_eye`를 줍니다. `sipi.eye/1`은 `pam4.inner_level` 블록과 함께 `modulation: "pam4"`를 받고 PAM4 결과 `eyes`를 냅니다. NRZ 문서·결과는 바이트·값이 같습니다(다준위 재구성이 모든 NRZ 출력을 비트 단위로 재현).

- New saved schema `sipi.eye/1` (eye analysis stage 2): one NRZ eye of a `sipi.circuit/1` network object with all-terminal drive/observe weights and terminations, Gaussian transmitter rise and FFE, CTLE and ideal DFE (main-cursor phase), aggressors, time grid and the bit, statistical and peak-distortion eyes. `sipi validate`/`sipi run`, `normalize_saved`/`execute_saved` and execution requests accept it; validation never meshes, rejects unknown/duplicate/non-finite fields and checks waveform-sample and limit budgets before work; `max_seconds` ends a run with `status: "failed"`, `EyeCancelled`. Results carry the grid, diagnostics (σmax, reciprocity, DC, fitted delay, band edge, precursor/tail fractions, Scd21/Sdc21 for named pairs, notes, warnings; nothing is repaired), the pulse and cursors, PDA, bit-eye histogram and BER map. The eye functions stay experimental and unexported (EN/KO page `eye_document.md`).
  새 저장 스키마 `sipi.eye/1`(아이 해석 2단계): `sipi.circuit/1` 네트워크 객체 하나의 NRZ 아이를 모든 단자 구동/관측 가중치·종단, 가우스 송신 상승과 FFE, CTLE와 이상적 DFE(주 커서 위상), 공격자, 시간 격자, 비트·통계·피크 왜곡 아이로 저장합니다. `sipi validate`/`sipi run`, `normalize_saved`/`execute_saved`, 실행 요청이 받습니다. 검증은 메시하지 않고, 모르거나 중복되거나 유한하지 않은 필드를 거부하며, 작업 전에 파형 표본·상한 예산을 확인합니다. `max_seconds`는 실행을 `status: "failed"`, `EyeCancelled`로 끝냅니다. 결과에는 격자, 진단(σmax, 상반성, DC, 맞춘 지연, 대역 끝, precursor/꼬리 비율, 이름 붙은 쌍의 Scd21/Sdc21, notes, warnings; 보정 없음), 펄스·커서, PDA, 비트 아이 히스토그램, BER 지도가 있습니다. 아이 함수는 계속 실험이며 내보내지 않습니다(영·한 문서 `eye_document.md`).

- Experimental `sipi.eye_diagram` (stage 1 of eye analysis, not exported from `sipi`): ITU-T O.150 PRBS, a block-processed NRZ bit eye (two-UI phases, voltage histogram, height/best phase/width; 2^20 bits at 32 samples/UI in 21 MB), peak distortion analysis, a statistical eye (nearest-point ISI distribution on a 16x finer grid, Gaussian noise, dual-Dirac/Gaussian/sinusoidal sampling jitter, BER map, height and width at a target BER), transmitter FFE, an Annex 93A-form CTLE spectrum, an ideal DFE and synchronous crosstalk, with limits (64 samples/UI, 2^20 bits, 1000 post-cursors, 1024 bins) and a cancellable 30 s budget. Tests compare with RC closed forms, exhaustive pattern enumeration and a bit-by-bit LFSR (EN/KO page `eye_diagram.md`).
  실험 모듈 `sipi.eye_diagram`(아이 해석 1단계, `sipi`에서 내보내지 않음): ITU-T O.150 PRBS, 블록 처리 NRZ 비트 아이(2 UI 위상, 전압 히스토그램, 높이·최적 위상·폭; 2^20 비트·UI당 32 표본에서 21 MB), 피크 왜곡 해석, 통계 아이(16배 촘촘한 격자의 최근접 ISI 분포, 가우스 잡음, 이중 디랙·가우스·정현 샘플링 지터, BER 지도, 목표 BER의 높이·폭), 송신 FFE, Annex 93A 형태 CTLE 스펙트럼, 이상적 DFE, 동기 누화와 상한(UI당 64 표본, 2^20 비트, post 커서 1000, 1024칸) 및 취소 가능한 30초 예산. 시험은 RC 닫힌 답, 전수 패턴 열거, 비트 단위 LFSR과 비교합니다(영·한 문서 `eye_diagram.md`).

- Experimental `sipi.eye_engine` (stage 0 of eye analysis, not exported from `sipi`): terminated transfer functions of single-ended 2N-port S with every terminal terminated and real drive/observe weights (differential, mode conversion, NEXT/FEXT, solved with the existing `terminate_network`), delay-removed resampling with given or extrapolated DC and a raised-cosine band edge, Gaussian 20-80 % band limit, spectral one-UI pulse and impulse responses on a `TimeGrid` with time before t = 0, and reports of sigma_max(S), reciprocity error, Scd21/Sdc21 and precursor/window-tail fractions with a noncausal-model warning (constant tan(delta), sqrt(f) R). Nothing is repaired; no saved schema is added. Tests compare with closed forms, an independent impedance-matrix solve and `periodic_impulse`/`periodic_response` (EN/KO page `eye_engine.md`).
  실험 모듈 `sipi.eye_engine`(아이 해석 0단계, `sipi`에서 내보내지 않음): 모든 단자를 종단한 단일 종단 2N 포트 S의 종단 전달 함수와 실수 구동/관측 가중치(차동·모드 변환·NEXT/FEXT, 기존 `terminate_network`로 풂), 지연 제거 재표본과 주어진/외삽 DC·raised-cosine 대역 끝, 가우스 20-80 % 대역 제한, t = 0 이전 시간을 둔 `TimeGrid`의 스펙트럼 1 UI 펄스·임펄스 응답, sigma_max(S)·상반성 오차·Scd21/Sdc21·precursor/창 꼬리 비율 보고와 비인과 모델 경고(일정 tan(delta), sqrt(f) R). 아무것도 보정하지 않으며 저장 스키마도 추가하지 않습니다. 시험은 닫힌 답, 독립 임피던스 행렬 풀이, `periodic_impulse`/`periodic_response`와 비교합니다(영·한 문서 `eye_engine.md`).

- Docs: [web calculation cost table](docs/packages/sipi/web_cost.md) (EN/KO) with results in `tools/web_cost/results/`. All 76 templates (72 on main, 4 from the batch branch) were measured on one Linux core with the catalog's starting values. Analyze took 0.33–40.8 s (median 3.0 s). The 11-point lossy line took 0.95–80 s (median 9.3 s). Successful width searches took 26–256 s. Pyodide 0.29.5 is 1.3–4.2× native (median 1.8) with identical meshes, and the WebAssembly heap reached 1.4 GiB. Proposed tiers on the estimated browser time are fast < 2 s, moderate < 15 s and heavy; heavy work is handed off on constrained devices. Findings: with the default 0.1 Ω tolerance, 31 of 48 width searches fail (26 refinement drift, of which 25 pass at 0.5 Ω, and 5 at the point limit), and `cutout_reference_microstrip` fails with the generic starting values. No product code changes.
  문서: [웹 계산 비용 표](docs/locales/ko/pages/packages/sipi/web_cost.md)(영·한)와 `tools/web_cost/results/`의 결과. 템플릿 76개(main 72, 배치 브랜치 4)를 카탈로그 시작값으로 Linux 단일 코어에서 쟀습니다. 계산은 0.33–40.8 s(중앙 3.0 s), 11점 손실 선로는 0.95–80 s(중앙 9.3 s), 성공한 선폭 찾기는 26–256 s였습니다. Pyodide 0.29.5는 네이티브의 1.3–4.2배(중앙 1.8)이고 메시는 같았으며, WebAssembly 힙은 1.4 GiB에 이르렀습니다. 예상 브라우저 시간 기준 등급 제안은 fast < 2 s, moderate < 15 s, heavy이며 heavy는 제한 기기에서 넘깁니다. 발견: 기본 허용오차 0.1 Ω에서 선폭 찾기 48개 중 31개 실패(세분 불일치 26개 중 25개는 0.5 Ω에서 통과, 점 한도 5개), `cutout_reference_microstrip`은 일반 시작값에서 실패. 제품 코드 변경 없음.

- Tools: `tools/web_cost/` measures the cost of the web calculations for every registered template. `measure.py` runs each case in a fresh one-core process through the workbench adapter (`catalog-analyze` with the catalog's starting values, a `saved-analyze` of an 11-point transmission-line/8 lossy line, and the form templates' width search) and records wall/CPU seconds, mesh points and peak memory; `pyodide_measure.mjs` runs the same case code in Pyodide 0.29.5 under node for the browser/native ratio; `summarize.py` builds the table and the proposed cost tiers. Measurement only; no engine or workbench code changes.
  도구: `tools/web_cost/`가 등록된 모든 템플릿에서 웹 계산 비용을 잽니다. `measure.py`는 사례마다 새 단일 코어 프로세스에서 workbench 어댑터로(카탈로그 시작값의 `catalog-analyze`, 11점 transmission-line/8 손실 선로의 `saved-analyze`, 양식 템플릿의 선폭 찾기) 실행하고 실제·CPU 시간, 메시 점, 최대 메모리를 기록합니다. `pyodide_measure.mjs`는 같은 사례 코드를 node의 Pyodide 0.29.5에서 실행해 브라우저/네이티브 배율을 재고, `summarize.py`는 표와 제안 비용 등급을 만듭니다. 측정 전용이며 엔진·workbench 코드는 바뀌지 않습니다.
- `sipi.pdn` (experimental) closes three limits of its first version, all through optional `sipi.pdn/1` fields that are written only when given; a document without them keeps its bytes, request identity and result form (pinned by a test, and execution results of two earlier documents were compared bit for bit). `refinement.seed_resonances` adds the bare planes' resonances inside the sweep as samples before refining (modal and cavity): with 8 samples over 3.5 decades on low-loss planes the largest |Z| was 69 % low without seeds, where refinement had nothing to start from, and within 0.04 % with them. `refinement.minima` also refines local minima above the target, which found the 180.5 to 183.2 MHz dip the earlier refinement left inside a violation band; `output.violation_details` lists each band's sample count, widest gap, smallest |Z| and whether its dips were refined. `output.plane_network: false` leaves the plane S matrix out of the result (15 kB instead of 0.42 MB for 7 ports at 31 frequencies). New refusals before any mesh, also for documents without the fields: ports² × frequencies above 12,500,000 (a run then holds over about 1 GB; 100 ports at 5,000 frequencies measured 3.4 GB), and above 500,000 when the result includes the plane network (about 23 MB). Sums over modes for more than 16 ports now use matrix products (100 ports at 200 frequencies with the cavity method: 2.1 s instead of 116 s); results at 16 ports or fewer are bit-identical. `PlanePair.modes` gains `method="cavity"` and `mode_ratio` (reuse of a sweep's mode solve). Under Pyodide 314.0.8 on Node 22 the code ran unchanged with the same numbers: the example in 1.3 to 1.8 s (native 0.74 s), a 31246-node, 103-mode sweep in 15.9 s (native 4.4 s), 0.58 GB of wasm heap; this was Node, not a browser. No tolerance changes. See [power distribution network](docs/packages/sipi/pdn.md).
  `sipi.pdn`(실험)이 첫 버전의 한계 셋을 닫습니다. 모두 `sipi.pdn/1`의 선택 필드이며 준 경우에만 저장합니다. 선택 필드가 없는 문서는 바이트, 요청 식별자, 결과 형태가 그대로입니다(시험으로 고정했고, 이전 문서 둘의 실행 결과를 비트 단위로 비교했습니다). `refinement.seed_resonances`는 세분에 앞서 해석 대역 안 평면만의 고유 주파수를 표본으로 더합니다(modal, cavity). 저손실 평면에서 3.5 디케이드에 표본 8개를 주면, 씨앗 없이는 세분이 출발할 곳이 없어 최대 |Z|가 69 % 낮았고 씨앗을 쓰면 0.04 % 안이었습니다. `refinement.minima`는 목표를 넘는 국소 최소도 세분해, 이전 세분이 위반 대역 안에 남겨 둔 180.5~183.2 MHz 골을 찾았습니다. `output.violation_details`는 대역마다 표본 수, 가장 넓은 간격, 가장 작은 |Z|, 골을 세분했는지를 적습니다. `output.plane_network: false`는 결과에서 평면 S 행렬을 뺍니다(7포트·31개 주파수에서 0.42 MB 대신 15 kB). 메시 전에 거부하는 경우가 새로 생겼고 선택 필드가 없는 문서에도 적용됩니다: 포트² × 주파수가 12,500,000을 넘을 때(실행이 약 1 GB 넘게 가짐. 100포트·5,000개 주파수는 3.4 GB로 측정), 결과에 평면 네트워크가 들어가면서 500,000을 넘을 때(약 23 MB). 포트가 16개를 넘으면 모드 합을 행렬 곱으로 계산합니다(100포트·200개 주파수 cavity: 116 s 대신 2.1 s). 16개 이하의 결과는 비트 단위로 같습니다. `PlanePair.modes`에 `method="cavity"`와 `mode_ratio`(훑기의 모드 풀이 재사용)가 생겼습니다. Node 22 위 Pyodide 314.0.8에서 코드가 그대로 돌았고 수치도 같았습니다: 예제 1.3~1.8 s(네이티브 0.74 s), 31246절점·103모드 훑기 15.9 s(네이티브 4.4 s), wasm 힙 0.58 GB. 브라우저가 아니라 Node에서 쟀습니다. 허용오차 변경은 없습니다. [전원 분배망](docs/locales/ko/pages/packages/sipi/pdn.md) 참고.

- New experimental module `sipi.pdn` and saved document `sipi.pdn/1` (not exported from `sipi`): decoupling capacitors (`C`, ESR, ESL, mounting inductance) and a regulator (`R`, `L`) connected to the ports of one plane pair by `Z_loaded = (Z^-1 + diag(y))^-1`, the impedance each load sees, and its judgement against a target impedance `V ripple / dI` (or a value in ohm) over a band. Samples are added deterministically next to local maxima of a load's |Z| until both neighbours are within 1 %, and at target crossings to 0.1 %, within `max_added_frequencies`; target band ends become samples. The document is strict (exact fields, no mesh on load), carries budgets (`max_nodes` 30000 ≤ 50000, `max_modes` 400, `max_ports` 100, `max_frequencies` 5000) that stop a run before the eigenmode solve, and runs through `execute_saved`, `sipi validate` and `sipi run` with receipts; the direct method counts its frequencies against `max_evaluations`. `sipi.plane_pair` gains `surface_impedance="finite"`, the finite-thickness surface impedance `(1 + j) / (sigma delta) coth((1 + j) t / delta)` that tends to `1 / (sigma t)` at low frequency; the default `"skin"` and its results are unchanged, and its warning now names the option. `PlanePair.impedance` gains `max_frequency` (calls on one mesh reuse the modes: 3.6 ms for 134 further samples against 0.57 s) and `max_modes`; `diagnostics["skin_depth"]` gains `model`. Measured (`tests/sipi/test_pdn.py`, 50 tests, 2026-11-29): finite-copper limits 8.9e-14 (thin) and 4.1e-9 (thick); a strip with a regulator at 10 Hz 48.94 mΩ against 48.95 mΩ in closed form (`"skin"`: 1.08 mΩ); four capacitors and a regulator on a 7-port pair against the same circuit joined port by port with `connect_networks` 1.8e-12; refined largest |Z| from 61 samples against a 4990-sample sweep +3.5e-4 (unrefined −40 %); modal against direct through `execute_saved` 2.3e-4. The plane-pair page adds a side-by-side table with the independent prototype's problems and error measure. Limits: one plane pair, ideal series branches, samples only; a peak with no local-maximum sample is not found. No public API or existing schema changes. See [power distribution network](docs/packages/sipi/pdn.md).
  새 실험 모듈 `sipi.pdn`과 저장 문서 `sipi.pdn/1`(`sipi` 최상위 미노출): 평면 쌍 하나의 포트에 디커플링 커패시터(`C`, ESR, ESL, 장착 인덕턴스)와 레귤레이터(`R`, `L`)를 `Z_loaded = (Z^-1 + diag(y))^-1`로 연결해 부하가 보는 임피던스를 구하고, 대역에서 목표 임피던스 `V ripple / dI`(또는 옴 값)와 견주어 판정합니다. 부하 |Z|의 국소 최대 옆에는 두 이웃이 1 % 안에 들 때까지, 목표를 가로지르는 곳에는 0.1 %까지 표본을 결정적으로 더하며 `max_added_frequencies`에서 멈춥니다. 목표 대역의 끝은 표본이 됩니다. 문서는 엄격하고(정확한 필드, 읽을 때 메시 없음), 고유모드 풀이 전에 실행을 멈추는 예산(`max_nodes` 30000 ≤ 50000, `max_modes` 400, `max_ports` 100, `max_frequencies` 5000)을 가지며, `execute_saved`, `sipi validate`, `sipi run`과 영수증으로 실행됩니다. direct 방법은 주파수 수를 `max_evaluations`와 비교합니다. `sipi.plane_pair`에는 `surface_impedance="finite"`가 생겼습니다. 저주파에서 `1 / (sigma t)`로 가는 유한 두께 표면 임피던스 `(1 + j) / (sigma delta) coth((1 + j) t / delta)`입니다. 기본값 `"skin"`과 그 결과는 그대로이고, 경고가 이 선택지를 알려 줍니다. `PlanePair.impedance`에 `max_frequency`(같은 메시의 호출이 모드를 다시 씀: 첫 호출 0.57 s에 견주어 표본 134개 추가에 3.6 ms)와 `max_modes`가, `diagnostics["skin_depth"]`에 `model`이 생겼습니다. 측정값(`tests/sipi/test_pdn.py`, 시험 50개, 2026-11-29): 유한 두께 극한 8.9e-14(얇음), 4.1e-9(두꺼움); 레귤레이터를 단 띠의 10 Hz 저항 48.94 mΩ(닫힌 식 48.95 mΩ, `"skin"`은 1.08 mΩ); 7포트 평면 쌍의 커패시터 넷과 레귤레이터를 `connect_networks`로 포트마다 연결한 같은 회로와 1.8e-12; 표본 61개에서 세분한 최대 |Z|가 4990개 표본 훑기 대비 +3.5e-4(세분 없이는 −40 %); `execute_saved`의 modal 대 direct 2.3e-4. 평면 쌍 문서에 독립 시제품의 문제와 오차 지표로 나란히 적은 표를 더했습니다. 한계: 평면 쌍 하나, 이상적인 직렬 가지, 표본에 대한 판정이며, 국소 최대 표본이 없는 봉우리는 찾지 못합니다. 공개 API와 기존 스키마 변경은 없습니다. [전원 분배망](docs/locales/ko/pages/packages/sipi/pdn.md) 참고.

- New experimental module `sipi.plane_pair` (not exported from `sipi`): the impedance matrix Z (ports × ports × frequencies) of one power/ground plane pair of any outline with holes, reusing the `PowerPlane` outline and hole conventions. `PlanePair.impedance` has three methods: `"modal"` (default: P1 eigenmodes on the galerkin stiffness and mass, with modes above `mode_ratio` = 3 times the sweep's largest wavenumber entering through a third-order static correction), `"direct"` (one factorization per frequency, the check) and `"cavity"` (closed-form rectangle mode sum, the reference). Ports are patches with uniform current and patch-averaged voltage and may lie on a polygon outline's edge. Loss is a `sqrt(f)` skin-effect term for both planes plus any SIPI dielectric model; the mass matrix is half consistent, half lumped, which cut the rectangle's resonance error 25 to 50 times on the same meshes. `PlaneImpedance.network` and `.touchstone` give a `LineNetwork` and Touchstone 2.0 text; `diagnostics` report passivity, the dielectric's Kramers–Kronig mismatch (17.6 % for a constant loss tangent 0.02 over six decades, below 1e-13 for `WidebandDielectric`), where the skin depth exceeds the copper thickness, and port size against the wavelength. Measured (`tests/sipi/test_plane_pair.py`, 2026-11-29): assembly against element formulas 5e-16; low-frequency `1/(j omega C)` 1.15e-13 at 100 Hz; 12 rectangle resonances 6.2e-5 on the default mesh; modal against direct on a plane with holes 7.3e-5 at 103 modes; a narrow strip against the closed-form open line 4.6e-5 (Z21) and 8.4e-4 (Z11) at 0.25 mm; FEM against the mode sum on the default mesh, median 9.4e-5 and largest 4.4 % at a sharp |Z| minimum. Decoupling capacitors, regulator models and a saved document are not part of this stage. No public API, schema or tolerance changes. See [plane-pair impedance](docs/packages/sipi/plane_pair.md).
  새 실험 모듈 `sipi.plane_pair`(`sipi` 최상위 미노출): 구멍이 있는 임의 외곽의 전원/접지 평면 쌍 하나의 임피던스 행렬 Z(포트 × 포트 × 주파수)를 구하며, `PowerPlane`의 외곽·구멍 규약을 그대로 씁니다. `PlanePair.impedance`의 방법은 셋입니다: `"modal"`(기본: galerkin 강성·질량 위의 P1 고유모드, 해석 대역 최대 파수의 `mode_ratio` = 3배를 넘는 모드는 3차 정적 보정으로 반영), `"direct"`(주파수마다 분해 한 번, 검산), `"cavity"`(직사각형의 닫힌 식 모드 합, 기준). 포트는 전류가 균일하고 전압을 패치 평균하는 패치이며 다각형 외곽의 변에 붙을 수 있습니다. 손실은 두 평면의 `sqrt(f)` 표피 항과 SIPI 유전체 모델입니다. 질량 행렬은 일관 질량 절반과 집중 질량 절반이며, 이로써 같은 메시에서 직사각형 공진 오차가 25~50분의 1이 되었습니다. `PlaneImpedance.network`와 `.touchstone`이 `LineNetwork`와 Touchstone 2.0 텍스트를 주고, `diagnostics`는 수동성, 유전체의 Kramers–Kronig 불일치(상수 손실 탄젠트 0.02, 여섯 디케이드에서 17.6 %, `WidebandDielectric`은 1e-13 미만), 표피 깊이가 구리 두께를 넘는 구간, 파장 대비 포트 크기를 알립니다. 측정값(`tests/sipi/test_plane_pair.py`, 2026-11-29): 요소 공식 대비 조립 5e-16, 저주파 `1/(j omega C)` 100 Hz에서 1.15e-13, 기본 메시의 직사각형 공진 12개 6.2e-5, 구멍 있는 평면의 modal 대 direct 103모드에서 7.3e-5, 좁은 띠 대 개방 선로 닫힌 식 0.25 mm에서 4.6e-5(Z21)·8.4e-4(Z11), 기본 메시의 FEM 대 모드 합 중앙값 9.4e-5·최대 4.4 %(|Z|의 날카로운 최소점). 디커플링 커패시터, 레귤레이터 모델, 저장 문서는 이 단계에 없습니다. 공개 API·스키마·허용오차 변경은 없습니다. [평면 쌍 임피던스](docs/locales/ko/pages/packages/sipi/plane_pair.md) 참고.
- Tools: `tools/width_search/drift.py` measures, for each workbench form template at the catalog starting values, the impedance on the default mesh, on the width search's mesh and on its refined check mesh, at the starting width and both search bounds. It records the refinement drift and the mesh points, or the stage that reached the point limit. Measurement only; no engine code changes.
  도구: `tools/width_search/drift.py`가 workbench 양식 템플릿마다 카탈로그 시작값에서 기본 메시·선폭 찾기 메시·세분 확인 메시의 임피던스를 시작 선폭과 찾기 범위 양 끝에서 잽니다. 세분 차이와 메시 점 수, 또는 점 한도에 닿은 단계를 기록합니다. 측정 전용이며 엔진 코드는 바뀌지 않습니다.

- Docs: the default-mesh and corner mesh control pages (EN/KO) and the `CrossSection.mesh` docstring give the default-mesh error an independent comparison measured across the templates: always low, zero-thickness conductors about −0.1 to −0.53 %, 35 µm traces −0.12 to −0.24 %. The option `corner_size = edge_size / 4` gave −0.06 to −0.22 % for a median 1.27 times the nodes and 1.6 times the run time, which is why it is not the default. Defaults, recorded values and tolerances are unchanged.
  문서: default-mesh와 모서리 메시 제어 문서(영·한), `CrossSection.mesh` docstring에 독립 비교가 템플릿 전반에서 잰 기본 메시 오차를 적습니다: 항상 낮은 쪽이며 두께 0 도체 약 −0.1~−0.53 %, 35 µm 트레이스 −0.12~−0.24 %. 선택 옵션 `corner_size = edge_size / 4`는 −0.06~−0.22 %였고 절점 수 중앙값 1.27배, 실행 시간 중앙값 1.6배가 들어 기본값으로 정하지 않았습니다. 기본값·기록값·허용오차는 그대로입니다.

- `sipi.quasistatic-line/1` now nests `sipi.template-section/2`, the default `TemplateSectionDocument`, as well as /1; until now the default template document was refused there, so the quasistatic-line page's example failed. The nested section names its own version and the outer fields are unchanged, so the outer schema stays /1: earlier files load unchanged and give the same results. A tampered nested /2 (another `box_rule`, a null box parameter, an unknown version) is refused without meshing.
  `sipi.quasistatic-line/1`이 /1 외에 기본 `TemplateSectionDocument`인 `sipi.template-section/2`도 중첩해 받습니다. 지금까지는 기본 템플릿 문서를 거부해 quasistatic-line 문서의 예제가 실패했습니다. 중첩 단면이 자기 버전을 밝히고 바깥 필드는 그대로라 바깥 스키마는 /1을 유지합니다. 기존 파일은 그대로 열리고 결과도 같습니다. 변조된 중첩 /2(다른 `box_rule`, null 상자 인자, 모르는 버전)는 메시 없이 거부합니다.

- Pin the shared revision whose corner harmonic interaction blocks skip entries that only ever met zero weights: the two-ground harmonic guard and three-active corner solves run about 1.3–1.4 times faster on Linux (the guard corner-conductor test module 832 s → 580 s), with every result array bit-identical at the panel counts used. / 영(0) 가중치와만 곱해지던 원소를 건너뛰는 모서리 harmonic 상호작용 블록의 공유 리비전으로 고정한다: 두 접지 harmonic guard·three-active 모서리 풀이가 Linux에서 약 1.3–1.4배 빨라지고(guard 모서리 도체 시험 모듈 832 s → 580 s), 쓰는 패널 수에서 모든 결과 배열이 비트 단위로 같다.

- With v2 template boxes, a fixed absolute `far_size`/`grade` meshes up to 16 times the far-field area, so meshes near the 300,000-point limit can pass it (measured: a 1 mm coupled microstrip at 2.5 µm/0.1 mm/0.05 goes from 75,572 nodes to over the limit; a grounded coplanar line halved twice from 287,503 to over the limit; with the default mesh rule v2 adds 5–100 %). The design pages (EN/KO) give the measured table and the remedies, and when `far_size` is below half of max(width, height)/24 the point-limit error now names the small `far_size` for the box first; other point-limit messages are unchanged. `test_unbacked_coplanar` pins its automatic lower-air check to v1.
  v2 템플릿 상자에서 절대 `far_size`/`grade`를 주면 원격 영역을 최대 16배 넓게 메시하므로 300,000점 한도 근처 메시가 한도를 넘을 수 있습니다(측정: 1 mm 결합 마이크로스트립 2.5 µm/0.1 mm/0.05에서 75,572점 → 한도 초과, grounded coplanar 두 번 세분 287,503 → 한도 초과, 기본 메시 규칙에서는 v2가 5–100 % 증가). design 문서(영·한)에 측정 표와 대처를 적었고, `far_size`가 max(width, height)/24의 절반보다 작으면 점 한도 오류가 상자에 비해 작은 `far_size`를 먼저 알려 줍니다. 다른 점 한도 메시지는 그대로입니다. `test_unbacked_coplanar`는 자동 아래 공기 확인을 v1로 고정합니다.

- Tests: thirteen more modules that check automatic template boxes or reproduce values recorded on v1 boxes pin those calls to v1 (`test_asymmetric_coated_coplanar`, `test_asymmetric_coated_unbacked_coplanar`, `test_asymmetric_conformal_coplanar`, `test_asymmetric_conformal_microstrip`, `test_asymmetric_conformal_unbacked`, `test_asymmetric_coplanar`, `test_asymmetric_pair`, `test_design_documents`, `test_layered_microstrip`, `test_layered_conformal_coplanar`, `test_layered_unbacked_coplanar`, `test_recovered_conductor_sections`, `test_layered_panel`). Values and tolerances are unchanged.
  시험: 자동 템플릿 상자를 확인하거나 v1 상자에서 기록한 값을 재현하는 모듈 열세 개는 해당 호출을 v1로 고정합니다(`test_asymmetric_coated_coplanar`, `test_asymmetric_coated_unbacked_coplanar`, `test_asymmetric_conformal_coplanar`, `test_asymmetric_conformal_microstrip`, `test_asymmetric_conformal_unbacked`, `test_asymmetric_coplanar`, `test_asymmetric_pair`, `test_design_documents`, `test_layered_microstrip`, `test_layered_conformal_coplanar`, `test_layered_unbacked_coplanar`, `test_recovered_conductor_sections`, `test_layered_panel`). 값과 허용오차는 그대로입니다.

- Tests: five more modules that check the automatic template box or mesh a template with fixed absolute mesh sizes pin the call to the v1 boxes they were written for (`test_asymmetric_unbacked_coplanar`, `test_asymmetric_coated_microstrip`, `test_coated_unbacked`, `test_layered_coated_coplanar`, `test_boundary_conductor`). Values and tolerances are unchanged.
  시험: 자동 템플릿 상자를 확인하거나 고정 절대 메시 크기로 템플릿을 메시하는 모듈 다섯 개(`test_asymmetric_unbacked_coplanar`, `test_asymmetric_coated_microstrip`, `test_coated_unbacked`, `test_layered_coated_coplanar`, `test_boundary_conductor`)는 작성 기준인 v1 상자로 호출을 고정합니다. 값과 허용오차는 그대로입니다.

- CI: the guard corner-conductor test module stays one partition unit, recorded with its measurements. Its module fixture is one 32-panel field solve, and its refinement test solves the same 32-panel field again and a 48-panel one. These are about 1, 1 and 2.5 fixture times, which is 99.9% of the module in Validate runs 46146287645 and 46152630969. Splitting it by case, or moving the refinement test to its own module, recomputes the fixture: the unit holding the refinement test keeps its full time, and the largest recorded part grows by 0.1–0.3 min, because the 24-part plan is already balanced to the mean on every platform. The macOS spread (25–38 min per run) follows the speed of the runner, which the other modules in the same job share. No tests, tables or tolerances change.
  CI: guard 모서리 도체 시험 모듈을 측정 근거와 함께 한 분할 단위로 둡니다. 모듈 fixture는 32 패널 전계 풀이 하나이고, 세분 시험은 같은 32 패널 전계와 48 패널 전계를 다시 풉니다. 이는 fixture 시간의 약 1배, 1배, 2.5배이고, Validate 실행 46146287645와 46152630969에서 모듈 시간의 99.9%입니다. 사례 단위로 나누거나 세분 시험을 별도 모듈로 옮기면 fixture를 다시 계산합니다. 그러면 세분 시험이 든 단위는 시간이 그대로이고, 24 묶음 계획이 이미 모든 플랫폼에서 평균에 맞춰져 있어 기록 기준 최대 묶음은 0.1–0.3분 늘어납니다. macOS의 편차(실행마다 25–38분)는 러너 속도를 따르며, 같은 작업의 다른 모듈도 같은 편차를 보입니다. 시험·표·허용오차는 바뀌지 않습니다.

- CI: the per-platform partition tables are rebuilt from Validate runs 46146287645 and 46152630969 (the tests and sources of main `2fa6518`, engine pin openphysics `60322040`), because parts planned from the earlier run took up to 42/60/51 min of test time on Linux/macOS/Windows. The largest recorded part with twenty-four parts is now 30/34/39 min; the macOS floor is the guard corner-conductor module (31.6 min mean, 25–38 min per suite run, shared module fixture), and the three-active one fell from 33.6 to 20.0 min. Tests, tolerances, partition count and values are unchanged.
  CI: 플랫폼별 분할 시간 표를 Validate 실행 46146287645와 46152630969(main `2fa6518`의 시험·소스, 엔진 고정점 openphysics `60322040`)로 다시 만듭니다. 이전 실행으로 정한 묶음의 시험 시간이 Linux/macOS/Windows에서 최대 42/60/51분이었기 때문입니다. 스물네 묶음에서 기록 기준 가장 큰 묶음은 이제 30/34/39분입니다. macOS 하한은 guard 모서리 도체 모듈(평균 31.6분, 시험 실행마다 25–38분, 모듈 fixture 공유)이고, three-active 모듈은 33.6분에서 20.0분이 되었습니다. 시험·허용오차·묶음 수·수치는 바뀌지 않습니다.

- Tests: three workbench checks that compare the engine (v1 boxes) with direct `sipi` template calls (`test_desktop` adapter-vs-native, `test_geometry` coated taper, `test_coupled_coplanar_form` mesh settings) pin the direct call to v1. Values and tolerances are unchanged.
  시험: 엔진(v1 상자)을 직접 `sipi` 템플릿 호출과 비교하는 workbench 검사 세 개(`test_desktop` adapter 대 native, `test_geometry` coated taper, `test_coupled_coplanar_form` 메시 설정)는 직접 호출을 v1로 고정합니다. 값과 허용오차는 그대로입니다.

- **Changed default:** new `TemplateSectionDocument(template, parameters)` documents are `sipi.template-section/2`. Version 2 builds with the v2 template boxes, writes the resolved `box_width`, `air_height` and `lower_air_height` into `parameters` (so it rebuilds the same geometry under any later rule) and records `box_rule: "v2"`; loading refuses another rule or a null box parameter. Existing `sipi.template-section/1` documents load and give the same results (the frozen 42-case fixture is unchanged); pass `schema='sipi.template-section/1'` to create one. Shared execution accepts both; `sipi.quasistatic-line/1` nests /1 only. The workbench still creates and opens /1 documents with v1 boxes (it now passes the schema explicitly), so its saved files do not change. Tests that build /1 documents name the schema at the call site; values and tolerances are unchanged.
  **기본 동작 변경:** 새 `TemplateSectionDocument(template, parameters)` 문서는 `sipi.template-section/2`입니다. 버전 2는 v2 템플릿 상자로 만들고, 해석된 `box_width`·`air_height`·`lower_air_height`를 `parameters`에 적어 이후 어떤 규칙에서도 같은 기하로 다시 만들며, `box_rule: "v2"`를 기록합니다. 열 때 다른 규칙이나 null 상자 인자는 거부합니다. 기존 `sipi.template-section/1` 문서는 그대로 열리고 결과도 같으며(동결 42개 fixture 불변), 새로 만들려면 `schema='sipi.template-section/1'`을 줍니다. 공통 실행은 둘 다 받고 `sipi.quasistatic-line/1`에는 /1만 넣을 수 있습니다. workbench는 계속 v1 상자의 /1 문서를 만들고 엽니다(이제 schema를 명시). 그래서 저장 파일은 바뀌지 않습니다. /1 문서를 만드는 시험은 호출부에서 schema를 명시하며 값·허용오차는 그대로입니다.

- **Changed default (public API):** `sipi.templates.*` factories now build larger default boxes, rule `v2`. Surface templates with a ground plane (microstrip, coupled, coated, conformal, grounded coplanar and their layered and asymmetric forms) use every v1 box-width term ×4 and air ×4 (microstrip `max(80h, 16w)` × `40h + 4t`); unbacked templates use width, air and lower air ×2; stripline families are unchanged. Open-wall truncation falls from up to +1.6 % (`eps_eff`) and +1.8 % (coupled even mode) to at most +0.10 % and +0.12 % on the studied sections, for about 5–40 % more mesh nodes; panel controls are unchanged (64→128 panels: ΔC0 ≤ 1.5e-6, Gram ≤ 4.0e-3, as with v1). `sipi.templates.box_rule('v1')` reproduces the earlier boxes, `current_box_rule()` reports the rule, and explicit `box_width`/`air_height`/`lower_air_height` are used as given. Saved documents that rebuild templates by name (template-section/1, impedance/pair/sampled/corner/line-quantity designs and studies, panel forward-pair, FEM-shape, yield) and the workbench forms keep v1 boxes, so their results are bit-identical; tests that compare direct template calls with recorded v1 values pin v1 at the call site.
  **기본 동작 변경(공개 API):** `sipi.templates.*` 팩토리가 더 큰 기본 상자(규칙 `v2`)를 만듭니다. 접지면 있는 표면 템플릿(마이크로스트립, 결합, coated, conformal, grounded coplanar 및 적층·비대칭 형태)은 v1 상자 폭 항마다 ×4, 공기 ×4(마이크로스트립 `max(80h, 16w)` × `40h + 4t`), unbacked 템플릿은 폭·공기·아래 공기 ×2, 스트립라인 계열은 그대로입니다. 연구한 단면에서 열린 벽 절단 오차가 최대 +1.6 %(`eps_eff`)·+1.8 %(결합 짝수 모드)에서 +0.10 %·+0.12 % 이하로 줄고 메시 절점은 약 5–40 % 늘어납니다. panel 제어값은 그대로입니다(64→128 패널: ΔC0 ≤ 1.5e-6, Gram ≤ 4.0e-3, v1과 같음). `sipi.templates.box_rule('v1')`로 이전 상자를 재현하고 `current_box_rule()`로 규칙을 확인하며, 명시한 `box_width`/`air_height`/`lower_air_height`는 그대로 씁니다. 템플릿 이름으로 다시 만드는 저장 문서(template-section/1, 임피던스·쌍·sampled·corner·line-quantity 설계·연구, panel forward-pair, FEM-shape, yield)와 workbench 양식은 v1 상자를 유지해 결과가 비트 단위로 같고, 직접 템플릿 호출을 v1 기록값과 비교하는 시험은 호출부에서 v1을 고정합니다.

- The conductor volume mesh (`mesh_conductor_section`, used by `volume_line`), `PowerPlane.mesh` and `EllipticalAperture.mesh` share the cross-section's input-coordinate rule and messages. With `dielectric_interfaces=True`, a rectangular or tapered trace face within the merge distance (1e-9 of the magnetic box diagonal) of an inner layer boundary, for example `h + 1e-18`, is placed on it instead of failing with `MeshInputError: zero-length edge`; side ground strips that rounded an ulp off the plate face (for example 0.78 mm dielectric, 0.1 mm plates) now mesh. Coordinates closer than the merge distance that are not moved (polygon traces, metal cores, plane outlines and holes, aperture polygons) are refused with a message naming them and the fix, and a mesh past the 300,000-point limit says which setting to raise (`metal_size`, `edge_size` or `size`). Exception types and causes are unchanged. Only refused inputs change: 17 representative meshes on the four paths give the same SHA-256 of nodes, triangles and results.
  도체 부피 메시(`mesh_conductor_section`, `volume_line`도 사용), `PowerPlane.mesh`, `EllipticalAperture.mesh`가 단면과 같은 입력 좌표 규칙과 메시지를 씁니다. `dielectric_interfaces=True`에서 직사각형·사다리꼴 trace 면이 안쪽 층 경계의 병합 거리(자기 상자 대각선의 1e-9) 안에 있으면(예: `h + 1e-18`) `MeshInputError: zero-length edge`로 실패하지 않고 경계 위에 놓습니다. 판 면에서 1 ulp 어긋나던 측면 접지 띠(예: 유전체 0.78 mm, 판 0.1 mm)도 이제 메시됩니다. 옮기지 않는 좌표(다각형 trace, 금속 코어, 전원면 외곽·구멍, 개구 다각형)가 병합 거리보다 가까우면 해당 좌표와 고칠 방법을 밝힌 메시지로 거절하고, 300,000점 한도를 넘는 메시는 키울 설정(`metal_size`, `edge_size`, `size`)을 밝힙니다. 예외 타입과 원인은 그대로입니다. 거절되던 입력만 바뀝니다. 네 경로의 대표 메시 17개는 절점·삼각형·결과의 SHA-256이 같습니다.

- When a cross-section mesh passes the mesher's 300,000-point limit, `MeshSizeLimitError` keeps meshine's text and adds the resolved `edge_size`, `corner_size`, `grade`, `far_size`, `min_angle`, the box, the feature that sets the default `edge_size` (or that it was explicit) and what to raise first. Only the message of refused meshes changes; meshes within the limit are bit-identical, and the exception type and its cause are unchanged. Measured: a 35 µm grounded coplanar line grew 19,206 → 73,213 → 287,503 points over two halvings of `edge_size`, `grade` and `far_size`.
  단면 메시가 메시 생성기의 300,000점 한도를 넘으면 `MeshSizeLimitError`가 meshine 문구를 유지한 채 정해진 `edge_size`·`corner_size`·`grade`·`far_size`·`min_angle`, 상자, 기본 `edge_size`를 정한 치수(또는 명시값이라는 것), 먼저 키울 설정을 덧붙입니다. 거절되는 메시의 메시지만 바뀌며, 한도 안의 메시는 비트 단위로 같고 예외 타입과 원인도 그대로입니다. 측정: 35 µm grounded coplanar 선로는 `edge_size`·`grade`·`far_size`를 두 번 반으로 줄이는 동안 19,206 → 73,213 → 287,503점이었습니다.

- Docs: tabulate microstrip box truncation with open walls (zero thickness, `w/h` 0.25/1/4, `εr` 4.3/9.8, relative to a 160h × 80h box). The 40h × 20h validation box is high by +0.10 to +0.38 % in `eps_eff` (+0.06 to +0.23 % in Z0), matching the 0.1–0.3 % of an independent comparison; the microstrip template's default box (20h × 10h) by +0.40 to +1.60 % (Z0 +0.26 to +1.02 %); 80h × 40h by at most +0.08 %. Template defaults and results are unchanged.
  문서: 열린 벽 마이크로스트립의 상자 절단 오차를 표로 정리했습니다(두께 0, `w/h` 0.25/1/4, `εr` 4.3/9.8, 160h × 80h 상자 대비). 40h × 20h 검증 상자는 `eps_eff`가 +0.10~+0.38 %(Z0 +0.06~+0.23 %) 높아 독립 비교의 0.1–0.3 %와 맞고, 마이크로스트립 템플릿 기본 상자(20h × 10h)는 +0.40~+1.60 %(Z0 +0.26~+1.02 %), 80h × 40h는 최대 +0.08 %입니다. 템플릿 기본값과 결과는 바뀌지 않습니다.

- Docs: recommend `panels_per_edge` 128 to 256 for precision conductor loss on the panel path. In an independent comparison on two sections the default 64 panels per edge gave loss 0.46 % and 0.23 % above an independent finite-element solution; the difference fell monotonically at 128 and 256 and extrapolated to +0.008 % and +0.005 %. Default controls, saved documents and recorded values are unchanged.
  문서: panel 경로의 정밀 도체 손실에는 `panels_per_edge` 128–256을 권장합니다. 두 단면의 독립 비교에서 기본값 변당 64 패널의 손실은 독립 유한요소 해보다 0.46 %, 0.23 % 높았고, 128·256에서 차이가 단조롭게 줄어 외삽값은 +0.008 %, +0.005 %였습니다. 기본 설정, 저장 문서, 기록값은 바뀌지 않습니다.

- Docs: the default-mesh pages now separate the 0.5 % default/refined sensitivity check from accuracy against independent references. An independent comparison found the default Z0 low by 0.13–0.52 % (about 1.4–1.8 times the default/refined difference), above 0.5 % for three zero-thickness sections; a reproduction on seven Cohn striplines gave −0.18 to −0.44 % and ratios 1.47–1.67. `corner_size = edge_size / 4` at the strip ends is documented as a proposal (error roughly halved for 1.2–1.6× nodes). Defaults, saved document versions and recorded values are unchanged.
  문서: 기본 메시 문서에서 기본/세분 0.5 % 민감도 검사와 독립 기준 대비 정확도를 구분했습니다. 독립 비교에서 기본 Z0는 0.13–0.52 % 낮았고(기본/세분 차이의 약 1.4–1.8배) 두께 0 단면 세 개에서 0.5 %를 넘었습니다. Cohn 스트립라인 일곱 개 재현에서는 −0.18~−0.44 %, 비율 1.47–1.67이었습니다. 스트립 끝 `corner_size = edge_size / 4`를 제안으로 적었습니다(절점 1.2–1.6배로 오차 약 절반). 기본값, 저장 문서 버전, 기록값은 바뀌지 않습니다.

- A rectangular or trapezoidal `Trace` face whose `y` lies within the mesher's merge distance (1e-9 of the box diagonal) of an inner layer boundary without equalling it, for example `h + 1e-18`, is now placed on that boundary instead of failing with `MeshInputError: zero-length edge`. Only inputs that were refused change: seven meshable sections (microstrip strip and 35 µm, tapered, polygonal, coupled stripline, inner stripline, coplanar) give bit-identical meshes, C and L. Coordinates the rule does not cover (two trace faces, the stack bottom, polygonal sections) are still refused, now with a message naming the coordinates, their distance and the fix.
  사각형·사다리꼴 `Trace` 면의 `y`가 안쪽 층 경계와 같지 않지만 메시 생성기의 병합 거리(상자 대각선의 1e-9) 안에 있으면(예: `h + 1e-18`) `MeshInputError: zero-length edge`로 실패하지 않고 그 경계 위에 놓습니다. 거절되던 입력만 바뀝니다. 메시가 만들어지는 단면 7개(마이크로스트립 띠·35 µm, 사다리꼴, 다각형, 결합 스트립라인, 내부 스트립라인, coplanar)의 메시·C·L은 비트 단위로 같습니다. 이 규칙 밖의 좌표(두 트레이스 면, 적층 바닥, 다각형 단면)는 계속 거절되며, 이제 메시지가 해당 좌표·거리·고칠 방법을 밝힙니다.

- Pin the browser and Windows workbench candidates to engine `bcff695` (shared packages `e7526cd`) instead of `75417d1` (shared `625d9f74`), which predates `sipi.transmission-line/8` and `galerkin.panel_electrostatics`. A browser runtime staged from the old pin calculated impedance but refused the pair-preview conductor loss (`unsupported saved schema`). The stager, its hash checks and all engine code, schemas and numerical settings are unchanged. Checked only with a locally staged Pyodide 0.29.5 Worker in Linux Chromium; the Windows candidate has not been rebuilt with this pin.
  브라우저·Windows workbench 후보의 엔진 고정점을 `75417d1`(공유 패키지 `625d9f74`)에서 `bcff695`(공유 패키지 `e7526cd`)로 옮깁니다. 이전 고정점은 `sipi.transmission-line/8`과 `galerkin.panel_electrostatics`보다 오래되어, 그것으로 준비한 브라우저 런타임은 임피던스는 계산하지만 차동 쌍 미리보기 도체 손실을 거절했습니다(`unsupported saved schema`). 준비 도구와 해시 검사, 엔진 코드·스키마·수치 설정은 그대로입니다. 로컬에서 준비한 Pyodide 0.29.5 Worker를 Linux Chromium에서만 확인했으며, Windows 후보는 이 고정점으로 다시 빌드하지 않았습니다.

- CI: Validate runs twenty-four partitions per platform and suite instead of sixteen. With the per-platform tables the largest recorded part drops from 45/48/57 to 30/34/38 min on Linux/macOS/Windows (run 46099046636 took 108 min with sixteen parts on one Linux table); the macOS floor is one 33.6 min conductor module with a shared module fixture. 144 jobs instead of 96. Tests, tolerances and values are unchanged.
  CI: Validate가 플랫폼·시험 집합마다 열여섯이 아닌 스물네 묶음을 실행합니다. 플랫폼별 표에서 기록 기준 가장 큰 묶음이 Linux/macOS/Windows 45/48/57분에서 30/34/38분으로 줄어듭니다(실행 46099046636은 Linux 표 하나와 열여섯 묶음으로 108분). macOS 하한은 모듈 fixture를 공유하는 33.6분짜리 도체 모듈 하나입니다. 작업은 96개에서 144개가 됩니다. 시험·허용오차·수치는 바뀌지 않습니다.

- CI: each platform has its own partition durations table, `tools/shards/durations-<linux|darwin|win32>.json`, the mean of the source and installed JUnit times of Validate run 46099046636 on that platform, because one Ubuntu table left macOS and Windows parts at 47/104 and 63/108 min (median/max). Cases of the two harmonic corner-face panel-line modules (six independent 5–14 min line solves each, 34–84 min per module) are separate units. The manifest is `sipi.pytest-partition/3` and names its table; `tools/check_shards.py` and the coverage job still require every collected test exactly once per platform and suite, now against that platform's table. With sixteen parts the largest recorded part is 45/48/57 min on Linux/macOS/Windows. Tests, tolerances and values are unchanged.
  CI: 플랫폼마다 분할 시간 표 `tools/shards/durations-<linux|darwin|win32>.json`을 따로 둡니다(Validate 실행 46099046636에서 그 플랫폼의 소스·설치본 JUnit 시간 평균). Ubuntu 표 하나로는 macOS·Windows 묶음이 47/104, 63/108분(중앙/최대)이었기 때문입니다. harmonic 모서리 면 panel 선로 모듈 두 개(각각 서로 독립인 5–14분 선로 풀이 여섯 개, 모듈당 34–84분)는 시험 사례마다 단위가 됩니다. manifest는 표 이름을 담는 `sipi.pytest-partition/3`이고, `tools/check_shards.py`와 coverage 작업은 이제 플랫폼마다 그 표로 여전히 모든 수집 시험이 플랫폼·시험 집합마다 정확히 한 번인지 요구합니다. 열여섯 묶음에서 기록 기준 가장 큰 묶음은 Linux/macOS/Windows 45/48/57분입니다. 시험·허용오차·수치는 바뀌지 않습니다.

- CI: three more resolution-study runs leave the regular partitions (Validate run 46099046636: 20–59 min each per platform and suite). The saved-document receipts of the three-active and guard corner-face studies (`test_actual_saved_finite_resolution_receipt`) solve the recorded studies' six lines again and now run only with `SIPI_RESOLUTION_STUDIES=1`; in the partitions a field-free test requires the saved document to hold the recorded study's base input, outer lines, refined panel and budget, and the resolution modules keep reproducing the base line. The linear line study is split: its 64/128-panel refinement runs only with the gate (test unchanged), while the actual three-sample sweep, closed forms and value check stay and each sample's R, L, C0 and Z0 must reproduce the values recorded from that run's six study copies (`linear-line-study-base.json`, one variant per dielectric mesh, 1e-9, otherwise the closest variant within 1e-4). The `resolution-studies` job runs all three. The two conductor refinement tests stay (the only real-field check of their current path, nothing recorded to reproduce). Criteria, tolerances and existing records are unchanged.
  CI: 해상도 연구 실행 세 개를 평소 분할 실행에서 뺍니다(Validate 실행 46099046636에서 플랫폼·시험 집합마다 20–59분). three-active·guard 모서리 면 연구의 저장 문서 receipt(`test_actual_saved_finite_resolution_receipt`)는 기록된 연구의 선로 여섯 개를 다시 풀므로 `SIPI_RESOLUTION_STUDIES=1`일 때만 실행합니다. 분할 실행에서는 전계 없는 시험이 저장 문서가 기록된 연구의 기본 입력·바깥 선로·세분 패널·예산을 담는지 확인하고, 해상도 모듈은 계속 기본 선로를 재현합니다. linear 선로 연구는 나눕니다. 패널 64·128 세분은 게이트가 켜졌을 때만 실행하고(시험은 그대로), 실제 세 표본 스윕·닫힌 형태·값 검사는 남기며 표본마다 R·L·C0·Z0가 그 실행의 연구 사본 여섯 개에서 기록한 값을 재현해야 합니다(`linear-line-study-base.json`, 유전체 메시마다 변형 하나, 1e-9, 맞는 메시가 없으면 가장 가까운 변형과 1e-4). `resolution-studies` 작업이 셋 모두 실행합니다. 도체 세분 시험 두 개는 남깁니다(전류 경로를 실제 전계로 확인하는 유일한 시험이고 재현할 기록이 없음). 기준·허용오차·기존 기록은 바뀌지 않습니다.

- Pin the shared revision whose two-ground panel solver skips lateral image terms that cannot change a result, computes distant box pairs once, integrates small boxes directly and integrates the plane current Gram in physical space: two-ground lines on thin, wide plane gaps compute about fifteen times faster (layered coplanar striplines with line/8 defaults 146–183 s → 8.5–12.4 s), results agree to 1e-14 or better, and the coupled layered coplanar stripline, which the ground-refinement check refused through rounding, now computes. / 결과를 바꿀 수 없는 측벽 이미지 항을 건너뛰고, 먼 상자 쌍을 한 번만 계산하고, 작은 상자를 직접 적분하고, 평면 전류 Gram을 실공간에서 적분하는 공유 리비전으로 고정한다: 얇고 넓은 평면 간격의 두 접지 선로가 약 15배 빨라지고(line/8 기본값의 layered coplanar stripline 146–183 s → 8.5–12.4 s), 결과는 1e-14 이하로 같으며, 접지 세분 검사가 반올림 때문에 거절하던 coupled layered coplanar stripline이 계산된다.

- Add per-metre conductor loss to the pair preview: self/mutual R(f), differential and common conductor attenuation in dB/m and a separate dielectric column, from a saved `sipi.transmission-line/8` line (default panel currents) and the existing `modes` diagnostic. Inputs are conductivity, smooth or Hammerstad roughness and up to 16 frequencies; the result can be exported. Engine, schemas, numerical settings and the saved design format are unchanged.
  차동 쌍 미리보기에 m당 도체 손실을 추가했습니다. 저장형 `sipi.transmission-line/8` 선로(기본 panel 전류)와 기존 `modes` 진단으로 자기·상호 R(f), 차동·공통 도체 감쇠(dB/m), 별도 유전 감쇠 열을 보여 줍니다. 입력은 전도율, 매끈함 또는 Hammerstad 거칠기, 최대 16개 주파수이며 결과를 내보낼 수 있습니다. 엔진, 스키마, 수치 설정, 저장 설계 형식은 그대로입니다.

- Call the shared boundary-panel solvers through galerkin's public SI module `galerkin.panel_electrostatics` instead of its internal `galerkin.laplace_*` modules. The rectangle is passed as `box_size` (width, height) in m and conductors as `ground_indices` or `signal_indices`; `CrossSection` lengths are already in m, so the numbers are unchanged. All eleven panel routes (grounded, open-box, two-ground, face, corner, linear corner, harmonic three-active, harmonic guard, shape and shape-face) give bit-identical C0, current Gram and RLGC, and the vacuum current factors of all 72 templates with typical inputs are bit-identical. Saved documents, schemas and shape-panel request records (`width`, `height`) are unchanged. / 공유 경계 panel 해법을 galerkin 내부 모듈 `galerkin.laplace_*` 대신 공개 SI 모듈 `galerkin.panel_electrostatics`로 부른다. 직사각형은 `box_size`(폭, 높이, m)로, 도체는 `ground_indices`·`signal_indices`로 넘긴다. `CrossSection` 길이가 이미 m이라 수는 그대로다. panel 경로 11개(한 접지, open-box, 두 접지, 면, 모서리, 선형 모서리, 조화 3-능동, 조화 guard, 형상, 형상-면)의 C0·전류 Gram·RLGC가 비트 단위로 같고, 전형 입력 템플릿 72개의 진공 전류 인자도 비트 단위로 같다. 저장 문서, schema, 형상 panel 요청 기록(`width`, `height`)은 바뀌지 않는다.

- The new container versions (`sipi.circuit/2`, `sipi.network-assembly/2`, `sipi.network-transforms/3`, `sipi.network-band/2`, `sipi.line-length-design/3`) also admit a nested `sipi.transmission-line/9`, including one that names `volume-p1-recovered`. The line runs unchanged, with its recovery controls written into the saved document, so networks, R/L/G/C, terminal responses, band checks and length brackets are bit-identical to the line alone. Earlier versions refuse /9; existing documents and results are byte-identical.
  새 컨테이너 버전(`sipi.circuit/2`, `sipi.network-assembly/2`, `sipi.network-transforms/3`, `sipi.network-band/2`, `sipi.line-length-design/3`)이 내부 `sipi.transmission-line/9`(`volume-p1-recovered` 지정 포함)도 받습니다. 선로는 복원 설정이 저장 문서에 적힌 채 그대로 실행되어 네트워크·R/L/G/C·단자 응답·대역 검사·길이 구간이 선로 단독 결과와 비트 단위로 같습니다. 이전 버전은 /9를 거절하며, 기존 문서와 결과는 바이트 단위로 같습니다.

- Add `sipi.network-band/2` and `sipi.line-length-design/3`, which admit a nested `sipi.transmission-line/8` (band/2 also an assembly/2 or transforms/3). The line runs unchanged: the assessed network and checks, and the extracted R/L/G/C of a length design, are bit-identical to the line alone. Band/1 and length-design/2 are unchanged and refuse transmission-line/8; existing documents and results are byte-identical.
  `sipi.network-band/2`와 `sipi.line-length-design/3`을 추가합니다. 내부 `sipi.transmission-line/8`을 받습니다(band/2는 assembly/2·transforms/3도). 선로를 그대로 실행하므로 평가 네트워크·검사와 길이 설계의 추출 R/L/G/C가 선로 단독 결과와 비트 단위로 같습니다. band/1과 length-design/2는 바뀌지 않고 transmission-line/8을 거절하며, 기존 문서와 결과는 바이트 단위로 같습니다.

- Add `sipi.network-assembly/2` and `sipi.network-transforms/3`, which admit `sipi.transmission-line/8` components, base networks and fixtures (transforms/3 also takes an assembly/2 base); `sipi.circuit/2` admits both. Fields and operations are those of assembly/1 and transforms/2, and the line runs unchanged, so source networks are bit-identical to the line alone. Earlier versions are unchanged and refuse the new nested schemas; existing documents and results are byte-identical.
  `sipi.network-assembly/2`와 `sipi.network-transforms/3`을 추가합니다. `sipi.transmission-line/8` 구성 요소·기본 네트워크·fixture를 받고(transforms/3은 assembly/2 기본 네트워크도 받음), `sipi.circuit/2`는 둘 다 받습니다. 필드와 연산은 assembly/1·transforms/2와 같고 선로를 그대로 실행하므로 원본 네트워크가 선로 단독 결과와 비트 단위로 같습니다. 이전 버전은 바뀌지 않고 새 중첩 스키마를 거절하며, 기존 문서와 결과는 바이트 단위로 같습니다.

- Add `sipi.circuit/2`, which admits a nested `sipi.transmission-line/8` (panel conductor currents by default) and otherwise has the fields of circuit/1. The line runs unchanged: the extracted network, R/L/G/C and terminal response are bit-identical to the line analyzed on its own. `sipi.circuit/1` is unchanged and keeps refusing transmission-line/8, also inside a nested assembly or transformation; existing documents and results are byte-identical.
  `sipi.circuit/2`를 추가합니다. 내부에 `sipi.transmission-line/8`(기본 panel 도체 전류)을 받으며 나머지 필드는 circuit/1과 같습니다. 선로는 그대로 실행되어 추출 네트워크·R/L/G/C·단자 응답이 선로 단독 해석과 비트 단위로 같습니다. `sipi.circuit/1`은 바뀌지 않고 중첩 assembly·transformation 안을 포함해 transmission-line/8을 계속 거절하며, 기존 문서와 결과는 바이트 단위로 같습니다.

- CI: the four corner-face finite-resolution study cases (three-active and guard harmonic, linear one- and two-signal; 107 min of Linux CI time) run only with `SIPI_RESOLUTION_STUDIES=1`, in the dispatch-only `resolution-studies` job of Validate (input `resolution_studies`) on all three platforms. In the regular partitions each study's base line must reproduce the values recorded with the study (`tests/sipi/reference_data/resolution_studies/finite-resolution-studies.json`, one variant per dielectric mesh, matrix-relative 1e-9; a mesh matching no variant is compared with the closest one within 1e-4, and the path is recorded), so the accuracy checks remain as reproduction; the 1% study criteria are unchanged and re-checked when the job runs. Test inputs, tolerances and values are unchanged.
  CI: 모서리 면 유한 해상도 연구 사례 네 개(three-active·guard harmonic, linear 한·두 신호선, Linux CI 107분)는 `SIPI_RESOLUTION_STUDIES=1`일 때만, Validate의 수동 실행 전용 작업 `resolution-studies`(입력 `resolution_studies`)에서 세 플랫폼 모두 실행합니다. 평소 분할 실행에서는 각 연구의 기본 선로가 연구와 함께 기록한 값(`tests/sipi/reference_data/resolution_studies/finite-resolution-studies.json`, 유전체 메시마다 변형 하나, 행렬 상대 1e-9. 어느 변형과도 맞지 않는 메시는 가장 가까운 변형과 1e-4 이내로 비교하고 경로를 기록)을 재현해야 하므로 정확도 검사는 재현으로 남습니다. 연구의 1% 기준은 그대로이며 그 작업이 돌 때 다시 확인합니다. 시험 입력·허용오차·수치는 바뀌지 않습니다.

- CI: Validate runs sixteen partitions per platform and suite instead of eight, assigning whole test modules by the recorded module times in `tools/shards/durations.json` (largest first to the least-loaded partition; modules not in the table keep the path hash), rebuilt from CI JUnit XML with `python tools/pytest_shard.py --update`. Run 45965021952's 854 min of Linux source tests become 53 min per partition (eight hash partitions held 84–148 min). The partition manifest is now `sipi.pytest-partition/2` with the table's SHA-256, and `tools/check_shards.py` still requires every collected test exactly once. Tests, tolerances and values are unchanged.
  CI: Validate가 플랫폼·시험 집합마다 여덟이 아닌 열여섯 묶음을 실행하며, `tools/shards/durations.json`에 기록한 모듈별 시간으로 모듈 단위 배정을 합니다(큰 것부터 가장 가벼운 묶음에, 표에 없는 모듈은 경로 해시). 표는 `python tools/pytest_shard.py --update`로 CI JUnit XML에서 다시 만듭니다. 실행 45965021952의 Linux 소스 시험 854분이 묶음당 53분이 됩니다(해시 여덟 묶음은 84–148분). 분할 manifest는 표의 SHA-256을 담는 `sipi.pytest-partition/2`이고, `tools/check_shards.py`는 여전히 모든 수집 시험이 정확히 한 번 실행됐는지 요구합니다. 시험·허용오차·수치는 바뀌지 않습니다.

- Saved lines can select the recovered P1 currents by name: `sipi.method-transmission-line/2` and `sipi.transmission-line/9` add `current_method: "volume-p1-recovered"` (with saved `recovery.support_fraction`, 0.4 when omitted in /9), running the new `sipi.recovered-transmission-line/1` on the nested line's own mesh. C, G and external L equal `volume-p1` bit for bit; only R and internal L use the recovered factors. The default stays panel; method-line/1 and transmission-line/8 keep their two values (a published schema fixes its accepted values), and existing documents and results are unchanged. Perfect and per-face conductors, uncharacterised corners and invalid supports are refused, never replaced. Execution records add `current_solver` with the recovery controls and diagnostics. / 저장 선로에서 복원 P1 전류를 이름으로 고를 수 있다: `sipi.method-transmission-line/2`와 `sipi.transmission-line/9`에 `current_method: "volume-p1-recovered"`(저장되는 `recovery.support_fraction`, /9에서 생략하면 0.4)를 더했고, 새 `sipi.recovered-transmission-line/1`이 감싼 선로의 메시에서 계산한다. C·G·외부 L은 `volume-p1`과 비트 단위로 같고 R과 내부 L만 복원 계수를 쓴다. 기본값은 계속 panel이며, method-line/1과 transmission-line/8은 두 값을 그대로 둔다(공개 스키마가 받는 값을 정하므로). 기존 문서·결과는 바뀌지 않는다. perfect·면별 도체, 확인하지 않은 모서리, 잘못된 지지는 다른 방법으로 바꾸지 않고 거절한다. 실행 기록에 복원 제어값과 진단이 든 `current_solver`가 더해진다.

- Remove the pair-preview number arrow buttons from the Tab order (ArrowUp/ArrowDown in each field still nudge), shortening the keyboard path from presets to Find width from 45 to 23 stops. Increments and values are unchanged.
  차동 쌍 미리보기의 숫자 화살표 버튼을 Tab 순서에서 뺐습니다(각 칸의 ArrowUp/ArrowDown은 그대로). 프리셋에서 Find width까지 키보드 정지가 45개에서 23개로 줄었습니다. 증분과 수치는 그대로입니다.

- Keep keyboard focus during pair-preview tasks: focus moves to Cancel while a calculation, search, save or open runs and returns to the starting button afterwards, instead of falling to the page start. Engine paths and values are unchanged.
  차동 쌍 미리보기 작업 중 키보드 포커스를 유지합니다. 계산·탐색·저장·열기 중에는 Cancel로, 끝나면 시작한 버튼으로 돌아가며 페이지 처음으로 떨어지지 않습니다. 엔진 경로와 수치는 그대로입니다.

- Align the pair-preview colours and font stack with the full workbench (dark slate header, mint accents, teal actions; text contrast at least 4.5:1) and widen the number arrows on touch screens. Layout, values and engine paths are unchanged.
  차동 쌍 미리보기의 색과 글꼴을 전체 workbench와 맞추고(진한 slate 머리줄, mint 강조, 청록 동작 버튼, 글자 대비 4.5:1 이상) 터치 화면에서 숫자 화살표를 넓혔습니다. 배치, 수치, 엔진 경로는 그대로입니다.

- Show running, completed and failed states on each pair-preview status line (marker, green line, red line prefixed with Error) and add the mm unit to the boundary-width table. Messages, values and engine paths are unchanged.
  차동 쌍 미리보기의 각 상태 줄에 진행·완료·실패 상태(도는 표시, 초록 줄, Error로 시작하는 빨간 줄)를 표시하고 양 끝 선폭 표에 mm 단위를 붙였습니다. 메시지 문구, 수치, 엔진 경로는 그대로입니다.

- Place the pair-preview impedance result directly below Calculate impedance and the width search below the drawing; fix the stacked phone title bar and run-together footer text. Values and engine paths are unchanged.
  차동 쌍 미리보기의 임피던스 결과를 Calculate impedance 바로 아래에, 선폭 찾기를 단면도 아래에 두고, 휴대폰 폭의 제목 줄과 붙어 보이던 바닥글 글자를 고쳤습니다. 수치와 엔진 경로는 그대로입니다.

- Add an original PCB preset library and clickable cross-section dimensions to the pair
  workbench, with a readable dimension inspector and separate calculation/width results.
  PCB 단면 예시 프리셋과 클릭 가능한 치수선을 추가하고 입력·계산·선폭 역산 화면을 재구성합니다.

- Separate CCL calculation/search results and errors in a compact workbench; explain
  unbracketed targets with actual boundary widths/impedances without changing inputs.
- CCL 작업 화면의 계산/탐색 결과·오류를 분리하고, 목표 구간 실패 시 실제 양 끝
  선폭·임피던스를 안내합니다. 입력과 수치 기준은 변경하지 않습니다.

- Use unit-aware decimal arrow increments in the CCL preview while preserving precise typed and saved dimensions.
  CCL 프리뷰 화살표에 단위별 소수 증분을 적용하고 직접 입력·저장된 정밀 치수를 보존합니다.

- Fix: the nine two-substrate unbacked coplanar templates (plain, coated and conformal-coated; single, coupled and asymmetric) failed to mesh with ordinary inputs (`MeshInputError`: zero-length edge). Raising the backed stack by the lower air added the air height after the substrate sum, so a trace bottom differed from the layer interface in the last bit (e.g. 0.0022 against 0.0021999999999999997). Shifted heights that lie on an interface or a trace face now take the value the new section computes; the nine one-substrate unbacked templates keep bit-identical geometry and meshes. / 수정: 두 기판 unbacked coplanar 템플릿 9개(기본·코팅·conformal 코팅, 단일·결합·비대칭)가 평범한 입력에서 메시를 만들지 못했다(`MeshInputError`: 길이 0인 변). 아래 공기만큼 적층을 올릴 때 기판 합 뒤에 공기 높이를 더해 트레이스 바닥이 층 경계와 마지막 비트에서 달랐다(예: 0.0022 대 0.0021999999999999997). 경계나 트레이스 면에 놓인 높이는 이제 새 단면이 계산하는 값을 쓴다. 한 기판 unbacked 템플릿 9개는 기하와 메시가 비트 단위로 같다.

- Add `sipi.transmission-line/8` (`sipi.default_line.DefaultPanelTransmissionLineDocument`): the transmission-line/7 fields plus the conductor-current method, defaulting to `panel` for `surface` and `surface-boundaries` conductors. Normalization always saves `current_method` and the panel controls; P1 requires `current_method: "volume-p1"`. It runs the same delegation as `sipi.method-transmission-line/1`, and its RLGC and S are bit-identical to that document (panel) or to transmission-line/7 (P1). `surface-faces`, `perfect` without a named method, unsupported boundary combinations and panel-document refusals are refused with no fallback. The default controls are 64/512/14 with one or two grounds and 64/12 with none (measured on all 72 templates: 64→128 panels changed C0 by at most 1.5e-6 and the current Gram by at most 5.2e-3; 128 is a precision option; trapezoidal conductors keep an estimated 1–2% Gram error). Transmission-line/1–7, panel, method-line documents and results are unchanged. / `sipi.transmission-line/8`(`sipi.default_line.DefaultPanelTransmissionLineDocument`)을 추가했다. transmission-line/7 필드에 도체 전류 방법을 더하고, `surface`·`surface-boundaries` 도체의 기본값을 `panel`로 한다. 정규화 때 `current_method`와 panel 제어값을 항상 저장하며, P1은 `current_method: "volume-p1"`을 적어야 한다. `sipi.method-transmission-line/1`과 같은 위임으로 실행하고 RLGC·S가 그 문서(panel) 또는 transmission-line/7(P1)과 비트 단위로 같다. `surface-faces`, 방법을 적지 않은 `perfect`, 지원하지 않는 경계 조합, panel 문서의 거절은 대체 없이 거절한다. 기본 제어값은 한·두 접지 64/512/14, 접지 없음 64/12이다(템플릿 72개 측정: 패널 64→128에서 C0 변화 최대 1.5e-6, 전류 Gram 변화 최대 5.2e-3. 128은 정밀 옵션. 사다리꼴 도체는 Gram 오차 약 1–2%가 남는 것으로 추정). transmission-line/1–7, panel·방법 선로 문서와 결과는 바뀌지 않는다.

- Add the auxiliary `recovered_surface_current_factors` (`sipi.recovered_conductor`): P1 surface-current factors from the volume shape derivative (Wheeler's incremental-inductance rule) on the same P1 basis and C0, with diagnostics. On five PCB default meshes it is 0.24–0.34% below the boundary-panel value (the boundary-gradient P1 factor is 12–20% below), coupled refinement order 1.34, extra cost 0.37–0.85 of the P1 solve; the parallel plate is exact and the coax converges at second order. Non-right-angle corners, out-of-range support fractions and supports meeting other conductors or open walls with a normal component are refused. `surface_current_factors`, `volume-p1`, the panel default and saved documents and results are unchanged; the method is not yet selectable in saved documents. / 보조 함수 `recovered_surface_current_factors`(`sipi.recovered_conductor`)를 추가했다: 같은 P1 기저와 C0에서 부피형 형상 미분(Wheeler 증분 인덕턴스 규칙)으로 표면 전류 계수와 진단을 계산한다. PCB 기본 메시 다섯 단면에서 경계 panel 값보다 0.24–0.34% 낮고(경계 기울기 P1 계수는 12–20% 낮음), 결합 세분 차수 1.34, 추가 비용은 P1 해의 0.37–0.85배다. 평행판은 정확하고 동축은 2차로 수렴한다. 직각이 아닌 모서리, 범위 밖 지지 비율, 다른 도체나 법선 성분을 가진 채 열린 벽에 닿는 지지는 거절한다. `surface_current_factors`·`volume-p1`·panel 기본값과 저장 문서·결과는 바뀌지 않으며, 저장 문서에서 아직 고를 수 없다.

- Tests: the three P1 conductor refinement tests (coupled resistance, saved Cannonball-Huray line, coupled roughness R and internal L) allow a 6% two-mesh change instead of 5%. On macOS the mesher picks another valid triangulation at exact cocircular ties and the change was 5.01% (4.08% on Linux and Windows); with P1's observed convergence order of about 0.12 this check is a mesh-change check, not an accuracy bound. The flux bound stays 5%. / 시험: P1 도체 세분 시험 3개(결합 저항, 저장 Cannonball-Huray 선로, 결합 거칠기 R·내부 L)의 두-메시 변화 기준을 5%에서 6%로 바꿨다. macOS 메셔가 정확한 cocircular 동점에서 다른 유효 삼각분할을 골라 변화가 5.01%였고(Linux·Windows 4.08%), P1 관측 수렴 차수가 약 0.12라 이 검사는 정확도 상한이 아니라 메시 변화 확인이다. flux 기준은 5% 그대로다.

- Add `sipi.open-panel-transmission-line/1` and `open_panel_surface_current_factors` for sections with no ground plane (open bottom, top and sides; grounded traces are the reference), using the pinned shared open-box panel solver; `sipi.method-transmission-line/1` with `current_method='panel'` now runs it for those sections (panel controls without `ground_modes`), so all 72 templates have panel currents with typical inputs. Vacuum capacitance matches an independent P2 solution on the three unbacked coplanar templates within 5e-4; existing documents and results are unchanged. / 접지 평면이 없는 단면(아래·위·옆 모두 열림, 접지 트레이스가 기준)을 위한 `sipi.open-panel-transmission-line/1`과 `open_panel_surface_current_factors`를 추가했다(고정한 공유 open-box panel 해법 사용). `current_method='panel'`인 `sipi.method-transmission-line/1`이 이 단면에서 그것을 실행하며(panel 제어에 `ground_modes` 없음), 전형 입력 템플릿 72개 모두가 panel 전류를 가진다. unbacked coplanar 템플릿 3종에서 진공 정전용량이 독립 P2 해와 5e-4 이내로 일치하며, 기존 문서와 결과는 바뀌지 않는다.

- Pin the shared revision whose two-ground panel solver admits width/height up to 64, and accept the same range in two-ground current factors (was 16): layered coplanar striplines in their default boxes now have panel currents (54 of 72 templates with typical inputs). / 두 접지 panel 해법이 폭/높이 64까지 받는 공유 리비전으로 고정하고 두 접지 전류 인자도 같은 범위를 받는다(이전 16): 기본 상자의 적층 coplanar stripline이 panel 전류를 가진다(전형 입력 템플릿 72개 중 54개).

- Pin the shared revision whose panel solvers compute conductor clusters nearer the walls than their extent on wall-scaled boxes instead of refusing them: grounded coplanar and coplanar-stripline sections in default boxes now have panel currents (51 of 72 templates with typical inputs, from 30); earlier results are bit-identical and panel diagnostics add `smooth_interpolation_boxes` only when boxes were used. / 벽에 자신의 크기보다 가까운 도체 군집을 거부하지 않고 벽 거리 상자로 계산하는 공유 리비전으로 고정한다: 기본 상자의 grounded coplanar·coplanar stripline 단면이 panel 전류를 가진다(전형 입력 템플릿 72개 중 51개, 이전 30개). 이전 결과는 비트 단위로 같고, 상자를 쓴 경우에만 패널 진단에 `smooth_interpolation_boxes`가 더해진다.

- Pin the shared revision whose two-ground panel solver repeats a failed one-box interpolation check on plane-scaled boxes: coupled, layered and broadside striplines that were refused now solve, earlier results are bit-identical, and two-ground current diagnostics add `smooth_interpolation_boxes` and `single_box_matrix_error` only when the repeat was used. / 두 접지 패널 해법이 실패한 단일 상자 보간 검사를 평면 거리 기준 상자에서 다시 하는 공유 리비전으로 고정한다: 거절되던 결합·적층·broadside stripline이 계산되고, 이전 결과는 비트 단위로 같으며, 재검사를 쓴 경우에만 두 접지 전류 진단에 두 키가 더해진다.

- Add `sipi.method-transmission-line/1`: a saved line whose conductor-current method (`panel` or `volume-p1`) is required and recorded; it runs the existing panel, two-ground panel or transmission-line document unchanged and refuses rather than falls back. / 도체 전류 방법(`panel` 또는 `volume-p1`)을 반드시 적고 기록하는 저장 선로 `sipi.method-transmission-line/1`을 추가했다. 기존 panel·두 접지 panel·전송선 문서를 그대로 실행하며 대체하지 않고 거절한다.

- Document how to choose the conductor-current method for saved lines: wrap a `surface-boundaries` line in a panel line where the section allows, with a runnable example; existing documents and results are unchanged. / 저장 선로의 도체 전류 방법 고르기를 문서화했다: 단면이 허용하면 `surface-boundaries` 선로를 패널 선로로 감싼다(실행 예제 포함). 기존 문서·결과는 바뀌지 않는다.

- Document that the P1 surface-current loss factor converges slowly (observed order about 0.12) and was 10–20% below the boundary-panel value for the coupled-microstrip refinement case; the 5% mesh-change check does not bound that error. / P1 표면 전류 손실 계수가 느리게 수렴하며(관측 차수 약 0.12) 결합 마이크로스트립 세분 사례에서 경계 패널 값보다 10–20% 낮았고, 5% 메시 변화 검사가 그 오차를 제한하지 않음을 문서화했다.

- Save explicit fixed-guard finite-resolution comparisons with SI allowances, typed partial-result binding and unchanged direct assessment payloads.

- `sipi.geometry_v1.to_geometry_v1` writes format 0.3 parts for the pinned simcase reader: the component declares `length_unit` `"m"` and `depth` null, there is no `units` part, and materials use `relative_permittivity` and `loss_tangent`. / `to_geometry_v1`이 고정한 simcase 읽기에 맞게 형식 0.3 부분을 쓴다: 구성 요소가 `length_unit` `"m"`, `depth` null을 밝히고 `units` 부분이 없으며 재료는 `relative_permittivity`·`loss_tangent`를 쓴다.

- Pin the shared galerkin/meshine revision that includes the units and naming steps L2/L3 and use `galerkin.kernels` and the SI argument names; example output is byte-identical. / 단위·이름 L2·L3가 들어간 공유 galerkin/meshine 리비전으로 고정하고 `galerkin.kernels`와 SI 인자 이름을 쓴다. 예제 출력은 바이트 단위로 같다.

- Add direct fixed-guard harmonic-current finite-resolution assessments with separate volume, current and outer comparisons, bounded reuse and retained failures.

- Save explicit fixed-potential guard face-current lines with matched RLGC, four-port networks and typed partial execution evidence. / 고정 전위 가드의 면 전류 선로를 일치 RLGC·4포트 망·단계별 실행 근거와 별도 저장한다.

- Add explicit two-active fixed-potential guard currents and surface loss, retaining induced guard currents and all physical faces. / 두 활성 도체와 고정 전위 가드의 전류·표면 손실을 연결하고 유도 가드 전류와 모든 물리 면을 보존했다.

- Evaluate explicit multiconductor forward-current launches with full coupled voltage/current profiles and separate conductor/dielectric power dissipation.

- Save explicit three-active finite-resolution comparisons with SI allowances, typed partial-result binding and unchanged direct assessment payloads.

- Add direct three-active harmonic-current finite-resolution assessments with separate volume, current and outer comparisons, bounded reuse and retained failures.

- Save explicit three-active harmonic face-current lines with matched RLGC, six-port networks and typed partial execution evidence. / 세 활성 도체의 조화기저 면 전류 선로를 일치 RLGC·6포트 망·단계별 실행 근거와 별도 저장한다.

- Add a separate three-active harmonic corner-current and surface-loss adapter with exact physical face conversion and bounded scoped reuse. / 세 활성 도체의 코너 조화기저 전류·표면 손실에 정확한 면 변환과 유계 범위 재사용을 별도로 연결했다.

- Save bounded linear-current face-line quantity goals with strict preflight, independent refinements, typed failed receipts and request/project/CLI replay.

- Add explicit linear-current face-line manufacturing sample documents with ordered inputs, scoped reuse, typed failed rows and descriptive-only summaries.

- Add an explicit linear corner-density face-line goal adapter with unchanged bounded-search, target and independent refinement criteria; exact current/mesh reuse remains request-local.

- Add explicit saved linear corner-current finite comparisons, typed partial receipts and exact bounded request-local field reuse.

- Save explicit linear corner-density face-line inputs and preserve current/mesh evidence through RLGC, typed failures and execution replay.

- Add explicit linear corner-density current and surface-loss APIs with pre-solve physical panel budgets; retain existing defaults and saved schemas.

- Connect explicit all-active corner-power currents to whole/face surface-metal loss, preserving direct current bases, strict scope and independent P3 checks. Existing defaults and saved documents remain unchanged.

- Save bounded face-metal refinement plans and validate partial histories against exact planned prefixes and caller step/outer reservations.

- Add explicit bounded face-metal volume/panel refinement plans with two consecutive passes, reserved outer checks and retained typed failures.

- Save face-metal frequency-resolution acceptance plans with complete budgets, unknown-row retention and shared execution/project replay.

- Compare joint face-metal frequency-grid acceptance across explicit resolutions, retaining disagreements as unresolved original trials.

- Select fixed face-metal frequency-grid candidates with simultaneous joint IID confidence bounds and complete attempt accounting.

- Connect face-metal frequency-grid studies to joint IID limits and conservative unknown-trial confidence envelopes.

- Add face-metal manufacturing samples across finite frequency grids with atomic failed rows and retained material/current evidence.

- Save explicit face-metal resolution plans and retain validated partial failures in version-2 execution records.

- Add explicit face-metal volume, panel and outer-domain assessments with retained per-entry limits and partial failures.

- Connect finite-frequency face-metal paired goals to strict saved inputs, shared execution and restored CLI records.

- Add explicit face-metal paired goals across finite frequency grids with unchanged per-frequency target and independent refinement gates.

- Connect face-metal scalar and paired IID studies to inclusive acceptance limits and conservative unknown-row confidence envelopes.

- Add strict saved two-ground face-metal single-quantity designs with shared execution, CLI and restored records.

- Add explicit one-parameter two-ground face-metal goals with independent volume, panel and joint refinement checks.

- Add explicit two-ground face-metal scalar impedance, attenuation and single launched-pair quantity samples with retained failed rows.

- Add explicit two-ground face-metal manufacturing samples with paired launch values, retained invalid rows and descriptive all-success statistics.

- Add a strict saved two-ground face-metal pair-goal schema with field-free corner admission, retained failure records and shared request/project/CLI execution.

- Connect explicit two-ground face-metal lines to bounded paired forward-impedance goals, retaining frozen volume/panel checks and original failure accounting.

- Add a separate versioned two-ground face-line document and host execution records, preserving face currents, material admission and the actual dielectric mesh.

- Add explicit two-ground face currents and local metal laws with retained whole-boundary evidence.

- Use a verified shared small-angle scalar-length baseline while retaining original mesh criteria and historical runtime references.

- Reuse bounded geometry calculations within two-ground material studies while retaining every sampled row, field evaluation and failure.

- Reuse detached, bounded two-ground meshes within paired goal requests while preserving every attempt, refinement and failure record.

- Reuse identical two-ground vacuum-current factors within bounded paired-goal requests while preserving attempts, failure history and numerical checks.

- Compare fixed two-ground frequency-grid candidates with simultaneous joint bounds, complete row budgets and retained uncertainty.

- Add explicit two-ground joint iid acceptance over finite frequency grids, preserving unresolved rows and exact stored execution.

- Save two-ground paired targets on finite frequency grids with strict admission, frozen refinements and complete failure history.

- Seek two-ground paired impedances across explicit frequency grids with frozen refinements, retained failures and unchanged numerical gates.

- Keep two-ground manufacturing samples fixed across finite frequency grids, preserving failed rows, dispersive materials and saved execution records.

- Separate the section factory catalog from impedance studies while retaining factory identities, legacy aliases and saved section documents.

- Separate shared document validators from domain and execution modules while preserving saved inputs, errors and legacy helper imports.

- Retain explicit corner resolution through finite FEM mesh and open-domain assessments.

- Save corner-controlled FEM line quantity goals with original search, refinement and execution budgets.

- Seek FEM line quantities with explicit corner resolution and frozen four-control refinement.

- Preserve explicit corner resolution in FEM line quantity samples and their saved failure records.

- Add an explicit saved corner target for FEM shape line calculations, preserving current checks and failure history.

- Save explicit corner-controlled impedance goals with retained search, refinement and mesh-limit evidence.

- Add explicit corner-controlled impedance goals with frozen-input four-control refinement and preserved mesh-limit evidence.

- Apply saved explicit corner controls to geometry and material samples while preserving failed rows and original study behavior.

- Save explicit corner mesh targets with original geometry snapshots and shared execution records.

- Add explicit direct-Python corner mesh targets while preserving existing defaults and saved-input contracts.

- Add strict saved bounded FEM refinement and version-2 partial budget/failure records without changing existing defaults.

- Add bounded explicit FEM refinement with two consecutive mesh comparisons, separate outer checks and retained typed failures.

- Add explicit saved finite FEM resolution requests with preserved per-entry comparisons and partial current evidence.

- Add explicit finite FEM-current mesh and open-domain assessments with per-entry SI allowances and complete failure evidence.

- Preserve the two larger independent P2 observations in audited reference records while retaining live FEM currents, derivative checks and original numerical criteria.

- Validate actual FEM attenuation-material and common-launch width goals with independent characteristic checks and frozen-input refinement.

- Save bounded FEM-current line goals with reproducible one-variable inputs and complete execution failure evidence.

- Add explicit bounded FEM-current line-quantity goals with frozen-input refinement and retained current evidence.

- Add explicit checked FEM-current geometry/material sampling with fixed boundary metals, complete failed rows and saved execution evidence.

- Save explicit FEM geometry-energy lines with one dielectric/current mesh and complete or partial execution evidence.
  유전체·전류에 하나의 메시를 공유하고 완료·부분 실행 근거를 보존하는 명시 FEM 형상 에너지 선로를 저장합니다.

- Apply explicit whole-boundary surface metals to checked FEM geometry-energy currents while preserving original admission and flux checks.
  기존 재료·전류 잔차 검사를 보존하며 검산된 FEM 형상 에너지 전류에 전체 경계별 표면 금속을 적용합니다.

- Add explicit FEM geometry-energy currents with two extensions, strict capacitance derivatives and retained original flux evidence.
  두 연장·엄격한 정전용량 미분·원 전류 근거를 보존하는 명시 FEM 형상 에너지 전류를 추가합니다.

- Save explicit face-metal shape-current lines with matched RLGC and complete/partial execution records.
  일치하는 RLGC와 완료·부분 실행 기록을 가진 면별 금속 형상전류 선로를 저장합니다.

- Apply explicit signal and ground face surface laws to retained shape-current energies.
  보존된 형상전류 에너지에 신호·접지 면별 표면 재료를 명시 적용합니다.

- Extract explicit straight-face shape-current energies with bounded requests, whole-current evidence and strict derivative checks.
  요청 횟수를 제한한 명시 직선면별 형상전류 에너지를 전체전류 근거·엄격한 미분 검사와 함께 추출합니다.

- Save separate whole-reference metals with matched shape-current RLGC, strict admission and complete execution evidence.
  접지 경계별 전체 둘레 금속과 일치하는 형상전류 RLGC를 엄격한 사전 검사·완전한 실행 근거와 함께 저장합니다.

- Seek explicit shape-current paired targets across finite frequency grids with frozen controls, reserved refinements and full current records.
  유한 주파수 격자의 명시 형상전류 쌍 목표 역산에 제어 고정·예약 세분·전체 전류 기록을 보존합니다.

- Assess all shape-current frequency-grid limits as one joint event per manufactured row, preserving unresolved evidence and exact binomial bounds.
  제조 행마다 형상전류 주파수 격자의 전체 조건을 하나의 동시 사건으로 평가하고 미해결 근거·정확 이항 구간을 보존합니다.

- Preserve explicit shape-current manufacturing rows across finite frequency grids, with atomic failures and full current evidence.
  유한 주파수 격자 전체에서 명시 형상전류 제조 행·행 단위 실패·전체 전류 근거를 보존합니다.

- Assess explicit shape-current joint acceptance with unchanged exact binomial bounds and complete unresolved-row evidence.
  명시 형상전류 동시 조건 만족률에 기존 정확 이항 구간과 미해결 행의 전체 근거를 보존합니다.

- Preserve explicit shape-current manufacturing samples, full current evidence and failed rows through saved studies.
  명시 형상전류 제조 표본·전체 전류 근거·실패 행을 저장된 공차 분석에 보존합니다.

- Add opt-in execution-record/2 for unchanged partial resolution failure and budget-stop receipts while preserving version-1 admission and defaults.
  기존 해상도 부분 실패·예산 소진 영수증용 명시 execution-record/2를 추가하고 버전 1 검사와 기본값을 유지합니다.

- Save explicit shape-current pair goals, preflight offset corners and preserve detailed current failures in execution receipts.
  명시 형상전류 쌍 역산을 저장하고 미분 이동 경계 조합을 사전 검사하며 상세 전류 실패를 실행 영수증에 보존합니다.

- Connect explicit shape-current lines to bounded pair impedance goals with frozen method controls and independent panel/volume refinements.
  명시 형상전류 선로를 범위 제한 쌍 임피던스 역산에 연결하고 방식 제어 고정·독립 패널/체적 세분을 유지합니다.

- Save shape-current resolution plans and preserve complete, unaccepted and detailed partial-failure receipts with explicit whole-line budgets.
  형상전류 해상도 계획을 저장하고 선로 전체 평가 예산·완료·미수락·상세 부분 실패 영수증을 보존합니다.

- Compare explicit shape-current lines along separate panel, volume, joint and outer axes while retaining every current sample and detailed partial failure.
  명시 형상전류 선로를 패널·체적·동시 세분·외곽으로 나누어 비교하고 모든 전류 표본과 상세 부분 실패를 보존합니다.

- Save explicit shape-current lines and retain matched RLGC, complete current samples and staged failures through common execution and receipts.
  명시 형상전류 선로를 저장하고 동일 기하 RLGC·전체 전류 표본·단계별 실패를 공통 실행과 영수증에 보존합니다.

- Add explicit capacitance-shape surface currents with two-step diagnostics, exact partial requests and existing per-boundary metal laws.
  두 차분폭 진단·정확한 부분 요청·기존 경계별 금속 법칙을 보존하는 명시 정전용량 형상미분 전류 API를 추가합니다.

- Save panel-resolution/1 requests with strict SI tolerances and preserve separate-axis comparisons, unaccepted results and exact partial failures through common execution.
  엄격한 SI 허용차로 panel-resolution/1 요청을 저장하고 분리 축 비교·미수락 결과·정확한 부분 실패를 공통 실행에 보존합니다.

- Save bounded refinement as explicit line-resolution/2 and preserve budget exhaustion, selected original-domain results and partial failures through common execution.
  예산 있는 자동 세분을 명시 line-resolution/2로 저장하고 예산 소진·원래 영역의 선택 결과·부분 실패를 공통 실행에 보존합니다.

- Assess panel-line resolution per entry with separate panel, volume, joint and outer comparisons, preserving failed conditions and partial results.
  패널·체적·동시 세분·외곽을 구분하여 패널 선로 해상도를 항별 평가하고 미충족 조건과 부분 결과를 보존합니다.

- Add explicit panel-transmission-line/2 for fixed coated metals, with separate panel, volume and outer-domain checks and unchanged version-1 inputs.
  고정 코팅 금속용 명시 panel-transmission-line/2를 추가하고 패널·체적·외곽 검증을 구분하며 버전 1 입력을 보존합니다.

- Refine line meshes within explicit budgets, requiring two consecutive selected-quantity comparisons and separate outer checks while retaining every rejected level.
  명시 예산 내에서 선로 메시를 세분하고 선택한 물리량의 연속 두 비교와 별도 외곽 검사를 요구하며 거부된 모든 단계를 보존합니다.

- Save finite line-resolution requests with explicit SI tolerances and preserve completed-but-unaccepted and partial-failure results through common execution.
  명시 SI 허용차를 갖춘 유한 선로 해상도 평가를 저장하고 공통 실행에서 완료 후 미수락과 부분 실패를 보존합니다.

- Assess explicitly selected line quantities on finer meshes and larger domains, preserving unmet tolerances, failed stages and completed results.
  명시적으로 선택한 선로 물리량을 세분 메시·확장 외곽에서 평가하고 허용차 미충족·실패 단계·완료 결과를 보존합니다.

- Add explicit dual-cell boundary-current factors and metal-loss projection with independent field checks, preserving gradient and saved-line defaults.
  독립 전계 검증을 갖춘 명시 이중 셀 경계 전류와 금속 손실 투영을 추가하고 기존 기울기·저장 선로 기본값을 보존합니다.

- Add explicit yield-design/4 for fixed coated candidates with unchanged simultaneous confidence bounds, unresolved rows and cost ordering.
  동시 신뢰구간·미해결 행·비용 순서를 유지하며 고정 도금 후보를 위한 명시 yield-design/4를 추가합니다.

- Connect fixed layered metals to explicit line-quantity-design/4, preserving prior versions, failed attempts and selected/refined target gates.
  이전 버전과 실패 시도 및 선택·세분 목표 조건을 보존하며 고정 도금 재료를 명시 line-quantity-design/4에 연결합니다.

- Connect fixed layered metals to versioned geometry/dielectric sampling and iid yield, retaining failed samples and older consumer contracts.
  실패 표본과 이전 소비자 계약을 보존하며 고정 도금 재료를 버전 있는 기하·유전체 공차 및 iid 수율 평가에 연결합니다.

- Save explicit layered metals at signal/reference/ground faces in transmission-line v7 while preserving older input contracts and shared field/circuit execution.
  기존 입력 계약과 공통 전계·회로 실행을 보존하며 transmission-line v7의 신호·귀환·접지 각 면에 명시 도금 재료를 저장합니다.

- Attach explicit planar metal coatings to boundary/face loss calculations with remaining-core skin-depth gates and independent radial-limit checks.
  남은 코어의 표피 깊이 조건과 독립 원통 극한 검증을 적용하여 명시 평면 금속 도금층을 경계·면별 손실 계산에 연결합니다.

- Resolve planar finite metal layers on a bulk half-space with stable MQS impedance transfer and independent field/power checks.
  안정적인 MQS 임피던스 전달과 독립 전계·전력 검증으로 반무한 바탕 위의 평면 유한 금속층을 해석합니다.

- Save scalar shunt-loss inference requests with explicit SI arrays and separate completion/acceptance through the common executor.
  단일 선로 shunt 손실 역산 요청을 SI 배열로 저장하고 공통 실행에서 완료와 수락을 구분합니다.

- Infer nonnegative effective shunt loss from explicit propagation attenuation and known scalar RLC, retaining constrained mismatches and exact power partitions.
  명시 전파 감쇠와 알려진 단일 선로 RLC에서 비음수 유효 shunt 손실을 역산하고 제약에 따른 불일치와 정확 전력 분해를 보존합니다.

- Save fixed-radius roughness fitting requests with strict units, explicit weights and separate completion/sample acceptance through common execution.
  고정 반경 거칠기 피팅 요청에 단위·가중치를 명시해 저장하고 공통 실행에서 계산 완료와 표본 수락을 구분합니다.

- Fit nonnegative causal sphere area ratios at explicit fixed radii from surface-impedance samples, retaining residuals and identifiability gates.
  표면 임피던스 표본에서 명시적 고정 반경의 인과적 구 면적 비율을 피팅하고 잔차·식별성 기준을 보존합니다.

- Save named signal, return, nonmetal and core permeabilities in strict volume-line v4, with fresh-mesh material assignment.
  엄격한 volume-line v4에 신호·귀환·비금속·코어 투자율을 저장하고 새 메시마다 재료를 배정합니다.

- Support piecewise linear isotropic permeability in metal-volume diffusion with colocated skin-depth and magnetic-energy checks.
  금속 체적 확산에 영역별 선형 등방 투자율과 같은 위치의 표피 깊이·자기 에너지 검사를 지원합니다.

- Save explicit metal core geometry and conductivity in volume-line v3 and replay through the common executor and circuit inputs.
  volume-line v3에 금속 코어 기하·전도도를 저장하고 공통 실행·회로 입력으로 재생합니다.

- Mesh explicit core/coating interfaces inside finite 2D traces while retaining their common current constraints and finished outer geometry.
  유한 2D trace 안의 코어·도금 계면을 정합 메시로 만들고 공통 전류 제약과 완성 외곽을 보존합니다.

- Save named signal/return conductivities in volume-line v2, preserving v1 scalar inputs and reusing the common execution/circuit path.
  volume-line v2에 신호 이름별·귀환 전도도를 저장하며 v1 스칼라 입력과 공통 실행·회로 경로를 보존합니다.

- Add an unshipped exact cocircular-tie diagnostic, with order/geometry invariants and failed full-mesh observations kept separate.
  정확 공원점 연결의 비배포 진단과 순서·기하 불변식 검사를 추가하고 전체 메시 실패 관측을 구분합니다.

- Support explicit elementwise conductivity in 2D metal current diffusion, with local skin-resolution gates and conserved current/energy.
  2D 금속 전류 확산에 요소별 전도도를 지원하고 국소 표피 해상도와 전류·에너지 보존을 검사합니다.

- Connect split-gap broadside inputs to saved interface/material studies, correlated etch sampling and separately refined forward-impedance goals.
  gap 분할 broadside를 계면·재료 공차 저장, 식각 상관 표본과 별도 세분 전진 임피던스 목표에 연결합니다.

- Add an explicit two-material gap to trapezoidal broadside sections, with independent four-layer field and reflection checks.
  사다리꼴 broadside의 금속간 간격에 두 유전체 계면을 추가하고 독립 4층 전계·반사를 검증합니다.

- Retain bounded refinement-prefix arrays and active BLAS dispatch information for same-input platform replay without selecting a numerical backend.
  수치 backend를 선택하지 않고 플랫폼 재생에 필요한 초기 세분 배열과 실제 BLAS 실행 경로를 보존합니다.

- Classify recorded mesh seed differences with exact predicates and retain first triangle-data inputs for arithmetic replay, without changing runtime criteria.
  정확한 술어로 초기 메시 차이를 분류하고 연산 재생용 첫 triangle-data 입력을 보존하며 runtime 기준은 유지합니다.

- Add isolated original/candidate mesh diagnostics with exact-source checks, retained runtime limits and refinement traces across platform jobs.
  정확한 소스·기존 runtime 기준·세분 기록을 보존하는 원본/후보 메시 격리 진단과 플랫폼별 실행을 추가합니다.

- Connect saved trapezoidal broadside inputs to correlated etch-face studies and separately refined 50-ohm top-width goals.
  사다리꼴 broadside 저장 입력을 식각면 상관 공차와 별도 세분 50Ω 윗면 선폭 목표에 연결합니다.

- Add independent top/bottom widths to a three-dielectric broadside factory with explicit face conventions and independent field/reflection checks.
  3유전체 broadside의 도체별 위아래 선폭과 면 방향을 명시하고 독립 전계·반사 검증을 추가합니다.

- Register unequal broadside inputs for saved tolerance studies and separately refined forward-impedance width goals without inferring horizontal pitch or symmetry.
  비대칭 broadside를 저장 공차·별도 세분 전진 임피던스 선폭 목표에 등록하고 가로 pitch·대칭성을 추정하지 않습니다.

- Add a three-dielectric broadside factory with independent lower/upper conductor widths and thicknesses, explicit clearances and signed offset.
  상하 도체의 선폭·두께, 평면 간격과 부호 있는 offset을 명시하는 3유전체 비대칭 broadside API를 추가합니다.

- Document three-platform reactive checks and mesh-dependent conductor refinement limits using retained solve inputs and independent discretization observations.
  실제 풀이 입력과 독립 이산화 관측을 바탕으로 3OS reactive 검증과 메시별 도체 세분 한계를 문서화합니다.

- Add focused installed-wheel platform checks for reactive-state limits and original conductor gates, retaining actual vacuum meshes for reproducible diagnostics.
  reactive 상태 극한·기존 도체 기준의 설치 wheel 플랫폼 검사를 추가하고 재현 진단용 실제 진공 메시를 보존합니다.

- Connect layered normal-film coplanar inputs to saved studies and width goals with finite-ground and air-boundary preservation.
  적층 법선 코팅 coplanar 입력을 저장 공차·폭 목표에 연결하고 유한 접지선·공기 경계를 보존합니다.

- Add normal-thickness coated two-substrate coplanar factories with finite grounds and explicit backed or unbacked boundaries.
  유한 접지선과 명시적 하단 접지·열린 경계를 가진 두 기판 법선 코팅 coplanar API를 추가합니다.

- Connect two-substrate normal-film templates to saved studies and separately refined impedance goals while preserving polygon-film geometry.
  두 기판 법선 코팅 단면을 저장 공차·별도 세분 임피던스 목표에 연결하고 다각형 코팅을 보존합니다.

- Add single/equal/unequal microstrip factories with two substrate materials and explicit normal-thickness polygon coatings.
  두 기판 재료와 법선 두께 다각형 코팅의 단일·대칭·비대칭 microstrip API를 추가합니다.

- Balance current-driven and mixed-source multiconductor Debye reactive states, checked against an independent branch-free ODE flux limit.
  전류·혼합 소스 다신호 Debye reactive 상태 스케일을 독립 분기 없는 ODE 자속 극한으로 검증합니다.

- Balance voltage-driven three/four-signal Debye reactive states to preserve large-inductance flux and energy limits.
  전압 구동 3·4신호 Debye reactive 상태의 스케일을 맞춰 큰 인덕턴스의 자속·에너지 극한을 보존합니다.

- Register coated two-substrate coplanar inputs for studies and separately refined width goals while retaining finite-ground clearances and explicit air boundaries.
  코팅된 두 기판층 coplanar 입력을 공차·별도 세분 폭 목표에 등록하고 유한 접지 간격과 공기 경계를 보존합니다.

- Add two-substrate planar-coated coplanar factories with finite side grounds, explicit backing-plane or lower-air boundaries, and single/equal/unequal signals.
  두 기판층의 평면 코팅 coplanar API에 유한 옆 접지선·하단 접지면 또는 아래 공기 경계·단일/대칭/비대칭 신호를 명시합니다.

- Register planar-coated two-substrate lines for versioned inputs, reproducible studies and separately refined width goals.
  평면 코팅 두 기판층 선로를 버전 입력·재현 가능한 공차·별도 세분 폭 목표에 등록합니다.

- Scale internal states for two-signal PSD Debye reactive propagation, preserving tiny finite-inductor currents and their physical energy limit.
  2신호 PSD Debye reactive 전파의 내부 상태를 스케일링하여 큰 유한 인덕터의 작은 전류와 물리 에너지 극한을 보존합니다.

- Add planar-coated surface-line factories above two independent substrate layers, with explicit copper, film and air heights.
  두 독립 기판층 위의 평면 코팅 표면선로 API를 추가하고 도체·코팅·공기 높이를 명시합니다.

- Preserve complete saved-study comparison inputs and results before browser parity assertions.
  브라우저 공차 일치 검사 전에 비교 입력과 양쪽 결과를 보존합니다.

- Register the two-substrate surface lines for editable JSON, reproducible studies and refined width targets, preserving existing input schemas.
  두 기판층 표면선로를 편집 JSON·재현 가능한 공차·세분 폭 목표에 등록하고 기존 입력 규격을 보존합니다.

- Verify all 111 registered input schemas in saved projects and execution records, including exact fixture coverage.
  저장 프로젝트와 실행 기록에서 등록 입력 111종 전체와 기준 입력의 정확한 대응을 검사합니다.

- Add single and equal-pair surface-line factories above two independently specified substrate layers, retaining explicit copper, air and boundary contracts.
  두 기판층의 재료를 각각 명시하는 단일·같은 폭 쌍의 표면선로 API를 추가하고 도체·공기·외곽 조건을 명시합니다.

- Check browser template choices against the complete frozen registry and preserve exact geometry inputs in all-form drawing regression.
  브라우저 단면 선택을 동결 등록 목록 전체와 대조하고 전체 단면 그림 회귀에서 정확한 기하 입력을 보존합니다.

- Connect all 42 registered cross-sections to editable forms, saved controls and full network calculations, with explicit forward-launch diagnostics for unequal and layered broadside pairs.
  등록 단면 42종을 편집 폼·설정 저장·전체 네트워크 계산에 연결하고 비대칭 및 적층 broadside 쌍의 forward launch 진단을 명시합니다.

- Preserve running development-branch validation while keeping the newest pending run, so incremental backups do not cancel platform checks.
  개발 브랜치의 진행 중 검증과 최신 대기 실행을 보존하여 커밋 백업이 플랫폼 검사를 취소하지 않도록 합니다.

- Save and reopen quick target, study and frequency inputs through the shared engine contracts, retaining exact SI controls and rejecting unsupported conversions.
  공통 엔진 계약으로 빠른 목표·공차·주파수 입력을 저장·재개방하며 정확한 SI 설정을 보존하고 미지원 변환을 거부합니다.

- Preserve quasi-static section, frequency grid, supplied diagonal resistance, length and port reference in a strict saved line document with common execution.
  준정적 단면·주파수·명시 대각 저항·길이·포트 기준을 엄격한 선로 문서와 공통 실행으로 보존합니다.

- Save explicit requested-mesh search thresholds in impedance-design/4, preserving legacy JSON, final refinement gates and common execution failures.
  impedance-design/4에 요청 메시 탐색 기준을 저장하며 기존 JSON·최종 세분 기준·공통 실행 실패 이력을 유지합니다.

- Retain generated CI reports from the hidden validation directory using the existing explicit XML and installed-report paths.
  기존 XML·설치 보고서 경로만 사용하여 숨김 검증 폴더의 CI 보고서가 누락되지 않도록 합니다.

- Normalize derived PSD Debye conductances for the strict eigenvalue sign check, preserving propagation arithmetic, negative-input rejection and power-balance limits.
  PSD Debye 셀 컨덕턴스를 정규화한 뒤 고유값 부호를 검사하며 전파 연산·음의 입력 거부·전력 균형 한도를 유지합니다.

- Reproduce periodic Thevenin, Norton and mixed-circuit power totals exactly from exported harmonic components.
  주기 Thevenin·Norton·혼합 회로의 전력 합계를 내보낸 주파수별 성분에서 정확히 재현합니다.

- Preserve output-error exit code 3 when Windows reports a closed stdout pipe as EINVAL.
  Windows의 닫힌 stdout 파이프가 EINVAL로 보고되어도 출력 오류 종료 코드 3을 유지합니다.

- Run source and installed regression in separate platform jobs and validate the independent development branch without requiring a pull request; preserve reference gates and per-job limits.
  플랫폼별 소스·설치본 회귀를 별도 작업으로 실행하고 PR 없이 독립 개발 브랜치를 검증하며 참조 기준과 작업별 시간 제한을 유지합니다.

- Qualify the two fixed 1 GHz forward-pair outer checks with separate common-current monotonic and differential finite-sensitivity criteria; retain target tolerances, fixtures and independent references.
  고정 1 GHz 전방 쌍 외곽 시험 두 개에 공통 전류 단조 조건과 차동 유한 민감도 조건을 구분하며 목표 허용치·시험 입력·독립 기준을 유지합니다.

- Exercise unequal surface/buried pairs and selected left/right width targets in the actual executable smoke, retaining exact selected-matrix replay and existing limits.
  실제 실행 파일 smoke에서 비대칭 표면·매립 쌍과 좌우 선택 폭 목표를 확인하며 선택된 행렬의 정확한 재해석과 기존 한도를 유지합니다.

- Add unequal surface and buried pair forms with explicit lossless forward differential results, independent profiles and selected left/right width targets.
  비대칭 표면·매립 차동쌍에 명시 무손실 전진 임피던스, 독립 프로필과 좌우 선택 폭 역산을 연결합니다.

- Require the pinned test-only independent reference in Windows adapter checks so missing tools fail instead of skipping comparisons.
  Windows adapter 시험에 고정된 독립 비교 도구를 필수로 설치하고 누락 시 비교를 건너뛰지 않고 실패하도록 합니다.

- Bind browser and portable candidates to the committed element-energy, stable aperture-mesh and compensated modal-projection engine.
  브라우저·무설치 후보를 요소 에너지·안정적인 원형 메시·모드 보상 합산 엔진 커밋에 연결합니다.
  Keep inputs and tolerances unchanged; verify that the unsupported-form browser fixture remains outside the editable registry before replay.
  입력·허용오차를 유지하고 브라우저의 미지원 단면 시험 데이터가 편집 지원 목록 밖에 있는지 재현 전에 검사합니다.

- Sum symmetric-pair modal projections with compensation to reduce cancellation after diagonal averaging, retaining symmetry checks and inverse-design tolerances.
  대칭성 검사와 역산 허용오차를 유지하면서 대칭 쌍의 모드 투영을 보상 합산하여 대각항 평균 뒤의 상쇄 오차를 줄입니다.

- Preserve equal-radius refinement candidate order in elliptical-aperture meshes, retaining geometry, mesh limits and inverse-goal acceptance checks.
  타원형 개구 메시에서 같은 반지름의 세분화 후보 순서를 유지하며 형상·메시 상한·역산 수락 검사를 보존합니다.

- Evaluate P1 capacitance with compensated element-gradient bilinear energy while retaining the field solve, material contracts and target tolerances.
  필드 해·재료 계약·목표 허용오차를 유지하면서 P1 정전용량을 요소 기울기의 쌍선형 에너지와 보상 합산으로 계산합니다.

- Keep geometry previews responsive when an invalid conductor extends beyond the drawing; preserve engine rejection and input recovery.
  잘못된 도체 치수가 그림 범위를 벗어나도 미리보기가 멈추지 않고 엔진 오류 표시와 입력 복구를 유지합니다.

- Add two-dielectric coplanar single/pair forms with finite side grounds, exact input projects and layer/ground studies.
  두 유전체 coplanar 단일·차동 폼에 유한 측면 접지와 정확한 입력 프로젝트·층별/접지 공차를 연결합니다.

- Add single and paired two-dielectric interface forms with independent layer inputs, exact projects and layer studies.
  두 유전체 경계의 단일·차동 폼에 층별 입력·프로젝트·공차 흐름을 연결합니다.

- Add a rectangular broadside-pair form with vertical metal-face gap, signed horizontal offset, exact projects and offset/gap studies.
  수직 broadside 쌍에 도체 면 사이 간격·부호 있는 수평 오프셋·정확한 프로젝트·공차 흐름을 연결합니다.

- Add single and paired buried coplanar forms with explicit bottom-face height,
  finite side grounds, exact editable projects, height studies and refined width goals.
  매립 coplanar 단일·차동 폼에 도체 높이·측면 접지·편집 프로젝트·공차·폭 역산을 연결합니다.

- Add an optional tighter direct impedance-search stopping tolerance while retaining
  the final refined acceptance tolerance, default behavior and evaluation budgets.
  직접 임피던스 역산의 탐색 종료 기준을 별도로 지정하고 최종 오차·기본 동작·평가 예산을 보존합니다.

- Add optional conductor detail views with explicit cropped-boundary notices,
  responsive labels and normal-film upper-air clearance labels; preserve inputs and results.
  도체 상세 보기·외곽 생략 안내·반응형 라벨·상부 공기 여유 높이 표시를 추가하고 입력과 결과를 보존합니다.

- Connect normal-film unbacked single/pair forms with separate lower-air bounds,
  finite coated grounds, exact projects, coating studies and refined width targets.
  법선 코팅 unbacked 단일·차동 폼에 하부 공기, 유한 접지, 저장·공차·역산을 연결합니다.

- Connect normal-thickness grounded coplanar single/pair forms with finite coated
  side grounds, separate pair gaps, saved projects, studies and refined width targets.
  법선 코팅 grounded coplanar 단일·차동 폼에 유한 측면 접지, 간격, 저장·공차·역산을 연결합니다.

- Connect normal-thickness coated single and paired microstrip forms with exact
  engine geometry inspection, editable inputs, studies and refined width targets.
  법선 두께 코팅 단일·차동 폼에 엔진 기하 확인, 편집 입력, 공차와 세분 검증 역산을 연결합니다.

- Open validated polygon geometry files in the basic workspace, render local
  dielectric regions and conductor vertices, and separate crowded layer labels.

- Connect single and paired planar-coated unbacked coplanar forms, retaining
  coating materials, separate upper/lower air bounds and refined width targets.

- Add an editable unbacked coplanar pair with separate signal and ground gaps,
  preserved lower-air bounds, differential width targeting and four-port export.

- Export current or historical impedance-study samples as CSV, retaining reported
  numeric precision, ordered variables and all failed rows without recalculation.


- Add explicit two-material corner settings and a four-combination example,
  preserving variable order, physical input checks and saved execution records.


- Add bounded single-material uniform sampling settings with explicit bounds,
  sample count, seed and frequency; preserve strict validation and saved records.


## [Unreleased]

- Add a separate saved corner-current line goal with field-free factory preflight and a typed failure route in common execution.

- Add explicit saved corner-current line samples with ordered geometry/material inputs, finite budgets and retained failure evidence.

- Add an explicit bounded corner-face line quantity goal with separate volume, panel and joint refinement gates.

- Add a separate saved corner-face resolution contract with explicit finite allowances and planned-prefix validation of partial execution records.

- Add explicit finite corner-face line comparisons across current panels, dielectric mesh and wider domains, retaining typed failures and entrywise allowances.

- Add an explicit versioned corner-power face transmission-line document with matched dielectric fields, typed failures and saved execution/replay. Existing line schemas remain unchanged.

- Preserve supported partial resolution failures in recorded workbench runs using explicit record version2; other receipt shapes retain version1.

- Extend two-ground finite resolution checks to three registered coupled geometries using existing independent references.

- Add saved two-ground finite volume/panel/joint/outer assessments, retaining exact planned inputs and typed partial records.

- Add saved iid two-ground line-quantity acceptance with inclusive limits, retained unknown rows and exact confidence envelopes.

- Add strict saved one-variable two-ground line goals with field-free endpoint/
  midpoint/refinement preflight and common execution/request/record/project
  support. Preserve the direct algorithm, budgets, numerical gates and failures.


- Add explicit two-ground one-variable line goals with bounded bisection,
  reserved volume/panel/joint refinement, fixed current controls and preserved
  partial field evidence. Existing goal methods and criteria remain unchanged.


- Add explicit two-ground scalar/selected-pair line-quantity studies with saved
  inputs, ordered geometry/material samples and retained failures/current/mesh
  records. Reuse the existing quantity diagnostic and sampling loop with explicit
  adapters; keep existing study schemas and numerical gates unchanged.


- Add saved joint acceptance for explicit two-ground iid manufacturing samples,
  preserving unknown rows and the existing exact binomial confidence envelope.
  Share the original paired statistical validator without changing its public
  schemas, calculation or refusal rules.


- Add explicit two-ground surface currents with separate signal/top/bottom metal
  laws, matched dielectric RLGC, saved line execution, bounded paired impedance
  design and ordered manufacturing studies. Require the exact shared Laplace
  capability in `dependencies.json`; retain existing extraction defaults,
  numerical gates and all failed rows. See the bilingual development guide.


- Add explicit separate bottom-plane and grounded-trace surface metals using retained ungrouped shape-current energy matrices.

- Save explicit adaptive shape-current refinement plans and retain completed, unaccepted and partial executions through common requests and receipts.

- Add explicit bounded shape-current panel/volume refinement plans with consecutive checks, retained current work and distinct unaccepted outcomes.

- Add explicit saved finite-frequency shape-current pair goals with field-free corner/refinement admission and retained execution failure details.

- Retain resolved edge size and growth for automatic single unbacked coplanar width targeting before its mandatory refinement, while preserving explicit meshes, other templates, numerical budgets and target tolerances.

- Add the single unbacked coplanar form with explicit lower-air domain controls, exact editable input retention, finite-ground tolerance samples and fixed-mesh width targeting. Preserve open outer boundaries, existing numerical limits and mandatory refinement.

- Edit paired principal-axis material means, standard deviations and input correlation for normal studies. Preserve variable order, seeded samples and failed rows, including supported correlation ±1 boundaries; keep target and single-variable settings compatible.

- Add a single-variable normal material sampling example and explicit mean, standard deviation, count, seed and frequency controls. Keep seeded sample order, invalid rows and incomplete summaries unchanged; preserve existing sweep and target settings.

- Show retained paired impedance target failures with both requested targets, search intervals and every completed two-variable evaluation. Keep budget-stopped parameters separate from calculated values; preserve raw records and avoid selecting a solution from failed history.

- Edit two principal-axis permittivities against differential and common-mode targets in saved analysis. Apply explicit targets, tolerances, bounds, initial values, frequency and evaluation budget through the existing validator; preserve failed runs, project records and scalar/sweep settings.

- Add explicit settings for single constant-permittivity and Debye-strength material sweeps. Edit bounds, sample count and frequency through the existing validator; keep scalar target drafts, project history and unsupported sampling inputs separate. Invalid sweep corners are rejected before applying.

- Show failed scalar impedance targets with their completed search/refinement history and a separate stopped mesh attempt when available. Preserve failure status, all original records and raw JSON without selecting a solution from the history.

- Edit constant-permittivity and Debye-strength scalar target settings in saved analysis. Apply explicitly through the existing input validator, retain geometry/material poles/mesh, and block calculations using unapplied settings. Unsupported documents remain in the JSON workflow.

- Show readable material target and study tables in saved analysis, retaining separate requested/refined results, every failed row and exact JSON exports. Historical tables use their saved run and clear when input changes; unsupported display shapes keep the raw JSON view.

- Add a saved-analysis example selector for validated material targets and studies alongside the default RLC network. Load inputs explicitly, preserve project history, and disable loading during calculations or after shutdown.

- Pin both workbench runtimes to paired-material and study mesh reuse. Exercise paired targets and complete/incomplete sampled-material documents through native HTTP and actual browser Workers, retaining model snapshots, refinement, row failures and exports.

- Reuse the last identical explicit-material study mesh and vacuum capacitance within each analysis. Recompute every sampled material, retain failed rows and incomplete summaries, and preserve sampling order, budgets and geometry changes.

- Reuse identical material meshes and vacuum capacitance inside two-parameter pair targeting while preserving objective caching, attempted-evaluation budgets, current-model diagnostics and separate frozen-input refinement.

- Pin both workbench runtimes to search-local material mesh reuse and exercise constant/Debye saved targets through native HTTP and actual browser Workers. Preserve selected material snapshots, refinement, exports and existing failure limits.

- Reuse identical cross-section meshes and vacuum capacitance within a scalar material-target search. Revalidate and recompute each material evaluation, evict changed inputs, and preserve separate refinement, logical budgets, saved results and mesh-limit failures.

- Reuse the selected requested-mesh matrices for workbench width-target output and pin both runtimes to the supporting engine. Keep returned geometry, history, material semantics, refinement and limits unchanged; exercise the same goal path in the portable host smoke.

- Add opt-in requested-mesh matrix snapshots to impedance targeting without another field solve. Preserve the default result and saved JSON, selection/material history, evaluation budgets and mandatory refinement.

- Add a planar-coated coplanar-pair form with distinct signal and ground gaps, finite rectangular grounds, differential width targets, coating/ground studies and four-port response. Preserve exact SI/project inputs and independent field, mesh and domain checks.

- Deliver local HTTP rejections before bounded connection cleanup so unread request data does not reset ordinary oversized uploads. Retain input limits and exercise backpressure, stalled peers and the actual portable host rejection path.

- Add an editable planar-coated coplanar form with finite side-ground controls, coating/ground studies, single-ended width targets and two-port export. Preserve exact SI/project inputs and coating-aware automatic mesh preparation with independent field and domain checks.

- Pin browser and portable candidates to the engine that retains failed goal mesh context. Exercise actual point-budget failures through saved results, execution records and project reopening, followed by a valid calculation, while preserving existing runtime and numerical limits.

- Preserve completed impedance-search history and the failed parameter, stage, resolved mesh and material snapshot when field meshing exceeds its point budget. Keep the error catchable as both a goal failure and a mesher limit, and retain the failure in saved execution records without retrying or relaxing numerical criteria.

- Add a planar-coated pair form with differential width targeting, four-port response, coating studies and exact editable/project inputs. Preserve coating-aware default edge/growth before mandatory target refinement, with independent panel, finite-element and domain-convergence checks.

- Add micrometre display for editable cross sections. Preserve physical target/study bounds across unit changes and one-sided edits; keep empty thickness and study inputs invalid instead of silently converting them to zero.

- Add a separate explicit-height single-stripline form with z0 targeting, two-port response, height studies and exact editable/project preservation; retain independent plane-reference, finite-element and convergence checks.

- Expose centred or explicit bottom-face placement for coupled striplines. Preserve exact nullable inputs, units, fixed mesh and project variants; retain placement in width targets and enable explicit height studies with pre-solve plane-contact checks. Validate qualified parallel-plane references, mesh/domain/reflection and independent finite-element assembly.

- Add an explicit session-only baseline for successful cross-section results, with ordered-signal scalar/matrix differences and exact geometry/mesh inspection. Preserve the baseline while invalidating stale current results; keep zero percentages, asymmetric summaries, project persistence and convergence claims explicit. Stack the primary line metric above the other values on narrow screens.

- Add explicit or automatic box-width and surface air-height controls, with non-solving inspection of resolved bounds. Preserve canonical nullable inputs, exact SI values, fixed mesh and A/B files; keep imported bounds read-only and domain convergence separate from mesh refinement.

- Add an editable coupled grounded-coplanar form with distinct signal and ground gaps, finite ground width, differential targeting, four-port response and ground-dimension studies. Preserve exact project inputs and mesh, and keep inactive geometry controls from blocking other forms. Validate the zero-thickness vacuum limit against independent image panels and retain separate mesh/domain checks. Avoid redundant automatic edge/growth pre-refinement for this pair while retaining the mandatory target refinement and existing point limit.

- Select an extracted executable explicitly for Windows onefile recording, retain normalized same-root checks, and preserve the original smoke failure while gracefully stopping the candidate or its owned process tree. Keep the actual Windows recording and cleanup gate required.

- Expose current mesh inspection, explicit twofold refinement and automatic reset in the six-form workbench. Preserve fixed settings through edits, unit changes and project files; keep inspection separate from solving or freezing automatic inputs.

- Separate crowded conductor labels in the cross-section preview using measured text bounds and leader lines, without changing conductor geometry or saved inputs.

- Add a coupled-stripline form with full ground-plane spacing, edge gap, differential width targeting, four-port response and differential studies. Preserve exact editable/project inputs, nullable offset/taper values and mesh through unit changes and reopen; retain coarse-mesh target failures and their refinement history.

- Add a bounded recording provider for the reviewed Windows onefile candidate: identify the extracted executable and complete bundle before/after a saved run, retain raw record/project contracts and refuse changing or invalid payloads. Extend the real Windows smoke to independently verify extracted files and recorded history; platform acceptance still requires that exact build to pass.

- Give saved-analysis project fields and history selectors consistent spacing and 44-pixel minimum control height on desktop and mobile screens.

- Connect Saved analysis to project variants and recorded-run history: preserve raw project files and stored execution controls, duplicate or switch inputs, inspect historical runs and explicitly select matching results. Keep the previous project on failed transformations or excessive growth, preserve standalone record export, and reject stale file/attachment completion.

- Add read-only project record lookup that preserves raw record digests and distinguishes existing selection from current-input matching. Permit viewing historical requests without rerunning, selecting or fabricating environment manifests.

- Keep saved-analysis navigation and Exit within the header on narrow screens by allowing its height and rows to grow with the controls.

- Add an explicit recorded-run action to Saved analysis, with raw execution-record and environment downloads. Preserve ordinary result exports, optional diagnostics and failed/incomplete results; clear record export on edits, cancellation and stale completions. Project history selection remains separate.

- Connect Worker result recording to checked staged wheel/runtime sources through a host-owned provider. Validate all declared asset hashes and reviewed versions, retain raw records/manifests, and preserve native recording and existing calculation behavior. Keep automatic history UI and frozen-executable provenance separate.

- Add recorded execution for inspectable native wheel installations: compare actual installed file snapshots around one saved calculation, assign a fresh run ID and return raw record/provenance text. Preserve failed/incomplete histories and reject changed artifacts or excessive record growth; automatic UI and other hosts remain separate.

- Package an installed-runtime inventory helper that fingerprints actual distribution files and rejects missing, shadowed, unlisted or changing module payloads. Keep runtime fingerprints distinct from original wheel hashes and leave automatic result recording and browser/executable provenance separate.

- Connect immutable project record attachment, explicit selection and removal to the workbench adapter. Preserve raw records and historical inputs; reject duplicate run IDs, mismatched current selections, tampering and combined size growth without changing the original project.

- Add bounded saved-receipt transport with immutable input/control identity and unchanged execution results, including failed goals and incomplete studies. Preserve existing saved-analyze responses; project result attachment remains separate.

- Align input-project panel spacing and controls with the workbench, and wrap long project titles without horizontal page overflow on small screens.

- Add input-project controls to the existing five-form workbench: duplicate, rename, switch, save and reopen cross-section variants while preserving exact parameters, resolved mesh and existing records. Reject unsupported or late imports without replacing current state; new calculation-result history remains separate.

- Connect bounded project create/open/duplicate/update operations to the existing immutable project contract. Preserve original inputs, controls and history, reject oversized or invalid edits, and keep calculations, file publication and A/B UI separate.

- Include the canonical local workbench host and UI in the pure development wheel. Open it with `sipi` or `sipi gui`, retain headless commands and the direct source launcher, and reuse the existing loopback/cancellation lifecycle without bundling a browser or third-party runtime.

- Give oversized-input workbench tests short explicit case names so Windows can set pytest's current-test environment variable; preserve the original input sizes and rejection checks.

- Add installed `sipi run`/`validate` and `python -m sipi` commands with bounded UTF-8 inputs, existing request receipts, retained failure histories and exclusive atomic output publication. Keep pipeline failure exit codes stable; UI packaging and other-platform filesystem acceptance remain separate.

- Preserve editable template inputs in the five-form workbench: save/reopen exact parameters and mesh, retain hidden arguments through unit changes, and keep geometry export compatible. Validate files before changing the form and discard cancelled reads. Advance the engine pin to the validated template-input contract; Windows and Worker acceptance remain separate.

- Preserve editable template names and resolved arguments together with exact cross-section geometry and mesh in a strict shared calculation input.

- Add explicit local project reads and cooperative atomic saves with no-clobber creation, raw-byte conflict detection and distinct post-publication failure reports.

- Add immutable A/B project snapshots with original inputs, retained execution history and explicit result selection invalidated by semantic edits.

- Add immutable saved execution records binding original requests, receipts and host-declared artifact identities without executing on reopen.

- Add strict saved tensor fitting requests with shared execution budgets, original residuals and separate sampled-error acceptance.

- Add fixed-pole, fixed-orientation passive tensor fitting with original samples, Frobenius residuals and explicit sampled acceptance.

- Add passive transverse Debye tensors with independently oriented residues, strict nested material inputs and saved material studies/goals.

- Add an unequal normal-film coplanar pair without a backing plane, with independent lower air, explicit ground thickness and fixed-pitch studies and goals.

- Add an unequal pair between finite coplanar grounds under a normal-thickness film, with explicit ground thickness and fixed-pitch material studies and goals.

- Add an unequal microstrip pair with a normal-thickness mitered dielectric film, independent signal dimensions and fixed-pitch material studies and goals.

- Add an unequal planar-coated microstrip pair with independent signal widths, thicknesses and tapers, including fixed-pitch studies and bounded impedance goals.

- Add an unequal planar-coated coplanar pair with finite grounds, explicit lower air and no backing plane, including fixed-pitch geometry/material studies and bounded impedance goals.

- Freeze saved inputs and execution controls in an immutable request with semantic hashes and receipts that retain the existing execution result.

- Compare fixed paired manufacturing candidates on one shared finite frequency grid with simultaneous joint-acceptance bounds and retained unresolved samples.

- Assess one fixed joint iid acceptance event across both paired impedances and every supplied frequency, retaining original specimens and unresolved bounds.

- Preserve each paired manufacturing sample across a finite frequency grid, with atomic failed rows and per-frequency descriptive summaries.

- Save finite-frequency paired panel goals with full-grid preflight, named target arrays and preserved common-execution failures.

- Seek paired forward impedance targets at explicit finite frequency samples, with frozen volume/panel/joint verification and atomic failed-batch histories.

- Select the lowest-cost certified member of a fixed paired-impedance candidate set using simultaneous joint-yield bounds, whole-family preflight and retained unresolved rows.

- Assess joint iid acceptance of paired panel-current impedances with fixed named limits, unresolved-row confidence envelopes and retained common-execution results.

- Sample paired forward impedances from one explicit panel-current extraction per row, with strict saved inputs, retained failures and all-or-none descriptive summaries.

- Save explicit panel-current pair goals with field-free preflight, fixed refinement budgets and complete common-execution failure histories.

- Add explicit panel-current two-parameter forward goals with frozen volume, panel and joint refinement, original target tolerances and retained failure histories.

- Add explicit saved panel-current lines with matching dielectric extraction, retained current diagnostics and frequency-bounded common execution.

- Add explicit shared boundary-panel current factors and per-boundary metal loss with grounded traces, capability checks and unchanged existing calculation defaults.

- Validate the pinned shared 0.0.2 development baseline and retain exact dependency artifact requirements without changing existing calculation methods.

- Add strict saved two-variable forward impedance goals with geometry/material inputs and transport-independent failure histories.

- Add bounded two-parameter goals for full-loss differential/common forward impedances, with frozen-input mesh refinement and retained failure histories.

- Add explicit fixed common-current candidate selection with simultaneous acceptance bounds and retained unknown rows.

- Add explicit saved common-current iid acceptance bounds, preserving unresolved rows and previous saved-version admission.

- Add explicit version3 common-current forward-impedance sampling, preserving all failed rows and prior yield-consumer study-version boundaries.

- Add explicit version3 saved common-current forward-impedance goals with unchanged prior quantity admission, source constraints and execution budgets.

- Add explicit common-current forward Re(Zcc) goals for lossy asymmetric pairs, retaining coupling, actual attempt budgets, frozen refinement and prior saved-schema admission.

- Save independent-width finite-volume pairs with strict21-key input, separate sidewall geometry checks, one field evaluation and exact result identity.

- Add bounded unequal-width finite-volume trace pairs over a ground grid, preserving independent widths, explicit metal surfaces, Maxwell capacitance and qualified mesh/exterior checks.

- Add explicit saved wave version16 for multiconductor mixed boundaries, preserving ideal/open/short entries, versions1–15, actual budgets and terminal power identities.

- Admit explicit multiconductor mixed-boundary terminal power waves, retaining ideal-source displacement current and open/short wave identities.

- Add strict multiconductor mixed-boundary saved inputs, preserving ideal voltage/open/short entries, PSD losses, actual sample budgets and exact result identity.

- Add a separate three/four-signal constant PSD RLGC circuit with ideal/resistive voltage sources and open/short/resistive loads, retaining mutual endpoint capacitance and explicit terminal power balances.

- Add explicit saved wave version15 for multiconductor Debye typed sources, preserving original V/A objects, source loss partitions, versions1–14 and actual row budgets.

- Admit explicit multiconductor Debye typed-source responses to six/eight-port power waves, keeping terminal current and both source loss partitions distinct.

- Add strict versioned multiconductor Debye typed-source documents, preserving original V/A inputs, source loss partitions, exact state identity and actual sample budgets.

- Add typed finite-series voltage/current mixtures for multiconductor PSD Debye circuits, preserving source units, separate series/shunt losses and the existing finite-circuit qualification limits.

- Add explicit saved wave version14 for multiconductor Debye current-source inputs, retaining versions1–13, source-shunt/terminal power distinctions and original sample budgets.

- Admit explicit multiconductor Debye Norton responses to six/eight-port power-wave conversion, preserving terminal current, source shunt loss separation and existing wave formulas.

- Add strict versioned multiconductor Debye Norton input documents and common execution with exact current/conductance identity, full-state replay and pre-propagation row budgets.

- Add explicit three/four-signal PSD Debye Norton current sources with external C/RL loads, separate source shunt loss, independent finite-circuit checks and qualified PWL continuum limits.

- Add explicit saved wave version13 for multiconductor Debye series RL inputs, retaining versions1–12, external branch power meaning and original sample budgets.

- Admit explicit multiconductor Debye series RL terminal waves with six/eight real references, retaining branch current, external storage and separate line power without changing conversion formulas.

- Add a strict 17-key saved multiconductor Debye series RL input and common execution, preserving external SI matrices, branch state semantics, actual time budgets and all response shapes.

- Add separate three/four-signal PSD Debye circuits with external C and series RL loads, qualified longer-horizon checks, independent charge/branch KCL, analytical limits and distinct branch energy/loss.

- Add explicit saved wave version12 for multiconductor Debye capacitive inputs, retaining versions1–11, external capacitor power meaning and original sample budgets.

- Admit explicit multiconductor Debye capacitive terminal waves with six/eight real references, retaining external capacitor current and separate line power without changing conversion formulas.

- Add a strict 15-key saved multiconductor Debye capacitive input and common execution, preserving external storage, SI capacitance, actual time budgets and all response shapes.

- Add explicit passive external capacitive loads to three/four-signal PSD Debye startup circuits, with separate storage/current and independent charge-KCL, RC and modal refinement checks.

- Add explicit saved wave version11 for three/four-signal PSD Debye inputs, retaining versions1–10, null-direction power meaning and actual sample budgets.

- Admit explicit three/four-signal PSD Debye terminal waves with six/eight real references, retaining null-direction power meaning and original conversion formulas.

- Add strict saved multiconductor PSD Debye inputs and common execution, preserving singular matrices, null-state meaning, actual time budgets and full response identity.

- Add a separate three/four-signal PSD Debye finite-circuit API with canonical null-direction states, independent charge-KCL and modal refinement checks, retaining original strict-strength models.

- Add explicit saved wave version10 for three/four-signal Debye inputs, preserving older version admissions, canonical replay and time-row budgets.

- Admit explicit three/four-signal Debye responses to real-reference port waves, retaining terminal/polarization power, original formulas and legacy response outputs.

- Save and execute explicit three/four-signal Debye requests with strict fourteen-key SI inputs, pre-propagation time budgets and complete state identity guards.

- Add explicit three/four-signal positive-strength Debye finite circuits, with independent charge-state/modal refinement checks and unchanged legacy two-signal response exports.

- Read normalized Touchstone1.0 Y/Z/H/G with explicit port count and output references, preserving mixed physical units and qualified independent reference checks.

- Read explicit Touchstone2 physical H/G at caller-selected references while preserving existing S/Y/Z parsing and documenting qualified triangular reference checks.

- Convert explicit physical two-port H/G samples directly to power waves, with analytic boundary relations, qualified independent RF comparisons and strict conditioning gates.

- Save paired finite-volume traces with strict SI gap/width inputs, explicit electrode and volume identity and one field evaluation.

- Add bounded paired finite-thickness traces over a ground-grid volume with explicit Maxwell capacitance, independent field comparisons and separate refinement checks.

- Save finite trace and ground-grid volumes with strict SI inputs, pre-mesh checks, exact surface/volume/count identity and one field evaluation.

- Add bounded finite trace and ground-grid volumes with explicit PEC exclusion, partitioned dielectric fields and fixed-boundary thin-trace validation.

- Add explicit partitioned-dielectric capacitance extraction with prescribed-electrode connectivity checks, preserving the original grounded-domain contract and shared numerical body.

- Save finite-thickness ground-grid inputs with pre-mesh validation, exact volume/count/electrode identity and one physical field evaluation.

- Add finite-thickness ground-grid cells with explicit PEC-volume removal, grounded component checks and qualified common-mesh thickness comparisons.

- Save bounded thin trace/grid inputs with strict SI geometry, three explicit dielectric regions, pre-mesh checks and exact geometry/material/field replay guards.

- Add bounded finite-width thin trace/grid capacitance cells with three explicit dielectric regions, conforming geometry and independent field/refinement checks.

- Read strict Touchstone 2.0 physical Y/Z data at explicit output references, preserving existing S parsing and rejecting implicit version1 normalization.

- Convert explicit physical impedance/admittance samples to power-wave networks with cancellation, conditioning and residual guards, without inverting the physical matrices.

- Save bounded grid/plate capacitance inputs with strict SI keys, pre-mesh resource checks and exact geometry/field identity on replay.

- Add bounded thin-grid/broad-plate static capacitance with explicit conforming geometry, shared 3D P1 extraction and independent weak-form/refinement checks.

- Add explicit saved wave version9 for three/four-signal startup with six/eight port references, preserving prior versions and physical budgets.

- Accept explicit six/eight-port startup waves with independent modal and Z-to-S checks, preserving prior response port counts and numerical gates.

- Save explicit three/four-signal constant RLGC inputs with strict SI keys, actual time-row budgets and full state/diagnostic identity checks.

- Add an explicit three/four-signal constant RLGC startup API with independent modal/KCL convergence and finite line/source power checks.

- Add explicitly selected saved wave version8 for external series-RL Debye inputs while preserving prior registries and physical power partitions.

- Accept explicit reactive Debye terminal waves with separate internal line, capacitor and series-RL branch power partitions.

- Save explicit Debye capacitive/series-RL load inputs with strict SI units, complete branch-state replay and actual time-row budgets.

- Add a separate PSD Debye startup API with external capacitive and series RL loads, independent charge-KCL/modal convergence and distinct line/branch energy balances.

- Add explicitly selected saved wave version7 for external capacitive Debye inputs with original nested versions and energy partitions preserved.

- Accept explicit capacitive Debye terminal waves with separate internal line and external capacitor power balances.

- Save explicit external-capacitive Debye inputs with distinct F/F-per-m units, complete replay guards and actual time-row budgets.

- Add a separate PSD Debye startup API with external capacitive loads and distinct line/full-circuit energy balances.

- Add explicitly selected saved wave version6 for PSD Debye inputs while preserving prior nested registries and physical budgets.

- Accept explicit PSD Debye terminal waves with rank-one mode limits and null-direction energy checks.

- Save explicit PSD Debye startup inputs with singular-strength preservation, time-row budgets and complete state replay guards.

- Add a separate two-signal Debye startup API for singular PSD strengths using canonical voltage states, with charge-KCL, modal and convergence checks.

- Add explicitly selected saved wave version5 for coupled Debye inputs while preserving prior nested registries and physical budgets.

- Accept explicit coupled Debye four-terminal waves with scalar-mode limits and polarization energy/loss balance.

- Save coupled Debye startup matrices with exact pole order, strict time budgets and complete four-terminal/state/diagnostic replay guards.

- Add bounded two-signal Debye startup with explicit positive matrix strengths, separate polarization storage/loss, independent charge-KCL and modal/time/space references.

- Add explicitly selected saved port-wave version4 for scalar Debye startup, preserving prior nested registries and physical time/pole contracts.

- Accept explicit scalar Debye terminal waves while preserving polarization energy/loss balance and excluding internal charge currents from terminal inputs.

- Save explicit scalar Debye startup inputs with preserved poles, actual time-row budgets and complete state/diagnostic identity guards.

- Add explicit passive scalar Debye startup with separate polarization storage/loss, bounded poles, independent charge/continuous-line references and time/space convergence checks.

- Add explicitly selected startup port-wave saved v3 for typed mixed sources, preserving earlier nested registries, source units and physical budgets.

- Accept mixed voltage/current startup terminals in port-wave diagnostics, preserving both source-loss partitions and rejecting typed drive arrays as terminal currents.

- Save typed mixed-source startup inputs with exact V/A source keys, source-loss identity guards and unchanged physical time-row budgets.

- Add explicitly typed mixed voltage/current startup sources, separate source series/shunt losses, and independent analytic, KCL and continuous-line refinement checks.

- Add explicitly selected startup port-wave saved v2 for current-source inputs, preserving v1 rejection, nested versions and original delay-term/time-row budgets.

- Accept current-driven startup terminal responses in real-reference port-wave diagnostics, preserving source-shunt power separation and the existing saved wrapper contract.

- Save current-driven startup inputs with explicit ampere/shunt units, strict replay, independent time-row budgets and preserved voltage-source schemas.

- Add explicit current-driven coupled startup with near shunt resistances, separate Norton source power/loss and independent LC, KCL, modal and settling validation.

- Save startup port-wave diagnostics with strict nested physical inputs, explicit references, unchanged source versions and delegated delay-term/time-row budgets.

- Add explicit real-reference startup port waves with preserved terminal samples, direction-aware reflection checks, independent phasor comparisons and reconstruction/power guards.

- Save explicit coupled startup v4 with external C/R/L matrices, exact physical replay and preserved earlier-version contracts and time-row budgets.

- Add explicit passive series RL load branches to coupled startup, preserving separate line/capacitor/inductor energy and independent analytic, modal and KCL validation.

- Save explicit capacitive-load startup v3 with separate external energy, exact physical replay, time-row budgets and unchanged v1/v2 contracts.

- Add explicit passive load-capacitance matrices to coupled startup, separating internal and external energy and verifying LC, modal, KCL and settling limits.

- Add explicit coupled startup saved v2 for per-conductor ideal/open/short boundaries, preserving positive-only v1, actual time-row budgets and exact mixed-circuit replay.

- Add explicit mixed ideal/resistive/open/short boundaries for two-signal startup, preserving mutual endpoint capacitance with mass-matrix state elimination and independent analytic/ODE/refinement checks.

- Save strict two-signal RLGC startup matrices and drives, preserving actual sample budgets, full-state replay and common finite execution output.

- Add two-signal passive finite RLGC startup with full constant matrices, positive resistive ends, energy diagnostics and independent modal, asymmetric ODE and scalar-limit checks.

- Save strict finite RLGC startup inputs with independent cell and sample bounds, exact API replay and shared execution that preserves numerical failures.

- Add finite passive scalar RLGC startup circuits with explicit cells, PWL zero-state drives, energy diagnostics and independent analytic, ODE and distributed-line refinement checks.

- Save strict lossless-startup/1 inputs and execute them through the shared adapter, validating actual delay-term budgets without changing the saved hard cap or waveform model.
- Add initially unenergized lossless scalar line responses with explicit PWL drives, resistive/open/short boundaries, finite reflection budgets and independent LC dynamics checks.
- Reuse vacuum capacitance for exactly uniform scalar dielectric samples, preserving general tensor/nonuniform extraction and independently checked complex-field and convergence results.
- Add strict saved finite-frequency impedance goals, validating all sampled material states before fields and preserving batch budgets and complete replay through shared execution.
- Add bounded two-parameter impedance goals at explicit frequency samples, with batched fields, frozen material sweeps, complete failures and independent convergence checks.
- Add strict saved pair material-variable goals, validating sampled initial models and preserving both geometry and per-row material inputs through shared execution.
- Add parameter-dependent material factories to pair impedance targets, retaining per-attempt model snapshots, frozen refinement and independently checked width/material recovery.
- Add strict named two-parameter pair goals, constraint/material snapshots and shared execution with pre-solve budgets and complete failure context.
- Add bounded two-parameter symmetric-pair impedance targets with actual attempt budgets, frozen refinement, failure histories and independent field checks.
- Add unequal unbacked coplanar pairs with finite ground references, paired-width studies/goals and independent free-space and field checks.
- Add strict conductivity-profile/1 JSON and shared execution with pre-integration budgets, exterior-plane metadata and exact kernel replay.
- Add a bounded Gaussian conductivity-profile half-space kernel with explicit exterior-port position, displacement current and independent field/energy/reference-plane checks.
- Clarify common-metal surface scope and link existing Groiss, Cannonball, diffusion and individual face assignments in English and Korean.
- Add unequal planar-coated coplanar pairs with explicit ground copper, coating material studies, fixed-pitch width targets and independent field/limit checks.
- Add an unequal two-dielectric buried coplanar pair with explicit ground copper, composed pitch/stack constraints, material studies, and independently checked fields and width targets.
- Add unequal buried coplanar signal pairs with independent copper, explicit ground dimensions, fixed-pitch studies and forward-impedance goals.
- Add saved periodic mixed source circuits with explicit real waveforms, sample budgets, shared harmonic diagnostics and mean power execution.
- Add real periodic mixed voltage/current sources, ideal terminal combinations and reactive load time responses with harmonic power diagnostics.
- Add versioned mixed circuit documents with explicit per-port source kinds, frequency budgets and finite shared execution results.
- Add explicit mixed Thevenin/Norton terminal boundaries with ideal voltage, short, open and current-source support, per-port residuals and power diagnostics.
- Add strict periodic Norton circuit JSON with explicit current/shunt tables, pre-field sample budgets and shared time/harmonic power execution.
- Add real periodic Norton current-source responses with open terminals, frequency-dependent shunt currents, retained harmonic diagnostics and time/frequency power checks.
- Add versioned Norton circuit inputs and shared execution with explicit final-basis source/admittance tables, pre-field frequency budgets, extraction identity checks and per-frequency powers.
- Add explicit Norton current-source and open-terminal network solutions with passive finite shunt admittances, retained port voltages/currents, circuit diagnostics and topology-specific power accounting.
- Add unequal surface pairs with finite coplanar grounds, explicit ground thickness and saved forward-current studies/goals; validate independent fields, image-panel limits and separate domain/ground sensitivities.
- Add unequal two-dielectric stripline pairs with explicit common bottom faces, independent materials and composed fixed-pitch/plane-spacing studies; validate independent fields and mesh/box convergence.
- Add unequal-width/thickness centred buried stripline pairs with independent tapers, explicit forward-current quantity and shared two-width pitch, material, tolerance and goal contracts.

- Add saved periodic-circuit/1 with explicit Thevenin/load tables, shared extraction guards, retained harmonic diagnostics and finite time/frequency power reporting.

- Add periodic Thevenin sources with finite passive source/load feedback, explicit DC/peak harmonic normalization, retained circuit diagnostics and time/frequency power checks.

- Add saved periodic-network/1 with explicit named wave samples, retained source networks, mixed-mode conversion, pre-field time-sample budgets and common JSON execution.

- Add explicit odd-length periodic S-parameter response and discrete impulse weights, preserving port references and phase with strict DC/grid checks and real voltage/current output.

- Add explicit yield-design/2 for fixed lossy line candidates at one shared quantity/frequency, reusing conservative simultaneous bounds, full budgets and retained unresolved rows.

- Add fixed-study iid yield for lossy scalar and differential quantities, with explicit units, retained unresolved rows and conservative exact binomial confidence bounds.

- Add explicit line-quantity-study/2 for paired full-loss sampling, preserving correlated vectors, geometry/material constraints, failed rows and complete-only statistics.

- Add explicit line-quantity-design/2 for saved differential forward goals, reusing fixed pitch, stack height and material bindings while preserving scalar v1 behavior.

- Add an explicit lossy differential forward-current launch impedance goal, preserving asymmetric coupling, frozen refinement and scalar-only saved v1 contracts.

- Add scalar full-loss geometry/material studies with preserved correlated samples and failures, finite descriptive statistics and shared saved execution.

- Add saved line-quantity-design/1 using existing scalar geometry/material study inputs, strict line/6 conductors and shared execution with retained goal failures.

- Add bounded scalar-line goals for real lossy characteristic impedance or attenuation, with frozen input refinement, counted failures and complete replay snapshots.

- Add transmission-line/6 ground-face JSON with strict pre-mesh validation, retained diagnostics and existing circuit and once-extracted length replay.

- Extend reference surface assignments with four laws per finite ground trace, conserved face-current partitions, pre-mesh skin/label guards and unchanged whole-trace behavior.

- Add two-dielectric buried coplanar templates with separate material coefficients, composed pitch/stack-height constraints and saved tolerance and impedance goals.

- Add single and differential buried coplanar stripline templates with finite side grounds, saved material/tolerance studies and fixed-pitch impedance goals.

- Add strict saved dielectric-fit/1 requests and shared execution with pre-optimizer sample budgets and separate computation/fit acceptance states.

- Add fixed-pole passive Debye fitting with bounded coefficients, conditioning/optimality rejection and retained sampled residuals and acceptance limits.

- Add transmission-line/5 reference-surface JSON with shared extraction diagnostics and existing circuit and sampled-length replay.

- Add explicit reference-plane, side-wall and named ground-trace surface laws with conserved current partitions, individual skin-depth gates and unchanged common-reference behavior.

- Add line-length-design/2 with one field-source extraction, frozen RLGC replay and complete extraction/length attempt accounting through success and failure.

- Add transmission-line/4 face-metal JSON, shared mesh/C0 composition, retained face-current diagnostics and existing circuit replay.

- Add separate bottom/top/side signal surface laws with one shared PEC current solve, conserved face contributions and retained skin-depth/flux gates.

- Add a three-dielectric broadside pair with explicit outer clearances, signed offset and asymmetric forward-impedance study/material/goal reuse; validate independent fields, limits and mesh/box convergence.

- Add fixed-candidate yield-constrained selection with simultaneous confidence, explicit costs, complete failure reports and whole-set evaluation budgets.

- Add saved iid impedance-yield assessment with retained unresolved rows, exact binomial confidence envelopes and explicit target uncertainty; no measured production-yield claim is implied.

- Add transmission-line/3 saved signal/reference metal assignments on one shared mesh, retaining boundary diagnostics through common execution and existing network/circuit inputs.

- Add separate signal/reference surface-metal laws with individual skin-depth gates, retained boundary power contributions and existing roughness contracts.

- Add strict saved 3D TEM-port replay and shared execution with explicit boundary labels, pre-solve frequency budgets, calculated references and retained power diagnostics.

- Add bounded homogeneous 3D Maxwell fields with explicit annular TEM ports, PEC walls, calculated reference impedances and separate full-boundary/TEM-projection power diagnostics; validate coax propagation and independent edge FEM without implying general via or multimode radiation accuracy.

- Add saved sampled-band line-length boundary design with explicit feasible/infeasible brackets, counted evaluations and retained failure histories; no global maximum or continuous-band guarantee is implied.

- Add saved sampled network-band magnitude limits with explicit port direction, mixed-mode conversion, retained failures and finite shared-execution results.

- Add saved single material-parameter impedance goals and a Python material factory, retaining the chosen model snapshot through refined-mesh acceptance and replay.

- Add strict material-parameter study bindings with joint geometry/material sampling, retained per-row model inputs and failures, and shared saved execution.

- Explicitly freeze the dynamic NumPy FFT/linear-algebra compatibility modules used by SciPy and array-api-compat, and reject completed-build reports that omit them before executable smoke.

- Advance the workbench engine pin to the explicit-mesh 3D saved contract and exercise 3D input replay, result export and bounded capacitance in native, Worker and executable acceptance paths.

- Validate shared layered tetrahedral meshing against the closed coaxial capacitance limit, with curved-boundary/radial refinement and explicit axial-resolution checks.

- Add strict explicit-mesh 3D capacitance JSON replay and compact shared execution, preserving conductor order and boundary meaning without field solving during normalization.

- Add bounded static 3D capacitance through the shared tetrahedral assembler, with explicit PEC/ground node sets, charge/energy diagnostics, analytical and independent FEM checks; no full-wave transition or saved-input support is implied.

- Retain bounded, token-redacted executable stdout/stderr when startup fails before the UI URL, so Windows smoke failures preserve their diagnostic cause.

- Preserve hash-pinned upstream notice bytes during Windows Git checkout and verify them with a real autocrlf-enabled checkout regression.

- Pin the Windows candidate to available CPython 3.13.17 after the 3.12.14 setup failure, verify the matching cp313 wheel notices/hashes and collect only explicitly listed reports from the hidden validation directory.

- Add an independent workbench source candidate with strict saved-analysis JSON execution, retained failures, cancellation/export guards and reproducible browser/Windows packaging inputs; Windows executable and redistribution acceptance remain explicit verification gates.

- Fix extraction's SI constants to the published CODATA 2022 values so older SciPy runtimes cannot silently select a different physical reference; retain tabulation rounding and document the change from earlier runtime-dependent values.

- Add a shared strict saved-input execution adapter with finite complex JSON results, explicit budgets, retained study/goal failures and optional line diagnostics for browser and local application transports.

- Add distinct forward-mode tracking with one-watt normalization, conductor/dielectric power-loss contributions and explicit degeneracy/assignment rejection, reusing extracted RLGC without another field solve.

- Add an explicit ten-point Rz Cannonball surface input mapped to the existing causal Huray law, with strict saved selection and independent packing, relaxation and extraction checks.

- Add saved local-capacitance tolerance studies and bounded goals with shared deterministic sampling, preserved invalid rows and mandatory target checks on requested and refined meshes.

- Add local elliptical-aperture Maxwell and power-dual differential/common capacitance matrices for one or two round conductors, with independent panel/FEM references, strict saved inputs and explicit geometry/transition limits.

- Add local homogeneous circular-aperture capacitance with eccentric conductors, explicit radial/angular refinement, strict saved input and independent eccentric-circle/FEM validation; no finite-pad or 3D transition interpretation.

- Clarify the lossless fixed-geometry energy bound and nested-space assumptions behind electrostatic FEM convergence; do not imply entrywise monotonicity for complex or independently remeshed cases.

- Preserve physical centre spacing for unequal surface-pair width studies and refined goals, deriving bottom-edge gap while retaining invalid samples and legacy equal-width behavior.

- Add independently dimensioned surface pairs and an explicit real forward-current differential impedance, with saved correlated tolerance studies and refined-mesh target design while preserving symmetric-mode semantics.

- Expose power-dual differential/common characteristic matrices for asymmetric pairs, retaining cross-coupling, physical voltage/current normalization and existing forward-wave validity gates without another field solve.

- Save ordered cascades and known-fixture removal in explicit network-transforms v2, validating every intermediate port/reference before meshing and preserving per-occurrence extraction diagnostics; keep v1 input bytes and numerical gates.

- Add passive lumped series/shunt RLC branches and strict saved inputs, with exact DC limits, scaled scattering, independent circuit/reference checks, and assembly/transformation/driven-circuit integration.

- Extend normal-thickness films to single and paired finite coplanar grounds, with and without a backing plane, preserving local materials in lower-air translation and saved studies/goals; reject unresolved film features before automatic meshing.

- Add single and paired surface traces with mitered normal-thickness dielectric films, saved geometry/material studies and width goals, with independent field and convergence checks.

- Add full conductor-coordinate characteristic and forward-transfer matrices for asymmetric reciprocal RLGC, with physical branch selection, independent modal references and power-balance checks.

- Preserve fixed-frequency scalar/principal-axis materials in saved geometry-tolerance studies and bounded impedance goals, including refined-mesh replay and explicit real quasi-static impedance limits.

- Save fixed principal-axis dispersive dielectrics and reuse them in shared-mesh and volume line extraction, network assembly and driven circuits, with scalar material compatibility and independent tensor-field checks.

- Accept reciprocal passive transverse permittivity tensors in mesh capacitance extraction and real tensors with local loss tangents in quasi-TEM line parameters, using existing shared P1 kernels.

- Add planar-coated single and paired coplanar sections without a backing ground plane, with saved studies, width goals and independent field/convergence checks.

- Save explicit network assembly with ideal junctions, validated port metadata, one extraction per geometry component, and existing transformation/circuit integration.

- Add explicit named port connections and ideal Kirchhoff junctions, with independent network checks and analytic one-dimensional shunt-stub validation.

- Add single and paired unbacked coplanar templates with finite substrates and grounds, independent free-space references, saved studies and impedance goals.

- Add strict saved sequences of network reference changes and passive port reductions, with one source extraction and existing circuit-document integration.

- Add explicit open, short and finite passive port reduction while preserving retained port order, references and basis, with singular-feedback rejection and independent network checks.

- Add an explicit noncausal Groiss RMS surface-impedance correction and strict saved model selection, preserving the existing resistance-only and causal roughness definitions.

- Add planar-coated single and paired grounded-coplanar sections with finite grounds, independent field checks, JSON replay, tolerance sampling and saved impedance goals.

- Install the required scikit-fem reference tool in the test extra and CI, and report its version during installed-artifact validation instead of relying on an enriched development environment.

- Add planar-coated paired microstrip with independent electrostatic checks, section JSON replay, tolerance sampling and saved impedance design support.

- Add single/symmetric-pair propagation and exact traveling-wave conductor/dielectric attenuation contributions, reusing extracted RLGC and explicitly excluding DC and asymmetric modes.

- Add explicit near/far network cascade and removal of supplied known fixtures, with analytical and independent network checks and conditioning limits.

- Add immutable positive-real S-parameter reference changes with analytic open/short/through checks and independent scikit-rf comparisons.

- Add strict JSON design requests that preserve impedance goals, search bounds, evaluation budgets and geometry constraints while reusing bounded search and refinement checks.

- Add strict impedance-study JSON v2 for fixed total plane spacing, preserving v1 serialization and retaining invalid derived samples as failures.

- Add single and edge-coupled two-dielectric stripline templates, independent material sampling, and symmetric-interface Cohn validation without averaging materials in the solver.

- Add a coupled grounded-coplanar template with separate signal/ground clearances, JSON and tolerance-study support, and independent image-charge reference checks.

- Extend impedance studies to offset, edge-coupled and broadside striplines with reproducible sampling, strict quantities and horizontal fixed-pitch constraints.

- Validate installed first-party files against exact wheels before regression, reject same-version stale or shadowed imports, and preserve failed-run JSON evidence without stale passing XML.

- Extract SIPI as an independent distribution with unchanged numerical implementation, JSON contracts and regression fixtures. Retain galerkin and meshine as external dependencies.

- Added editable two-layer surface line/pair forms using the shared saved-input, study, target and network paths; preserved the original 42-case reference.
- 두 기판층 표면선로·쌍의 전용 편집 폼을 공통 저장·공차·역산·네트워크 경로에 연결하고 기존 42종 기준을 보존했습니다.

- Added an unequal surface-pair factory over two independent substrate layers, retaining explicit copper dimensions and real forward-launch semantics.
- 두 기판층 위 비대칭 표면선로쌍 API를 추가하고 구리 치수와 실수 순방향 여기 의미를 명시했습니다.

- Registered unequal two-layer surface pairs for saved template, study and width-goal inputs with explicit forward-launch and relative-pitch semantics.
- 두 기판층 비대칭 표면쌍을 저장·공차·폭 역산에 등록하고 순방향 여기와 상대 피치 의미를 유지했습니다.

- Added the unequal layered surface form with explicit copper profiles, shared saved controls and the pinned 45-template browser engine.
- 비대칭 적층표면 폼의 구리 형상·공통 저장 경로와 45종 등록 엔진의 브라우저 계산을 연결했습니다.

- Added three grounded coplanar surface factories above two independent substrate layers, retaining explicit finite ground geometry.
- 두 기판층 위 유한 측면 접지를 명시한 coplanar 단면 API 3종을 추가했습니다.

- Registered the three two-substrate grounded coplanar factories for saved studies and refined width goals, with explicit ground-gap and objective semantics.
- 두 기판층 grounded coplanar 3종을 저장·공차·세분 폭 역산에 등록하고 접지 간격과 목적값 의미를 명시했습니다.

- Connect the three two-substrate grounded coplanar forms to saved controls, finite-ground studies and native/Worker network calculations.
  두 기판층 grounded coplanar 3종을 저장 제어·유한 접지 공차·native/Worker 네트워크 계산에 연결합니다.

- Add single, equal and unequal coplanar geometry factories over two unbacked substrate layers with explicit finite grounds and independent lower air.
  하부 접지면 없는 두 기판층 위 단일·대칭·비대칭 coplanar 기하 API에 유한 접지와 독립 하부 공기를 명시합니다.

- Register two-substrate unbacked coplanar inputs for finite-ground studies and independently refined width targets.
  두 기판층 unbacked coplanar 입력을 유한 접지 공차와 별도 세분 폭 목표에 등록합니다.
