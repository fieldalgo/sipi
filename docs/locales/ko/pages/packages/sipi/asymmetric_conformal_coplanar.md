# 법선 두께 코팅을 갖는 비대칭 coplanar 쌍

[English](../../../../../packages/sipi/asymmetric_conformal_coplanar.md)

[뒷면 접지면 없는 구조](asymmetric_conformal_unbacked.md)는 유한 코플래너 접지와 법선 필름을 유지하면서 독립적인 아래 공기를 더합니다.

[측면 접지 없는 쌍](asymmetric_conformal_microstrip.md) · [같은 폭 코팅 코플래너 쌍](conformal_coplanar.md)

`asymmetric_coupled_conformal_coated_grounded_coplanar`는 뒷면 접지면 위에서 유한한
직사각형 코플래너 접지 두 개 사이에 서로 다른 신호를 놓습니다. 법선 두께의 miter 유전체
필름이 기판과 네 도체를 모두 덮습니다. 가운데 접지나 교환 대칭 가정은 없습니다.

길이 단위는 m입니다. positive는 왼쪽, negative는 오른쪽이며, 신호 바닥 전체 폭의
중심을 맞춥니다. gap은 신호 바닥 모서리 사이를 띄우고, ground_gap은 바깥쪽 신호 바닥
모서리와 이웃 접지 사이를 띄웁니다. 신호 폭·두께와 좁아지는 윗면 폭은 서로 독립입니다.
접지는 ground_width와 명시적 ground_thickness를 공유하며, 그 기본값은 0이고 신호에서
추론하지 않습니다. 필름은 기판, 윗면, 곧은 옆면에 수직인 coating_thickness를 쓰며,
서로 만나는 외피는 합쳐집니다. 돌출부, 갇힌 공기 주머니, 암묵적 잘림, 기존 해상도
문턱보다 작은 형상은 거부합니다. 이 지정된 miter 형상은 둥근 모서리, 메니스커스, 실측
증착 모델이 아닙니다.

코팅은 독립적인 유전율과 손실을 가진 이름 있는 국소 유전체 영역 하나입니다. 그 안에서는
금속이 우선합니다. air_height는 코팅된 가장 높은 신호나 접지 위,
substrate_height+max(left_thickness,right_thickness,
ground_thickness)+coating_thickness에서 시작합니다. 해상할 수 있는 양의 공기 높이는
기하 조건일 뿐 수렴의 근거가 아닙니다. 위·옆 경계는 절연이며, 유한 코플래너 접지와
뒷면 접지면이 기준을 정합니다.

같은 신호와 맞춘 접지 두께는 같은 폭 코팅 코플래너 팩토리를 정확히 재현합니다. 기존
cross-section/3과 study/design 스키마가 기하와 새 템플릿 이름을 보존하며, 이전 판독기는
그 이름을 거부할 수 있습니다. 새 스키마는 도입하지 않습니다. 명시적 상자와 공기는
절단을 물리적 표집과 분리합니다. 접지 폭을 바꾸는 것은 물리적 민감도이지 바깥 경계
수렴이 아닙니다.

## 고정 pitch 상관 공차

```python
from sipi.study import ImpedanceStudyDocument
from sipi.execution import normalize_saved, execute_saved

parameters = dict(left_width=.3e-3, right_width=.5e-3, gap=.3e-3,
    ground_gap=.25e-3, ground_width=1.5e-3, ground_thickness=35e-6,
    substrate_height=.5e-3, eps_r=4., tan_delta=.02,
    coating_thickness=20e-6, coating_eps_r=3.3, coating_tan_delta=.015,
    left_thickness=35e-6, right_thickness=50e-6,
    box_width=12e-3, air_height=6e-3)
study = ImpedanceStudyDocument('asymmetric_coupled_conformal_coated_grounded_coplanar',
    parameters, quantity='z_diff_forward', fixed_pitch_m=.7e-3,
    sampling=dict(kind='normal', count=2, seed=71, correlation=[[1., .4], [.4, 1.]],
        variables=[dict(name='left_width', mean=.3e-3, std=10e-6),
                   dict(name='coating_thickness', mean=20e-6, std=2e-6)]),
    mesh=dict(edge_size=5e-6, far_size=.25e-3, grade=.2))
assert normalize_saved(study.dumps()) == study.dumps()
output = execute_saved(study.dumps(), max_evaluations=2)
assert output['status'] == 'complete' and output['result']['failed'] == 0
for row in study.sample_parameters():
    assert abs(row['gap']+(row['left_width']+row['right_width'])/2-.7e-3) < 1e-15
    assert row['ground_gap'] == parameters['ground_gap']
```

