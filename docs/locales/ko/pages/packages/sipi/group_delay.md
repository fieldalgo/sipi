# 군지연

[English](../../../../../packages/sipi/group_delay.md) · [균일 선로 네트워크](network.md) · [측정-모델 비교](network_comparison.md)

`group_delay(network, output_port, input_port, *, magnitude_floor=0.0,
reference_delay_s=0.0)`(또는 `LineNetwork.group_delay`)는 저장된 S 항목 하나의
τg = −dφ/dω를 네트워크 자신의 주파수에서 초 단위로 돌려줍니다. 포트 이름은 네트워크
기저의 이름이므로 혼합 모드 네트워크에서는 Sdd, Scc, Sdc, Scd 지연을 구합니다.

```python
import numpy as np
from sipi import rlgc_network

f = np.linspace(1e7, 2e9, 60)
line = rlgc_network(f, R=[[0.]], L=[[400e-9]], G=[[0.]], C=[[160e-12]],
                    length=0.25, names=['s'])          # 50 ohm, 8 ns/m
delay = line.group_delay('far:s', 'near:s')
assert np.allclose(delay.group_delay_s, 0.25*8e-9, rtol=1e-10)

from sipi import group_delay
assert np.array_equal(group_delay(line, 'far:s', 'near:s').group_delay_s, delay.group_delay_s)
```

`delay`는 `GroupDelay`입니다. `frequency`[Hz], `group_delay_s`[s](정의되지 않는
곳은 NaN), `valid`(크기가 `magnitude_floor`보다 큰 곳에서 True),
`reference_delay_s`를 뺀 `unwrapped_phase_rad`[rad], `output_port`와 `input_port`를
담습니다.

- **위상 펼침.** 저장된 표본을 따라 위상을 펼치므로 이웃 표본의 위상 차가 π보다 작아야
  합니다. `reference_delay_s`는 먼저 빼고(S·exp(jωτref)) 결과에 다시 더합니다. 펼침에만
  영향을 주므로, 지연을 가깝게 추정하면 한 칸에 π보다 큰 성긴 격자도 쓸 수 있습니다.
- **차분.** 비균일일 수 있는 ω 격자에서 2차 유한 차분을 씁니다. 안쪽은 3점 중앙 차분,
  정의된 표본 구간의 양 끝은 3점 한쪽 차분, 두 점짜리 구간은 단순 차분입니다. 순수 지연은
  어떤 격자에서도 정확하고, 1차 RC 응답은 h²로 τ/(1+(ωτ)²)에 수렴합니다.
- **정의되지 않는 표본.** |S| ≤ `magnitude_floor`(기본 0, 즉 정확히 0인 점만)인 곳은 위상이
  정의되지 않습니다. 그 점의 `group_delay_s`, `unwrapped_phase_rad`는 NaN, `valid`는
  False이며 그 표본이 구간을 나눕니다. 표본 하나짜리 구간도 NaN입니다. 하한은 측정 잡음
  수준에서 고르십시오. 따로 정해 둔 기본 문턱은 없습니다.
- 평활화, 구간(aperture) 평균, 보간, 인과성 판단은 하지 않습니다. 잡음 있는 측정 위상은 잡음
  있는 지연을 줍니다. 대신 공통 격자에서 비교하십시오.

[비교 문서](network_comparison.md)는 `group_delay_s`를 비교 양으로 제공하며, 두 네트워크의
정렬된 표본에서 계산합니다.
