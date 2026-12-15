# 단일 신호 비아 (`sipi.via/1`)

[English](../../../../../packages/sipi/via.md)

`Via`는 평면 적층을 관통하는 도금 신호 비아 하나를 포트 `entry`, `exit`를 가진
2포트 `LineNetwork`로 모델링합니다. 결과는 선로 네트워크와 바로 `cascade_networks`할
수 있습니다. 상한 주파수가 정해진 준정적 모델입니다. 모든 결과에 `f_max`와 그 근거
규칙을 기록하며, `f_max`를 넘는 주파수는 외삽하지 않고 거절합니다.

```python
import numpy as np
from sipi import (Via, ViaMetal, ViaDielectric, GroundViaRing, Backdrill,
                  ViaDocument, cascade_networks)

mm = 1e-3
via = Via(
    metals=[ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'signal'),
            ViaMetal('L4', 'plane'), ViaMetal('L5', 'plane'), ViaMetal('L6', 'signal')],
    dielectrics=[ViaDielectric(0.1*mm, 3.7, 0.02), ViaDielectric(0.2*mm, 4.0, 0.02),
                 ViaDielectric(0.3*mm, 4.2, 0.02), ViaDielectric(0.2*mm, 4.0, 0.02),
                 ViaDielectric(0.1*mm, 3.7, 0.02)],
    drill_diameter=0.25*mm,
    pads={'L1': 0.5*mm, 'L3': 0.5*mm},
    antipads={'L2': 0.7*mm, 'L4': 0.7*mm, 'L5': 0.7*mm},
    ground_vias=GroundViaRing(count=6, ring_radius=1.0*mm, drill_diameter=0.25*mm),
    entry='L1', exit='L3',
    backdrill=Backdrill(depth=0.35*mm, diameter=0.4*mm),   # 또는 None
)
f_max, basis = via.frequency_limit()          # 메시 전에 검사
result = via.analyze(np.linspace(0, 6e9, 61), z_ref=50.)
result.network                                # 2포트 LineNetwork ('entry', 'exit')
result.record()                               # JSON: C, 구간, r_eq, f_max, 근거
saved = ViaDocument(via, np.linspace(0, 6e9, 61)).dumps()
```

`ground_ring_equivalent_radius`와 `Via.equivalent_radius()`는 `EquivalentRadius`를
돌려줍니다. 동축 벽 `radius`[m], 이를 구한 `method`(접지 비아 하나는 `'acosh'`,
2D 풀이는 `'fem2d'`), 그 풀이의 `mesh_nodes`(`'acosh'`는 0)를 담습니다.

## 입력

길이는 모두 미터입니다. `metals`는 금속층을 **위에서 아래로** 나열하며 각각
`signal`(pad, 선로) 또는 `plane`(접지)입니다. 금속 두께는 0입니다.
`dielectrics[i]`는 `metals[i]`와 `metals[i+1]` 사이의 균질 유전체입니다
(`eps_r >= 1`, `0 <= tan_delta < 1`). `drill_diameter`는 배럴 바깥 지름입니다.
`pads`는 신호층 이름을 pad 지름에 대응시키며 진입·출구층에는 반드시 있어야 합니다.
`antipads`는 **모든** 판의 clearance 지름입니다. pad와 antipad는 드릴보다 커야 합니다.

`GroundViaRing(count, ring_radius, drill_diameter)`는 중심 거리 `ring_radius`에
`count`개(1–64)의 접지 비아를 같은 간격으로 둡니다. 접지 비아는 기판을 관통해 모든
판을 연결합니다. 서로 겹치면 안 되고, 모든 pad·antipad·백드릴 구멍 밖에 있어야 합니다.

`Backdrill(depth, diameter)`는 아래 금속층부터 `depth`까지 배럴을 제거하며 구멍
(`diameter` > 드릴)은 공기입니다. 배럴은 아래쪽 포트층까지는 남아야 합니다(스텁 0
허용). 백드릴 끝보다 아래의 pad는 거절하고, 그 구간의 판은 백드릴 구멍보다 큰
antipad가 필요합니다.

`entry`와 `exit`는 서로 다른 신호층이며 순서는 자유입니다. 둘을 바꾸면 두 포트가
정확히 뒤바뀝니다.

## 모델

