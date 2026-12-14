# 두 변수로 쌍 임피던스 목표 맞추기

[English](../../../../../packages/sipi/pair_design.md)

`seek_pair_impedances`는 `CrossSection`을 반환하는 호출 가능한 `factory(p0, p1)`의 범위가
정해진 양수 매개변수 두 개를 조정합니다. 순서가 있는 목표와 절대 허용오차는
`(z_diff, z_common)`이며 단위는 ohm입니다. 이는 기존의 대칭 두 신호 even/odd 정의에
따른 `2*Z_odd`와 `Z_even/2`입니다. 순서가 있는 신호 이름은 고정되어야 합니다. 비대칭
여기, 부하가 걸린 임피던스, 복소 유손실 특성 임피던스는 이 API의 범위 밖입니다.

매개변수의 단위는 factory의 단위를 따릅니다. 기본 시작점은 범위의 중점이며,
`initial=(p0,p1)`로 닫힌 범위 안의 다른 점을 고를 수 있습니다. 예제는 독립적인 얇은 도체
기준해 근처에서 시작하지만, 그래도 세분 메시를 검사합니다. 독립 수락 시험에서 쓰는
폭/간격 탐색을 실행해 보려면 `initial=(.35e-3,.45e-3)`를 사용하세요.

```python
from sipi import coupled_grounded_coplanar, seek_pair_impedances

def section(width, gap):
    return coupled_grounded_coplanar(width=width, gap=gap,
        ground_gap=.2e-3, ground_width=1e-3, substrate_height=.5e-3,
        eps_r=1., thickness=0., box_width=12e-3, air_height=6e-3)

result = seek_pair_impedances(section,
    bounds=((.3e-3, .7e-3), (.1e-3, .5e-3)),
    targets=(172.45677879183611, 65.9597000672247),
    tolerances=(1.5, .5), max_evaluations=64,
    mesh=dict(edge_size=2e-6, far_size=.125e-3, grade=.15))
assert all(abs(r) <= t for r, t in zip(result.residuals, result.tolerances))
assert all(abs(r) <= t for r, t in zip(result.refined_residuals, result.tolerances))
saved_geometry = result.document.dumps()
report = result.to_dict()
assert report['quantities'] == ['z_diff', 'z_common']
```

요청한 결과와 세분 결과 모두 **두** 허용오차를 모두 만족해야 합니다. 세분은 동결된 선택
기하를 사용하고, 확정된 `edge_size`, `far_size`, `grade`를 반으로 줄이며, `min_angle`과
모든 물리 입력은 유지합니다. factory를 다시 호출하지 않습니다. 외곽 상자/공기 영역을
넓히는 검사와 물리적 타당성 확인은 별도로 남습니다. 허용오차를 좁게 잡는다고 실측
정확도가 입증되지는 않습니다.

## 탐색과 평가 비용

범위가 정해진 국소 탐색은 기존 SciPy `least_squares`를 사용하며, 매개변수를 [0,1]로
정규화하고 잔차를 각 허용오차로 나눕니다. 중앙 또는 한쪽 수치 Jacobian 탐침은 각 매개변수
구간의 1%에 걸칩니다. 종료 조건은 `xtol=ftol=1e-4`, `gtol=1e-3`이며, 최적화기의 성공
표시만으로는 충분하지 않습니다. 어느 한 목표라도 놓친 정지점은 실패입니다. 실현 가능성,
연속성, 유일성, 전역 최적값은 보장하지 않습니다. 계수가 부족한 문제도 두 목표를 만족하면
성공할 수 있지만, 이때 매개변수가 유일하게 정해지지는 않습니다. 기하 오류는 잘라내거나
다시 추출하지 않고 그대로 보존합니다.

`max_evaluations`는 2에서 10000까지의 정수이며 기본값은 64입니다. 캐시되지 않은
factory/추출 시도는 Jacobian 탐침과 실패한 시도를 포함해 모두 셉니다. 같은 물리 매개변수
쌍이 반복되면 캐시된 목적 함수 결과를 사용합니다. 새 매개변수를 평가하는 동안 메시를
재사용하더라도 시도 하나를 소모합니다. 마지막 시도 하나는
세분용으로 예약합니다. 초기점이 두 허용오차를 모두 만족하면 탐색을 건너뛰지만, 이 두
번째 시도는 여전히 필요합니다. 그래서 시도 수는 SciPy의 `nfev`와 다릅니다. 시도 하나가
여러 번의 장 계산을 할 수 있으므로, 이 예산은 시간, 메모리, 내부 선형 풀이 수를 제한하지
않습니다. 프로세스 취소는 호출자가 책임집니다.

