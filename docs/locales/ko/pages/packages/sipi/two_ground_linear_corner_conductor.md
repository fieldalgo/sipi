# 선형 모서리 밀도 전류

[English](../../../../../packages/sipi/two_ground_linear_corner_conductor.md)

`two_ground_linear_corner_conductor`는 정확히 고정한 개발 버전 `galerkin` 의존성의
두 모드 모서리 장을 명시적으로 선택합니다. 접지된 두 평면 사이에 있는 유한한
직사각형 또는 사다리꼴 `Trace` 신호 한 개 또는 두 개를 지원하며, 측면은 열려 있습니다.
접지 트레이스와 다른 다각형 형식은 거부합니다. 이는 균질 진공 전류 추출이므로 유전체
메타데이터는 이 자기 외부 영역 factor를 바꾸지 않습니다. 유전체 경계면 모서리 장과
유한 금속 확산은 여기서 풀지 않습니다.

<!-- example: not run, fragment, section is a two-ground cross-section prepared elsewhere -->
```python
from sipi.two_ground_linear_corner_conductor import (
    two_ground_linear_corner_face_current_factors,
)

factors = two_ground_linear_corner_face_current_factors(
    section, panels_per_edge=32, ground_modes=256, interpolation_degree=24,
)
```

단면 치수는 미터 단위입니다. 각 Trace는 아래·위·왼쪽·오른쪽 면을 유지하고, 그 뒤에
아래·위 기준 동박이 이어집니다. 전류 적분은 단위 신호 전류에 대해 부호가 있는 무차원
값이고, 제곱 전류 factor의 단위는 `1/m`입니다. `C0`는 `F/m` 단위의 진공 정전용량입니다.
결과는 불변 배열과 명시 방법 진단 `two-ground-linear-corner-power-all-active`를
유지합니다. 어댑터는 공유 활성 전류 factor를 그대로 보존하며 기저 합동 변환을 하지
않습니다.

각 변에는 `panels_per_edge - 6`개의 물리 패널이 있고, 패널마다 질량이 일정한 모드와
질량이 0인 선형 모서리 밀도 모드가 하나씩 있습니다. 분할 수는 16부터 시작하는
짝수이며, 물리 패널 상한 512 때문에 Trace 하나는 최대 134, 둘은 최대 70 분할까지
허용됩니다. 기본값은 32이고, 64로 명시적으로 세분하는 것은 두 경우 모두 들어갑니다.
어댑터는 공유 솔버를 조회하기 전에 이 예산을 검사합니다. 접지 모드는 짝수 64–4096이고
보간 차수는 24로 고정됩니다. 어떤 대체 경로도 이 입력을 바꾸지 않습니다. 수치 잔차,
전류 보존, 물리적 면 분할 검사는 원래 한계를 유지합니다.

전체 경계에는 `two_ground_linear_corner_current_factors`를 쓰십시오.
`two_ground_linear_corner_conductor_loss`와
`two_ground_linear_corner_conductor_loss_by_face`는 기존 전체·면별 표면 금속 법칙을
재사용합니다. 재료, 주파수, 잔여 코어, 동박 두께 검사는 장 계산보다 먼저 실행됩니다.
저항은 `ohm/m`, 내부 인덕턴스는 `H/m` 단위이며 표면 섭동 추정값입니다. 기존 코팅·거칠기
적용 범위 제한은 그대로 유효합니다. 면 법칙은 미세 거칠기나 코팅 모서리를 풀지 않습니다.

이 직접 API는 기존 솔버 기본값, 저장 JSON 스키마, 해상도·목표·연구 문서, 브라우저
실행을 바꾸지 않습니다. 기존 [모서리 전류](two_ground_corner_conductor.md)도 계속
쓸 수 있습니다. 필요한 미공개 공유 API를 식별할 때는 패키지 버전 문자열에 기대지 말고
[정확한 아티팩트 설정](../../../../../development.ko.md)을 사용하십시오.

검증은 물리적 면 대응, 공유 엔진과 제품 전류의 일치, 실제 단일·쌍 패널 세분, 독립
표면 임피던스 주파수 법칙, 소산 전력, 상반 수동 네트워크, 불변 출력, 입력 검사 순서를
다룹니다. 공유 엔진은 별도로 해석적 모멘트, 원형 극한 기하, 등록된 P3 비교, 유한 외곽
변화를 검사합니다. 유한 세분 비교를 통과했다고 해서 절대 정확도, 물리 측정 검증, 다른
플랫폼 지원, 완전한 2D 지원을 뜻하지는 않습니다. 설계에 쓰는 각 양마다 패널 해상도와
유한 외곽 영역을 모두 세분해 확인하십시오.

별도의 [저장 면별 전송선](two_ground_linear_corner_face_panel_line.md)은 이 명시 전류 방법을 같은 기하의 유전체 장과 실행 재생에 연결합니다.

별도의 [세 활성 도체 조화 기저 전류 어댑터](two_ground_harmonic_three_active_corner_conductor.md)는 자체 입력 검사, 물리 패널 예산, 방법 식별자를 유지합니다.
