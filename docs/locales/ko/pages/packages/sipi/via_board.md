# 보드 위의 단일 비아 (`sipi.via/2`)

[English](../../../../packages/sipi/via_board.md) · [단일 비아 (`sipi.via/1`)](via.md) · [평면 쌍 임피던스](plane_pair.md)

`BoardVia`는 [단일 비아](via.md)에 선택 입력 `board`를 더한 것입니다. `board`는 보드 외곽, 그 가장자리 조건(`rim`),
비아와 접지 비아가 보드 위 어디에 있는지를 정합니다. 보드가 있으면 배럴이 지나는 모든 평면 쌍 공동 구간에 그 공동의
임피던스를 씁니다. 그래서 보드 외곽과 공동이 만드는 공진이 경고가 아니라 결과에 들어갑니다. 보드가 없으면
`BoardVia`와 `sipi.via/2`는 `sipi.via/1`과 똑같은 결과를 냅니다.

```python
import numpy as np
from sipi import (Board, BoardVia, BoardViaDocument, GroundViaRing, PlaneConductor,
                  ViaDielectric, ViaMetal, circle)

mm = 1e-3
via = BoardVia(
    metals=[ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'),
            ViaMetal('L3', 'plane'), ViaMetal('L4', 'signal')],
    dielectrics=[ViaDielectric(0.15*mm, 4.0, 0.01), ViaDielectric(0.4*mm, 4.0, 0.01),
                 ViaDielectric(0.15*mm, 4.0, 0.01)],
    drill_diameter=0.25*mm, pads={'L1': 0.5*mm, 'L4': 0.5*mm},
    antipads={'L2': 0.7*mm, 'L3': 0.7*mm},
    ground_vias=GroundViaRing(count=4, ring_radius=0.6*mm, drill_diameter=0.25*mm),
    entry='L1', exit='L4',
    board=Board(circle((0, 0), 4*mm), rim='shorted', via_position=(0, 0),
                ground_start_angle_deg=45),
    plane_conductor=PlaneConductor(conductivity=5.8e7, thickness=35e-6))   # 또는 None
f_max, basis = via.frequency_limit()
result = via.analyze(np.linspace(0, 10e9, 11))
result.network                         # 2포트 LineNetwork ('entry', 'exit')
cavity, = result.cavities              # L2-L3: 주파수별 임피던스(ohm), 공진(Hz)
result.record()['cavities'][0]['resonances_hz']
saved = BoardViaDocument(via, np.linspace(0, 10e9, 11)).dumps()
```

## 입력

