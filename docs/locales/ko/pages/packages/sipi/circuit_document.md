# 회로 계산 입력 저장

[English](../../../../../packages/sipi/circuit_document.md)

[저장형 네트워크 변환](network_document.md)을 `network-transform` 입력으로 사용할 수 있습니다.
[저장형 네트워크 조립](network_assembly.md)은 `network-assembly`로 받습니다.

[개요](overview.md) · [종단 회로](termination.md) · [Touchstone](touchstone.md)

`sipi.circuit_document.CircuitDocument`는 네트워크 정의·구동 조건·명시한 소스와
부하 임피던스를 strict `sipi.circuit/1` JSON으로 저장합니다. 기존 선로·종단
엔진을 실행하며 새 재료 모델·파일 I/O·네트워크 접속·UI를 추가하지 않습니다.

```python
from sipi.circuit_document import CircuitDocument

network = dict(kind='rlgc', frequency_hz=[0, 1e6, 1e9],
    R=[[10]], L=[[400e-9]], G=[[0]], C=[[100e-12]],
    length_m=1, reference_ohms=50, names=['signal'])
doc = CircuitDocument(network,
    excitation={'kind': 'sources', 'voltages': {'near:signal': 1}},
    terminations={'near:signal': 50, 'far:signal': 100})
restored = CircuitDocument.loads(doc.dumps())
result = restored.analyze()
```

DC에서는 1 V 소스와 총 160 Ω 직렬 회로입니다. 단자 전압은 `[0.6875, 0.625]` V,
네트워크 안쪽 방향 전류는 `[0.00625, -0.00625]` A,
`network_power[0]`은 0.000390625 W입니다.

## 스키마

최상위 필드는 정확히 `schema`, `network`, `excitation`, `terminations`입니다.
`schema`는 `"sipi.circuit/1"`입니다. 알 수 없는/누락된 필드, JSON 중복 키,
NaN/Infinity를 거부합니다. `from_dict`는 JSON 값만 받으며 Python complex,
NumPy 배열, 문자열이 아닌 객체 키는 거부합니다. 문자열 실행은 없습니다.
생성 시 입력을 스냅샷으로 복사하고 `to_dict()`는 새 복사본을 반환합니다.

`network`는 다음 중 하나이며 나머지 필드는 모두 필수입니다.

| `kind` | 나머지 필드 | 의미 |
|---|---|---|
| `rlgc` | `frequency_hz`, `R`, `L`, `G`, `C`, `length_m`, `reference_ohms`, `names` | 기존 균일 선로 API, 명시 도체 이름 배열, SI RLGC와 공통 실수 기준 임피던스 |
| `touchstone` | `text`, `ports`, `port_names` | 지원하는 single-ended S 본문, 양의 정수 포트 수와 파일 순서의 명시 이름 배열 |
| `transmission-line` | `document` | 스키마까지 포함한 [공유 메시 선로 문서](line_model.md), perfect/surface 도체 선택 명시 |
| `volume-line` | `document` | 스키마와 전체 메시 설정을 포함한 [동일 기하 금속·유전체 문서](volume_line.md) |
| `network-transform` | `document` | 조립 원본을 포함할 수 있는 [저장형 변환 순서](network_document.md) 전체 |
| `network-assembly` | `document` | 최종 포트 메타데이터가 있는 [저장형 명시 조립](network_assembly.md) 전체 |
| `lumped-network` | `document` | [수동 RLC 가지 입력](lumped_network.md) 전체, 기하 추출 없음 |

앞 두 종류는 주어진 네트워크 데이터입니다. 두 선로 종류는 형상·재료·주파수·길이·
기준 임피던스를 보존하고 `analyze()`에서 RLGC/S를 추출합니다. 기존 문서가
해결한 기본값을 저장합니다. 소스/부하 이름과 주파수 길이는 **메시 생성 전에**
검사하고 실제 추출된 포트 순서·주파수와도 일치해야 합니다.
입력 수락이 이후 물리 해석의 성공을 보장하지는 않습니다.