1. **접지 비아 고리의 등가 반지름.** 고리를 같은 2차원 진공 단위 길이 정전용량을
   갖는 반지름 `r_eq`의 동축 벽으로 바꿉니다. 접지 비아가 하나면 두 원기둥의 정확식
   `ln(r_eq/a) = acosh((d² − a² − b²)/(2ab))`을 씁니다. 둘 이상이면 고리 반지름의
   40배 위치에 단열(법선 전계 0) 원을 둔 2D 유한요소 풀이(meshine 메시, 공유 P1
   정전용량)로 `r_eq`를 구합니다. 가는 도선 고리 식은 접지 비아의 유한 반지름을
   수 % 놓치므로 쓰지 않습니다.
2. **축대칭 정전용량.** (r, z) 정전 풀이 한 번(`galerkin.solve_electrostatics`,
   `coordinate_system="axisymmetric"`)에 1 V 배럴과 pad, antipad가 있는 접지
   판, `r_eq`의 접지 벽을 모두 넣습니다. 기판 위아래로 `2 r_eq`의 공기를 두고 끝에서
   법선 전계를 0으로 둡니다(이 끝을 2에서 8 `r_eq`로 옮겨도 구간 정전용량은 최대 1.1e-5 바뀌어
   이산화 오차의 1/10 이하입니다). 등급 텐서 격자는 모든 금속 모서리를 가장 작은 치수의
   1/300까지 세분합니다. 절점 전하를 배럴이 닿는 연속 금속층 사이의 **구간**으로
   높이별로 나눕니다(경계 위 전하는 양쪽에 절반씩). 합은 총 정전용량이며 장 에너지와도
   대조합니다.
3. **구간을 선로로.** 각 구간은 `L' = μ0/(2π) ln(r_eq/a)`, `C' = C_구간/길이`,
   `G' = ω C' tanδ_eff`인 균일 TEM 선로입니다. `tanδ_eff`는 구간 높이 범위의 장
   에너지로 각 유전체를 가중합니다. 도체는 무손실입니다.
4. **조립.** 포트 사이 구간은 연쇄하고, 위쪽 포트 위와 아래쪽 포트 아래(아래 금속층
   또는 백드릴 끝까지)의 배럴은 끝이 열린 스텁으로 `ideal_junction`과
   `connect_networks`를 써서 해당 포트에 병렬로 붙입니다.

`Via.capacitance(wall_radius)`는 주어진 벽에 대한 2단계(총·구간·에너지 정전용량,
손실 탄젠트)만, `ground_ring_equivalent_radius(drill_diameter, ring)`는 1단계만
제공합니다. 접지 비아가 하나이면 정확한 식을 쓰고 메시를 만들지 않습니다:

```python
from sipi import GroundViaRing, ground_ring_equivalent_radius

ring = GroundViaRing(count=1, ring_radius=1e-3, drill_diameter=0.25e-3)
wall = ground_ring_equivalent_radius(0.25e-3, ring)
assert wall.method == 'acosh' and wall.mesh_nodes == 0  # one ground via: exact, no mesh
print(wall.radius)  # m
```

## 패드와 안티패드

패드(해당 층의 지정 지름 신호 원판)와 안티패드(각 접지 판의 구멍)는 축대칭 풀이에 정확한
형상으로 들어갑니다. 그 영향은 구간별 **초과 정전용량**으로 보고합니다.
`ViaCapacitance.excess`, `ViaSection.excess_capacitance`(기록의 `excess_capacitance_f`)는
구간 정전용량에서 그 구간 유전체의 균일 동축 값 `2π ε0 εr h / ln(r_eq/a)`
(`ViaCapacitance.coaxial`)를 뺀 값입니다. 배럴 끝과 백드릴 구멍도 여기에 들어갑니다.
패드와 판에서 먼 구간은 초과분이 없습니다(0.1 % 이내).

확인: 50 µm 아래 판(εr = 4) 위의 패드를 1.2 mm에서 1.6 mm로 키우면 초과분이 평행판 값
`ε π (ρ2² − ρ1²)/h`의 1.060배, 25 µm에서는 1.032배 늘어납니다. 패드 위쪽 전계 몫답게 차이가
`h`에 비례해 절반이 되고, 외삽값은 1.004입니다. 아래 안티패드를 0.6 mm에서 0.9 mm로 넓히면
평행판 항의 0.80만큼 줄어듭니다. 커진 구멍 둘레의 모서리 프린징이 일부를 되돌리기
때문입니다. 4층 기준 사례에서 세분 0과 1 사이 초과분 변화는 0.3 %입니다.

## 포트 기준면과 배럴 끝

