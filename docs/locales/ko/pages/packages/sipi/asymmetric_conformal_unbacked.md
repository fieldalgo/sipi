# 법선 두께 코팅을 갖는 비대칭 unbacked 쌍

[English](../../../../../packages/sipi/asymmetric_conformal_unbacked.md) ·
[하부 접지면 있는 구조](asymmetric_conformal_coplanar.md) · [평면 unbacked 코팅](asymmetric_coated_unbacked_coplanar.md)

`asymmetric_coupled_conformal_coated_unbacked_coplanar`는 유한한 기판 위의 유한 직사각형
접지 사이에 서로 다른 두 신호를 놓고, 아래에는 공기를, 위에는 법선 두께의 miter 필름을
둡니다. 뒷면 접지면이나 가운데 접지는 없습니다. 모든 바깥 경계는 절연이며, 유한한
접지만 기준을 정합니다. 이것은 교환 대칭이 없는 균일 준정적 2D 단면입니다.

길이 단위는 m입니다. positive는 왼쪽, negative는 오른쪽이며, 신호 바닥 전체 폭의
중심을 맞춥니다. gap은 신호 바닥 모서리 사이를 띄우고, ground_gap은 바깥쪽 신호 바닥
모서리와 접지 사이를 띄웁니다. 왼쪽·오른쪽 폭, 두께, 좁아지는 윗면 폭은 서로
독립입니다. 접지는 ground_width와 명시적인 직사각형 ground_thickness(기본값 0)를
공유하며, 어느 신호 두께와도 독립입니다.

같은 coating_thickness가 기판, 트레이스 윗면, 직선 옆면에 수직으로 적용되며 모서리는
miter로 만납니다. 서로 만나는 외피는 이름 있는 코팅 영역 하나를 이룹니다. 돌출부,
잘린 필름, 갇힌 공기 주머니, 해상할 수 없는 형상은 거부합니다. 이것은 메니스커스, 둥근
모서리, 실측 증착 형상이 아닙니다. 필름은 독립적인 coating_eps_r/coating_tan_delta를
가지며, 금속이 우선합니다.

층은 lower_air/substrate/air입니다. 도체 바닥과 국소 필름은 lower_air_height(기본값은
기판 높이의 열 배)만큼 함께 평행 이동합니다. 이것은 v1 규칙의 항이며, 기본
[상자 규칙](design.md) v2는 상자 폭과 두 공기 높이를 두 배로 합니다. 위 공기는 코팅된
가장 높은 신호나 접지 위에서 시작합니다. 제조 치수를 표집할 때는 상자와 두 공기 높이를
명시하세요. 각 절단은 따로 수렴을 확인해야 하며, 접지 폭은 물리적 치수입니다. 같은
신호와 맞춘 접지 두께는 같은 폭 conformal unbacked 팩토리를 정확히 재현합니다. 기존
cross-section/3과 study/design 스키마가 기하와 이름을 보존하며, 이전 판독기는 새 이름을
거부할 수 있습니다.

## 상관 공차 저장

```python
from sipi.study import ImpedanceStudyDocument
from sipi.execution import normalize_saved, execute_saved

parameters = dict(left_width=.3e-3, right_width=.5e-3, gap=.3e-3,
    ground_gap=.25e-3, ground_width=1.5e-3, ground_thickness=35e-6,
    substrate_height=.5e-3, eps_r=4., tan_delta=.02,
    coating_thickness=20e-6, coating_eps_r=3.3, coating_tan_delta=.015,
    left_thickness=35e-6, right_thickness=50e-6,
    box_width=12e-3, air_height=6e-3, lower_air_height=6e-3)
study = ImpedanceStudyDocument('asymmetric_coupled_conformal_coated_unbacked_coplanar',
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

고정 피치는 gap=pitch-(left_width+right_width)/2를 유도하며, 바깥쪽 접지 간격을
보존합니다. 잘못된 유계 입력은 메싱 전에 거부하고, 잘못된 정규분포 행은 원래
매개변수를 유지한 채 잘라 내기나 재표집 없이 실패합니다. 기존 영역 재료 study/4,
iid 수율, 완전 복소 선로량 재생은 명시적 재료·도체 기능 검사를 유지합니다. 새 기하가
모든 도체 근사를 바닥이 열린 영역에 자동으로 허용하지는 않습니다.

z_diff_forward는 공통 전류가 0인 실수 정전 구동이며, odd 고유 모드나 부하 임피던스가
아닙니다. 대칭을 요구하는 z_diff는 거부합니다. 완전 복소
differential_forward_impedance_real은 별도의 양입니다.

## 독립 수락 계약

정확한 아래 공기 이동은 모든 금속과 국소 필름 형상을 보존합니다. 별도의 법선 거리·
면적, 서로 다른 높이의 합집합 위상, 명시적 접지 두께, 같은 입력, JSON 검사가 기하를
검증합니다. 같은 외곽 높이에서 얇은 금속→평면 필름 극한과 진공 필름→코팅 없음 극한은
세밀한 메시에서 C/Z와 정전용량·손실 차이가 .5% 미만이어야 합니다.

명시한 사례에서 coarse(edge5um/far.25mm/grade.2)에서 fine(2.5um/.125mm/.1)로의 C/Z
변화는 1.5% 미만이어야 합니다. 따로 두 배로 늘린 상자 12→24mm, 위 공기 6→12mm, 아래
공기 6→12mm의 변화와 반사한 도체 순열은 .5% 미만이어야 합니다. 접지 폭 1.5→3mm는 물리적
민감도입니다. 배율, 진공 항등성, 상반성, 같은 메시에서 필름 유전 에너지의 단조성은
1e-12를 씁니다.

시험 전용 scikit-fem 12.0.2(BSD-3-Clause)는 같은 메시에서 복소·진공 P1 에너지를 독립적으로
조립합니다. 정규화한 C/C_loss/C0 오차<=1e-10. 별도의 얇은 진공 중성 자유공간
-log(distance) 적분은 미지의 공통 전위와 전체 전하 0을 쓰며, 영상 평면이나 멀리 놓인
접지 벽이 없습니다. 명시적 신호 구간 [-.55,-.25]/[.05,.55]mm와 접지 구간
[-2.3,-.8]/[.8,2.3]mm는 팩토리와 독립입니다. 기준 80→160패널 변화<.3%. 상자 24mm,
위·아래 공기 12mm에서 FEM(4um/.5mm/.2)→(1um/.25mm/.1) 오차는 줄어야 하고 마지막에
2% 미만이어야 합니다. 모든 바깥 치수를 두 배로 하면 C/Z 변화가 1% 미만입니다.

.7mm 고정 피치의 왼쪽 폭 목표는 [.08,.85]mm, 100ohm±1ohm, 최대 30회 평가를 씁니다.
fine, 자동 절반 세분, 상자·위 공기·아래 공기를 각각 두 배로 한 경우 모두 같은 해 폭을
허용오차 안에서 유지해야 하며, 바깥 상대 변화는 .5% 미만이어야 합니다. 재료·완전 복소
재생은 1e-10을 씁니다. 이 검사는 임의 기하나 실측 정확도, 방사·3D 지원, 브라우저 실행,
Windows 지원을 확립하지 않습니다.
