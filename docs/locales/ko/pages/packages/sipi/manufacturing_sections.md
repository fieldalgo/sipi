# 사다리꼴 도체와 평탄 코팅

[English](../../../../../packages/sipi/manufacturing_sections.md)

[두 기판층 unbacked coplanar 단면](layered_unbacked_coplanar.md)은 아래 접지면 없이 유한 접지와 독립적인 상부·하부 공기를 유지합니다.

[두 기판층 grounded coplanar 단면](layered_grounded_coplanar.md)은 단일·같은 쌍·비대칭 신호선 옆에 유한 측면 접지를 유지합니다.

[두 기판층 비대칭 표면선로쌍](asymmetric_layered_microstrip.md)은 두 기판층 위에서 구리 치수를 각각 독립적으로 유지합니다.

[두 기판층 표면 선로](layered_microstrip.md)는 각각 따로 지정한 두 유전체층 위에 단일 구리 또는 같은 쌍의 구리를 놓습니다.

[두 유전체 매립 코플래너 선로](layered_coplanar_stripline.md)는 층별 재료를 유지하고 고정 피치와 적층 높이 공차를 함께 씁니다.

[매립 코플래너 단일·차동 선로](coplanar_stripline.md)는 유한 측면 접지, 저장된 연구와 고정 피치 임피던스 목표를 포함합니다.

[세 층 broadside 쌍](layered_broadside.md)은 아래·간격·위 유전체를 각각 유지하고 저장된 연구와 목표에서 `z_diff_forward`를 씁니다.

[코플래너 법선 두께 막](conformal_coplanar.md)은 아래 접지면이 있거나 없는 유한 접지를 덮습니다.

[법선 두께 코팅](conformal_coating.md)은 단일선·쌍 단면, 저장된 연구와 목표를 지원합니다.

[코팅된 unbacked coplanar 단면](coated_unbacked.md)은 저장된 연구와 목표를 지원합니다.

[unbacked coplanar 단면](unbacked_coplanar.md)도 저장된 연구와 목표를 지원합니다.

[평탄 코팅 코플래너 단면](coated_coplanar.md)은 JSON, 연구와 목표를 지원합니다.

[평탄 코팅 쌍 트레이스](coated_pair.md)도 저장된 연구와 폭 목표를 지원합니다.

[개요](overview.md) · [템플릿·JSON](design.md)

`Trace(..., top_width=...)`는 등가 직사각형 폭이 아니라 **중앙 정렬 사다리꼴**을
기술합니다. `width`는 아래 폭, `top_width`는 위 폭, `x`는 공통 중심, `y`는 바닥,
`thickness`는 수직 높이이며 모두 m 단위입니다. 위 폭은 유한한 양수여야 하며,
위와 아래 중 어느 쪽이 더 넓어도 됩니다. 두께 0인 트레이스는 두 폭이 같아야만 합니다.
`top_width=None`은 기존 직사각형 동작을 모두 유지합니다. 접지 트레이스도 사다리꼴로 만들 수 있습니다.

```python
from sipi import CrossSectionDocument, microstrip
from sipi.templates import coated_microstrip

bare = microstrip(width=0.6e-3, top_width=0.4e-3, thickness=0.1e-3,
                  substrate_height=1e-3, eps_r=4)
coated = coated_microstrip(width=0.6e-3, top_width=0.4e-3, thickness=0.1e-3,
                          substrate_height=1e-3, eps_r=4,
                          coating_height=0.2e-3, coating_eps_r=3.5,
                          coating_tan_delta=0.02)
document = CrossSectionDocument(coated)
restored = CrossSectionDocument.loads(document.dumps())
parameters = restored.analyze()
```

원래의 템플릿 함수 네 개는 신호 도체에 선택적 `top_width`를 받습니다. 결합 쌍의 `gap`과
코플래너 간격은 **아래 모서리** 기준입니다. 위를 넓히면 실제 간격이 줄거나 겹칠 수 있으며,
겹침은 메시 전에 거부합니다. 코플래너 템플릿의 접지는 직사각형으로 남습니다. 상자 폭
기본값은 원래의 아래 폭 공식을 유지하므로, 위 폭에 더 넓은 공간이 필요하면 상자를
명시적으로 넓히세요. 직접 만든 `CrossSection`은 이런 중앙 정렬 트레이스와 수평층의
겹치지 않는 임의 조합을 받습니다.
`x0`/`x1`은 여전히 아래 면의 끝점이고, `xmin`/`xmax`는 전체 수평 범위입니다.

