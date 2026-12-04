# 6. 임피던스 계산의 메시·상자 의존성 확인하기

[English](../../../../../../packages/sipi/tutorials/06-reading-accuracy.md)

<span id="6-결과의-정확도-읽기"></span>

[안내서](README.md) · 이전: [5. 계산 저장·재실행](05-saved-inputs-and-receipts.md) ·
다음: [7. 선로 네트워크 계산](07-line-s-parameters.md)

임피던스 목표나 공차 연구 결과를 받아들이기 전에 수치 설정에 따라 답이 얼마나 변하는지
확인합니다. [1편](01-first-microstrip.md)의 선폭 0.35 mm 마이크로스트립으로 기본 메시,
세분 메시, 다른 외곽 경계를 비교합니다. 이런 민감도를 독립 기준 해와 비교해 잰 오차와
구별하는 것이 목표입니다. 재료·금속 모델의 불확실성은 메시를 세분해도 없어지지 않습니다.

## 메시

기본 메시로 한 번, 세 메시 크기를 모두 절반으로 줄여 한 번 풉니다.

```python
from sipi import microstrip

def section():
    return microstrip(width=0.35e-3, substrate_height=0.2e-3, eps_r=4.3, thickness=35e-6)

cs = section()
default = cs.mesh_settings()
z_default = cs.analyze().z0
halved = {key: default[key] / 2 for key in ("edge_size", "far_size", "grade")}
z_refined = cs.analyze(**halved).z0
z_corner = cs.analyze(corner_size=default["edge_size"] / 4).z0
print(f"default {z_default:.3f}  halved {z_refined:.3f}  "
      f"difference {100 * (z_default / z_refined - 1):+.3f} %")
print(f"corner_size = edge_size/4: {z_corner:.3f}")
```

기본값이 세분 결과보다 약 0.13 % 낮습니다. 이 차이는 **민감도**이지 오차가 아닙니다. 독립
비교(독립 유한요소 해와 Cohn의 정확한 stripline 식)에서 기본 Z0는 **늘 낮았습니다**. 두께 0
도체에서 약 0.1–0.53 %, 35 µm 트레이스에서 0.12–0.24 %였습니다. 그 가운데 첫 비교에서 오차는
기본/세분 차이의 약 1.4–1.8배였습니다. 시험한 단면들에서는 그 차이가 오차를 과소평가했고
기준값은 두 계산값보다 높았습니다. 이 부호와 비율은 해당 비교에서 관찰한 값이며 새 기하의
오차 경계를 보증하지 않습니다. 그 구별이 중요할 때는 독립 기준이나 수렴 연구로 확인하세요.

`corner_size` 옵션은 오차가 생기는 트레이스 모서리만 세분합니다. 그 비교들에서
`corner_size = edge_size / 4`는 절점 약 1.3배, 시간 1.6배로 오차를 대략 절반으로 줄였습니다.
자세한 내용과 표: [독립 기준 대비 기본 메시](../default-mesh.md#독립-기준-대비-기본-메시).

## 상자 절단

전계는 유한한 상자에서 풀립니다. 열린(절연) 벽은 Z0와 εeff를 높이고 접지 벽은 낮춥니다.
템플릿 상자는 2026-11-28에 규칙 `v1`(마이크로스트립에서 폭 20 h, 공기 10 h)에서 더 큰
`v2`(80 h × 40 h)로 바뀌었습니다. 둘을 비교하고, 열린 벽과 접지 벽도 비교합니다.

```python
from sipi import CrossSection
from sipi.templates import box_rule

with box_rule("v1"):
    small = section()
z_v1 = small.analyze().z0
grounded = CrossSection(cs.layers, cs.traces, cs.width, top="ground", sides="ground")
z_grounded = grounded.analyze().z0
print(f"v1 box {small.width * 1e3:.1f} x {small.height * 1e3:.2f} mm: {z_v1:.3f} "
      f"({100 * (z_v1 / z_default - 1):+.2f} %)")
print(f"v2 box, grounded walls: {z_grounded:.3f} ({100 * (z_grounded / z_default - 1):+.2f} %)")
assert z_v1 > z_default > z_grounded
```

예전 v1 상자는 여기서 약 0.7 % 높게 나옵니다. v2 상자에서는 열린 벽과 접지 벽의 차이가 약
0.1 %이므로 열린 공간의 참값은 둘 사이에 있습니다. 템플릿 계열 전체에서 v2 상자가 남긴 오차는
외삽한 무한 상자 대비 εeff 최대 약 +0.1 %였습니다([템플릿과 설계](../design.md)). 저장 문서는
자기 버전의 상자를 유지합니다. `sipi.template-section/1`과 기존 설계·연구 문서는 v1 상자를
다시 만들므로 저장된 결과가 바뀌지 않습니다. 상자가 규칙에 기대지 않아야 하면 `box_width`와
`air_height`를 명시하세요.

## 재료와 금속

메시와 상자 오차는 잴 수 있지만 재료 모델은 해석기가 확인할 수 없습니다. 흔한 한계:

- 유전체 모델은 데이터만큼만 정확합니다. 한 주파수의 데이터시트 εr·tan δ를 인과 모델로
  대역에 퍼뜨린 것은 가정입니다([유전체](../dielectrics.md)).
- 기본 변당 64 패널의 경계 패널 도체 손실은 두 단면에서 독립 유한요소 해보다 0.23–0.46 %
  높았고, 변당 128·256 패널에서 차이가 꾸준히 줄었습니다([기본 panel 선로](../default_line.md)).
- 예전 P1 부피 메시 표면 전류(`current_method: "volume-p1"`)는 느리게 수렴하며, 잰 단면들에서
  기본 메시일 때 panel 값보다 12–19 % 낮았습니다. 적용되는 곳에서는 기본 panel 방법을 쓰세요
  ([선로 모델](../line_model.md#도체-전류-방법-고르기)).

## 점검 목록

1. 기본 메시와 모든 크기를 절반으로 줄인 메시, 또는 `corner_size`를 비교합니다. 위의 비교에서는
   기준 Z0가 둘보다 높았고 오차가 차이의 약 1.4–1.8배였습니다. 이 관찰 비율을 오차 경계로
   쓰기보다 실제 기하의 수렴을 확인하세요.
2. 열린 벽과 접지 벽을 비교하거나 상자를 두 배로 키웁니다. 이 마이크로스트립의 v2 상자에서는
   열린 벽과 접지 벽의 차이가 약 0.1 %입니다. 사용할 단면에서도 직접 재세요.
3. 쓴 메시·상자·재료 모델을 저장 입력에 적어(5편) 점검을 반복할 수 있게 합니다.

SIPI가 시험받는 해석해와 관측 오차는 [개요](../overview.md)에 있습니다.
