# 단면에서 추출한 선로의 길이 경계 역산

[English](../../../../../packages/sipi/extracted_length.md) · [길이 경계](length_design.md) · [면별 금속 선로](face_line.md)

`sipi.line-length-design/2`는 저장된 단면 선로를 기존 표본 대역 길이 역산에
연결합니다. 선언한 전체 주파수에서 한 번 추출하고 R/L/G/C를 고정한 채 길이만
바꿉니다. line/1–5의 `transmission-line` 또는 volume-line/1의 `volume-line`
source를 받으며 내부 선로의 `length_m`는 0이어야 합니다. 기본 버전 1의 명시적
RLGC 입력 계약은 그대로 유지합니다.

```python
from sipi import CrossSectionDocument, stripline
from sipi.line_model import TransmissionLineDocument
from sipi.length_design import LineLengthDesignDocument

cross = CrossSectionDocument(stripline(width=.5e-3, plane_spacing=1e-3,
    thickness=35e-6, eps_r=4., tan_delta=.02, box_width=4e-3),
    mesh=dict(edge_size=2.5e-6, far_size=.1e-3, grade=.05))
line = TransmissionLineDocument(cross, [1e9, 2e9], materials={},
    conductor=dict(kind='perfect'), length=0.)
plan = LineLengthDesignDocument(dict(kind='transmission-line', document=line.to_dict()),
    limits=[dict(name='insertion', input_port='near:signal', output_port='far:signal',
                 frequency_hz=[1e9, 2e9], minimum=.7, maximum=None)],
    bounds=[0., 2.], tolerance=1e-5, max_evaluations=32,
    schema='sipi.line-length-design/2')
result = LineLengthDesignDocument.loads(plan.dumps()).solve()
assert result.feasible.passed and not result.infeasible.passed
assert result.infeasible_length_m-result.feasible_length_m <= 1e-5
ledger = result.to_dict()['source_evaluation']
assert ledger['field_extractions'] == 1
assert ledger['evaluations'] == 1+len(result.history) <= 32
assert ledger['resolved_network']['length_m'] == 0.
```

예제는 완전도체와 유전체 손실을 사용합니다. 표면·경계별·면별 금속 및 체적 도체
입력은 원래의 표피 깊이·재료·메시·flux·지원 주파수 조건을 유지합니다.
정규화는 필드를 풀지 않습니다. 주파수 순서·도체/포트 이름·공통 실수 기준
임피던스를 보존하며 각 길이의 네트워크를 만든 뒤 필요하면 혼합 모드로 변환합니다.

저장 예산 3–10000회는 **추출 작업 시도 1회와 모든 길이 네트워크 평가 시도**를
포함하며 실패한 시도도 셉니다. 추출 작업 하나에는 여러 내부 필드 계산이 포함될
수 있어 이 예산이 내부 계산 횟수·시간·메모리 제한을 뜻하지는 않습니다.
`execute_saved` 호출자 예산은 추출 전에 검사합니다. 중간점과 최종 양 끝점에서
필드를 다시 풀지 않습니다.

성공 결과의 `source_evaluation`은 `phase='complete'`, `field_extractions`,
`length_evaluations`, 총 `evaluations`와 완전한 RLGC source인
`resolved_network`를 분리된 사본으로 보존합니다. 원래 기하·재료는 정규 입력에,
Python 결과에는 `extraction`도 남습니다. resolved source는 버전 1로 재생할 수
있습니다. 이 스냅샷은 표본 행렬의 재현 근거이며 필드 수렴 근거를 대신하지 않습니다.

실패하면 `LengthGoalError.source_evaluation`과 공통 실행 오류에 같은 기록을
남기며 phase는 `extraction`, `network`, `bracket`, `budget`, `resolution`
중 하나입니다. 추출 실패에는 가짜 resolved 모델을 만들지 않습니다. 이후 실패에는
추출 행렬·완료 이력·해당 시 실패 길이·원래 예외 종류를 보존하며 미완성 구간을
수락된 결과로 내보내지 않습니다. 버전 1 결과/오류 형식은 이 추가 기록 없이 유지합니다.

하한 만족·상한 위반 구간만 받으며 모든 제한은 명시한 주파수 표본에 적용됩니다.
이분법은 경계 하나를 찾을 뿐 전역 최대·단조성·연속 대역·실측 정확도·제조 수율을
보장하지 않습니다. 원래 필드 입력의 메시·외곽 수렴 검증은 별도로 필요하며 길이
대수를 반복해도 추출 정확도가 높아지는 것은 아닙니다.

관련 검증은 실제 단일 면별 금속·결합 혼합 모드·체적 추출, 요청당 1회 추출,
resolved 재생, 엄격한 내부 입력, 예산·실패 기록을 포함합니다. 독립 scikit-rf
2.2.0의 양 끝점 S와 절대 차이 1e−10 이내이며 독립 스칼라 근은 폭 1e−5m 이하의
수락 구간 안에 있습니다. 이는 같은 추출 행렬을 사용한 네트워크 역산 검증이고
행렬의 물리 정확도 검증은 아닙니다. 기존 무왜곡 해석해와 필드 수렴 검증도 유지합니다.