`coated_microstrip`은 `sipi.templates`에서 쓸 수 있습니다. `coating_height`는
기판 위 평탄한 코팅 표면의 높이로 **도체 두께를 포함**하며, 그 두께보다 커야 합니다.
코팅은 도체 옆과 위 공간을 채우고, 그 위에 별도의 공기층이 있습니다. `coating_eps_r>=1`,
`coating_tan_delta>=0`과 일반 기판 손실 탄젠트는 서로 별개입니다. 다른
표면 템플릿 인자의 뜻은 같습니다. 이것은 평탄 충전 모델이며, 법선 두께 코팅, 국소
레지스트 포켓, 메니스커스나 임의 마스크가 아닙니다.

## 형상과 메시

층과 도체의 아래·위 면이 영역을 수평 구간으로 나눕니다. 각 구간 안에서 곧은 도체 면이
정확한 유전체 다각형의 경계가 됩니다. 공유하는 층 선분은 구속하고, 재료는 구간별로
배정합니다. 도체는 재료 경계면을 가로지르는 곳을 포함해 유전체 안의 구멍입니다.
두께가 0인 띠는 구속된 선분으로 남습니다. 실제 다각형까지의 거리가 메시 크기 변화를
정하고 도체 경계 절점을 식별합니다. 배치 검사는 겹치는 bounding box를 거부하는 대신
실제로 겹치는 수직 구간을 쓰므로, 서로 떨어진 사다리꼴을 담은 bounding box가 겹쳐도
거부하지 않습니다.

모든 트레이스가 직사각형이면, 위 폭을 명시적으로 같게 준 경우를 포함해 원래의
직사각형 분할을 그대로 씁니다. 사다리꼴의 기본 메시 특징에는 두 면의 폭과 실제
트레이스 간 거리가 포함되며, 기존의 양의 두께/10 상한도 유지됩니다. 명시한 메시 설정은 뜻이 같습니다.
얇은 층, 좁은 간격, 큰 경사와 작은 위 폭은 비용이 클 수 있습니다.
메시 생성기 실패는 직사각형 모델로 대체하지 않고 그대로 전파합니다.
설계마다 edge/far/grade 세분과 영역 절단을 확인하세요.

실행 가능한 [코팅 트레이스 예제](../../../../../../examples/sipi/coated_trace.py)는
입력을 저장·복원하고 처음 메시와 절반 메시를 비교합니다.

## JSON 버전

- `sipi.cross-section/1`은 바뀌지 않았습니다. 트레이스 필드는
  `{name,x,width,y,thickness,ground}`입니다. v1에서 알 수 없는 `top_width`는 거부합니다.
- `sipi.cross-section/2`는 **모든** 트레이스에 **필수** `top_width`를 더하며,
  직사각형 항목은 아래·위 폭을 같게 씁니다. 다른 필드와 SI 단위는
  바뀌지 않습니다. null, 불리언 또는 빠진 위 폭은 거부합니다.
- 문서를 만들 때 어떤 트레이스라도 두 폭이 다르면 v2만 출력하고,
  직사각형 모델은 계속 v1을 출력합니다. v2를 읽은 뒤 그 문서를 dump하면
  v2가 유지됩니다. 두 버전 모두 엄격한 중복·알 수 없는 필드 거부,
  유한 수 검증과 입력 스냅숏 복사를 유지합니다.
- 코팅은 일반 층을 쓰므로 추가 스키마 필드가 필요 없습니다. v1만 아는 기존
  소비자는 사다리꼴 v2 문서를 거부해야 하며, 조용히 평탄화하면 안 됩니다.

## 검증

`tests/sipi/test_manufacturing_sections.py`는 다음 수락 기준을 고정합니다:
직사각형 극한의 절점·삼각형·C가 정확히 같음, 정확한 유전체 면적 상대
1e-12, 도체 안이나 유전체 경계면을 가로지르는 요소 없음, 올바른
신호 태그, 얇은 띠 공존, 위·아래 반사와 세 설정을 모두
절반으로 했을 때의 임피던스 변화 <=0.5%, 균질 C/C0=eps_r가 1e-9 이내, 사다리꼴
정전용량이 안팎으로 겹친 좁은·넓은 직사각형 도체 사이에 있음. eps_r=1 코팅은
코팅 없는 영역 값을 0.5% 이내로 재현하고, 코팅 유전율을 키우면
C가 늘고 Z가 줄어듭니다.