`sipi.via/1`의 모든 입력([입력](via.md#입력))에 다음을 더합니다.

- `board`: `Board(outline, rim, via_position, ground_start_angle_deg=0)`.
  - `outline`은 `circle` 또는 다각형 꼭짓점이고 단위는 m입니다. `via_position`과 같은 좌표계입니다.
  - `rim`에는 기본값이 없습니다. `'shorted'`(비아 울타리나 금속 벽이 외곽을 따라 두 평면을 잇는 경우), `'open'`(맨
    보드 가장자리), `'matched'`(외곽에서 반사가 없는 경우, 무한 평면 쌍과 같음. 비아를 중심으로 한 원만 받음) 중 하나를
    적어야 합니다. 반지름 8 mm 원형 보드에서 단락과 열린 가장자리는 첫 공진을 9.5 GHz와 약 3 GHz로 갈라 놓습니다.
    그래서 사용자가 정합니다.
  - 접지 비아는 `via_position`을 둘러싼 고리 위에 놓입니다. 첫 비아는 +x에서 `ground_start_angle_deg`만큼 돈 방향에
    있고, 나머지는 같은 간격으로 반시계 방향에 놓입니다. 배럴과 모든 접지 비아 드릴 원은 외곽 안쪽에 있어야 합니다.
- `plane_conductor`: 평면 구리의 `PlaneConductor(conductivity, thickness)`입니다. `None`이면 평면을 무손실로 봅니다.

보드가 있으면 배럴이 공동을 적어도 하나 지나야 합니다. 공동은 적층에서 이웃한 두 평면 사이입니다(그 사이에 신호층이
있어도 됩니다). `sipi.via/1`의 접지 비아 네 개 규칙은 그대로입니다.

## 모델

**공동**은 적층에서 이웃한 두 평면 사이의 층 묶음입니다. 두께는 `d = Σ t_i`이고, 유전율은 층들의 직렬 결합
`ε_eff = d / Σ (t_i / ε_i)`, `ε_i = ε_r,i (1 − j tanδ_i)`입니다.

공동은 보드 외곽과 보드의 `rim`을 가진 [`PlanePair`](plane_pair.md)입니다. 배럴은 도체 포트(드릴 원, 한 전위)이고
접지 비아는 각각 단락(드릴 원에서 V = 0)입니다. 이 평면 쌍의 포트 임피던스 `Z_c(f)`는 배럴 전류 1 A당 배럴 위치의 두
평면 사이 전압입니다.

공동 안에 있는 높이 `h`의 배럴 구간은 π 회로가 됩니다.

```
병렬 Y/2  —  직렬 Z_c h / d  —  병렬 Y/2,      Y = jωC (1 − j tanδ)
```

`C`와 `tanδ`는 `sipi.via/1`과 같은 축대칭 풀이에서 나온 그 구간의 정전용량과 손실 탄젠트입니다. 그 구간의 동축
인덕턴스는 쓰지 않습니다. 낮은 주파수에서 `Z_c / (jω)`는 `μ0 d / (2π) ln(r_eq / a)`, 곧 그 공동의 `sipi.via/1`
인덕턴스에 다가갑니다. 그래서 공진에서 먼 주파수에서는 두 버전이 같은 값을 냅니다.

공동 밖 구간은 `sipi.via/1`의 동축 선로를 그대로 씁니다. 배럴이 들어가기만 하고 지나지 않는 공동(두 평면 사이에서
끝나는 백드릴)의 구간도 같으며, 그런 공동은 경고로 기록합니다.

`f = 0`에서 `Z_c`는 정적 장을 따라 퍼진 평면의 직류 면저항입니다(무손실 평면이면 0).

평면 쌍 메시는 드릴 원에서부터 커집니다(가장자리 `min(drill) / 16`, 거리 1당 0.08씩 증가). 메시는 `f_max`와 가장 높은
주파수 중 큰 쪽에서 파장당 20칸 이상이 되도록 잡습니다. 그래서 한 주파수의 결과가 스윕의 다른 주파수에 따라 바뀌지
않습니다. `refinement`는 다른 메시와 함께 이 메시도 절반으로 줄입니다.

## 상한 주파수

`frequency_limit()`는 `sipi.via/1`의 규칙([상한 주파수](via.md#상한-주파수와-거절-입력))에서 시작해 다음을 바꿉니다.

| 기준 | 보드가 있을 때 |
| --- | --- |
| `return_loop` | 동축 귀환을 쓰는 배럴 구간이 하나라도 있을 때만 남습니다. 지나는 공동에서는 고리 대신 풀어 낸 평면 쌍을 씁니다 |
| `section_length` | 그대로 |
| `cavity_sheet` | 지나는 공동마다 두께 ≤ 파장/10. 시트 모델은 두께 방향으로 장이 고르다고 봅니다 |
| `plane_mesh` | 지나는 공동마다 메시 칸 ≤ 파장/20. 구성상 늘 맞고, 확인용으로 기록합니다 |

## 결과와 기록

`analyze()`는 `BoardViaResult`(`ViaResult`)를 돌려줍니다. `cavities`에는 지나는 공동마다 `Cavity`가 하나씩 있습니다.
여기에는 두 평면과 높이, `eps_eff`, 공동 안 구간 번호, `impedance`(`Z_c`, ohm, 주파수별), `resonances`(Hz, 풀어 낸
주파수까지, 배럴은 열고 접지 비아는 단락한 상태, 정합 가장자리에서는 없음), 평면 메시 절점 수, 평면 쌍 경고가 들어
있습니다. `record()`는 `sipi.via-result/2`입니다. `sipi.via-result/1`의 필드에 `board_rim`, `local_crossing_correction`
(`"none"`), `cavities`를 더합니다.

보드가 있을 때의 경고:

- `sipi.via/1`의 공동 경고는 뺍니다. 공동이 모델 안에 있기 때문입니다.
- **열린 가장자리, 무손실 공동:** 실제 열린 가장자리의 복사 손실은 모델 밖이므로 공진 봉우리가 실제보다 큽니다.
- **두 평면 사이에서 끝나는 배럴:** 그 공동은 동축 모델을 씁니다.
- **고리 반지름 ≥ 1.0 mm:** `sipi.via/1`처럼 남깁니다.
- 평면 쌍 경고(수동성, 표피 깊이, 포트 크기)는 공동 이름을 앞에 붙여 옮깁니다. 일정한 손실 탄젠트를 인과가 아니라고
  알리지는 않습니다. `sipi.via/1`처럼 비아 전체의 유전체 모델이기 때문입니다.

## 저장 입력

`BoardViaDocument(via, frequency, z_ref=50., refinement=0)`는 `sipi.via/1`의 필드를 `schema: "sipi.via/2"`로 저장하고,
`ground_vias.start_angle_deg`(보드가 있을 때만)와 `null`일 수 있는 필드 두 개를 더합니다.

```json
"board": {"outline": {"circle": {"center": [0, 0], "radius": 0.004}},
          "rim": "shorted", "via_position": [0, 0]},
"plane_conductor": {"conductivity": 5.8e7, "thickness": 3.5e-5}
```

다각형 외곽은 `{"polygon": [[x, y], ...]}`입니다. `sipi.via/1` 문서는 그대로 읽힙니다. 네트워크 묶음
(`sipi.network-assembly`, 회로)은 `sipi.via/1`만 받으므로, 보드 비아가 있는 채널은 Python에서 `cascade_networks`로
조립합니다.

## 모델 밖

- 배럴이 평면을 지나는 곳의 3차원 장(안티패드 구멍, 전류 몰림). `local_crossing_correction`은 `"none"`입니다.
- 같은 평면 위의 다른 비아, 디커플링 커패시터, 전원과 공동의 결합([`sipi.pdn`](pdn.md)은 별도).
- 열린 보드 가장자리의 복사. 정합 가장자리는 바깥으로 나가는 파의 축대칭 성분만 정확히 다룹니다.
- 고리 하나에 놓이지 않은 접지 비아.
