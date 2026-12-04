# 12. 채널 펄스 만들고 진단 확인하기

[English](../../../../../../packages/sipi/tutorials/12-channel-pulse-response.md)

<a id="12-채널에서-펄스-응답까지"></a>

[안내서](README.md) · 이전: [11. 클록 수신 파형 계산하기](11-periodic-response.md) ·
다음: [13. 아이 여유 비교하기](13-bit-and-statistical-eyes.md)

> **실험 기능.** 12–18편은 `sipi.eye_engine`과 `sipi.eye_diagram`의 아이 해석 함수를 씁니다.
> 이 함수들은 `sipi`에서 내보내지 않으며 이름이 아직 바뀔 수 있습니다. 아이 계산을 보관하는
> 지원 방법은 저장 문서 [`sipi.eye/1`](../eye_document.md)입니다. 저장과 재실행이 목적이면
> [아이 계산 저장하고 다시 실행하기](16-saved-eye-documents.md)부터 시작하세요.

아이를 해석하기 전에 비트 하나에 대한 채널의 응답을 확인합니다. 0.2 m 차동 선로를 만들고
소스·부하로 종단하여, 소스 기전력 1 V당 수신 전압을 나타내는 펄스를 구합니다. 이어서
수동성, 모드 변환, 선행 응답 면적과 창 꼬리를 읽어 주파수 데이터와 시간 격자가 충분한지
판단합니다.

코드가 채널을 직접 만들므로 측정 파일은 필요하지 않습니다. 차동 포트 규약은
[9편](09-mixed-mode-and-crosstalk.md)에 있습니다. 펄스 진단을 이해한 뒤
[비트·통계 아이 비교](13-bit-and-statistical-eyes.md)로 이어 가세요.

## 채널

인과 적층판 모델과 구리 손실이 있는 0.2 m 결합 마이크로스트립입니다([9편](09-mixed-mode-and-crosstalk.md)).
아이에는 나이퀴스트 주파수보다 훨씬 위까지 고르고 촘촘한 주파수 격자에서 네트워크가
필요합니다. 수백 개 주파수에서 전계를 풀면 느리지만 R, L, G, C는 주파수에 따라 부드럽게
변하므로, 선로를 20개 주파수에서 풀고 RLGC를 100 MHz 간격 40 GHz까지의 격자로 보간합니다.
그러면 `rlgc_network`가 그 격자에서 균일 선로의 정확한 S 파라미터를 줍니다. S 파라미터
자체는 보간하면 안 됩니다. 위상이 대역에서 여러 바퀴 돌기 때문입니다.

```python
import numpy as np
from sipi import CrossSectionDocument, coupled_microstrip, rlgc_network
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import WidebandDielectric

coarse = np.geomspace(0.1e9, 40e9, 20)   # field solves
fine = np.arange(1, 401) * 100e6         # 0.1 .. 40 GHz network samples
pair = coupled_microstrip(width=0.15e-3, gap=0.2e-3, substrate_height=0.1e-3,
                          eps_r=3.8, thickness=35e-6)
line = DefaultPanelTransmissionLineDocument(CrossSectionDocument(pair), coarse.tolist(),
    materials={"substrate": WidebandDielectric(eps_ref=3.8, tan_delta_ref=0.01,
                                               reference_hz=1e9)},
    conductor=dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
                   relative_permeability=1.0, roughness=dict(kind="smooth")),
    length=0.2).analyze()

def on_fine(matrix):
    return np.stack([[np.interp(fine, coarse, matrix[:, i, j]) for j in range(2)]
                     for i in range(2)]).transpose(2, 0, 1)

network = rlgc_network(fine, R=on_fine(line.R), L=on_fine(line.L), G=on_fine(line.G),
                       C=on_fine(line.C), length=0.2, z_ref=50., names=["p", "n"])
```

표면 손실 모델은 표피 깊이가 구리 두께의 1/5보다 작아야 하므로 첫 풀이는 0.1 GHz이고
촘촘한 격자도 거기서 시작합니다. 그 아래 DC 값은 외삽합니다.

## 종단 전달 함수와 펄스

시간 격자는 단위 간격(40 ps, 25 Gb/s NRZ), UI당 표본 수와 창을 정합니다.
`terminated_transfer`는 가까운 끝을 차동으로 구동하고(모든 선에 50 Ω을 거친 ±0.5 V 기전력)
먼 끝의 차동 전압을 관찰합니다. `resample_transfer`는 이를 격자 주파수로 옮기고 DC 값을
더하고 대역을 제한합니다. 20–80 % 상승 시간이 24 ps인 Gaussian 송신 에지가 비트의 대역폭을
정합니다.

