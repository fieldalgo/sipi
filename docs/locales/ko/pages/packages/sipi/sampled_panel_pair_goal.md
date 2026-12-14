# 유한 주파수 표본의 두 임피던스 목표

[English](../../../../../packages/sipi/sampled_panel_pair_goal.md)

[저장 요청](sampled_panel_pair_goal_document.md)은 기하·재료 입력과 공통 실행 실패를 보존합니다.

[단일 주파수 패널 역산](panel_pair_goal.md) · [패널 선로 계약](panel_line.md)

`sipi.sampled_panel_pair_goal.seek_sampled_panel_forward_pair_impedances`는 범위가 정해진
양수 매개변수 두 개를 바꾸어, 주어진 각 주파수에서 전체 복소 특성 행렬로부터 얻은
`Re(Zdd)`와 `Re(Zcc)`를 모두 맞춥니다. 혼합 좌표는 기존의 전력 쌍대 전압/전류 규약을
사용하며, 결합은 전체 행렬 안에 그대로 남습니다. 이 API는 기존의 어느 목표 API도
대체하지 않습니다.

Hz 단위의 엄격하게 증가하는 양수 주파수 2..64개와, ohm 단위의 양의 유한 목표 및 절대
허용오차 행렬을 정확히 `(N, 2)` 모양으로 주어야 합니다. 행은 주파수 순서를 따르고, 열은
차동 다음에 공통입니다. 자동 확장은 없습니다. factory는 순서가 있는 신호를 정확히 두 개
가지며 정확히 그 격자를 쓰는 길이 0의 `PanelTransmissionLineDocument`를 반환합니다.
신호 이름과 패널 설정은 탐색 내내 고정됩니다. 기하, 금속, 유전체, 표피 깊이, 자원 허용
한계는 명시적인 패널 선로의 것을 그대로 따릅니다.

범위가 정해진 두 변수 최소제곱 탐색은 주파수 우선으로 정규화한 잔차를 사용합니다.
`max_evaluations`는 4 이상 10000 이하의 정수로, 실패한 factory, 추출, 탐침을 포함해
캐시되지 않은 주파수 묶음 시도를 셉니다. 3회의 시도는 검증용으로 예약합니다. 이 값은
내부 장 계산 수, 경과 시간, 메모리를 제한하지 않습니다. 실패한 묶음은 부분적으로 성공한
주파수 행을 남기지 않습니다. 캐시는 잔차의 복사본을 반환합니다.

선택된 입력은 동결됩니다. 검증은 factory를 다시 호출하지 않습니다. 체적 edge/far
크기와 grading을 반으로 줄이고, 도체 패널 수를 두 배로 하고, 그다음 둘을 함께
적용합니다. ground modes와 보간 차수는 고정됩니다. 앞으로 할 모든 세분 입력은 각 탐색
추출 전에 허용 검사를 받습니다. 공칭 입력과 세 세분 입력 모두에서 모든 주파수와 두
물리량이 원래의 절대 허용오차를 만족해야 합니다. 상대 변화도 공칭 대비, 그리고 결합
세분과 각 단일축 세분 사이에서 0.005 이하여야 합니다. 최적화기가 성공했다는 사실만으로
결과를 인증하지 않습니다. 이것은 범위가 정해진 국소 탐색이며 전역 최적값이 아닙니다.

`SampledPanelForwardPairDesign`은 주파수, 매개변수, 목표/허용오차 행렬, 완료된 이력,
선택 입력, 전체 물리 결과, 세 세분 결과 모두를 보존합니다. `to_dict()`에는 JSON 호환
입력과 잔차가 들어 있습니다. `SampledPanelForwardPairGoalError`는 주파수 벡터, 완료된
이력, 시도 횟수, 단계, 실패한 매개변수, 얻을 수 있었던 입력, 원래 원인을 보존합니다.
처음부터 잘못된 제어값은 factory 호출 전에 예외를 냅니다. 이 API는 새 저장 요청
스키마나 공통 실행 분기를 도입하지 않습니다.

