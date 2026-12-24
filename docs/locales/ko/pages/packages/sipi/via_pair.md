# 차동 비아 쌍 (`sipi.differential-via/1`)

[English](../../../../../packages/sipi/via_pair.md)

`DifferentialVia`는 `pitch`만큼 떨어진 같은 신호 비아 두 개가 접지 비아 고리 하나를
공유하는 구조를 모델링합니다. 포트 `entry_p`, `entry_n`, `exit_p`, `exit_n`의 4포트
`LineNetwork`를 돌려주며, `mixed_mode()`는 차동·공통 모드 포트 `d_near`, `d_far`,
`c_near`, `c_far`(Sdd, Scc, Sdc, Scd)를 줍니다. [단일 비아](via.md)처럼 `f_max`를
기록하고 그 위 주파수는 거절합니다.

```python
import numpy as np
from sipi import DifferentialVia, DifferentialViaDocument, GroundViaRing, ViaDielectric, ViaMetal

mm = 1e-3
pair = DifferentialVia(
    metals=[ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'),
            ViaMetal('L3', 'plane'), ViaMetal('L4', 'signal')],
    dielectrics=[ViaDielectric(0.2*mm, 4.3), ViaDielectric(1.0*mm, 4.5), ViaDielectric(0.2*mm, 4.3)],
    drill_diameter=0.25*mm, pads={'L1': 0.45*mm, 'L4': 0.45*mm},
    antipads={'L2': 0.7*mm, 'L3': 0.7*mm},
    ground_vias=GroundViaRing(count=6, ring_radius=1.4*mm, drill_diameter=0.25*mm),
    entry='L1', exit='L4', pitch=1.0*mm,
)
result = pair.analyze(np.linspace(0, 4e9, 41))
sdd = result.mixed_mode().s[:, :2, :2]      # 차동 기준 임피던스 2 * z_ref
[(s.odd_impedance, s.even_impedance) for s in result.sections]
saved = DifferentialViaDocument(pair, np.linspace(0, 4e9, 41)).dumps()
```

`result.sections`는 구간마다 `PairSection` 하나를 담습니다. `top`과 `bottom`[m],
`role`(`'through'` 또는 `'stub'`), 2x2 `capacitance`[F]와
`inductance_per_length`[H/m], `loss_tangent`, `excess_capacitance`[F],
`odd_impedance`와 `even_impedance`[ohm]입니다. `result.pair_capacitance`는
`pair_capacitance_2d`(또는 `DifferentialVia.pair_capacitance()`)가 돌려주는
`PairCapacitance`입니다. 대칭화한 진공 2x2 `matrix`[F/m], 풀이의 원래 p/n
`asymmetry`, `mesh_nodes`, `coupling` = C'12/C'11을 담습니다.

`pair_capacitance_2d(drill_diameter, pitch, ring)`는 위와 같은 쌍과 고리에 대해 그 2D 진공 풀이만
실행합니다. 행렬은 대칭이고, 모든 Maxwell 정전용량 행렬처럼 상호 항은 음수이며, `coupling`은
상호 항을 대각 항으로 나눈 값입니다:

```python
from sipi import pair_capacitance_2d

ring = GroundViaRing(count=6, ring_radius=1.4*mm, drill_diameter=0.25*mm)
pair_c = pair_capacitance_2d(0.25*mm, 1.0*mm, ring)
assert pair_c.matrix.shape == (2, 2)
assert np.allclose(pair_c.matrix, pair_c.matrix.T)
assert pair_c.matrix[0, 1] < 0 < pair_c.matrix[0, 0]
assert pair_c.coupling == pair_c.matrix[0, 1]/pair_c.matrix[0, 0]
```

## 형상

