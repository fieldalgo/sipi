# 비대칭 평면 코팅 unbacked coplanar 쌍

[English](../../../../../packages/sipi/asymmetric_coated_unbacked_coplanar.md) ·
[비코팅 비대칭 쌍](asymmetric_unbacked_coplanar.md) · [동일폭 코팅 쌍](coated_unbacked.md)

`asymmetric_coupled_coated_unbacked_coplanar`는 유한한 기판 위의 유한 코플래너 접지 두 개
사이에 서로 다른 신호를 놓고, 전체 폭 평면 필름으로 덮습니다. 뒷면 접지면이나 가운데
접지는 없습니다. 모든 바깥 경계는 절연이며, 유한한 접지 트레이스만 기준을 정합니다.
이것은 교환 대칭을 가정하지 않는 균일 준정적 2D 단면입니다.

왼쪽·오른쪽 폭, 두께, 선택적 윗면 폭은 서로 독립입니다. 접지 트레이스는 명시적
ground_width, ground_gap, 직사각형 ground_thickness(기본값 0)를 공유하며, 접지 두께는
어느 신호도 따르지 않습니다. positive는 왼쪽, negative는 오른쪽이며, 신호 바닥 전체 폭의
중심을 맞춥니다. gap은 신호 바닥 모서리 사이를, ground_gap은 바깥쪽 신호 바닥 모서리와
접지 사이를 띄웁니다. 기존 사다리꼴·접촉·잘림 검사가 적용됩니다. 모든 길이는
m입니다.

영역 순서는 lower_air, substrate, coating, air입니다. 신호와 접지 바닥은
lower_air_height+substrate_height에 있습니다. coating_height는 거기서 시작해 모든 구리를
포함하며, 모든 금속 두께보다 엄격히 커야 합니다. air_height는 코팅 위에서 시작하므로,
구리 두께보다 작은 양의 공기 높이도 기하적으로 유효합니다. 필름은 독립적인
coating_eps_r와 coating_tan_delta를 가집니다. 이 평평한 전체 폭 필름은 conformal
마스크나 메니스커스가 아닙니다.

아래 공기의 기본값은 기판 높이의 열 배입니다. 자동 위 공기는 필름 위에서 잰 기판 높이의
열 배에 가장 큰 구리 두께를 더한 값입니다. 이것은 v1 규칙의 항이며, 기본
[상자 규칙](design.md) v2는 상자 폭과 두 공기 높이를 두 배로 합니다. 다른 치수를 표집할
때 자동 절단이 바뀌지 않도록 두 공기 높이와 상자 폭을 명시하세요. 접지 폭은 물리 변수이며,
상자와 위·아래 공기는 별도의 절단입니다. 접지를 키우는 것은 외곽 영역 수렴 시험이
아닙니다.

같은 폭, 두께, 사다리꼴(같은 접지 두께 포함)은 기존 coupled_coated_unbacked_coplanar
기하를 정확히 재현합니다. 새 팩토리는 기존 study/design JSON 스키마에 등록되며, 이전
판독기는 새 템플릿 이름을 거부할 수 있습니다. 새 저장 스키마는 도입하지 않습니다.

## 저장 기하·재료 공차

```python
from sipi.study import ImpedanceStudyDocument
from sipi.execution import normalize_saved, execute_saved

parameters = dict(left_width=.3e-3, right_width=.5e-3, gap=.3e-3,
    substrate_height=.5e-3, eps_r=4., tan_delta=.02,
    coating_height=.1e-3, coating_eps_r=3.3, coating_tan_delta=.015,
    left_thickness=35e-6, right_thickness=50e-6,
    ground_gap=.25e-3, ground_width=1.5e-3, ground_thickness=35e-6,
    box_width=12e-3, air_height=6e-3, lower_air_height=6e-3)
study = ImpedanceStudyDocument('asymmetric_coupled_coated_unbacked_coplanar',
    parameters, quantity='z_diff_forward', fixed_pitch_m=.7e-3,
    sampling=dict(kind='uniform', count=2, seed=71, variables=[
        dict(name='left_width', lower=.28e-3, upper=.32e-3),
        dict(name='coating_height', lower=.09e-3, upper=.11e-3)]),
    mesh=dict(edge_size=5e-6, far_size=.25e-3, grade=.2))
assert normalize_saved(study.dumps()) == study.dumps()
output = execute_saved(study.dumps(), max_evaluations=2)
assert output['status'] == 'complete'
assert output['result']['failed'] == 0
for parameters in study.sample_parameters():
    assert abs(parameters['gap']+(parameters['left_width']+parameters['right_width'])/2-.7e-3) < 1e-15
```