## 재현 가능한 재료 예제

이 예제는 이미 목표와 맞는 재료 점에서 시작합니다. 독립적인 구성식은 기하에서 얻은 진공
정전용량을 공유합니다. 따라서 분산 재료의 비례 변환과 동결 검증을 시험할 뿐, 기하
정확도, 매개변수 유일성, 잘못된 초기점에서 최적화기가 해를 되찾는 능력을 시험하지
않습니다.

```python
import numpy as np
from sipi import coupled_microstrip, CrossSectionDocument
from sipi.constants import mu_0, epsilon_0
from sipi.dielectric import DebyeDielectric
from sipi.line_model import TransmissionLineDocument
from sipi.panel_line import PanelTransmissionLineDocument
from sipi.panel_conductor import panel_surface_current_factors
from sipi.sampled_panel_pair_goal import seek_sampled_panel_forward_pair_impedances

frequencies = np.array([0.5e9, 1e9, 2e9])

def factory(strength, pole_hz):
    section = coupled_microstrip(width=0.3e-3, gap=0.2e-3,
        substrate_height=0.5e-3, eps_r=4, thickness=35e-6,
        air_height=2e-3, box_width=6e-3)
    material = DebyeDielectric(3.0, (strength,), (pole_hz,))
    line = TransmissionLineDocument(
        CrossSectionDocument(section,
            mesh=dict(edge_size=10e-6, far_size=0.2e-3, grade=0.1)),
        frequencies, materials=dict(substrate=material, air=material),
        length=0, conductor=dict(kind="perfect"),
        schema="sipi.transmission-line/6")
    return PanelTransmissionLineDocument(line)

# Uniform material invariant; the initial material already meets these targets.
c0 = panel_surface_current_factors(factory(0.7, 1e9).line.cross_section.section).C0
epsilon = 3.0 + 0.7 / (1 + 1j * frequencies / 1e9)
z = np.array([np.sqrt(mu_0 * epsilon_0 / e) * np.linalg.inv(c0) for e in epsilon])
a = np.array([[1.0, -1.0], [0.5, 0.5]])
targets = np.diagonal(a @ z @ a.T, axis1=1, axis2=2).real
goal = seek_sampled_panel_forward_pair_impedances(
    factory, [[0.5, 0.9], [0.8e9, 1.2e9]], frequencies, targets,
    tolerances=targets * 0.005, initial=[0.7, 1e9], max_evaluations=4)
report = goal.to_dict()
assert report["evaluations"] == 4
assert len(report["refinements"]) == 3
```

## 검증과 유효 범위

시험에는 독립적인 모드 근과 실시간 scikit-rf 모드 선로, 매개변수 단위 비례 변환,
캐시/Jacobian 순서, 실패한 탐침, 원자적 묶음 실패, 엄격한 메타데이터, 경계, 예산, 그리고
모든 세분 수락 관문이 포함됩니다. 비대칭 유손실 물리 사례는 틀린 폭/간격에서 시작해
0.5/1/2 GHz에서 110/40 ohm 목표, 절대 한계 0.5/0.25 ohm, 세 세분 모두를 확인하고,
독립적인 균형 2N 고유공간과 1e-10 이내로 일치함을 확인합니다. 세 외곽 영역은 같은 목표
한계, 0.005 이하의 상대 변화, 표집한 여섯 물리량 모두에서 감소하는 연속 절대 변화를
유지합니다. 균일 Debye 사례는 전체 복소 해석 행렬을 1e-10 이내로, C/G 비례 변환을
1e-12 이내로 확인하며 도체 R은 0입니다. 이것들은 서로 별개인 물리 검사와 재료 검사입니다.

유한 표본은 그 사이의 주파수, 임의 기하, 측정 정확도, 제조 수율을 인증하지 않습니다.
외곽 영역 수렴은 별도의 검증 연구이며, 모든 API 요청에 자동으로 적용되는 검사가
아닙니다. 이 API는 브라우저, Worker, 데스크톱 패키징, 시간 제한, 취소에 대한 보장을
더하지 않습니다.
