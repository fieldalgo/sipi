# 임피던스 공차 분석

[뒷면 접지판 없는 비대칭 coplanar 쌍](asymmetric_unbacked_coplanar.md)은 유한 접지 기준과 위·아래 공기 외곽을 각각 보존합니다.

[평면 코팅 비대칭 코플래너 쌍](asymmetric_coated_coplanar.md)은 독립 신호·접지 금속과 코팅·상부 공기 치수를 보존합니다.

[두 유전체 비대칭 매립 코플래너 쌍](asymmetric_layered_coplanar_stripline.md)은 두 폭 피치와 전체 적층 두께를 별도 재료 영역에 연결합니다.

[비대칭 매립 코플래너 쌍](asymmetric_coplanar_stripline.md)은 독립 신호 금속·명시 유한 접지와 두 폭 피치 계약을 사용합니다.

[비대칭 coplanar 쌍](asymmetric_coplanar.md)은 유한 접지 치수와 독립 신호 두께를 보존합니다.

[두 유전체 비대칭 쌍](asymmetric_layered_stripline.md)은 고정 피치와 전체 접지면 간격을 함께 유지합니다.

[비대칭 매립 쌍](asymmetric_stripline.md)은 독립 폭·두께·윗폭과 전방 임피던스·고정 피치를 보존합니다.

[유손실 공차](line_study.md)는 같은 표본 입력으로 Re(Zc) 또는 감쇠량을 평가하고 실패 행을 보존합니다.

[두 유전체 매립 coplanar 선로](layered_coplanar_stripline.md)는 층별 재료와 고정 pitch·전체 높이 공차를 함께 지원합니다.

[매립 coplanar 단일·차동 선로](coplanar_stripline.md)는 두 접지면 사이의 유한 측면 접지와 공차·고정 pitch 역산을 지원합니다.

[세 유전체 broadside 쌍](layered_broadside.md)은 아래·도체 사이·위 유전체를 보존하고 저장 공차·역산에서 `z_diff_forward`를 사용합니다.

[English](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/study.md) | **한국어**