```sh
python -m pytest -q tests/sipi/test_extracted_length_design.py tests/sipi/test_length_design.py tests/sipi/test_band.py tests/sipi/test_execution.py
```

## 버전 3: 기본 panel 선로

아래의 내부 `sipi.transmission-line/8`은 [`sipi.transmission-line/9`](default_line.md#버전-9-이름으로-고르는-복원-방법)일 수도 있습니다(`volume-p1-recovered`를 지정한 것 포함). 복원 설정은 저장 문서에 적히고 선로는 그대로 실행되어 선로 단독 결과와 비트 단위로 같습니다. 이전 버전은 /8처럼 /9도 거절합니다.

명시한 `sipi.line-length-design/3`은 길이 0 원본으로
[`sipi.transmission-line/8`](default_line.md) 문서도 받는 버전 2입니다. 대역은
`sipi.network-band/2`로 정규화됩니다. 선로는 그대로 한 번 추출되므로 해결된 R/L/G/C가
선로 단독 해석과 비트 단위로 같고, 길이 구간은 그 RLGC로 실행한 버전 1과 같습니다.
버전 2는 바뀌지 않으며 transmission-line/8을 `nested transmission-line/8 requires ...`로
거절합니다.

```sh
python -m pytest -q tests/sipi/test_default_line_containers.py
```

## 버전 4: transmission-line/10

명시적 `sipi.line-length-design/4`는 중첩 [`sipi.transmission-line/10`](default_line.md#버전-10-두-접지-사이의-면별-거칠기)를 길이 0 원본으로도 받아 한 번 추출하는 `sipi.line-length-design/3`입니다. 면별 stripline 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 2·3은 `nested transmission-line/10 requires circuit/3, network-assembly/3, network-transforms/4, network-band/3 or line-length-design/4`로 /10을 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /10이 없는 버전 4 문서는 스키마 이름만 바뀐 버전 3 문서입니다.

## 버전 5: transmission-line/11

명시적 `sipi.line-length-design/5`는 중첩 [`sipi.transmission-line/11`](default_line.md#버전-11-마이크로스트립의-면별-거칠기)도 길이 0 원천으로 받는 `sipi.line-length-design/4`입니다. 원천은 한 번 추출하고 `sipi.network-band/5`로 검사합니다. 면별 마이크로스트립 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 2 ~ 4는 `nested transmission-line/11 requires circuit/5, network-assembly/6, network-transforms/6, network-band/5 or line-length-design/5`로 /11을 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /11이 없는 버전 5 문서는 스키마 이름만 바뀐 버전 4 문서입니다.

## 버전 6: transmission-line/12

명시적 `sipi.line-length-design/6`은 중첩 [`sipi.transmission-line/12`](default_line.md#버전-12-마이크로스트립의-코너-멱-면-패널)도 길이 0 원천으로 받는 `sipi.line-length-design/5`입니다. 원천은 한 번 추출하고 `sipi.network-band/6`으로 검사합니다. 코너 멱 패널의 면별 금속 마이크로스트립 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 2 ~ 5는 `nested transmission-line/12 requires circuit/6, network-assembly/7, network-transforms/7, network-band/6 or line-length-design/6`로 /12를 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /12가 없는 버전 6 문서는 스키마 이름만 바뀐 버전 5 문서입니다.

## 버전 7: transmission-line/13

명시적 `sipi.line-length-design/7`은 길이 0인 원천으로 중첩 [`sipi.transmission-line/13`](default_line.md#버전-13-마이크로스트립의-세-단계-외삽)도 받는 `sipi.line-length-design/6`이며, 그 선로는 한 번 추출되고 `sipi.network-band/7`로 검증됩니다. 세 단계 코너 멱 패널의 면별 금속 마이크로스트립 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 2 ~ 6은 `nested transmission-line/13 requires circuit/7, network-assembly/8, network-transforms/8, network-band/7 or line-length-design/7`로 /13을 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /13이 없는 버전 7 문서는 스키마 이름만 바뀐 버전 6 문서입니다.

## 버전 8: transmission-line/14

명시적 `sipi.line-length-design/8`는 중첩 [`sipi.transmission-line/14`](default_line.md#버전-14-아래-접지면의-금속-구간)
(그리고 이 컨테이너가 중첩하는 경우 그것을 담은 `sipi.network-assembly/9`나
`sipi.network-transforms/9`)도 받는 `sipi.line-length-design/7`이며, 그 선로는 그대로 실행됩니다. 버전 1 – 7는 계속
`nested transmission-line/14 requires circuit/8, network-assembly/9, network-transforms/9,
network-band/8 or line-length-design/8`로 /14를 거절하므로 저장된 문서와 결과가 바뀌지 않습니다.