공통 전류가 0인 실수 정전 전방 구동에는 z_diff_forward를 쓰세요. 이것은 odd 고유
모드도, 부하 임피던스도 아닙니다. 교환 대칭을 요구하는 z_diff는 거부됩니다. 고정
피치는 gap=pitch-(left_width+right_width)/2를 유도하며, 지정한 바깥쪽 접지 간격을
보존합니다. 잘못된 유계 입력은 메싱 전에 거부하고, 잘못된 정규분포 표본은 재표집이나
잘라 내기 없이 원래 매개변수와 함께 실패로 남습니다.

study/4는 기판과 코팅의 숫자 재료 leaf를 바꿀 수 있습니다. 기존 iid 수율과 완전 복소
선로량 study/2는 명시적 재료·도체 정의로 이 기하를 다시 씁니다. 후자의
differential_forward_impedance_real은 정전 양과 다릅니다. 재사용 가능한 템플릿이 있다고
해서 모든 장 방법이나 도체 근사가 이 바닥이 열린 단면에 적용되는 것은 아닙니다. 기존
기능 검사와 표피 깊이 검사가 그대로 적용됩니다.

## 독립 수락 계약

명시한 비대칭 유한 사례에서 coarse(edge5um, far.25mm, grade.2)에서
fine(2.5um, .125mm, .1)로의 C/Z 변화는 1.5% 미만이어야 합니다. 세밀한 메시에서
상자 12→24mm, 위 공기 6→12mm, 아래 공기 6→12mm는 각각 .5% 미만을 요구합니다.
접지 폭 1.5→3mm는 물리적 민감도로 따로 보고합니다. 반사한 도체 순열과, 같은 윗면
높이에서 진공 필름을 공기로 바꾼 경우는 각각 .5%를 씁니다. 균일 계수 배율, 진공 항등성,
공통 손실, 상반성은 1e-12를 씁니다.

독립적인 scikit-fem 12.0.2(BSD-3-Clause, 시험 전용)의 같은 메시 복소·진공 P1 에너지는
C/C_loss/C0를 정규화 1e-10 이내로 검사합니다. 독립적인 기하나 메시를 만들지는 않습니다.
별도의 얇은 전진공 사례는 미지의 공통 전위를 가진 중성 자유공간 -log(distance) 적분
패널을 쓰며, 영상 평면이나 멀리 놓인 접지 경계가 없습니다. 명시적 신호 구간
[-.55,-.25], [.05,.55]mm와 접지 구간 [-2.3,-.8], [.8,2.3]mm는 팩토리와
독립입니다. 기준 80→160패널 변화는 .3% 미만이어야 합니다. 상자 24mm, 위·아래 공기
12mm에서 FEM (4um,.5mm,.2)→(1um,.25mm,.1) C/Z 오차는 줄어들고 마지막에 2% 미만이어야
하며, 모든 바깥 치수를 두 배로 하면 C/Z 변화가 1% 미만이어야 합니다.

.7mm 고정 피치의 왼쪽 폭 목표는 [.08,.85]mm, 목표 100ohm, 허용오차 1ohm, 최대 30회
평가를 씁니다. 요청한 fine 메시, 자동 절반 세분, 따로 두 배로 한 상자·위 공기·아래 공기
모두 목표 허용오차 안에서 같은 폭을 유지해야 하며, 각 바깥 변화는 .5% 미만이어야
합니다. 재료·완전 복소 재생은 1e-10을 씁니다. 이 사례 검사는 임의 치수, 실측 기판,
방사·3D 전이, 브라우저 실행, Windows 빌드에 대한 인증이 아닙니다.
