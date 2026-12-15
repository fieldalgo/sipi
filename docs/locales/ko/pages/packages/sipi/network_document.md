# 네트워크 변환 순서 저장

[English](../../../../../packages/sipi/network_document.md)

명시적 [버전 2](saved_fixtures.md)에서 cascade·알려진 fixture 제거도 저장합니다.
아래 버전 1은 생성자 기본값이며 옛 정규 입력을 유지합니다.

`NetworkTransformDocument`는 원본 네트워크 입력 하나와 순서가 있는 기준 임피던스
변경·수동 부하 포트 축약을 저장합니다. 기존 선로 추출·네트워크 API로 계산하며
계산 순서를 저장하는 것이 새 물리를 추가하는 것은 아닙니다.

```python
from sipi import NetworkTransformDocument
source = dict(kind='rlgc', frequency_hz=[0, 1e9, 5e9],
              R=[[0]], L=[[250e-9]], G=[[0]], C=[[100e-12]],
              length_m=.01, reference_ohms=50, names=['trace'])
plan = NetworkTransformDocument(source, operations=[
    dict(kind='renormalize', reference_ohms=[75, 120]),
    dict(kind='terminate-ports', loads={'far:trace': 'open'}),
])
result = NetworkTransformDocument.loads(plan.dumps()).analyze()
# result.network has one port, near:trace, referenced to 75 ohms.
```

결과에는 기준 임피던스가 75 Ω인 포트 `near:trace` 하나가 남습니다.

엄격 스키마
`sipi.network-transforms/1`의 필드는 schema·network·operations뿐입니다.
원본은 기존 [회로 네트워크 입력](circuit_document.md)의 rlgc·인라인 touchstone·
transmission-line·volume-line·[lumped-network](lumped_network.md)·[network-assembly](network_assembly.md) 중 하나이며
전체 입력과 유효성 검사를 유지합니다.
변환 문서를 다시 원본으로 넣을 수 없습니다. 재귀 계획·파일 경로·URL·표현식·
네트워크 접근은 없습니다.

operations는 실행 순서대로 1–32개 객체를 담습니다.

| kind | 추가 필수 필드 | 의미 |
|---|---|---|
| renormalize | reference_ohms | 양의 실수 scalar 또는 현재 포트 수만큼의 배열; 저장 시 전체 배열로 정규화 |
| terminate-ports | loads | 현재 포트 이름과 개방·단락·유한 수동 임피던스의 비어 있지 않은 맵; 적어도 하나는 유지 |

개방·단락은 문자열 `"open"`·`"short"`입니다. 유한 부하는 실수 또는
`{"real":..., "imag":...}`이며 두 성분 모두 scalar이거나 모두 주파수 수 F의
배열이어야 합니다. 저장 JSON은 실수 부하도 두 성분을 명시합니다. 음의 저항은
거부하며 누락한 포트는 종단하지 않습니다. 각 앞선 단계 이후의 포트 이름과
기준 배열 크기를 검사하며 자동 재정렬·보간·모델 선택·포트 대응은 없습니다.

미등록·누락 필드, 중복 JSON 키, 비유한 값, bool 수치, 미지원 버전과 잘못된
중간 포트 선택은 오류입니다. 입력·접근자 결과는 복사하며 frequency와 최종 z_ref는 읽기 전용,
port_names는 최종 포트의 tuple입니다. to_dict는 새 맵을 반환합니다. parsing은
기하 메시 없이 입력 메타데이터를 검사합니다. 명시 RLGC·Touchstone의 기존 입력
검사는 수치 네트워크를 구성할 수 있습니다.

analyze는 원본을 한 번 추출한 뒤 기존 LineNetwork.renormalized와 terminate_ports를
순서대로 호출합니다. NetworkTransformResult는 network·source_network·정확한
input_json·extraction(원래 선로/조립 결과 또는 명시 네트워크이면 None)을 보존합니다.
특이 피드백·조건수·메시·재료 오류는 그대로 전달하며 부분 성공이나 단계 생략은 없습니다.

기존 CircuitDocument에서
`network={"kind":"network-transform", "document":plan.to_dict()}`로 연결합니다.
소스·부하 이름은 최종 포트를 가리키며 제거한 이름은 추출 전에 거부합니다.
CircuitResult.extraction은 변환 결과이며 그 extraction이 원래 선로/조립 결과를
보존합니다. 기존 회로 스키마의 의미는 유지합니다. 이전 판독기는 새 kind를
거부하므로 SIPI 버전을 함께 기록하세요.

test_network_document.py는 무손실 개방·단락 선로 반사, 서로 다른 기준값을 두
유효 순서로 변환한 결과, 독립적으로 구한 구동 전압·전류를 절대 <=1e-12로 검사합니다.
비상호 Touchstone·복소 부하·반복 기준 변경은 scikit-rf 2.2.0의 renormalize/connect와
절대 <=1e-10로 비교합니다. 두 기하 입력은 메시·추출 한 번, parsing은 메시 0번을
요구하며 복사·재현·예산·오류 입력·제거한 이름·해석 실패도 검사합니다.
조합 검증이며 기하 정확도·3D 비아/stub·시간영역·GUI·새 OS 검증을 추가하지 않습니다.

## 버전 3: 기본 panel 선로

