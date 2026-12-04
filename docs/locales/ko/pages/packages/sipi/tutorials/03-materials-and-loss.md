# 3. 적층 재료로 선로 손실 계산하기

[English](../../../../../../packages/sipi/tutorials/03-materials-and-loss.md)

<span id="3-적층-재료와-손실"></span>

[안내서](README.md) · 이전: [2. 100 Ω 차동 선폭 찾기](02-differential-pair.md) ·
다음: [4. 임피던스 수율 추정](04-tolerance-and-yield.md)

2층 적층 위의 100 mm 트레이스 손실을 0.1, 1, 5, 10 GHz에서 계산합니다. 입력은 각
적층판의 1 GHz 유전율·손실 탄젠트, 선폭 0.3 mm, 매끈한 구리 두께 35 µm입니다. 도체와
유전체의 감쇠 근사를 dB/m로 나눠 읽고, 실제 100 mm 네트워크의 삽입 손실을 dB로
확인합니다. 별도 재료 측정 파일은 필요하지 않습니다. 다만 데이터시트의 한 주파수 값으로
만든 광대역 모델은 가정이라는 점을 함께 확인합니다.

## 유전체 모델 고르기

적층판의 유전율과 손실 탄젠트는 주파수에 따라 바뀝니다. 모든 주파수에서 손실 탄젠트가
일정한 모델은 인과적이지 않습니다. 실제 재료에서 나올 수 없고, 이를 바탕으로 한 시간 영역
시뮬레이션은 이상하게 동작합니다. 인과 모델을 쓰세요. `WidebandDielectric`은 데이터시트가
한 주파수에서 주는 두 숫자 εr와 tan δ로 보정하고, 완화를 넓은 대역에 퍼뜨립니다.

```python
import numpy as np
from sipi.dielectric import WidebandDielectric

core = WidebandDielectric(eps_ref=4.3, tan_delta_ref=0.02, reference_hz=1e9)
prepreg = WidebandDielectric(eps_ref=3.9, tan_delta_ref=0.015, reference_hz=1e9)
frequency = np.array([1e8, 1e9, 5e9, 1e10])
eps = core.permittivity(frequency)
print("core eps_r :", np.round(eps.real, 3))
print("core tan d :", np.round(-eps.imag / eps.real, 4))
```

εr는 주파수에 따라 천천히 줄고(100 MHz 4.43, 10 GHz 4.17) tan δ는 0.02 근처에 머뭅니다.
측정 표본이 있으면 [유전체 맞춤](../dielectric_fit.md)으로 수동(passive) Debye 모델을
맞추세요. 다른 모델은 [유전체](../dielectrics.md)에 있습니다.

## 금속 손실이 있는 2층 적층

`layered_microstrip`은 `lower`, `upper`라는 두 유전체 층 위에 트레이스를 놓습니다. 층마다
재료를 따로 줍니다. 저장 선로(`sipi.transmission-line/8`)는 기하·재료·금속·선로 길이를
한 입력에 묶고 모든 것을 한 메시에서 계산합니다.

```python
from sipi import CrossSectionDocument, layered_microstrip
from sipi.default_line import DefaultPanelTransmissionLineDocument

section = layered_microstrip(width=0.3e-3, lower_height=0.1e-3, upper_height=0.1e-3,
                             lower_eps_r=4.3, upper_eps_r=3.9, thickness=35e-6)
copper = dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
              relative_permeability=1.0, roughness=dict(kind="smooth"))
line = DefaultPanelTransmissionLineDocument(
    CrossSectionDocument(section), frequency.tolist(),
    materials={"lower": core, "upper": prepreg}, conductor=copper, length=0.1)
result = line.analyze()
```

템플릿에 준 층별 `eps_r`는 재료를 지정하지 않은 층에만 쓰입니다. 여기서는 두
`WidebandDielectric` 모델이 그 값을 대신합니다.

## R, G, 손실 읽기

결과에는 주파수마다 미터당 R, L, G, C와 0.1 m 선로의 2포트 S 파라미터가 있습니다.

```python
z0 = np.sqrt(result.L[:, 0, 0] / result.C[:, 0, 0])
conductor_db = 8.686 * result.R[:, 0, 0] / (2 * z0)
dielectric_db = 8.686 * result.G[:, 0, 0] * z0 / 2
insertion_db = -20 * np.log10(abs(result.network.s[:, 1, 0]))
for i, f in enumerate(result.frequency):
    print(f"{f / 1e9:5.1f} GHz  R {result.R[i, 0, 0]:6.1f} ohm/m  "
          f"conductor {conductor_db[i]:5.2f} dB/m  dielectric {dielectric_db[i]:5.2f} dB/m  "
          f"S21 loss {insertion_db[i]:5.2f} dB")
assert np.all(np.diff(insertion_db) > 0)
```

두 감쇠 열은 저손실 근사 α ≈ R/(2 Z0)와 α ≈ G Z0/2이고, S21 열은 50 Ω 포트와의 부정합까지
포함한 정확한 선로 응답입니다. 도체 손실은 √f, 유전체 손실은 거의 f에 비례하므로 여기서는
약 1 GHz부터 유전체 항이 더 큽니다.

금속 모델이 포함하는 것과 빠진 것:

- `surface`는 트레이스와 접지면의 표피 효과를 가진 매끈한 양도체입니다. 거친 구리는
  `smooth` 대신 거칠기 모델을 주세요([거칠기](../roughness.md)).
- 표면 전류는 기본적으로 경계 패널(변당 64개)로 계산합니다. 정밀한 손실이 필요하면
  `panels_per_edge`를 128–256으로 쓰세요. 독립 비교에서 기본값의 손실이 0.몇 % 높았습니다
  ([기본 panel 선로](../default_line.md)).
- 표면 모델은 표피 깊이가 구리 두께의 1/5 이하여야 하며 더 낮은 주파수는 거부합니다. 그
  범위는 [금속 부피 전류 모델](../conductor_diffusion.md)이 다룹니다([도체 손실](../conductor.md)).