```python
from sipi.eye_engine import (TimeGrid, terminated_transfer, resample_transfer,
                             gaussian_limit, pulse_response)

grid = TimeGrid(unit_interval=40e-12, samples_per_ui=16, window_ui=256, pre_ui=8)
differential = dict(drive={"near:p": 0.5, "near:n": -0.5},
                    observe={"far:p": 1., "far:n": -1.})
transfer = terminated_transfer(network, **differential)
channel = resample_transfer(transfer.frequency, transfer.transfer, grid,
                            dc="extrapolate").transfer
tx_edge = gaussian_limit(grid.frequency, 24e-12).spectrum
pulse = pulse_response(grid, channel * tx_edge)
```

`pulse.values`는 홀로 보낸 비트 하나에 대해 기전력 1 V당 받은 전압이며 `pulse.time`에서
표본화됩니다.

## 진단 읽기

```python
from sipi.eye_engine import (network_diagnostics, mode_conversion,
                             causality_report, impulse_response)

checks = network_diagnostics(network)
print("passive:", checks.passive(), "max sigma", round(checks.passivity_max_sigma, 4),
      "reciprocity", f"{checks.reciprocity_max:.1e}")
print("Scd21 max", f"{mode_conversion(network).max_abs_scd21:.1e}")
resampled = resample_transfer(transfer.frequency, transfer.transfer, grid, dc="extrapolate")
for note in resampled.notes:
    print("note:", note)
peak = int(np.argmax(pulse.values))
print(f"pulse peak {pulse.values[peak]:.3f} V/V at {pulse.time[peak] * 1e9:.3f} ns")
report = causality_report(impulse_response(grid, channel * tx_edge))
print(f"precursor area {report.precursor_area_fraction:.1e}, "
      f"tail energy {report.window_tail_energy_fraction:.1e}")
for warning in report.warnings:
    print("warning:", warning[:60], "...")
```

각 줄의 뜻:

- **수동성과 상반성**은 S 파라미터 자체에서 나옵니다. 가장 큰 특이값이 0.993(≤ 1, 수동)이고
  S가 전치와 반올림 오차 안에서 같습니다. 측정 파일이 둘 중 하나를 통과하지 못하면 아이를
  계산하기 전에 살펴야 합니다([아이 엔진](../eye_engine.md#진단)).
- **모드 변환** Scd21은 약 1e-4입니다. 쌍이 대칭이라 차동 신호가 공통 모드로 거의 새지
  않습니다.
- **재표본화 메모**는 DC를 어떻게 얻었는지, 40 GHz 데이터 대역 위에서는 전달 함수를 0으로
  둔다는 것을 알립니다. 데이터 위의 값을 지어내지 않습니다.
- **펄스**는 보낸 지 약 1.14 ns 뒤 0.30 V/V에서 최대입니다. 선로 지연입니다. 손실 없는 정합
  채널이라면 0.5 V/V입니다.
- **인과성**: t = 0 이전 응답이 면적의 5e-5로 경고 수준 1e-4보다 낮습니다. **창 꼬리**: 에너지의
  1.1e-8이 창의 마지막 1/16에 있어 경고 수준 1e-8을 조금 넘습니다. 여기서는 512 UI 창도 같은
  아이를 주므로 이 작은 꼬리는 이 채널에서 문제가 되지 않습니다. 다음 블록은 창이 정말 짧을
  때의 경고를 보여 줍니다.

```python
short = TimeGrid(unit_interval=40e-12, samples_per_ui=16, window_ui=32, pre_ui=8)
short_channel = resample_transfer(transfer.frequency, transfer.transfer, short,
                                  dc="extrapolate").transfer
short_report = causality_report(impulse_response(
    short, short_channel * gaussian_limit(short.frequency, 24e-12).spectrum))
print(f"32-UI window: tail energy {short_report.window_tail_energy_fraction:.1e}")
assert any("window tail" in w for w in short_report.warnings)
```

32 UI 창(1.3 ns)은 선로의 1.1 ns 지연과 느린 꼬리를 담지 못해 꼬리 비율이 약 2e-6으로
커집니다. 이 경고가 보이면 시간창 길이를 주파수 간격의 역수 이상으로 늘리세요. 여기서는
`1 / 100 MHz = 10 ns`입니다. `window_ui`는 단위 간격의 개수이므로, UI당 40 ps일 때는
250 UI 이상이 필요합니다. 예제의 256 UI 창은 10.24 ns입니다. 창을 늘린 뒤 진단을 다시
확인하세요. 또 다른 흔한 경고인 선행 응답(precursor)은 인과적이지 않은 재료 모델에서
생길 수 있습니다. [18편](18-materials-and-the-eye.md)에서 인과 모델과 비교합니다.
