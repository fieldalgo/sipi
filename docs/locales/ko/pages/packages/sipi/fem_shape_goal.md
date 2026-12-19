# 검증된 FEM 전류의 유계 목표 역산

[English](../../../../../packages/sipi/fem_shape_goal.md)

`seek_fem_shape_line_quantity`는 명시적인 `FEMShapeTransmissionLineDocument`를
돌려주는 호출 가능 객체를 받습니다. 양의 경계를 가진 매개변수 하나를 탐색해 Re Zc
(`impedance_real`), Re gamma(`attenuation`), Ic=0에서의 Re Zdd
(`differential_forward_impedance_real`) 또는 Id=0에서의 Re Zcc
(`common_forward_impedance_real`)를 맞춥니다. 단일 목표는 신호 하나가, 쌍 목표는 순서
있는 신호 둘이 필요합니다. 쌍 구동은 비대칭 결합을 유지하며, 독립 전파 모드라고
주장하지 않습니다.

```python
from sipi import CrossSectionDocument, FEMShapeTransmissionLineDocument
from sipi import stripline, seek_fem_shape_line_quantity

metal = dict(conductivity=58e6, relative_permeability=1.,
             roughness=dict(kind='smooth'))
def line(width):
    section = stripline(width=width, plane_spacing=.002, eps_r=4.,
                        thickness=.00005, box_width=.008)
    return FEMShapeTransmissionLineDocument(
        CrossSectionDocument(section, mesh=dict(edge_size=5e-6,
                             far_size=.0002, grade=.1)),
        [2e9], materials={}, conductors={'signal': metal}, reference=metal,
        ground_thickness=35e-6, length=0.)

assert line(.0004).to_dict()['length_m'] == 0.
```

<!-- example: slow, 몇 분 걸리는 필드 풀이; 매일 전체 검증에서 실행 -->
```python
from sipi import FEMShapeLineQuantityDesign, FEMShapeLineQuantityGoalError

try:
    design = seek_fem_shape_line_quantity(line, [.00039, .00041], 70.35,
        quantity='impedance_real', tolerance=.2, max_evaluations=12)
except FEMShapeLineQuantityGoalError as error:  # keeps every completed attempt
    print(error.stage)
    raise
assert isinstance(design, FEMShapeLineQuantityDesign)
print(design.parameter, design.value, design.refined_value)
```

생성기는 양의 주파수 하나, 순서 있는 신호 이름, 길이 0을 유지해야 합니다. 기하나 재료
매개변수는 바뀌어도 됩니다. 이 호출 가능 인터페이스는 생성기를 직렬화하지 않으며 제조
분포를 추론하지도 않습니다. 두 끝점 모두 계산에 성공해야 합니다. 허용오차 안에 드는
끝점은 선택될 수 있고, 그렇지 않으면 두 잔차의 부호가 목표를 사이에 두어야 합니다.
이분 탐색은 연속성, 단조성, 유일성, 전역 최적성의 증명이 아닙니다.

동결한 선택 입력을 위해 완전한 시도 하나를 예약합니다. 그 메시 옵션을 확정하고
`edge_size`, `far_size`, `grade`를 절반으로 줄이며, `min_angle`과 모든 물리 입력은
유지합니다. 세분할 때 생성기를 다시 부르지 않습니다. 두 결과 모두 같은 절대 목표
허용오차를 만족해야 합니다. 이 명시적 FEM API는 추가로
`abs(refined_value-value)/refined_value <= 0.005`를 요구합니다. 두 감쇠 값이 모두
0이면 변화 0으로 보고, 0이 아닌 값에서 0으로 바뀌면 거부합니다. 이 추가 검사는 원래
`seek_line_quantity` API를 바꾸지 않습니다. 외곽 영역이나 물리 정확도의 한계도
아닙니다.

예산은 실패한 시도를 포함해 모든 생성, 검증, 추출, 진단 시도를 셉니다. 내부
정전용량·속도 풀이는 따로 세지 않으므로, 예산은 시간이나 메모리 한도가 아닙니다.
재시도, 잘라 내기, 미분 기준 완화, 다른 전류 방법으로의 대체는 없습니다.
KeyboardInterrupt/SystemExit는 전파됩니다.

`FEMShapeLineQuantityDesign`은 선택·세분 선로 결과, 입력 스냅샷, 성공한 모든 탐색
평가, 완전한 전류 기록 두 개를 보존합니다. `FEMShapeLineQuantityGoalError`는 시도
수, 성공 이력, 실패한 매개변수·입력, 단계, 원래 예외 연쇄를 보존합니다. 형식이 있는
선로 오류는 완료되었거나 부분적인 장 관측을 `cause_details`에 남깁니다. 진단이나 세분
수락 오류는 완료된 전류를 `current_solver`에 남깁니다. 계산한 적 없는 장을 지어내지
않습니다. 오류 사전은 JSON과 호환되며, 저장 선로의 명시적 실패 관측 표시를 씁니다.

검증에는 실제 단일·차동 폭 목표, 독립적인 행렬·스칼라 제곱근 특성량 계산, 동결 입력
세분, 예산, 실패 보존, 원래 목표 회귀가 포함됩니다. 별도의 실제 장 검사는 2 GHz에서
유전체 손실 목표 1.0 Np/m(절대 허용오차 0.01 Np/m, tan_delta 0.01..0.03)와 공통
구동 목표 45.8 ohm(절대 허용오차 0.1 ohm, 폭 0.39..0.41 mm)도 풉니다. 각각 동결
입력 세분을 포함한 실제 시도 네 번과 독립 특성량 제곱근을 씁니다. tan_delta 0.02에서
감쇠는 0.991319/0.991450 Np/m이고, 폭 0.4 mm에서 공통 임피던스는
45.789133/45.821079 ohm입니다. 그 밖의 전달 전용 검사는 여전히 관측한 장을 명시적으로
다시 쓰며, 추가적인 물리 역산 실험이 아닙니다. 현재 구현은 외곽 영역의 충분성, 연속
대역 동작, 경험적 정확도를 인증하지 않습니다. 기존 기준과 저장 문서는 바뀌지
않습니다. 전체 플랫폼 회귀와 저장형 생성기 래퍼는 별도 작업입니다.
