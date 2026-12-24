# 측정 네트워크 진단과 명시적 보정

[English](../../../../../packages/sipi/network_repair.md) · [Touchstone 2.0 파일](touchstone2.md) · [측정-모델 비교](network_comparison.md)

측정 S-파라미터는 수동성·상반성이 조금씩 깨진 경우가 흔하고 DC 표본이 없을 수도 있습니다.
`diagnose_network`는 이를 보고하고, `repair_network`는 요청한 방식으로만 네트워크를 바꾸며
무엇을 얼마나 바꿨는지 기록합니다. 입력 네트워크는 바꾸지 않습니다.

```python
import numpy as np
from sipi import LineNetwork, diagnose_network, repair_network, rlgc_network

f = [1e7, 5e8, 1e9, 2e9]
line = rlgc_network(f, R=[[5.]], L=[[400e-9]], G=[[1e-3]], C=[[160e-12]],
                    length=0.1, names=['s'])
s = np.array(line.s); s[2] *= 1.05                    # a nonpassive sample at 1 GHz
measured = LineNetwork(f, s, line.z_ref, line.port_names)

report = diagnose_network(measured).to_dict()
assert report['passivity']['violating_ranges_hz'] == [[1e9, 1e9]]

fixed = repair_network(measured, passivity_limit=1.0, dc_method='real-even-quadratic')
change = fixed.changes[1]                             # dc first, then passivity
assert change['changed_frequency_hz'] == [1e9]
assert fixed.after.to_dict()['passivity']['max_singular_value'] <= 1 + 1e-14
```

`diagnose_network`는 `NetworkDiagnosis`(`frequency`[Hz], 표본별
`max_singular_value`와 `reciprocity_residual`, `passivity_tolerance`, `passive`,
`to_dict()`)를 돌려줍니다. `repair_network`는 `NetworkRepair`를 돌려줍니다. 바꾸지
않은 `original`, 보정한 `repaired` 네트워크, 보정마다 하나인 `changes` 기록,
보정 전후 진단 `before`와 `after`를 담습니다.

## 진단

`diagnose_network(network, *, passivity_tolerance=0.0)`는 원시 값을 돌려줍니다.

- `passivity`: S의 최대 특이값과 그 주파수, 1 + `passivity_tolerance`를 넘는 표본 수와 그런
  일이 생기는 주파수 범위(연속 구간마다 첫 표본과 마지막 표본). 표본별 `max_singular_value`는
  반환 객체에 있습니다.
- `reciprocity`: 최대 |S − Sᵀ|와 그 주파수.
- `grid`: 표본 수, 처음·마지막 주파수, `has_dc`, 최소·최대 간격과 상대 퍼짐 (max − min)/max.
  균일성 문턱은 적용하지 않습니다.
