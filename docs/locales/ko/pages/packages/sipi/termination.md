# 종단 네트워크와 주파수 누화

[English](../../../../../packages/sipi/termination.md)

[혼합 단자 경계](mixed_termination.md)는 이상 전압원·단락 포트와 개방·전류원 포트를 한 번의 풀이에서 함께 다룹니다.

[Norton 소스와 개방 단자](norton_termination.md)는 유한한 병렬 어드미턴스로 모든 포트의 전압·전류를 따로 보존합니다.

[수동 포트 축약](port_reduction.md)은 따로 명시적 개방·단락 부하를 지원하고
남긴 포트의 S 파라미터를 돌려줍니다.

[개요](overview.md) · [선로 네트워크](network.md)

`terminate_network`는 이름을 명시한 Thevenin 소스와 유한한 수동 소스/부하 임피던스를 연결한
`LineNetwork`의 단자 전압과 전류를 풉니다. `loaded_crosstalk`는 같은 해로 주파수에 따른
NEXT와 FEXT를 구합니다. 둘 다 `sipi.termination`의 Python API이며, UI나 JSON 인터페이스를
뜻하지 않습니다.

```python
from sipi import rlgc_network
from sipi.termination import terminate_network

network = rlgc_network([0, 1e6, 1e9], R=[[10]], L=[[400e-9]],
                       G=[[0]], C=[[100e-12]], length=1)
response = terminate_network(network, source_voltages={'near:1': 1},
                             terminations={'near:1': 50, 'far:1': 100})
# DC: 10 ohm line + 50 ohm source + 100 ohm load.
# response.voltage[0] = [110/160, 100/160] V
# response.current[0] = [1/160, -1/160] A, into the network at both ends.
```

## 입력·출력 계약

- 네트워크는 유한한 S와 양의 실수이며 주파수에 무관한 기준 임피던스를 씁니다. 단일 종단이든
  혼합 모드든 됩니다. 부하는 주어진 기저에서 서로 독립입니다. 모드 부하가 물리 단자 부하를
  자동으로 나타내지는 않습니다.
- `source_voltages`는 명시적 포트 이름에서 유한한 복소 스칼라 또는 길이 F 배열(V)로 가는
  비어 있지 않은 매핑입니다. 여러 소스를 동시에 줄 수 있습니다. 지정하지 않은 소스는 0입니다.
  여기가 전혀 없는 경우도 유효합니다.
- `terminations`는 포트 이름에서 유한한 복소 스칼라 또는 길이 F 배열(Ω)로 가는 매핑입니다.
  실수부는 >=0이어야 합니다. 빠진 포트는 소스 포트를 포함해 자신의 `z_ref`를 씁니다. 0은
  단락/이상 전압원입니다. 무한대·개방 회로, 음의 저항, 결합된 부하 행렬은 지원하지 않습니다.
- 불리언·문자열로 된 수, 모르는 이름, 잘못된 배열 모양, 유한하지 않은 입력은 거절합니다.
  주파수 값과 순서는 네트워크에서 가져옵니다.
- 결과는 네트워크와 입력 배열을 복사한 읽기 전용 사본으로 보존합니다. `a`, `b`, `voltage`,
  `current`, `source_voltages`, `terminations`의 모양은 `(F, ports)`이고
  `condition_number`, `kvl_residual`, `wave_residual`의 모양은 `(F,)`입니다.
  `frequency`, `port_names`, `basis`는 푼 네트워크를 나타냅니다.
- 전압·전류는 exp(+j omega t) 관례의 첨두값 페이저이며, 전류는 네트워크 **안쪽**을 향합니다.
  DC에서 항목은 일정한 복소 진폭을 나타내며, 물리적인 DC 입력은 실수여야 합니다. 평균 전력은
  DC에서 Re(V I*), 양의 주파수에서 Re(V I*)/2를 씁니다. 그래서 DC 저항의 소비 전력이 절반으로
  줄지 않습니다.
- `network_power`, `termination_power`, `source_power`는 읽기 전용 `(F,)` 배열(W)입니다.
  소스 전력은 네트워크 전력과 모든 소스/부하 임피던스의 소비 전력을 더한 값과 같습니다. 무효
  전력은 보고하지 않습니다. 외부에서 준 임의의 S는 능동일 수 있습니다. 음의 네트워크 전력을
  잘라내거나 수동성의 증거로 보지 않습니다. 전력 계산이 넘치면 그 속성에 접근할 때
  `ValueError`를 냅니다.

## 방정식과 실패 검사

실수 기준 R에서 b=S a, V=sqrt(R)(a+b), I=(a-b)/sqrt(R)입니다.
Thevenin 소스는 Vs=V+Zt I를 따릅니다. 따라서

