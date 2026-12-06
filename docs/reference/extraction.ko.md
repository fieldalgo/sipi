# 전송선 추출과 수치 방법

[English](extraction.md)

새로운 일반 표면 손실 선로는 [기본 패널 전류](../locales/ko/pages/packages/sipi/default_line.md)에서 시작하세요. 기존 방법을
재현하거나 아래 전문 수치 경로를 선택할 때는 [명시적 전류 방법](../locales/ko/pages/packages/sipi/method_line.md)을 봅니다.
[모델 선택 안내](../choose-model.ko.md)는 각 선택을 형상·주파수 조건과 연결합니다.

R, L, G, C는 단위 길이 행렬입니다. 형상, 재료, 주파수 표본과 도체 순서를 함께 유지하세요.
네트워크에는 길이와 포트 기준값도 필요합니다. [다중 길이 추출](../locales/ko/pages/packages/sipi/multiline.md)은 동일한
접속부로 측정한 자료에서 시작하는 별도의 실험 경로입니다. PCB 단면을 풀거나 VNA 전체
보정을 수행하지 않습니다. 유한 3D 총 정전용량은 [정전계 장](power.ko.md)에서 찾으세요.

## 선로 계산 선택

```{toctree}
:maxdepth: 1

../packages/sipi/default_line
../packages/sipi/line_model
../packages/sipi/method_line
../packages/sipi/quasistatic_line_document
../packages/sipi/volume_line
```

## 측정에서 전파 상수 추출

```{toctree}
:maxdepth: 1

../packages/sipi/multiline
```

## 패널 전류와 표면 법칙 배정

```{toctree}
:maxdepth: 1

../packages/sipi/panel_line
../packages/sipi/panel_conductor
../packages/sipi/open_panel_line
../packages/sipi/two_ground_panel_line
../packages/sipi/two_ground_conductor
../packages/sipi/boundary_conductor
../packages/sipi/face_conductor
../packages/sipi/face_line
../packages/sipi/reference_surfaces
../packages/sipi/ground_faces
../packages/sipi/ground_face_line
../packages/sipi/grounded_face_panel_line
../packages/sipi/grounded_corner_face_panel_line
../packages/sipi/two_ground_face_conductor
../packages/sipi/two_ground_face_panel_line
../packages/sipi/layered_panel_line
```

## 형상 미분과 FEM 전류 방법

```{toctree}
:maxdepth: 1

../packages/sipi/corner_document
../packages/sipi/corner_fem_line
../packages/sipi/corner_mesh_control
../packages/sipi/dual_cell_conductor
../packages/sipi/fem_shape_adaptive_document
../packages/sipi/fem_shape_conductor
../packages/sipi/fem_shape_line
../packages/sipi/fem_shape_loss
../packages/sipi/panel_shape_conductor
../packages/sipi/panel_shape_faces
../packages/sipi/shape_face_conductor
../packages/sipi/shape_face_panel_line
../packages/sipi/shape_panel_line
../packages/sipi/shape_reference_conductor
../packages/sipi/shape_reference_panel_line
```

## 모서리 전류, 구동 도체와 가드 선로

```{toctree}
:maxdepth: 1

../packages/sipi/two_ground_corner_conductor
../packages/sipi/two_ground_corner_face_panel_line
../packages/sipi/two_ground_harmonic_guard_corner_conductor
../packages/sipi/two_ground_harmonic_guard_corner_face_panel_line
../packages/sipi/two_ground_harmonic_three_active_corner_conductor
../packages/sipi/two_ground_harmonic_three_active_corner_face_panel_line
../packages/sipi/two_ground_linear_corner_conductor
../packages/sipi/two_ground_linear_corner_face_panel_line
```

## 이방성, 인가 전류 분포와 계산 재사용

```{toctree}
:maxdepth: 1

../packages/sipi/forward_profile
../packages/sipi/tensor_electrostatics
../packages/sipi/two_ground_current_reuse
../packages/sipi/two_ground_execution
../packages/sipi/two_ground_mesh_reuse
```
