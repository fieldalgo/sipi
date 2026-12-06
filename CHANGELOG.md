# Changelog

New entries go under `## Unreleased`, in English and Korean; a release renames it to `## X.Y.Z - YYYY-MM-DD` ([release rules](docs/release.md#versions-and-the-changelog)).
새 항목은 `## Unreleased` 아래에 영어·한국어로 적고, 출시 때 그 제목을 `## X.Y.Z - YYYY-MM-DD`로 바꿉니다([출시 규칙](docs/release.ko.md#버전과-변경기록)).

## Unreleased

- `sipi.grounded-corner-face-panel-transmission-line/1` no longer refuses traces closer to the side walls or the top of the box than their own extent (for example a coupled pair in the 2 mm template box, grounded coplanar lines in their default boxes): the pinned engine solves them with wall-scaled boxes (fieldalgo/openphysics#625). That engine path failed one pre-registered criterion by a small margin (the 64 → 128 change of four small ground-face entries reached 1.1e-3 against 1e-3; all entries were within the volume reference uncertainty). Documents it already admitted give the same results bit for bit; a cluster needing more than 256 wall boxes is refused by the engine during analysis.
  `sipi.grounded-corner-face-panel-transmission-line/1`이 옆 벽이나 상자 위쪽에 자기 크기보다 가까운 트레이스(예: 2 mm 템플릿 상자의 결합 쌍, 기본 상자의 접지 coplanar 선로)를 더는 거절하지 않습니다. 고정한 엔진이 벽 비례 상자로 풉니다(fieldalgo/openphysics#625). 그 엔진 경로는 사전 등록 기준 하나를 근소하게 통과하지 못했습니다(작은 접지 면 성분 네 개의 64 → 128 변화가 1e-3 기준에 대해 1.1e-3, 모든 성분은 체적 기준 불확도 안). 이미 받던 문서는 결과가 비트 단위로 같고, 벽 상자가 256개보다 많이 필요한 묶음은 해석 중에 엔진이 거절합니다.

- Stable documentation updates after a final PyPI upload. Development documentation can be refreshed manually.
  PyPI 정식 패키지가 업로드되면 안정판 문서를 갱신합니다. 개발판 문서는 수동으로 갱신할 수 있습니다.

- Geometry export: `sipi.geometry_v1` identifiers end at their last character (`\Z`, as the simcase reader since OpenPhysics `d3e78c26`). A layer, region or trace name with a final newline, which the dollar anchor accepted as an ID, now gets a position ID (`layer0`, ...) and keeps its name as the display name.
  형상 내보내기: `sipi.geometry_v1` 식별자는 마지막 글자에서 끝납니다(`\Z`, OpenPhysics `d3e78c26` 이후 simcase 판독기와 같음). 끝에 줄바꿈이 있는 층·영역·트레이스 이름은 예전 `$` 앵커에서 ID로 통과했지만, 이제 위치 ID(`layer0` 등)를 받고 이름은 표시 이름으로 남습니다.
- New saved document `sipi.grounded-corner-face-panel-transmission-line/1` (`GroundedCornerFacePanelTransmissionLineDocument`): microstrip per-face surface metals on galerkin's corner-power panels (`solve_grounded_corner_rectangle_edges`, two-level extrapolation by default) instead of constant panels, whose side-face values carry a first-order error (about 7e-3 at 64 panels per edge). The engine's comparison with stored volume references put every face entry of a microstrip and a coupled pair within the reference uncertainty (largest error 5.8e-4); the SIPI cross-check finds the faces within 1.3e-3 of a quadratic volume limit. The current solve takes about 8 s (strip) and 15 s (pair); traces must be at least their own extent from the side walls and the top of the box. Existing documents and version 11 lines are unchanged. Needs openphysics 64c576a2 or later (fieldalgo/openphysics#616), the new pin. [Corner-power face lines](docs/packages/sipi/grounded_corner_face_panel_line.md).
  새 저장 문서 `sipi.grounded-corner-face-panel-transmission-line/1`(`GroundedCornerFacePanelTransmissionLineDocument`): 마이크로스트립 면별 표면 금속을 상수 패널 대신 galerkin의 코너 멱 패널(`solve_grounded_corner_rectangle_edges`, 기본값 두 단계 외삽)로 풉니다. 상수 패널은 옆면 값에 1차 오차(변당 64패널에서 약 7e-3)가 남습니다. 엔진이 저장된 체적 기준과 비교한 결과 마이크로스트립과 결합 쌍의 면 성분이 모두 기준 불확도 안에 있었고(최대 오차 5.8e-4), SIPI 교차 검증에서는 면 값이 2차 체적 극한과 1.3e-3 안에서 맞습니다. 전류 풀이는 약 8초(스트립)·15초(쌍)가 걸리고, 트레이스는 옆 벽과 상자 위쪽에서 자기 크기 이상 떨어져 있어야 합니다. 기존 문서와 버전 11 선로는 바뀌지 않습니다. openphysics 64c576a2 이후(fieldalgo/openphysics#616, 새 고정 버전)가 필요합니다. [코너 멱 면별 선로](docs/locales/ko/pages/packages/sipi/grounded_corner_face_panel_line.md).

- The workbench and documentation now use the SIPI transmission-line logo and tab icon.
  계산기와 문서에 SIPI 전송선 단면 로고와 탭 아이콘을 적용했습니다.

- Build and test tools: the Windows workbench pins move to setuptools 84.1.0, wheel 0.46.2 and pytest 9.0.3 (from 80.9.0, 0.45.1 and 8.4.2), and the workflows that install `setuptools==84.0.0` (validation, release, mesh diagnostics, numerical platform, browser search timing) install 84.1.0. These close the published advisories GHSA-8rrh-rw8j-w5fx (wheel), GHSA-6w46-j5rx-g56g (pytest), GHSA-h35f-9h28-mq5c and GHSA-xmj3-9gf7-h52w (setuptools); none of the three is shipped in the package or the executable, and all three stay MIT. No product code changes.
  빌드·시험 도구: Windows workbench 고정 버전을 setuptools 84.1.0, wheel 0.46.2, pytest 9.0.3으로 올리고(이전 80.9.0, 0.45.1, 8.4.2), `setuptools==84.0.0`을 설치하던 워크플로(검증, 출시, 메시 진단, 수치 플랫폼, 브라우저 찾기 시간)는 84.1.0을 설치합니다. 공개된 보안 권고 GHSA-8rrh-rw8j-w5fx(wheel), GHSA-6w46-j5rx-g56g(pytest), GHSA-h35f-9h28-mq5c·GHSA-xmj3-9gf7-h52w(setuptools)를 닫습니다. 셋 다 패키지나 실행파일에 들어가지 않고, 라이선스는 그대로 MIT입니다. 제품 코드는 바뀌지 않습니다.

- Fixed: the JSON Schemas of `sipi.transmission-line/8`, `/9` and `/10` refused a surface-conductor line left to its default panel current, which the engine accepts: they lacked `panel` and required `current_method`. They now permit `panel` and leave `current_method` optional, as the engine does; the engine is unchanged. The generator reads `tests/sipi/test_execution.schema_samples()`, the registry samples plus field-coverage samples (here the default panel line of versions 8 to 10), and `tools/tests/test_json_schemas.py` checks that line as written and as normalized.
  수정: `sipi.transmission-line/8`, `/9`, `/10`의 JSON Schema가 엔진이 받아들이는, 기본 panel 전류를 쓰는 표면 도체 선로를 거절했습니다(`panel`이 없고 `current_method`를 필수로 둠). 이제 엔진처럼 `panel`을 허용하고 `current_method`를 선택으로 둡니다. 엔진은 바뀌지 않습니다. 생성기는 레지스트리 표본에 필드 범위 표본(여기서는 버전 8 ~ 10의 기본 panel 선로)을 더한 `tests/sipi/test_execution.schema_samples()`를 읽고, `tools/tests/test_json_schemas.py`가 그 선로를 쓴 그대로와 정규화한 형태 모두로 검사합니다.

- Set the SIPI package version to `0.0.2` for the next release. The handbook displays this version from the package metadata.
  SIPI의 다음 릴리스 버전을 `0.0.2`로 정했습니다. 문서는 패키지 메타데이터에서 이 버전을 읽어 표시합니다.

- Schema tests now check the saved eye tutorial's input at the default limit and at its documented 1 MiB limit.
  저장된 아이 다이어그램 예제를 기본 입력 한도와 안내서에 명시한 1 MiB 한도에서 각각 검사합니다.

- The bilingual handbook has six sections for getting started, learning, user workflows, API reference, validation and development. The signal and power courses lead into the illustrated browser exercises.
  한·영 문서를 시작하기, 배우기, 사용자 가이드, API 레퍼런스, 이론과 검증, 개발자 가이드로 구성했습니다. 신호·전원 교재에서 그림이 있는 브라우저 실습으로 이어집니다.

- Workbench: a width search on the automatic mesh whose refined check misses the tolerance is now corrected on the refined mesh instead of failing (engine refinement policy `root`, at most three refined steps; user decision, 2026-12-04). A search whose check passes is unchanged. The corrected value meets the tolerance on the refined mesh; its search-mesh impedance is shown for reference only. The reply carries `design.basis` (`'refined'`) and `design.search_parameter`, and the guided form, the pair page and the catalog say that the value was corrected on the refined mesh, in English and Korean. Requests with an explicit mesh keep the policy they name (the plain check when none), and the guided form keeps the policy of the mesh it keeps after a search. Automatic-mesh designs are saved as `sipi.impedance-design/5` with their `refinement`; explicit-mesh saves without a policy stay `/4`. The 0.5 Ω tolerance, the search tolerance, the meshes and the 300,000-point limit are unchanged. The browser check `cost-browser.mjs` now checks the corrected guided and catalog searches at 0.01 Ω (one refined step each in Chromium) and reaches the refined-check advice through a reopened design on its fixed mesh. Measured natively on 15 searches of the three layered conformal coated unbacked coplanar catalog templates (starting values, validation inputs, narrow and wide targets): all complete within 0.5 Ω on the refined mesh (largest mesh 232,185 points, 39–121 s); only the search that used to fail needed the correction (one refined step, +0.539 → +0.005 Ω). `coupled_layered_conformal_coated_unbacked_coplanar`, the one catalog search of the cost table that ended in an error, was measured again and completes in 91 s (11 evaluations), so its row is no longer an error row; `tools/web_cost/summarize.py --replace-search` lets a later file replace an earlier one's record of the same template ([COST.md](workbench/COST.md#width-search-defaults)).
  Workbench: 자동 메시로 한 선폭 찾기의 세분 확인이 허용오차를 벗어나면 이제 실패하지 않고 세분 메시에서 보정합니다(엔진 세분 정책 `root`, 세분 단계 최대 세 번; 사용자 결정, 2026-12-04). 확인을 통과하는 찾기는 그대로입니다. 보정한 값은 세분 메시에서 허용오차를 만족하며, 탐색 메시 임피던스는 참고값으로만 보입니다. 응답에 `design.basis`(`'refined'`)와 `design.search_parameter`가 담기고, 안내 양식·쌍 페이지·카탈로그가 세분 메시에서 보정한 값이라고 영어·한국어로 알립니다. 메시를 직접 준 요청은 적은 정책을(없으면 원래 확인을) 쓰고, 안내 양식은 찾기 뒤 유지하는 메시의 정책도 함께 유지합니다. 자동 메시 설계는 `refinement`를 담은 `sipi.impedance-design/5`로 저장하고, 정책 없이 메시를 직접 준 저장은 `/4`로 남습니다. 0.5 Ω 허용오차, 찾기 허용오차, 메시, 300,000점 한도는 바뀌지 않습니다. 브라우저 검사 `cost-browser.mjs`는 0.01 Ω에서 보정되는 안내 양식·카탈로그 찾기(Chromium에서 각각 세분 단계 한 번)를 확인하고, 세분 확인 안내는 다시 연 설계의 고정 메시 찾기로 확인합니다. 세 층 conformal coated unbacked coplanar 카탈로그 템플릿의 찾기 15건(시작값, 검증 입력, 좁은·넓은 목표)을 네이티브로 재면 모두 세분 메시에서 0.5 Ω 안에 끝났고(가장 큰 메시 232,185점, 39–121 s), 보정이 필요했던 것은 원래 실패하던 찾기 하나뿐이었습니다(세분 단계 한 번, +0.539 → +0.005 Ω). 비용표에서 유일하게 오류로 끝나던 카탈로그 찾기 `coupled_layered_conformal_coated_unbacked_coplanar`를 다시 재니 91 s(평가 11회)에 끝나 더는 오류 행이 아닙니다. `tools/web_cost/summarize.py --replace-search`는 나중 파일이 같은 템플릿의 앞 기록을 바꾸게 합니다([COST.ko.md](workbench/COST.ko.md#선폭-찾기-기본값)).

- Fixed (workbench): **Export .sNp** in the loss & channel module suggested `_.s2p` for every Touchstone file named without ASCII letters, so `원본.s2p` and `측정.s2p` downloaded under the same name. The suggested name now keeps letters, marks and digits of every script (NFC), so they download as `원본.s2p` and `측정.s2p`; ASCII names are unchanged, and the extension of the exported port count is added once. Path separators, control and invisible format characters still become `_`, leading dots are dropped, and a name without a letter or digit becomes `network.sNp`. The exported text is unchanged ([CHANNEL.md](workbench/CHANNEL.md)).
  수정(workbench): 손실·채널 모듈의 **Export .sNp**가 ASCII 글자가 없는 Touchstone 파일 이름에 모두 `_.s2p`를 제안해 `원본.s2p`와 `측정.s2p`가 같은 이름으로 내려받혔습니다. 이제 제안 이름은 모든 문자 체계의 글자·결합 부호·숫자를 남기므로(NFC) `원본.s2p`, `측정.s2p`로 내려받힙니다. ASCII 이름은 그대로이고, 내보내는 포트 수의 확장자를 한 번 붙입니다. 경로 구분자, 제어 문자와 보이지 않는 서식 문자는 그대로 `_`가 되고, 앞의 점은 지우며, 글자나 숫자가 없는 이름은 `network.sNp`가 됩니다. 내보내는 텍스트는 바뀌지 않습니다([CHANNEL.ko.md](workbench/CHANNEL.ko.md)).

- Per-face roughness on a microstrip: `sipi.transmission-line/11` holds the fields of version 10 and delegates to the new `sipi.method-transmission-line/4`. Under a bottom ground with open top and sides (microstrips, single or coupled, and grounded coplanar lines) it also runs `surface-faces` conductors with the panel method, which is then their default, through the new `sipi.grounded-face-panel-transmission-line/1`: one `galerkin.panel_electrostatics.solve_grounded_rectangle_edges` solve (OpenPhysics 0514fce8) gives each straight face's current Gram, each edge is labelled bottom/top/left/right by its end points, and each face's metal and roughness multiply its own part (R = Σ Re Zs_b · parts_b). Its whole-conductor result is, bit for bit, the one the whole-surface panel line uses. With the same metal on every face a single microstrip and a coupled pair reproduce the version-10 whole-conductor line (C, G bit-identical; R, L, S within 1e-12); a rough top or bottom face alone adds an independently written Hammerstad law times that face's part (1e-10); the faces sum to the whole Gram within 1e-12. Against an independent scikit-fem quadratic volume solution (`tests/sipi/test_crosscheck_skfem_microstrip_faces.py`) every face entry agrees within 1.1e-2 at 128 panels per edge and the extrapolated limits within 1.2e-3. Versions 8 to 10 and method-line 1 to 3 keep refusing this combination with their old messages; every other input of version 11 runs what version 10 runs; open boxes still refuse per-face metals with the panel method. JSON Schemas for the three new schemas are generated.
  마이크로스트립의 면별 거칠기: `sipi.transmission-line/11`은 버전 10의 필드를 가지며 새 `sipi.method-transmission-line/4`에 맡깁니다. 아래 접지면에 윗면·옆면이 열린 단면(단일·결합 마이크로스트립, 접지 coplanar 선로)에서도 `surface-faces` 도체를 panel 방법으로 풀고(그곳의 기본값), 새 `sipi.grounded-face-panel-transmission-line/1`을 씁니다. `galerkin.panel_electrostatics.solve_grounded_rectangle_edges` 풀이 한 번(OpenPhysics 0514fce8)이 직선 면마다의 전류 Gram을 주고, 변은 끝점으로 아랫면·윗면·왼쪽·오른쪽 이름을 받으며, 각 면의 금속과 거칠기는 그 면의 몫에만 곱합니다(R = Σ Re Zs_b · parts_b). 도체 전체 결과는 전체 표면 panel 선로가 쓰는 결과와 비트 단위로 같습니다. 모든 면에 같은 금속을 주면 단일 마이크로스트립과 결합 쌍이 버전 10 도체 전체 선로와 같고(C·G 비트 동일, R·L·S 1e-12), 윗면이나 아랫면 하나만 거칠게 하면 따로 적은 Hammerstad 식과 그 면 몫의 곱만큼 더해지며(1e-10), 면의 합은 전체 Gram과 1e-12 안에서 같습니다. 독립 scikit-fem 2차 체적 해(`tests/sipi/test_crosscheck_skfem_microstrip_faces.py`)와 비교해 변당 128패널에서 모든 면 성분이 1.1e-2, 외삽 극한이 1.2e-3 안에서 맞습니다. 버전 8 ~ 10과 method-line 1 ~ 3은 이 조합을 예전 메시지로 계속 거절하고, 버전 11의 다른 입력은 버전 10과 똑같이 실행되며, 열린 상자는 panel 방법의 면별 금속을 계속 거절합니다. 새 스키마 세 개의 JSON Schema를 생성했습니다.

- Containers admit `sipi.transmission-line/11` in new versions only: `sipi.circuit/5`, `sipi.network-assembly/6`, `sipi.network-transforms/6`, `sipi.network-band/5` and `sipi.line-length-design/5` are their newest predecessors plus a nested /11 (and network-assembly/6 and network-transforms/6 where those nest). Earlier versions refuse it with `nested transmission-line/11 requires circuit/5, network-assembly/6, network-transforms/6, network-band/5 or line-length-design/5`, so their saved documents and results do not change; a wrapped per-face microstrip gives the standalone network, RLGC and terminal response bit for bit. JSON Schemas for the five new versions are generated.
  컨테이너는 새 버전에서만 `sipi.transmission-line/11`을 받습니다. `sipi.circuit/5`, `sipi.network-assembly/6`, `sipi.network-transforms/6`, `sipi.network-band/5`, `sipi.line-length-design/5`는 가장 새 이전 버전에 중첩 /11(중첩되는 곳에서는 network-assembly/6·network-transforms/6)을 더한 것입니다. 이전 버전은 `nested transmission-line/11 requires circuit/5, network-assembly/6, network-transforms/6, network-band/5 or line-length-design/5`로 계속 거절하므로 저장 문서와 결과가 바뀌지 않으며, 감싼 면별 마이크로스트립은 선로 단독의 네트워크·RLGC·단자 응답과 비트 단위로 같습니다. 새 버전 다섯 개의 JSON Schema를 생성했습니다.

- Documentation deployment: follow the Wavebit release/manual GitHub Pages model, requiring successful product and documentation validation on the selected main/release revision. The static product-site assembler can include the matching bilingual documentation at `/docs/`; Pages and the product website are separate deployments. Publishing Python packages remains disabled.
  문서 배포: Wavebit처럼 릴리스 게시 또는 수동 실행으로 GitHub Pages를 배포하며, 선택한 main/릴리스 리비전의 제품·문서 검증 성공을 요구합니다. 제품 정적 사이트 조립 시 같은 리비전의 영·한 문서를 `/docs/`에 포함할 수 있습니다. Pages와 제품 웹사이트는 별도로 배포합니다. Python 패키지 게시 비활성화는 유지합니다.

- Documentation: add a searchable English/Korean Sphinx site using the PyData theme, task-based navigation, the existing 18 tutorials and a complete reference catalog. A docs-only build preserves canonical page paths across languages and links repository sources to the build revision; CI uploads a static artifact without deploying it. The overview now distinguishes supported bounded time, via and plane-pair models from general full-wave capabilities. Numerical implementations and examples are unchanged.
  문서: PyData 테마를 사용하는 검색 가능한 영·한 Sphinx 사이트를 추가했습니다. 작업별 탐색, 기존 안내서 18편과 전체 참고 문서 목록을 제공합니다. 계산 엔진 설치 없이 빌드하며 두 언어의 문서 경로를 통일하고 저장소 소스는 빌드 리비전으로 연결합니다. CI는 정적 산출물만 올리고 배포하지 않습니다. 개요의 낡은 미구현 설명은 현재 시간응답·비아·평면 쌍 모델의 범위와 한계에 맞췄습니다. 수치 구현과 예제는 바꾸지 않았습니다.

- Tools: `tools/web_cost/browser_search_timing.mjs` times the slow width search (`coupled_coated_unbacked_coplanar` at 100, 101 and 140 Ω, catalog starting values, 0.1–0.6 mm, tolerance 0.5 Ω) in a real browser through the staged app and its Worker, with the engine load timed separately, and writes each outcome, time, retry, width, impedances and heap with the OS, CPU, browser and commits as JSON. The new manual workflow **Browser search timing** runs it in the runner's Chrome on `ubuntu-latest`, `macos-15` and `windows-latest` and uploads the JSON; it runs only when dispatched and is not a required check (user decision, 2026-12-01). No product code or limit changes.
  도구: `tools/web_cost/browser_search_timing.mjs`가 느린 선폭 찾기(`coupled_coated_unbacked_coplanar`의 100·101·140 Ω, 카탈로그 시작값, 0.1–0.6 mm, 허용오차 0.5 Ω)를 실제 브라우저에서 스테이징한 앱과 그 Worker로 재고(엔진 적재는 따로 잼), 결과·시간·재시도·선폭·임피던스·힙을 OS·CPU·브라우저·커밋과 함께 JSON으로 씁니다. 새 수동 워크플로 **Browser search timing**이 이를 `ubuntu-latest`, `macos-15`, `windows-latest` 러너의 Chrome에서 돌리고 JSON을 올립니다. 직접 실행할 때만 돌며 필수 검사가 아닙니다(사용자 결정, 2026-12-01). 제품 코드와 한도는 바뀌지 않습니다.

- Workbench: the desktop application shows the expected time for this computer. It calculates natively, so its status line now reads `· expected on this computer about X s`, where X is the measured native one-core time (the browser estimate / 1.81, the median Pyodide ratio), instead of the browser time; no upper value is shown, because the browser upper value is the largest Pyodide ratio and the measurement has no native spread to bound one. The limit note compares that time with the request's limit (on the current table: the search that can run twice and estimates from an edited mesh). The browser and the hand-off for a computer are unchanged. The browser check `cost-browser.mjs` now also checks the fifteen-minute note in the status line while a search runs, in English and Korean ([COST.md](workbench/COST.md#in-the-desktop-application)).
  Workbench: 데스크톱 앱이 이 컴퓨터의 예상 시간을 보여 줍니다. 데스크톱은 네이티브로 계산하므로 상태줄이 브라우저 시간 대신 `· 이 컴퓨터에서 예상 약 X초`를 보여 주며, X는 측정한 단일 코어 네이티브 시간(브라우저 예상 / 1.81, Pyodide 비율의 중앙값)입니다. 브라우저의 최대값은 가장 큰 Pyodide 비율이고 측정에는 네이티브 최대값을 정할 분포가 없으므로 최대값은 보이지 않습니다. 한도 안내는 이 시간을 요청의 한도와 비교합니다(지금 표에서는 두 번 찾을 수 있는 찾기와 편집한 메시의 추정). 브라우저와 컴퓨터용 저장 안내는 그대로입니다. 브라우저 검사 `cost-browser.mjs`가 찾기가 도는 동안 상태줄의 15분 한도 안내도 영어·한국어로 확인합니다([COST.ko.md](workbench/COST.ko.md#데스크톱-앱에서)).

- Workbench: the expected time of a width search now comes from search rows measured again with the web defaults (0.5 Ω, search tolerance = tolerance / 2, the coarser search mesh of six templates, the point-limit retry of `coupled_coated_unbacked_coplanar`) for all 71 templates the catalog offers a search for, instead of rows measured with the earlier 0.1 Ω rule for 48 (31 of them ended in an error). 70 of 71 complete in 9.5–155 s on one native core (Xeon 2.30 GHz; the analyze and lossy-line rows and the Pyodide ratio 1.81/4.21 are unchanged from the 2.10 GHz measurement); `coupled_layered_conformal_coated_unbacked_coplanar` misses its refined check and stays an error row. Expected browser times fall, for example `coupled_coated_unbacked_coplanar` 477 → 281 s (up to 1109 → 653 s) and `grounded_coplanar` 395 → 112 s (920 → 260 s), so no measured search row reaches the fifteen-minute limit note any more (the retry template keeps its note, which follows the retry, not the time; an edited mesh is still estimated from its size); the 23 validated catalog templates get a measured estimate instead of none. `tools/web_cost/summarize.py --replace-search` replaces only search rows; `measure.py` also records the search mesh and `mesh_retry`.
  Workbench: 선폭 찾기의 예상 시간은 이제 웹 기본값(0.5 Ω, 찾기 허용오차 = 허용오차 / 2, 여섯 템플릿의 더 성긴 찾기 메시, `coupled_coated_unbacked_coplanar`의 점 한도 재시도)으로 다시 잰 찾기 행에서 나옵니다. 이전 0.1 Ω 규칙으로 48개 템플릿에서 잰 행(31개가 오류로 끝남) 대신, 카탈로그가 찾기를 제공하는 71개 모두를 쟀습니다. 네이티브 코어 하나(Xeon 2.30 GHz)에서 71개 중 70개가 9.5–155 s에 끝납니다. 계산·손실 선로 행과 Pyodide 배율 1.81/4.21은 2.10 GHz 측정 그대로입니다. `coupled_layered_conformal_coated_unbacked_coplanar`는 세분 확인을 놓쳐 오류 행으로 남습니다. 브라우저 예상 시간이 줄어(예: `coupled_coated_unbacked_coplanar` 477 → 281 s, 최대 1109 → 653 s; `grounded_coplanar` 395 → 112 s, 920 → 260 s) 측정된 찾기 행 가운데 15분 한도 안내에 닿는 행은 이제 없습니다(재시도 템플릿의 안내는 시간이 아니라 재시도를 따르므로 그대로이고, 메시를 바꾸면 여전히 메시 크기로 추정합니다). 검증된 카탈로그 템플릿 23개는 예상 시간이 없던 데서 측정값을 얻습니다. `tools/web_cost/summarize.py --replace-search`는 찾기 행만 바꾸고, `measure.py`는 찾기 메시와 `mesh_retry`도 기록합니다.

- Workbench: width searches, parameter studies and yield runs (live, or saved inputs of those kinds) now stop after fifteen minutes instead of five, in the browser and in the desktop application; every other calculation keeps five minutes (user decision, 2026-12-01). With the browser held to half a core (about 2.2 times slower), the `coupled_coated_unbacked_coplanar` searches at 101 and 140 Ω stopped at five minutes and finished in 595 and 576 s with the same results when the limit was raised; about five times slower, a search can still reach fifteen minutes. The limit note of the expected-time line names the limit of the request (`may reach the fifteen-minute limit`), so it now appears on five search rows and one lossy-line row of the table. The error says `Calculation exceeded the fifteen-minute limit.` for those requests. `tests/test_cost_table.py` keeps the browser and desktop rules equal; `tests/test_desktop.py` checks that a desktop job stops at its own limit.
  Workbench: 선폭 찾기, 매개변수 연구, 수율 계산(바로 실행하거나 그런 종류의 저장 입력)은 이제 브라우저와 데스크톱 앱에서 5분이 아니라 15분 뒤에 멈춥니다. 그 밖의 계산은 5분 그대로입니다(사용자 결정, 2026-12-01). 브라우저를 코어 절반으로 묶으면(약 2.2배 느림) `coupled_coated_unbacked_coplanar`의 101·140 Ω 찾기가 5분에서 멈췄고, 한도를 올리면 같은 결과로 595·576 s에 끝났습니다. 약 5배 느리면 15분에도 닿을 수 있습니다. 예상 시간 안내의 한도 문구는 요청의 한도를 적으므로(`15분 한도에 닿을 수 있음`) 이제 표의 찾기 행 다섯과 손실 선로 행 하나에 나옵니다. 그런 요청의 오류는 `Calculation exceeded the fifteen-minute limit.`입니다. `tests/test_cost_table.py`가 브라우저와 데스크톱 규칙을 같게 유지하고, `tests/test_desktop.py`가 데스크톱 작업이 제 한도에서 멈추는지 확인합니다.

- Fixed (workbench): in Korean, the engine loading stage of the status line ("verifying files", "starting Python" and the other four) was shown in English inside the Korean sentence, because the stage names had no Korean entries. They now read in Korean.
  수정(workbench): 한국어 화면에서 상태줄의 엔진 적재 단계("verifying files", "starting Python" 등 여섯)가 한국어 문장 안에 영어로 나왔습니다. 단계 이름에 한국어 항목이 없었기 때문이며, 이제 한국어로 나옵니다.

- Workbench: the expected-time line warns when a calculation may reach the app's five-minute limit. When the upper browser time of its cost-table row is 300 s or more (most width searches), the status line adds `· may reach the five-minute limit` and the hand-off for a computer adds `It may reach the five-minute limit.`; a width search of `coupled_coated_unbacked_coplanar` without an explicit mesh, which runs again on the coarser mesh after the point limit, also adds `(the search runs again if its first try stops at the mesh point limit)`. Measured in the browser (headless Chromium, engine already loaded), its form searches took 128 s and 256 s with a retry and 251 s without (140 Ω), up to 85 % of the limit; with the browser held to half a core (about 2.2 times slower) the 101 and 140 Ω searches stopped at the limit. The limit, the table and the search are unchanged; `tests/test_cost_table.py` keeps the limit equal to the browser and desktop transports and the template list equal to the adapter's.
  Workbench: 계산이 앱의 5분 한도에 닿을 수 있으면 예상 시간 안내가 이를 알립니다. 비용표 행의 브라우저 최대 시간이 300 s 이상이면(선폭 찾기 대부분) 상태줄에 `· 5분 한도에 닿을 수 있음`을, 컴퓨터용 저장 안내에 `5분 계산 한도에 닿을 수 있습니다.`를 덧붙입니다. 점 한도 뒤 거친 메시로 한 번 더 찾는 `coupled_coated_unbacked_coplanar`의 선폭 찾기는 메시를 직접 주지 않았으면 `(첫 찾기가 메시 점 한도에서 멈추면 한 번 더 찾음)`도 덧붙입니다. 브라우저에서(헤드리스 Chromium, 엔진 적재 뒤) 이 템플릿의 양식 찾기는 재시도로 128 s와 256 s, 재시도 없이 251 s(140 Ω)가 걸려 한도의 최대 85 %를 썼고, 브라우저를 코어 절반으로 묶으면(약 2.2배 느림) 101·140 Ω 찾기가 한도에서 멈췄습니다. 한도, 표, 찾기는 그대로이며, `tests/test_cost_table.py`가 한도를 브라우저·데스크톱 전송과, 템플릿 목록을 어댑터와 같게 유지합니다.

- Workbench checks: every browser-check driver uses one DevTools client, `workbench/tests/cdp.mjs` (`connect`, `callFunction`, `query`), instead of 56 copied wrappers, and passes ids, values, selectors and requests to fixed page functions as call arguments; no driver builds page code from values, which `drivers.test.mjs` now enforces. Assertions, waits and time limits are unchanged.
  Workbench 검사: 모든 브라우저 검사 드라이버가 복사해 둔 래퍼 56개 대신 DevTools 클라이언트 하나(`workbench/tests/cdp.mjs`: `connect`, `callFunction`, `query`)를 쓰고, id·값·선택자·요청을 고정된 페이지 함수에 호출 인자로 넘깁니다. 값으로 페이지 코드를 조립하는 드라이버는 없으며 `drivers.test.mjs`가 이를 지킵니다. 단언, 기다림, 시간 제한은 그대로입니다.

- Fixed: the time budgets of the eye and TDR calculations (`max_seconds` of `bit_eye`, `statistical_eye`, the equalization search, `sipi.eye/1` and `sipi.tdr/1`) are read from `time.perf_counter()` instead of `time.monotonic()`. On Windows the monotonic clock advances in ticks of about 15.6 ms, so a calculation that ended inside one tick read 0 s elapsed and a budget shorter than a tick was never exceeded; a test of a 1 ns budget passed or failed with the timing of the run. Budgets of seconds, the usual case, behave as before.
  수정: 아이·TDR 계산의 시간 예산(`bit_eye`, `statistical_eye`, 등화 탐색의 `max_seconds`, `sipi.eye/1`, `sipi.tdr/1`)을 `time.monotonic()` 대신 `time.perf_counter()`로 잽니다. Windows에서는 monotonic 시계가 약 15.6 ms 단위로 움직여, 한 틱 안에 끝난 계산은 경과 시간이 0 s로 읽히고 한 틱보다 짧은 예산은 초과되지 않았습니다. 1 ns 예산을 확인하는 시험이 실행 타이밍에 따라 통과하거나 실패했습니다. 흔히 쓰는 초 단위 예산의 동작은 그대로입니다.

- Workbench checks: eleven browser checks pass values to fixed page functions as CDP call arguments (`Runtime.callFunctionOn`) instead of writing them into evaluated code, the interface-text coverage test decodes `&amp;` last and strips tags in any case, and the static-site build also refuses inline scripts written in upper case. What the checks assert is unchanged.
  Workbench 검사: 브라우저 검사 11개가 값을 실행 코드에 써 넣지 않고 고정된 페이지 함수에 CDP 호출 인자(`Runtime.callFunctionOn`)로 넘깁니다. 화면 문구 범위 시험은 `&amp;`를 마지막에 풀고 대소문자와 관계없이 태그를 걷어내며, 정적 사이트 빌드는 대문자로 쓴 인라인 스크립트도 거부합니다. 검사가 단언하는 내용은 그대로입니다.

- New `sipi.corner-impedance-design/2`: `CornerImpedanceDesignDocument` nests `sipi.impedance-design/5` and `/6` (search tolerance, and the v2 default template boxes of version 6) with the `check` refinement policy, which repeats the version 4 search and corner check, so it gives the same history, result and failed receipt as the same inputs in version 1. The `root` policy is refused before any field solve with the reason: a refined-mesh root with the corner snapshot is not defined. The constructor writes version 2 only for a nested version 5 or 6 design; version 1 is unchanged byte for byte, and its refusal of a nested version 5 or 6 now names version 2.
  새 `sipi.corner-impedance-design/2`: `CornerImpedanceDesignDocument`가 `sipi.impedance-design/5`·`/6`(검색 허용오차, 버전 6의 v2 기본 템플릿 상자)을 `check` 세분 정책으로 내포합니다. 이 정책은 버전 4 역산과 모서리 검사를 그대로 반복하므로, 같은 입력의 버전 1과 같은 이력·결과·실패 영수증을 냅니다. `root` 정책은 장 풀이 전에 이유와 함께 거부합니다(모서리 사본과 함께 세분 메시에서 근을 다시 잡는 방법이 정의되지 않음). 생성자는 내포 설계가 버전 5·6일 때만 버전 2를 쓰고, 버전 1은 바이트 단위로 그대로이며, 내포된 버전 5·6을 거부하는 메시지가 이제 버전 2를 안내합니다.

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

- Tools: `tools/width_search/drift.py` measures, for each workbench form template at the catalog starting values, the impedance on the default mesh, on the width search's mesh and on its refined check mesh, at the starting width and both search bounds. It records the refinement drift and the mesh points, or the stage that reached the point limit. Measurement only; no engine code changes.
  도구: `tools/width_search/drift.py`가 workbench 양식 템플릿마다 카탈로그 시작값에서 기본 메시·선폭 찾기 메시·세분 확인 메시의 임피던스를 시작 선폭과 찾기 범위 양 끝에서 잽니다. 세분 차이와 메시 점 수, 또는 점 한도에 닿은 단계를 기록합니다. 측정 전용이며 엔진 코드는 바뀌지 않습니다.
- Workbench: low-frequency handling of the eye and TDR screens follows the engine's DC rules (merged `claude/sipi-eye-independent-comparison` @ cb8485b: dc `model`, the even two-sample extrapolation, the extrapolated-band warning, scikit-rf cross-checks). A new **Automatic** choice (the default for new forms) asks the adapter (`dc-choice`, no field solve) and uses `given` for data from 0 Hz, `model` when every nested model has a 0 Hz response (`sipi.model_dc.with_dc_sample`), otherwise `extrapolate`; the chosen value and the reason are shown, the engine's refusal of `model` in its own words with a guidance line. Any value can still be chosen; opened documents keep theirs. The engine's DC notes keep their words and get a guidance line. A loss calculation that the fast loss path refuses for a wide line (`box_size: width/height must lie in [0.25, 4]`) shows the engine message with guidance toward `current_method "volume-p1"`; the guided form's loss failure now shows the engine's own message. No harness expectation changed with the engine merge; two browser checks now expect Automatic instead of a preselected `given` and check that 0 Hz data still resolve to `given`.
  Workbench: 아이·TDR 화면의 저주파 처리가 엔진의 DC 규칙을 따른다(`claude/sipi-eye-independent-comparison` @ cb8485b 병합: dc `model`, 짝함수 두 표본 외삽, 외삽 대역 경고, scikit-rf 교차 시험). 새 **자동** 선택(새 양식의 기본)은 어댑터(`dc-choice`, 전계 풀이 없음)에 물어 0 Hz부터의 데이터는 `given`, 안의 모든 모델에 0 Hz 응답이 있으면 `model`(`sipi.model_dc.with_dc_sample`), 그 밖은 `extrapolate`를 쓴다. 고른 값과 이유를 보이며, `model` 거절은 엔진 원문과 안내 한 줄로 보인다. 다른 값을 직접 고를 수 있고 연 문서는 자기 값을 유지한다. 엔진의 DC 메모는 원문 그대로 두고 안내를 붙인다. 넓은 선로라 빠른 손실 경로가 거절한 손실 계산(`box_size: width/height must lie in [0.25, 4]`)은 엔진 메시지와 `current_method "volume-p1"` 안내를 보이며, 안내 양식의 손실 실패도 이제 엔진 메시지를 그대로 보인다. 엔진 병합으로 바뀐 하니스 기대값은 없고, 브라우저 검사 두 곳은 미리 고른 `given` 대신 자동을 기대하며 0 Hz 데이터가 여전히 `given`이 되는지 확인한다.
- Workbench: module 4 (`#/power`) is a working screen for the engine's power delivery network (merged `claude/sipi-pi-stage1-hardening` @ db7ebf2, `sipi.pdn/1`, experimental). The form builds the plane pair (outline and holes, separation, wideband or constant dielectric, copper `finite` or `skin`), the port table (load, decoupling capacitor with C/ESR/ESL/mounting L, regulator with R/L, open), the target (supply ripple or impedance, band), method (`modal`, `cavity`, `direct`), frequency grid, refinement, output and budgets. New documents set `refinement.seed_resonances` and `minima` and `output: {plane_network: false, violation_details: true}`; opened documents keep their own values and numbers byte for byte. Results: |Z(f)| of each load on log–log axes with the target, the checks, the bands above the target with the engine's `dips` label, engine notes and diagnostics as written with a guidance line in the interface language. Adapter actions `pdn-document`, `pdn-run` (the `sipi run` receipt; the `direct` method gets one evaluation per frequency in the controls) and `pdn-open`. The engine's size limits are shown; on phones a heavy run (over 1.2 wavelengths across, `direct` over 100 factorizations, 30 ports, a fine explicit mesh, or a run the engine would refuse) is saved for a computer as `sipi-pdn.json`. Korean throughout. See `workbench/POWER.md`.
  Workbench: 모듈 4(`#/power`)가 엔진의 전원 분배망(`claude/sipi-pi-stage1-hardening` @ db7ebf2 병합, `sipi.pdn/1`, 실험 기능)을 다루는 화면이 됐다. 양식은 평면 쌍(외곽·구멍, 간격, 광대역 또는 일정 유전체, 구리 `finite`·`skin`), 포트 표(부하, C/ESR/ESL/실장 L의 디커플링 커패시터, R/L의 레귤레이터, 개방), 목표(전원 리플 또는 임피던스, 대역), 방법(`modal`, `cavity`, `direct`), 주파수 격자, 세분, 출력, 예산을 만든다. 새 문서는 `refinement.seed_resonances`·`minima`와 `output: {plane_network: false, violation_details: true}`를 쓰고, 연 문서는 자기 값과 수치를 바이트 단위로 유지한다. 결과: 각 부하의 |Z(f)| 로그-로그 그림과 목표, 판정, 엔진의 `dips` 표지가 붙은 목표 초과 대역, 엔진 원문 메모·진단과 화면 언어 안내. 어댑터 동작 `pdn-document`, `pdn-run`(`sipi run` 영수증; `direct` 방법은 controls에 주파수마다 평가 한 번), `pdn-open`. 엔진의 크기 한도를 보여 주고, 휴대전화에서는 무거운 실행(가로 1.2파장 초과, `direct` 인수분해 100번 초과, 포트 30개, 세밀한 지정 메시, 엔진이 거부할 실행)을 `sipi-pdn.json`으로 컴퓨터에 넘긴다. 한국어 전부 지원. `workbench/POWER.ko.md` 참고.

- Workbench: 9 of the 24 catalog templates without a form now offer **Find a value** and **Tolerance study**, each with the automatic search-mesh policy of its nearest form template: `layered_conformal_coated_microstrip`, `layered_coated_grounded_coplanar`, `layered_unbacked_coplanar`, `coupled_layered_coated_microstrip`, `coupled_layered_conformal_coated_grounded_coplanar`, `asymmetric_coupled_layered_coated_microstrip` and `asymmetric_coupled_layered_conformal_coated_microstrip` (left width only), `asymmetric_layered_broadside_stripline` (lower width only) and `tapered_layered_broadside_stripline` (lower or upper width). They passed criteria fixed before the runs (two inputs, initial and refined residual within 0.1 Ω, 300,000 points, 300 s, monotone history, range refusal, corner and uniform studies); the other 15 failed the refined check or the point limit with version-2 boxes and still offer only Calculate. `workbench/CATALOG_TOOLS.md` (EN/KO) records the method and per-template times and mesh points; a form template run the same way (`layered_microstrip`) also exceeds the point limit for one input. The adapter's saved search document now takes the catalog quantity (same as the forms' sets for the 48). New check `test_catalog_search.py` (22); the 48 forms, their policies, limits and tolerances are unchanged.
  Workbench: 양식 없는 카탈로그 템플릿 24개 중 9개가 이제 **Find a value**와 **Tolerance study**를 제공하며, 각각 가장 가까운 양식 템플릿의 자동 탐색 메시 정책을 쓴다: `layered_conformal_coated_microstrip`, `layered_coated_grounded_coplanar`, `layered_unbacked_coplanar`, `coupled_layered_coated_microstrip`, `coupled_layered_conformal_coated_grounded_coplanar`, `asymmetric_coupled_layered_coated_microstrip`·`asymmetric_coupled_layered_conformal_coated_microstrip`(왼쪽 선폭만), `asymmetric_layered_broadside_stripline`(아래 선폭만), `tapered_layered_broadside_stripline`(아래 또는 위 선폭). 실행 전에 고정한 기준(입력 둘, 처음·세분 잔차 0.1 Ω 이내, 300,000점, 300 s, 단조 이력, 범위 거부, corners·균등 연구)을 통과했다. 나머지 15개는 버전 2 상자에서 세분 검사나 점 한도에 걸려 계속 Calculate만 제공한다. `workbench/CATALOG_TOOLS.md`(영·한)에 방법과 템플릿별 시간·메시 점 수를 적었다. 같은 방식으로 돌린 양식 템플릿(`layered_microstrip`)도 입력 하나에서 점 한도를 넘는다. 어댑터의 탐색 저장 문서는 이제 카탈로그 양을 쓴다(48개에서는 양식 집합과 같음). 새 검사 `test_catalog_search.py`(22개). 48개 양식과 그 정책·한계·허용오차는 그대로다.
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

- New design versions with the v2 default template boxes: `box_rule='v2'` makes `ImpedanceDesignDocument` write `sipi.impedance-design/6`, `PairImpedanceDesignDocument` `sipi.pair-impedance-design/3` and `SampledImpedanceDesignDocument` `sipi.sampled-impedance-design/2`. Each records `box_rule: "v2"` and validates and solves through a `sipi.impedance-study/5` plan, so every candidate and the nominal mesh use v2 boxes. Impedance design /6 is version 5 plus `box_rule`: material evaluation, material bindings and search tolerance are present only when given, `refinement` is always written (`{"policy": "check"}` when not given) and a corrected root adds `basis` and `search_parameter` as in version 5. Pair design /3 adds material bindings only when given. `sipi.corner-impedance-design/1` refuses a nested impedance design /6 as it refuses version 5. The default `box_rule='v1'` writes the earlier versions byte for byte; the saved-document fixture from main `8f08849` is unchanged. Recorded values and tolerances are unchanged.
  v2 기본 템플릿 상자를 쓰는 새 설계 버전: `box_rule='v2'`를 주면 `ImpedanceDesignDocument`는 `sipi.impedance-design/6`, `PairImpedanceDesignDocument`는 `sipi.pair-impedance-design/3`, `SampledImpedanceDesignDocument`는 `sipi.sampled-impedance-design/2`를 씁니다. 각각 `box_rule: "v2"`를 기록하고 `sipi.impedance-study/5` 계획으로 검증·계산하므로 모든 후보와 nominal 메시가 v2 상자를 씁니다. impedance design /6은 버전 5에 `box_rule`을 더한 것입니다. 재료 평가, 재료 바인딩, 탐색 허용오차는 줄 때만 있고, `refinement`는 항상 기록하며(주지 않으면 `{"policy": "check"}`), 고친 근이면 버전 5처럼 `basis`와 `search_parameter`가 더해집니다. pair design /3은 재료 바인딩을 줄 때만 더합니다. `sipi.corner-impedance-design/1`은 버전 5처럼 중첩된 impedance design /6을 거부합니다. 기본값 `box_rule='v1'`은 이전 버전을 바이트 단위로 같게 쓰며, main `8f08849` 저장 문서 픽스처는 그대로입니다. 기록값과 허용오차는 그대로입니다.

- New `sipi.impedance-study/5`: `ImpedanceStudyDocument(..., box_rule='v2')` builds the nominal section, its resolved mesh and every sample with the v2 default template boxes and records `box_rule: "v2"`; automatic box parameters stay null, so each sample gets the v2 box of its own dimensions. Version 5 takes every option of versions 1–4 (`fixed_plane_spacing_m` always present, materials and material bindings when given). The default `box_rule='v1'` writes versions 1–4 byte for byte as before. Documents that nest a study (corner, line-quantity, panel, shape, FEM-shape, two-ground and yield documents) keep their versions and build a nested version 5 with v2 boxes; earlier SIPI releases reject it as an unsupported schema. Saved documents now look template factories up only through their box rule (`_template_registry._factory`), which a test enforces, and a fixture of 100 saved documents written on main `8f08849` checks that every earlier version gives the same text and the same rebuilt sections. Recorded values and tolerances are unchanged.
  새 `sipi.impedance-study/5`: `ImpedanceStudyDocument(..., box_rule='v2')`는 nominal 단면, 해결한 메시, 모든 표본을 v2 기본 템플릿 상자로 만들고 `box_rule: "v2"`를 기록합니다. 자동 상자 인자는 null로 남아 각 표본이 자기 치수의 v2 상자를 받습니다. 버전 5는 버전 1–4의 모든 선택을 받습니다(`fixed_plane_spacing_m`는 항상, 재료와 재료 바인딩은 줄 때만). 기본값 `box_rule='v1'`은 버전 1–4를 이전과 바이트 단위로 같게 씁니다. 연구를 중첩하는 문서(corner, line-quantity, panel, shape, FEM-shape, two-ground, yield 문서)는 자기 버전을 유지하고 중첩된 버전 5를 v2 상자로 만듭니다. 이전 SIPI는 이를 지원하지 않는 스키마로 거부합니다. 저장 문서는 이제 상자 규칙을 거쳐서만 템플릿 팩토리를 찾고(`_template_registry._factory`) 시험이 이를 강제합니다. main `8f08849`에서 쓴 저장 문서 100개 픽스처로 이전 모든 버전이 같은 텍스트와 같은 재생성 단면을 내는지 확인합니다. 기록값과 허용오차는 그대로입니다.

- `import sipi` no longer loads `scipy.signal`, `scipy.optimize`, `scipy.integrate`, `scipy.interpolate`, `scipy.stats` or `scipy.ndimage`: the 30 module-level imports of `lsim`, `nnls`, `least_squares`, `brentq`, `linear_sum_assignment`, `solve_ivp`, `ndtr`, `betaincinv` and `cKDTree` in 29 modules now sit inside the functions that call them. Public API, signatures and results are unchanged. Loaded scipy modules drop from 534 to 222 natively (486 to 198 in Pyodide 0.29.5); `import sipi` takes 593 ms instead of 914 ms with peak RSS 74 instead of 107 MiB on Linux, and 2.06 s instead of 3.27 s with a 90 instead of 109 MB WebAssembly heap in Pyodide under Node. A fresh-interpreter test guards the list; tests that replaced these functions now patch the scipy attribute.
  `import sipi`가 더 이상 `scipy.signal`, `scipy.optimize`, `scipy.integrate`, `scipy.interpolate`, `scipy.stats`, `scipy.ndimage`를 적재하지 않습니다. 모듈 29개에 있던 `lsim`, `nnls`, `least_squares`, `brentq`, `linear_sum_assignment`, `solve_ivp`, `ndtr`, `betaincinv`, `cKDTree`의 모듈 수준 import 30개를 이것들을 호출하는 함수 안으로 옮겼습니다. 공개 API, 시그니처, 결과는 그대로입니다. 적재되는 scipy 모듈은 네이티브에서 534개에서 222개로(Pyodide 0.29.5에서 486개에서 198개로) 줄었습니다. `import sipi`는 Linux에서 914 ms 대신 593 ms가 걸리고 최대 RSS는 107 MiB 대신 74 MiB이며, Node의 Pyodide에서는 3.27 s 대신 2.06 s가 걸리고 WebAssembly 힙은 109 MB 대신 90 MB입니다. 새 인터프리터 시험이 이 목록을 지키며, 이 함수들을 바꿔 끼우던 시험은 이제 scipy 속성을 패치합니다.

- New `sipi.impedance-design/5` and `seek_impedance(..., refinement=...)`: with `{"policy": "root", "max_refined_evaluations": 3}` (1–8), a width search whose refined-mesh check misses no longer fails. It corrects the parameter on the refined mesh by secant steps within the original bounds and budget, records them as stage `root` with one requested-mesh solve after them (`root-search`), and returns `basis: "refined"` with `search_parameter`. Refusals give the reason (step limit, bounds, budget, no slope, or a refined mesh past the point limit, now with "coarsen the search mesh"). The default policy `check` and versions 1–4 are unchanged: same search, results and failed receipts. Version 5 with `check` equals version 4 in history and failed receipt (test). `corner-impedance-design/1` refuses a nested version 5. `tools/design_refined_root/study.py` measures the policy on the workbench form templates.
  새 `sipi.impedance-design/5`와 `seek_impedance(..., refinement=...)`: `{"policy": "root", "max_refined_evaluations": 3}`(1–8)이면 세분 메시 확인이 목표를 벗어난 선폭 찾기가 더 이상 실패하지 않습니다. 원래 범위와 예산 안에서 할선 단계로 세분 메시 위의 변수를 고쳐 잡고, 이를 stage `root`로, 그 뒤 요청 메시 풀이 한 번을 `root-search`로 기록하며, `basis: "refined"`와 `search_parameter`를 돌려줍니다. 거부는 이유(단계 한도, 범위, 예산, 기울기 없음, 점 한도를 넘는 세분 메시 — 이제 "coarsen the search mesh" 안내)를 밝힙니다. 기본 정책 `check`와 v1–4는 그대로입니다(같은 찾기·결과·실패 영수증). `check`인 v5는 이력과 실패 영수증이 v4와 같습니다(시험). `corner-impedance-design/1`은 중첩 v5를 거부합니다. `tools/design_refined_root/study.py`가 workbench 양식 템플릿에서 이 정책을 잽니다.

- Default panel controls under one bottom ground (open top and sides) now set `ground_modes` from the section: the next power of two at least 5 × (box width / height of the lowest conductor above the ground), from 512 to 4096 (`sipi.default_line.default_panel_controls`). With typical inputs of all 76 templates this changes only `cutout_reference_microstrip` with v2 boxes (ratio 200 → 1024), whose default loss line now completes instead of failing. Other templates write the same controls as before, and explicit controls are used as given. Two-ground and open sections are unchanged. Measured on the cutout: ratios 200–1333 complete by default (11.6–27.8 s for one frequency), and ratios of 2000 or more fail at the 4096 maximum with a `PanelCurrentError` that now names `volume-p1` only.
  아래 접지 하나(위·옆 개방)의 기본 panel 제어가 단면에서 `ground_modes`를 정합니다. 5 × (상자 폭 / 접지 위 가장 낮은 도체 높이) 이상인 2의 거듭제곱 중 가장 작은 값을 512–4096 범위에서 씁니다(`sipi.default_line.default_panel_controls`). 76개 템플릿 전형 입력에서는 v2 상자의 `cutout_reference_microstrip`(비율 200 → 1024)만 바뀌며, 그 기본 손실 선로가 이제 실패하지 않고 완료됩니다. 다른 템플릿은 전과 같은 제어를 기록하고, 명시한 제어는 그대로 씁니다. 두 접지·접지 없음은 바뀌지 않습니다. cutout 실측: 비율 200–1333은 기본값으로 완료(주파수 1개 11.6–27.8 s), 2000 이상은 최대 4096에서 실패하며 `PanelCurrentError`가 이제 `volume-p1`만 안내합니다.

- Docs: add seven eye and signal-quality tutorials in English and Korean (`docs/packages/sipi/tutorials/12`–`18`), marked as using the experimental eye functions: a line-model channel to a terminated pulse response with its diagnostics, bit and statistical eyes at target BERs, FFE/CTLE/DFE, NEXT/FEXT aggressors on microstrip and stripline, a saved `sipi.eye/1` with a Touchstone channel run by `sipi run`, NRZ against PAM4 with level mismatch, and constant tan δ against a causal model. Every code block runs in `tests/docs/test_examples.py` (4.5–9.2 s per page); the glossary gains 16 eye terms and the partition tables the pages' estimated times. Code and results are unchanged.
  문서: 아이·신호 품질 안내서 일곱 편을 영·한으로 더합니다(`docs/packages/sipi/tutorials/12`–`18`, 실험 단계 아이 함수 사용을 명시). 선로 모델 채널에서 종단 펄스 응답과 진단, 목표 BER의 비트·통계 아이, FFE/CTLE/DFE, 마이크로스트립·스트립라인의 NEXT/FEXT 공격자, Touchstone 채널을 담은 저장 `sipi.eye/1`과 `sipi run`, 준위 불일치를 포함한 NRZ 대 PAM4, 일정한 tan δ 대 인과 모델입니다. 모든 코드 블록은 `tests/docs/test_examples.py`에서 실행되며(편당 4.5–9.2초), 용어집에 아이 용어 16개, 분할 표에 예상 시간이 더해집니다. 코드와 결과는 바뀌지 않습니다.

- Docs: every public name of `sipi` now has its own docstring and names its units; `python tools/api_reference.py --gaps` reports 0 and 0 (was 17 without a docstring and 156 without units). The 17 result classes say what they hold; one shared paragraph in `sipi.templates` ends every template factory's docstring (lengths in metres, eps_r and tan_delta dimensionless); the time-domain ladder classes and the remaining names list the units the code already saves or writes (`R_ohm_per_m`, `time_s`, `relaxation_hz`, …). The gap report also counts units written as `(V)` or after is/are. Behaviour, signatures and checks are unchanged; the API reference is regenerated.
  문서: `sipi`의 모든 공개 이름이 자기 docstring을 갖고 단위를 말합니다. `python tools/api_reference.py --gaps`가 0과 0을 보고합니다(전에는 docstring 없음 17, 단위 없음 156). 결과 클래스 17개는 담는 내용을 설명하고, `sipi.templates`의 공통 문단 하나가 모든 템플릿 팩토리 docstring 끝에 붙으며(길이는 m, eps_r·tan_delta는 무차원), 시간 영역 사다리 계열과 나머지 이름은 코드가 이미 저장·출력하는 단위(`R_ohm_per_m`, `time_s`, `relaxation_hz` 등)를 적습니다. 빈틈 보고는 `(V)`나 is/are 뒤에 쓴 단위도 셉니다. 동작·시그니처·검사는 바뀌지 않으며 API 참조를 다시 생성했습니다.

- Docs: add a generated public API reference (`docs/packages/sipi/api.md`, +Korean): each of the 313 names of `sipi.__all__`, grouped by defining module, with its signature, the first paragraph of its docstring, the units the docstring names and the page that describes it; the Korean page keeps names and signatures and links each name to its Korean page. `tools/api_reference.py` (standard library `inspect` only) writes the pages, `--check` fails when they are out of date and `--gaps` lists public names with no docstring (17, generated dataclass docstrings counted as none) or whose docstring names no unit although a parameter is a physical quantity (156); `tools/tests/test_api_reference.py` checks the pages and the report. Code and docstrings are unchanged.
  문서: 생성되는 공개 API 참조(`docs/packages/sipi/api.md`, 한국어 포함)를 더합니다. `sipi.__all__`의 이름 313개를 정의 모듈별로 모아 시그니처, docstring 첫 단락, docstring이 말하는 단위, 설명 문서를 적고, 한국어 쪽은 이름·시그니처를 그대로 두고 한국어 문서로 연결합니다. `tools/api_reference.py`(표준 라이브러리 `inspect`만 사용)가 문서를 쓰고, `--check`는 문서가 오래되면 실패하며, `--gaps`는 docstring이 없는 이름(17개, 자동 생성된 dataclass docstring은 없음으로 셈)과 물리량 매개변수가 있는데 단위를 말하지 않는 이름(156개)을 나열합니다. `tools/tests/test_api_reference.py`가 문서와 보고를 확인합니다. 코드와 docstring은 바뀌지 않습니다.

- Docs: add an English/Korean glossary (`docs/packages/sipi/glossary.md`, 40 terms with the standard Korean translation, the variants not to use, a one-line meaning and a related page) and `tools/doc_terms.py`, whose `--check` reports a listed variant in the prose of a Korean page (code, inline code, link targets and comments are exempt) and whose `--fix` replaces it with the standard term and adjusts the following particle; `tools/tests/test_doc_terms.py` runs the check on the repository. The Korean pages now use the standard terms: 318 replacements in 133 pages (for example 샘플→표본, 샘플링→표집, 커패시턴스→정전용량, 세분화→세분, 손실탄젠트→손실 탄젠트, 전도율→전도도, 공면→코플래너, 박스→상자). Meanings, code and English pages are unchanged.
  문서: 영·한 용어집(`docs/packages/sipi/glossary.md`, 용어 40개마다 한국어 표준 번역·쓰지 말 변형·한 줄 뜻·관련 문서)과 `tools/doc_terms.py`를 더합니다. `--check`는 한국어 문서 본문(코드·인라인 코드·링크 대상·주석 제외)에 나온 변형을 보고하고, `--fix`는 표준 용어로 바꾸며 뒤따르는 조사를 맞춥니다. `tools/tests/test_doc_terms.py`가 저장소 전체를 점검합니다. 한국어 문서를 표준 용어로 맞췄습니다: 133쪽에서 318곳(예: 샘플→표본, 샘플링→표집, 커패시턴스→정전용량, 세분화→세분, 손실탄젠트→손실 탄젠트, 전도율→전도도, 공면→코플래너, 박스→상자). 뜻·코드·영문 문서는 바뀌지 않습니다.

- Docs: add five loss-and-channel tutorials in English and Korean (`docs/packages/sipi/tutorials/07`–`11`): S-parameters and RLGC of a transmission-line/8 line, Touchstone writing, reading, comparison and renormalization, mixed-mode Sdd/Scc/Scd with terminated NEXT/FEXT, a network-assembly/2 channel of a capacitor, a line and a pad, and a periodic clock response. Every code block runs in `tests/docs/test_examples.py` (about 11 s in all) and the partition tables carry their estimated times. Code and results are unchanged.
  문서: 손실·채널 안내서 다섯 편을 영·한으로 더합니다(`docs/packages/sipi/tutorials/07`–`11`). transmission-line/8 선로의 S 파라미터와 RLGC, Touchstone 쓰기·읽기·비교·재정규화, 혼합 모드 Sdd/Scc/Scd와 종단된 NEXT/FEXT, 커패시터·선로·패드의 network-assembly/2 채널, 주기 클록 응답입니다. 모든 코드 블록은 `tests/docs/test_examples.py`에서 실행되며(합계 약 11초) 분할 표에 예상 시간이 들어갑니다. 코드와 결과는 바뀌지 않습니다.

- Docs: add six getting-started tutorials for engineers new to SIPI, in English and Korean (`docs/packages/sipi/tutorials/`): installation and a first microstrip, a 100 Ω differential-pair width search, causal layer materials with metal loss, a tolerance study with a yield bound, saved inputs with `sipi run` and receipts, and reading accuracy (mesh, v1/v2 boxes, published comparisons). Every code block runs in `tests/docs/test_examples.py` (about 30 s in all); the overview and README link to them, and the partition tables carry their estimated times. Code and results are unchanged.
  문서: SIPI를 처음 쓰는 엔지니어를 위한 시작 안내서 여섯 편을 영·한으로 더합니다(`docs/packages/sipi/tutorials/`). 설치와 첫 마이크로스트립, 100 Ω 차동 쌍 선폭 탐색, 층별 인과 재료와 금속 손실, 수율 한계가 있는 공차 연구, 저장 입력과 `sipi run`·영수증, 정확도 읽기(메시, v1/v2 상자, 공개 비교)입니다. 모든 코드 블록은 `tests/docs/test_examples.py`에서 실행되며(합계 약 30초), 개요와 README가 안내서로 연결하고 분할 표에 예상 시간이 들어갑니다. 코드와 결과는 바뀌지 않습니다.

- `time_domain.dc: "model"` in `sipi.eye/1` and `sipi.tdr/1` (new enum value): the nested network model is evaluated at 0 Hz as well (one more frequency, counted in `max_evaluations`) and used as given. Available for `rlgc`, `lumped-network`, `volume-line` (exact DC branch), perfect-conductor transmission lines, ideal junctions and their transformations/assemblies; Touchstone data, surface-impedance conductor lines (no DC: Rs ~ sqrt f -> 0, internal L ~ 1/sqrt f) and per-frequency loads are refused before any work with the path and reason. With `"extrapolate"`, a surface-conductor line adds a note naming a volume-line or 0 Hz data. A list already starting at 0 Hz gives the `"given"` result; `"given"`/`"extrapolate"` documents keep their bytes and results. On a 5 cm coupled microstrip volume-line (data to 1 GHz) the TDR final value was 0.00205 with `"model"` against 0.00384/0.00607 extrapolated from 40/100 MHz; the extra 0 Hz solve cost about 1.4 s. `"model"` fixes the DC level but not interpolation across the first data interval (eye precursor 5.6e-4 vs 5.2e-5 on 100 MHz data). Eye document page (EN/KO) adds "Choosing `dc`".
  `sipi.eye/1`·`sipi.tdr/1`의 `time_domain.dc: "model"`(새 enum 값): 중첩 네트워크 모델을 0 Hz에서도 평가하고(주파수 하나 추가, `max_evaluations`에 셈) 주어진 값처럼 씁니다. `rlgc`, `lumped-network`, `volume-line`(정확한 DC 분기), perfect 도체 전송 선로, ideal junction과 이들의 변환·조립에서 되며, Touchstone 자료, 표면 임피던스 도체 선로(DC 없음: Rs ~ sqrt f -> 0, 내부 L ~ 1/sqrt f), 주파수별 부하는 계산 전에 경로와 이유를 밝혀 거절합니다. `"extrapolate"`에서 표면 도체 선로는 volume-line이나 0 Hz 자료를 권하는 메모를 더합니다. 이미 0 Hz로 시작하는 목록은 `"given"` 결과와 같고, `"given"`/`"extrapolate"` 문서는 바이트·결과가 그대로입니다. 5 cm 결합 마이크로스트립 volume-line(1 GHz까지)에서 TDR 끝값은 `"model"` 0.00205, 40/100 MHz부터 외삽 0.00384/0.00607이었고 0 Hz 풀이 추가 비용은 약 1.4 s입니다. `"model"`은 DC 수준을 고치지만 첫 자료 구간의 보간은 고치지 않습니다(100 MHz 자료에서 아이 precursor 5.6e-4 대 5.2e-5). 아이 문서(영·한)에 "`dc` 고르기"를 더했습니다.

- Eye/TDR engine DC extrapolation (`dc="extrapolate"`): the DC value is now the even fit Re H = a + b f^2 through the first two delay-removed samples (a real impulse has an even real part) instead of extending |H| linearly. Against closed forms at 0 Hz with data from 10 MHz, its error is 1.3e-6..7.3e-5 for line S11 (earlier rule −2.5e-3..−1.7e-2) and 1.2e-7..1.6e-5 for S21 (up to 1.5e-3), and first-sample noise reaches DC with gain 1.37 instead of 2.24. New notes: "DC extrapolation is unreliable" when samples 2-3 give a DC more than `DC_SPREAD_NOTE = 1e-3` away (about 8 times the true error while the data resolve the reflection ripple), and clipping of a DC beyond max(1, max |H|). `sipi.eye/1` and `sipi.tdr/1` results with `dc: "extrapolate"` change (neither schema is released yet); `dc: "given"` results are unchanged. Re-measured: lossy-line extrapolated vs given DC 3.2e-8 → 1.65e-12, mismatched resampling 9.6e-7 → 1.10e-6 (interpolation-dominated, gate 2e-6 unchanged), TDR 60 Ω line without 0 Hz 0.0425 → 0.0303 (data too coarse for any two-sample rule; noted), scikit-rf `ntwk1.s2p` DC now differs by 1.1e-2 (different rules, reported; only same-input agreement is gated). Limitation: a sqrt(f) resistance down to DC is not even at 0 Hz; on a closed-form R0 + Rs sqrt(f) line both rules miss DC by 1e-3..5e-2 (the even fit about 1.4 times more) and the documented 125-frequency rough-copper eye run gained precursor (1.6e-4) and tail (2.0e-8) warnings; the unreliable-DC note appears and the docs ask for a 0 Hz sample. No tolerance was loosened.
  아이/TDR 엔진 DC 외삽(`dc="extrapolate"`): DC 값을 |H| 선형 연장 대신 지연을 제거한 처음 두 표본을 지나는 짝함수 맞춤 Re H = a + b f^2로 구합니다(실수 임펄스의 실수부는 짝함수). 10 MHz부터의 데이터와 0 Hz 닫힌 답 비교에서 선로 S11 오차 1.3e-6..7.3e-5(이전 −2.5e-3..−1.7e-2), S21 1.2e-7..1.6e-5(최대 1.5e-3)이고, 첫 표본 잡음의 DC 증폭은 2.24 대신 1.37입니다. 새 메모: 표본 2·3의 DC가 `DC_SPREAD_NOTE = 1e-3`보다 멀면 "DC 외삽 신뢰 불가"(데이터가 반사 물결을 분해하는 동안 실제 오차의 약 8배), max(1, max |H|)를 넘는 DC 자름. `dc: "extrapolate"`인 `sipi.eye/1`·`sipi.tdr/1` 결과가 바뀝니다(두 스키마 모두 아직 미출시). `dc: "given"` 결과는 그대로입니다. 다시 잰 값: 손실 선로 외삽 대 주어진 DC 3.2e-8 → 1.65e-12, 부정합 재표본 9.6e-7 → 1.10e-6(보간이 지배, 한도 2e-6 그대로), 0 Hz 없는 TDR 60 Ω 선로 0.0425 → 0.0303(어느 두 표본 규칙에도 너무 거친 데이터; 메모), scikit-rf `ntwk1.s2p` DC 차 1.1e-2(규칙이 달라 보고만, 같은 입력 일치만 한도). 한계: DC까지 sqrt(f)인 저항은 0 Hz에서 짝함수가 아니어서, 닫힌 답 R0 + Rs sqrt(f) 선로에서 두 규칙 모두 DC를 1e-3..5e-2 놓치고(짝함수 맞춤이 약 1.4배 더) 문서의 주파수 125개 거친 구리 아이 실행에 precursor(1.6e-4)·꼬리(2.0e-8) 경고가 생겼습니다. 신뢰 불가 메모가 나오며 문서는 0 Hz 표본을 권합니다. 허용오차는 완화하지 않았습니다.

- TDR/TDT independent comparison: `tests/sipi/test_tdr_crosscheck.py` compares the step responses with scikit-rf 2.2.0 `step_response` under matched conditions (DC included, window 1/Δf so grid and data frequencies coincide, same Gaussian on both sides, same n) for matched and mismatched lines, a 50–75–50 Ω section, TDT S21 and a coupled pair's Sdd11: they agree within 4e-15 once scikit-rf's start convention (its trapezoid subtracts y[0]/2, the whole raw difference of up to 1.2e-5) is accounted for; even-n time labels differ by n/(n−1) and samples are compared by index; `se2gmm(p=2)` equals `mixed_mode` within 4.4e-16. Documented: without a 0 Hz sample the eye engine's magnitude extrapolation set a 60 Ω line's DC reflection to 0.0425 (true 0; scikit-rf linear 4.6e-4).
  TDR/TDT 독립 비교: `tests/sipi/test_tdr_crosscheck.py`가 정합·부정합 선로, 50–75–50 Ω 구간, TDT S21, 결합 쌍 Sdd11의 계단 응답을 조건을 맞춰(DC 포함, 격자와 자료 주파수가 같도록 창 1/Δf, 양쪽에 같은 가우스, 같은 n) scikit-rf 2.2.0 `step_response`와 비교합니다. scikit-rf의 시작 관례(사다리꼴에서 y[0]/2를 뺌, 최대 1.2e-5인 원래 차이의 전부)를 반영하면 4e-15 안에서 같고, 짝수 n의 시간 라벨은 n/(n−1)배 다르므로 표본 번호로 비교하며, `se2gmm(p=2)`는 `mixed_mode`와 4.4e-16 안에서 같습니다. 문서에 적은 것: 0 Hz 표본이 없으면 아이 엔진의 크기 외삽이 60 Ω 선로의 DC 반사를 0.0425로 두었습니다(실제 0, scikit-rf 선형 4.6e-4).

- TDR layer peeling (experimental, lossless assumption): `tdr(..., peel_until=t)` and the optional `sipi.tdr/1` field `layer_peeling` add a profile with multiple reflections removed (Schur recursion on the band-limited reflection, layers dt/2 long, at most 16384 layers checked before calculation; documents without the field keep their bytes). Measured and fixed by tests: behind a 50–75–50 Ω section 0.006 Ω instead of the first-order 0.806 Ω; a four-step 65/40/80/55 Ω line within 0.0035 Ω with a 10 ps edge (first-order up to 5.28 Ω); loss is read as an impedance drift of about +R·Δx and −G·Z0²·Δx and is noted; noise up to 1e-3 per S11 sample was not amplified beyond the first-order reading; resolution is still set by the edge. The documentation tables these measurements. A loss-compensated profile remains out of scope.
  TDR 벗겨내기(실험, 무손실 가정): `tdr(..., peel_until=t)`와 `sipi.tdr/1`의 선택 필드 `layer_peeling`이 다중 반사를 걷어낸 프로파일을 더합니다(대역 제한 반사에 대한 Schur 재귀, 층 길이 dt/2, 계산 전에 확인하는 최대 16384층; 필드가 없는 문서는 바이트 그대로). 측정하고 시험으로 고정한 값: 50–75–50 Ω 구간 뒤 1차 0.806 Ω 대신 0.006 Ω, 65/40/80/55 Ω 네 계단 선로는 10 ps 에지에서 0.0035 Ω 안(1차는 최대 5.28 Ω), 손실은 약 +R·Δx와 −G·Z0²·Δx의 임피던스 기울기로 읽히며 메모로 알림, S11 표본당 1e-3까지의 잡음은 1차 읽기보다 커지지 않음, 분해능은 여전히 에지가 정함. 문서에 이 측정값을 표로 적었습니다. 손실 보정 프로파일은 여전히 범위 밖입니다.

- Add the saved TDR/TDT document `sipi.tdr/1` (`sipi.tdr_document.TdrDocument`), registered with `sipi validate`/`run` and execution receipts the way `sipi.eye/1` is: the same network objects, explicit fields (measurement kind/basis/ports, Gaussian rise, dt/duration/pre-time, DC given/extrapolate, band taper, optional velocity or εeff), `max_waveform_samples`/`max_seconds` budgets and field-frequency admission checked before any calculation, canonical bytes, and refusal of other versions. TDR of a reflection with (near) zero net area no longer fails in the causality report: the area check is replaced by a note with the precursor energy fraction.
  저장형 TDR/TDT 문서 `sipi.tdr/1`(`sipi.tdr_document.TdrDocument`)을 `sipi.eye/1`과 같은 방식으로 `sipi validate`/`run`과 실행 영수증에 등록했습니다. 같은 네트워크 객체, 명시 필드(측정 종류·기저·포트, 가우스 상승, dt/길이/앞 시간, DC given/extrapolate, 대역 감쇠, 선택 속도나 εeff), 계산 전에 확인하는 `max_waveform_samples`/`max_seconds` 예산과 장 주파수 허용, 정규 바이트, 다른 버전 거절을 따릅니다. 순 면적이 (거의) 0인 반사의 TDR이 더 이상 인과성 보고에서 실패하지 않으며, 면적 검사 대신 선행 에너지 비율을 메모로 줍니다.

- Add experimental TDR/TDT (`sipi.tdr.tdr`, `sipi.tdr.tdt`): the band-limited step response of S[port, port] with the impedance profile Z(t) = Zref(1 + ρ)/(1 − ρ), and the transmitted step of S[out, in], for single-ended or mixed-mode (Sdd11, Scc11, Sdd21, ...) entries, with a Gaussian 20–80 % rise. The eye engine's resampling (DC given/extrapolate, band-edge taper, notes), Gaussian limit, impulse response and causality report are reused; the step is their trapezoidal running sum. Distance is shown only from a given velocity or εeff. Every TDR result states that Z(t) is a first-order reading (no multiple-reflection, loss or transmission correction); layer peeling is proposed, not implemented. Tests against closed forms: matched line flat, 50→75 Ω step ρ = 0.2 arriving at twice the delay, series L and shunt C equal to the Gaussian-smoothed exponential with second-order convergence in dt, Zdiff/Zcomm of a coupled pair, multiple-reflection levels and edge-limited resolution of a short section.
  실험용 TDR/TDT(`sipi.tdr.tdr`, `sipi.tdr.tdt`)를 추가했습니다. S[port, port]의 대역 제한 계단 응답과 임피던스 프로파일 Z(t) = Zref(1 + ρ)/(1 − ρ), S[out, in]의 투과 계단을 단일 종단 또는 혼합 모드(Sdd11, Scc11, Sdd21 …) 항목에 대해 가우스 20–80 % 상승으로 구합니다. 아이 엔진의 재표본(DC given/extrapolate, 대역 끝 감쇠, 메모), 가우스 제한, 임펄스 응답, 인과성 보고를 재사용하고 계단은 그 사다리꼴 누적합입니다. 거리는 주어진 속도나 εeff로만 표시합니다. 모든 TDR 결과에 Z(t)가 1차 읽기(다중 반사·손실·투과 보정 없음)임을 적고, 벗겨내기는 제안만 합니다. 닫힌 식 시험: 정합 선로 평탄, 50→75 Ω 계단 ρ = 0.2와 지연 두 배 도착, 직렬 L·병렬 C가 가우스 평활 지수와 일치하고 dt에 2차 수렴, 결합 쌍의 Zdiff/Zcomm, 짧은 구간의 다중 반사 준위와 에지에 따른 분해능.

- Eye analysis independent comparison: new crosscheck tests against scikit-rf 2.2.0 (BSD-3-Clause, `sipi[test]` extra only; skipped locally when missing, required in CI). Under matched conditions (DC, same grid and length, no window) impulse responses of a SIPI lossy line and all 16 coupled-pair entries agree by lag to 0.0, odd-length time labels to 3.3e-14 dt, step responses by the written-out trapezoid rule to 0.0, and the bundled `ntwk1.s2p` extended to DC by scikit-rf to 2.5e-17; scikit-rf's even-length time stretch n/(n-1) and the DC-extrapolation difference (2.5e-6, impulse 8.6e-5) are reported. `sipi.eye/1` runs on the bundled two-ports read from the installed package (not copied), with each warning traced to its cause; a new extrapolated-band warning (note in `resample_transfer`, warning in `sipi.eye/1`) says when data start above `EXTRAPOLATED_BAND_WARNING = 0.02` of the symbol rate (as the 1–10 GHz `ntwk1.s2p` at 2.5 Gb/s and the 75–110 GHz waveguide `line.s2p` do): [0, f0] is extrapolated and bandpass data cannot represent a baseband channel. Only notes/warnings change, and only in that case; every value is unchanged. No schema change. Eye engine and eye document pages (EN/KO) add the comparison section and the threshold's measurements.
  아이 해석 독립 비교: scikit-rf 2.2.0(BSD-3-Clause, `sipi[test]` 추가 의존성에만; 로컬에서 없으면 건너뛰고 CI에서는 필수)과의 교차 확인 시험을 더했습니다. 맞춘 조건(DC, 같은 격자·길이, 창 없음)에서 SIPI 손실 선로와 결합 쌍 16개 항의 임펄스 응답은 지연 기준 0.0, 홀수 길이 시간 라벨은 3.3e-14 dt, 사다리꼴 규칙을 직접 적은 계단 응답은 0.0, scikit-rf가 DC로 확장한 번들 `ntwk1.s2p`는 2.5e-17로 일치합니다. scikit-rf의 짝수 길이 시간 늘어남 n/(n-1)과 DC 외삽 차이(2.5e-6, 임펄스 8.6e-5)는 보고합니다. 설치 패키지에서 읽은(복사하지 않은) 번들 2포트로 `sipi.eye/1`을 실행해 각 경고의 원인을 확인했습니다. 새 외삽 대역 경고(`resample_transfer`의 메모, `sipi.eye/1`의 경고)는 자료가 기호율의 `EXTRAPOLATED_BAND_WARNING = 0.02`를 넘는 곳에서 시작할 때(2.5 Gb/s의 1–10 GHz `ntwk1.s2p`, 75–110 GHz 도파관 `line.s2p`처럼) [0, f0]가 외삽이며 대역 통과 자료는 기저대역 채널을 나타내지 못한다고 알립니다. 그 경우에만 메모·경고가 바뀌며 모든 값은 그대로입니다. 스키마 변경은 없습니다. 아이 엔진·아이 문서(영·한)에 비교 절과 임계값의 측정을 더했습니다.

- Eye analysis combinations: transmitted-edge jitter with synchronous aggressors (exactly superposed when their symbol count divides the victim's) and with free-running aggressors; the equalization search with aggressors, re-equalized per candidate so crosstalk is in the objective; non-convex (simple polygon) eye masks by the even-odd rule. No new `sipi.eye/1` field: inputs that were rejected are now accepted, and accepted inputs give the same receipts. Checks: zero-jitter reduction to the bit eye, closed-form Gaussian steps and boxes, candidate-by-candidate equality with written-in settings, and ray-casting counts. The eye document page (EN/KO) classifies every combination (supported / modelling choice / beyond budget) and adds timings (native and Pyodide 0.29.5, ratio 1.1–2.1).
  아이 해석 조합: 동기 공격자(기호 수가 희생 기호 수를 나누면 정확 중첩)·자유 진행 공격자와 송신 에지 지터, 후보마다 공격자를 다시 등화해 누화를 목적에 넣는 공격자 포함 등화 탐색, 짝홀 규칙의 비볼록(단순 다각형) 아이 마스크. 새 `sipi.eye/1` 필드는 없습니다. 거부되던 입력을 받아들이며 받아들이던 입력의 영수증은 같습니다. 확인: 지터 0에서 비트 아이로의 환원, 닫힌 형태 가우스 계단·상자, 설정을 적어 넣은 문서와 후보별 일치, 광선 투사 계수. 아이 문서(영·한)에 모든 조합의 분류(지원/모델 선택/예산 밖)와 시간(네이티브·Pyodide 0.29.5, 배율 1.1–2.1)을 더했습니다.

- Eye analysis close-out: end-to-end `sipi.eye/1` runs on a field-solved coupled pair (`transmission-line/8`), a SIPI-written .s4p and a network assembly, with each warning traced to its cause (band edge, coarse data spacing, constant loss tangent); a new resampling note when the data spacing gives fewer than 4 samples per reflection-ripple period; the field-solve frequency budget now applies only when a field line is actually present (also nested); exact edge jitter uses a quarter of the memory (PRBS11 170 MB → 44 MB); clearer messages for unsupported combinations. The eye document page (EN/KO) adds tables of real-input runs, native and Pyodide 0.29.5 timings (ratio 1.0–2.2), unsupported combinations and an API status section.
  아이 해석 마무리: 전계를 푼 결합 쌍(`transmission-line/8`), SIPI가 쓴 .s4p, network assembly로 `sipi.eye/1`을 끝에서 끝까지 실행하고 각 경고의 원인(대역 끝, 거친 데이터 간격, 일정 손실 탄젠트)을 확인했습니다. 데이터 간격이 반사 물결 주기당 4표본보다 적으면 재표본 메모를 냅니다. 전계 풀이 주파수 예산은 전계 선로가 실제로 있을 때(중첩 포함)만 적용합니다. 정확 에지 지터는 메모리를 4분의 1로 씁니다(PRBS11 170 MB → 44 MB). 지원하지 않는 조합의 메시지를 분명히 했습니다. 아이 문서(영·한)에 실제 입력 실행, 네이티브·Pyodide 0.29.5 시간(배율 1.0–2.2), 지원하지 않는 조합, API 상태 절을 더했습니다.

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

- Project graph stage 2, saved projects (`sipi.graph_project`, not exported from `sipi`): `SavedGraphProject` saves a project graph with its results as `sipi.project/2`. Shared nodes keep their original text and controls and may reference each other; a design is a set of node overrides with its own record history and explicit per-node selections. A record is stored with its node ID and the upstream runs it consumed, without a definition hash, and is bound again by `ProjectGraph.bind` whenever the project is read; a forged or outdated record stays as history and is never current. Results are shared between designs: a node a design did not change is current with the run of whichever design computed it, an overridden node and everything downstream are stale. Limits: 256 nodes, 64 designs, 512 records, `max_project_bytes` 16 MiB by default and 64 MiB at most. `upgrade_project` converts a `sipi.project/1` snapshot explicitly (one node, an override per differing design); the version-1 JSON is rebuilt byte for byte from the result in the tests and every request ID is unchanged. `SavedProject` and `sipi.project/1` bytes are unchanged (pinned), and neither reader accepts the other version. Measured: 256 nodes × 8 designs with 284 records is a 1.46 MB file, read in 0.5 s, first status of all designs 0.8 s, then 2 ms; a record of a 1.41 MB four-port Touchstone node is 7.1 MB, so three such records (22.8 MB) need more than the default limit. `ProjectGraph` gains optional `source_texts` and `shared`, `input_sha256` and `consumed_nodes`, and `bind` examines only a node's upstreams; pinned hashes and request IDs are unchanged.
  프로젝트 그래프 2단계, 저장 프로젝트(`sipi.graph_project`, `sipi`에서 내보내지 않음): `SavedGraphProject`가 프로젝트 그래프와 그 결과를 `sipi.project/2`로 저장합니다. 공유 노드는 원문과 제어값을 보존하고 서로를 참조할 수 있으며, 설계는 노드 덮어쓰기의 모음으로 자기 기록 이력과 노드별 명시적 선택을 가집니다. 기록은 노드 ID와 소비한 상류 실행과 함께, 정의 해시 없이 저장하고, 프로젝트를 읽을 때마다 `ProjectGraph.bind`로 다시 묶습니다. 위조되었거나 지난 기록은 이력으로 남을 뿐 current가 되지 않습니다. 결과는 설계 사이에서 공유됩니다: 설계가 바꾸지 않은 노드는 어느 설계가 계산했든 그 실행으로 current이고, 덮어쓴 노드와 그 하류는 stale입니다. 한도: 노드 256, 설계 64, 기록 512, `max_project_bytes` 기본 16 MiB·최대 64 MiB. `upgrade_project`가 `sipi.project/1` 스냅숏을 명시적으로 변환합니다(노드 하나, 다른 설계마다 덮어쓰기 하나). 시험에서 변환 결과로 버전 1 JSON을 바이트 그대로 다시 만들고 모든 request ID가 같습니다. `SavedProject`와 `sipi.project/1` 바이트는 그대로이고(고정), 어느 판독기도 다른 버전을 받지 않습니다. 측정: 256노드 × 8설계, 기록 284개는 1.46 MB 파일이며 읽기 0.5 s, 모든 설계의 첫 상태 0.8 s, 이후 2 ms입니다. 1.41 MB 4포트 Touchstone 노드의 기록 하나는 7.1 MB여서 그런 기록 셋(22.8 MB)은 기본 한도보다 큰 값이 필요합니다. `ProjectGraph`에 선택 인자 `source_texts`·`shared`와 `input_sha256`·`consumed_nodes`를 더했고 `bind`는 노드의 상류만 살핍니다. 고정 해시와 request ID는 그대로입니다.

- Project graph stage 1, cost: graphs whose nodes consume results keep each exported upstream result, each consumer's normalized document, request and hash, and the statuses of recent (results, engine) combinations. Hashing every node of a 64-node consumer graph took 17–31 s and each plan 0.25–0.45 s; now 9–10 ms and under 1 ms, with a linear first status (1.0–2.1 s at 256 nodes) and peak memory under 1.5 MB. A transformation consuming a 1.34 MB Touchstone assembly: first status 2.6 s, then under 1 ms. A binding now reads its record once. Pinned hashes and request IDs are unchanged.
  프로젝트 그래프 1단계 비용: 결과를 소비하는 그래프가 내보낸 상류 결과, 소비자의 정규화 문서·요청·해시, 최근 (결과, 엔진) 조합의 상태를 보관합니다. 64노드 소비 그래프의 전체 해시는 17–31 s, 계획은 회당 0.25–0.45 s였는데 이제 9–10 ms와 1 ms 미만이며, 첫 상태는 선형(256노드에서 1.0–2.1 s), 최대 메모리 1.5 MB 미만입니다. 1.34 MB Touchstone 조립을 소비하는 변환은 첫 상태 2.6 s, 그 뒤 1 ms 미만입니다. 묶음은 기록을 한 번만 읽습니다. 고정 해시와 request ID는 바뀌지 않습니다.

- Project graph stage 1, stored results: a `result` reference, which must be the value of a `network` key, is resolved with the upstream node's current result for the declared engine. Its network is written as Touchstone 2.0 by the existing `LineNetwork.touchstone` (`%.17g`, every port's reference; no interpolation) into a new network kind, `network-result` (`touchstone` with `text`, `ports`, `port_names`; `provenance` with `node`, `definition_sha256`, `request_id`, recorded and checked for form only). It reads exactly as a `touchstone` input, so results are bit-identical. New container versions read it: `sipi.circuit/4`, `sipi.network-assembly/5` (vias as in /4), `sipi.network-transforms/5` and `sipi.network-band/4`, each its predecessor plus that kind (circuit/4, transforms/5 and band/4 also nest assembly/4 and /5 and transforms/5); earlier versions refuse it, so their documents and results are unchanged. Line-length designs get no new version. A consumer's definition hash names the upstream definition, not the run; the provisional lexical hash of stage 0 is gone. Status adds `upstream-result-changed` (same definition, different exported bytes), `upstream-not-current` and `upstream-result-refused` (for example another frequency grid, refused with the reason). End to end, a consumer's request ID, input and receipt equal those of the same document with the `network-result` written by hand.
  프로젝트 그래프 1단계, 저장된 결과: `network` 키의 값이어야 하는 `result` 참조를 선언된 엔진에서 상류 노드의 현재 결과로 풉니다. 그 네트워크를 기존 `LineNetwork.touchstone`(`%.17g`, 포트마다 기준 임피던스, 보간 없음)이 Touchstone 2.0으로 써서 새 네트워크 종류 `network-result`(`text`·`ports`·`port_names`를 담은 `touchstone`, `node`·`definition_sha256`·`request_id`를 담은 `provenance`, 기록하며 형식만 확인)에 넣습니다. `touchstone` 입력과 똑같이 읽으므로 결과가 비트 단위로 같습니다. 새 컨테이너 버전이 읽습니다: `sipi.circuit/4`, `sipi.network-assembly/5`(비아는 /4와 같음), `sipi.network-transforms/5`, `sipi.network-band/4`이며, 각각 이전 버전에 이 종류를 더한 것입니다(circuit/4·transforms/5·band/4는 assembly/4·/5와 transforms/5도 중첩). 이전 버전은 거절하므로 문서와 결과가 바뀌지 않습니다. 길이 설계는 새 버전이 없습니다. 소비자의 정의 해시는 실행이 아니라 상류 정의를 가리키며, 0단계의 임시 lexical 해시는 없어졌습니다. 상태에 `upstream-result-changed`(같은 정의, 다른 내보낸 바이트), `upstream-not-current`, `upstream-result-refused`(예: 다른 주파수 격자, 이유와 함께 거절)가 더해졌습니다. 끝에서 끝으로, 소비자의 request ID·입력·영수증이 같은 `network-result`를 손으로 넣은 문서의 것과 같습니다.

- Project graph stage 0, follow-up: each graph now resolves and hashes every node once and reuses the work (it was quadratic: 75 s to hash 64 nodes, now 0.25 s; 256 nodes 0.6–1.2 s, status and plan about 2 ms, peak under 1 MB; a 1.34 MB Touchstone node 1.9 s). Building it found and fixed two faults: reference rows followed the input key order, so a node with several references could hash differently for reordered keys, and a plan missed the upstream of a result reference reached through an inlined definition. Limits with messages (256 nodes, `max_graph_bytes` 16 MiB default as saved projects, each node document within its `max_input_bytes`, reference paths of at most 32 nodes). The definition hashes and request IDs of the three real chains are pinned and unchanged; under Pyodide 0.27.7 in Node they are identical to Linux. A provisional hash of a node that depends on a result reference cannot be bound to a record and is documented as changing in stage 1.
  프로젝트 그래프 0단계 후속: 그래프마다 노드를 한 번 풀고 해시해 다시 씁니다(이차였음: 64노드 해시 75 s → 0.25 s; 256노드 0.6–1.2 s, 상태·계획 약 2 ms, 최대 메모리 1 MB 미만; 1.34 MB Touchstone 노드 1.9 s). 이 과정에서 두 결함을 찾아 고쳤습니다: 참조 목록이 입력 키 순서를 따라 참조가 여럿인 노드는 키 순서에 따라 해시가 달라질 수 있었고, 계획이 펼친 정의를 거쳐 닿는 result 참조의 상류를 빠뜨렸습니다. 메시지가 있는 한도(노드 256, 저장 프로젝트와 같은 `max_graph_bytes` 기본 16 MiB, 노드 문서마다 자기 `max_input_bytes`, 참조 경로 최대 32노드). 실제 사슬 세 개의 정의 해시와 request ID는 고정되어 바뀌지 않았고, Node 위 Pyodide 0.27.7에서 Linux와 같습니다. result 참조에 기대는 노드의 임시 해시는 기록에 묶을 수 없고 1단계에서 바뀐다고 문서에 적었습니다.

- Experimental project graph core, stage 0 (`sipi.project_graph`, not exported from `sipi`): a node's saved document may replace any nested document with `{"$ref": {"node", "mode": "definition" | "result"}}`. Definition references are inlined with the upstream's canonical document where they stand, the slot wrapper (network `kind` or direct field) staying as the downstream wrote it, giving the nested document SIPI already reads. Merkle definition hashes, node status (current / stale for a changed definition or declared engine / none), minimal recomputation plans, and strict refusal of unknown nodes, cycles and malformed references. Result references are validated and planned but not inlined yet. Checked on real chains (cross-section → transmission-line/7 → circuit/1; → transmission-line/8 → circuit/2; → network-assembly/2 → network-transforms/3): resolved documents have the hand-written nested bytes and request ID. `sipi.project/1` and all document schemas are unchanged.
  실험적 프로젝트 그래프 핵심 0단계(`sipi.project_graph`, `sipi`에서 내보내지 않음): 노드의 저장 문서는 어떤 중첩 문서든 `{"$ref": {"node", "mode": "definition" | "result"}}`로 대신할 수 있습니다. definition 참조는 그 자리에 상류의 정규 문서로 펼쳐지고, 자리의 겉모양(네트워크 `kind`나 직접 필드)은 하류가 적은 그대로 남아 SIPI가 이미 읽는 중첩 문서가 됩니다. Merkle 정의 해시, 노드 상태(current / 정의나 선언된 엔진이 바뀐 stale / none), 최소 재계산 계획, 없는 노드·순환·잘못된 참조의 엄격한 거절을 제공합니다. result 참조는 검증·계획까지만 하고 아직 펼치지 않습니다. 실제 사슬(단면 → transmission-line/7 → circuit/1; → transmission-line/8 → circuit/2; → network-assembly/2 → network-transforms/3)에서 풀린 문서가 손으로 쓴 중첩 문서와 바이트·request ID가 같습니다. `sipi.project/1`과 모든 문서 스키마는 바뀌지 않습니다.

- **Changed (unreleased `sipi.via/1`, `sipi.differential-via/1`):** a barrel that enters a plane-pair cavity now needs at least **four** ground (return) vias, refused before any mesh with the reason and the remedy; one to three remain accepted when the barrel crosses at most one plane. An independent finite-element full-wave comparison on an 8 mm board found three return vias off by `|ΔS21|` 0.60 and 38° at 9.35–9.39 GHz, below `f_max` (10.34 GHz); four passed below `f_max` at tanδ 0.003. Every result now records `warnings` (also in `record()`): always that board-outline cavity resonances are outside the model and can cause large narrow-band errors on low-loss dielectrics even below `f_max`, and, for a ring radius ≥ 1.0 mm, that the inductance is underestimated (−5.5 to −8 % at 1.0 mm, −13.9 to −18 % at 1.5 mm). `f_max`, values and tolerances are unchanged; no existing via test or example used three ground vias.
  **변경(출시 전 `sipi.via/1`, `sipi.differential-via/1`):** 배럴이 판 쌍 공동에 들어가면 이제 접지(귀환) 비아가 **4개 이상** 필요하며, 부족하면 메시 전에 이유와 대안을 담아 거절합니다. 판을 하나 이하로 지나면 1–3개도 그대로 받습니다. 8 mm 보드의 독립 유한요소 전파 해석 비교에서 귀환 비아 3개는 `f_max`(10.34 GHz) 아래인 9.35–9.39 GHz에서 `|ΔS21|` 0.60, 38° 어긋났고, 4개는 tanδ 0.003에서 `f_max` 아래 통과했습니다. 모든 결과는 이제 `warnings`(그리고 `record()`)를 기록합니다. 항상 기판 외곽 공동 공진은 모델 밖이며 저손실 기판에서는 `f_max` 아래에서도 좁은 대역에서 큰 오차가 날 수 있다는 경고를, 고리 반지름 ≥ 1.0 mm이면 인덕턴스 과소 추정 경고(1.0 mm에서 −5.5 ~ −8 %, 1.5 mm에서 −13.9 ~ −18 %)를 붙입니다. `f_max`·수치·허용오차는 그대로이며, 기존 비아 시험·예제 중 접지 비아 3개를 쓴 것은 없었습니다.

- Vias: results record their port reference (`port_reference`: each port is the barrel at its pad layer) and the share of the capacitance carried by the field beyond the barrel ends (`end_capacitance` top/bottom, `end_capacitance_f` in `sipi.via-result/1` and `sipi.differential-via-result/1`), so a trace-to-pad model can avoid counting it twice. The split by cell is exact (sums to the total charge to 1e-12). Example: 13.9 fF per end, 4.3 % of 324 fF, for the symmetric four-layer test via. Defaults, values and tolerances are unchanged.
  비아: 결과에 포트 기준면(`port_reference`: 각 포트는 그 pad 층의 배럴)과 배럴 끝 너머 전계가 지니는 정전용량 몫(`end_capacitance` 위/아래, `sipi.via-result/1`·`sipi.differential-via-result/1`의 `end_capacitance_f`)을 기록해 선로–pad 접속 모델이 이중 계산을 피할 수 있습니다. 셀별 분할은 정확합니다(총 전하와 1e-12 이내로 같음). 예: 대칭 4층 시험 비아에서 끝마다 13.9 fF, 324 fF의 4.3 %. 기본값·수치·허용오차는 그대로입니다.

- **New:** `sipi.network-assembly/4` (version 3, with transmission-line/10, plus vias) admits vias as network sources: a component `{"kind": "via", "document": ...}` holds a `sipi.via/1` or `sipi.differential-via/1` document (ports `entry`/`exit` or `entry_p`/`entry_n`/`exit_p`/`exit_n`, at the document's `reference_ohms`). Parsing validates the via fully and refuses frequencies above its `f_max` before any mesh, with the via's own rule; analysis runs the via document unchanged, so the source network equals the via alone bit for bit. Assembly versions 1–3 and every circuit, transformation, band and length-design version refuse vias and a nested assembly/4 (`nested via/1 requires network-assembly/4`), so their accepted documents and results are unchanged. `sipi.via/1`, `sipi.differential-via/1` and `sipi.network-assembly/4` are registered saved inputs; executing a via returns its network and `record()`. `examples/sipi/via_channel.py` cascades microstrip + via + microstrip (S21, S11) and coupled microstrip + differential via (Sdd21, Scd21). Tests: container result equals the direct connection bit for bit (plain cascade within 1e-12), port names and references, f_max refusal without meshing, gates, normalization and strict nested input.
  **새 기능:** `sipi.network-assembly/4`(transmission-line/10을 받는 버전 3 + 비아)는 비아를 네트워크 원본으로 받습니다. 구성 요소 `{"kind": "via", "document": ...}`에 `sipi.via/1` 또는 `sipi.differential-via/1` 문서를 넣습니다(포트 `entry`/`exit` 또는 `entry_p`/`entry_n`/`exit_p`/`exit_n`, 기준 임피던스는 문서의 `reference_ohms`). 해석 전 검사에서 비아를 모두 확인하고 `f_max`를 넘는 주파수는 메시 전에 비아의 규칙 그대로 거절합니다. 해석은 비아 문서를 그대로 실행하므로 원본 네트워크가 비아 단독 결과와 비트 단위로 같습니다. 조립 버전 1–3과 모든 회로·변환·대역·길이 설계 버전은 비아와 안에 넣은 assembly/4를 거절하므로(`nested via/1 requires network-assembly/4`) 그들이 받는 문서와 결과는 바뀌지 않습니다. `sipi.via/1`, `sipi.differential-via/1`, `sipi.network-assembly/4`는 저장 입력으로 등록되며, 비아 실행은 네트워크와 `record()`를 돌려줍니다. `examples/sipi/via_channel.py`는 마이크로스트립 + 비아 + 마이크로스트립(S21, S11)과 결합 마이크로스트립 + 차동 비아(Sdd21, Scd21)를 연쇄합니다. 시험: 컨테이너 결과 = 직접 연결(비트 단위, 단순 cascade는 1e-12 이내), 포트 이름·기준 임피던스, 메시 없는 f_max 거절, 게이트, 정규화, 내부 입력 엄격성.

- **New:** `DifferentialVia` and `DifferentialViaDocument` (`sipi.differential-via/1`) model two identical signal vias sharing one ground-via ring as a four-port `LineNetwork` (`entry_p`, `entry_n`, `exit_p`, `exit_n`) whose `mixed_mode()` gives Sdd/Scc/Sdc. A 2D finite-element solve of the pair cross-section (`pair_capacitance_2d`) gives the vacuum C' and L' matrices; each section is a coupled TEM line `C = εr h C' + excess·I`, with the pad/antipad excess from the single-barrel axisymmetric solve at the self radius; coupled open stubs are joined at the ports. Odd/even impedances are recorded per section, `f_max` adds a `pair_pitch` rule, and the symmetric model has no mode conversion. The single via now reports each section's pad/antipad **excess capacitance** over its coaxial value (`ViaCapacitance.coaxial`/`excess`, `excess_capacitance_f`). Validation: independent scikit-fem P2 2D references for three pairs (self within 0.087 %, mutual within 0.15 % at refinement 0), single-via limit as the pitch grows, low-frequency Sdd limit, zero Sdc, reciprocity, unitarity, passivity, exact port reversal; pad excess approaches the parallel-plate value as the dielectric thins (1.060 → 1.032, extrapolated 1.004). Existing `sipi.via/1` results, schemas and tolerances are unchanged.
  **새 기능:** `DifferentialVia`와 `DifferentialViaDocument`(`sipi.differential-via/1`)는 접지 비아 고리 하나를 공유하는 같은 신호 비아 두 개를 4포트 `LineNetwork`(`entry_p`, `entry_n`, `exit_p`, `exit_n`)로 모델링하며 `mixed_mode()`로 Sdd/Scc/Sdc를 줍니다. 쌍 단면의 2D 유한요소 풀이(`pair_capacitance_2d`)로 진공 C'·L' 행렬을 구하고, 각 구간은 `C = εr h C' + 초과분·I`인 결합 TEM 선로로, 초과분은 자기 반지름에서 푼 단일 배럴 축대칭 풀이의 pad/antipad 값입니다. 결합된 열린 스텁을 포트에 붙입니다. 구간마다 홀·짝 모드 임피던스를 기록하고, `f_max`에 `pair_pitch` 규칙을 더하며, 대칭 모델이라 모드 변환이 없습니다. 단일 비아는 이제 구간마다 동축 값 대비 pad/antipad **초과 정전용량**(`ViaCapacitance.coaxial`/`excess`, `excess_capacitance_f`)을 보고합니다. 검증: 쌍 세 개의 독립 scikit-fem P2 2D 기준값(세분 0에서 자기 항 0.087 %, 상호 항 0.15 % 이내), pitch가 커질 때 단일 비아 극한, 저주파 Sdd 극한, Sdc 0, 가역성, 유니터리, 수동성, 정확한 포트 역전. 유전체가 얇아지면 pad 초과분이 평행판 값에 다가갑니다(1.060 → 1.032, 외삽 1.004). 기존 `sipi.via/1` 결과·스키마·허용오차는 그대로입니다.

- **New:** `Via` and `ViaDocument` (`sipi.via/1`) model one signal via as a two-port `LineNetwork` (`entry`, `exit`) for `cascade_networks`. Input: stackup (zero-thickness signal/plane metals, dielectric thickness, `eps_r`, `tan_delta`), drill diameter, pads per signal layer, antipads for every plane, optional backdrill (depth, hole diameter), a ground-via ring (count, centre distance, drill) and the entry/exit layers, all strictly validated. One axisymmetric (r, z) solve inside a grounded coaxial wall at the ring's equivalent radius gives per-section capacitance (charge split by height, checked against field energy); the equivalent radius is the exact acosh formula for one ground via and a 2D finite-element solve for more (`ground_ring_equivalent_radius`); sections are TEM lines with coaxial `L'` and energy-weighted dielectric loss, cascaded between the ports, with open stubs joined in parallel. Each result records `f_max` and its basis (ground-ring diameter and longest section ≤ λ/10 in the highest-permittivity dielectric); frequencies above it are rejected before meshing, and a barrel that enters a plane-pair cavity with fewer than three ground vias is rejected. The axisymmetric solve goes through a thin adapter over the engine's `galerkin.solve_electrostatics(coordinate_system="axisymmetric")`. Validation: 2D ring vs acosh within 0.1 % in `ln(r_eq/a)`, coaxial middle section within 0.1 %, low-frequency S11 limit, independent scikit-fem P2 references for three stackups (total within 0.17 %, sections within 0.3 % at the default mesh), charge = energy, reciprocity, lossless unitarity, lossy passivity and port symmetry. An independent full-wave comparison (V6) is planned, not run. Existing APIs, schemas and tolerances are unchanged.
  **새 기능:** `Via`와 `ViaDocument`(`sipi.via/1`)는 신호 비아 하나를 `cascade_networks`용 2포트 `LineNetwork`(`entry`, `exit`)로 모델링합니다. 입력: 적층(두께 0인 신호/판 금속층, 유전체 두께·`eps_r`·`tan_delta`), 드릴 지름, 신호층별 pad, 모든 판의 antipad, 선택적 백드릴(깊이·구멍 지름), 접지 비아 고리(개수·중심 거리·드릴), 진입·출구층이며 모두 엄격히 검증합니다. 고리 등가 반지름의 접지 동축 벽 안에서 축대칭 (r, z) 풀이 한 번으로 구간별 정전용량(높이별 전하 분할, 장 에너지와 대조)을 구합니다. 등가 반지름은 접지 비아 1개면 acosh 정확식, 그 이상이면 2D 유한요소 풀이입니다(`ground_ring_equivalent_radius`). 구간은 동축 `L'`와 에너지 가중 유전 손실을 갖는 TEM 선로로 포트 사이를 연쇄하고 열린 스텁을 병렬로 붙입니다. 모든 결과에 `f_max`와 근거(유전율 최대 유전체에서 고리 지름·최장 구간 ≤ λ/10)를 기록하고, 이를 넘는 주파수는 메시 전에 거절하며, 접지 비아 3개 미만으로 판 쌍 공동에 들어가는 배럴도 거절합니다. 축대칭 풀이는 엔진 `galerkin.solve_electrostatics(coordinate_system="axisymmetric")` 위의 얇은 어댑터를 씁니다. 검증: 2D 고리 대 acosh `ln(r_eq/a)` 0.1 % 이내, 동축 중간 구간 0.1 % 이내, 저주파 S11 극한, 적층 세 개의 독립 scikit-fem P2 기준값(기본 메시에서 총값 0.17 %, 구간 0.3 % 이내), 전하 = 에너지, 가역성, 무손실 유니터리, 손실 수동성, 포트 대칭. 독립 전파 해석 비교(V6)는 계획만 있고 실행하지 않았습니다. 기존 API·스키마·허용오차는 그대로입니다.

- Pin the shared engine revision openphysics `ecb20205` (from `96aad05f`). It brings what the via model needs — axisymmetric electrostatics and capacitance on (r, z) meshes with an open exterior — and, for later use, per-edge currents from the one-ground and open-box panel solvers, quadratic (P2) electrostatics, stacked shape velocities and a faster mesh generator that produces the same meshes. No SIPI default result changes with the pin.
  공유 엔진 리비전을 openphysics `ecb20205`로 고정합니다(이전 `96aad05f`). 비아 모델에 필요한 (r, z) 메시의 축대칭 정전·정전용량과 열린 외부 경계가 들어오고, 이후에 쓸 한 접지·열린 상자 panel 풀이의 변별 전류, 2차(P2) 정전, 속도 묶음 확장, 같은 메시를 더 빨리 만드는 메시 생성기가 함께 들어옵니다. 고정점 변경으로 바뀌는 SIPI 기본 결과는 없습니다.

- Panel and open-panel lines (the transmission-line/8 defaults for one ground and for no ground) raise a refusal of their current stage as `sipi.panel_line.PanelCurrentError`. It is a `ValueError` whose message keeps the solver's text and names the alternatives: for "ground Fourier/quadrature refinement did not converge", raise `ground_modes` or set `current_method: "volume-p1"`. `execute_saved` and `sipi run` now record it as a failed receipt (stage `panel currents`, cause and input) instead of letting the exception escape; `sipi run` still exits 1. Numbers are unchanged: successful receipts are byte-identical (three panel and open-panel lines checked by SHA-256 before and after), and the existing panel, default-line, method-line, CLI and execution tests pass. `tools/cutout_panel/ground_modes_rule.py` records the ground-mode margin of every template; no default changes.
  panel·open-panel 선로(transmission-line/8의 한 접지·접지 없음 기본)가 전류 단계의 거부를 `sipi.panel_line.PanelCurrentError`로 올립니다. 이는 `ValueError`이며 메시지는 풀이기 원문을 유지하고 대안을 말합니다. "ground Fourier/quadrature refinement did not converge"이면 `ground_modes`를 늘리거나 `current_method: "volume-p1"`을 쓰라고 합니다. `execute_saved`와 `sipi run`은 이제 예외를 내보내지 않고 실패 영수증(단계 `panel currents`, 원인, 입력)으로 기록하며, `sipi run`의 종료 코드는 그대로 1입니다. 수치는 바뀌지 않습니다. 성공 영수증은 바이트 단위로 같고(panel·open-panel 선로 3개의 SHA-256 전후 비교), 기존 panel·default-line·method-line·CLI·execution 시험이 통과합니다. `tools/cutout_panel/ground_modes_rule.py`가 모든 템플릿의 ground mode 여유를 기록합니다. 기본값 변경 없음.

- Docs: `cutout_reference_microstrip` (EN/KO) records that a `sipi.transmission-line/8` line with the default panel controls stops with "ValueError: ground Fourier/quadrature refinement did not converge". It also names the alternatives (`ground_modes` 2048, or 1024 up to box width / `lower_height` of about 200; or `current_method: "volume-p1"`) and the box-aspect refusal of very wide cutouts. `tools/cutout_panel/ground_modes.py` reproduces the study. No engine change.
  문서: `cutout_reference_microstrip`(영·한)에 기본 panel 제어의 `sipi.transmission-line/8` 선로가 "ValueError: ground Fourier/quadrature refinement did not converge"로 멈춘다는 사실을 적었습니다. 대안(`ground_modes` 2048, 상자 폭 / `lower_height`가 약 200 이하이면 1024, 또는 `current_method: "volume-p1"`)과 아주 넓은 cutout의 상자 비율 거부도 함께 적었습니다. `tools/cutout_panel/ground_modes.py`가 이 연구를 재현합니다. 엔진 변경 없음.

- `cutout_reference_microstrip` refuses, before meshing, inner-plane strips whose outer edge (`cutout_width/2 + plane_width`) lies within the mesher's merge distance of a trace face, as it already did for the inner edge. Example: `width` 0.3 mm with `cutout_width` and `plane_width` 0.1 mm put the outer edge about 1e-20 m from the trace edge, which failed in the mesher with "zero-length edge". The message names the edge, the distance and what to change. Valid inputs are unchanged.
  `cutout_reference_microstrip`은 이미 안쪽 가장자리에 그랬듯이, 바깥 가장자리(`cutout_width/2 + plane_width`)가 선로 면과 메시 병합 거리 안에 있는 안쪽 면 띠를 메시 전에 거부합니다. 예: `width` 0.3 mm, `cutout_width`·`plane_width` 0.1 mm에서는 바깥 가장자리가 선로 가장자리와 약 1e-20 m 떨어져 메시 생성기가 "zero-length edge"로 실패했습니다. 메시지가 가장자리·거리·바꿀 값을 알려 줍니다. 유효한 입력은 그대로입니다.

- CI: the per-platform partition tables are rebuilt from Validate runs 46236603506 (PR #13 head `1d0b647`) and 46236162582 (main `77ea601`), engine pin openphysics `96aad05f`. The documentation-example cases (`tests/docs/test_examples.py`) now have recorded times instead of local estimates (37/47/48 min on Linux/macOS/Windows instead of 65/74/85), and the new modules `test_table_exchange`, `test_dual_stripline`, `test_cutout_reference_microstrip` and `test_one_sided_coplanar` have their own. The largest recorded part with twenty-four parts is 29.8/33.6/38.0 min; applied to the two runs it is 32–35/37–38/40–46 min (out of sample, a table from one run applied to the other, 34–36/38–43/42–48 min), where the earlier tables gave 35–40/36–46/40–52 min. Split modules are unchanged: the largest unit (18–21 min) is below the mean part. Tests, tolerances, partition count and values are unchanged.
  CI: 플랫폼별 분할 시간 표를 Validate 실행 46236603506(PR #13 머리 `1d0b647`)과 46236162582(main `77ea601`), 엔진 고정점 openphysics `96aad05f`로 다시 만듭니다. 문서 예제 사례(`tests/docs/test_examples.py`)는 로컬 추정치 대신 기록 시간을 갖고(Linux/macOS/Windows 37/47/48분, 추정치 65/74/85분), 새 모듈 `test_table_exchange`, `test_dual_stripline`, `test_cutout_reference_microstrip`, `test_one_sided_coplanar`도 자기 시간을 갖습니다. 스물네 묶음에서 기록 기준 가장 큰 묶음은 29.8/33.6/38.0분이고, 두 실행에 적용하면 32–35/37–38/40–46분(표본 밖: 한 실행의 표를 다른 실행에 적용 34–36/38–43/42–48분)이며, 이전 표로는 35–40/36–46/40–52분이었습니다. 나누는 모듈은 그대로입니다: 가장 큰 단위(18–21분)가 평균 묶음보다 작습니다. 시험·허용오차·묶음 수·수치는 바뀌지 않습니다.

- Docs: the 191 links from documents to other files of this repository are relative instead of `https://github.com/fieldalgo/sipi/blob/main/...`; README.md, the PyPI description, keeps its absolute links. `tools/doc_relative_links.py --fix` rewrites them idempotently, and `--check` and `tools/tests/test_doc_relative_links.py` also require every relative document link to resolve.
  문서: 이 저장소의 다른 파일을 가리키는 문서 링크 191개를 `https://github.com/fieldalgo/sipi/blob/main/...` 대신 상대 경로로 바꿨습니다. PyPI 설명인 README.md는 절대 링크를 유지합니다. `tools/doc_relative_links.py --fix`가 멱등으로 다시 쓰고, `--check`와 `tools/tests/test_doc_relative_links.py`는 모든 상대 문서 링크가 실제 파일을 가리키는지도 검사합니다.

- New `schemas/`: a JSON Schema (draft 2020-12) for each of the 216 registered saved document versions (`schemas/<name>/<version>.schema.json`) and `schemas/document.schema.json`, which selects the version from `schema`, so other tools can check a file's shape. They check the schema name and the top-level field names (required present, unknown refused) and nothing else; value types, ranges, nested objects and cross-field rules stay with the engine, the final authority. `tools/json_schemas.py` generates them from the field checks the engine makes when it loads each registry sample, keeping a field required only if the engine refuses the sample without it (`sipi.transmission-line/9` may omit `recovery`); `--check` reports stale files. `tools/tests/test_json_schemas.py` (built-in evaluator, no new dependency) checks that the files are current, that every registry sample, nested document and repository fixture passes, that missing/unknown fields and unregistered names are refused by schema and engine for every version, and lists the looser cases. Docs (EN/KO): `json_schemas`, overview, development. No engine code, default or recorded value changes.
  새 `schemas/`: 등록된 저장 문서 버전 216개마다 JSON Schema(draft 2020-12)(`schemas/<이름>/<버전>.schema.json`)와 `schema`로 버전을 고르는 `schemas/document.schema.json`을 두어 다른 도구가 파일 형태를 확인할 수 있습니다. schema 이름과 최상위 필드 이름(필수 존재, 모르는 필드 거부)만 확인하며, 값 타입·범위·중첩 객체·필드 간 규칙은 최종 권한인 엔진이 확인합니다. `tools/json_schemas.py`가 각 레지스트리 표본을 엔진이 읽을 때 하는 필드 검사로 생성하며, 표본에서 빼면 엔진이 거부하는 필드만 필수로 둡니다(`sipi.transmission-line/9`는 `recovery` 생략 가능). `--check`는 낡은 파일을 알립니다. `tools/tests/test_json_schemas.py`(내장 검사기, 새 의존성 없음)는 파일이 최신인지, 모든 레지스트리 표본·중첩 문서·저장소 fixture가 통과하는지, 모든 버전에서 빠진·모르는 필드와 미등록 이름을 스키마와 엔진이 모두 거부하는지 확인하고 느슨한 경우를 나열합니다. 문서(영·한): `json_schemas`, overview, development. 엔진 코드·기본값·기록값은 바뀌지 않습니다.

- Use SciPy sparse arrays instead of the sparse matrix classes that SciPy 2.0 development builds warn about: `coo_array` in the 3D port, 3D capacitance and recovered-conductor code, and `csc_array`/`coo_array`/`block_array` in seven tests. Graphs for connected components keep 32-bit indices because SciPy < 1.12 graph routines reject the 64-bit indices of sparse arrays. Results are byte-identical at the pinned SciPy 1.18.1 and the tests also run at the SciPy 1.11.2 / NumPy 1.26.4 floor.
  SciPy 2.0 개발판이 경고하는 sparse 행렬 클래스 대신 sparse 배열을 씁니다: 3D 포트·3D 커패시턴스·recovered 도체 코드의 `coo_array`, 시험 7개의 `csc_array`/`coo_array`/`block_array`. 연결 성분용 그래프는 SciPy < 1.12의 그래프 함수가 sparse 배열의 64비트 인덱스를 거부하므로 32비트 인덱스를 씁니다. 고정한 SciPy 1.18.1에서 결과가 바이트 단위로 같고, SciPy 1.11.2 / NumPy 1.26.4 하한에서도 시험이 돕니다.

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

- Docs: the default-mesh page (EN/KO) adds an independent study of grade and corner options on finite-thickness conductors and a "When you need more precision" section. The default Z0 is low by −0.067 to −0.239 % with finite thickness and −0.106 to −0.530 % with zero thickness on the reference sections; `corner_size = edge_size / 4` with `grade` 0.10 gives −0.023 to −0.080 % for a median 2.16 times the nodes and 2.89 times the time over 72 templates; grade or corner refinement alone does not reach 0.10 % and `far_size` has no effect. The default stays: no option met the accuracy target within the cost limits registered beforehand, and a new default would change saved results. Code, defaults and tolerances are unchanged.
  문서: default-mesh 문서(영·한)에 유한 두께 도체의 grade·모서리 옵션에 대한 독립 연구와 "더 정밀해야 할 때" 절을 더했습니다. 기준 단면에서 기본 Z0는 유한 두께 −0.067 ~ −0.239 %, 두께 0 −0.106 ~ −0.530 % 낮습니다. `corner_size = edge_size / 4`와 `grade` 0.10은 −0.023 ~ −0.080 %이며 템플릿 72개에서 절점 중앙값 2.16배, 시간 2.89배입니다. grade나 모서리 세분 하나만으로는 0.10 %에 닿지 않고 `far_size`는 효과가 없습니다. 미리 등록한 비용 한도 안에서 정확도 목표를 만족한 옵션이 없고 새 기본값은 저장 결과를 바꾸므로 기본값은 그대로입니다. 코드·기본값·허용오차는 그대로입니다.

- The accuracy estimate multiplies the order-1 estimate by `sipi.accuracy.SAFETY_FACTOR` = 2.65 (reported as `safety_factor`), so it is 5.3 times the refinement change. The order check in `tools/accuracy_order` (twelve template sections, three refinements, criteria committed before the run) found Z0, Zdiff and Zcommon covered with estimate/actual 1.25–1.48, but five of eleven `eps_eff` quantities, in four of eight families, under-estimated by up to 2.10 times; its rule then sets one factor of 1.25 × 2.10. With it every judged quantity is covered and Z0-type estimates are 3.3–3.9 times the actual error. Raw results are kept with the study. The extrapolated value is unchanged.
  정확도 추정은 차수 1 추정에 `sipi.accuracy.SAFETY_FACTOR` = 2.65(`safety_factor`로 보고)를 곱하므로 세분 변화의 5.3배입니다. `tools/accuracy_order`의 차수 검증(템플릿 단면 12개, 세분 3단계, 실행 전에 판정 기준 커밋)에서 Z0·Zdiff·Zcommon은 추정/실제 1.25–1.48로 덮였지만 `eps_eff` 양 11개 중 5개(계열 8개 중 4개)가 최대 2.10배 과소 추정되어, 규칙에 따라 1.25 × 2.10의 계수 하나를 둡니다. 이 계수로 판정한 모든 양이 덮이고 Z0류 추정은 실제 오차의 3.3–3.9배입니다. 원자료는 연구와 함께 보관합니다. 외삽값은 그대로입니다.

- Workbench: with the accuracy box ticked, Check input works again (only recording and project runs refuse the estimate), and loading an example clears the box as it clears the other diagnostics. The saved-analysis browser test covers the box: Check, the refused record, the result against the engine and clearing on example load.
  Workbench: 정확도 상자를 선택해도 입력 Check가 다시 동작하고(기록·프로젝트 실행만 추정을 거부), 예제를 불러오면 다른 diagnostic처럼 상자도 해제됩니다. saved-analysis 브라우저 시험이 정확도 상자를 확인합니다: Check, 거부되는 기록, 엔진과 비교한 결과, 예제 불러오기 시 해제.

- Tools: `tools/accuracy_order` (unshipped study, EN/KO README) fixes, before its first run, how the order assumed by the accuracy estimate is checked on twelve template sections at three refinements, and the pass criteria: the estimate covers the actual error of every judged quantity, and over-estimation stays within 4 times where the error is at least 0.01 %. No product code changes.
  도구: `tools/accuracy_order`(배포하지 않는 연구, 영·한 README)에 첫 실행 전에 정확도 추정의 가정 차수를 템플릿 단면 12개·세분 3단계로 확인하는 방법과 판정 기준을 고정했습니다: 판정한 모든 양에서 추정이 실제 오차를 덮을 것, 오차 0.01 % 이상에서 과대 추정 4배 이내. 제품 코드 변경은 없습니다.

- The accuracy diagnostic solves the base once and reuses it for the estimate instead of solving it again, so it costs 4.1–5.5 times the plain run on the same five templates instead of 5.0–6.6 times (one thread, Linux). Outputs with and without the option are unchanged byte for byte.
  정확도 diagnostic이 기본 해석을 한 번만 하고 추정에 그대로 재사용하므로, 같은 템플릿 다섯 개에서 비용이 일반 실행의 5.0–6.6배에서 4.1–5.5배로 줄었습니다(1 스레드, Linux). 옵션 유무와 관계없이 출력은 바이트 단위로 같습니다.

- Docs: the execution request page (EN/KO) says a request with the `accuracy` diagnostic needs an engine that includes it; earlier engines refuse it instead of running without the estimate, so the schema stays `sipi.execution-request/1` and earlier request bytes and ids are unchanged.
  문서: execution request 문서(영·한)에 `accuracy` diagnostic이 든 요청은 이를 포함한 엔진이 필요하다고 적었습니다. 이전 엔진은 추정 없이 실행하지 않고 거부하므로 스키마는 `sipi.execution-request/1`을 유지하고 기존 요청 바이트·id는 그대로입니다.

- Add an optional accuracy estimate for cross-section results: `execute_saved(..., diagnostics=['accuracy'])`, `sipi run --diagnostic accuracy`, `sipi.accuracy.estimate_accuracy(document)` and a workbench Saved-analysis checkbox. It solves once more with `edge_size`, `far_size` and `grade` halved and reports per quantity the change, a Richardson estimate with a stated order 1 (twice the change; the default mesh's actual error was 1.47–1.67 times the change on Cohn striplines) and the extrapolated value, plus, for template sections with their rule's default box, the open-wall truncation bound recorded in the box study. Off by default: without it outputs, request ids and receipts are byte-identical. It costs 5.0–6.6 times the plain run on five templates. `sipi.execution-request/1` may list `accuracy` for cross-sections and template sections; earlier engines refuse such requests.
  단면 결과의 선택 정확도 추정을 추가했습니다: `execute_saved(..., diagnostics=['accuracy'])`, `sipi run --diagnostic accuracy`, `sipi.accuracy.estimate_accuracy(document)`, workbench Saved analysis 선택 상자. `edge_size`·`far_size`·`grade`를 반으로 줄여 한 번 더 풀고, 양마다 변화, 차수 1을 명시한 Richardson 추정(변화의 2배. Cohn 스트립라인에서 기본 메시 실제 오차는 변화의 1.47–1.67배), 외삽값을 보고하며, 규칙 기본 상자의 템플릿 단면에는 상자 연구에서 기록한 열린 벽 절단 상한을 붙입니다. 기본은 꺼짐이며 꺼져 있으면 출력·요청 id·영수증이 바이트 단위로 같습니다. 비용은 템플릿 다섯 개에서 일반 실행의 5.0–6.6배입니다. `sipi.execution-request/1`은 단면·템플릿 단면에 `accuracy`를 넣을 수 있으며, 이전 엔진은 그런 요청을 거부합니다.

- Containers admit `sipi.transmission-line/10` in new versions only: `sipi.circuit/3`, `sipi.network-assembly/3`, `sipi.network-transforms/4`, `sipi.network-band/3` and `sipi.line-length-design/4` are their predecessors plus a nested /10 (and the new assembly/transforms versions where those nest). A wrapped per-face stripline gives the same network and RLGC as the line alone, bit for bit. Earlier versions keep refusing /10 with a message that names the new versions, so their saved documents and results are unchanged; a new version without /10 is the previous document with only the schema name changed. Tests that checked a "future" schema name now use the next unused version.
  컨테이너는 새 버전에서만 `sipi.transmission-line/10`을 받습니다. `sipi.circuit/3`, `sipi.network-assembly/3`, `sipi.network-transforms/4`, `sipi.network-band/3`, `sipi.line-length-design/4`는 이전 버전에 중첩 /10(그리고 중첩하는 곳에서는 새 assembly·transforms 버전)을 더한 것입니다. 감싼 면별 stripline은 선로 단독과 네트워크·RLGC가 비트 단위로 같습니다. 이전 버전은 새 버전을 안내하는 메시지로 /10을 계속 거절하므로 저장 문서와 결과가 바뀌지 않고, /10이 없는 새 버전 문서는 스키마 이름만 바뀐 이전 문서입니다. "미래" 스키마 이름을 검사하던 시험은 다음 미사용 버전을 씁니다.

- Docs: the roughness page (EN/KO) explains how to choose and assign a model: Hammerstad and Groiss saturate at a resistance ratio of 2 and can understate the added loss of rough foil; Cannonball-Huray tends to the same high-frequency ratio (about 8.3) for every Rz and can overstate it for low-profile foil; the datasheet value (Ra, Rq or Rz, which side, which definition) has to match the model input and can matter more than the model; faces of one conductor are assigned separately rather than averaged.
  문서: 거칠기 문서(영·한)에 모델 고르기와 지정 방법을 적습니다. Hammerstad·Groiss는 저항 배율 2에서 포화해 거친 동박의 증가분을 과소평가할 수 있고, Cannonball-Huray는 모든 Rz에서 같은 고주파 배율(약 8.3)로 다가가 저조도 동박에서 과대평가할 수 있으며, 데이터시트 값(Ra·Rq·Rz, 어느 면, 어떤 정의)이 모델 입력과 맞아야 하고 모델 선택보다 결과를 더 좌우할 수 있으며, 한 도체의 면들은 평균하지 말고 따로 지정합니다.

- Per-face roughness on the default panel path between two grounds: `sipi.transmission-line/10` (and `sipi.method-transmission-line/3`, which it delegates to) runs `surface-faces` conductors with the panel method for two grounds with open sides, and that is their default there. Each signal face (bottom, top, left, right), each plane and each ground trace takes its own metal and existing roughness model (smooth, Hammerstad, Groiss, causal Huray, Cannonball-Huray, or a layered metal), applied to that face's part of one panel solve's current Gram (R = Σ Re Zs_b · parts_b) by the existing `sipi.two-ground-face-panel-transmission-line/1`. A face-dependent line no longer needs two solves averaged. Measured on a symmetric 0.2 mm × 17.5 µm stripline at 1 and 10 GHz: the same model on every face reproduces the single-model line (C, G bit-identical, R, L within 1e-12); one rough face raises R by exactly its share (top/bottom 31.4 %, each side 18.6 % of the signal faces), with top/bottom, left/right and plane swaps symmetric to 1e-12; the two-solve average overstates a rough top face by (0.5 − 0.314) of the rough−smooth difference. Bottom-ground and open-box sections still refuse `surface-faces` with the panel method (their shared solves give whole-conductor currents only), with no fallback. Versions 8 and 9, method-line 1 and 2, every other version-10 input and containers (which do not yet admit /10) are unchanged.
  기본 panel 경로에서 두 접지 사이의 면별 거칠기: `sipi.transmission-line/10`(과 이것이 맡기는 `sipi.method-transmission-line/3`)은 옆면이 열린 두 접지에서 `surface-faces` 도체를 panel 방법으로 실행하고, 그곳에서는 이것이 기본값입니다. 신호의 각 면(bottom, top, left, right), 각 평면, 각 접지 트레이스가 자기 금속과 기존 거칠기 모델(smooth, Hammerstad, Groiss, causal Huray, Cannonball-Huray, 층 금속)을 가지며, 기존 `sipi.two-ground-face-panel-transmission-line/1`이 panel 풀이 한 번의 전류 Gram 중 그 면의 몫에 적용합니다(R = Σ Re Zs_b · parts_b). 면마다 다른 선로를 두 번 풀어 평균할 필요가 없습니다. 0.2 mm × 17.5 µm 대칭 stripline, 1·10 GHz에서 잰 값: 모든 면에 같은 모델이면 단일 모델 선로와 같고(C·G 비트 동일, R·L 1e-12 안), 한 면만 거칠면 R이 정확히 그 면의 비중(신호 면 중 윗면·아랫면 31.4 %, 옆면 각 18.6 %)만큼 늘며, 위·아래, 왼쪽·오른쪽, 평면 교환은 1e-12 안에서 대칭입니다. 두 번 풀어 평균하면 거친 윗면을 (거친 것 − 매끈한 것) 차이의 (0.5 − 0.314)만큼 과대평가합니다. 아래 접지 단면과 열린 상자는 panel 방법의 `surface-faces`를 계속 거절하며(공유 풀이가 도체 전체 전류만 줌) 다른 방법으로 바꾸지 않습니다. 버전 8·9, 방법 선로 1·2, 버전 10의 다른 입력, 컨테이너(아직 /10을 받지 않음)는 바뀌지 않습니다.

- The same bounded parsing (nesting, float-overflow integers handled by `_number`, unpaired surrogates) now applies to the `loads` of every saved document class: 115 more `loads` methods that parsed with `json.loads` and the strict hooks now use the shared helper, so all 121 classes reject excessive nesting and unpaired surrogates with `ValueError` before validation. The offline workbench's request body uses it too: a deeply nested body or one with an unpaired surrogate is an HTTP 400 with a message, where it previously escaped the request handler and dropped the connection. Valid text parses to the same values and canonical output.
  같은 제한 파싱(중첩, `_number`가 처리하는 float 범위 밖 정수, 짝 없는 surrogate)을 모든 저장 문서 클래스의 `loads`에 적용합니다. `json.loads`와 엄격 hook으로 파싱하던 `loads` 115개가 공통 헬퍼를 쓰게 되어, 121개 클래스 모두 과도한 중첩과 짝 없는 surrogate를 검증 전에 `ValueError`로 거부합니다. 오프라인 workbench 요청 본문도 이 헬퍼를 씁니다. 깊게 중첩되었거나 짝 없는 surrogate가 든 본문은 메시지와 함께 HTTP 400을 받습니다. 이전에는 예외가 요청 처리기 밖으로 나가 연결이 끊겼습니다. 유효한 텍스트는 같은 값과 같은 정규 출력으로 파싱됩니다.

- Saved-text loaders reject three more malformed inputs with `ValueError` instead of other exceptions: nesting deeper than 64 objects/arrays or 32 directly nested arrays (previously `RecursionError` from the parser or validators, or NumPy's `RuntimeError` past 32 dimensions), integers beyond the float range in numeric fields (previously `OverflowError`), and strings with unpaired surrogates such as `"\ud800"` (previously accepted, leaving canonical text that UTF-8 cannot encode or reload). This applies to `normalize_saved`/`execute_saved`/`SavedExecutionRequest` and to the `loads` of template sections, impedance designs and studies, quasistatic lines, projects and execution records. A new seeded mutation test (`test_saved_loader_fuzz.py`, standard-library `random`) checks these loaders against deleted fields, changed types, nonfinite/huge numbers, deep nesting, long/Unicode strings, duplicate/unknown fields and forged schema versions: each mutated text is accepted and reloads its canonical form, or is rejected with `ValueError`/`TypeError` before meshing. Valid documents, results, values and tolerances are unchanged.
  저장 텍스트 로더가 잘못된 입력 세 가지를 다른 예외 대신 `ValueError`로 거부합니다. 객체·배열 64단계 또는 배열 안 배열 32단계를 넘는 중첩(이전에는 파서·검증기의 `RecursionError` 또는 32차원을 넘는 NumPy `RuntimeError`), 숫자 필드의 float 범위를 넘는 정수(이전 `OverflowError`), `"\ud800"`처럼 짝이 없는 surrogate가 든 문자열(이전에는 받아들였지만 그 정규 텍스트를 UTF-8로 인코딩하거나 다시 열 수 없었음)입니다. `normalize_saved`/`execute_saved`/`SavedExecutionRequest`와 템플릿 단면·임피던스 설계·연구·quasistatic 선로·프로젝트·실행 기록의 `loads`에 적용됩니다. 새 시드 고정 변형 시험(`test_saved_loader_fuzz.py`, 표준 라이브러리 `random`)은 필드 삭제·타입 변경·비유한/거대 숫자·깊은 중첩·긴/유니코드 문자열·중복/알 수 없는 필드·스키마 버전 위조로 이 로더들을 확인합니다. 변형된 텍스트는 받아들여져 정규 형태를 다시 열거나, 메시 전에 `ValueError`/`TypeError`로 거부되어야 합니다. 유효한 문서·결과·수치·허용오차는 바뀌지 않습니다.

- The coupled, PSD coupled, multiconductor and PSD multiconductor Debye ladder engines take one to four pole matrices (one or two before), like the scalar engine, so datasheet fits reduced to three or four poles run on coupled lines. Results with one or two poles are bit-identical (checked against unchanged main for all four engines). Saved documents of these engines and the capacitive, reactive, Norton and mixed variants keep one or two, so their schemas do not change.
  결합, PSD 결합, 다신호, PSD 다신호 Debye ladder 엔진이 스칼라 엔진처럼 pole 행렬 1~4개를 받습니다(이전 1~2개). 그래서 pole 3~4개로 축소한 데이터시트 피팅을 결합 선로에서 실행할 수 있습니다. pole 1~2개 결과는 비트 단위로 같습니다(네 엔진 모두 바뀌지 않은 main과 비교). 이 엔진들의 저장 문서와 capacitive·reactive·Norton·mixed 변형은 1~2개를 유지하므로 스키마는 바뀌지 않습니다.

- `fit_datasheet_dielectric` gains optional `max_poles` (1..4) and `band_hz`: the time-domain Debye ladder engines take at most 4 poles and the default fit has 36, so these replace the model by one with the fewest poles whose relative Dk/Df difference from the full model over the band, and whose datasheet-point errors, are within `max_error` (`full_model` and `reduction_error` keep the comparison). Measured for an FR-4-like datasheet pair over 0.1–50 GHz: three poles, 0.97 %, step-response difference 1.3e-3; the ladder engine's time and memory grow about 40 MiB per pole. The datasheet page (EN/KO) gives the poles_per_decade and pole-count trade-off tables and no longer says the 36-pole model runs in those engines. Defaults are unchanged.
  `fit_datasheet_dielectric`에 선택 인자 `max_poles`(1~4)와 `band_hz`가 생겼습니다. 시간 영역 Debye ladder 엔진은 pole을 최대 4개만 받는데 기본 피팅은 36개이므로, 대역에서 전체 모델과의 Dk/Df 상대 차이와 데이터시트 점 오차가 모두 `max_error` 안에 드는 가장 적은 pole 수의 모델로 바꿉니다(`full_model`, `reduction_error`에 비교가 남음). FR-4형 데이터시트 쌍을 0.1–50 GHz에서 측정한 결과: pole 세 개, 0.97 %, 계단 응답 차이 1.3e-3이었고, ladder 엔진의 메모리는 pole당 약 40 MiB 늘어납니다. 데이터시트 문서(영·한)에 poles_per_decade와 pole 수의 교환 관계 표를 넣고, 36-pole 모델이 그 엔진에서 돈다는 잘못된 문장을 고쳤습니다. 기본값은 그대로입니다.

- New `sipi.datasheet_dielectric`: `fit_datasheet_dielectric(frequency_hz, dk, df)` fits a causal, passive model to datasheet Dk/Df at 1 to 32 frequencies (a relaxation spectrum constant in log frequency between the band edges and the datasheet frequencies, realized as an ordinary `DebyeDielectric`, so it is saved and used wherever a material is), with relative errors at the points and an acceptance limit; `causal_replacement(ConstantDielectric, f)` gives the `WidebandDielectric` with the same Dk/Df at `f`. A new page (EN/KO) says which dielectric model to use and why a constant loss tangent is not causal (measured precursor area of a lossy line: 2.9e-3 constant tangent, 4.9e-5 or less causal). Recommendation only: `tan_delta` defaults, saved documents and recorded values are unchanged.
  새 `sipi.datasheet_dielectric`: `fit_datasheet_dielectric(frequency_hz, dk, df)`가 1~32개 주파수의 데이터시트 Dk/Df에 인과·수동 모델을 맞춥니다(대역 끝과 데이터시트 주파수 사이에서 로그 주파수에 대해 일정한 relaxation spectrum을 일반 `DebyeDielectric`으로 구현하므로 재료를 받는 모든 곳에서 저장·사용 가능). 각 점의 상대 오차와 수락 기준을 함께 돌려줍니다. `causal_replacement(ConstantDielectric, f)`는 `f`에서 같은 Dk/Df를 갖는 `WidebandDielectric`을 줍니다. 새 문서(영·한)가 어떤 유전체 모델을 쓸지와 상수 손실 탄젠트가 왜 인과적이지 않은지 설명합니다(손실 선로의 측정 선행 면적: 상수 탄젠트 2.9e-3, 인과 모델 4.9e-5 이하). 권장만 하며 `tan_delta` 기본값, 저장 문서, 기록값은 그대로입니다.

- Experimental `sipi.multiline`: every line pair now follows a prediction from the combined gamma instead of its own history. A pair crossing a half-wave degeneracy (beta dL a multiple of pi, where its two eigenvalues meet) could keep the swapped eigenvalue: on five synthetic lines with S noise 1e-2 the median beta error was 0.11 (423 times scikit-rf NISTMultilineTRL) and on a public 150 GHz measured set eps_eff was about 0.5 % low above 100 GHz with 22 % of frequencies flagged; now 1.33 times NIST, at most 5 flagged samples of 6000, and noise-free and low-noise results are unchanged. New tests: a short pair through the degeneracy, five lines at noise 1e-2, and a scikit-rf NISTMultilineTRL cross-check (median beta error at most 1.5 times NIST). The wrong-hint test now checks the first sample, because later samples follow the combined (wrong) branch and can look consistent. Docs (EN/KO) say not to use frequencies where `branch_consistent` is False and explain the degeneracy.
  실험 `sipi.multiline`: 모든 선로 쌍이 자기 이력 대신 결합 gamma의 예측을 따릅니다. 반파장 퇴화점(beta dL이 pi의 정수배, 두 고유값이 만나는 곳)을 지나는 쌍이 바뀐 고유값에 머물 수 있었습니다: 합성 5선 S 잡음 1e-2에서 beta 오차 중앙값 0.11(scikit-rf NISTMultilineTRL의 423배), 공개 150 GHz 측정에서 100 GHz 이상 eps_eff 약 0.5 % 낮음, 주파수 22 % 표시. 이제 NIST의 1.33배, 6000 표본 중 표시 최대 5개이며 무잡음·저잡음 결과는 그대로입니다. 새 시험: 퇴화를 지나는 짧은 쌍, 5선 잡음 1e-2, scikit-rf NISTMultilineTRL 교차 검사(beta 오차 중앙값 NIST의 1.5배 이하). 틀린 힌트 시험은 첫 표본을 확인합니다. 나중 표본은 결합된 (틀린) 가지를 따라 일관돼 보일 수 있기 때문입니다. 문서(영·한)에 `branch_consistent`가 False인 주파수를 쓰지 말라는 안내와 퇴화점 설명을 넣었습니다.

- Experimental `sipi.multiline.extract_multiline(networks, lengths, eps_eff_hint=None)` extracts the propagation constant gamma(f) = alpha + j beta, attenuation in Np/m and dB/m, and eps_eff(f) = (beta c / omega)^2 from two or more two-port measurements of one line at different lengths with the same launches, without knowing the launches or the line impedance (eigenvalues of M_j M_i^-1, the TRL line step). With three or more lines every pair is solved, pairs are combined with weights dL^2 |sinh(gamma dL)|^2, and the weighted pair scatter (`residual_alpha`, `residual_beta`) and a 2 pi branch check (`branch_consistent`) are reported. Tests build lines and asymmetric launches from closed-form ABCD algebra: exact gamma to a relative 1e-9 (two and three lines, many 2 pi wraps, Touchstone round trip, DC sample), a wrong branch hint is flagged, and the residual grows in proportion to added S noise. No measurement data are used; line impedance and launch de-embedding are not provided. Docs: `multiline.md` (EN/KO), linked from the network pages. No existing API, schema, value or tolerance changes.
  실험 API `sipi.multiline.extract_multiline(networks, lengths, eps_eff_hint=None)`가 같은 발로 잰 길이가 다른 같은 선로의 2포트 측정 2개 이상에서 발과 선로 임피던스를 몰라도 전파 상수 gamma(f) = alpha + j beta, 감쇠(Np/m, dB/m), eps_eff(f) = (beta c / omega)^2를 추출합니다(M_j M_i^-1의 고유값, TRL의 line 단계). 선로 3개 이상이면 모든 쌍을 풀어 가중치 dL^2 |sinh(gamma dL)|^2로 결합하고, 가중 쌍 산포(`residual_alpha`, `residual_beta`)와 2 pi 가지 검사(`branch_consistent`)를 보고합니다. 시험은 닫힌 꼴 ABCD로 선로와 비대칭 발을 만듭니다: 정확한 gamma를 상대 1e-9로 복원(선로 2·3개, 여러 번의 2 pi 감김, Touchstone 왕복, DC 표본), 틀린 가지 힌트 표시, 더한 S 잡음에 비례한 잔차 증가. 측정 자료는 쓰지 않았고 선로 임피던스와 발 디임베딩은 제공하지 않습니다. 문서: `multiline.md`(영·한), network 문서에서 연결. 기존 API·스키마·수치·허용오차는 바뀌지 않습니다.

- Add the experimental read-only IBIS reader `sipi.ibis` for basic, non-AMI `.ibs` content: header, `[Component]` with `[Package]` and `[Pin]` RLC, `[Model]` parameters (Model_type, Vinl/Vinh, C_comp, ...), ranges, V-I tables (`[Pulldown]`, `[Pullup]`, `[GND Clamp]`, `[POWER Clamp]`), `[Ramp]` and rising/falling V-t waveforms with typ/min/max columns, `NA`, scale letters (decimal scaling) and `[Comment Char]`; lines over 120 characters, non-ASCII text and malformed tables are refused with the line. Every other keyword (IBIS-AMI `[Algorithmic Model]`, `[External Model]`, package-model and EBD keywords, ...) and unknown model parameters are listed in `unsupported`, never silently ignored. Helpers give 20–80 % edge times from the ramp and from the waveforms separately with their difference, a small-signal output resistance from a V-I table, a `tx` fragment for the eye document and a validated die–C_comp–R/L–C–pin network-assembly draft; drafts are marked for review and not run. Tests use synthetic files written for them (no vendor models); the IBIS specification text is not reproduced.
  기본 비-AMI `.ibs` 내용을 읽는 실험용 읽기 전용 IBIS 판독기 `sipi.ibis`를 추가했습니다: 머리말, `[Package]`·`[Pin]` RLC가 있는 `[Component]`, `[Model]` 매개변수(Model_type, Vinl/Vinh, C_comp …), 범위, V-I 표(`[Pulldown]`, `[Pullup]`, `[GND Clamp]`, `[POWER Clamp]`), `[Ramp]`, 상승·하강 V-t 파형을 typ/min/max 열, `NA`, 배율 글자(십진 배율), `[Comment Char]`와 함께 읽습니다. 120자를 넘는 줄, ASCII가 아닌 글자, 잘못된 표는 줄 번호와 함께 거절합니다. 그 밖의 키워드(IBIS-AMI `[Algorithmic Model]`, `[External Model]`, 패키지 모델·EBD 키워드 …)와 모르는 모델 매개변수는 조용히 무시하지 않고 `unsupported`에 적습니다. 도우미는 램프와 파형에서 각각 구한 20–80 % 에지 시간과 그 차이, V-I 표의 소신호 출력 저항, 아이 문서용 `tx` 조각, 검증된 다이–C_comp–R/L–C–핀 network-assembly 초안을 주며, 초안은 검토 대상으로 표시하고 실행하지 않습니다. 시험은 직접 쓴 합성 파일만 쓰며(제조사 모델 없음) IBIS 사양 본문은 옮기지 않았습니다.

- Add `sipi.diagnose_network` and `sipi.repair_network` for measured networks. The diagnosis reports raw values: largest singular value per sample with the frequency ranges above 1 + an explicit tolerance (default 0), max |S − Sᵀ|, DC presence and grid step spread; causality is marked as not assessed. Repairs are off by default and applied only when selected, in the order DC extrapolation (`real-linear`, `real-even-quadratic` or a given real matrix; Im S = 0 at DC), symmetrization (S + Sᵀ)/2 and singular-value clipping at `passivity_limit`; each records the changed frequencies, max |ΔS| and the spectral-norm change with their frequencies, and before/after diagnoses. The input network is never modified and untouched samples are copied bit for bit. Tests: a passive reciprocal network is bit-identical after every repair, an injected gain is clipped with a spectral-norm change of exactly σmax − 1, symmetrization is idempotent, DC extrapolation is checked against a line's computed DC value.
  측정 네트워크용 `sipi.diagnose_network`와 `sipi.repair_network`를 추가했습니다. 진단은 원시 값을 보고합니다: 표본별 최대 특이값과 1 + 명시 허용값(기본 0)을 넘는 주파수 구간, 최대 |S − Sᵀ|, DC 유무, 격자 간격 퍼짐. 인과성은 평가하지 않았다고 표시합니다. 보정은 기본 꺼짐이며 고른 것만 DC 외삽(`real-linear`, `real-even-quadratic`, 주어진 실수 행렬; DC에서 Im S = 0), 대칭화 (S + Sᵀ)/2, `passivity_limit`에서 특이값 자르기 순서로 적용합니다. 각 보정은 바뀐 주파수, 최대 |ΔS|와 스펙트럼 노름 변화 및 그 주파수, 보정 전후 진단을 기록합니다. 입력 네트워크는 바꾸지 않고, 건드리지 않은 표본은 비트 그대로 복사합니다. 시험: 수동·상반 네트워크는 모든 보정 뒤에도 비트 단위로 같고, 주입한 이득은 스펙트럼 노름 변화가 정확히 σmax − 1로 잘리며, 대칭화는 멱등이고, DC 외삽은 선로의 계산된 DC 값과 비교합니다.

- Add `sipi.touchstone.read_touchstone` and `dumps_touchstone` for Touchstone 1 and 2.0 S files. Reading accepts the 2.0 keywords ([Number of Ports], [Two-Port Data Order], [Number of Frequencies], [Number of Noise Frequencies], per-port [Reference], [Matrix Format] Full/Lower/Upper, [Mixed-Mode Order], information blocks, [Network Data], [Noise Data], [End]) and returns the file-level choices with the network. A [Mixed-Mode Order] file needs an explicit `mixed_mode='mixed-mode'` (2Z/Z/2/Z references) or `'single-ended'` (Mᵀ·S·M, the inverse of `LineNetwork.mixed_mode`); two-port noise data needs `noise='keep'` and is returned unconverted. Writing produces version 1 (one reference, at most four pairs per line) or 2.0 (per-port references, Lower/Upper only for exactly symmetric S, mixed-mode order, noise), RI/MA/DB and Hz–GHz; RI round trips are exact, kHz–GHz frequencies are written so they read back to the same Hz, and the defaults are byte-identical to `LineNetwork.touchstone()`. `loads_touchstone` shares the parser and keeps refusing mixed-mode and noise files, now naming the explicit choice. Tests use small synthetic files written for them.
  Touchstone 1·2.0 S 파일용 `sipi.touchstone.read_touchstone`과 `dumps_touchstone`을 추가했습니다. 읽기는 2.0 키워드([Number of Ports], [Two-Port Data Order], [Number of Frequencies], [Number of Noise Frequencies], 포트별 [Reference], [Matrix Format] Full/Lower/Upper, [Mixed-Mode Order], 정보 블록, [Network Data], [Noise Data], [End])를 받고 네트워크와 함께 파일 수준 선택을 돌려줍니다. [Mixed-Mode Order] 파일은 명시적 `mixed_mode='mixed-mode'`(기준 2Z/Z/2/Z) 또는 `'single-ended'`(Mᵀ·S·M, `LineNetwork.mixed_mode`의 역)가 필요하고, 2포트 잡음 자료는 `noise='keep'`이 필요하며 변환 없이 돌려줍니다. 쓰기는 버전 1(기준 하나, 한 줄 최대 네 쌍) 또는 2.0(포트별 기준, 정확히 대칭인 S만 Lower/Upper, 혼합 모드 순서, 잡음), RI/MA/DB, Hz–GHz를 지원합니다. RI 왕복은 정확하고, kHz–GHz 주파수는 같은 Hz로 다시 읽히게 쓰며, 기본값은 `LineNetwork.touchstone()`과 바이트 단위로 같습니다. `loads_touchstone`은 같은 판독기를 쓰고 혼합 모드·잡음 파일을 계속 거절하되 필요한 명시적 선택을 알려 줍니다. 시험은 직접 쓴 작은 합성 파일만 씁니다.

- Add `sipi.group_delay(network, output_port, input_port, *, magnitude_floor=0.0, reference_delay_s=0.0)` and `LineNetwork.group_delay`: τg = −dφ/dω of one S entry (mixed-mode entries included) on the network's own, possibly nonuniform grid, with the phase unwrapped along the samples, second-order central differences inside and three-point one-sided differences at the ends of each run of defined samples. A reference delay is removed before unwrapping and added back. Samples with |S| ≤ `magnitude_floor` (default 0: exact zeros only) are NaN and split the runs. `sipi.network-comparison/1` gains a `group_delay_s` quantity with an explicit `magnitude_floor`; undefined samples are `null`, listed and left out of summaries and limits. Tests: a pure delay is exact on uniform and random grids, a matched lossless line gives length·√(LC), mixed-mode odd/even delays, and a first-order RC converges to τ/(1+(ωτ)²) at observed order 1.97–2.00.
  `sipi.group_delay(network, output_port, input_port, *, magnitude_floor=0.0, reference_delay_s=0.0)`와 `LineNetwork.group_delay`를 추가했습니다. S 항목 하나(혼합 모드 포함)의 τg = −dφ/dω를 네트워크 자신의(비균일일 수 있는) 격자에서 구하며, 표본을 따라 위상을 펼치고 안쪽은 2차 중앙 차분, 정의된 표본 구간의 양 끝은 3점 한쪽 차분을 씁니다. 기준 지연은 펼치기 전에 빼고 다시 더합니다. |S| ≤ `magnitude_floor`(기본 0: 정확히 0인 점만)인 표본은 NaN이며 구간을 나눕니다. `sipi.network-comparison/1`에 명시적 `magnitude_floor`를 갖는 `group_delay_s` 양을 더했고, 정의되지 않는 표본은 `null`로 기록하고 요약과 허용 구간에서 뺍니다. 시험: 순수 지연은 균일·무작위 격자에서 정확, 정합 무손실 선로는 길이·√(LC), 혼합 모드 홀·짝 지연, 1차 RC는 τ/(1+(ωτ)²)로 관측 차수 1.97–2.00으로 수렴.

- Add `sipi.network-comparison/1` (`sipi.network_comparison.NetworkComparisonDocument`), a saved measured-versus-model S comparison registered with `sipi validate`/`run` and the execution receipt. It stores the measured sample data (Touchstone, RLGC or lumped) with provenance (label, optional file name, instrument, date, notes and a SHA-256 checked against the Touchstone text), any model network the circuit containers accept or a complete run receipt whose recorded network is used without recomputation (its request identity is checked), explicit port pairs, `require-equal` or explicit `renormalize` references, optional per-port delay removal, the frequency grid (model or measured), `none`/`linear` interpolation and `reject`/`drop` for unavailable points (never extrapolating), single-ended or mixed-mode basis, complex/dB/phase quantities with optional limits, and summary bands. Results give model-minus-measured differences, max/RMS per quantity and band, pass/fail where limits are set, and raw passivity/reciprocity diagnostics with no tolerance applied. Tests use only synthetic networks; existing schemas, defaults, recorded values and tolerances are unchanged.
  저장형 측정-모델 S 비교 `sipi.network-comparison/1`(`sipi.network_comparison.NetworkComparisonDocument`)을 추가했고 `sipi validate`/`run`과 실행 영수증에 등록했습니다. 측정 표본 자료(Touchstone, RLGC, lumped)와 출처(label, 선택 file name·instrument·date·notes, Touchstone 글자와 대조하는 SHA-256), 회로 컨테이너가 받는 모든 모델 네트워크 또는 기록된 네트워크를 다시 계산하지 않고 쓰는 완료 실행 영수증(요청 식별자 검사), 명시적 포트 짝, `require-equal` 또는 명시적 `renormalize` 기준 임피던스, 선택적 포트별 지연 제거, 주파수 격자(model 또는 measured), `none`/`linear` 보간과 없는 점의 `reject`/`drop`(외삽 없음), single-ended 또는 mixed-mode 기저, 허용 구간을 줄 수 있는 complex/dB/위상 양, 요약 대역을 저장합니다. 결과는 모델 빼기 측정 차이, 양·대역별 최대·RMS, 허용 구간이 있으면 통과 여부, 허용오차를 적용하지 않은 원시 수동성·상반성 진단입니다. 시험은 합성 네트워크만 쓰며 기존 스키마·기본값·기록값·허용오차는 바뀌지 않습니다.

- Browser notices: the bundled-component lists of NumPy 2.2.5 and SciPy 1.14.1 (`LICENSES_bundled.txt` at their release tags; SuperLU, ARPACK, Qhull, Cephes, HiGHS, Boost, ryu, lapack-lite, dragon4, libdivide and others), which the Pyodide wheels omit, are hash-pinned supplemental notices, so they reach `notices.txt`. Staging refuses a staged NumPy or SciPy version without its own list, and `workbench/tests/test_notice_inventory.py` checks the lists, that guard and that every license, copying and notice file inside a staged wheel is collected. bzip2 1.0.6 is confirmed by its version string in `pyodide.asm.wasm`. The redistribution review stays incomplete.
  브라우저 고지: Pyodide wheel에 빠진 NumPy 2.2.5·SciPy 1.14.1의 번들 구성요소 목록(각 릴리스 태그의 `LICENSES_bundled.txt`; SuperLU, ARPACK, Qhull, Cephes, HiGHS, Boost, ryu, lapack-lite, dragon4, libdivide 등)을 해시로 고정한 보충 고지로 넣어 `notices.txt`에 들어가게 합니다. 스테이징은 자기 목록이 없는 NumPy·SciPy 버전을 거절하고, `workbench/tests/test_notice_inventory.py`가 목록, 이 검사, 스테이징한 wheel 안의 모든 license·copying·notice 파일 수집을 확인합니다. bzip2 1.0.6은 `pyodide.asm.wasm`의 버전 문자열로 확인했습니다. 재배포 검토는 여전히 미완료입니다.

- Docs: a redistribution review packet for the browser bundle in `docs/release.md` (EN/KO), without a legal conclusion and without marking the review complete. It lists every bundled third-party component with its version, file, bytes, SHA-256, license source, notice and source terms; records that GEOS 3.12.1 (LGPL-2.1) ships as two separate WebAssembly side modules inside the Shapely wheel (`libgeos.so`, `libgeos_c.so`, needed through `dylink.0`, not statically linked) and that the hosted Worker refuses replaced files; maps where SIPI uses Shapely (galerkin and meshine do not; in workbench calculations only the normal-film forms called it); compares keeping GEOS, a browser bundle without Shapely, a first-party replacement and separately served GEOS files; notes that NumPy's and SciPy's bundled-component notices are missing from `notices.txt`; and lists the questions for the maintainers. No code, bundle or notice changes.
  문서: `docs/release.md`(영·한)에 브라우저 번들 재배포 검토 자료를 둡니다. 법률 결론을 내리지 않고 검토를 완료로 표시하지도 않습니다. 번들된 모든 제3자 구성요소의 버전·파일·바이트·SHA-256·라이선스 출처·고지·소스 조건을 표로 정리하고, GEOS 3.12.1(LGPL-2.1)이 Shapely wheel 안의 별도 WebAssembly 공유 모듈 두 개(`libgeos.so`, `libgeos_c.so`, `dylink.0`로 필요, 정적 링크 아님)로 배포되며 호스팅된 Worker는 바뀐 파일을 거절한다는 사실을 적습니다. SIPI의 Shapely 사용처(galerkin·meshine은 쓰지 않음, workbench 계산에서는 normal-film 양식만 호출)를 정리하고, GEOS 유지·Shapely 없는 브라우저 번들·자체 대체·GEOS 별도 파일 제공을 비교하며, NumPy·SciPy 번들 구성요소 고지가 `notices.txt`에 빠져 있음을 밝히고, 유지보수자에게 물을 질문을 나열합니다. 코드·번들·고지는 바뀌지 않습니다.

- Stackup tables as workbooks and IPC-2581 stackup drafts. `.xlsx` holds exactly the rows of a `stackup/1` or `result/1` table (first sheet `sipi` with the version row, one sheet per section) and is read back through the same CSV parser, with errors naming the sheet and row; formulas and dates are refused, and values that 15 digits cannot hold exactly stay text cells, so CSV → .xlsx → CSV gives identical text for every exported table. It needs the new optional extra `sipi[xlsx]` (openpyxl 3.1.5, MIT; et-xmlfile 2.0.0, MIT), also added to `sipi[test]`, CI installs and the recorded dependency versions; without it `.xlsx` use raises an ImportError with the install command. `sipi table ipc2581` / `read_ipc2581_stackup` read the stackup of IPC-2581 revision B/C files (CadHeader units, Spec Dk/Df/conductivity, Layer functions, Stackup/StackupGroup/StackupLayer with sequence and SpecRef) with the standard-library parser, refusing DTDs and entities, and write a `stackup/1` draft: dielectric layers with Dk/Df, copper layers as comments with thickness and placement; traces, air and box are left to the user, and every unused element or missing value is listed. CLI table commands take `--format auto|csv|xlsx`. A null template parameter is now exported as the bare key (it imports the same). Tests use synthetic files written for them; defaults, recorded values and tolerances are unchanged.
  적층 표 통합 문서와 IPC-2581 적층 초안. `.xlsx`는 `stackup/1`·`result/1` 표의 행을 그대로 담고(첫 시트 `sipi`에 버전 줄, 구역마다 시트 하나) 같은 CSV 판독기로 다시 읽으며, 오류는 시트와 행을 밝힙니다. 수식·날짜는 거절하고, 15자리로 정확히 담을 수 없는 값은 글자 셀로 두어 내보낸 모든 표가 CSV → .xlsx → CSV 뒤에 같은 글자입니다. 새 선택 extra `sipi[xlsx]`(openpyxl 3.1.5, MIT; et-xmlfile 2.0.0, MIT)가 필요하며 `sipi[test]`, CI 설치, 기록하는 의존성 버전에도 더했습니다. 없으면 설치 명령을 적은 ImportError를 냅니다. `sipi table ipc2581` / `read_ipc2581_stackup`은 IPC-2581 revision B/C 파일의 적층(CadHeader 단위, Spec Dk/Df/전도율, Layer 기능, sequence·SpecRef가 있는 Stackup/StackupGroup/StackupLayer)을 표준 라이브러리 판독기로 읽고(DTD·엔티티 거절) `stackup/1` 초안을 씁니다. 유전층은 Dk/Df와 함께, 구리층은 두께와 위치를 주석으로 적고, 트레이스·공기·상자는 사용자에게 남기며, 쓰지 않은 요소와 빠진 값을 모두 적습니다. CLI 표 명령에 `--format auto|csv|xlsx`가 생겼습니다. null 템플릿 매개변수는 이제 키만 내보냅니다(가져오기 결과는 같음). 시험은 직접 쓴 합성 파일만 쓰며 기본값·기록값·허용오차는 바뀌지 않습니다.

- Add CSV exchange for stackups and results: `sipi table import` reads a `stackup/1` table (layers with thickness, εr and tanδ; traces placed by `y` or by layer face, with copper thickness; box, mesh; optionally line length, frequencies and a perfect or surface conductor with smooth/Hammerstad/Groiss/cannonball-Huray roughness; or a section template with parameters and a required `box_rule` v1/v2) and writes the existing `sipi.cross-section/1`/`/2`, `sipi.transmission-line/2` or `sipi.template-section/1`/`/2` (resolved v2 box values and `box_rule` kept), checked by that document's own loader. `sipi table export` writes the table back in m, mm, um, mil or in and Hz–GHz; conversion is decimal, so every unit round-trips to byte-identical JSON. `sipi table results` writes SI result tables from a run receipt: C/L matrices and single, differential and common Z, εeff and delay for sections; R/L/G/C and propagation (Z, εeff, delay, dB/m split) per frequency for lines, using the existing `rlgc_propagation` and no new solve; study rows and design history. Rejections name the CSV line, section and column. Module `sipi.table_exchange`; docs `docs/packages/sipi/table_exchange.md` also propose a local-UI connection, an optional `sipi[xlsx]` extra and IPC-2581/Gerber job stackup import (designs only). Existing schemas, defaults, recorded values and tolerances are unchanged.
  적층·결과 CSV 교환을 추가했습니다. `sipi table import`는 `stackup/1` 표(두께·εr·tanδ를 가진 층, `y` 또는 층 면으로 놓고 구리 두께를 가진 트레이스, 상자, 메시, 선택적으로 선로 길이·주파수와 perfect 또는 smooth/Hammerstad/Groiss/cannonball-Huray 거칠기의 표면 도체, 또는 단면 템플릿과 매개변수, 필수 `box_rule` v1/v2)를 읽어 기존 `sipi.cross-section/1`·`/2`, `sipi.transmission-line/2`, `sipi.template-section/1`·`/2`(풀린 v2 상자 값과 `box_rule` 보존)를 쓰며, 검사는 그 문서의 로더가 합니다. `sipi table export`는 m·mm·um·mil·in과 Hz–GHz로 표를 다시 쓰고, 변환이 십진 연산이라 어느 단위든 바이트 단위로 같은 JSON으로 돌아옵니다. `sipi table results`는 실행 영수증에서 SI 결과 표를 씁니다: 단면의 C/L 행렬과 single·차동·공통 Z, εeff, 지연, 선로의 주파수별 R/L/G/C와 전파(Z, εeff, 지연, dB/m 손실 분해, 기존 `rlgc_propagation`, 새 해석 없음), study 행과 design 이력. 거절 메시지는 CSV 줄·구역·열을 밝힙니다. 모듈은 `sipi.table_exchange`이며 문서 `docs/packages/sipi/table_exchange.md`에 로컬 UI 연결, 선택 extra `sipi[xlsx]`, IPC-2581/Gerber job 적층 가져오기 제안(설계만)도 있습니다. 기존 스키마·기본값·기록값·허용오차는 바뀌지 않습니다.

- Docs: every English/Korean document pair starts with a relative link to its counterpart on the line after the title (absolute GitHub language links and old `**English** | [한국어]` switchers replaced; switchers further down moved up; body text unchanged). `tools/doc_language_links.py --fix` rewrites them idempotently, and `--check` and `tools/tests/test_doc_language_links.py` check them and the list of deliberately unpaired documents.
  문서: 모든 영·한 문서 쌍이 제목 다음 줄에 상대 경로로 서로를 가리킵니다(GitHub 절대 언어 링크와 옛 `**English** | [한국어]` 전환 줄 대체, 아래쪽 전환 줄은 위로 옮김, 본문 불변). `tools/doc_language_links.py --fix`가 멱등으로 다시 쓰고, `--check`와 `tools/tests/test_doc_language_links.py`가 링크와 일부러 짝이 없는 문서 목록을 검사합니다.

- New template `one_sided_grounded_coplanar`: a surface trace with a single coplanar ground on its right over a ground plane (board edge, one-sided ground pour). It is `grounded_coplanar` without the left ground and keeps that template's default box under both rules. Added to the template catalog (template-section /1 and /2, `z0` studies, design goals) without changing existing templates or recorded values. Checks: one ground adds 0.503/0.501 of the two-ground capacitance increment over the microstrip (gate 0.45–0.55), a 5 mm gap gives the microstrip Z0 to 0.030 %, and the mirrored section agrees to 1.2e-5. Docs in English and Korean.
  새 템플릿 `one_sided_grounded_coplanar`: 접지면 위 표면 선로의 오른쪽에만 coplanar 접지가 하나 있는 단면(보드 가장자리, 한쪽 ground pour). 왼쪽 접지를 뺀 `grounded_coplanar`이며 두 규칙에서 그 기본 상자를 그대로 씁니다. 템플릿 목록(template-section /1·/2, `z0` 연구, 설계 목표)에 추가했으며 기존 템플릿·기록값은 그대로입니다. 확인: 접지 하나가 마이크로스트립 대비 접지 둘의 커패시턴스 증가분의 0.503/0.501을 더함(기준 0.45–0.55), gap 5 mm에서 마이크로스트립 Z0와 0.030 %, 좌우 반사 단면과 1.2e-5 이내. 문서는 영·한.

- New template `cutout_reference_microstrip`: a surface trace over an inner plane (L2) with a centred cutout, referenced to the deeper plane (L3) at the bottom boundary. The remaining L2 copper is two finite grounded strips (`plane_width`, `plane_thickness`); `upper_height` includes that copper. A `cutout_width` equal to a trace face width to within the mesher's merge distance is refused, because the strip edge cannot be placed exactly there. Added to the template catalog (template-section /1 and /2, `z0` studies, design goals) without changing existing templates or recorded values. Checks: a wide cutout against `layered_microstrip` (Z0 0.059 %, `eps_eff` 0.019 %) and Hammerstad–Jensen (`eps_eff` ≤ 0.069 %, Z0 0.72 % → 0.34 % on refinement), a narrow cutout against a microstrip on L2 (0.10 %), and Z0 rising with cutout width. Docs in English and Korean.
  새 템플릿 `cutout_reference_microstrip`: 가운데를 잘라 낸 내층 기준면(L2) 위의 표면 선로를 아래 경계의 더 깊은 기준면(L3)에 대해 풉니다. 남은 L2 동박은 유한한 접지 띠 두 개(`plane_width`, `plane_thickness`)이고 `upper_height`가 그 동박을 포함합니다. 띠 가장자리를 선로 가장자리에 정확히 둘 수 없으므로, 메시 병합 거리 안에서 선로 면 폭과 같은 `cutout_width`는 거부합니다. 템플릿 목록(template-section /1·/2, `z0` 연구, 설계 목표)에 추가했으며 기존 템플릿·기록값은 그대로입니다. 확인: 넓은 cutout을 `layered_microstrip`(Z0 0.059 %, `eps_eff` 0.019 %)과 Hammerstad–Jensen(`eps_eff` ≤ 0.069 %, Z0 세분 시 0.72 % → 0.34 %)에, 좁은 cutout을 L2 기준 마이크로스트립(0.10 %)에 대조하고 cutout 폭에 따른 Z0 증가를 확인. 문서는 영·한.

- New templates `dual_stripline` and `coupled_dual_stripline`: one trace, or an edge-coupled pair, on one signal layer of a dual stripline with three independent dielectric layers (`lower` core, `middle` prepreg including copper, `upper` core) between grounded planes. They are added to the template catalog (template-section /1 and /2, studies with `z0` or `z_diff`/`z_diff_forward`, design goals); existing templates, saved documents and recorded values are unchanged. Checks: Cohn's conformal map for the homogeneous centred strip (0.98/0.24/0.057 % over three refinements), the two-layer and one-material limits against `layered_stripline`/`offset_stripline` and their pairs (≤ 1.8e-4), and an independent scikit-fem assembly (≤ 7.3e-15). Docs in English and Korean.
  새 템플릿 `dual_stripline`·`coupled_dual_stripline`: 접지 평면 사이에 독립 유전체 세 층(`lower` core, 동박을 포함하는 `middle` prepreg, `upper` core)이 있는 dual stripline의 한 신호층에 선로 하나 또는 edge-coupled 쌍을 둡니다. 템플릿 목록(template-section /1·/2, `z0` 또는 `z_diff`/`z_diff_forward` 연구, 설계 목표)에 추가했으며 기존 템플릿·저장 문서·기록값은 그대로입니다. 확인: 균일 재료 중앙 선로의 Cohn 등각사상(세분 세 번 0.98/0.24/0.057 %), 2층·단일 재료 극한을 `layered_stripline`/`offset_stripline`과 그 쌍에 대조(≤ 1.8e-4), 독립 scikit-fem 조립(≤ 7.3e-15). 문서는 영·한.

- Release preparation, nothing published: `docs/release.md` (EN/KO) records the readiness of the PyPI, browser and Windows paths, the version and changelog rules and the switch from the pinned engine commit to published galerkin/meshine versions. `tools/check_release.py` checks a built sdist and wheel (one each, equal versions in pyproject, `sipi.__version__` and the artifacts, Apache-2.0 metadata, byte-identical LICENSE/NOTICE, package-only wheel, no development paths in the sdist, absolute links in the PyPI description, no direct URL requirements); `--release` also requires a final version, its CHANGELOG heading and engine requirements equal to the published versions recorded in `dependencies.json`, which the current `"not yet verified"` refuses. `.github/workflows/release.yml` is a manual-only draft that builds an existing tag, runs these checks and the installed wheel test, and uploads the artifacts; its publish job is disabled. README links are absolute so they work on PyPI; `pyproject.toml` adds keywords and Documentation/Changelog URLs. The browser stager now hash-pins the Pyodide and CPython license texts and the array-api-compat wheel, which it fetched unpinned. The Windows executable's version resource comes from the frozen sipi wheel instead of a fixed `0.1.0.0` (same value today), and the Workbench candidate workflow can be dispatched manually. Calculations, APIs, saved documents and tolerances are unchanged.
  출시 준비이며 아무것도 게시하지 않습니다: `docs/release.md`(영·한)에 PyPI·브라우저·Windows 경로의 준비 상태, 버전·변경기록 규칙, 고정 엔진 커밋에서 게시된 galerkin/meshine 버전으로 바꾸는 절차를 적습니다. `tools/check_release.py`는 빌드한 sdist·wheel을 확인합니다(각각 하나, pyproject·`sipi.__version__`·산출물의 버전 일치, Apache-2.0 메타데이터, 바이트 단위로 같은 LICENSE/NOTICE, 패키지만 든 wheel, sdist에 개발용 경로 없음, PyPI 설명의 절대 링크, direct URL 요구 없음). `--release`는 여기에 최종 버전, 그 CHANGELOG 제목, `dependencies.json`에 기록한 게시 버전과 같은 엔진 요구를 더 요구하며, 현재의 `"not yet verified"`는 거절합니다. `.github/workflows/release.yml`은 수동 실행만 되는 초안으로, 이미 있는 태그를 빌드해 이 검사와 설치본 wheel 시험을 돌리고 산출물을 올립니다. 게시 작업은 꺼져 있습니다. README 링크를 절대 주소로 바꿔 PyPI에서도 열리고, `pyproject.toml`에 키워드와 Documentation/Changelog URL을 더합니다. 브라우저 스테이징은 고정 없이 받던 Pyodide·CPython 라이선스 문서와 array-api-compat wheel을 해시로 고정합니다. Windows 실행 파일의 버전 리소스는 고정 문자열 `0.1.0.0` 대신 동결하는 sipi wheel에서 가져오며(현재 값은 같음), Workbench candidate 워크플로는 수동 실행도 됩니다. 계산·API·저장 문서·허용오차는 바뀌지 않습니다.

- CI: the per-platform partition tables are rebuilt from Validate runs 46217386872 and 46225941647 (the tests and sources of main `8f08849`, engine pin openphysics `96aad05f`). Parts planned from the earlier tables took up to 45/47/53 min of test time on Linux/macOS/Windows, because those tables predate the faster corner harmonic solves and lack the nested `sipi.circuit/2` replay cases (`test_circuit_document`, recorded 33 s, now 376–606 s). The largest recorded part with twenty-four parts is now 29/30/36 min; applied to each of the two runs it is 32–35/33–35/38–44 min. The split modules are unchanged: splitting the corner-conductor modules or `test_reference_fem_shape_multisignal` by case does not lower the largest part, which is already the mean. The estimated times of the documentation-example cases (`tests/docs/test_examples.py`, which only the installed suite runs) are kept in the rebuilt tables; with them the largest part is 32/34/40 min. Tests, tolerances, partition count and values are unchanged.
  CI: 플랫폼별 분할 시간 표를 Validate 실행 46217386872와 46225941647(main `8f08849`의 시험·소스, 엔진 고정점 openphysics `96aad05f`)로 다시 만듭니다. 이전 표는 빨라진 모서리 harmonic 풀이 이전의 것이고 nested `sipi.circuit/2` 재생 사례(`test_circuit_document`, 기록 33 s, 현재 376–606 s)가 없어, 그 표로 정한 묶음의 시험 시간이 Linux/macOS/Windows에서 최대 45/47/53분이었습니다. 스물네 묶음에서 기록 기준 가장 큰 묶음은 이제 29/30/36분이고, 두 실행 각각에 적용하면 32–35/33–35/38–44분입니다. 나누는 모듈은 그대로입니다: 모서리 도체 모듈이나 `test_reference_fem_shape_multisignal`을 사례 단위로 나눠도 이미 평균인 최대 묶음이 줄지 않습니다. 다시 만든 표에도 문서 예제 사례(`tests/docs/test_examples.py`, 설치 실행에서만 돎)의 추정 시간을 그대로 넣었고, 이를 포함하면 가장 큰 묶음은 32/34/40분입니다. 시험·허용오차·묶음 수·수치는 바뀌지 않습니다.

- CI: the checkouts of the pinned engine and shared-package revisions (`.validation/engine`, `.validation/shared`) in all four workflows set `persist-credentials: false`, so the job token is not left in those checkouts' git configuration. Later steps only build, install and read them (`git rev-parse`/`status`), with no authenticated git operation; tests, pins and results are unchanged.
  CI: 네 워크플로에서 고정된 엔진·공유 패키지 리비전 checkout(`.validation/engine`, `.validation/shared`)에 `persist-credentials: false`를 지정해 작업 토큰이 그 checkout의 git 설정에 남지 않게 합니다. 이후 단계는 빌드·설치·읽기(`git rev-parse`/`status`)만 하고 인증이 필요한 git 작업은 없습니다. 시험·고정점·결과는 바뀌지 않습니다.

- Docs: per-template pages now label their stated default box, air and lower-air formulas as box rule v1 and state the v2 scaling (×4 with a ground plane, ×2 unbacked); the design page gives the v1 and v2 air defaults and the overview the open-wall `eps_eff` bias of both microstrip default boxes; four broken English/Korean page links and two Korean links to English pages are fixed; the default-line page says its panel controls were chosen on v1 boxes and still hold on v2, and the development guide gives the per-partition times of the current twenty-four-part tables. Code, defaults and values are unchanged.
  문서: 템플릿별 문서가 적어 둔 기본 상자·공기·아래 공기 식을 상자 규칙 v1로 표시하고 v2 배율(접지면 있으면 ×4, unbacked ×2)을 적습니다. 설계 문서는 v1·v2 공기 기본값을, 개요는 마이크로스트립 두 기본 상자의 열린 벽 `eps_eff` 치우침을 적고, 깨진 영·한 문서 링크 네 개와 영문 문서를 가리키던 한국어 링크 두 개를 고칩니다. 기본 선로 문서는 panel 제어값을 v1 상자에서 정했고 v2에서도 맞음을, 개발 문서는 현재 스물네 묶음 표의 묶음당 시간을 적습니다. 코드·기본값·수치는 바뀌지 않습니다.
- Examples and tests: `tests/docs/test_examples.py` also runs each of the 16 scripts of `examples/sipi` as `__main__` (the installed runner copies `examples/` too). `conductor_loss.py` failed on the v2 template box with the 300,000-point limit and, like the conductor-loss page, no longer gives `far_size=.1e-3` (default far size, proportional to the box; `edge_size` and `grade` unchanged). The other 15 scripts ran unchanged. Tolerances, values and defaults are unchanged.
  예제·시험: `tests/docs/test_examples.py`가 `examples/sipi`의 스크립트 16개도 각각 `__main__`으로 실행합니다(설치 실행기가 `examples/`도 복사). `conductor_loss.py`는 v2 템플릿 상자에서 30만 점 한도로 실패해, 도체 손실 문서처럼 더는 `far_size=.1e-3`을 주지 않습니다(상자 비례 기본 원격 크기, `edge_size`·`grade`는 그대로). 나머지 15개는 바꾸지 않고 실행됐습니다. 허용오차·수치·기본값은 그대로입니다.

- Tests and CI: `tests/docs/test_examples.py` runs every Python block of README.md and `docs/` (English and Korean), one case per page with the page's blocks in order in one namespace; a Korean page whose code matches its English page block for block is not run twice. Fragments are left out only by an explicit `<!-- example: not run, <reason> -->` line before the fence (six blocks today). The installed-artifact runner copies README.md and `docs/` beside the tests, so in Validate the examples run once per platform against the installed wheels, in the partitioned installed suite; the module is split by page in the partition tables with estimated times (one local Linux run, ×1.14 macOS, ×1.30 Windows) until a CI run records them, raising the largest recorded part from 30/34/39 to 32/37/42 min. Tolerances, values and defaults are unchanged.
  시험·CI: `tests/docs/test_examples.py`가 README.md와 `docs/`(영·한)의 모든 Python 블록을 실행합니다. 문서 하나가 사례 하나이고 그 문서의 블록을 차례대로 한 이름공간에서 실행하며, 코드가 영어 문서와 블록마다 같은 한국어 문서는 두 번 실행하지 않습니다. 조각은 펜스 앞의 명시적 `<!-- example: not run, <이유> -->` 줄로만 제외합니다(현재 블록 여섯 개). 설치 산출물 실행기가 README.md와 `docs/`를 시험 옆에 복사하므로 Validate에서 분할된 설치 시험 집합이 플랫폼마다 한 번, 설치된 휠로 예제를 실행합니다. 분할 표에서는 이 모듈을 문서 단위로 나누고 CI 실행이 기록하기 전까지 추정 시간(로컬 Linux 1회, macOS ×1.14, Windows ×1.30)을 넣어, 기록 기준 최대 묶음이 30/34/39분에서 32/37/42분이 됩니다. 허용오차·수치·기본값은 그대로입니다.

- Docs: the `corner_size = edge_size / 4` example of the default-mesh page (EN/KO) now builds the `section` it meshes (a 0.5 mm microstrip); it used an undefined name and failed with NameError.
  문서: default-mesh 문서(영·한)의 `corner_size = edge_size / 4` 예제가 이제 메시할 `section`(0.5 mm 마이크로스트립)을 직접 만듭니다. 정의되지 않은 이름을 써 NameError로 실패했습니다.

- Docs: the default-line and method-line examples (EN/KO) now prepare their `geometry` (a microstrip `CrossSectionDocument`) and `conductor`, and the method-line example imports `TransmissionLineDocument`; before, they used names defined nowhere on the page and failed with NameError. The calls shown are unchanged.
  문서: default-line과 method-line 예제(영·한)가 이제 `geometry`(마이크로스트립 `CrossSectionDocument`)와 `conductor`를 직접 준비하고, method-line 예제는 `TransmissionLineDocument`를 import합니다. 전에는 문서 어디에도 정의되지 않은 이름을 써 NameError로 실패했습니다. 보여 주는 호출은 그대로입니다.

- Docs: the conductor-loss and boundary conductor-loss examples (EN/KO) no longer give `far_size=.1e-3`. With the v2 template boxes (0.08 m x 0.041 m instead of 0.02 m x 0.011 m) that absolute far size took the mesh past the 300,000-point limit, so both examples failed. They now keep `edge_size=2.5e-6` and `grade=.05` near the traces and use the default far size, max(width, height)/24, which is proportional to the box (the coupled microstrip of the conductor page: 49,243 nodes). Defaults, recorded values and tolerances are unchanged.
  문서: 도체 손실과 경계별 도체 손실 예제(영·한)가 더는 `far_size=.1e-3`을 주지 않습니다. v2 템플릿 상자(0.02 m x 0.011 m 대신 0.08 m x 0.041 m)에서는 그 절대 원격 크기로 메시가 300,000점 한도를 넘어 두 예제가 실패했습니다. 이제 트레이스 근처의 `edge_size=2.5e-6`과 `grade=.05`는 그대로 두고 상자에 비례하는 기본 원격 크기 max(width, height)/24를 씁니다(도체 문서의 결합 마이크로스트립: 49,243 절점). 기본값·기록값·허용오차는 그대로입니다.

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