```text
Gamma = (Zt-R)/(Zt+R)
a_source = sqrt(R) Vs/(Zt+R)
(I - diag(Gamma) S) a = a_source
```

구현은 주파수마다 이 계를 풉니다. 2-노름 조건수는 <=1e12여야 합니다. 특이하거나 조건이
나쁘거나 유한하지 않은 계는 `ValueError`를 내며, 부분 해는 돌려주지 않습니다. 보고하는 정규화
잔차는 Vs-V-Zt I와 a-Gamma b-a_source를 각각 그 항들의 무한대 노름 최댓값에 대해 검사하며,
<=1e-10이어야 합니다. 여기가 없으면 잔차는 0입니다. 작은 잔차는 후방 오차 검사이며, 조건수가
한계에 가까울 때 전방 정확도를 보장하지는 않습니다. 아주 큰 임피던스는 상쇄로 정확도를 잃어
이 검사에 실패할 수 있으며, 개방 회로 API가 아닙니다.

## 명시적인 NEXT/FEXT

```python
from sipi.termination import loaded_crosstalk
# coupled_network has four ports near:1, near:2, far:1, far:2.
# result = loaded_crosstalk(coupled_network, aggressor='near:1',
#     near_victim='near:2', far_victim='far:2',
#     terminations={'near:1': 25+10j, 'near:2': 50, 'far:1': 50, 'far:2': 100})
```

세 이름은 서로 달라야 합니다. 물리적 의미는 호출자가 정하며, 포트 순서나 형상에서 추론하지
않습니다. 1 V 첨두 Thevenin 소스가 `aggressor`만 구동합니다. 반환되는 `Crosstalk.response`는
모든 파와 단자 값을 담습니다. `next_ratio`와 `fext_ratio`는 피해선 **단자 전압**을 공격선의
실제 **입사 전압** sqrt(R_aggressor) a_aggressor로 나눈 값입니다. 무차원 복소 읽기 전용 길이 F
배열이며, 소스 개방 전압이나 공격선 전체 전압으로 나눈 값이 아닙니다. 입사 전압 크기가
<=1e-14 V이면 거절합니다.

포트가 정합이고 기준이 같으면 이 비는 해당 S 항목과 같습니다. 기준이 다르면
sqrt(R_victim/R_aggressor)가 들어가고, 부하가 부정합이면 모든 반사가 들어갑니다. 진폭 dB는
`20*log10(abs(ratio))`를 쓰며 0에서는 -infinity입니다. 이것은 주파수 비이며, 시간 영역 첨두
잡음, 상승 시간에 따른 누화, 아이 다이어그램, 또는 물리적 포트 배치의 보장이 아닙니다.

## 검증과 재현

```sh
OPENPHYSICS_REQUIRE_CROSSCHECK=1 python -m pytest -q tests/sipi/test_termination.py
python examples/sipi/loaded_crosstalk.py
```

시험에 고정한 판정 기준은 다음과 같습니다.

| 검사 | 독립 기준 | 판정 기준 |
|---|---|---|
| DC 단자 V/I와 소비 전력 | 10 ohm 직렬 선로, 50 ohm 소스, 100 ohm 부하 | 상대 1e-10 |
| 복소 소스와 부하, 1 kHz–5 GHz | 스칼라 쌍곡선 ABCD 해 | 상대 1e-10, 절대 하한 1e-14 V / 1e-16 A |
| 결합 선로 정합 NEXT/FEXT | 별도의 스칼라 even/odd ABCD 모드 | 절대 1e-10 |
| 비상반 2/4포트, 서로 다른 기준, 여러 소스 | scikit-rf 2.2.0 s2z 뒤 독립 임피던스 회로 풀이 | 상대 무한대 노름 V/I 오차 <=1e-10 |
| 전력과 잔차 | 회로 보존, 소스=네트워크+종단 | 상대 1e-10 |

기준 도구는 BSD-3-Clause이며 시험에서만 지연 import합니다. 배포하는 런타임 의존성을 더하지
않습니다. Linux/Python 3.12.14, NumPy 2.5.4, SciPy 1.18.1에서 합성 2/4포트 비교의 최대 상대
V/I 차이는 4.23e-16이었습니다(2026-10-30). 이것은 네트워크/회로 산술을 검증할 뿐이며, 추출한
재료의 정확도, 측정과의 일치, 주파수 대역폭, 새로운 공간 이산화를 검증하지 않습니다. 입력
네트워크의 메시/영역/재료 한계는 그대로 적용됩니다. 개방 부하, 결합 종단 네트워크, 시간 영역
변환, 비선형 드라이버, 비아는 여기서 구현하지 않습니다. 실행 가능한
[결합 선로 예제](../../../../../../examples/sipi/loaded_crosstalk.py)를 보십시오.

[저장된 회로 입력: 추출/네트워크, 소스, 부하, 누화](circuit_document.md).
