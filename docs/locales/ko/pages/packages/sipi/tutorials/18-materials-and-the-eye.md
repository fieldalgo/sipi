# 18. 재료 모델이 아이에 미치는 영향 확인하기

[English](../../../../../../packages/sipi/tutorials/18-materials-and-the-eye.md)

<a id="18-재료-모델과-아이"></a>

[안내서](README.md) · 이전: [17. NRZ와 PAM4 비교하기](17-pam4.md)

> **실험 기능.** [12편](12-channel-pulse-response.md)을 보세요.

펄스 진단에 선행 응답 경고가 나오면 아이를 신뢰하기 전에 재료 모델을 확인하세요.
[12편](12-channel-pulse-response.md)의 채널을 두 번 풉니다. 한 번은 일정한 tan δ = 0.02로,
한 번은 같은 1 GHz εr·tan δ로 보정한 인과 광대역 모델로 풀고, 선행 응답 면적·경고와
등화한 아이의 높이·폭을 비교합니다.

εr과 0이 아닌 tan δ를 모든 주파수에서 일정하게 두는 이 모델은 인과적이지 않습니다
([3편](03-materials-and-loss.md)). 원인인 비트보다 앞서 시간 응답이 나타날 수 있습니다.
예제는 형상과 등화 설정을 고정합니다. 한 주파수에서 재료값이 같다고 두 광대역 채널이
같아지는 것은 아닙니다.

```python
import numpy as np
from sipi import CrossSectionDocument, coupled_microstrip, rlgc_network
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import ConstantDielectric, WidebandDielectric
from sipi.eye_engine import (TimeGrid, terminated_transfer, resample_transfer, gaussian_limit,
                             pulse_response, causality_report, impulse_response)
from sipi.eye_diagram import statistical_eye, ctle_spectrum

coarse = np.geomspace(0.1e9, 40e9, 20)
fine = np.arange(1, 401) * 100e6
pair = coupled_microstrip(width=0.15e-3, gap=0.2e-3, substrate_height=0.1e-3,
                          eps_r=3.8, thickness=35e-6)
grid = TimeGrid(unit_interval=40e-12, samples_per_ui=16, window_ui=256, pre_ui=8)
tx_edge = gaussian_limit(grid.frequency, 24e-12).spectrum
ctle = ctle_spectrum(grid.frequency, dc_gain_db=-3., fz=4e9, fp1=25e9, fp2=50e9)

def study(material):
    line = DefaultPanelTransmissionLineDocument(CrossSectionDocument(pair), coarse.tolist(),
        materials={"substrate": material},
        conductor=dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
                       relative_permeability=1.0, roughness=dict(kind="smooth")),
        length=0.2).analyze()
    on_fine = lambda m: np.stack([[np.interp(fine, coarse, m[:, i, j]) for j in range(2)]
                                  for i in range(2)]).transpose(2, 0, 1)
    network = rlgc_network(fine, R=on_fine(line.R), L=on_fine(line.L), G=on_fine(line.G),
                           C=on_fine(line.C), length=0.2, z_ref=50., names=["p", "n"])
    h = terminated_transfer(network, drive={"near:p": 0.5, "near:n": -0.5},
                            observe={"far:p": 1., "far:n": -1.})
    channel = resample_transfer(h.frequency, h.transfer, grid, dc="extrapolate").transfer
    report = causality_report(impulse_response(grid, channel * tx_edge))
    stat = statistical_eye(pulse_response(grid, channel * tx_edge * ctle), amplitude=0.4,
                           noise_sigma=2e-3, rj=0.01, dj=0.05, dfe_taps=1, voltage_bins=256)
    return report, stat

models = {"constant tan(delta)": ConstantDielectric(3.8, 0.02),
          "wideband (causal)": WidebandDielectric(eps_ref=3.8, tan_delta_ref=0.02, reference_hz=1e9)}
for name, material in models.items():
    eps = material.permittivity(np.array([1e9, 10e9, 40e9]))
    report, stat = study(material)
    print(f"{name}: eps_r {np.round(eps.real, 3)}, precursor area {report.precursor_area_fraction:.1e},"
          f" eye {stat.height:.3f} V / {stat.width:.3f} UI")
    print("   precursor warning:", any("precursor" in w for w in report.warnings))
```

| 재료 모델 | 1, 10, 40 GHz의 εr | 선행 응답 면적 | BER 1e-12 아이 |
|---|---|---|---|
| 일정한 tan δ | 3.8, 3.8, 3.8 | 4.5e-4(경고) | 0.137 V, 0.438 UI |
| 광대역(인과) | 3.8, 3.689, 3.621 | 2.1e-5 | 0.174 V, 0.500 UI |

일정한 모델은 펄스 면적의 4.5e-4를 t = 0 이전에 남겨 선행 응답 경고를 일으키고, 인과 모델은
2.1e-5로 경고가 없습니다. 아이 높이는 약 1/5 차이 납니다. 인과 모델의 유전율은 주파수에 따라
낮아져 고주파에서 지연과 손실이 모두 바뀝니다. 두 모델은 1 GHz에서만 같습니다.

아이 작업에는 인과 모델을 쓰세요.

- `WidebandDielectric(eps_ref, tan_delta_ref, reference_hz)`는 한 주파수의 데이터시트 값 한
  쌍만 있으면 됩니다.
- 측정 표본이 있으면 수동(passive) Debye 모델을 맞추세요([유전체 맞춤](../dielectric_fit.md)).
- `causality_report`(12편)나 저장 아이 진단의 선행 응답 경고는 재료·도체 모델부터 확인하라는
  신호입니다.