내부 `transmission-line`은 버전 1과 2를 모두 받습니다. 버전 2는
[명시 smooth/Hammerstad/causal-Huray 선택](roughness.md), 유전체 분산,
구형 돌기 파라미터와 해결된 메시 설정을 보존합니다. 바깥 스키마는
`sipi.circuit/1`을 유지하며 내부 버전을 낮추거나 거칠기를 주파수 독립 저항으로
바꾸지 않습니다. [부하가 있는 거친 선로 예제](../../../../../../examples/sipi/loaded_rough_line.py)는
분산 결합 선로와 복소 비정합 부하를 저장·복원하고 실제 입사 전압 기준
NEXT/FEXT를 계산합니다. 시간영역 최대 누화나 실측 쿠폰 정확도와는 구분합니다.

`excitation`은 정확히 두 형식 중 하나입니다.

- `{"kind":"sources", "voltages":{...}}`: 포트 이름→Thevenin peak 전압 V의
  비어 있지 않은 맵. 여러 소스와 영 입력을 지원합니다.
- `{"kind":"crosstalk", "aggressor":"...", "near_victim":"...", "far_victim":"..."}`:
  서로 다른 세 포트를 명시합니다. aggressor에 1 V peak 소스를 적용하며
  종단 계약의 실제 입사 전압 기준 NEXT/FEXT를 사용합니다.

`terminations`는 포트 이름→유한 수동 임피던스 Ω의 맵으로 빈 맵도 가능합니다.
미지정 포트는 각자의 기준 임피던스, 미지정 소스는 0입니다. 임피던스 0은
지원하지만 개방/무한대, 음의 저항, 결합 부하 행렬, 비선형 구동기, 자동 물리
쌍 지정은 미지원입니다.

각 값은 유한 실수 스칼라/길이 F 배열 또는 `{"real":..., "imag":...}`입니다.
후자의 두 성분은 모두 스칼라 또는 같은 길이 F 배열이어야 합니다.
bool·문자열·null은 수치가 아닙니다. 스칼라는 모든 주파수에 적용됩니다.
정규 저장 형식은 모든 값을 명시 real/imag 객체로 쓰며 언어별 복소 구문을
저장하지 않습니다.

## 버전 2: 기본 panel 선로

