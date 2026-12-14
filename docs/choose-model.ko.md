# 단면과 손실 모델 고르기

[English](choose-model.md)

실제 구조와 필요한 결과에서 시작하세요. 단면 계산은 길이 방향으로 균일한 선로를
나타냅니다. 단위 길이 행렬만으로 커넥터, 유한 길이 절개부의 전이, 기판 전체 배선을
표현할 수는 없습니다. 첫 계산은 [마이크로스트립 예제](locales/ko/pages/packages/sipi/tutorials/01-first-microstrip.md)를
따라 하세요. 그 예제를 적층 구조에 맞추거나 주파수별 손실을 추가할 때 이 안내를 사용합니다.

## 1. 실제 구조에 맞는 단면 선택

신호·귀환 도체, 유전체 경계, 폭, 두께와 간격을 먼저 적으세요. Python 형상의 길이는
**미터** 단위이며 [로컬 Workbench](locales/ko/pages/packages/sipi/local_ui.md)는 형상 입력에 mm를
표시합니다. 적층 도면의 치수를 옮기기 전에 각 템플릿의 높이 기준을 확인하세요.

| 실제 단면 | 시작할 문서 | 별도로 확인할 선택 |
|---|---|---|
| 연속 접지 평면 위의 표면 신호선 하나 | [마이크로스트립 예제](locales/ko/pages/packages/sipi/tutorials/01-first-microstrip.md) | 유한 구리 두께와 손실은 별도 입력입니다. |
| 같은 치수의 두 선로에 차동 신호 인가 | [차동 쌍 예제](locales/ko/pages/packages/sipi/tutorials/02-differential-pair.md) | 같지 않은 쌍에는 대칭 even/odd 간편 계산 대신 [명시적 순방향 전류 목표](locales/ko/pages/packages/sipi/asymmetric_pair.md)가 필요합니다. |
| 두 기판층 위의 표면 신호선 | [두 층 마이크로스트립](locales/ko/pages/packages/sipi/layered_microstrip.md) | 각 층의 높이와 재료를 독립적으로 유지합니다. |
| 기준 평면 사이에 묻힌 신호선 | [스트립라인과 템플릿](locales/ko/pages/packages/sipi/design.md), [두 유전체 스트립라인](locales/ko/pages/packages/sipi/layered_stripline.md) | 신호선이 서로 다른 높이에 있으면 [수직 결합 형상](locales/ko/pages/packages/sipi/layered_broadside.md)을 선택합니다. |
| 신호선 옆에 접지 구리가 있음 | [한쪽 접지 코플래너](locales/ko/pages/packages/sipi/one_sided_coplanar.md), [매립 코플래너](locales/ko/pages/packages/sipi/coplanar_stripline.md), [배면 접지 없는 코플래너](locales/ko/pages/packages/sipi/unbacked_coplanar.md) | 배면 평면과 유한 측면 접지는 서로 다른 도체입니다. 실제 존재하는 도체를 포함하세요. |
| 사다리꼴 구리 또는 코팅 | [사다리꼴과 평탄 코팅](locales/ko/pages/packages/sipi/manufacturing_sections.md), [법선 두께 코팅](locales/ko/pages/packages/sipi/conformal_coating.md) | 코팅의 윗면이 평평한 경우와 구리 표면을 따라가는 막은 서로 다른 형상입니다. |
| 제공 템플릿 밖의 형상 | [다각형 도체와 국소 유전체](locales/ko/pages/packages/sipi/polygon_sections.md) | 선택한 전계·전류 풀이의 다각형 및 경계 제약을 확인하세요. |

**예: 더 깊은 기준 평면.** 두 연속 기판층 사이에 구리가 없으면 `layered_microstrip`을
사용합니다. 절개부 양옆에 내층 접지 구리가 남아 있으면
[절개 기준 마이크로스트립](locales/ko/pages/packages/sipi/cutout_reference_microstrip.md)으로 그 구리도
포함합니다. 이 모델의 `upper_height`에는 내층 구리 두께가 포함되며,
`layered_microstrip`의 기판 높이에는 구리가 포함되지 않습니다. 남은 구리의 유한 폭과
수치 해석의 외곽 영역을 따로 확인해야 합니다. 이 2D 모델은 유한 길이 절개부로 진입하거나
빠져나올 때의 전이를 계산하지 않습니다.

그 밖의 변형은 [형상 장](reference/geometry.ko.md)에서 찾으세요. 유한 3D 격자·개구 모델은
**총 정전용량 F**를 반환합니다. [전원·정전계 장](reference/power.ko.md)을 참고하고 그 결과를
단위 길이 C로 사용하지 마세요.

## 2. 확보한 자료에 맞는 유전체 선택

| 확보한 자료 | 모델 선택 | 결과를 쓰기 전 확인 |
|---|---|---|
| 한 주파수의 Dk와 Df | 광대역 모델을 이용한 [인과 모델 대체](locales/ko/pages/packages/sipi/datasheet_dielectric.md) | 그 한 점을 맞춘 것이며, 측정된 광대역 근거가 생기는 것은 아닙니다. |
| 여러 주파수의 Dk와 Df | [데이터시트 피팅](locales/ko/pages/packages/sipi/datasheet_dielectric.md) | `accepted`와 Dk/Df 오차를 확인합니다. 모델이 반환되어도 요청 허용오차를 만족하지 못할 수 있습니다. |
| 촘촘하게 측정한 유전율 | [고정 극점 Debye 피팅](locales/ko/pages/packages/sipi/dielectric_fit.md) | 잔차와 주파수 범위를 확인합니다. 표 보간도 주파수 영역에서 쓸 수 있지만 인과성은 보장되지 않습니다. |
| 방향별 재료 물성 | [주축 재료](locales/ko/pages/packages/sipi/principal_dielectrics.md) 또는 [텐서 Debye 모델](locales/ko/pages/packages/sipi/tensor_debye.md) | 값과 방향을 함께 지정합니다. 등방성 자료만으로 이방성을 정할 수는 없습니다. |

