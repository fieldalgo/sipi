# 비아로 이은 여러 층의 DC 전압 강하 (실험)

[English](../../../../../packages/sipi/plane_stack.md) · [DC 전압 강하 안내](../../../../../power-plane-drop.ko.md) · [전원면](overview.md#전원면-dc-전압강하ir-drop)

`sipi.plane_stack`은 [`PowerPlane`](overview.md#전원면-dc-전압강하ir-drop)의 구리 평면 한 장을
비아로 이은 여러 구리 층으로 넓힙니다. 층마다 외곽, 구멍, 두께, 전도도, 높이가 따로 있습니다.
전원과 부하는 어느 층에나 둘 수 있고, 부하는 접지 층으로 전류를 돌려보낼 수 있습니다.
결과는 부하마다 걸리는 전압, 층마다 전압과 손실, 비아마다 전류입니다. **실험 기능**입니다.
`sipi` 최상위에서 내보내지 않으며 이름이 바뀔 수 있습니다.

```python
from sipi.plane import circle, rectangle_outline
from sipi.plane_stack import Layer, Load, PlaneStack, StackSource, Via

board = rectangle_outline(0, 0, 0.06, 0.04)            # 60 x 40 mm
pad = lambda x, y, r: circle((x, y), r, 32)
layers = [Layer("top", board, 35e-6, z=0.0, holes=(rectangle_outline(0.025, 0.01, 0.032, 0.032),)),
          Layer("inner", board, 35e-6, z=0.2e-3),
          Layer("gnd", board, 35e-6, z=0.4e-3)]
sources = [StackSource("vrm", "top", pad(0.006, 0.006, 0.002), 1.0),
           StackSource("vrm_gnd", "gnd", pad(0.006, 0.012, 0.002), 0.0)]
loads = [Load("cpu", 10.0, ("inner", pad(0.048, 0.026, 0.003)), ("gnd", pad(0.048, 0.026, 0.003))),
         Load("mem", 3.0, ("top", pad(0.05, 0.008, 0.0015)))]
vias = [Via(f"v{k}", pad(x, y, 1.5e-4), ("top", "inner"), drill=0.3e-3, plating=25e-6)
        for k, (x, y) in enumerate([(0.040, 0.020), (0.044, 0.020), (0.040, 0.032), (0.044, 0.032)])]
result = PlaneStack(layers, sources, loads, vias).solve()
for name, load in result.loads.items():
    print(f"{name}: {load['voltage'] * 1e3:.2f} mV across the load")
for s in result.segments:
    print(f"{s['via']}: {s['current']:.3f} A, {s['resistance'] * 1e3:.3f} mΩ")
print(f"copper and barrel loss {result.power_loss:.4f} W")
```

출력:

```text
cpu: 978.14 mV across the load
mem: 988.17 mV across the load
v0: 2.406 A, 0.160 mΩ
v1: 2.552 A, 0.160 mΩ
v2: 2.522 A, 0.160 mΩ
v3: 2.520 A, 0.160 mΩ
copper and barrel loss 0.2541 W
```

1 V 레귤레이터가 위층에 전원을 넣고, 비아 네 개가 cpu의 10 A를 안쪽 층으로 나릅니다. cpu의 전류는
접지 층을 지나 레귤레이터의 접지 패드로 돌아갑니다. cpu에 걸리는 전압 978 mV에는 위층과 안쪽 층의
공급 강하, 비아, 접지 층의 귀환 강하가 모두 들어 있습니다.

## 모델

- **층.** 층마다 `PowerPlane`의 얇은 판(구리 면 안에서 div(σ t grad V) = 0)이며, 같은 방식으로
  메시를 만들고 풉니다. `z`는 구리 두께 중심의 높이(m)이고 배럴 길이를 정하는 데만 씁니다.
- **비아.** 비아는 준 순서대로 두 개 이상의 층을 잇고, 층마다 같은 접점 `shape`를 씁니다. 접점은
  구멍(배럴 반지름의 `circle` 또는 다각형)이거나 외곽의 곧은 토막(`edge`)입니다. 부하처럼 전류는
  접점 가장자리에 고르게 퍼져 들어가거나 나오고, 접점 전압은 그 가장자리의 평균입니다. 점 접촉은
  두지 않습니다. 점 접촉의 전압은 log(1 / 반지름)처럼 커지고 메시에 따라 달라집니다.
- **배럴 저항.** 이웃한 층 한 쌍이 한 토막이며, 저항은 |Δz| / (σ π (r_o² − r_i²))입니다
  (`barrel_resistance`). 여기서 r_o = 드릴 / 2, r_i = r_o − 도금이고, 도금 ≥ r_o이면 채운 비아입니다.
  토막마다 값 하나씩 `resistances`로 직접 줄 수도 있습니다. 병렬 비아는 비아를 하나씩 따로 둡니다.
- **전원과 부하.** `StackSource`는 한 층의 접점을 정한 전압으로 유지합니다. `Load`는 공급 접점에서
  전류를 끌어가고, `ret`이 있으면 다른 층의 접점으로 돌려보냅니다. 부하 전압은 공급 접점 평균에서
  귀환 접점 평균을 뺀 값입니다.
- **그물.** 비아로 이어진 층들이 한 그물이며, 그물마다 전원이 있어야 합니다. 자기 전원이 없는 층
  (비아로만 전원을 받는 안쪽 평면)은 비아 전류에 따라 떠 있습니다.
- **풀이.** 문제가 선형이므로 층마다 바꾸지 않은 2D 풀이를 씁니다. 전원과 부하로 한 번, 비아
  접점마다 단위 전류로 한 번씩 풉니다. 비아 전류는 작은 연립에서 나옵니다. 토막마다 배럴 법칙,
  떠 있는 층마다 알짜 전류 0입니다. 그 전류로 층마다 한 번 더 푼 결과가 보고하는 모든 수치입니다.
  비아 없는 한 층은 그 평면의 `PowerPlane.solve`와 정확히 같습니다.

## 결과

`PlaneStack.solve(**mesh_options)`는 `PowerPlane.mesh` 옵션을 모든 층에 쓰고 `PlaneStackResult`를
돌려줍니다.

| 필드 | 내용 |
|---|---|
| `layers` | 층마다 `mesh`, `potential`(V), `current_density`(A/m²), `power_loss`(W), `min_v`, `max_v`, 그리고 `contacts`: 전원·부하·비아 접점마다 `mean`, `min`, `max` 전압과 그 층으로 들어가는 `current`(A) |
| `segments` | 배럴 토막마다 `via`, `upper`, `lower`, `resistance`(Ω), `current`(A, upper에서 lower로), `voltage`(V), `power`(W) |
| `loads` | 부하마다 `supply_v`, `return_v`(귀환이 없으면 `None`), `voltage`, `current` |
| `power_loss` | 모든 층의 구리 손실과 모든 배럴 손실의 합(W) |

## 저장 문서 `sipi.ir-drop/2`

`sipi.ir_drop_document.IRDropStackDocument`는 스택을 `sipi.ir-drop/2`로 저장합니다. 필드는
[DC 전압 강하 안내](../../../../../power-plane-drop.ko.md#비아로-이은-여러-층)에 있습니다. `sipi run`은 부하마다
`supply_v`, `return_v`, `voltage_v`, `drop_v`(공급 그물과 귀환 그물의 전원 전압 차에서 `voltage_v`를 뺀 값, 그물에 전원이
여럿이면 null), 층마다 전압, 손실, 접점, 최대 전류 밀도, 그리고 비아 토막마다 값을 줍니다. `output.field`는 층마다 지도를 더합니다.
비아 없는 한 층 문서는 같은 평면의 `sipi.ir-drop/1`과 같은 수치를 냅니다(`tests/sipi/test_ir_drop_stack_document.py`).
웹 앱의 **DC 전압 강하** 패널이 이 문서를 만들고 실행합니다([전원 공급](../../../../../../workbench/POWER.ko.md#dc-전압-강하)).

## 검증 (`tests/sipi/test_plane_stack.py`)

- **한 층.** 같은 평면을 한 층 스택으로 풀면 `PowerPlane.solve`와 비트까지 같습니다. 전위, 전류
  밀도, 손실, 모든 단자 값이 같습니다.
- **비아 하나로 이은 두 스트립.** 강하가 직렬 저항 L1/(σ1 w t1) + R_via + L2/(σ2 w t2)와 10⁻⁹ 안에서
  맞습니다. 배럴 식과 직접 준 저항 모두, 세 층을 지나는 비아에서도 그렇습니다.
- **병렬 비아.** 거의 이상적인 두 평면 사이의 비아 하나, 둘, 넷이 1/Σ(1/R_k)와 10⁻⁶ 안에서 맞습니다.
- **보존.** 층마다 전원, 부하, 비아 전류의 합이 10⁻⁹ 안에서 0이고, 토막마다 V = R i입니다.
- **대칭 비아.** 대칭인 비아 두 개는 약 1e-5까지만 전류를 똑같이 나누고, 그 차이는 메시에 따라 다릅니다.
  메시가 거울상이 아니기 때문입니다.

메시 수렴과 독립 3D 전도 비교를 포함한 사전 등록 연구는 연구 기록과 함께 보관합니다.

## 한계

- DC만 다룹니다. 층마다 2D 판이므로 구리 두께 방향이나 배럴 벽을 따라 퍼지는 전류는 없습니다.
- 온도는 없습니다. 평면 온도 모델도 비아 발열도 넣지 않습니다.
- 접점은 실제 패드의 전류 분포가 아니라 부하의 균일 전류를 씁니다.
- 2D 모델은 비아 접점 둘레의 퍼짐 저항을 크게 잡습니다. 사전 등록한 3D 비교에서 스트립과 배럴을 넘는 퍼짐은
  3D 값의 2.24배(V6), 1.31배(V8)였습니다. 원인은 세 가지입니다. 접점 구멍만큼 구리가 빠지고, 접점 전류를
  둘레에 고르게 두며, 판에 두께가 없습니다. 비아 배럴 저항과 비아 사이 판 저항은 모델에 들어 있으므로, 비아의
  퍼짐 항은 높게 잡은 값으로 보고, 비아끼리나 부하와 가까울 때 비아의 전류 몫은 근사로 보세요. 실제 배럴은
  균일 접점 전류보다 등전위에 가까워서, 판 전류가 비아 옆을 지나갈 때 차이가 납니다. 접점 구멍은 비아가 잇는
  모든 층에서 구리를 뺍니다.
- 어떤 층을 잇지 않고 지나가기만 하는 비아는 그 층에 여유 구멍(반패드)을 구멍으로 주어야 합니다.
- 비아 접점마다 층 풀이가 하나씩 늘어납니다. 비아 접점이 n개인 층은 n + 2번 풉니다. 한 스택은
  층 32개, 층마다 비아 접점 200개, 토막 400개까지입니다. 위 예에서 비아를 1 mm 격자에 두고 기본 메시로
  잰 시간(2026-12-31, Linux, 스레드 하나): 네이티브에서 비아 25개 17초, 50개 51초, 100개 158초, 웹 앱의
  브라우저 엔진에서 25개 26초, 100개 225초입니다. 그 컴퓨터에서 워크벤치 5분 한도 안이지만 가깝습니다.