제어값 오류는 factory 호출 전에 `ValueError`/`TypeError`를 냅니다. 이후의 실패는
`PairImpedanceGoalError`를 내며, 완료된 `history`, `attempts`, `stage`,
`failed_parameters`, 얻을 수 있었던 `input_json`, `cause_type`과 원래 예외 원인을
보존합니다. 실패한 시도는 완료된 이력 행을 남기지 않습니다.
고정 재료의 경우, 실패한 실행 도중 호출자가 원래 매핑을 바꾸더라도 오류는
`material_evaluation_json`도 보존합니다.
`PairImpedanceDesign`과 그 행은 동결되어 있으며, 문서 접근자는 새 스냅숏을 반환합니다.
`to_dict()`에는 두 메시 입력, 잔차, 이력이 들어 있습니다. 호출 가능한 객체 자체는
직렬화하지 않으며, 이 API는 저장 입력 스키마를 추가하지 않습니다.

## 고정 재료

`frequency`(Hz)와 `materials`를 함께 주면 고정된 스칼라 또는 주축 유전체 모델을 재사용할
수 있습니다. 임피던스는 `Re(C_complex)`와 진공 L을 사용하며, 도체 R과 복소 유손실 전파는
포함하지 않습니다. 횡방향으로 기울어진 이방성은 기존 대칭 쌍 재료 계약에 따라
거부됩니다. 재실행하려면 `material_evaluation_json`이 기하와 함께 있어야 하며, 이 값은
탐색과 세분 사이에서 바뀌지 않습니다. 또는 고정 `frequency`와 함께
`material_factory(p0,p1)`를 주고 `materials`를 생략할 수도 있습니다.
완료된 각 행은 자신의 재료 스냅숏을 보존하며, 세분은 선택된 기하와 매핑을 재사용하고
어느 factory도 다시 호출하지 않습니다. 계약, 실패 문맥, 독립 수락은
[기하·재료 목표](pair_material_design.md)를 보세요. 저장된 `pair-impedance-design/1`
문서는 계속 고정 재료 매핑만 받습니다.

## 독립 수락

위의 얇은 전체 진공 사례에는 명시적인 유한 신호/접지 구간 네 개와 .5 mm 위치의 뒷면
평면을 가진 독립적인 image-Green 패널 기준해가 있습니다. 폭 .5 mm, 간격 .3 mm에서
160-panel 평가가 목표 172.45677879183611 ohm과 65.9597000672247 ohm을 줍니다. 초기값
(.35,.45) mm에서 출발해, 요청 메시 `(2um,.125mm,.15)`와 그 절반 세분 모두가 1.5/.5 ohm을
만족해야 합니다. 같은 선택 기하는 box24/air12 mm에서, 그리고 독립 160-panel 계산에
대해서도 이 허용오차를 만족해야 하며, 복원한 두 치수는 모두 기준 치수의 2% 이내여야
합니다. 기존 패널 시험 모음은 그 세분과 독립적인 정전기 불변식을 확인합니다.

별도의 대조 시험은 매개변수 단위 변경 아래의 결합 affine 목적 함수, 끝점/초기점 해,
실현 불가능한 목적 함수와 계수가 부족한 목적 함수, 실제 탐침 예산, 실패한 factory/장
계산, 신호 식별, 동결된 세분, 세분 실패를 검사합니다. 균일 유전체 비례 변환 시험은 두
모드 임피던스를 진공 값을 sqrt(Re(eps_r))로 나눈 값과 1e-10으로 비교합니다. 이것들은
명시된 사례의 수락 관문이며, 일반적인 오차 추정, 실측 기판 검증, 브라우저 동등성,
Windows 수락이 아닙니다.

[단일 변수 역산](design.md) · [재료](material_impedance.md)

[이름 있는 템플릿 목표 저장](pair_design_document.md)은 두 목표, 순서 있는 변수, 제약, 고정 재료를 엄격한 JSON에 보존합니다.

[주파수 표본 목표](sampled_design.md)는 두 매개변수로 명시한 주파수에서 실수 임피던스
물리량 하나를 맞추며, 표본으로 잡지 않은 주파수는 제약하지 않습니다.
