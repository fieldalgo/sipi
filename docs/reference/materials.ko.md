# 재료와 도체 손실

[English](materials.md)

측정 자료에 맞는 재료 모델을 먼저 정하고 그 영향을 계산할 방법을 선택합니다.
[유전체 선택 표](../locales/ko/pages/packages/sipi/datasheet_dielectric.md)는 한 점, 여러 점, 촘촘한 주파수 자료에서 시작합니다.
[표면 거칠기](../locales/ko/pages/packages/sipi/roughness.md)는 구의 분포, 10점 Rz와 RMS 높이를 구분하며 이 지표들을 서로
바꾸어 넣을 수는 없습니다.

고주파 선로 손실은 [모델 선택 안내](../choose-model.ko.md#3-도체-손실-계산-방법-선택)를
따르세요. DC와 금속 내부 전류 확산에는 별도의 해상도 조건이 있습니다. 역산한
[유효 병렬 손실](../locales/ko/pages/packages/sipi/loss_inference.md)을 곧바로 적층 재료의 손실 탄젠트로 해석하면 안 됩니다.
[재료 예제](../locales/ko/pages/packages/sipi/tutorials/03-materials-and-loss.md)에서 계산을 시작할 수 있습니다.

## 유전체 선택과 피팅

```{toctree}
:maxdepth: 1

../packages/sipi/datasheet_dielectric
../packages/sipi/dielectrics
../packages/sipi/dielectric_fit
../packages/sipi/dielectric_fit_document
../packages/sipi/uniform_dielectric
```

## 표면 손실, 동박 거칠기와 손실 역산

```{toctree}
:maxdepth: 1

../packages/sipi/conductor
../packages/sipi/roughness
../packages/sipi/cannonball
../packages/sipi/roughness_fit
../packages/sipi/groiss
../packages/sipi/layered_metal
../packages/sipi/loss_inference
```

## 방향별 유전체 자료

```{toctree}
:maxdepth: 1

../packages/sipi/principal_dielectrics
../packages/sipi/tensor_debye
../packages/sipi/tensor_dielectric_fit
../packages/sipi/tensor_dielectric_fit_document
```

## 금속 내부 전류 분포와 재료 프로파일

```{toctree}
:maxdepth: 1

../packages/sipi/conductivity_profile
../packages/sipi/conductivity_profile_document
../packages/sipi/conductor_diffusion
../packages/sipi/spatial_permeability
```
