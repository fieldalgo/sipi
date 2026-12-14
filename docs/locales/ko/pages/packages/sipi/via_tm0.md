# 축대칭 전파(full-wave) 문제로 푼 단일 비아 (`sipi.via_tm0`)

[English](../../../../../packages/sipi/via_tm0.md) · [단일 비아 (`sipi.via/1`)](via.md) · [보드 위의 단일 비아 (`sipi.via/2`)](via_board.md)

`sipi.via_tm0`는 [단일 비아](via.md)를 `Via.analyze`의 준정적 동축 구간 대신 (r, z) 자오면의 전파 문제,
즉 회전체의 TM0 장으로 풉니다. `Via`를 OpenPhysics `em.tm0_axisymmetric` 문서로 바꾸고 `simcase.run`으로
실행하므로, 그 문서 종류가 있는 OpenPhysics `simcase` 패키지가 설치되어 있어야 합니다. 주어진 적층에서
비아 모델을 확인할 때 씁니다. 더 느리고(몇 초에서 수십 분) 나타낼 수 있는 비아도 더 적습니다.

이 모듈은 `sipi.via_tm0`로 쓰며 `sipi` 최상위에서 내보내지 않습니다.

```python
import numpy as np
from sipi import GroundViaRing, Via, ViaDielectric, ViaMetal
from sipi.via_tm0 import analyze_via_tm0, via_tm0_document

mm = 1e-3
via = Via([ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'plane'), ViaMetal('L4', 'signal')],
          [ViaDielectric(0.15*mm, 4.0, 0.01), ViaDielectric(0.4*mm, 4.0, 0.01), ViaDielectric(0.15*mm, 4.0, 0.01)],
          0.25*mm, {'L1': 0.5*mm, 'L4': 0.5*mm}, {'L2': 0.7*mm, 'L3': 0.7*mm},
          GroundViaRing(4, 0.6*mm, 0.25*mm), 'L1', 'L4')
f = np.array([1e8, 1e9, 2e9])
doc = via_tm0_document(via, f, metal_thickness=35e-6)       # em.tm0_axisymmetric 문서(dict)
result = analyze_via_tm0(via, f, metal_thickness=35e-6)     # simcase 필요
result.network                    # 2포트 LineNetwork ('entry', 'exit'), 50 ohm, exp(+j omega t)
result.engine_scattering          # simcase의 S, exp(-i omega t), 도입선 끝의 포트 ('top', 'bottom')
result.record()['f_max_hz']
```

## 모델

- **귀환 경로.** 접지 비아 고리는 `Via.equivalent_radius()`의 등가 반지름 r = r_eq에 있는 도체 벽입니다.
  비아 모델이 쓰는 것과 같은 등가 반지름입니다(`ring_refinement`를 그대로 넘김). 그래서 비아 모델과의
  비교는 고리 근사가 아니라 TEM 구간 근사를 확인합니다.
- **적층.** 유전층마다 eps_r (1 − j tan_delta)인 직사각형입니다. 배럴, 패드, 앤티패드 바깥의 평면은 완전
  도체입니다. 모든 금속은 두께 영인 높이를 가운데로 한 `metal_thickness`(m, 필수) 두께의 판입니다. 안쪽
  금속은 이웃한 두 유전층에서 절반씩 가져가고, 바깥 금속은 절반만큼 밖으로 나옵니다. 두께는 모든 유전층보다
  얇아야 합니다.
- **포트.** 포트마다 배럴이 공기 동축 도입선(안 반지름 드릴/2, 바깥 r_eq)으로 이어지며, 도입선은 그 층의
  바깥 구리면에서 3 r_eq 길이입니다. 계산기의 동축 TEM 포트는 도입선 끝에 있습니다. 네트워크는 해석적 공기
  선로로 바깥 구리면에 기준면을 옮기고, exp(+j omega t)로 켤레를 취한 뒤, 도입선의
  Z0 = eta0 ln(r_eq/a)/(2 pi)에서 `z_ref`로 재정규화합니다(식은 모듈 docstring).