각 포트는 그 pad 층에서의 배럴입니다. 진입·출구 pad는 비아에 속하며, 선로 모델은 pad
가장자리에서 시작해야 합니다. 배럴은 위 금속층과 아래 금속층(또는 백드릴 끝)에서 끝납니다.
그 끝 너머의 전계(기판 위아래 공기 또는 백드릴 구멍, 모두 동축 벽 안)는 바깥 pad 면과
배럴 끝면에서 끝나며 끝 구간에 포함됩니다. `ViaResult.end_capacitance`(위, 아래)와 기록의
`end_capacitance_f`가 그 몫을 보고하고 `port_reference`가 이 정의를 적습니다. 선로–pad 접속
모델이 이미 그 몫을 포함한다면 이중 계산하지 않도록 뺄 수 있습니다. 기본 동작과 수치는
그대로입니다. 예: 시험의 대칭 4층 비아(0.6 mm pad, 1 mm 거리 접지 비아 4개)는 끝마다
13.9 fF로 총 324 fF의 4.3 %, L3에서 나가는 6층 비아는 기판 위 12.1 fF, 스텁 아래 3.2 fF를
가집니다. 비아 네 개의 독립 전파 해석 비교에서 모델 총 C가 7–11 % 컸고 대부분이 이 끝 몫이었습니다
(그 구조에서 9–14 %). 이를 빼면 고리→벽 근사 몫으로 2–4 % 작은 쪽이 남으며, S 파라미터는
`f_max`까지 |ΔS| ≤ 0.05, 3° 기준을 만족했습니다.

## 상한 주파수와 거절 입력

`frequency_limit()`는 `f_max`와 근거를 돌려주며, `analyze`와 `ViaDocument`는 메시
전에 이를 넘는 주파수를 거절합니다. 두 규칙 모두 유전율이 가장 큰 유전체 안 파장의
1/10 이하 전기적 크기를 요구합니다.

| 기준 | 크기 | 이유 |
| --- | --- | --- |
| `return_loop` | 고리 지름 `2R + d_ground` | 귀환 전류가 고리에 머물러야 하며, 고리가 크면 판 쌍 공동 모드가 새어 나옴 |
| `section_length` | 가장 긴 배럴 구간 | pad·antipad 프린징 전하를 구간에 고르게 펼침 |

