# 공통 전류 순방향 임피던스 목표 저장

[English](../../../../../packages/sipi/common_forward_goal_document.md)

[명시적 연구 /3](common_forward_line_study.md)는 공통 전류 물리량의 기술적 표집을 더합니다.

명시적 `sipi.line-quantity-design/3`는 `common_forward_impedance_real`을 추가합니다.
기존의 두 스칼라 물리량과 차동 순방향 물리량도 그대로 유지합니다. 생성자의 기본값은
여전히 `/1`이며, 버전 1과 2는 계속 공통 전류 목표를 거부합니다. 기존 스칼라 요청과 차동
요청은 이전 결과를 그대로 유지합니다. 저장 연구 버전 1과 2도 새 물리량을 거부합니다.

목표는 ohm 단위의 Re(Zcc)이며, Vc=(V1+V2)/2, Ic=I1+I2이고 입력 조건은
Id=(I1-I2)/2=0입니다. 유손실 비대칭 결합 전체가 그대로 남습니다. 차동 전압이 0이 될
필요는 없으며, 하류에서 Id가 0으로 유지될 필요도 없습니다. 이것은 지정한 순방향 입력
조건이며, 분리된 모드, abs(Zcc), 유한 단자 임피던스가 아닙니다.
[API와 수렴 한계](common_forward_line_goal.md)를 보세요.

```python
from sipi.study import ImpedanceStudyDocument
from sipi.line_goal_document import LineQuantityDesignDocument
from sipi.execution import normalize_saved, execute_saved

def metal(sigma, rms):
    return dict(conductivity=sigma, relative_permeability=1.,
                roughness=dict(kind='hammerstad', rms_m=rms))
source = ImpedanceStudyDocument('asymmetric_coupled_microstrip',
    dict(left_width=.6e-3, right_width=.5e-3, gap=.4e-3, substrate_height=.5e-3,
        eps_r=4., tan_delta=.02, left_thickness=35e-6, right_thickness=50e-6,
        air_height=10e-3, box_width=24e-3), quantity='z_diff_forward',
    frequency=1e9, materials={}, fixed_pitch_m=.95e-3,
    mesh=dict(edge_size=2.5e-6, far_size=.25e-3, grade=.075),
    sampling=dict(kind='sweep', count=2,
        variables=[dict(name='left_width', lower=.2e-3, upper=1e-3)]))
goal = LineQuantityDesignDocument(source, schema='sipi.line-quantity-design/3',
    conductor=dict(kind='surface-boundaries',
        conductors={'positive': metal(58e6, .5e-6), 'negative': metal(35e6, 1e-6)},
        reference=metal(58e6, 0.), ground_thickness=35e-6),
    quantity='common_forward_impedance_real', target=40.,
    tolerance=.125, max_evaluations=24)
assert normalize_saved(goal.dumps()) == goal.dumps()
report = execute_saved(goal.dumps(), max_evaluations=24)
assert report['status'] == 'complete'
assert max(abs(report['result']['residual']), abs(report['result']['refined_residual'])) <= .125
assert report['result']['input']['schema'] == 'sipi.transmission-line/6'
assert report['result']['quantity'] == 'common_forward_impedance_real'
```

최상위 키는 정확히 일곱 개로, schema, study, conductor, quantity, target, tolerance,
max_evaluations입니다. 중첩된 study/3 또는 /4는 기존의 `z_diff_forward` 쌍 입력 계약을
지정해야 합니다. 이 표시는 기하/재료 입력만 제공하며, 중첩된 준정적 연구는 결코 해석하지
않습니다. 바깥의 `quantity`가 공통 전류 목적 함수를 선택합니다. 모드 `z_diff` 원본은
거부합니다. 고정된 양수 주파수 하나, count 2 sweep, 양수이고 증가하는 범위를 가진 변수
하나, 순서가 있는 정확히 두 개의 신호가 필요합니다.

고정 피치와 전체 적층 높이, 재료 숫자 leaf 바인딩, 엄격한 고정 line/6 도체 법칙, 양끝
기하/재료 사전 검사, 공칭 도체 검사는 기존 계약을 그대로 따릅니다. 파싱할 때는 메시를
만들지 않습니다. 이후의 factory, 장, 진단 실패는 실제 시도, 완료된 이력, 단계, 얻을 수
있었던 입력을 보존합니다. 공유 실행은 계산 전에 예산을 검사하며, 실패한 탐색은 부분적으로
수락된 설계를 반환하지 않습니다.

```python
import json
from sipi.line_model import TransmissionLineDocument
selected = TransmissionLineDocument.from_dict(report['result']['input'])
assert selected.to_dict()['length_m'] == 0.
assert report['result']['scope'] == 'bounded-single-parameter-common-forward-line-goal'
assert report['result']['history'][-1]['stage'] == 'refinement'
assert report['result']['evaluations'] <= 24
assert report['result']['unit'] == 'ohm'
assert goal.to_dict()['study']['quantity'] == 'z_diff_forward'
json.dumps(report, allow_nan=False)
```

성공한 보고서는 요청 입력과 세분 입력인 길이 0의 line/6 입력을 50-ohm 네트워크 기준으로
보존하며, 이 기준은 Zcc를 정의하지 않습니다. edge/far/grade를 반으로 줄이는 동안 선택된
물리 입력은 동결됩니다. 두 목표 잔차 모두 같은 허용오차를 통과해야 합니다. 외곽 영역
수렴은 호출자가 따로 하는 검사입니다. 정규화와 범위가 정해진 탐색의 성공은 전역 해의
존재, 유일성, 제조 수율을 입증하지 않습니다.

비대칭 40-ohm 사례는 직접 API와 비교하며, 이력/입력이 정확히 같고 전체 RLGC/Zc가 상대
1e-10 이내로 일치하며 두 잔차가 모두 <=0.125 ohm임을 확인합니다. 별도의 균형 2N
telegrapher 고유공간은 제품 코드의 Schur 근과 독립적으로 선택된 Zc/Zcc를 1e-10 이내로
확인합니다. 균질한 PEC 쌍에서는 독립적인 SPD 기하평균이 계산된 진공 Zc를 주며, 해석적
재료 비례 관계는 Zvac/sqrt(eps_r*(1-j*tan_delta))입니다. eps_r=3.7,tan_delta=.02 목표는
상대 비례 일치 1e-10, 유전율 오차 <=1.5%, 두 잔차 모두 <=.05ohm을 요구합니다. 이것은
계산된 기하를 사용한 재료 항등식이며, 측정된 기하 정확도가 아닙니다. 앞의 API에서 검증된
메시/외곽 범위는 바뀌지 않습니다.

설계 /3을 추가할 때 호환성 검사는 소스 패키지와 설치 패키지에서 기존의 정규 입력
93개를 다루었습니다. 엄격한 입력, 고정 높이와 기울어진 재료의 보존, 이전 스칼라 결과와
차동 결과, 공유 예산, 실패 보고도 검사합니다. 현재 형식은
[JSON 스키마 목록](json_schemas.md)을 보세요.
