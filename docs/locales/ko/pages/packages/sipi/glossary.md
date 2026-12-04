# 용어집(영어·한국어)

[English](../../../../../packages/sipi/glossary.md)

SIPI 문서의 용어와 한국어 표준 번역입니다. 한국어 문서는 표준 용어를 쓰고, 셋째 열의
변형은 한국어 본문에 쓰지 않습니다(코드·식별자·인용한 출력은 예외).
`python tools/doc_terms.py --check`는 이런 변형을 보고하고 `--fix`는 표준 용어로 바꿉니다.
행을 더할 때는 영어 문서와 이 문서에 함께 더하세요. 도구는 두 표가 같은 용어를 담는지 확인합니다.

| 영어 | 한국어 표준 | 쓰지 말 것 | 뜻 | 관련 문서 |
|---|---|---|---|---|
| box (computational box) | `상자` | `박스` | 단면을 둘러싸고 전계를 푸는 유한한 직사각형. 벽은 열린 벽 또는 접지 벽입니다. | [design](design.md) |
| box rule | `상자 규칙` | — | 템플릿의 기본 상자 크기를 정하는 규칙(`v1` 또는 `v2`). | [design](design.md) |
| open wall | `열린 벽` | `개방 벽` | 법선 전기변위가 0인 상자 벽(절연체). | [overview](overview.md) |
| mesh | `메시` | `메쉬` | 전계를 푸는 단면의 삼각분할. | [default mesh](default-mesh.md) |
| mesh node | `절점` | — | 메시의 꼭짓점. 회로·네트워크의 node는 노드라고 씁니다. | [default mesh](default-mesh.md) |
| refinement, refine | `세분` | `세분화`, `정밀화` | 결과가 얼마나 바뀌는지 보려고 메시(또는 패널)를 더 촘촘하게 하는 것. | [default mesh](default-mesh.md) |
| relative permittivity (εr) | `상대 유전율` | `상대유전율` | 진공 유전율로 나눈 유전율. 뜻이 분명하면 유전율이라고만 써도 됩니다. | [dielectrics](dielectrics.md) |
| effective permittivity (εeff) | `유효 유전율` | `실효 유전율`, `유효유전율` | 선로와 같은 전파 속도를 주는 균일 매질의 유전율. | [overview](overview.md) |
| loss tangent (tan δ) | `손실 탄젠트` | `손실탄젠트` | 유전율 허수부와 실수부의 비. | [dielectrics](dielectrics.md) |
| causal (model) | `인과` | — | 응답이 원인보다 앞서지 않는 재료 모델. 실수부와 허수부가 서로 연결됩니다. | [dielectrics](dielectrics.md) |
| conductivity (σ) | `전도도` | `전도율`, `도전율` | 금속의 전기 전도도(S/m). | [conductor](conductor.md) |
| skin depth | `표피 깊이` | `표피깊이`, `스킨 깊이`, `침투 깊이` | 양도체에서 교류 전류 밀도가 1/e로 줄어드는 깊이. | [conductor](conductor.md) |
| capacitance | `정전용량` | `커패시턴스`, `캐패시턴스` | 전압당 전하. 선로에서는 미터당(C, C0), 집중 소자에서는 패럿. | [overview](overview.md) |
| conductance (G) | `컨덕턴스` | — | 유전체 손실에서 오는 선로의 미터당 병렬 컨덕턴스. | [network](network.md) |
| characteristic impedance | `특성 임피던스` | `특성임피던스` | 선로를 따라 진행하는 파의 전압과 전류의 비(Z0). | [overview](overview.md) |
| reference impedance | `기준 임피던스` | `참조 임피던스` | S 파라미터가 기준으로 삼는 포트 임피던스. | [network](network.md) |
| renormalize | `재정규화` | `재규격화` | S 파라미터를 다른 기준 임피던스로 다시 나타내는 것. | [network](network.md) |
| propagation constant | `전파 상수` | `전파상수` | 선로 모드의 γ = α + jβ. | [line model](line_model.md) |
| insertion loss | `삽입 손실` | `삽입손실` | `−20 log10(abs(S21))` (dB). | [network](network.md) |
| return loss | `반사 손실` | `반사손실`, `리턴 로스` | `−20 log10(abs(S11))` (dB). | [network](network.md) |
| mixed mode | `혼합 모드` | `혼합모드` | 단일 종단 포트 쌍으로 만든 차동·공통 포트. | [network](network.md) |
| differential | `차동` | `디퍼렌셜` | 쌍의 두 도체에 반대 전압이 걸리는 모드. | [network](network.md) |
| common mode | `공통 모드` | `공통모드` | 쌍의 두 도체에 같은 전압이 걸리는 모드. | [network](network.md) |
| even/odd modes | `even/odd 모드` | `짝/홀 모드` | 대칭 쌍의 두 모드. `even_odd()`가 돌려줍니다. | [overview](overview.md) |
| odd mode | `odd 모드` | `홀 모드` | 대칭 쌍의 반대칭 모드. Zdiff = 2 Zodd. | [overview](overview.md) |
| even mode | `even 모드` | `짝 모드` | 대칭 쌍의 대칭 모드. Zcommon = Zeven / 2. | [overview](overview.md) |
| crosstalk (NEXT, FEXT) | `누화` | `크로스토크` | 공격선에서 피해선의 근단·원단으로 들어가는 결합. | [termination](termination.md) |
| termination | `종단` | `터미네이션` | 포트에 연결한 소스·부하 임피던스. | [termination](termination.md) |
| harmonic | `고조파` | `하모닉` | 주기 신호 기본 주파수의 정수배. | [periodic](periodic.md) |
| coplanar | `코플래너` | `공면` | 신호 옆 같은 층에 접지 도체가 있는. | [design](design.md) |
| ground | `접지` | `그라운드` | 전위 0의 기준 도체. | [overview](overview.md) |
| trace | `트레이스` | — | 층에 놓인 도체. 신호선은 신호가 흐르는 트레이스입니다. | [overview](overview.md) |
| stackup | `적층` | `스택업` | 유전체 층과 두께의 순서. | [overview](overview.md) |
| sample (statistics) | `표본` | `샘플` | 연구에서 뽑은 매개변수 값 한 벌, 또는 시간·주파수 격자에서 표본화한 값 하나. | [study](study.md) |
| sampling | `표집` | `샘플링` | 정한 분포에서 표본을 뽑는 것. | [study](study.md) |
| tolerance (manufacturing) | `공차` | — | 제조 치수나 재료 값에 허용되는 변동. | [study](study.md) |
| tolerance (numerical) | `허용오차` | `허용 오차` | 탐색·비교 등에서 계산값에 허용되는 차이. | [design](design.md) |
| yield | `수율` | — | 한계 안에 드는 제조품의 비율과 그 신뢰 한계. | [yield](yield.md) |
| receipt | `영수증` | — | 실행 한 번의 저장 기록: 정규형 입력, 제어값, 요청 식별자, 결과. | [cli](cli.md) |
| partition (CI) | `묶음` | `샤드` | 지속 검증에서 시험 집합을 나눈 부분 하나. | [development](../../../../../development.ko.md) |
| eye (eye diagram) | `아이` | `아이패턴` | 받은 비트를 한 표본화 위상에서 겹친 그림. 열린 정도가 판정 여유입니다. | [eye diagram](eye_diagram.md) |
| unit interval (UI) | `단위 간격` | — | 심볼 하나의 길이, 1/(심볼률). | [eye engine](eye_engine.md) |
| pulse response | `펄스 응답` | `펄스응답` | 홀로 보낸 1 UI 비트 하나에 대해 1 V당 받은 전압. | [eye engine](eye_engine.md) |
| precursor | `선행 응답` | `프리커서` | t = 0 이전의 응답. 인과적이지 않은 모델이나 감긴 꼬리의 경고 신호. | [eye engine](eye_engine.md) |
| main cursor | `주 커서` | `메인 커서` | 펄스 응답에서 가장 큰 표본. 비트를 판정하는 곳. | [eye diagram](eye_diagram.md) |
| post-cursor | `후행 커서` | `포스트커서`, `포스트 커서` | 주 커서보다 1 UI 이상 뒤의 펄스 표본. 심볼 간 간섭을 일으킵니다. | [eye diagram](eye_diagram.md) |
| bit eye | `비트 아이` | — | 잡음 없이 반복 비트 패턴 하나로 만든 아이. | [eye diagram](eye_diagram.md) |
| peak distortion | `피크 왜곡` | — | 모든 비트 순서에 대한 최악 경우. BER 0의 잡음 없는 아이. | [eye diagram](eye_diagram.md) |
| statistical eye | `통계 아이` | `통계적 아이` | 잡음과 지터가 있는 무작위 비트의 아이. 위상과 문턱값에 대한 BER 지도. | [eye diagram](eye_diagram.md) |
| bit error rate (BER) | `비트 오류율` | `비트 에러율`, `비트오류율` | 판정한 비트가 틀릴 확률. | [eye diagram](eye_diagram.md) |
| jitter | `지터` | — | 표본화 클록이나 송신 에지의 시간 오차(UI). | [eye diagram](eye_diagram.md) |
| sampling (of a signal) | `표본화` | — | 신호 값을 표본 시각에서 취하는 것. 통계적 sampling은 표집입니다. | [eye engine](eye_engine.md) |
| equalization (FFE, CTLE, DFE) | `등화` | `이퀄라이제이션`, `이퀄라이징` | 채널 손실과 심볼 간 간섭을 되돌리도록 송신·수신 신호를 다듬는 것. | [eye diagram](eye_diagram.md) |
| aggressor | `공격자` | `어그레서` | 간섭하는 신호와 피해선 수신기에서의 그 펄스. 그 신호가 흐르는 선은 공격선입니다. | [eye diagram](eye_diagram.md) |
| victim | `피해선` | `빅팀` | 공격자가 있을 때 아이를 평가하는 선. | [eye diagram](eye_diagram.md) |
| level mismatch (RLM) | `준위 불일치` | `레벨 불일치` | PAM4 준위 간격이 고르지 않은 것. 안쪽 준위가 ±e이면 RLM = 3e. | [eye diagram](eye_diagram.md) |
