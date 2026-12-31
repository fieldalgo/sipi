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

## 분석을 저장하고 다시 실행하기

같은 평면을 저장 문서 `sipi.ir-drop/1`로 둘 수 있습니다. 이 문서는 실행에 필요한 것을 모두 담습니다: 외곽과 구멍, 구리 두께와 전도도, 접점과 전압 또는 전류를 가진 모든 단자, 메시 설정. 길이 단위는 m입니다. 접점은 패드(`polygon` 또는 `circle`), 외곽의 곧은 한 토막(`{"edge": [[x0, y0], [x1, y1]]}`) 또는 외곽 전체(`{"outline": true}`)입니다. 저장한 파일을 실행하면 위 `plane.solve()`와 같은 수치가 나옵니다.

```python
from sipi.execution import execute_saved
from sipi.ir_drop_document import IRDropDocument


def pad(x, y, radius):
    return {"circle": {"center": [x, y], "radius_m": radius, "segments": 32}}


def box(x0, y0, x1, y1):
    return {"polygon": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]}


saved = IRDropDocument(
    box(0, 0, 60e-3, 40e-3), 35e-6,
    [{"name": "vrm", "role": "source", "contact": pad(6e-3, 6e-3, 2e-3), "voltage_v": 1.0},
     {"name": "cpu", "role": "sink", "contact": pad(48e-3, 26e-3, 3e-3), "current_a": 10.0},
     {"name": "mem", "role": "sink", "contact": pad(50e-3, 8e-3, 1.5e-3), "current_a": 3.0}],
    holes=[box(25e-3, 10e-3, 32e-3, 32e-3)])
with open("sipi-ir-drop.json", "w", encoding="utf-8") as stream:
    stream.write(saved.dumps() + "\n")

with open("sipi-ir-drop.json", encoding="utf-8") as stream:
    rerun = execute_saved(stream.read())["result"]
for sink in rerun["sinks"]:
    print(sink["name"], f"{sink['drop_v'] * 1000:.1f} mV", f"{sink['resistance_ohms'] * 1000:.3f} mOhm")
```

```bash
sipi validate sipi-ir-drop.json --output canonical.json
sipi run sipi-ir-drop.json --output result.json
```

`sipi validate`는 풀지 않고 정규형 텍스트를 씁니다. `sipi run`은 영수증을 쓰며, 그 `result`에는 문서 순서대로 단자마다 `mean_v`, `min_v`, `max_v`, `current_a`가, 부하마다 `drop_v`와 `resistance_ohms`가(전원이 여럿이면 null), 그리고 `power_loss_w`, `max_current_density_a_per_m2`, 메시 크기가 들어 있습니다. `"output": {"field": true}`이면 지도를 그릴 메시 절점, 삼각형, 절점 `potential_v`, 요소 `current_density_a_per_m2`도 들어 있습니다. 전원면 열 모델은 이 문서에 들어 있지 않습니다.

SIPI 웹 앱과 설치판 앱에서는 **전원 공급 → DC 전압 강하(IR drop)**(`#/power/irdrop`)에서 같은 문서를 만들고 실행합니다. 이 화면은 전압 강하 지도를 그리고 저장 파일과 영수증을 엽니다: [워크벤치 안내](../workbench/POWER.ko.md#dc-전압-강하)를 보세요.

## 비아로 이은 여러 층

전원은 흔히 여러 구리 층에 걸쳐 흐르고, 층 사이에 비아가 있으며, 귀환은 접지면으로 돌아옵니다.
실험 기능인 [여러 층 전압 강하](locales/ko/pages/packages/sipi/plane_stack.md)(`sipi.plane_stack`)가 이런 적층을 풉니다.
- 층마다 위와 같은 평면이며, 외곽, 구멍, 두께, 높이가 따로 있습니다.
- 비아는 유한한 배럴 접점으로 층을 잇고, 배럴의 DC 저항을 가집니다.
- 부하는 접지 층으로 전류를 돌려보낼 수 있습니다.

저장 형식은 `sipi.ir-drop/2`입니다. `layers`, `sources`(각각 한 층에), `loads`(`supply` 접점과, 다른 층에 둘 수 있는 `return` 접점),
`vias`(접점, 순서대로 적은 층, 드릴·도금·전도도의 `barrel` 또는 `resistances_ohms`)에 위와 같은 `mesh`와 `output`을 담습니다.
`sipi validate`와 `sipi run`이 받습니다. 결과에는 부하마다 양단 전압과 강하, 층마다 전압과 손실, 비아마다 전류가 들어 있습니다.
비아 없는 한 층의 `sipi.ir-drop/2`는 같은 평면의 `sipi.ir-drop/1`과 같은 수치를 냅니다. `sipi.ir-drop/1`의 뜻은 그대로입니다.
비아 접점 둘레의 퍼짐 저항은 높게 잡은 값입니다(두 검사에서 독립 3D 모델의 2.24배, 1.31배; [한계](locales/ko/pages/packages/sipi/plane_stack.md#한계)).

웹 패널은 **여러 층과 비아**에서 같은 문서를 만듭니다: [워크벤치 안내](../workbench/POWER.ko.md#dc-전압-강하)를 보세요.

## 이 계산을 적용할 수 있는 범위

이 모델은 얇은 도체 평면 하나의 정상 상태 DC 전류를 계산합니다. 부하 전류는 접촉부 가장자리에 분포합니다. 국소 전류밀도의 최댓값은 메시 해상도에 민감하므로, 최댓값을 사용할 때는 접촉부 메시를 세분해 비교하세요. [전원 평면 모델과 기준 사례](locales/ko/pages/packages/sipi/overview.md#전원면-dc-전압강하ir-drop)에 이 조건들을 정리했습니다.

큰 전류는 구리를 데워 저항을 키웁니다. 이를 넣으려면 평면에 열 모델을 주세요. `PowerPlane(..., thermal=PlaneThermal(...))`은 강하와 함께 평면 온도를 돌려줍니다. 모델과 한계는 [전원면 온도](locales/ko/pages/packages/sipi/plane_thermal.md)를 보세요.

전류밀도와 온도를 Black 식으로 기준 조건과 비교하려면 [전기 이동 상대 지표](locales/ko/pages/packages/sipi/electromigration.md)를 보세요. 평면의 영역 순위를 매기며 수명을 예측하지는 않습니다.

주파수에 따라 부하에서 본 임피던스가 어떻게 달라지는지 보려면 실험 단계인 [평면 쌍 PDN 모델](locales/ko/pages/packages/sipi/pdn.md)로 이어가세요. 디커플링과 레귤레이터 임피던스를 더하고, 입력한 주파수 표본에서 목표를 만족하는지 확인합니다.