[개요](https://github.com/fieldalgo/sipi/blob/main/docs/locales/ko/pages/packages/sipi/overview.md) · [임피던스 역산](https://github.com/fieldalgo/sipi/blob/main/docs/locales/ko/pages/packages/sipi/design.md)

`sipi.study.ImpedanceStudyDocument`는 템플릿의 명시 변수를 샘플링해 단일선 또는
대칭 차동 임피던스, 또는 명시적 [전방 전류 쌍 임피던스](asymmetric_pair.md)를 계산합니다. sweep·corners·독립 균등분포·상관 정규분포를
지원하며 실패 표본을 삭제하거나 다시 추출해 통계를 만들지 않습니다.

```python
from sipi.study import ImpedanceStudyDocument

plan = ImpedanceStudyDocument('coupled_microstrip',
    dict(width=.4e-3, gap=.3e-3, substrate_height=.5e-3, eps_r=4,
         thickness=0, air_height=1e-3, box_width=4e-3),
    sampling=dict(kind='sweep', count=3,
                  variables=[dict(name='width', lower=.35e-3, upper=.45e-3)]),
    quantity='z_diff', fixed_pitch_m=.7e-3,
    mesh=dict(edge_size=.1e-3, far_size=.4e-3, grade=.3))
restored = ImpedanceStudyDocument.loads(plan.dumps())
result = restored.analyze()
```

각 행은 선폭·계산한 간격·저장 단면·Zdiff 또는 오류를 보존합니다.

## 입력 저장·샘플링 계약

strict `sipi.impedance-study/1`의 필드는 정확히 `schema`, `template`,
`parameters`, `sampling`, `quantity`, `mesh`, `fixed_pitch_m`입니다.
`from_dict`, `loads`, `to_dict`, `dumps`로 검사·복사·저장합니다.
미등록/누락 필드, JSON 중복 키, NaN/Infinity, bool 수치와 잘못된 형상을 거부합니다.
`sipi.impedance-study/2`는 같은 필드에 필수 `fixed_plane_spacing_m`(null 또는 양의 길이)을
추가합니다. 이 제약을 사용하지 않는 기존 생성기는 계속 v1을 출력하고 v1은 새 필드를
거부합니다. 읽은 v2는 제약이 null이어도 v2를 유지합니다. 미등록 버전은 거부합니다.
템플릿은 `microstrip`, `stripline`, `coupled_microstrip`, `asymmetric_coupled_microstrip`, `asymmetric_coupled_stripline`, `asymmetric_coupled_layered_stripline`, `asymmetric_coupled_layered_coplanar_stripline`, `asymmetric_coupled_grounded_coplanar`, `asymmetric_coupled_coated_grounded_coplanar`·`asymmetric_coupled_coplanar_stripline`, `grounded_coplanar`,
`coplanar_stripline`, `coupled_coplanar_stripline`, `layered_coplanar_stripline`, `coupled_layered_coplanar_stripline`, `coated_microstrip`, `offset_stripline`, `coupled_stripline`, `broadside_stripline`
및 `coupled_grounded_coplanar`, `layered_stripline`, `coupled_layered_stripline`, `layered_broadside_stripline`
및 `coupled_coated_microstrip`, `coated_grounded_coplanar`,
`coupled_coated_grounded_coplanar`, `unbacked_coplanar`,
`coupled_unbacked_coplanar`, `coated_unbacked_coplanar`,
`coupled_coated_unbacked_coplanar`, `conformal_coated_microstrip`,
`coupled_conformal_coated_microstrip`,
`conformal_coated_grounded_coplanar`, `coupled_conformal_coated_grounded_coplanar`,
`conformal_coated_unbacked_coplanar`, `coupled_conformal_coated_unbacked_coplanar` 총 36종입니다. 기존 SI 입력을 따르며 모든 템플릿 기본값과 nominal에서
해결한 메시 설정을 저장합니다. 자동 크기의 `None`은 기존 템플릿 규칙을 유지하므로
다른 치수가 바뀌면 상자 크기도 바뀔 수 있습니다. 고정하려면 공기·상자 치수를
명시하세요. 버전 1–4는 v1 기본 상자를, [버전 5](#v2-기본-상자버전-5)는 v2 상자를 만듭니다.

`quantity`는 `coupled_microstrip`, `coupled_stripline`, `coupled_coplanar_stripline`, `coupled_layered_coplanar_stripline`, `broadside_stripline`,
`coupled_grounded_coplanar`, `coupled_layered_stripline`, `coupled_coated_microstrip`,
`coupled_coated_grounded_coplanar`, `coupled_unbacked_coplanar`, `coupled_coated_unbacked_coplanar`, `coupled_conformal_coated_microstrip`, `coupled_conformal_coated_grounded_coplanar`,
`coupled_conformal_coated_unbacked_coplanar`에서 `z_diff` 또는 명시적인 `z_diff_forward`입니다.
`asymmetric_coupled_microstrip`·`asymmetric_coupled_stripline`·`asymmetric_coupled_layered_stripline`, `asymmetric_coupled_layered_coplanar_stripline`·`asymmetric_coupled_grounded_coplanar`, `asymmetric_coupled_coated_grounded_coplanar`·`asymmetric_coupled_coplanar_stripline`·`layered_broadside_stripline`은 `z_diff_forward`만, 단일 신호 템플릿은 `z0`만 받습니다. 기존 스키마 필드·입력 의미를 유지하며 지원
템플릿 이름을 확장합니다. 이전 판독기는 새 이름을 거부하므로 입력과 함께 SIPI 버전을 기록하세요.
독립 변수는 템플릿 매개변수 이름 1–8개를 중복 없이 지정하고 나열 순서를 유지합니다.

| `sampling.kind` | `kind` 외 필수 필드 | 변수 필드 |
|---|---|---|
| `sweep` | `variables`, `count` | `name`, `lower`, `upper`; 변수 하나 |
| `corners` | `variables` | `name`, `lower`, `upper`; 2^D개 모든 모서리 |
| `uniform` | `variables`, `count`, `seed` | `name`, `lower`, `upper`; 독립 균등분포 |
| `normal` | `variables`, `count`, `seed`, `correlation` | `name`, `mean`, `std`; std > 0 |

경계는 유한하며 lower < upper입니다. 유한 범위의 모든 모서리 형상을 메시 전에
검사합니다. count는 정수 2–10000, seed는 정수 0–2^32-1입니다.
NumPy `Generator(PCG64(seed))`를 사용합니다. 정규분포는 **비유계**이며 clipping,
거부 재추출·절단을 하지 않습니다. 물리적으로 잘못된 평균/표본은 해석 시 오류 행으로
남깁니다.

상관행렬은 유한 D×D 대칭 양의 준정부호이며 대각이 1입니다. 대칭·대각·원소범위·
음의 고윳값 roundoff 허용은 절대 1e-12이고 비대칭 roundoff는 평균합니다.
허용된 [-1e-12,0] 고윳값만 대칭 제곱근 계산에서 0으로 놓습니다.
더 큰 음의 고윳값은 거부합니다. 완전 상관/역상관도 지원합니다.
표본은 `mean + (standard_normal @ sqrt(correlation).T) * std`입니다.
분포의 상관을 지정하는 것이며 유한 표본의 경험적 상관이 정확히 같지는 않습니다.
결과와 함께 엔진·NumPy 버전을 기록하세요. seed만으로 버전 간 bitwise 동일을
보장하지 않습니다.

`samples()`는 독립 변수 순서의 읽기 전용 `(count,D)` 복사 배열,
`sample_parameters()`는 파생값을 포함한 전체 템플릿 인수의 새 맵 목록입니다.
이 두 메서드는 FEM을 실행하지 않습니다.

## 고정 피치

비대칭 쌍에는 [두 폭으로 계산하는 중심 거리 규칙](asymmetric_pitch.md)을 적용합니다.
아래 같은 폭 쌍의 기존 규칙은 그대로입니다.

`fixed_pitch_m`은 `None` 또는 coupled_microstrip·coupled_stripline·coupled_coplanar_stripline·coupled_layered_coplanar_stripline·coupled_grounded_coplanar·coupled_layered_stripline·coupled_coated_microstrip·coupled_coated_grounded_coplanar·coupled_unbacked_coplanar·coupled_coated_unbacked_coplanar·coupled_conformal_coated_microstrip·coupled_conformal_coated_grounded_coplanar·coupled_conformal_coated_unbacked_coplanar의 양의 수평 중심 간 거리입니다.
독립 변수에 width가 있어야 하고 gap을 독립적으로 샘플링할 수 없습니다.
nominal width+gap이 pitch와 상대 1e-12 이내로 같아야 합니다.
각 행의 `gap=pitch-width`로 두 선의 중심 위치를 유지합니다. 사다리꼴은 기존
템플릿의 바닥 선폭을 기준으로 합니다. 유한 범위 모서리에서 gap<=0이면 생성 시
거부하고, 정규 표본에서 발생하면 오류 행으로 보존합니다. 통계 상관 매개변수가
아니라 결정적 형상 제약입니다.

`coupled_grounded_coplanar`와 코팅·무후면접지·균일/두 유전체 매립 coplanar 버전에서 고정되는 것은 **신호선** 중심뿐입니다. 외측 접지는
각 행의 `ground_gap`을 유지하도록 신호선 가장자리와 함께 움직이며 위치가 고정되지
않습니다. [차동 coplanar 치수](coupled_coplanar.md)를 참조하세요.

`broadside_stripline`의 `gap`은 금속 표면 사이 수직 간격이고 `offset`은 부호 있는
수평 변위입니다. 각각 직접 샘플링하며 `fixed_pitch_m`은 거부합니다. 양의 도체
두께와 접지면 이격 등 기존 템플릿의 형상 제약을 그대로 적용합니다.

[2유전체 stripline](layered_stripline.md)은 위아래 재료·높이를 분리합니다. 한쪽
유전율의 샘플링이 다른 쪽 값을 바꾸지 않습니다. `upper_height`는 금속 두께를
포함하며 유계 표본의 모든 모서리에서 구리 위 이격이 양수여야 합니다.
잘못된 정규 표본은 오류 행으로 보존합니다.

## 전체 접지면 간격 고정(v2)

`fixed_plane_spacing_m`은 `asymmetric_coupled_layered_stripline`, `asymmetric_coupled_layered_coplanar_stripline`, `layered_stripline`, `coupled_layered_stripline`,
`layered_coplanar_stripline`, `coupled_layered_coplanar_stripline`에서
지원합니다. `lower_height`, `upper_height` 중 정확히 하나를 독립 변수로 지정하면
다른 높이는 전체 간격에서 표본 높이를 뺀 값입니다. nominal 높이의 합은 지정
간격과 상대 1e-12 이내로 같아야 합니다. 두 높이 동시 지정·높이 미지정·지원하지
않는 템플릿은 거부하며 null이면 제약을 적용하지 않습니다.

```python
plan = ImpedanceStudyDocument('layered_stripline',
    dict(width=.5e-3, lower_height=.4e-3, upper_height=.6e-3,
         lower_eps_r=2, upper_eps_r=6, thickness=.035e-3),
    quantity='z0', fixed_plane_spacing_m=1e-3,
    sampling=dict(kind='sweep', count=3,
                  variables=[dict(name='lower_height', lower=.3e-3, upper=.7e-3)]))
saved = plan.dumps()  # sipi.impedance-study/2
```

위 높이는 구리를 포함하므로 `thickness`보다 커야 합니다. 다른 높이를 유도한 뒤
유계 영역의 모든 모서리를 검사합니다. 음의 유도 높이 등 잘못된 정규 표본은
표본값·유도값을 포함한 실패 행으로 보존합니다. 결정적 형상 제약이며 상관행렬에
새 독립 변수를 추가하는 의미가 아닙니다. 차동쌍에서 폭도 샘플링하면 수평 고정
피치와 함께 적용할 수 있습니다. `samples()`는 독립 변수만, `sample_parameters()`와
결과 행은 유도값까지 포함한 형상을 반환합니다.

## v2 기본 상자(버전 5)

`ImpedanceStudyDocument(..., box_rule='v2')`는 `sipi.impedance-study/5`를 씁니다.
nominal 단면, nominal에서 해결한 메시, 모든 표본을 [v2 기본 상자](design.md)로 만들고
`box_rule: "v2"`를 기록합니다. 자동 `box_width`·`air_height`·`lower_air_height`는 `null`로
남으므로, 각 표본은 `sipi.templates.box_rule('v2')` 안에서 템플릿을 직접 부를 때처럼 자기 치수의
v2 상자를 받습니다. 버전 5는 버전 1–4의 모든 선택을 받습니다. `fixed_plane_spacing_m`는 항상
있고(쓰지 않으면 `null`), `material_evaluation`과 `material_variables`는 줄 때만 있습니다.
`material_variables`에는 여전히 `material_evaluation`이 필요합니다. `material_variables`가 있으면
버전 4처럼 각 행이 표본 `material_evaluation_json`을 유지합니다.

기본값 `box_rule='v1'`은 버전 1–4를 이전과 똑같이 쓰며, 이 버전들은 계속 v1 상자를 만듭니다.
생성자와 읽기 모두 호출자의 `sipi.templates.box_rule` 문맥을 따르지 않습니다. `box_rule: "v2"`가
없는 버전 5 문서와 `box_rule` 필드가 있는 버전 1–4 문서는 거부합니다.

연구를 중첩하는 문서(corner 연구, line-quantity 설계·연구, panel·shape·FEM-shape·two-ground 문서,
yield 문서)는 자기 버전을 그대로 두고 중첩된 버전 5를 받아 그 행을 v2 상자로 만듭니다. 선로 원천에는
여전히 `material_evaluation`이 필요합니다. 버전 5 이전 SIPI는 이런 중첩 연구를 지원하지 않는
impedance-study 스키마로 거부하며, 다른 상자로 다시 만들지 않습니다. 스트립라인 계열은 두 규칙의 상자가
같으므로 스키마와 `box_rule`만 다릅니다. v2 nominal 메시는 측정한 단면에서 점이 약 5–100 % 늘고
([설계 문서](design.md) 참고), 표본마다 그만큼 비용이 듭니다.

```python
plan = ImpedanceStudyDocument('microstrip',
    dict(width=.4e-3, substrate_height=.5e-3, eps_r=4.),
    sampling=dict(kind='sweep', count=3,
                  variables=[dict(name='width', lower=.3e-3, upper=.5e-3)]),
    quantity='z0', box_rule='v2')
plan.to_dict()['schema'], plan.to_dict()['box_rule']   # 'sipi.impedance-study/5', 'v2'
```

## 계산·실패·통계

`analyze(max_evaluations=128)`은 정수 2–10000의 명시 계산 예산을 첫 해석 전에
검사합니다. 계획 표본 수가 더 크면 `ValueError`이며 표본 수를 조용히 줄이지
않습니다. 형상만 분석하는 행은 저장된 nominal 설정으로 각자의 메시를 만듭니다.
명시 재료를 쓰는 행은 한 호출 안에서 직전의 동일 단면 문서에 대한 메시와
진공 정전용량을 재사용합니다. 문서가 달라지면 그 항목을 교체하고, 다음 호출은
빈 상태에서 시작합니다. 앞 행이 실패했어도 각 행의 현재 재료를 다시 검증하고
재료 전계를 다시 계산합니다. 재사용은 계획 표본 예산·순서·실패 집계를 바꾸지
않으며, 각 행의 메시 수렴을 뜻하지 않습니다.
`ImpedanceStudy`는 `input_json`, `quantity`, 불변 `rows`, `failed`, `summary`를
보존합니다. `StudyRow`에는 index·읽기 전용 parameters·생성 성공 시 저장된
CrossSectionDocument·임피던스 Ω 또는 None·error_type/error가 있습니다.
해석 실패에도 정상 입력 문서를 보존하고 형상 생성 실패는 문서가 없습니다.
인터럽트를 성공 행으로 바꾸지 않습니다.

하나라도 실패하면 `summary=None`입니다. 모두 성공하면 표본 최소·최대·평균,
표본 표준편차(ddof=1), 5/95백분위(NumPy linear 보간)를 읽기 전용 맵으로
반환합니다. sweep/corners의 통계는 확률분포가 아닌 기술 통계입니다.
표본 극값·분위수는 **보증 제조 공차·수율·연속 영역 최악값이 아닙니다**.

각 행의 자동 메시 세분 검사는 없습니다. 작은 임피던스 차이에 의존하기 전에
관련 형상별 메시·외곽 수렴을 확인하세요. 기존 준정적 단면에 도체 손실·주파수
네트워크·비선형 재료·full-wave 물리를 추가하지 않습니다. JSON은 입력 계약이며
새 결과 저장 스키마가 아닙니다. UI/CLI 연결은 Python API와 별개입니다.

## 검증

```sh
OPENBLAS_NUM_THREADS=1 PYTHONPATH=src python -m pytest -q tests/sipi/test_study.py tests/sipi/test_stripline_studies.py
python examples/sipi/tolerance_study.py
```

sweep/corners 끝점·순서, uniform 범위, seed/JSON 재현을 검사합니다.
고정 피치 상대 1e-12, 완전 역상관 정규화 절대 차이 1e-12를 요구합니다.
상관 정규분포 10000개에서 각 표준화 평균 오차 <=6/sqrt(N), 정규화 공분산과
목표 상관행렬의 최대 절대 차이 <=0.08입니다. 독립 scipy.stats.multivariate_normal
표본도 같은 해석 moment 기준을 적용하고, 두 표본 집합 모두 각 주변분포의
정규 CDF KS 통계량 <0.03을 요구합니다. 통계 검증이며 재료 물리 검증이 아닙니다.

실제 단일선·차동 각각 두 점의 FEM 결과는 저장 입력 직접 해석과 상대 1e-10
이내입니다. 조합·재현 검증이며 독립 정확도 주장과 구분합니다. invalid normal
형상의 무재추출 보존, 해석 오류, budget, 잘못된 JSON·상관/shape/seed도 검사합니다.
기존 단면 해석 기준과 수렴 한계를 유지합니다.
[실행 예제](https://github.com/fieldalgo/sipi/blob/main/examples/sipi/tolerance_study.py).

추가한 스트립라인 3종은 네 샘플링 방식 모두 JSON 저장·복원을 검사합니다.
균일 유전체에서 형상을 고정하고 상대 유전율을 1에서 4로 바꾸면 임피던스가 절반이
되는 해석적 관계를 실제 FEM 분석에서 상대 1e-9 이내로 요구합니다. 재료 스케일링과
분석 연결 검증이며 절대 형상 정확도나 메시 수렴을 입증하지 않습니다.

[지정 주파수 재료 공차·역산](material_impedance.md)은 스칼라·주축 재료 지정을 기하와 함께 보존합니다.

[재료 파라미터 공차 분석(v4)](material_variables.md)은 명시한 재료 모델 항목의 변동을 지원합니다.