- **메시.** `refinement` 0–3은 한 단계마다 크기를 반으로 줄입니다. 요소 크기는 r_eq/8이고, 이웃한 층 사이의
  모든 경계면에서 `metal_thickness`로 시작하는 거리 그레이딩이 있습니다(각 경계면은 그 금속의 패드·앤티패드
  가장자리로 이어집니다).

### 포트 기준

`sipi.via/1`의 포트는 패드 층의 배럴이고 그 너머에 열린 배럴 끝이 있으며, `ViaResult.end_capacitance`가 그
끝 너머의 장입니다. 여기서는 배럴이 정합된 동축 선로로 이어지므로 그 열린 끝이 없습니다. 바깥 패드 면에서
도입선으로 퍼지는 가장자리 장은 결과에 남습니다. 비아 모델과 S를 비교하려면 비아 모델의 `end_capacitance`를
각 포트의 병렬 어드미턴스로 빼십시오(아래 검증과 같은 방법).

## 상한 주파수와 거부되는 입력

`analyze_via_tm0`와 `via_tm0_document`는 0 < f ≤ `Via.frequency_limit()`의 `return_loop` 한계만 받습니다.
벽이 고리를 대신할 수 있는 범위가 거기까지입니다. `section_length` 규칙은 준정적 모델의 규칙이므로
`f_max_basis`에 기록만 하고 적용하지 않습니다. 메시 전에 이름을 밝혀 거부하는 입력:

| 입력 | 이유 |
|---|---|
| 안쪽 층의 `entry` 또는 `exit` | 그 층에서 배럴을 떠나는 트레이스는 축대칭 동축 포트로 나타낼 수 없습니다. 안쪽 출구 아래에 스텁이 있는 비아는 나타낼 수 없습니다 |
| 백드릴 비아 | 출구가 반드시 안쪽 층에 있습니다 |
| 보드가 있는 `BoardVia` | 보드 외곽의 공동 공진은 등가 벽 모델 밖입니다. [`sipi.via/2`](via_board.md)를 쓰십시오 |
| `plane_conductor`가 있는 `BoardVia` | 여기서 금속은 완전 도체입니다 |
| f = 0, `return_loop` 위의 f, 모든 유전층보다 얇지 않은 `metal_thickness`, 0–3 밖의 `refinement` | 동축 포트에는 파동이 필요합니다. 위 설명 참고 |

평면 쌍 공동에 들어가는 배럴을 둘러싼 접지 비아가 네 개보다 적으면 `Via`를 만들 때 이미 거부됩니다.

## 결과와 기록

`ViaTM0Result`는 `network`, `engine_scattering`(F, 2, 2)과 `engine_ports`, 푼 `document`, `equivalent_radius`,
`coax_impedance`[ohm], `lead_in_length`[m], `metal_thickness`[m], `refinement`, `mesh_nodes`, `f_max`[Hz]와
`f_max_basis`, `warnings`(비아 모델의 경고)를 담습니다. `record()`는 S 파라미터 없는 JSON 요약
`sipi.via-tm0-result/1`을 줍니다.

## 검증 (`tests/sipi/test_via_tm0.py`)

기준은 어떤 결과보다 먼저 등록했습니다. 기본 시험:

- **동일성.** 엔진의 S가 만든 문서를 `simcase.run`으로 푼 결과와 비트 단위로 같고, 네트워크가 밝힌 기준면
  이동·켤레·재정규화와 1e-13 안에서 같습니다.
- **일관성.** max |S − Sᵀ| ≤ 1e-10, I − SᴴS의 고윳값 ≥ −1e-10. entry와 exit를 바꾸면 포트가 비트 단위로
  뒤바뀝니다. 거부 조건.

