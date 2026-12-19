# OpenPhysics 문서의 층 적층 (`sipi.stack`)

[English](../../../../../packages/sipi/stack.md) · [전원면 온도](plane_thermal.md) · [개요](overview.md)

OpenPhysics 형식 0.3 문서는 층으로 된 부품을 적을 수 있습니다: 층과 두께, 풋프린트, 재료(단위를 붙인 값,
`physmat:` 기록, 온도 표). simcase는 그 문서로 열을 풉니다. `sipi.stack`은 같은 문서로 sipi 입력을 만듭니다.
그래서 두 프로그램이 같은 double을 쓰고, 사용자는 값을 한 번만 적습니다. 문서는 OpenPhysics의
`simcase.stack.read_stack`이 읽습니다. 그 형태, 범위, 거부는 OpenPhysics의 `simcase.stack` 문서에 있습니다.
OpenPhysics `simcase` 패키지는 이 함수들을 부를 때만 import합니다. 모듈은 `sipi.stack`으로 쓰며 `sipi`에서
내보내지 않습니다.

```python
import json

from sipi import Sink, Source, circle, edge
from sipi.stack import plane_from_stack, read, section_layer

# 세 층 기둥을 한 번만 적음: simcase가 풀고 sipi가 읽음(가정값)
doc = {"openphysics": "0.3", "name": "column",
       "geometry": {"version": 1, "components": {"column": {
           "dimension": "3d", "length_unit": "mm", "background": {"material": None},
           "domain": {"xmin": 0, "xmax": 11.5, "ymin": 0, "ymax": 7.6, "zmin": 0, "zmax": 1.2},
           "features": [{"name": "stack", "type": "layers", "z0": 0, "layers": [
               {"name": "core", "thickness": 1.155, "material": "substrate"},
               {"name": "plane", "thickness": 0.015, "material": "physmat:copper_vs_temperature"},
               {"name": "buildup", "thickness": 0.03, "material": "buildup"}]}]}}},
       "materials": {"substrate": {"thermal_conductivity": "1.1 W/(m K)"},
                     "buildup": {"thermal_conductivity": "1.1 W/(m K)", "relative_permittivity": 3.3}},
       "physics": {"heat": {"type": "thermal.steady3d",
                            "prescribed_temperature": {"z0": "300 K", "z1": "320 K"}}},
       "mesh": {"element_size": "1 mm"}}
with open("column.json", "w", encoding="utf-8") as f:
    json.dump(doc, f, indent=1)

stack = read("column.json")                                    # 한 번 읽고 여러 층을 꺼냄
plane = plane_from_stack(stack, "plane", temperature=316.5,
                         sources=[Source("vrm", edge((0, 0), (0, 7.6e-3)), voltage=1.1)],
                         sinks=[Sink("s0", circle((3.5e-3, 2.5e-3), 0.4e-3), current=2.27)])
layer = section_layer(stack, "buildup", tan_delta=0.005)
assert plane.thickness == stack.layer("plane").thickness and layer.eps_r == 3.3
```

- `plane_from_stack(document, layer, *, sources, sinks, holes=(), temperature=None, component=None, thermal=None)`는
  `PowerPlane`을 돌려줍니다. 외곽은 풋프린트 직사각형, 두께는 그 층의 두께, `conductivity`는 층 재료의
  `electrical_conductivity`입니다. 온도 표에는 `temperature`(K, 또는 `"316.5 K"` 같은 텍스트)가 필요합니다.
  표 밖의 온도는 거부하며, 외삽하지 않습니다.
- `section_layer(document, layer, *, tan_delta=0.0, temperature=None, component=None)`은 층의 두께와 재료의
  실수 `relative_permittivity`로 단면 `Layer`를 돌려줍니다. 허수부가 0이 아닌 유전율은 거부합니다(`ValueError`).
  손실은 `tan_delta`로 주세요. OpenPhysics 문서는 `loss_tangent`을 담지 않으므로 이 값은 sipi 입력으로 남습니다.
- `read(document, component=None)`은 적층을 돌려줍니다. `document`는 경로, JSON 텍스트, dict, `simcase.Document`
  또는 적층입니다.

문서와 적층의 거부는 OpenPhysics의 것입니다: `DocumentError`와 `simcase.stack.StackError`이며, 각각 진단
`code`를 가집니다(예: 표 밖 온도는 `E-DOMAIN`). 이 모듈 자신의 확인은 `ValueError`를 냅니다.

## 확인

`tests/sipi/test_stack.py`는 다섯 층 패키지 기둥 `tests/sipi/data/layered_column.json`을 읽습니다. **치수와
값은 가정이며 측정값이 아닙니다.** 이 파일은 OpenPhysics가 시험하는 파일과 바이트까지 같습니다(sha256 확인).
시험이 확인하는 것은 다음과 같습니다.
- 평면의 두께·외곽과 단면 층의 두께가 적층의 값과 비트까지 같고, 그 높이가 simcase 열 메시의 노드 높이입니다.
- 평면 전도도가 150–1357.6 K에서 physmat 구리 표와 비트까지 같습니다.
- 상수 `"58 MS/m"` 평면의 문서가 float 리터럴로 만든 `PowerPlane`과 비트까지 같은 손실·전압 강하를 냅니다.
- 두 프로그램이 한 문서로 실행됩니다.
- 거부마다 그 코드가 나옵니다.

## 한계

- 사각 풋프린트 위의 슬래브 층만 읽습니다. 구멍, 기판보다 작은 다이, 풋프린트 층은 읽지 않습니다.
- 전력 같은 하중, 온도 분포, 손실 분포는 주고받지 않습니다. 온도는 호출하는 쪽이 넘깁니다.
- 구리 표는 출처가 있는 physmat 표(고순도 구리)입니다. 293–330 K에서
  [전원면 온도](plane_thermal.md)의 `COPPER_CONDUCTIVITY / (1 + 3.93e-3 (T − 293.15))` 식보다 2.4–2.7 % 큽니다.