아래의 내부 `sipi.transmission-line/8`은 [`sipi.transmission-line/9`](default_line.md#버전-9-이름으로-고르는-복원-방법)일 수도 있습니다(`volume-p1-recovered`를 지정한 것 포함). 복원 설정은 저장 문서에 적히고 선로는 그대로 실행되어 선로 단독 결과와 비트 단위로 같습니다. 이전 버전은 /8처럼 /9도 거절합니다.

명시한 `sipi.circuit/2`는 버전 1과 필드가 같습니다. `transmission-line` 네트워크는
도체 전류가 기본으로 panel 방법인
[`sipi.transmission-line/8`](default_line.md) 문서도 받고, 이를 담은
[`sipi.network-assembly/2`](network_assembly.md)나
[`sipi.network-transforms/3`](network_document.md)도 받습니다. 정규화는 필드 해석
없이 선로의 `current_method`와 panel 방법일 때의 panel 설정을 저장 회로에 적습니다.
해석은 그 선로 문서를 그대로 실행하므로, 추출 네트워크·R/L/G/C·단자 응답은 같은
transmission-line/8을 단독으로 해석하고 그 네트워크를 종단한 결과와 비트 단위로 같습니다.

버전 1은 바뀌지 않으며, 내부 transmission-line/8·network-assembly/2·network-transforms/3을
`nested ... requires` 메시지로 계속 거절합니다. 버전 1 조립이나 버전 1·2 변환 안의
transmission-line/8도 마찬가지입니다.
transmission-line/8이 없는 버전 2 회로는 스키마 이름만 다른 버전 1 내용으로 정규화되고
결과도 같습니다. 선로 1–7은 두 버전 모두 받습니다.

<!-- example: not run, fragment, line8 is a transmission-line/8 document prepared as on the default-line page -->
```python
from sipi.circuit_document import CircuitDocument

circuit = CircuitDocument(dict(kind='transmission-line', document=line8.to_dict()),
    excitation={'kind': 'sources', 'voltages': {'near:signal': 1}},
    terminations={'far:signal': 100}, schema='sipi.circuit/2')
```

## 버전 3: transmission-line/10

명시적 `sipi.circuit/3`는 중첩 [`sipi.transmission-line/10`](default_line.md#버전-10-두-접지-사이의-면별-거칠기)도, 그것을 담은 [`sipi.network-assembly/3`](network_assembly.md)나 [`sipi.network-transforms/4`](network_document.md)도 받는 `sipi.circuit/2`입니다. 면별 stripline 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1·2는 `nested transmission-line/10 requires circuit/3, network-assembly/3, network-transforms/4, network-band/3 or line-length-design/4`로 /10을 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /10이 없는 버전 3 문서는 스키마 이름만 바뀐 버전 2 문서입니다.

## 버전 4: 저장된 결과(network-result)

명시적 `sipi.circuit/4`는 `network-result` 네트워크도 읽는 `sipi.circuit/3`입니다. Touchstone 본문으로 된 저장 네트워크(`touchstone`: `text`, `ports`, `port_names`)와 그 출처(`provenance`: `node`, `definition_sha256`, `request_id`, 기록하며 형식만 확인)를 담습니다. `touchstone` 입력과 똑같이 읽으므로 같은 Touchstone 네트워크를 쓴 문서와 결과가 비트 단위로 같습니다. network-assembly/4·/5와 network-transforms/5도 중첩합니다. 버전 1–3은 `network-result requires circuit/4, network-assembly/5, network-transforms/5 or network-band/4`로 거절하므로 문서와 결과가 바뀌지 않습니다. [프로젝트 그래프](project_graph.md#결과-참조1단계)가 다른 노드의 현재 결과로 이 입력을 씁니다.

## 실행과 출력

`from_dict(data)`와 `loads(text)`는 입력을 검사합니다. `dumps()`는 키를
정렬한 결정적 JSON, `to_dict()`는 복사본입니다. `analyze()`는 `CircuitResult`를
반환합니다.

- `input_json`: 계산에 사용한 정확한 정규 입력.
- `response`: `TerminatedNetwork`의 단자 V/I·파동·소스/부하·전력·잔차.
  기존 peak/DC 전력 정의를 유지합니다.
- `network`: response가 보존한 네트워크 스냅샷.
- `crosstalk`: 해당 구동 종류의 `Crosstalk`, 아니면 `None`.
- `extraction`: 형상 기반 선로 결과(RLGC·기존 진단 포함), network-transform이면 변환 결과,
  network-assembly이면 조립 결과, 나머지는 `None`. 원래 구성 요소의 진단도 내부에 남습니다.

메시·재료·표피 해상도·조건수·잔차 실패를 그대로 전달합니다. 부분 성공,
외삽·자동 모델 변경을 하지 않습니다. 이 계약은 **입력** 스키마이며 결과 저장
형식이 아닙니다. 같은 입력도 다른 엔진 버전에서 bitwise 동일하다는 보장은 없습니다.

## 검증과 재현

```sh
OPENPHYSICS_REQUIRE_CROSSCHECK=1 python -m pytest -q tests/sipi/test_circuit_document.py
python -m pytest -q tests/sipi/test_default_line_containers.py
python examples/sipi/circuit_document.py
```

DC 예제는 독립 직렬 저항 해석해와 상대 1e-10으로 비교합니다.
네 가지 경로의 JSON 복원 결과를 직접 API와 비교해 S 절대 차이 <=1e-12,
단자 V/I 상대 1e-10을 요구합니다. 비상호 4포트·불균등 기준 fixture의 NEXT/FEXT는
절대 차이 <=1e-12입니다. 복소 배열·다중 소스·복사 독립성·중복/미등록 필드·
메시 전 포트 검사·유한 금속 표피 해상도 거부 전파를 검사합니다.

버전 2 조합 시험은 세 거칠기 선택 각각을 소스/누화 구동과 조합합니다.
분산·메시 설정을 포함한 내부 입력 보존, S 절대 1e-12, 단자 V/I 상대 1e-10,
NEXT/FEXT 절대 1e-12를 요구합니다. 잘못된/버전 혼합 거칠기와 허용되지 않은
DC 표면 입력은 메시 생성 전에 거부해야 합니다.

2026-10-30 Linux, Python 3.12.14·NumPy 2.5.4·SciPy 1.18.1에서 회로 문서
57개 및 이를 포함한 SIPI·문서·참조 정책 관련 검사 648개가 skip 없이 통과했습니다.
부하가 있는 거친 선로 예제도 실행했습니다. 로컬 엔진 검증으로, 전체 저장소나
배포 검증을 뜻하지 않습니다.

직접 API 대조는 조합·직렬화 검증이며 독립 물리 정확도 검증이 아닙니다.
형상·주파수 한계와 해석해/참조 도구 검증은 연결된 각 엔진 계약을 따릅니다.
실측 일치·브라우저·portable 실행 검증을 뜻하지 않습니다.
[실행 예제](../../../../../../examples/sipi/circuit_document.py).

## 버전 5: transmission-line/11

명시적 `sipi.circuit/5`는 중첩 [`sipi.transmission-line/11`](default_line.md#버전-11-마이크로스트립의-면별-거칠기)도, 그것을 담은 [`sipi.network-assembly/6`](network_assembly.md)이나 [`sipi.network-transforms/6`](network_document.md)도 받는 `sipi.circuit/4`입니다. 면별 마이크로스트립 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1 ~ 4는 `nested transmission-line/11 requires circuit/5, network-assembly/6, network-transforms/6, network-band/5 or line-length-design/5`로 /11을 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /11이 없는 버전 5 문서는 스키마 이름만 바뀐 버전 4 문서입니다.

## 버전 6: transmission-line/12

명시적 `sipi.circuit/6`은 중첩 [`sipi.transmission-line/12`](default_line.md#버전-12-마이크로스트립의-코너-멱-면-패널)도, 그것을 담은 [`sipi.network-assembly/7`](network_assembly.md)이나 [`sipi.network-transforms/7`](network_document.md)도 받는 `sipi.circuit/5`입니다. 코너 멱 패널의 면별 금속 마이크로스트립 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1 ~ 5는 `nested transmission-line/12 requires circuit/6, network-assembly/7, network-transforms/7, network-band/6 or line-length-design/6`로 /12를 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /12가 없는 버전 6 문서는 스키마 이름만 바뀐 버전 5 문서입니다.

## 버전 7: transmission-line/13

명시적 `sipi.circuit/7`은 중첩 [`sipi.transmission-line/13`](default_line.md#버전-13-마이크로스트립의-세-단계-외삽)도, 그것을 담은 [`sipi.network-assembly/8`](network_assembly.md)이나 [`sipi.network-transforms/8`](network_document.md)도 받는 `sipi.circuit/6`입니다. 세 단계 코너 멱 패널의 면별 금속 마이크로스트립 선로는 그대로 실행되며 선로 단독 결과와 비트 단위로 같습니다. 버전 1 ~ 6은 `nested transmission-line/13 requires circuit/7, network-assembly/8, network-transforms/8, network-band/7 or line-length-design/7`로 /13을 계속 거절하므로, 저장 문서와 결과가 바뀌지 않습니다. /13이 없는 버전 7 문서는 스키마 이름만 바뀐 버전 6 문서입니다.

## 버전 8: transmission-line/14

명시적 `sipi.circuit/8`는 중첩 [`sipi.transmission-line/14`](default_line.md#버전-14-아래-접지면의-금속-구간)
(그리고 이 컨테이너가 중첩하는 경우 그것을 담은 `sipi.network-assembly/9`나
`sipi.network-transforms/9`)도 받는 `sipi.circuit/7`이며, 선로는 그대로 실행됩니다. 버전 1 – 7은 계속
`nested transmission-line/14 requires circuit/8, network-assembly/9, network-transforms/9,
network-band/8 or line-length-design/8`로 /14를 거절하므로 저장된 문서와 결과가 바뀌지 않습니다.