- `causality`: 기본은 `not assessed`입니다. `causality='dispersion'`이면 [인과성](#인과성)에서
  설명하는 기록입니다. 인과성은 보정하지 않으며, 최소 위상이나 Kramers–Kronig 보정은 범위 밖입니다.

## 인과성

`diagnose_network(network, causality='dispersion')`는 S의 각 원소를 감산 두 점의 일반화 분산
관계(Triverio·Grivet-Talocia, IEEE Trans. Adv. Packag. 29(1), 2006)로 검사합니다. 원소마다 그
원소의 띠 안 표본만으로 각 표본의 값을 다시 만듭니다.

- 음의 주파수는 H(−f) = H(f)*로 채웁니다. 감산 표본은 띠의 1/3·2/3에 가장 가까운 표본입니다.
- 띠 안 주값 적분은 표본 사이를 직선으로 잇고 구간마다 정확히 계산합니다. 감산 다항식의 띠 밖
  부분도 정확히 넣습니다.
- 알 수 없는 띠 밖 자료는 `causality_bound`(기본 1, 수동 S)로 제한하며, 이로부터 표본마다 절단
  상한 T가 나옵니다. 이산화 추정 D는 표본을 하나 걸러 쓴 결과와의 차이입니다.

|S − 재구성| > T + D + 1e-6이면 그 표본은 인과성 위반입니다. T + D > 0.1인 표본은 판정 불가로 따로
셉니다. T는 띠 끝에서 한없이 커지므로 띠의 처음과 끝 부분은 판정하지 않습니다. 기록에는 원소별
판정 가능·위반 표본 수, 위반 주파수 범위, 가장 큰 차이와 그 여유, T·D의 범위가 있고, 맨 위에는
감산 주파수와 합계가 있습니다.

**한계.** 이 검사는 T + D보다 큰 불일치만 보여 줄 수 있습니다.

- 약한 비인과는 띠 제한 절단 상한 아래에 있을 수 있습니다. 상수 손실 탄젠트(0.1 m 선로에서
  0.02, 10 MHz–20 GHz)는 잡지 못합니다. 재구성 차이(5.7e-3)가 여유보다 작고, 인과 선로 자체의
  차이보다도 작습니다.
- 띠 끝은 판정할 수 없습니다("판정 불가").
- 통과는 인과성의 증명이 아니며, 검사는 아무것도 보정하지 않습니다.

아래 사례와 기준은 검사를 계산하기 전에 정했습니다(10 MHz–20 GHz, 선형 2001 표본, DC 없음,
50 Ω; `tests/sipi/test_network_causality.py`).

| 사례 | 미리 정한 기준 | 결과 |
|---|---|---|
| 분로 1 pF, 닫힌형 S | 위반 없음, 판정 가능 ≥ 50 % | 충족: 0, 2001 중 1558 판정 가능 |
| 선로 R 5 Ω/m, L 250 nH/m, C 100 pF/m, 0.1 m | 위반 없음, ≥ 50 % | 충족: 0, 1558 |
| 50 Ω 기준의 40 Ω 선로, G 1e-3 S/m | 위반 없음, ≥ 50 % | 충족: 0, 1558 |
| 50 Ω 선로 S21의 위상을 1 ns 앞당김 | S21 검출 | 충족: 판정 가능 1556 중 1554 |
| 상수 tan δ 0.02(G = ωC tan δ, C 고정), 0.1 m | S21 검출 | **미충족: 위반 0** |
| 분로 1 pF S21 대 독립 quad Kramers–Kronig 재구성, 60 표본 | ≤ 1e-4 | **미충족: 띠 끝 바로 옆에서 6.7e-4**(판정 불가 표본); 판정 가능 46 표본은 2.1e-7 |
| 분로 1 pF: 실제 오차 대 T | 어디서나 ≤ T + D | 충족: 최대 0.75 T |

## 보정 (모두 기본 꺼짐)

`repair_network(network, *, dc_method=None, dc_value=None, symmetrize=False,
passivity_limit=None)`는 고른 보정을 다음 순서로 적용합니다.

1. **DC 표본**(없을 때만): `real-linear`는 처음 두 표본에서 Re S를 선형 외삽하고,
   `real-even-quadratic`은 Re S가 f에 대해 짝함수이므로 두 표본을 지나는 a + b·f²로 맞춥니다.
   `given`은 실수 행렬 `dc_value`를 씁니다. 실수 네트워크의 DC에서 Im S는 0입니다. 더한 표본도
   뒤의 보정을 거칩니다.
2. **상반성**(`symmetrize=True`): S → (S + Sᵀ)/2. 멱등이며 최대 특이값을 키우지 않습니다.
3. **수동성**(`passivity_limit`, 예: 1.0): 최대 특이값이 한계를 넘는 표본에서
   S = U·min(Σ, limit)·Vᴴ. 변화의 스펙트럼 노름은 σmax − limit이고, 다른 표본은 비트 그대로
   복사합니다. 대칭 S는 (반올림 범위에서) 대칭으로 남습니다.

`changes`의 각 기록은 보정 이름, 바뀐 주파수, 최대 원소 변화 max|ΔS|와 최대 스펙트럼 노름
변화 및 그 주파수를 줍니다(수동성은 한계와 자른 표본 수, DC는 방법·더한 S·그 최대 특이값도).
`before`와 `after`는 전체 진단입니다. 결과는 SVD로 다시 만들므로 자른 특이값이 반올림 몇 단위
(약 1e-15)만큼 한계를 넘을 수 있습니다.

보정은 자료를 바꿉니다. 보정한 네트워크를 쓴 결과에는 원본 파일과 변화 기록을 함께 남기십시오.
보정이 측정을 더 정확하게 하거나 고정구 제거를 더 타당하게 만들지는 않습니다.
