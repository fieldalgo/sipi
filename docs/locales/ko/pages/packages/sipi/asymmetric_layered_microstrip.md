# 두 기판층 위의 비대칭 표면선로쌍

[English](../../../../../packages/sipi/asymmetric_layered_microstrip.md)

`asymmetric_coupled_layered_microstrip`는 하부·상부 기판 위에 크기가 서로 독립적인
두 구리 트레이스를 놓습니다. 두 기판 높이는 모두 구리를 제외하며, 신호선 바닥은
두 높이의 합에 놓입니다. positive가 왼쪽, negative가 오른쪽입니다.
바닥 폭 전체 범위를 중앙에 놓고, `gap`은 두 바닥 모서리 사이 간격입니다.
각 신호선은 자신의 바닥 폭, 두께와 선택적인 중앙 정렬 상부 폭을 가집니다.
아래 기준면은 접지하고 상부와 측면은 열어 둡니다. 공기 높이는 구리를 포함하며
더 큰 두께보다 커야 합니다. 자동 공기 높이는 기판 높이의 10배에 그 두께를 더한
값이고, 자동 상자 폭은 기판 높이의 20배와 신호선 전체 범위의 4배 중 큰 값입니다.
이는 v1 규칙의 항이며, 기본 [상자 규칙](design.md) v2는 각 항의 4배를 씁니다.

```python
from sipi import asymmetric_coupled_layered_microstrip, CrossSectionDocument

parameters = dict(
    left_width=.4e-3, right_width=.7e-3, gap=.3e-3,
    left_thickness=25e-6, right_thickness=45e-6,
    left_top_width=.32e-3, right_top_width=.55e-3,
    lower_height=.3e-3, upper_height=.7e-3,
    lower_eps_r=3., upper_eps_r=5.,
    lower_tan_delta=.01, upper_tan_delta=.03,
    box_width=.02, air_height=.01,
)
section = asymmetric_coupled_layered_microstrip(**parameters)
document = CrossSectionDocument(section,
    mesh=dict(edge_size=5e-6, far_size=.25e-3, grade=.2))
line = document.analyze()
print(line.C, line.L, line.z_diff_forward)
```

`z_diff_forward`는 `Icommon=0`에서의 실수 무손실 순방향 전류 여기 진단값입니다.
도체가 같지 않다고 해서 독립적인 even/odd 고유모드가 있다는 뜻은 아닙니다.
이 기하는 도체 저항, 거칠기, 주파수 의존 재료나 3D 전이를 추정하지 않습니다.
상수 손실 탄젠트는 추출한 복소 정전기 정전용량에 반영되지만 여기 진단값에서는
그 손실을 제외합니다. 기하는 `CrossSectionDocument`로 저장하거나 팩토리 매개변수를
`TemplateSectionDocument`에 보관합니다. 이 팩토리는 `quantity="z_diff_forward"`로
임피던스 연구와 폭 목표에 등록되어 있으며 `z0`과 `z_diff`는 거부합니다.
전용 **Unequal two-layer surface pair** 워크벤치 폼은 두 기판과 신호선 형상을 편집하고,
엔진 기하를 확인하며, 저장된 연구·폭 목표·네트워크 경로를 재사용합니다.

검증은 명시적 기하, 높이 기반 재료 배치를 쓰는 독립 scikit-fem
12.0.2 복소·진공 에너지, 행렬 상반성·양정성, 진공 항등식, 같은 쌍 기하,
균일 기판 한계를 각각 확인합니다. 수치 기준은 측정 전에 등록합니다: 정규화한 독립
행렬 차이 1e-10 이하, 메시 변경에 따른 C와 여기 진단값 변화 1% 이하,
상자와 공기를 각각 2배로 했을 때의 변화 0.5% 이하, 균질 기판 비교 0.5% 이하입니다.
이 기준은 문서에 적은 대표 기하에 적용되며 임의의 보드나 실측 정확도를 뜻하지 않습니다.
왼쪽 폭을 직접 목표로 할 때도 원래 메시와 세분 메시가 모두 요청 허용오차 안에 들어야 합니다.

검증된 기준 환경에서
`PYTHONPATH=src OPENPHYSICS_REQUIRE_CROSSCHECK=1 python -m pytest -q tests/sipi/test_asymmetric_layered_microstrip.py`를
실행합니다. 실패한 시도는 수락된 산출물과 함께 보관합니다. 고른 설정 하나가
통과했다고 보편적 수렴이 입증되지는 않습니다.

## 저장·공차·목표 역산

기존 study/design 스키마는 층별 재료와 신호선 폭을 각각 보존합니다.
`fixed_pitch_m`은 상대 중심 간격을 담으며 바닥 간격은
`pitch - (left_width + right_width)/2`입니다. 바닥 전체 범위는 중앙에 유지되므로
폭이 바뀌면 각 도체의 절대 중심은 함께 움직일 수 있습니다.
이 구조는 접지면이 하나인 표면 구조이므로 `fixed_plane_spacing_m`은 거부합니다.
유효하지 않은 정규 표본은 실패 행을 남기며 전계를 풀지 않습니다.

```python
from sipi import ImpedanceDesignDocument

goal = ImpedanceDesignDocument(
    "asymmetric_coupled_layered_microstrip", parameters,
    variable="left_width", bounds=[.35e-3, .9e-3], target=100.,
    quantity="z_diff_forward", fixed_pitch_m=.85e-3,
    tolerance=.5, search_tolerance=.25,
    mesh=dict(edge_size=5e-6, far_size=.25e-3, grade=.2),
)
saved_text = goal.dumps()
```

여기서 `parameters`는 단면 예제의 명시적 키워드 사전입니다.
오른쪽 신호선, 두 기판 재료와 구리 형상은 명시적으로 유지됩니다.
탐색 잔차와 세분 잔차가 모두 요청 허용오차를 만족해야 합니다. 저장된 요청을 읽고
정규화하는 단계에서는 전계를 풀지 않습니다. 공통 저장 입력 실행기는 같은 등록 계약을
사용하므로 새 스키마 버전이 필요하지 않습니다.