FR-4에서 접지 비아가 10 mm 떨어져 있으면 `f_max`는 수백 MHz이며, 이 대역에서 이미
판 쌍 공진 때문에 집중 귀환 모델이 맞지 않습니다. 배럴이 두 판 사이 공동에 들어가는데
둘러싼 접지(귀환) 비아가 **4개 미만**이면 메시 전에 입력을 **거절**합니다. 3개 이하로는
입력에 없는 기판 외곽에 따라 달라지는 판 쌍 공동 공진을 막지 못해, `f_max` 아래에서도
그 공진이 귀환 경로를 정하기 때문입니다([한계](#한계) 참고). 배럴이 판을 하나 이하로
지나 공동이 없으면 접지 비아 1–3개도 받습니다.
이 규칙은 의도적으로 보수적입니다. 모델이 귀환 경로를 보장할 수 없는 입력에 단서 없는 네트워크를 돌려주기보다 거절합니다.

## 저장 입력

`ViaDocument(via, frequency, z_ref=50., refinement=0)`는
`schema: "sipi.via/1"`, `length_unit: "m"`, `stackup`(`metals`, `dielectrics`),
`drill_diameter`, `pads`, `antipads`, `backdrill`(또는 `null`), `ground_vias`,
`ports`(`entry`, `exit`), `frequency_hz`, `reference_ohms`, `mesh.refinement`
(0–3, 단계마다 두 메시를 반으로 세분)를 저장합니다. 모르는·누락 필드, 중복 키,
비유한 수, 수 자리의 bool, `f_max` 초과 주파수는 거절합니다. 결과는 저장하지 않고
`analyze()`가 다시 계산하며, `ViaResult.record()`는 JSON `sipi.via-result/1` 요약
(S 파라미터 제외, `network.touchstone()` 사용)을 줍니다.

## 채널에 넣기

저장한 비아를 `{"kind": "via", "document": ...}`로 감싸
[`sipi.network-assembly/4`](network_assembly.md#버전-4-비아)에 넣으면 선로 추출과 연쇄할 수
있습니다. 이전 컨테이너는 이를 거절합니다.

## 검증

- **V1 정확해.** 2D 고리 풀이는 접지 비아 하나일 때 acosh 식과 세분 0에서
  `ln(r_eq/a)` 기준 0.1 % 이내로 맞고 세분 1에서 더 좋아지며, 가는 접지 비아에서는
  선전하 고리 극한에 다가갑니다. pad에서 먼 구간은 동축 `2π ε h / ln(r_eq/a)`와
  0.1 % 이내입니다. 저주파에서 `S11 → jω(L_through/Z0 − C_total Z0)/2`입니다.
- **V4 독립 FEM.** 적층 세 개(스텁 있는 관통 비아, 백드릴 비아, pad 있는 4층 비아)를
  scikit-fem 12.0.2(BSD-3-Clause), 2차 요소, 따로 작성한 격자로 독립 풀이했습니다
  (`tests/sipi/reference_values/scikit_fem/via_axisymmetric.py`, 마지막 세분 변화
  0.003 % 이하). 세분 0에서 총 정전용량은 0.17 % 이내(기준 0.2 %), 모든 구간은
  0.3 % 이내(기준 0.5 %)이며 세분 1에서 차이가 절반 넘게 줄어듭니다.
- **V7 내부 일관성.** 전하와 장 에너지가 1e-9까지 같고, 구간 합이 총값이며, S는
  가역이고, 무손실 비아는 1e-10까지 유니터리, 손실 비아는 수동입니다. 거울 대칭 기판은
  두 포트 반사가 같고, entry와 exit를 바꾸면 포트가 비트 단위로 뒤바뀝니다.
- **V6 독립 전파 해석.** 별도 프로세스로만 실행하고 결과만 비교한 독립 유한요소 전파
  해석으로 비아 네 개(판 하나 + 접지 비아 4개, 판 쌍 + 4개·8개, 백드릴 스텁)를
  `f_max`(이 비교에서 10.34 GHz)까지 `|ΔS11|, |ΔS21| ≤ 0.05`, 3° 기준으로 확인했습니다.
  모두 통과했고 최대 0.033, 1.95°였으며, 모델은 19–20.7 GHz까지 쓸 만했고 스텁 첫
  공진은 +1.2 % 이내였습니다.

## 한계

모든 결과는 `warnings`(그리고 `record()`)를 기록합니다.

- **항상:** 기판 외곽의 판 쌍 공동 공진은 모델 밖이며, 저손실 기판에서는 `f_max` 아래에서도
  좁은 대역(약 0.02–0.05 GHz 폭)에서 큰 오차가 날 수 있습니다. 8 mm 보드의 두 번째 독립 전파
  해석 비교에서 귀환 비아 3개는 9.35–9.39 GHz(`f_max` 10.34 GHz)에서 `|ΔS21|` 0.60, 38°였고,
  tanδ 0.003에서도 실패(0.066), tanδ 0.02에서는 통과했습니다. 귀환 비아 4개는 손실이 없을 때
  9.49–9.50 GHz에서 `|ΔS11|` 0.073이었고 tanδ 0.003에서는 `f_max` 아래에서 통과(0.036)했습니다.
  무한 판 쌍(공동 없음)은 3개·4개 모두 `f_max`까지 통과했습니다. 그래서 위의 4개 규칙을 두며
  `f_max`는 그대로입니다.
- **고리 반지름 ≥ 1.0 mm:** 동축 벽 귀환은 인덕턴스를 작게 추정합니다. 같은 비교에서 고리
  1.0 mm에서 −5.5 ~ −8 %, 1.5 mm에서 −13.9 ~ −18 %였습니다. 기준값은 측정한 1.0 mm이며,
  비교한 형상이 위와 같으므로 다른 드릴에서는 다를 수 있습니다.

모델에 없는 것: 금속 두께, 도체 손실, 선로–pad 전이, 접지 비아의 비기능 pad, 기판 외곽 공동
공진(경고하며, 공동 안의 열린 고리는 거절), 접지가 아닌 전위의 전원면.

결합된 신호 비아 쌍은 [`DifferentialVia`](via_pair.md)로 모델링합니다.
보드 외곽 위에 놓여 평면 쌍 공동의 공진까지 네트워크에 넣는 비아는
[`BoardVia`](via_board.md)(`sipi.via/2`)입니다. 같은 비아를 축대칭 전파 문제로 풀어 적층에서 이 모델을
확인하려면 [`sipi.via_tm0`](via_tm0.md)를 쓰십시오.