`Via` 입력(적층, 드릴, pad, antipad, 백드릴, entry, exit)은 두 배럴에 똑같이 적용됩니다.
`pitch`(키워드, 필수)는 중심 거리이며, 배럴 `p`는 `x = −pitch/2`, `n`은 `+pitch/2`에
있습니다. 고리는 두 배럴 사이 중심에서 `ring_radius` 떨어져 있고, 접지 비아는 쌍 축에서
90° + 360°·k/count 각도에 있어 단면이 거울 대칭입니다. antipad는 배럴마다 원형이며 서로
겹치면 안 됩니다(`pitch`가 모든 pad·antipad·백드릴 지름보다 커야 함). 접지 비아는 두
배럴의 모든 pad·antipad·백드릴 구멍 밖에 있어야 합니다. 단일 비아의 판 쌍 규칙도
적용됩니다. 배럴이 두 판 사이 공동에 들어가면 접지 비아 4개 미만은 거절하며, 결과에는 단일 비아와 같은 [`warnings`](via.md#한계)가 붙습니다.

## 모델

1. **쌍 단면.** 두 배럴과 고리의 2D 유한요소 풀이(단일 비아 고리 풀이와 같은 이산화
   규칙, 단열 먼 원)로 진공 Maxwell 행렬 `C'`(2×2)와 `L' = μ0 ε0 C'⁻¹`을 구합니다.
   풀이의 p/n 비대칭(메시 때문, 1e-4 미만)을 기록한 뒤 평균으로 없앱니다.
2. **패드와 안티패드.** 배럴 하나를 단일 비아처럼 축대칭으로 풀되 동축 벽을
   **자기 반지름** `r_self = a exp(2π ε0 / C'11)`(다른 배럴 접지)에 둡니다. 그 구간별
   [초과 정전용량](via.md#패드와-안티패드)이 pad·antipad·배럴 끝·백드릴을 담습니다.
3. **결합 구간.** 각 구간은 `C = εr h C' + 초과분·I`(대각은 축대칭 구간 정전용량, 결합은
   2D 값), 위의 `L'`, `G = ω tanδ C`인 2도체 TEM 선로입니다. 구간마다 even/odd 모드
   임피던스를 기록합니다.
4. **조립.** 포트 사이 구간은 연쇄하고, 포트 너머 배럴은 결합된 열린 스텁으로 배럴마다
   이상 접합 하나씩을 써서 병렬로 붙입니다.

pad와 antipad를 두 배럴이 공유하므로 모델에 모드 변환이 없습니다. Sdc와 Scd는 반올림
수준에서 0입니다. 서로 다른 배럴, 타원·공유 antipad, 회전된 고리는 표현하지 않습니다.

## 상한 주파수

`frequency_limit()`는 단일 비아의 `return_loop`, `section_length` 규칙에 `pair_pitch`
규칙(유전율이 가장 큰 유전체에서 pitch + 드릴 ≤ λ/10)을 더합니다. 보통은 고리 지름이
여전히 상한을 정합니다.

## 저장 입력

`DifferentialViaDocument`는 `sipi.differential-via/1`로 `sipi.via/1`의 모든 필드에
`pitch`를 더해 저장합니다. `ViaDocument`는 `DifferentialVia`를, 그 반대도 거절하며
모르는·누락 필드는 `sipi.via/1`과 같이 거절합니다. `DifferentialViaResult.record()`는
`sipi.differential-via-result/1`(2D 행렬, 비대칭, 자기 반지름, C·L'·초과분·모드
임피던스를 담은 구간, `f_max`와 근거)을 줍니다.

## 검증

- **V4 독립 2D FEM.** 쌍 세 개(pitch 0.8–2 mm, 접지 비아 6–10개)를 scikit-fem
  12.0.2(BSD-3-Clause), 따로 만든 Delaunay 메시 위 2차 요소로 풀었습니다
  (`tests/sipi/reference_values/scikit_fem/via_pair_2d.py`, 마지막 세분 변화
  0.004 % 이하). 세분 0에서 자기 항은 0.087 % 이내(기준 0.15 %), 상호 항은 0.15 % 이내
  (기준 0.25 %)이고 세분 1에서 둘 다 약 4분의 1로 줄어듭니다.
- **단일 비아 극한.** 고리를 각 배럴 바깥 0.9 mm에 두면 `C'12/C'11`이 −0.19(pitch
  1 mm)에서 −0.0074(8 mm)로 줄고, 4포트의 p 경로가 같은 구간으로 만든 단일 비아에
  다가갑니다(차이 2 mm에서 2.4e-4, 8 mm에서 2.5e-6, 누화 4.9e-3 → 4.9e-4).
- **V1 극한.** 저주파에서 `Sdd11 → (jω L_d/Zd − (jω C_d + G_d) Zd)/2`,
  `L_d = 2(L'11 − L'12) h_through`, `C_d = Σ (C11 − C12)/2`, `Zd = 2 z_ref`.
- **V7 내부 일관성.** Sdc = Scd = 0(1e-12), S 가역, 무손실 쌍은 1e-10까지 유니터리,
  손실 쌍은 수동, 구간 대각은 단일 배럴의 축대칭 구간과 같고, entry/exit를 바꾸면
  포트가 정확히 뒤바뀝니다.
- **V6 독립 전파 해석.** 단일 비아 V6의 독립 유한요소 전파 해석(별도 프로세스로만 돌리고
  결과로 비교)을 쌍으로 넓혀(배럴 둘, 홀·짝 TEM 포트 모드, 고정구의 `Zd`, `Zc` 기준 혼합
  모드 S, SIPI를 그 기준으로 재정규화) 쌍 세 개(pitch 1.0 mm·접지 비아 6개 1.4 mm, 위의
  예; 0.8 mm·6개 1.0 mm; 1.6 mm·8개 1.6 mm)를 `f_max`(4.63, 6.66, 4.34 GHz)까지 계산 전에
  등록한 기준으로 비교했습니다. 차동: `|ΔSdd11|, |ΔSdd21| ≤ 0.05`와 3°를 세 쌍 모두
  통과했고 최대 0.045, 2.62°이며 모델은 5.5–9 GHz까지 쓸 수 있었습니다. 공통 모드
  (`|ΔScc11|, |ΔScc21| ≤ 0.05`, 따로 판정)는 0.8·1.6 mm 쌍은 통과, 1.0 mm 쌍은 `f_max`
  한 점에서 실패했습니다(`|ΔScc21|` 0.0506). 차이는 저주파부터 매끄럽게 커지며, SIPI의
  `|Sdd11|`이 더 크고 위상이 늦습니다(보드 통과 시간의 0.17–0.22배). 메시 세분에 따른
  기준 해 변화는 최대 0.0025입니다. 저장 기준값:
  `tests/sipi/reference_values/ngsolve/via_pair_fullwave.json`.
