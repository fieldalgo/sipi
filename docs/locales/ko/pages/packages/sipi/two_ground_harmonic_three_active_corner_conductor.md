# 세 활성 도체의 코너 조화기저 전류와 표면 손실

[English](../../../../../packages/sipi/two_ground_harmonic_three_active_corner_conductor.md)

명시적 모듈 `sipi.two_ground_harmonic_three_active_corner_conductor`는 범위가 제한된
공유 세 활성 도체 장을 기존 물리 표면 금속 법칙에 연결한다. 두 접지 평면 사이에
유한한 직사각형 또는 사다리꼴 `Trace` 도체가 정확히 세 개 있고, 측면이 열려 있으며,
유한 접지 트레이스가 없어야 받아들인다. 기존 한두 도체 방법과 다른 전류 방법은 바뀌지
않는다.

네 함수는 `two_ground_harmonic_three_active_corner_current_factors`,
`two_ground_harmonic_three_active_corner_face_current_factors`,
`two_ground_harmonic_three_active_corner_conductor_loss`,
`two_ground_harmonic_three_active_corner_conductor_loss_by_face`이다.
이 함수들은 기존 결과 계약을 유지한다. 물리 진공 C0는 F/m, 전류 Gram은 1/m, R은
ohm/m, 내부 인덕턴스는 H/m 단위이다. 각 신호는 아래·위·왼쪽·오른쪽 면을 유지하고,
두 평면의 기여도 구분된 채로 남는다. 장이 이미 세 개의 독립 활성 전류 기저를 쓰므로,
불필요한 항등 풀이나 가드 축약 없이 그 행렬을 그대로 복사한다.

제어값은 명시적이며 기본값은 변당 분할 32, fine 접지 모드 256, 보간 차수 24이다.
분할 수는 10부터 시작하는 짝수이지만, 물리 패널 상한 512 때문에 네 변 Trace 세 개는
48 분할로 제한된다. 따라서 32에서 48로의 비교는 그 상한을 올리지 않고 전류 밀도를
세분한다. 패널마다 정적 공간 모드가 두 개 있다. 짝수 접지 모드 64..4096도 그대로 쓸 수
있다. 패널, 체적 유전체, 유한 외곽 비교는 서로 다른 의미를 가지며, 이 어댑터는 그것들을
자동으로 고르지 않는다.

전체 금속과 면별 금속 입력은 기존 `SurfaceMetal`, 적층 금속, `TraceFaceMetals`,
`ReferenceSurfaceMetals` 계약을 쓴다. 재료·표피 깊이, 잔여 코어, 코팅, 거칠기 입력
검사는 장 계산보다 먼저 실행된다. 전류 추출은 균질 자기 외부 영역에서 하므로 유전체
메타데이터는 진공 C0·전류 factor에 들어가지 않는다. 표면 임피던스를 바꾸면 각 물리
면의 가중치가 독립적으로 다시 매겨진다. 이는 표면 섭동이며, 유한 금속 확산, 일반 미세
거칠기, 실측 동박 피팅이 아니다.

별도의 비공개 요청 캐시 이름공간을 두어 기존 동기 범위 안에서 정확히 같은 전류를
재사용할 수 있다. 기하, 라벨, 제어값, 솔버 식별이 모두 같아야 한다. 실패한 장은 결코
캐시하지 않으며, 입력 검사는 모두 그대로 실행된다. 범위를 넘어서는 아무것도 재사용하지
않는다. 전류를 재사용해도 면별 금속 평가는 건너뛰지 않는다.

검증에는 크기가 다른 사다리꼴 트레이스 세 개와 1/3/10GHz의 독립 매끈한 표면
임피던스, 양의 전력, 상반·수동 6포트 네트워크, 면별 섭동, 불변 물리 변환, 전류 보존,
분모 floor 없는 32/48 세분을 쓴다. 독립 공유 장 참조와 수치·외곽 기준은 별도의
근거로 남는다. 정확히 고정한 공유 wheel이 명시 기능을 제공해야 하며, 대체 경로는 없다.

이 함수 계층은 저장 전송선·연구·목표 스키마, UI 작업 흐름, 고정 접지 트레이스 지원,
절대 정확도, 측정이나 다른 플랫폼 검증을 추가하지 않는다. 세 신호 목표 설계에는 별도의
물리량 계약이 필요하다.

[한두 활성 도체의 선형 전류](two_ground_linear_corner_conductor.md)

별도 [세 활성 도체 저장 면별 전송선](two_ground_harmonic_three_active_corner_face_panel_line.md)은 같은 기하의 유전체 장과 6포트 네트워크를 보존한 실행 근거와 연결한다.

별도 [두 활성 도체·고정 전위 가드 어댑터](two_ground_harmonic_guard_corner_conductor.md)는 자체 입력 검사, 물리 패널 예산, 방법 식별자를 유지한다.
