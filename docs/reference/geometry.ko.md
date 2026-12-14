# 형상과 단면 템플릿

[English](geometry.md)

템플릿에 앞서 귀환 도체와 유전체 경계를 정하세요.
[모델 선택 안내](../choose-model.ko.md#1-실제-구조에-맞는-단면-선택)에서 흔한 구조를 비교하고,
아래 목록에서 세부 변형을 찾을 수 있습니다.

첫 단면은 [마이크로스트립 예제](../locales/ko/pages/packages/sipi/tutorials/01-first-microstrip.md)로 시작하세요. 비대칭 쌍은
[순방향 전류 임피던스 정의](../locales/ko/pages/packages/sipi/asymmetric_pair.md)를 읽으세요. 이는 대칭
even/odd 모드 구성이 아닙니다. Python 길이는 미터이며 높이에 구리 두께가 포함되는지 템플릿별로 확인하세요.
유한 3D 격자와 개구 모델은 [전원·정전계 장](power.ko.md)에 있습니다.

## 단면과 편집 가능한 입력에서 시작

```{toctree}
:maxdepth: 1

../packages/sipi/overview
../packages/sipi/design
../packages/sipi/template_document
../packages/sipi/manufacturing_sections
../packages/sipi/polygon_sections
```

## 유전체 층, 기준 평면과 코플래너 접지

```{toctree}
:maxdepth: 1

../packages/sipi/layered_microstrip
../packages/sipi/layered_stripline
../packages/sipi/dual_stripline
../packages/sipi/cutout_reference_microstrip
../packages/sipi/one_sided_coplanar
../packages/sipi/unbacked_coplanar
../packages/sipi/coupled_coplanar
../packages/sipi/coplanar_stripline
../packages/sipi/layered_grounded_coplanar
../packages/sipi/layered_unbacked_coplanar
../packages/sipi/layered_coplanar_stripline
```

## 평탄 코팅과 구리 표면을 따르는 막

```{toctree}
:maxdepth: 1

../packages/sipi/coated_coplanar
../packages/sipi/coated_pair
../packages/sipi/coated_unbacked
../packages/sipi/conformal_coating
../packages/sipi/conformal_coplanar
../packages/sipi/layered_coated_coplanar
../packages/sipi/layered_coated_microstrip
../packages/sipi/layered_conformal_coplanar
../packages/sipi/layered_conformal_microstrip
```

## 수직 결합과 비대칭 쌍

```{toctree}
:maxdepth: 1

../packages/sipi/asymmetric_broadside
../packages/sipi/asymmetric_coated_coplanar
../packages/sipi/asymmetric_coated_microstrip
../packages/sipi/asymmetric_coated_unbacked_coplanar
../packages/sipi/asymmetric_conformal_coplanar
../packages/sipi/asymmetric_conformal_microstrip
../packages/sipi/asymmetric_conformal_unbacked
../packages/sipi/asymmetric_coplanar
../packages/sipi/asymmetric_coplanar_stripline
../packages/sipi/asymmetric_layered_coplanar_stripline
../packages/sipi/asymmetric_layered_microstrip
../packages/sipi/asymmetric_layered_stripline
../packages/sipi/asymmetric_pair
../packages/sipi/asymmetric_pitch
../packages/sipi/asymmetric_stripline
../packages/sipi/asymmetric_unbacked_coplanar
../packages/sipi/layered_broadside
../packages/sipi/split_gap_broadside
../packages/sipi/tapered_broadside
```

## 금속 내부의 명시적 경계

```{toctree}
:maxdepth: 1

../packages/sipi/metal_cores
```
