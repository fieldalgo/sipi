# All-active 모서리 전류와 도체 손실

[English](../../../../../packages/sipi/two_ground_corner_conductor.md)

`sipi.two_ground_corner_conductor`의 명시 함수는 공유 corner-power 장 계산을
SIPI의 기존 표면 금속 법칙에 연결합니다.

- `two_ground_corner_current_factors`: 전체 경계와 분리된 동박.
- `two_ground_corner_face_current_factors`: 트레이스의 아래·위·왼쪽·오른쪽 면.
- `two_ground_corner_conductor_loss`: 전체 경계마다 국소 금속 법칙 하나.
- `two_ground_corner_conductor_loss_by_face`: 트레이스 면별로 분리된 국소 법칙.

```python
from sipi import CrossSection, Layer, Trace
from sipi.boundary_conductor import SurfaceMetal
from sipi.face_conductor import TraceFaceMetals, ReferenceSurfaceMetals
from sipi.two_ground_corner_conductor import two_ground_corner_conductor_loss_by_face

section = CrossSection(
    [Layer("uniform", 0.002, 4.0)],
    [Trace("signal", x=0.00015, y=0.0008, width=0.0006, thickness=0.00007)],
    width=0.008, top="ground",
)
metal = SurfaceMetal(58e6)
loss = two_ground_corner_conductor_loss_by_face(
    section, [1e9, 3e9, 10e9],
    conductors={"signal": TraceFaceMetals.uniform(metal)},
    reference=ReferenceSurfaceMetals(metal, metal, None, {}),
    ground_thickness=35e-6, panels_per_edge=128, ground_modes=256,
)
```

## 범위와 해상도

유한한 사각형/사다리꼴 `Trace` 객체가 1개 또는 2개 있어야 하고, 모두 신호여야 하며,
아래·위는 접지이고 측면은 열려 있어야 합니다. 접지 트레이스, 면 배정의 일반 다각형,
신호 3개 이상은 명시적으로 거부합니다. 따라서 기존 [전체 표면](two_ground_conductor.md)
및 [면별](two_ground_face_conductor.md) 방법과 그 기본값은 바뀌지 않습니다. 고정한 공유
기능이 없으면 대체 경로 없이 `RuntimeError`를 냅니다.

치수는 미터, 주파수는 헤르츠입니다. `panels_per_edge`는 짝수 cubic 분할 수 `16..512`이며,
모서리 패치 때문에 변마다 실제 패널은 `n-6`개가 되고, 네 변 트레이스 두 개를 512로
나누면 최대 4048개입니다. 기본 분할 수는 128입니다. `interpolation_degree`는 24로
고정되며 20과 비교해 확인합니다. `ground_modes`는 **실제 fine** Fourier 개수로 짝수
`64..4096`, 기본값 256이며, 그 절반의 개수와 구적 16/32와 비교합니다. 이는 원래 방법의
coarse 개수 규약과 다릅니다.

공유 솔버는 모서리 밀도와 제곱 전류 Gram을 적분하고, 내부 잔차·세분을 `1e-10`에서,
condition을 `1e10` 미만으로 검사한 뒤 불변 whole/edge 결과 하나를 돌려줍니다. SIPI는
수치 `solve(C,C)` 변환 없이 all-active 기저를 그대로 보존합니다. 트레이스 면은 물리적
끝점으로 맞추어 아래·위·왼쪽·오른쪽 순서로 두고, 그 뒤에 아래·위 동박을 둡니다. 각 면
분할은 대각 floor 없이 부호 있는 교차항까지 포함해 항별 `1e-10`에서 전체 factor를
재현해야 합니다. 기본 진단은 `two-ground-corner-power-all-active`를 식별자로 씁니다.

`TwoGroundCurrentFactors`, `TwoGroundFaceCurrentFactors`,
`TwoGroundConductorLoss`, `FaceConductorLoss`는 기존 결과 계약을 그대로 유지합니다.
전체 법칙은 `SurfaceMetal`, 면 법칙은 `TraceFaceMetals`를 씁니다.
`ReferenceSurfaceMetals`는 두 동박을 모두 담고, 측면 법칙은 없으며, 접지 트레이스
매핑은 비어 있어야 합니다. 기존 코팅·거칠기·잔여 코어·표피 깊이 제한은 장 계산 전에
실행됩니다. 표피 깊이가 남은 최소 도체 치수의 5분의 1보다 크면 거부합니다.

factor는 균일한 자기 외부 영역의 진공 전류를 나타내며, 유전체 메타데이터는 이 전류
계산에 들어가지 않습니다. `C0`는 진공 정전용량입니다. 물리적 유전체 `C/G`는 같은 기하와
이름으로 계산한 뒤 `loss.network(C=..., G=..., length=...)`를 호출해야 합니다. 국소 표면
섭동 모델은 유한 금속 확산, 코팅 모서리, 실측 동박 보정을 풀지 않습니다. 이 함수들은 새
저장 JSON 형식이나 UI 경로를 선택하지 않습니다.

## 검증 근거와 한계

저장된 독립 scikit-fem 12.0.2(BSD-3-Clause, 배포하지 않음) P3 체적 에너지 참조는
편심 사각형 하나와 크기가 다른 사다리꼴 쌍을 다루며, 각각 검증된 메시 두 개와 내부
속도 확장 두 개를 씁니다. 시험은 진공 정전용량을 `0.05%`, 면 factor와 가중 손실을
`2%`, 전체 factor를 `1%`에서 비교하고, 1/3/10 GHz에서 해석적 표면 임피던스 식을
적용합니다. 공유 엔진은 별도로 패널 `256→512`, 유한 외곽 폭 `8→16→32 mm`, 반사를
분모 floor 없이 검사합니다. 원래 실패한 쌍의 참조 메시는 실패로 남아 있으며, 이후 더
세분한 메시 쌍이 검증된 비교를 제공합니다. 재실행(replay)은 P3를 다시 돌리지 않습니다.

표면 법칙은 직접 식, 선택한 면의 변화, whole/face 동등성, 수동성, 기존 상반 네트워크
모델과 비교해 확인합니다. 선택한 이 수치 사례들이 임의 기하, 물리 측정, 거칠기 보정,
다른 플랫폼이나 브라우저 검증을 입증하지는 않습니다. 요청한 각 양마다 패널과 외곽 경계를
세분해 보십시오. 3활성 도체 참조와 고정 접지 축약은 각자의 기준을 통과하지 못했으므로,
그 범위는 이 통과 사례에서 추론하지 않고 제외합니다.

## 모서리 방식 전송선 저장

별도의 [모서리 면별 전송선](two_ground_corner_face_panel_line.md)은 이 명시 전류 방법, 같은 기하의 유전체 장, 네트워크 결과를 저장합니다.

더 작은 물리 패널 예산으로 두 모드 밀도 이산화를 명시적으로 쓰려면 [선형 모서리 밀도 전류](two_ground_linear_corner_conductor.md)를 참고하십시오. 이 문서의 기존 함수는 기본값과 선택을 그대로 유지합니다.
