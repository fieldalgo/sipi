# 선형 모서리 밀도·면별 금속 전송선 저장

[English](../../../../../packages/sipi/two_ground_linear_corner_face_panel_line.md)

`sipi.two_ground_linear_corner_face_panel_line`의
`TwoGroundLinearCornerFacePanelTransmissionLineDocument`는 별도 스키마
`sipi.two-ground-linear-corner-face-panel-transmission-line/1`을 사용합니다. 이 문서는
[선형 모서리 밀도 전류](two_ground_linear_corner_conductor.md), 기존 면별 표면 금속
법칙, 같은 단면의 유전체 장, 다도체 RLGC 네트워크를 연결합니다. 기존 스키마와 기본값은
바뀌지 않으며, 정규화가 오래된 입력에 이 방법을 몰래 선택하는 일은 없습니다.

유한한 직사각형/사다리꼴 Trace 신호가 한 개 또는 두 개 있고, 위·아래가 접지이며
측면이 열린 `CrossSectionDocument`를 사용합니다. 각 신호에는 아래·위·왼쪽·오른쪽 금속
기록이 명시적으로 있습니다. 기준(reference)에는 아래·위 동박이 있고, `sides: null`이며
`conductors`는 비어 있습니다. 코팅, 거칠기, 잔여 금속 코어, 재료 소유, 표피 깊이 제한은
바뀌지 않습니다. 단위는 SI이고, 페이저 규약은 `exp(+j omega t)`입니다.

생성자 인수는 `cross_section`, `frequency`, `materials`, `conductors`, `reference`,
`ground_thickness`, `length`, `z_ref`와 패널 제어값입니다. 기본값은 분할 32, 실제 fine
접지 모드 256, 보간 차수 24입니다. 각 변의 물리 패널은 분할 수보다 여섯 개 적고, 패널마다
밀도 모드가 두 개 있습니다. 입력 검사는 공유 솔버를 조회하기 전에 전체 물리 패널 예산
512를 확인합니다. Trace 하나는 최대 134 분할, 둘은 최대 70 분할까지 허용되며, 32->64
세분은 두 경우 모두 들어갑니다. 모든 개수는 짝수이며, 접지 모드는 64–4096 범위이고 그
절반의 개수와 비교합니다. 자원이 부족해도 더 거친 계산으로 대체하지 않습니다.

`dumps`, `loads`, `from_dict`, `to_dict`는 분리된 엄격한 JSON을 보존합니다. 정규화는 장을
풀지 않고 국소 입력 검사만 합니다. `analyze()`는 R/L/G/C, 네트워크, 정확한 입력, 실제로
재사용한 유전체 메시, 불변 전류 설정을 유지합니다. 저장된 요청, 프로젝트, 실행 기록, CLI
경로는 같은 문서, 주파수 예산, 계산을 사용합니다. 가져온 영수증에 선언된 아티팩트 해시는
설치된 파일의 증명이 아닙니다.

`current_record()`는 `two-ground-linear-corner-power-faces-all-active`를 식별자로 쓰고,
그 안에 중첩된 전체 전류 기록은 `two-ground-linear-corner-power-all-active`를 식별자로
씁니다. 진공 활성 전류 factor는 그대로 보존하며, 유전체 층은 같은 기하에서 C/G에 영향을
줍니다. 전류 모델은 여전히 균질 자기 외부 영역 근사이며, 내부 인덕턴스는 외부
인덕턴스에 한 번만 더합니다.

`TwoGroundLinearCornerFacePanelLineError`는 실패한 전류, 메시, 유전체 또는 네트워크
단계, 원인, 정확한 입력, 완료된 부분 작업을 보존합니다. 저장 실행은 실패를 보존하며,
부분 결과는 완료가 아닙니다. 다른 해상도·목표·제조 연구 스키마는 이 새 엔진을 자동으로
선택하지 않으며, 그 명시적 연결은 별도 작업입니다.

검사는 균질 C/G와 역 인덕턴스 항등식, 독립 전압/전류 네트워크 전파, 수동성, 변하지
않는 비균질 C/G와 메시 기하, 직접 면 손실 일치, 장 계산 없는 입력 검사, 형식이 있는
실패, 실제 저장/CLI/프로젝트 재실행을 다룹니다. 전류 장 수렴과 해석적/참조 근거는 정확히
고정한 공유 엔진과 어댑터의 근거를 그대로 따릅니다. 이것이 고정 가드, 임의 기하, 유전체
경계면 모서리 법칙, 물리 쿠폰, 브라우저 실행, 다른 플랫폼을 검증하지는 않습니다.

명시적 [유한 해상도 경로](two_ground_linear_corner_face_resolution.md)는 전류·체적·측면 폭의 영향을 보존한 근거와 함께 비교합니다.

## 유계 역산

[직접 선형 전류 목표](two_ground_linear_corner_face_line_goal.md)는 매개변수 하나를 탐색하고, 고정한 체적·패널·공동 세분을 각각 따로 수행합니다.

## 제조 입력 표본

[선형 전류 물리량 연구](two_ground_linear_corner_face_line_study.md)는 명시적인 물리 면 법칙과 함께 순서가 있는 모든 표본, 실패한 행, 기술 요약을 보존합니다.
