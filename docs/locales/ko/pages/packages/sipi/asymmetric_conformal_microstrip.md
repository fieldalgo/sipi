# 법선 두께 코팅을 갖는 비대칭 쌍

[English](../../../../../packages/sipi/asymmetric_conformal_microstrip.md)

[유한 코플래너 접지](asymmetric_conformal_coplanar.md)는 같은 법선 두께 필름 아래에 명시적 측면 접지를 더합니다.

[평면 코팅](asymmetric_coated_microstrip.md) · [같은 폭 conformal 쌍](conformal_coating.md)

`asymmetric_coupled_conformal_coated_microstrip`는 뒷면 접지면 위 기판에 서로 다른
두 신호를 놓습니다. 지정한 법선 두께의 필름이 기판, 도체 윗면, 곧은 경사 옆면을 덮고,
모서리는 miter로 만납니다. 측면 접지 트레이스는 없습니다. 이것은 균일 준정적 2D
단면이며, 교환 대칭, 둥근 모서리, 메니스커스, 실제 증착 형상의 예측은 없습니다.

모든 길이는 m입니다. positive는 왼쪽, negative는 오른쪽이며, 두 신호 바닥을 합친
폭의 중심을 맞춥니다. gap은 바닥 모서리 사이를 띄웁니다. 왼쪽·오른쪽 폭, 금속 두께,
선택적 윗면 폭은 서로 독립입니다. 직사각형이나 윗면이 좁아지는 금속만 지원하며,
돌출부는 거부합니다. coating_thickness는 각 표면에 수직인 두께이며, 평면 필름의 전체
높이와는 다릅니다. 서로 만나는 외피는 코팅 영역 하나로 합쳐지고, 잘림과 갇힌 공기
주머니는 거부합니다. 기존 상자 상대 해상도 문턱보다 작은 유한한 양의 형상도, 맞춰
붙이거나 간격을 지우지 않고 거부합니다.

기판과 공기는 층으로 남고, 코팅은 coating_eps_r와 coating_tan_delta를 가진 국소 유전체
영역 하나입니다. 그 안에서는 구리가 우선합니다. 위 공기는 코팅된 가장 높은 트레이스
위, substrate_height+max(left_thickness,right_thickness)+coating_thickness에서
시작합니다. 해상할 수 있는 양의 위 공기는 기하적으로 유효하지만, 그 수치 절단은 여전히
확인해야 합니다. 위와 옆 경계는 절연입니다. 제조 치수를 표집할 때는 상자와 공기를
명시하세요.

신호 치수가 같으면 coupled_conformal_coated_microstrip 기하를 정확히 재현합니다. 기하는
기존 cross-section/3을 쓰며, study/design 스키마는 새 저장 스키마 없이 새 이름을
등록합니다. 이전 판독기는 이 이름을 거부할 수 있습니다.

## 상관 공차 저장·실행

```python
from sipi.study import ImpedanceStudyDocument
from sipi.execution import normalize_saved, execute_saved

parameters = dict(left_width=.3e-3, right_width=.5e-3, gap=.3e-3,
    substrate_height=.5e-3, eps_r=4., tan_delta=.02,
    coating_thickness=20e-6, coating_eps_r=3.3, coating_tan_delta=.015,
    left_thickness=35e-6, right_thickness=50e-6,
    box_width=12e-3, air_height=6e-3)
study = ImpedanceStudyDocument('asymmetric_coupled_conformal_coated_microstrip',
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
```

고정 피치는 gap=pitch-(left_width+right_width)/2를 유도합니다. 잘못된 유계 입력은 장
계산 전에 거부하고, 잘못된 정규분포 행은 원래 매개변수를 유지한 채 잘라 내기나 재표집
없이 실패합니다. study/4 재료 숫자 leaf는 이름 있는 코팅 영역을 대상으로 할 수
있습니다. 기존 iid 수율과 완전 복소 선로량 연구는 기존 기능 검사와 함께 명시적
재료·도체를 재생합니다.

z_diff_forward는 공통 전류가 0인 실수 정전 구동이며, odd 고유 모드나 부하 임피던스가
아닙니다. 교환 대칭을 요구하는 z_diff는 거부합니다. 완전 복소
differential_forward_impedance_real은 별도의 양입니다.

## 독립 수락 계약

독립적인 오프셋 선 교점으로 옆면의 법선 거리를 검사하고, 떨어진 외피에서는
필름 빼기 금속 면적 = box_width*d + sum(2*delta_i*t_i)를 검사합니다. 여기서
s_i=(width_i-top_width_i)/(2*t_i), delta_i=d/(sqrt(1+s_i*s_i)+s_i)입니다. 간격
20/40/60um에서 높이가 다른 직사각형 외피는 d20um에 대해 합쳐짐·분리 위상을 검사합니다.
얇은 도체는 같은 재료의 평면 필름으로, 진공 필름은 같은 외곽 높이의 코팅 없는 기하로
줄어들며, 각각 세밀한 메시에서 .5% 이내입니다.

문서에 적은 폭 .3/.5mm, gap .3mm, 기판 .5mm, 금속 35/50um, 필름 20um 사례는
coarse(edge5um/far.25mm/grade.2)→fine(2.5um/.125mm/.1)을 쓰며, C/Z 변화는 1.5%
미만입니다. 따로 늘린 상자 12→24mm와 위 공기 6→12mm의 변화, 반사한 사다리꼴 신호
순열은 .5% 미만이어야 합니다. 배율, 진공, 상반성, 같은 메시의 유전 에너지 단조성은
1e-12를 씁니다.

시험 전용 scikit-fem 12.0.2(BSD-3-Clause)는 같은 메시에서 복소·진공 P1 에너지를
독립적으로 조립합니다. 정규화한 C/C_loss/C0 오차<=1e-10. 별도의 얇은 진공 영상 평면
적분은 높이 .5mm에서 명시적 구간 [-.55,-.25]/[.05,.55]mm를 씁니다. 기준 80→160패널
변화<.3%. coarse/fine FEM 오차는 줄어들고 마지막에 2% 미만이며, 상자·공기를 두 배로 한
변화는 1% 미만입니다.

.7mm 고정 피치의 왼쪽 폭 목표는 [.08,.85]mm, 100ohm±1ohm, 최대 30회 평가를 씁니다.
fine, 자동 절반 세분, 따로 두 배로 한 상자와 공기 모두 같은 해 폭을 허용오차 안에서
유지해야 하며, 바깥 상대 변화도 .5% 미만이어야 합니다. 재료·완전 복소 재생은 1e-10을
씁니다. 이 검사는 유계 사례를 검증할 뿐, 임의 기하, 실측 정확도, 방사·3D 전이,
브라우저 실행, Windows 빌드를 검증하지 않습니다.
