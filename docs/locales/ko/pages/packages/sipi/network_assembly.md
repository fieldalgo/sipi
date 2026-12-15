# 네트워크 조립 입력 저장

[English](../../../../../packages/sipi/network_assembly.md)

`NetworkAssemblyDocument`는 시작 구성 요소와 새 구성 요소를 잇는 연결 순서를
저장합니다. [이름 지정 배선과 이상적인 분기점](named_connections.md), 기존 선로
추출, 명시 네트워크 입력의 엄격한 계약을 재사용합니다.

```python
from sipi import NetworkAssemblyDocument, NetworkTransformDocument

frequency = [0, 1e9, 5e9, 10e9]
node = dict(kind='ideal-junction', frequency_hz=frequency,
            port_names=['input', 'output', 'branch'], reference_ohms=50)
stub = dict(kind='rlgc', frequency_hz=frequency,
            R=[[0]], L=[[250e-9]], G=[[0]], C=[[100e-12]],
            length_m=.01, reference_ohms=50, names=['stub'])
assembly = NetworkAssemblyDocument(node, connections=[
    dict(network=stub, ports=[['branch', 'near:stub']]),
])
loaded = NetworkTransformDocument(
    dict(kind='network-assembly', document=assembly.to_dict()),
    operations=[dict(kind='terminate-ports', loads={'far:stub': 'open'})],
)
result = NetworkTransformDocument.loads(loaded.dumps()).analyze()
# result.network: input/output ports with a 1 cm open shunt stub.
```

결과는 1 cm 개방 병렬 스텁이 달린 네트워크이며 포트는 `input`과 `output`입니다.

`NetworkAssemblyDocument.analyze()`는 `NetworkAssemblyResult`를 돌려줍니다.
조립한 `network`, 정확한 `input_json`, 입력 순서의 구성 요소 `source_networks`와
`extractions`를 담습니다.

## 계약

`sipi.network-assembly/1` 스키마의 필드는 schema·network·connections뿐입니다.
구성 요소는 기존 rlgc·인라인 touchstone·transmission-line·volume-line·[lumped-network](lumped_network.md)
[네트워크 입력](circuit_document.md), 또는 ideal-junction입니다. 분기점의 필드는
정확히 kind·frequency_hz·port_names·reference_ohms이며 두 개 이상의 고유 이름 배열이
필요합니다. 양의 실수 기준은 scalar 또는 포트별 배열이고 전체 배열로 저장합니다.
구성 요소 안에 조립이나 변환을 다시 넣지 못합니다. 파일 경로·URL·표현식·자동
기하 추정·재귀 계획은 없습니다.

connections는 1–32개 객체입니다. 각각 새 구성 요소 network와 비어 있지 않은
ports 배열을 요구합니다. 각 쌍은 `[current_port, new_component_port]`입니다. 선택 필드
port_names는 남은 출력 **전체**의 이름을 지정합니다. 포트를 두 쌍에서 재사용할
수 없고 매 연결 후 외부 포트가 하나 이상 남아야 합니다. 현재 포트는 앞선 모든
연결의 출력이므로 이미 소비한 이름을 재사용할 수 없습니다.

출력 순서는 현재 잔여 포트 다음 새 구성 요소의 잔여 포트입니다. 기본값을 포함한
전체 출력 이름 배열을 정규 JSON에 저장합니다. 기본 이름이 겹치면 명시해야 합니다.
이는 순서가 있는 네트워크 구성이지, 이름 자동 연결이나 전역 netlist 추론이 아닙니다.

주파수 배열과 각 연결 쌍의 양의 실수 기준 임피던스가 정확히 같아야 합니다.
자동 보간·기준 변경은 없습니다. 잘못된 배선·기준·최종 회로 포트는 메시 생성 전에
실패합니다. 명시 RLGC·Touchstone parsing은 수치 네트워크를 구성할 수 있습니다.
중복 JSON 키·미등록/누락 필드·미지원 버전·비유한 수치·bool 수치를 거부합니다.
입력은 복사하고 to_dict는 새 맵, frequency·z_ref는 읽기 전용 사본,
port_names는 최종 tuple입니다. 개발판은 정확한 커밋과 wheel hash도 기록하세요.

analyze는 호출마다 각 기하 구성 요소를 한 번 추출하고 기존 연결 솔버를 적용합니다.
결과에는 network·정규 input_json·source_networks tuple·extractions tuple이
있습니다. 순서는 시작 구성 요소 다음 각 추가 구성 요소입니다. 명시 네트워크와
분기점의 extraction은 None, 기하 입력은 원래 진단 결과입니다. 실패를 부분 조립
성공으로 바꾸거나 수치/모델 기준을 변경하지 않습니다.