단일 주파수 계산에서는 템플릿의 상수 `tan_delta`로 그 주파수를 나타낼 수 있습니다.
펄스와 아이 계산에는 인과적인 광대역 재료를 고르고
[재료와 아이 예제](locales/ko/pages/packages/sipi/tutorials/18-materials-and-the-eye.md)를 확인하세요.
피팅 모델의 감쇠 전환 주파수가 측정으로 확인한 유효 범위를 뜻하지는 않습니다. Debye
시작 응답 엔진은 극점을 1~4개만 받지만 데이터시트 기본 구현에는 36개가 있습니다.
그 엔진의 입력을 준비할 때는 [극점 축소 안내](locales/ko/pages/packages/sipi/datasheet_dielectric.md#시간-영역-사용-pole-줄이기)에
따라 사용할 대역을 확인하세요.

## 3. 도체 손실 계산 방법 선택

전계 계산은 유전체 C/G와 외부 L을 줍니다. 도체 R과 내부 L에는 별도 모델과 수렴 평가가
필요합니다. C가 잘 일치하는 것만으로 도체 손실의 정확도를 확인할 수는 없습니다.

| 필요한 계산 | 시작할 문서 | 선택에 영향을 주는 조건 |
|---|---|---|
| 도체마다 표면 법칙 하나를 쓰는 고주파 손실 | [기본 패널 전류 저장 선로](locales/ko/pages/packages/sipi/default_line.md) | 아래 접지·열린 위와 옆, 두 접지·열린 옆, 또는 유한 귀환선과 모든 외곽 경계가 열린 조합을 지원합니다. 볼록성, 경계 여유, 상자 종횡비와 구적 검사도 적용됩니다. |
| 면마다 다른 거칠기 또는 금속 | [면별 계산 경로](locales/ko/pages/packages/sipi/default_line.md#버전-10-두-접지-사이의-면별-거칠기) | 버전 10은 옆 경계가 열린 두 접지 사이에서 패널 면별 법칙을 받습니다. 아래 접지 단면에는 별도의 [형상 면 패널 경로](locales/ko/pages/packages/sipi/shape_face_panel_line.md)와 그 제약이 있습니다. 매끈한 전체 선로와 거친 전체 선로의 결과를 평균하지 마세요. |
| DC 또는 유한 금속 내부의 전류 분포 | [도체 전류 확산](locales/ko/pages/packages/sipi/conductor_diffusion.md), 이후 [일치하는 부피 선로](locales/ko/pages/packages/sipi/volume_line.md) | 양의 주파수에서는 모든 금속 삼각형 변이 해당 위치의 표피 깊이보다 길지 않아야 합니다. 이는 필요한 해상도 조건이며 수렴 결과는 아닙니다. |
| 예전 저장 계산의 재현 또는 전문 방법 선택 | [명시적 전류 방법](locales/ko/pages/packages/sipi/method_line.md), [기존 선로 스키마](locales/ko/pages/packages/sipi/line_model.md) | P1 표면 전류 추출과 금속 내부 전류 확산은 서로 다른 계산입니다. 방법을 명시해야 하며, 패널 풀이가 거절되어도 자동으로 다른 방법을 쓰지 않습니다. |

[표면 손실 모델](locales/ko/pages/packages/sipi/conductor.md)은 양의 주파수, 유한 구리 두께,
지정 도체 치수 각각의 1/5 이하인 표피 깊이와 전도도 비율 조건을 요구합니다. DC 모델이
아닙니다. 표면 방법과 부피 방법 모두 세분 검사가 필요하며, 입력 검사를 통과했다고
실측 기판에 대한 정확도가 확인되는 것은 아닙니다.

거칠기는 측정 정의에 맞추어 고릅니다. [인과 Huray](locales/ko/pages/packages/sipi/roughness.md)에는
명시적 구 반지름·면적을, [Cannonball 매핑](locales/ko/pages/packages/sipi/cannonball.md)에는
10점 Rz를 줍니다. RMS 모델은 각각 명시된 주파수 영역 용도에 사용하세요. 이 지표들을
서로 바꾸어 넣을 수는 없습니다. 광대역 시간 응답에는 인과적인 유전체와 표면 법칙이 함께
필요합니다.

## 4. 결과를 읽고 근거 보존

[재료와 손실 예제](locales/ko/pages/packages/sipi/tutorials/03-materials-and-loss.md)에서 손실의
구분을 확인한 뒤 [기본 패널 선로 예제](locales/ko/pages/packages/sipi/default_line.md)로
재현 가능한 주파수 스윕을 저장하세요. 형상, 재료, 주파수와 도체 순서를 함께 보존합니다.
R [Ω/m], L [H/m], G [S/m], C [F/m]는 단위 길이 물리량이며 S에는 선로 길이와 포트
기준값도 영향을 줍니다.

설계값을 쓰기 전에 [정확도 읽기](locales/ko/pages/packages/sipi/tutorials/06-reading-accuracy.md)를
따라 메시·패널을 세분하고 외곽 영역을 넓히면서 실제 사용할 물리량을 확인하세요. 실패한
계산도 보존하고, 계산 완료와 요청 허용오차 충족을 구분합니다. 이어서
[설계와 공차](reference/design.ko.md), [네트워크](reference/networks.ko.md),
[시간 응답](reference/time.ko.md)으로 진행하세요.
