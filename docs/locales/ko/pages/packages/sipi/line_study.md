# 유손실 단일 선로 물리량의 공차 계산

[English](../../../../../packages/sipi/line_study.md)

[유손실 선로 iid 수율](line_yield.md)은 미확정 무작위 표본을 보존하면서 신뢰 경계를 더합니다.

[명시적 /2 쌍 연구](differential_line_study.md)는 비대칭 순방향 입력 물리량을 더합니다. 기본 /1과 아래의 스칼라 계약은 바뀌지 않습니다.

[원본 표집](study.md) · [유손실 목표](line_goal_document.md)

`LineQuantityStudyDocument`는 기하/재료 표본마다 추출한 유손실 R/L/G/C 전체를
평가합니다. 물리량은 `impedance_real`(Re(Zc), ohm) 또는 `attenuation`(Re(gamma), Np/m)입니다.
이것들은 스칼라 순방향 진행파 물리량이며, abs(Zc), 유한 선로 삽입 손실, 쌍 모드 목표가
아닙니다.

```python
from sipi.study import ImpedanceStudyDocument
from sipi.line_study import LineQuantityStudyDocument
from sipi.execution import normalize_saved, execute_saved

mesh = dict(edge_size=2.5e-6, far_size=.1e-3, grade=.05)
source = ImpedanceStudyDocument('stripline', dict(width=.5e-3, plane_spacing=1e-3,
    thickness=50e-6, eps_r=4., tan_delta=.02, box_width=4e-3),
    quantity='z0', frequency=1e9, materials={}, mesh=mesh,
    sampling=dict(kind='sweep', count=3,
        variables=[dict(name='width', lower=.3e-3, upper=.8e-3)]))
study = LineQuantityStudyDocument(source, quantity='impedance_real',
    conductor=dict(kind='surface', conductivity=58e6, relative_permeability=1.,
        roughness=dict(kind='hammerstad', rms_m=.5e-6), ground_thickness=35e-6))
assert normalize_saved(study.dumps()) == study.dumps()
report = execute_saved(study.dumps(), max_evaluations=3)
assert report['status'] == 'complete'
assert report['result']['count'] == 3 and report['result']['failed'] == 0
assert report['result']['unit'] == 'ohm'
assert report['result']['summary']['minimum'] > 0
```

저장 필드는 정확히 `schema='sipi.line-quantity-study/1'`, `study`, `conductor`,
`quantity`입니다. 원본 연구는 /3 또는 /4이고, 스칼라 z0 템플릿이며, 고정된 양수 재료 평가
주파수 하나를 가져야 합니다. 그 z0는 원본 계약을 고를 뿐 계산되는 유손실 값이 아닙니다.
원본 연구는 해석하지 않습니다. 기존 sweep/corners/uniform/correlated-normal 표본, seed,
숫자 재료 leaf 바인딩, 고정된 전체 평면 간격은 정의를 바꾸지 않고 재사용합니다. 여러
기하/재료 변수를 함께 쓸 수 있습니다.

도체는 고정된 엄격한 line/6 기록이며, 있는 경우 명시적인 접지 면도 포함합니다. 각 후보는
50-ohm 기준의 길이 0 line/6이며, 이 기준이 Zc나 gamma를 정의하지는 않습니다. 공칭 메시
설정은 재사용하지만 기하는 표본마다 다시 메시를 만듭니다. 이것이 모든 표본의 수렴을
증명하지는 않습니다. 해당 범위에서 물리적 타당성과 메시/외곽 영역 수렴을 확인하세요.