CircuitDocument와 NetworkTransformDocument 모두
`{"kind":"network-assembly", "document":assembly.to_dict()}`를 받습니다.
조립 후 포트 축약·기준 변경을 하고 기존 회로로 구동할 수 있습니다. 반대로 조립
구성 요소로 변환 결과를 넣는 것은 지원하지 않습니다. 회로 결과 extraction에
조립 또는 조립을 포함한 변환 결과가 남습니다. 이전 판독기는 새 kind를 거부합니다.
기존 스키마 필드의 의미는 유지하며, 결과 영구 저장 형식이 아닌 입력 형식입니다.

## 버전 2: 기본 panel 선로

아래의 내부 `sipi.transmission-line/8`은 [`sipi.transmission-line/9`](default_line.md#버전-9-이름으로-고르는-복원-방법)일 수도 있습니다(`volume-p1-recovered`를 지정한 것 포함). 복원 설정은 저장 문서에 적히고 선로는 그대로 실행되어 선로 단독 결과와 비트 단위로 같습니다. 이전 버전은 /8처럼 /9도 거절합니다.

명시한 `sipi.network-assembly/2`는 버전 1과 필드가 같습니다. `transmission-line`
구성 요소는 [`sipi.transmission-line/8`](default_line.md) 문서도 받습니다. 정규화는
필드 해석 없이 선로의 방법과 panel 설정을 적고, 해석은 그 선로를 그대로 실행하므로
각 원본 네트워크가 선로 단독 결과와 비트 단위로 같습니다. 버전 1은 바뀌지 않으며
transmission-line/8 구성 요소를 거절합니다. 버전 2 조립은 `sipi.circuit/2`와
`sipi.network-transforms/3` 안에 넣을 수 있고, 이전 회로·변환은 이를 거절합니다.

## 버전 3: transmission-line/10

명시적 `sipi.network-assembly/3`는 중첩 [`sipi.transmission-line/10`](default_line.md#버전-10-두-접지-사이의-면별-거칠기)도 구성 요소로 받는 `sipi.network-assembly/2`입니다. 면별 stripline 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1·2는 `nested transmission-line/10 requires circuit/3, network-assembly/3, network-transforms/4, network-band/3 or line-length-design/4`로 /10을 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /10이 없는 버전 3 문서는 스키마 이름만 바뀐 버전 2 문서입니다.

## 버전 4: 비아

명시한 `sipi.network-assembly/4`는 버전 3(transmission-line/10 포함)에 비아 구성 요소
`{"kind": "via", "document": ...}`(문서는 [`sipi.via/1`](via.md) 또는
[`sipi.differential-via/1`](via_pair.md))도 받습니다. 포트는 `entry`, `exit`(단일) 또는
`entry_p`, `entry_n`, `exit_p`, `exit_n`(쌍)이며 기준 임피던스는 문서의 `reference_ohms`입니다.
해석 전 검사에서 비아를 모두 확인하며, 주파수가 `f_max`를 넘으면 메시 전에 비아의 규칙
그대로 거절합니다. 정규화는 비아 문서를 정규형으로 적습니다. 해석은 그 비아 문서를 그대로
실행하므로 원본 네트워크와 `extractions` 항목(`ViaResult` 또는 `DifferentialViaResult`)이
비아 단독 결과와 비트 단위로 같습니다.

<!-- example: not run, fragment; examples/sipi/via_channel.py runs the full channel -->
```python
channel = NetworkAssemblyDocument(line_near, schema='sipi.network-assembly/4', connections=[
    dict(network={'kind': 'via', 'document': via_document.to_dict()}, ports=[['far:signal', 'entry']]),
    dict(network=line_far, ports=[['exit', 'near:signal']]),
])
```

버전 1–3과 모든 회로·변환·대역·길이 설계 버전은 비아 구성 요소와 안에 넣은 버전 4 조립을
거절합니다(`nested via/1 requires network-assembly/4`). 그래서 그들이 받는 문서와 결과는
바뀌지 않습니다. `sipi.via/1`과 `sipi.differential-via/1`은 단독 저장 입력이기도 하며, 공통
실행은 네트워크와 비아의 `record()`를 돌려줍니다. 선로 + 비아 + 선로 채널(S21, 반사)과 결합
쌍 + 차동 비아(Sdd21, Scd21) 예는 `examples/sipi/via_channel.py`에 있습니다.

## 버전 5: 저장된 결과(network-result)

명시적 `sipi.network-assembly/5`는 `network-result` 네트워크도 읽는 `sipi.network-assembly/4`입니다. Touchstone 본문으로 된 저장 네트워크(`touchstone`: `text`, `ports`, `port_names`)와 그 출처(`provenance`: `node`, `definition_sha256`, `request_id`, 기록하며 형식만 확인)를 담습니다. `touchstone` 입력과 똑같이 읽으므로 같은 Touchstone 네트워크를 쓴 문서와 결과가 비트 단위로 같습니다. network-result는 시작 네트워크나 연결 네트워크가 될 수 있고, 비아는 버전 4처럼 받습니다. 비아는 조립 안에서만 다른 컨테이너에 들어갑니다. circuit/4·network-transforms/5·network-band/4는 network-assembly/4·/5를 중첩하지만, 비아 문서 자체는 network-assembly/4·/5만 받습니다. 버전 1–4는 `network-result requires circuit/4, network-assembly/5, network-transforms/5 or network-band/4`로 거절하므로 문서와 결과가 바뀌지 않습니다. [프로젝트 그래프](project_graph.md#결과-참조1단계)가 다른 노드의 현재 결과로 이 입력을 씁니다.

## 검증과 한계

저장형 개방/단락 스텁의 구동 전압·전류를 DC·1/4파장·1/2파장 해석해와 절대
1e-12로 비교합니다. 유한 복소 부하를 단 두 스텁 회로는 scikit-rf 2.2.0의
이상 선로·연결과 최대 절대 S 오차 1e-10으로 비교합니다. 교차 Touchstone 연결,
이름 지정, 사본, 32/33회 제한, 잘못된 메타데이터, 특이 해석, 정확 JSON 재현도
검사합니다. 두 기하 입력 종류 모두 parsing 메시 0번, 해석 시 구성 요소마다
메시 1번과 진단 보존을 확인합니다.

기존 모델의 조합 검증입니다. 이상적인 노드는 실제 접속부·비아·패드·3차원 스텁
전이의 기생 성분을 추가하지 않습니다. 기초 선로의 재료·준TEM 한계와 연결 조건수
검사를 유지합니다. 추가 실측 기판·시간영역·FEM 메시 수렴·새 플랫폼 검증을
주장하지 않습니다.

[변환](network_document.md) · [구동 회로](circuit_document.md)

## 버전 6: transmission-line/11

명시적 `sipi.network-assembly/6`는 중첩 [`sipi.transmission-line/11`](default_line.md#버전-11-마이크로스트립의-면별-거칠기)도 구성 요소로 받는 `sipi.network-assembly/5`(비아와 network-result 포함)입니다. 면별 마이크로스트립 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1 ~ 5는 `nested transmission-line/11 requires circuit/5, network-assembly/6, network-transforms/6, network-band/5 or line-length-design/5`로 /11을 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /11이 없는 버전 6 문서는 스키마 이름만 바뀐 버전 5 문서입니다.

## 버전 7: transmission-line/12

명시적 `sipi.network-assembly/7`은 중첩 [`sipi.transmission-line/12`](default_line.md#버전-12-마이크로스트립의-코너-멱-면-패널)도 구성 요소로 받는 `sipi.network-assembly/6`입니다. 코너 멱 패널의 면별 금속 마이크로스트립 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1 ~ 6은 `nested transmission-line/12 requires circuit/6, network-assembly/7, network-transforms/7, network-band/6 or line-length-design/6`로 /12를 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /12가 없는 버전 7 문서는 스키마 이름만 바뀐 버전 6 문서입니다.

## 버전 8: transmission-line/13

명시적 `sipi.network-assembly/8`은 구성 요소로 중첩 [`sipi.transmission-line/13`](default_line.md#버전-13-마이크로스트립의-세-단계-외삽)도 받는 `sipi.network-assembly/7`입니다. 세 단계 코너 멱 패널의 면별 금속 마이크로스트립 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1 ~ 7은 `nested transmission-line/13 requires circuit/7, network-assembly/8, network-transforms/8, network-band/7 or line-length-design/7`로 /13을 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /13이 없는 버전 8 문서는 스키마 이름만 바뀐 버전 7 문서입니다.

## 버전 9: transmission-line/14

명시적 `sipi.network-assembly/9`는 중첩 [`sipi.transmission-line/14`](default_line.md#버전-14-아래-접지면의-금속-구간)
(그리고 이 컨테이너가 중첩하는 경우 그것을 담은 `sipi.network-assembly/9`나
`sipi.network-transforms/9`)도 받는 `sipi.network-assembly/8`이며, 그대로 실행합니다. 버전 1~8은 계속
`nested transmission-line/14 requires circuit/8, network-assembly/9, network-transforms/9,
network-band/8 or line-length-design/8`로 /14를 거절하므로 저장된 문서와 결과가 바뀌지 않습니다.
