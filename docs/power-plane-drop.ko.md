# 전원 평면을 지나 부하에 몇 V가 걸릴까?

[English](power-plane-drop.md)

1.000 V 레귤레이터가 구리 평면 하나를 통해 10 A 프로세서와 3 A 메모리 소자에 전원을 공급합니다. 이 예제에서 프로세서에 필요한 최소 전압은 0.990 V입니다. 이 배치는 그 조건을 만족할까요? [시작하기](getting-started.ko.md)에서 설치한 Python 엔진을 사용합니다.

![왼쪽 아래 전원에서 가운데 개구를 지나 오른쪽 부하 두 개에 이르는 구리 평면의 전압 강하 분포. 색 눈금 단위는 mV](figures/plane-voltage-drop.png)

지도는 레귤레이터 전압에서 떨어진 계산값을 보여 줍니다. 가운데 직사각형은 구리가 없는 영역입니다. 전류가 개구를 돌아 두 부하로 흐르므로 한 접촉부 안에서도 전압이 달라집니다. 흰 원은 단자 접촉부의 개구이며, 모델은 그 가장자리에 전원이나 부하를 연결합니다.

## 전원과 두 부하 배치하기

60 × 40 mm, 두께 35 µm 구리 평면을 씁니다. 전원 전압과 부하 전류를 지정하면 계산기가 접촉부 전압과 구리 손실을 구합니다. Python에서 치수는 미터로 입력합니다. 첫 계산에서는 부하와 개구, 전원의 위치를 아래와 같이 고정하세요.

```python
from sipi import PowerPlane, Sink, Source, circle, rectangle_outline

plane = PowerPlane(
    rectangle_outline(0, 0, 60e-3, 40e-3),
    thickness=35e-6,
    holes=[rectangle_outline(25e-3, 10e-3, 32e-3, 32e-3)],
    sources=[Source("vrm", circle((6e-3, 6e-3), 2e-3), voltage=1.0)],
    sinks=[Sink("cpu", circle((48e-3, 26e-3), 3e-3), current=10.0),
           Sink("mem", circle((50e-3, 8e-3), 1.5e-3), current=3.0)])
result = plane.solve()

for name in ("cpu", "mem"):
    print(name, f"{result.terminals[name]['mean']:.4f} V", f"{result.drop(name) * 1000:.1f} mV")
print("Source current:", round(result.terminals["vrm"]["current"], 3), "A")
print("Copper loss:", round(result.power_loss, 3), "W")
```

`solve()`는 `IRDropResult`를 돌려줍니다. 구리 `mesh`[m], 절점 `potential`[V],
요소 `current_density`[A/m^2]와 `sheet_current`[A/m], `power_loss`[W], 단자별
`terminals` 기록, 그리고 `drop(sink)`[V], `resistance(sink)`[ohm],
`max_current_density`[A/m^2]를 제공합니다.

## 부하 전압 비교하기

| 부하 | 소비 전류 | 접촉부 평균 전압 | 1.000 V 기준 전압 강하 |
| --- | ---: | ---: | ---: |
| 프로세서 | 10 A | 0.9868 V | 13.2 mV |
| 메모리 | 3 A | 0.9878 V | 12.2 mV |

프로세서는 **접촉부 평균 전압**을 기준으로도 목표 0.990 V에 약 3.2 mV 모자랍니다. 접촉부의 모든 지점이 규격을 만족해야 한다면 `result.terminals["cpu"]["min"]` 값도 확인하세요. 이 예제의 최솟값은 약 0.9864 V입니다. 전원이 공급하는 13 A는 두 부하 전류의 합과 일치하고, 구리에서 약 0.169 W가 소모됩니다.

전류를 고정하고 구리를 두껍게 하면 전압 강하가 줄어듭니다. `thickness`만 `70e-6`으로 바꿔 두 부하의 평균 전압을 비교해 보세요. 전원 자체의 전압 허용오차나 접촉 저항까지 고려하려면 해당 조건을 별도로 정해야 합니다.

## 이 계산을 적용할 수 있는 범위

이 모델은 얇은 도체 평면 하나의 정상 상태 DC 전류를 계산합니다. 부하 전류는 접촉부 가장자리에 분포합니다. 국소 전류밀도의 최댓값은 메시 해상도에 민감하므로, 최댓값을 사용할 때는 접촉부 메시를 세분해 비교하세요. [전원 평면 모델과 기준 사례](locales/ko/pages/packages/sipi/overview.md#전원면-dc-전압강하ir-drop)에 이 조건들을 정리했습니다.

큰 전류는 구리를 데워 저항을 키웁니다. 이를 넣으려면 평면에 열 모델을 주세요. `PowerPlane(..., thermal=PlaneThermal(...))`은 강하와 함께 평면 온도를 돌려줍니다. 모델과 한계는 [전원면 온도](locales/ko/pages/packages/sipi/plane_thermal.md)를 보세요.

전류밀도와 온도를 Black 식으로 기준 조건과 비교하려면 [전기 이동 상대 지표](locales/ko/pages/packages/sipi/electromigration.md)를 보세요. 평면의 영역 순위를 매기며 수명을 예측하지는 않습니다.

주파수에 따라 부하에서 본 임피던스가 어떻게 달라지는지 보려면 실험 단계인 [평면 쌍 PDN 모델](locales/ko/pages/packages/sipi/pdn.md)로 이어가세요. 디커플링과 레귤레이터 임피던스를 더하고, 입력한 주파수 표본에서 목표를 만족하는지 확인합니다.