비아 모델(`Via.analyze`, refinement 0, 두 포트에서 `end_capacitance`를 뺌)과 세 적층에서 비교했습니다.
[비아 모델의 독립 정전용량 확인](via.md#검증)의 4층 적층(8개 고리, 1.17 mm), 같은 확인의 8층 적층에 포트를
L1과 L8에 둔 것(8개 고리, 1.51 mm), [보드 위의 비아](via_board.md) 예의 4층 적층을 보드 없이 쓴 것(4개 고리,
0.6 mm, tanδ 0.01)입니다. TM0는 refinement 2, 구리 35 µm, f_max까지 21개 주파수입니다. f_max/4 아래의 S 비교는
`SIPI_VIA_TM0_V2=1`일 때만 정의되는 시험이고(사례당 18–98분), 나머지 행은 한 번 측정한 값이며 단언하지 않습니다:

| 확인 | 기준 | 측정값 | |
|---|---|---|---|
| f_max/4 아래의 S | \|ΔS21\|, \|ΔS11\| ≤ 0.02 | 0.0074, 0.0092; 0.0059, 0.0107; 0.0103, 0.0121 | 충족 |
| 10 MHz의 전체 병렬 정전용량 Im(ΣY)/ω | 끝 정전용량을 뺀 비아 모델 C의 1 % 안 | +14.7 %, +19.9 %, +20.1 % | **미충족** |
| 메시 수렴, refinement 0, 1, 2 | f ≤ f_max/4의 모든 주파수에서 마지막 변화 ≤ 앞 변화의 1/3 | 비 0.348, 0.354, 0.367 | **미충족** |
| 모든 refinement에서 상반성·수동성 | 1e-10 | ≤ 4.3e-13 | 충족 |

미충족은 기준을 바꾸지 않고 기록합니다.
- **정전용량.** TM0 정전용량은 끝 정전용량을 뺀 비아 모델과 빼지 않은 비아 모델 사이에 있습니다(빼지 않은
  값 대비 +4.8 %, +9.9 %, +4.2 %). refinement를 올리면 줄고(예: +17.3, +15.4, +14.7 %), 구리가 얇으면 줄어듭니다
  (10 µm, refinement 1에서 +7.9 %, +9.5 %). 확인하지 않은 가설: TM0 포트에는 비교에서 빼는 바깥 패드 면의
  가장자리 장이 남고, 구리 두께는 두께 영인 비아 모델에 없는 가장자리 면적을 더합니다.
- **수렴.** 비가 모든 주파수에서 같아, 관측 차수는 기준이 요구하는 1.58이 아니라 약 1.4–1.5입니다.
  refinement 1과 2 사이의 변화는 최대 2.3e-4(4층 사례), 1.2e-3(8층 사례)입니다.

f_max/4 위(보고만)에서는 S 차이가 f_max에서 0.027–0.050까지 커집니다.

**확립되지 않음:** 독립적인 3차원 전파(FDTD) 기준과의 일치(f_max 아래 |S21| 0.5 dB, 5° 안, 접지 비아
고리를 개별 비아로 모델링). 기준 자체의 곧은 동축 자기 점검이 기대값을 충족하지 못해 비교를 실행하지 않았습니다.

## 한계

- **나타낼 수 없음:** 안쪽 층의 포트(따라서 출구 아래에 스텁이 있는 모든 비아)와 백드릴 비아. 그래서 비아
  모델 정전용량 확인의 8층 스텁 관통 비아와 백드릴 비아는 비교하지 않습니다.
- 접지 비아 고리는 등가 벽입니다. 보드 외곽 공동 공진, 평면 쌍 모드가 새는 고리(`return_loop` 위),
  고리 자체의 인덕턴스 오차([비아 모델의 한계](via.md#한계) 참고)는 모델 밖입니다.
- **비아 모델과의 일치는 전 대역이 아닙니다.** f_max/4 아래에서는 S 파라미터가 0.02 안에서 일치하지만, 그
  위에서는 f_max에서 최대 0.05까지 다릅니다. 이 경로의 저주파 전체 정전용량은 끝 정전용량을 뺀 비아 모델
  정전용량보다 15–20 % 큽니다(끝을 포함한 비아 모델 정전용량보다 4–10 % 큼). 관측된 메시 수렴 차수는 약
  1.4–1.5로, 등록한 refinement당 1/3 비율에 못 미칩니다.
- 완전 도체(도체 손실 없음). 유전 손실 탄젠트는 주파수에 따라 일정합니다.
- 실행 시간과 메모리는 `refinement`에 따라 빠르게 늘어납니다. 공유된 4코어에서 refinement 2는 21개 주파수에
  18–98분, 최대 약 5 GB가 걸렸고, 이런 실행 두 개를 동시에 돌리면 15 GB 메모리 한도를 넘었습니다.
