# 정확도와 검증

[English](accuracy.md)

[결과 해석](../interpretation.ko.md)에서 필요한 물리량을 확인하세요.
[정확도 읽기](../locales/ko/pages/packages/sipi/tutorials/06-reading-accuracy.md)에서 시작하고 사용할 전류 방법과 물리량에
맞는 해상도 평가를 고르세요. 메시·패널 세분과 외곽 영역 확대를 따로 확인합니다.
정전용량 일치가 도체 손실 정확도를 증명하지 않으며, 풀이 완료가 요청 허용오차 충족을
뜻하지도 않습니다.

실패 기록과 이름 붙은 출력 물리량을 남기세요. 수치적 일치는 비교한 해상도와 시험 형상에
대한 근거이며 실측 기판의 정확도나 모든 형상의 보증은 아닙니다. 제조 연구에서 해상도별
판정이 다르면 `unresolved` 표본으로 유지하세요.

## 근거를 읽고 사용할 물리량을 세분

```{toctree}
:maxdepth: 1

../packages/sipi/accuracy
../packages/sipi/default-mesh
../packages/sipi/line_resolution
../packages/sipi/line_resolution_document
../packages/sipi/adaptive_line_resolution
../packages/sipi/adaptive_resolution_document
../packages/sipi/reference_line
../packages/sipi/element_energy
```

## 패널 전류와 형상 에너지 해상도

```{toctree}
:maxdepth: 1

../packages/sipi/adaptive_panel_resolution
../packages/sipi/adaptive_panel_resolution_document
../packages/sipi/adaptive_shape_panel_resolution
../packages/sipi/adaptive_shape_panel_resolution_document
../packages/sipi/corner_fem_resolution
../packages/sipi/fem_shape_adaptive_resolution
../packages/sipi/fem_shape_references
../packages/sipi/fem_shape_resolution
../packages/sipi/fem_shape_resolution_document
../packages/sipi/panel_resolution
../packages/sipi/panel_resolution_document
../packages/sipi/shape_panel_resolution
../packages/sipi/shape_panel_resolution_document
```

## 두 접지 면, 모서리와 구동 도체 모델

```{toctree}
:maxdepth: 1

../packages/sipi/adaptive_two_ground_face_resolution
../packages/sipi/adaptive_two_ground_face_resolution_document
../packages/sipi/two_ground_corner_face_resolution
../packages/sipi/two_ground_corner_face_resolution_document
../packages/sipi/two_ground_face_resolution
../packages/sipi/two_ground_face_resolution_document
../packages/sipi/two_ground_harmonic_guard_corner_face_resolution
../packages/sipi/two_ground_harmonic_guard_corner_face_resolution_document
../packages/sipi/two_ground_harmonic_three_active_corner_face_resolution
../packages/sipi/two_ground_harmonic_three_active_corner_face_resolution_document
../packages/sipi/two_ground_linear_corner_face_resolution
../packages/sipi/two_ground_linear_corner_face_resolution_document
../packages/sipi/two_ground_resolution
```

## 해상도 판정을 포함한 제조 수율

```{toctree}
:maxdepth: 1

../packages/sipi/panel_resolution_yield
../packages/sipi/panel_resolution_yield_document
../packages/sipi/sampled_panel_resolution_yield
../packages/sipi/sampled_panel_resolution_yield_document
../packages/sipi/two_ground_face_sampled_resolution_yield
../packages/sipi/two_ground_face_sampled_resolution_yield_document
```