고정 피치는 바깥쪽 접지 간격을 보존하면서 gap=pitch-(left_width+right_width)/2를
유도합니다. 잘못된 유계 입력은 장 계산 전에 거부하고, 잘못된 정규분포 행은 잘라 내기나
재표집 없이 원래 매개변수를 유지합니다. 기존 study/4 영역 재료 숫자 leaf, iid 수율,
완전 복소 선로량 연구는 명시적 재료·도체 기능 검사와 함께 이 기하를 재생합니다.

z_diff_forward는 공통 전류가 0인 실수 정전 구동이며, odd 고유 모드나 부하 임피던스가
아닙니다. 교환 대칭을 요구하는 z_diff는 거부합니다. 완전 복소
differential_forward_impedance_real은 별도의 양입니다.

## 독립 수락 계약

독립적인 오프셋 선 옆면 거리와 필름 빼기 전체 금속 면적이 떨어진 miter 외피를
검증합니다. 간격 20/40/60um에서 높이가 다른 신호 외피는 20um 필름에 대해 합쳐짐·분리
위상을 검사합니다. 명시적 접지 두께 0/20/80um은 가장 높은 코팅 표면과 신호로부터의
독립성을 확인합니다. 같은 외곽 높이에서 얇은 금속→평면 필름 극한과 진공 필름→코팅
없음 극한은 세밀한 메시에서 C/C_loss/C0/Z 차이가 .5% 미만이어야 합니다.

문서에 적은 사례에서 coarse(edge5um/far.25mm/grade.2)에서
fine(2.5um/.125mm/.1)로의 C/Z 변화는 1.5% 미만이어야 하고, 따로 한 상자 12→24mm,
공기 6→12mm, 반사한 사다리꼴 도체 순열은 .5% 미만이어야 합니다. 접지 폭 1.5→3mm는
따로 기록합니다. 배율, 진공 항등성, 상반성, 같은 메시의 유전 에너지 단조성은 1e-12를
씁니다.

시험 전용 scikit-fem 12.0.2(BSD-3-Clause)는 같은 메시에서 복소·진공 P1 에너지를
독립적으로 조립하며, 정규화한 C/C_loss/C0 오차<=1e-10입니다. 별도의 얇은 진공 접지
영상 적분은 명시적 신호 구간 [-.55,-.25]/[.05,.55]mm와 접지 구간
[-2.3,-.8]/[.8,2.3]mm를 모두 높이 .5mm에서 씁니다. 전체 행렬은 접지 전위 0에서 신호
블록으로 축약합니다. 기준 80→160패널 변화<.3%. coarse/fine 세분에서 FEM 오차는 줄어들고
마지막에 2% 미만이며, 상자·공기를 두 배로 한 변화는 1% 미만입니다.

.7mm 고정 피치의 왼쪽 폭 목표는 [.08,.85]mm, 100ohm±1ohm, 최대 30회 평가를 씁니다.
fine, 자동 절반 세분, 따로 두 배로 한 상자와 공기 모두 같은 해 폭을 허용오차 안에서
유지해야 하며, 바깥 변화는 .5% 미만이어야 합니다. 재료·완전 복소 재생은 1e-10을
씁니다. 이 유계 사례는 임의 기하나 실측 정확도, 방사·3D 지원, 브라우저 실행, Windows
지원을 확립하지 않습니다.