처음 15개 검사가 Linux, Python 3.12.14, NumPy 2.5.4, SciPy 1.18.1에서 통과했습니다.
0.6/0.3 mm 면, 두께 0.4 mm, 2 mm 접지면 간격, eps_r=4인 균질 스트립라인에서
Z는 edge 5 um, far 0.25 mm, grade 0.15에서 48.12452옴,
셋을 모두 절반으로 한 뒤 48.18408옴, 위·아래 폭을 바꾸었을 때 48.18417옴이었습니다.
따라서 메시 변화는 0.124%, 반사 차이는 0.00018%였습니다. 공기와 같은
코팅은 93.28491옴, 그 경계면이 없을 때는 93.28555옴이었습니다. 이는 특정 사례이며
보편적인 오차 한계가 아닙니다.

기존의 시험 전용 BSD scikit-fem **12.0.2**는 eps_r=4/6 경계면을 가로지르는
비대칭 사다리꼴 도체 두 개에 대해 같은 P1 메시를 독립적으로 조립하고 풉니다.
정전용량 비교 기준은 상대 1e-9입니다. 무손실 관측값은 7.46e-15였고,
유전 손실이 있는 복소 C 관측값은 1.39e-14였습니다.
이 같은 이산화 검사는 알고리즘의 증거이지 수렴 증명이 아닙니다.
필수 CI는 기존 galerkin 비교 extra로 기준 도구를 설치합니다.
로컬 시험은 도구가 없으면 건너뛰며, `OPENPHYSICS_REQUIRE_CROSSCHECK=1`이면 건너뛰지 않습니다.
새 런타임 의존성은 없습니다. 기존 물리 기준값과 golden 값은 그대로입니다.

```bash
OPENPHYSICS_REQUIRE_CROSSCHECK=1 OPENBLAS_NUM_THREADS=1 \
  python -m pytest -q tests/sipi/test_manufacturing_sections.py
```

이 모델은 임의 다각형, 어긋난 위 면, 둥근 모서리, 도체 손실, 주파수 분산,
제조 분포나 웹사이트 지원을 더하지 않습니다.

[이후의 다각형·국소 마스크·JSON v3 지원](polygon_sections.md)은 별도의 계약과 검증을 가집니다. 위의 기존 제조 검증은 원래 범위와 측정값을 유지합니다.

- [두 기판층 평탄 코팅 표면 선로](layered_coated_microstrip.md).

- [두 기판층 평탄 코팅 coplanar 단면](layered_coated_coplanar.md).

별도의 다각형 막 계약은 [두 기판층 위 법선 두께 코팅](layered_conformal_microstrip.md)을 참조하세요.

유한 측면 접지와 명시적인 아래 접지면·하부 공기 경계는 [법선 두께 코팅 두 기판층 coplanar 단면](layered_conformal_coplanar.md)을 참조하세요.

아래·위 폭과 구리 두께를 각각 지정하는 경우는 [세 유전체 속 비대칭 broadside 도체](asymmetric_broadside.md)를 참조하세요.

위·아래 폭과 식각 면을 각각 지정하는 경우는 [사다리꼴 broadside 도체](tapered_broadside.md)를 참조하세요.

네 개의 명시적 유전체층과 움직일 수 있는 간격 재료 경계는 [간격 안에 경계면이 있는 broadside](split_gap_broadside.md)를 참조하세요.

독립적인 유전체층 세 개를 가진 dual stripline의 신호층 하나는 [dual stripline](dual_stripline.md)을 참조하세요.

내층 기준면의 잘라 낸 부분을 통해 더 깊은 기준면을 기준으로 하는 트레이스는 [잘라 낸 내층 기준면 위의 마이크로스트립](cutout_reference_microstrip.md)을 참조하세요.

보드 가장자리나 한쪽 접지 동박은 [한쪽 측면 접지가 있는 grounded coplanar 선로](one_sided_coplanar.md)를 참조하세요.
