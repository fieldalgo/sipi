# 주파수 표본별 네트워크 대역 제한

[English](../../../../../packages/sipi/band.md) · [저장 실행](execution.md)

`NetworkBandDocument`는 네트워크와 `abs(S[output_port, input_port])` 제한을
저장합니다. 해당 power-wave 기준의 삽입·반사·누화·모드 변환을 검사하며,
나머지 포트는 네트워크의 기준 임피던스로 종단됩니다. 실제 부하를 연결한
전압 누화 비율과는 구분합니다.

```python
from sipi.band import NetworkBandDocument, db_to_magnitude
from sipi.lumped import LumpedNetworkDocument

network = dict(kind='lumped-network',
    document=LumpedNetworkDocument([0, 1e8, 2e8], resistance=25).to_dict())
plan = NetworkBandDocument(network, limits=[dict(
    name='insertion', input_port='near', output_port='far',
    frequency_hz=[0, 2e8], minimum=db_to_magnitude(-3), maximum=None)])
result = NetworkBandDocument.loads(plan.dumps()).analyze()
assert result.passed
assert result.to_dict()['coverage'] == 'frequency-samples-only'
```

`sipi.network-band/1`의 정확한 필드는 `schema`, `network`, `basis`, `limits`입니다.
입력 종류는 기존 `rlgc`, `touchstone`, `lumped-network`, `transmission-line`,
`volume-line`, `network-assembly`, `network-transform`이며 원래 문서와 물리 검증을
그대로 사용합니다. 파싱 중 기하 필드를 계산하지 않습니다. RLGC·집중소자
검증기는 작은 네트워크 계산을 수행할 수 있습니다.

`basis`는 `single-ended` 또는 명시적인 `mixed-mode` 변환입니다. 후자는 같은
기준 임피던스의 네 포트가 near+/near-/far+/far- 순서여야 합니다. 출력은
 d_near,d_far,c_near,c_far 순서이고 차동 기준은 2Z, 공통 기준은 Z/2입니다.
포트 이름의 철자로 물리적 배치를 추론하지 않으며 사용자가 순서를 지정해야 합니다.

제한은 1–64개이며 각 객체는 다음 필드만 갖습니다.

| 필드 | 의미 |
|---|---|
| `name` | 중복 없는 비어 있지 않은 한 줄 이름 |
| `input_port`, `output_port` | 선택한 기준의 기존 포트 이름 |
| `frequency_hz` | 입력 주파수 배열에 정확히 존재하는 오름차순 양 끝점 |
| `minimum`, `maximum` | 경계값을 포함하는 유한한 0 이상 선형 크기 제한 또는 null |

한쪽 이상의 제한이 필요하며 둘 다 있으면 minimum <= maximum이어야 합니다.
외부 네트워크용으로 1을 넘는 제한도 허용하지만 수동성을 인정한다는 뜻은 아닙니다.
양 끝점과 그 사이에 저장된 주파수만 선택합니다. 숨은 보간·외삽·자동 세분·연속
대역 최악값 계산은 하지 않으며 표본 사이 공진을 놓치지 않는다고 보장하지 않습니다.

`db_to_magnitude(dB)`는 10**(dB/20)을 계산하고 비유한 값이나 표현 불가능한
제한을 거부합니다. 삽입 손실 <=3dB는 **minimum** 10**(-3/20), 반사 손실 >=20dB는
반사 항의 **maximum** 10**(-20/20)을 지정합니다. 누화·모드 변환도 상한을
사용합니다. power-normalized S의 진폭 dB이며 서로 다른 기준 임피던스에서도
원시 전압 비율을 뜻하지 않습니다.

각 검사는 선택 주파수·크기·부호 있는 여유를 모두 보존합니다. 여유는
magnitude-minimum 또는 maximum-magnitude이고, 양쪽 제한이면 그중 작은 값입니다.
숨은 허용오차 없이 모든 여유가 0 이상일 때만 통과합니다. `failed_indices`는
선택 주파수 배열의 인덱스, `worst_index`는 최소 여유의 첫 인덱스입니다.
정확한 0은 유한한 크기로 보존하며 dB 바닥값으로 자르지 않습니다. 전체 여유는
모든 검사의 최솟값입니다. 0 상한은 수치 반올림 때문에 실패할 수 있으므로
필요한 수치 여유를 제한에 명시해야 합니다.

`assess_band(LineNetwork, limits)`는 기존 네트워크에 같은 검사를 적용합니다.
저장 결과는 원래 입력과 선택적 필드 추출도 보존합니다. 공통 실행은 유한한
검사 결과와 기준/포트 정보를 내보냅니다. `status='complete'`는 계산 완료이며
제한 만족 여부는 별도 `result.passed`입니다. 제한 위반은 솔버 실패가 아닙니다.

25Ω 직렬저항(50Ω 기준 S21=.8, S11=.2), 방향이 다른 S 항, 0과 경계값,
명시 혼합 모드, 조립·변환·Touchstone 재생, 실제 필드 입력 연결을 검증합니다.
정합 무왜곡 선로는 exp(-alpha*length) 및 독립 scikit-rf 2.2.0
`DefinedGammaZ0`와 1e-10 기준으로 대조합니다. 새 필드 이산화는 없으며 기존
메시·외곽·재료·실측 유효범위 제한이 유지됩니다.

```sh
python -m pytest -q tests/sipi/test_band.py tests/sipi/test_network_document.py tests/sipi/test_network_assembly.py tests/sipi/test_lumped_network.py tests/sipi/test_execution.py
```