```python
import json
from sipi.dielectric import ConstantDielectric

loss_source = ImpedanceStudyDocument('stripline', dict(width=.5e-3,
    plane_spacing=1e-3, eps_r=1., box_width=4e-3), quantity='z0', frequency=1e9,
    materials={'dielectric': ConstantDielectric(4., .02)}, mesh=mesh,
    material_variables={'loss': dict(region='dielectric', path=['tan_delta'])},
    sampling=dict(kind='sweep', count=3,
        variables=[dict(name='loss', lower=0., upper=.1)]))
loss_study = LineQuantityStudyDocument(loss_source, conductor=dict(kind='perfect'),
                                      quantity='attenuation')
result = loss_study.analyze(max_evaluations=3)
assert result.failed == 0 and result.rows[0].value == 0
assert result.variable_names == ('loss',) and result.unit == 'Np/m'
assert result.summary['minimum'] == 0
json.dumps(result.to_dict(), allow_nan=False)
```

정규화는 원본의 범위 양끝 기하/재료 사전 검사를 유지하며, 메시 없이 공칭 도체 검사를
수행합니다. normal 표집은 범위가 없으므로, 물리적으로 잘못된 표본은 실패 행으로 남습니다.
생성된 표본은 잘라내거나 대체하지 않습니다. 표집 overflow는 장 계산 전에 예외를 냅니다.
유한하지 않은 표본 입력으로는 유효한 재생 보고서를 만들 수 없기 때문입니다.

호출자의 `max_evaluations`(정수 2–10000, 기본값 128)는 장 계산이 시작되기 전에 모든 표본을
감당해야 합니다. 생성된 모든 표본은 실패가 있은 뒤에도 순서대로 시도합니다. 행은 index,
순서 있는 `sample_values`, 얻을 수 있었던 템플릿 매개변수, 실제 표집된 재료 입력, 정규 선로
입력과 함께, 스칼라 값 또는 오류 타입/메시지와 단계를 보존합니다. `variable_names`가 벡터
순서를 정합니다. 파생 입력을 유한 JSON으로 나타낼 수 없으면 그 스냅숏은 null이 되며, 원래
표본과 실패는 남습니다. 단계는 parameters, materials, input, extraction, diagnostic,
complete입니다. Python 행에는 얻을 수 있었던 전체 선로 결과도 남습니다. 공유 출력은 그
객체를 빼지만, 성공한 장은 정확한 선로 입력으로 재생할 수 있습니다.

공유 실행은 실패한 행이 하나라도 있으면 `incomplete`를 쓰고, summary를 null로 둔 채 모든
행을 유지합니다. 성공한 행만으로 부분 통계를 계산하지 않습니다. 모두 성공하면 summary에
최소, 최대, 평균, 표본 표준편차(ddof=1), 선형 보간한 p05/p95가 들어갑니다. 음이 아닌 값을
비례 조정해 불필요한 중간 overflow를 피합니다. 감쇠 0도 유효합니다. 이것들은 명시한 표본에
대한 기술 통계이며, 생산 수율, 신뢰구간, 분포 보정, 최악 경우 증명을 추론하지 않습니다.
입력/표본 예산은 메모리, 경과 시간, 메시 복잡도를 제한하지 않습니다.

시험은 직접 선로 입력/RLGC/값을 1e-10 이내로, 균질 PEC 감쇠 표본을 그 닫힌 형식과 1e-10
이내로, 같은 추출 RLGC를 사용한 scikit-rf Zc/gamma를 1e-10 이내로 비교합니다. 독립적인
안정 통계와 수동 백분위 보간은 0, 극단적인 유한 값, subnormal 입력을 포함해 1e-12 이내로
일치합니다. 시험은 correlated-normal 실패, 이후 시도, 기하/재료 결합 표본, 고정 높이, 접지
면 법칙을 유지합니다. 원본 생성을 공유하도록 바꾼 뒤의 저장 목표 재생도 확인합니다.
이것들은 엔진 계약이며, 실측 제조, 앱, Windows 수락이 아닙니다.

```sh
python -m pytest -q tests/sipi/test_line_study.py tests/sipi/test_line_goal_document.py tests/sipi/test_execution.py tests/sipi/test_material_variables.py
```

[고정 다층 금속 연구](layered_study.md)는 명시적 study/4와 yield/3을 사용합니다.
