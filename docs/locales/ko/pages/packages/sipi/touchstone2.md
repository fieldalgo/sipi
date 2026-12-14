# Touchstone 2.0 파일, 혼합 모드 순서, 잡음 자료

[English](../../../../../packages/sipi/touchstone2.md) · [Touchstone 입력](touchstone.md) · [측정-모델 비교](network_comparison.md) · [진단과 보정](network_repair.md)

`sipi.touchstone`의 `read_touchstone`과 `dumps_touchstone`은 버전 1(옵션 줄 하나)과
버전 2.0(키워드) S-파라미터 파일을 읽고 씁니다. `loads_touchstone`은 계약을 그대로 지키면서
이제 같은 판독기를 함께 씁니다. 혼합 모드·잡음 파일은 여전히 거절하며, 메시지에 필요한 명시적
선택을 적습니다.

```python
import numpy as np
from sipi import rlgc_network
from sipi.touchstone import dumps_touchstone, read_touchstone

L = [[400e-9, 80e-9], [80e-9, 400e-9]]
C = [[160e-12, -20e-12], [-20e-12, 160e-12]]
pair = rlgc_network([1e7, 1e9], R=[[3., .4], [.4, 3.]], L=L,
                    G=[[0., 0.], [0., 0.]], C=C, length=0.05, names=['p', 'n'])

text = dumps_touchstone(pair, mixed_mode_order=['D1,2', 'D3,4', 'C1,2', 'C3,4'])
mixed = read_touchstone(text, mixed_mode='mixed-mode').network      # 100/25 ohm
single = read_touchstone(text, mixed_mode='single-ended').network   # 50 ohm ports
assert np.allclose(mixed.s, pair.mixed_mode().s, atol=1e-15)
assert np.allclose(single.s, pair.s, atol=1e-15)

v1 = dumps_touchstone(pair, version='1', frequency_unit='GHz')     # '# GHz S RI R 50'
assert np.array_equal(read_touchstone(v1, ports=4).network.s, pair.s)
```

## 읽기

`read_touchstone(text, *, ports=None, port_names=None, mixed_mode=None, noise='reject')`는
`TouchstoneData`(`network`, `version`(`'1'` 또는 `'2.0'`), `data_format`, `matrix_format`,
`two_port_order`, `mixed_mode_order`, `file_references`, `noise`)를 돌려줍니다. 여기서는
S 파라미터만 읽고, Y/Z/H/G는 [전용 판독기](touchstone_parameters.md)를 씁니다.

- 버전 2.0 키워드: `[Number of Ports]`(옵션 줄 바로 다음), `[Two-Port Data Order]`(정확히 2포트일 때만),
  `[Number of Frequencies]`, `[Number of Noise Frequencies]`, 포트마다 값 하나인
  `[Reference]`(이어지는 줄 허용), `[Matrix Format]` Full/Lower/Upper, `[Mixed-Mode Order]`,
  `[Begin Information]`/`[End Information]`(건너뜀), `[Network Data]`, `[Noise Data]`,
  `[End]`. 모르는 키워드, 자료와 맞지 않는 개수, `[End]` 뒤 내용은 거절합니다.
- Lower·Upper 자료는 두 삼각형을 모두 채우므로 S가 전치와 같습니다.
- **혼합 모드 순서.** 항목은 `Di,j`, `Ci,j`(i가 +, j가 − 포트)와 `Sk`이며 행마다 하나입니다.
  물리 포트는 한 번씩 쓰고, 차동 항목마다 공통 모드 항목이 있어야 합니다. 파일의
  `[Reference]`는 물리 포트마다 값 하나이며, 한 쌍의 두 포트는 같은 값이어야 합니다.
  이 키워드가 있는 파일은 `mixed_mode`가 필요합니다. `'mixed-mode'`는 혼합 모드
  네트워크를 그대로 둡니다(기저 `mixed-mode`, 포트 이름은 항목 이름 또는 파일 순서의
  `port_names`, 기준은 D 2Z, C Z/2, S Z). `'single-ended'`는 Sse = Mᵀ·Smm·M으로 물리 포트
  1..N으로 되돌립니다. M은 D = (a_i − a_j)/√2, C = (a_i + a_j)/√2인 실수 직교 행렬이며
  `LineNetwork.mixed_mode`(Vd = Vi − Vj, Id = (Ii − Ij)/2, Vc = (Vi + Vj)/2, Ic = Ii + Ij)의
  역입니다. 키워드가 없는 파일에 `mixed_mode`를 주면 오류입니다.
- **잡음 자료**(2포트만)는 `noise='keep'`이 아니면 거절합니다. `keep`이면
  `TouchstoneNoise`(Hz 주파수, dB NFmin, 크기·각도에서 만든 복소 Γopt, 파일 기준으로
  정규화된 Rn)를 변환 없이 돌려줍니다. 버전 1에서는 네트워크 행 뒤의 첫 다섯 수짜리 행부터가
  잡음이며, 마지막 네트워크 주파수 이하에서 시작해야 합니다.

## 쓰기

`dumps_touchstone(network, *, version='2.0', frequency_unit='Hz', data_format='RI',
matrix_format='full', two_port_order='21_12', mixed_mode_order=None, noise=None,
port_comments=True)`는 글자를 돌려주며 파일은 쓰지 않습니다. 기본값이면
`LineNetwork.touchstone()`과 바이트 단위로 같습니다.

- 버전 `'1'`은 공통 기준 하나, 전체 행렬, 21_12 2포트 순서가 필요하고, 3포트 이상은 한 줄에
  최대 네 쌍을 씁니다(행렬 행마다 새 줄). 포트별 기준, Lower/Upper, 혼합 모드 순서는
  `'2.0'`이 필요합니다.
- Lower/Upper는 S가 전치와 정확히 같을 때만 씁니다.
- `mixed_mode_order`는 단일 종단 네트워크를 M·S·Mᵀ로 바꾸거나(쌍은 공통 기준 필요), 혼합
  모드 네트워크를 그대로 씁니다(기준이 물리 포트 값 하나와 맞아야 함).
- 수는 유효숫자 17자리입니다. RI 값은 정확히 돌아오고, kHz/MHz/GHz 주파수는 판독기가 같은
  Hz 값으로 되돌리는 가장 짧은 글자로 쓰며 그럴 수 없으면 거절합니다. MA·DB 왕복은 수치적
  (시험에서 상대 1e-14)이며 DB는 정확히 0인 값을 쓸 수 없습니다.

파일 I/O, 주석에서 포트 짝 추정, 보간, 재정규화, 수동성 판단은 하지 않습니다. 시험 파일은
시험용으로 직접 쓴 작은 합성 예이며 외부·제조사 파일은 넣지 않았습니다.
