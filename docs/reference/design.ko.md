# 설계, 공차, 수율

[English](design.md)

목표 물리량 선택, 치수·재료 변경, 메시·외곽 영역 평가, 제조 표본 계산, 후보 선택의 순서로
진행하세요. [공차와 수율 예제](../locales/ko/pages/packages/sipi/tutorials/04-tolerance-and-yield.md)와 [기본 연구](../locales/ko/pages/packages/sipi/study.md)에서
시작할 수 있습니다. 아래 전문 방법은 각각 전류 방법, 신호 수, 주파수 격자와 저장 형식의
조건을 유지합니다.

여러 주파수나 여러 임피던스 조건을 확인하더라도 제조 표본 하나는 한 번만 셉니다. 해상도별
판정이 다르면 `unresolved`입니다. 모든 계산이 `complete`여도 `accepted=true`가 되는 것은
아닙니다. 목표나 수율 결과와 함께 [정확도 장](accuracy.ko.md)을 확인하세요. 저장 문서도
해당 계산 방법과 함께 아래에 모았습니다.

## 첫 스윕, 치수 목표와 제조 표본

```{toctree}
:maxdepth: 1

../packages/sipi/study
../packages/sipi/line_study
../packages/sipi/line_goal
../packages/sipi/line_goal_document
../packages/sipi/length_design
../packages/sipi/yield
../packages/sipi/line_yield
../packages/sipi/yield_design
../packages/sipi/lossy_yield_design
```

## 재료 변수와 형상·재료 결합 목표

```{toctree}
:maxdepth: 1

../packages/sipi/material_variables
../packages/sipi/material_goals
../packages/sipi/material_impedance
../packages/sipi/pair_material_design
../packages/sipi/pair_material_document
```

## 쌍 선로와 명시적 순방향 전류 목표

```{toctree}
:maxdepth: 1

../packages/sipi/common_forward_goal_document
../packages/sipi/common_forward_line_goal
../packages/sipi/common_forward_line_study
../packages/sipi/common_forward_line_yield
../packages/sipi/common_forward_yield_design
../packages/sipi/differential_goal_document
../packages/sipi/differential_line_goal
../packages/sipi/differential_line_study
../packages/sipi/pair_design
../packages/sipi/pair_design_document
../packages/sipi/pair_line_goal
../packages/sipi/pair_line_goal_document
../packages/sipi/sampled_design
../packages/sipi/sampled_design_document
```

## 층 구조와 단일 선로 수치 방법

```{toctree}
:maxdepth: 1

../packages/sipi/corner_fem_goal
../packages/sipi/corner_fem_goal_document
../packages/sipi/corner_fem_study
../packages/sipi/corner_goal
../packages/sipi/corner_goal_document
../packages/sipi/corner_study
../packages/sipi/fem_shape_goal
../packages/sipi/fem_shape_goal_document
../packages/sipi/fem_shape_study
../packages/sipi/layered_goal
../packages/sipi/layered_panel_goal
../packages/sipi/layered_panel_goal_document
../packages/sipi/layered_panel_study
../packages/sipi/layered_sampled_panel_goal
../packages/sipi/layered_sampled_panel_goal_document
../packages/sipi/layered_sampled_panel_study
../packages/sipi/layered_selection
../packages/sipi/layered_study
../packages/sipi/two_ground_corner_face_line_goal
../packages/sipi/two_ground_corner_face_line_goal_document
../packages/sipi/two_ground_corner_face_line_study
../packages/sipi/two_ground_face_line_goal
../packages/sipi/two_ground_face_line_goal_document
../packages/sipi/two_ground_face_line_study
../packages/sipi/two_ground_face_yield
../packages/sipi/two_ground_line_goal
../packages/sipi/two_ground_line_goal_document
../packages/sipi/two_ground_line_study
../packages/sipi/two_ground_line_yield
../packages/sipi/two_ground_linear_corner_face_line_goal
../packages/sipi/two_ground_linear_corner_face_line_goal_document
../packages/sipi/two_ground_linear_corner_face_line_study
```

## 패널 쌍: 목표, 공차와 후보 선택

```{toctree}
:maxdepth: 1

../packages/sipi/panel_pair_goal
../packages/sipi/panel_pair_goal_document
../packages/sipi/panel_pair_selection
../packages/sipi/panel_pair_study
../packages/sipi/panel_pair_yield
../packages/sipi/sampled_panel_pair_goal
../packages/sipi/sampled_panel_pair_goal_document
../packages/sipi/sampled_panel_pair_selection
../packages/sipi/sampled_panel_pair_study
../packages/sipi/sampled_panel_pair_yield
../packages/sipi/shape_panel_pair_goal
../packages/sipi/shape_panel_pair_goal_document
../packages/sipi/shape_panel_pair_study
../packages/sipi/shape_panel_pair_yield
../packages/sipi/shape_sampled_panel_pair_goal
../packages/sipi/shape_sampled_panel_pair_goal_document
../packages/sipi/shape_sampled_panel_pair_study
../packages/sipi/shape_sampled_panel_pair_yield
```

## 두 접지 쌍과 계산 공유

```{toctree}
:maxdepth: 1

../packages/sipi/two_ground_face_pair_goal
../packages/sipi/two_ground_face_pair_goal_document
../packages/sipi/two_ground_face_pair_study
../packages/sipi/two_ground_face_sampled_pair_goal
../packages/sipi/two_ground_face_sampled_pair_goal_document
../packages/sipi/two_ground_face_sampled_pair_selection
../packages/sipi/two_ground_face_sampled_pair_study
../packages/sipi/two_ground_face_sampled_pair_yield
../packages/sipi/two_ground_pair_goal
../packages/sipi/two_ground_pair_goal_document
../packages/sipi/two_ground_pair_study
../packages/sipi/two_ground_pair_yield
../packages/sipi/two_ground_sampled_pair_goal
../packages/sipi/two_ground_sampled_pair_goal_document
../packages/sipi/two_ground_sampled_pair_selection
../packages/sipi/two_ground_sampled_pair_study
../packages/sipi/two_ground_sampled_pair_yield
../packages/sipi/two_ground_study_reuse
```