[선로 길이 경계 역산](length_design.md)은 여러 표본별 제한을 균일 RLGC 길이 탐색에 적용합니다.

## 버전 2: 기본 panel 선로

아래의 내부 `sipi.transmission-line/8`은 [`sipi.transmission-line/9`](default_line.md#버전-9-이름으로-고르는-복원-방법)일 수도 있습니다(`volume-p1-recovered`를 지정한 것 포함). 복원 설정은 저장 문서에 적히고 선로는 그대로 실행되어 선로 단독 결과와 비트 단위로 같습니다. 이전 버전은 /8처럼 /9도 거절합니다.

명시한 `sipi.network-band/2`는 버전 1과 필드가 같습니다. 원본 네트워크로
[`sipi.transmission-line/8`](default_line.md) 문서나, 이를 담은
[`sipi.network-assembly/2`](network_assembly.md)·[`sipi.network-transforms/3`](network_document.md)도
받습니다. 선로는 그대로 실행되므로 평가 네트워크와 모든 표본 검사가 선로 단독 해석과
비트 단위로 같습니다. 버전 1은 바뀌지 않으며 이 중첩 스키마들을 `nested ... requires`
메시지로 거절합니다.

## 버전 3: transmission-line/10

명시적 `sipi.network-band/3`는 중첩 [`sipi.transmission-line/10`](default_line.md#버전-10-두-접지-사이의-면별-거칠기)도, 그것을 담은 `sipi.network-assembly/3`나 `sipi.network-transforms/4`도 받는 `sipi.network-band/2`입니다. 면별 stripline 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1·2는 `nested transmission-line/10 requires circuit/3, network-assembly/3, network-transforms/4, network-band/3 or line-length-design/4`로 /10을 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /10이 없는 버전 3 문서는 스키마 이름만 바뀐 버전 2 문서입니다.

## 버전 4: 저장된 결과(network-result)

명시적 `sipi.network-band/4`는 `network-result` 네트워크도 읽는 `sipi.network-band/3`입니다. Touchstone 본문으로 된 저장 네트워크(`touchstone`: `text`, `ports`, `port_names`)와 그 출처(`provenance`: `node`, `definition_sha256`, `request_id`, 기록하며 형식만 확인)를 담습니다. `touchstone` 입력과 똑같이 읽으므로 같은 Touchstone 네트워크를 쓴 문서와 결과가 비트 단위로 같습니다. network-assembly/4·/5와 network-transforms/5도 중첩합니다. 버전 1–3은 `network-result requires circuit/4, network-assembly/5, network-transforms/5 or network-band/4`로 거절하므로 문서와 결과가 바뀌지 않습니다. [프로젝트 그래프](project_graph.md#결과-참조1단계)가 다른 노드의 현재 결과로 이 입력을 씁니다.

## 버전 5: transmission-line/11

명시적 `sipi.network-band/5`는 중첩 [`sipi.transmission-line/11`](default_line.md#버전-11-마이크로스트립의-면별-거칠기)도, 그것을 담은 `sipi.network-assembly/6`이나 `sipi.network-transforms/6`도 받는 `sipi.network-band/4`입니다. 면별 마이크로스트립 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1 ~ 4는 `nested transmission-line/11 requires circuit/5, network-assembly/6, network-transforms/6, network-band/5 or line-length-design/5`로 /11을 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /11이 없는 버전 5 문서는 스키마 이름만 바뀐 버전 4 문서입니다.

## 버전 6: transmission-line/12

명시적 `sipi.network-band/6`는 중첩 [`sipi.transmission-line/12`](default_line.md#버전-12-마이크로스트립의-코너-멱-면-패널)도, 그것을 담은 `sipi.network-assembly/7`이나 `sipi.network-transforms/7`도 받는 `sipi.network-band/5`입니다. 코너 멱 패널의 면별 금속 마이크로스트립 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1 ~ 5는 `nested transmission-line/12 requires circuit/6, network-assembly/7, network-transforms/7, network-band/6 or line-length-design/6`로 /12를 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /12가 없는 버전 6 문서는 스키마 이름만 바뀐 버전 5 문서입니다.

## 버전 7: transmission-line/13

명시적 `sipi.network-band/7`는 중첩 [`sipi.transmission-line/13`](default_line.md#버전-13-마이크로스트립의-세-단계-외삽)도, 그것을 담은 `sipi.network-assembly/8`이나 `sipi.network-transforms/8`도 받는 `sipi.network-band/6`입니다. 세 단계 코너 멱 패널의 면별 금속 마이크로스트립 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1 ~ 6은 `nested transmission-line/13 requires circuit/7, network-assembly/8, network-transforms/8, network-band/7 or line-length-design/7`로 /13을 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /13이 없는 버전 7 문서는 스키마 이름만 바뀐 버전 6 문서입니다.

## 버전 8: transmission-line/14

명시적 `sipi.network-band/8`는 중첩 [`sipi.transmission-line/14`](default_line.md#버전-14-아래-접지면의-금속-구간)
(그리고 이 컨테이너가 중첩하는 경우 그것을 담은 `sipi.network-assembly/9`나
`sipi.network-transforms/9`)도 받는 `sipi.network-band/7`이며, 선로는 그대로 실행됩니다. 버전 1 – 7은 계속
`nested transmission-line/14 requires circuit/8, network-assembly/9, network-transforms/9,
network-band/8 or line-length-design/8`로 /14를 거절하므로 저장된 문서와 결과가 바뀌지 않습니다.
