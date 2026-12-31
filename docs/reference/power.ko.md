# 전원 무결성과 비아

[English](power.md)

DC 구리 평면의 전압 강하는 [DC 평면 전압 강하 안내](../power-plane-drop.ko.md)에서
시작하세요. AC [PDN](../locales/ko/pages/packages/sipi/pdn.md)과 [평면 쌍](../locales/ko/pages/packages/sipi/plane_pair.md)은 실험 모델입니다. 각 모델이
명시한 포트, 경계와 주파수 조건을 따라야 합니다.
상대 [전기 이동 지표](../locales/ko/pages/packages/sipi/electromigration.md)는 DC 평면 결과의 영역을
기준 상태와 비교해 순위를 매기며, 수명을 예측하지 않습니다.
선택 모델인 [평면 온도](../locales/ko/pages/packages/sipi/plane_thermal.md)는 줄 열을 구리 전도도에 되먹이고
그 지표가 쓸 수 있는 온도를 돌려줍니다.
평면의 외곽·두께·전도도는 simcase도 푸는
[OpenPhysics 문서의 층 적층](../locales/ko/pages/packages/sipi/stack.md)에서 가져올 수 있습니다.

아래 3D 정전계 및 격자·개구 모델은 경계를 명시한 정적 문제를 풉니다. 결과는
**총 정전용량 F**이며 단위 길이 RLGC, 귀환 전류 인덕턴스 또는 범용 full 3D PCB 해석이
아닙니다. 입력을 저장해도 물리적 범위가 넓어지지는 않습니다. 비교나 설계 연구에도 해당
형상·경계 조건을 함께 남기세요.

## DC 평면 전압 강하, AC 평면 모델과 비아

```{toctree}
:maxdepth: 1

../packages/sipi/electromigration
../packages/sipi/plane_thermal
../packages/sipi/plane_stack
../packages/sipi/stack
../packages/sipi/pdn
../packages/sipi/decap_selection
../packages/sipi/plane_pair
../packages/sipi/via
../packages/sipi/via_board
../packages/sipi/via_tm0
../packages/sipi/via_pair
```

## 명시적 메시의 3D 정전계

```{toctree}
:maxdepth: 1

../packages/sipi/capacitance3d
../packages/sipi/partitioned_capacitance
../packages/sipi/ports3d
```

## 국소 개구 정전용량과 설계

```{toctree}
:maxdepth: 1

../packages/sipi/circular_aperture
../packages/sipi/elliptical_aperture
../packages/sipi/aperture_studies
```

## 유한 영역의 격자·선로 정전용량

```{toctree}
:maxdepth: 1

../packages/sipi/grid_plate
../packages/sipi/grid_plate_document
../packages/sipi/strip_grid
../packages/sipi/strip_grid_document
../packages/sipi/asymmetric_volume_grid_pair
../packages/sipi/asymmetric_volume_grid_pair_document
../packages/sipi/thick_grid_strip
../packages/sipi/thick_grid_strip_document
../packages/sipi/volume_grid_pair
../packages/sipi/volume_grid_pair_document
../packages/sipi/volume_grid_strip
../packages/sipi/volume_grid_strip_document
```