아래의 내부 `sipi.transmission-line/8`은 [`sipi.transmission-line/9`](default_line.md#버전-9-이름으로-고르는-복원-방법)일 수도 있습니다(`volume-p1-recovered`를 지정한 것 포함). 복원 설정은 저장 문서에 적히고 선로는 그대로 실행되어 선로 단독 결과와 비트 단위로 같습니다. 이전 버전은 /8처럼 /9도 거절합니다.

명시한 `sipi.network-transforms/3`은 버전 2와 필드·연산이 같습니다. 기본 네트워크와
fixture는 [`sipi.transmission-line/8`](default_line.md) 문서도 받고, 기본 네트워크는
`sipi.network-assembly/2`일 수도 있습니다. 선로는 그대로 실행되므로 원본·fixture
네트워크가 선로 단독 결과와 비트 단위로 같습니다. 버전 1·2는 바뀌지 않으며 둘 다
거절합니다. `sipi.circuit/2`는 버전 3 변환을 받고 `sipi.circuit/1`은 거절합니다.

[포트 축약](port_reduction.md) · [기준 변경](network.md)

## 버전 4: transmission-line/10

명시적 `sipi.network-transforms/4`는 중첩 [`sipi.transmission-line/10`](default_line.md#버전-10-두-접지-사이의-면별-거칠기)도 입력이나 fixture로, 중첩 [`sipi.network-assembly/3`](network_assembly.md) 원본도 받는 `sipi.network-transforms/3`입니다. 면별 stripline 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1–3은 `nested transmission-line/10 requires circuit/3, network-assembly/3, network-transforms/4, network-band/3 or line-length-design/4`로 /10을 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /10이 없는 버전 4 문서는 스키마 이름만 바뀐 버전 3 문서입니다.

## 버전 5: 저장된 결과(network-result)

명시적 `sipi.network-transforms/5`는 `network-result` 네트워크도 읽는 `sipi.network-transforms/4`입니다. Touchstone 본문으로 된 저장 네트워크(`touchstone`: `text`, `ports`, `port_names`)와 그 출처(`provenance`: `node`, `definition_sha256`, `request_id`, 기록하며 형식만 확인)를 담습니다. `touchstone` 입력과 똑같이 읽으므로 같은 Touchstone 네트워크를 쓴 문서와 결과가 비트 단위로 같습니다. network-result는 원본이나 cascade/de-embedding fixture가 될 수 있고, network-assembly/4·/5도 중첩합니다. 버전 1–4는 `network-result requires circuit/4, network-assembly/5, network-transforms/5 or network-band/4`로 거절하므로 문서와 결과가 바뀌지 않습니다. [프로젝트 그래프](project_graph.md#결과-참조1단계)가 다른 노드의 현재 결과로 이 입력을 씁니다.

## 버전 6: transmission-line/11

명시적 `sipi.network-transforms/6`는 중첩 [`sipi.transmission-line/11`](default_line.md#버전-11-마이크로스트립의-면별-거칠기)를 입력이나 고정구로, [`sipi.network-assembly/6`](network_assembly.md)을 원천으로도 받는 `sipi.network-transforms/5`입니다. 면별 마이크로스트립 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1 ~ 5는 `nested transmission-line/11 requires circuit/5, network-assembly/6, network-transforms/6, network-band/5 or line-length-design/5`로 /11을 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /11이 없는 버전 6 문서는 스키마 이름만 바뀐 버전 5 문서입니다.

## 버전 7: transmission-line/12

명시적 `sipi.network-transforms/7`은 중첩 [`sipi.transmission-line/12`](default_line.md#버전-12-마이크로스트립의-코너-멱-면-패널)를 입력이나 고정구로, [`sipi.network-assembly/7`](network_assembly.md)을 원천으로도 받는 `sipi.network-transforms/6`입니다. 코너 멱 패널의 면별 금속 마이크로스트립 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1 ~ 6은 `nested transmission-line/12 requires circuit/6, network-assembly/7, network-transforms/7, network-band/6 or line-length-design/6`로 /12를 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /12가 없는 버전 7 문서는 스키마 이름만 바뀐 버전 6 문서입니다.

## 버전 8: transmission-line/13

명시적 `sipi.network-transforms/8`은 입력이나 픽스처로 중첩 [`sipi.transmission-line/13`](default_line.md#버전-13-마이크로스트립의-세-단계-외삽)도, 원천으로 중첩 [`sipi.network-assembly/8`](network_assembly.md)도 받는 `sipi.network-transforms/7`입니다. 세 단계 코너 멱 패널의 면별 금속 마이크로스트립 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1 ~ 7은 `nested transmission-line/13 requires circuit/7, network-assembly/8, network-transforms/8, network-band/7 or line-length-design/7`로 /13을 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /13이 없는 버전 8 문서는 스키마 이름만 바뀐 버전 7 문서입니다.

## 버전 9: transmission-line/14

명시적 `sipi.network-transforms/9`는 중첩 [`sipi.transmission-line/14`](default_line.md#버전-14-아래-접지면의-금속-구간)
(그리고 이 컨테이너가 중첩하는 경우 그것을 담은 `sipi.network-assembly/9`나
`sipi.network-transforms/9`)도 받는 `sipi.network-transforms/8`이며, 그대로 실행합니다. 버전 1~8은 계속
`nested transmission-line/14 requires circuit/8, network-assembly/9, network-transforms/9,
network-band/8 or line-length-design/8`로 /14를 거절하므로 저장된 문서와 결과가 바뀌지 않습니다.
