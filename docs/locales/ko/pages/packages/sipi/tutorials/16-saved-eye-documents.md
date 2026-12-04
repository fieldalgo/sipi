# 25 Gb/s 아이 다이어그램의 계산 조건을 저장하고 다시 실행하기

[English](../../../../../../packages/sipi/tutorials/16-saved-eye-documents.md)

<span id="sipi-eye-1"></span>
<span id="16-아이를-sipieye1로-저장하기"></span>

[안내서](README.md) · 이전: [15. 누화 공격자](15-crosstalk-aggressors.md) ·
다음: [17. PAM4](17-pam4.md)

먼저 같은 25 Gb/s 채널에서 나온 두 아이를 읽고, 계산 조건을 저장해 같은 결과를
다시 만듭니다. 왼쪽은 반복 비트 패턴의 결과이고, 오른쪽은 지정한 잡음과 지터를
포함한 결과입니다.

![실제 저장 예제의 결과: PRBS9 비트 아이 히스토그램과 통계 BER 지도.](../../../../../../figures/saved-eye.png)

아이 다이어그램은 수신한 비트 구간을 겹쳐 그린 그림입니다. 가운데 열린 공간은
수신기가 0과 1을 구별할 수 있는 범위입니다. **높이**는 정해진 표본화 시각에서의
전압 여유이고, **폭**은 정해진 전압 문턱에서의 시간 여유입니다. 높이가 클수록
전압 변동을, 폭이 넓을수록 표본화 시각의 변동을 더 허용합니다. 단위 간격(UI)은
비트 하나의 길이로, 25 Gb/s에서는 40 ps입니다.

왼쪽은 수신 PRBS9 표본을 전압 구간마다 센 그림입니다. 오른쪽은 위상과 판정 문턱에 따른
통계 BER이며, 흰 선은 1e-12 등고선입니다. BER 색상은 표시할 때만 1e-15에서 자릅니다.
두 그림은 영수증의 UI당 16표본을 사용하며, 그림을 매끄럽게 만들려고 시간 표본을 추가하지
않았습니다. 오른쪽은 2차원 BER 지도이며 1차원 욕조 곡선과는 다릅니다.

| 결과량 | 기준 실행 | 의미 |
|---|---|---|
| 비트 아이 높이 | 0.312 V | 통계 잡음·지터 모델을 적용하지 않은 반복 PRBS9 패턴의 개구 |
| 비트 아이 폭 | 0.840 UI | 같은 패턴의 개구 폭 |
| 통계 아이 높이 | 0.235 V | 지정한 BER·잡음·지터에서 최적 위상의 전압 여유 |
| 통계 아이 폭 | 0.5625 UI | 0 V에서의 위상 여유; 한 표본은 0.0625 UI |

**이 실행에는 경고 세 개와 DC 외삽을 신뢰하기 어렵다는 메모가 있습니다.** 그림은 명시한
모델의 재현 가능한 계산 결과이며, 검증된 실측 채널 아이를 뜻하지 않습니다. 설계 판단에
여유 값을 사용하기 전에 이 편 끝의 진단 설명을 읽으세요. 입력과 그림 스크립트는
Apache-2.0으로 제공하는 SIPI 자체 예제이며 제조사 측정 자료를 포함하지 않습니다.

예제를 실행하려면 [시작하기](../../../../../../getting-started.ko.md)에 따라
SIPI를 설치한 환경을 준비하세요.

Python 아이 함수는 실험 단계입니다. 저장 문서 `sipi.eye/1`은 그 입력을 보관하고 실행하는
지원 방법으로, 네트워크·구동·관측·종단·송신 에지·등화·시간 격자·계산할 아이·계산 예산을
기록합니다([5편](05-saved-inputs-and-receipts.md)).

## 예제 JSON으로 다시 실행하기

[saved-eye.json](../../../../../../_static/examples/saved-eye.json)을 빈 작업 폴더에
내려받으세요. 아래 코드로 계산한 실제 S-매개변수가 들어 있어 다시 장을 풀지 않고 실행할
수 있습니다. 실측 자료가 아닌 합성 채널 예제입니다. 그 폴더에서 실행하세요.

```sh
python -m sipi run saved-eye.json --output receipt.json --max-input-bytes 1048576
```

입력은 278,219바이트로 기본 한도인 256 KiB보다 크므로, 명령에서 1 MiB까지 허용합니다.
계산에 성공하면 `receipt.json`이 만들어집니다. `execution.status`를 확인한 뒤
`execution.result.diagnostics`를 읽으세요. 계산 완료만으로 채널이나 외삽한 주파수
구간의 타당성이 확인되지는 않습니다.

| 설정 | 이 예제 |
|---|---|
| 채널 | 0.2 m 결합 마이크로스트립, 0.1–40 GHz, 단자마다 50 Ω |
| 신호 | 25 Gb/s NRZ, PRBS9(511비트), 소스 기전력 피크-피크 0.8 V |
| 송신기 | 가우스 에지, 20–80% 상승 시간 24 ps |
| 수신기 | CTLE와 이상적 DFE 1탭 |
| 시간 격자 | UI당 16표본, 256 UI = 10.24 ns, 0 이전 8 UI 포함 |
| 통계 가정 | 잡음 RMS 2 mV; 표본화 클록 RJ RMS 0.01 UI, DJ 피크-피크 0.05 UI; 목표 BER 1e-12 |

잡음과 지터는 사용자가 정한 입력입니다. 이상적 DFE는 이전 비트 판정이 맞다고 가정하며
판정 오류의 전파를 모델링하지 않습니다.
[입력·기준 실행 기록](../../../../../../_static/examples/saved-eye-provenance.json)에서
입력 해시, 정확한 소스 리비전과 결과 수치를 확인할 수 있습니다.

## PNG 그림 다시 만들기

[plot_saved_eye.py](../../../../../../_static/examples/plot_saved_eye.py)를 같은 폴더에
내려받으세요. Matplotlib은 그림에만 필요하며 `sipi run`에는 필요하지 않습니다.
스크립트는 SIPI를 다시 실행하지 않고 영수증을 읽습니다.

```sh
python -m pip install matplotlib==3.11.2
python plot_saved_eye.py receipt.json --output saved-eye.png
```

## 문서 만들기

내려받을 입력을 다시 만들려면 같은 작업 폴더에서 다음 Python 블록을 순서대로 실행하세요.
12편의 채널을 만들고 S-매개변수를 Touchstone 텍스트로 저장한 뒤, 14편의 CTLE와 DFE 1탭을
적용합니다. 이 과정은 장 해석을 20회 수행하고 `eye.json`을 만듭니다. 위 다운로드에는
이미 계산한 네트워크가 들어 있습니다.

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

```python
import json
from pathlib import Path
from sipi.eye_document import EyeDocument

network_input = dict(kind="touchstone", text=network.touchstone(), ports=4,
                     port_names=list(network.port_names))
document = EyeDocument(network_input,
    signal=dict(bit_rate_bps=25e9, modulation="nrz", samples_per_ui=16,
                pattern=dict(kind="prbs", order=9, bits=None), swing_v=0.8),
    link=dict(drive={"near:p": 0.5, "near:n": -0.5}, observe={"far:p": 1., "far:n": -1.},
              terminations_ohms={port: 50. for port in network.port_names}, aggressors=[]),
    tx=dict(model="builtin", rise=dict(kind="gaussian", t20_80_s=24e-12), ffe=None),
    rx=dict(ctle=dict(dc_gain_db=-3., fz_hz=4e9, fp1_hz=25e9, fp2_hz=50e9),
            dfe=dict(taps=1, phase="main-cursor")),
    time_domain=dict(window_ui=256, pre_ui=8, post_cursors=200, dc="extrapolate",
                     band_taper=0.1, causality="report", passivity="report"),
    analysis=dict(bit_eye=dict(voltage_bins=128, block_bits=4096),
                  statistical_eye=dict(target_ber=1e-12, noise_sigma_v=2e-3, rj_ui=0.01,
                                       dj_ui=0.05, sj_ui=0., voltage_bins=256,
                                       isi_oversample=16)),
    budgets=dict(max_waveform_samples=2**20, max_seconds=30.))
Path("eye.json").write_text(document.dumps(), encoding="utf-8")
print(json.loads(Path("eye.json").read_text(encoding="utf-8"))["schema"],
      f"{Path('eye.json').stat().st_size / 1e6:.2f} MB")
```

모든 필드는 명시적이고 JSON 필드 이름에 단위가 붙어 있습니다(`bit_rate_bps`, `swing_v`,
`t20_80_s`, `fz_hz` …). `swing_v`는 피크-피크이므로 0.8 V가 앞 편들의 ±0.4 V입니다. 데이터에
0 Hz 표본이 없으므로 `dc="extrapolate"`가 필요합니다. 필드 목록은
[저장 아이 해석](../eye_document.md#필드)에 있습니다.

## 실행하고 결과 읽기

문서는 0.28 MB로 명령의 기본 입력 한도 256 KiB보다 크므로 `--max-input-bytes`로 늘립니다.
새로 계산한 결과는 `rebuilt-receipt.json`에 기록해 다운로드 예제의 `receipt.json`을 보존합니다.

```python
import subprocess
import sys

size = Path("eye.json").stat().st_size
subprocess.run([sys.executable, "-m", "sipi", "run", "eye.json", "--output", "rebuilt-receipt.json",
                "--max-input-bytes", str(2 * size)], check=True)
receipt = json.loads(Path("rebuilt-receipt.json").read_text(encoding="utf-8"))
result = receipt["execution"]["result"]
print(receipt["execution"]["status"])
print(f"bit eye {result['bit_eye']['height_v']:.3f} V; statistical eye "
      f"{result['statistical_eye']['height_v']:.3f} V, {result['statistical_eye']['width_ui']:.3f} UI")
print("DFE weights", [round(w, 4) for w in result["statistical_eye"]["dfe_weights_v"]])
diagnostics = result["diagnostics"]
print("passivity", round(diagnostics["passivity_max_sigma"], 4),
      "Scd21", f"{diagnostics['max_abs_scd21']:.1e}",
      "precursor", f"{diagnostics['precursor_area_fraction']:.1e}")
print("warnings:", diagnostics["warnings"])
print("notes:", diagnostics["notes"])
```

기준 실행의 출력은 다음과 같습니다.

```text
complete
bit eye 0.312 V; statistical eye 0.235 V, 0.562 UI
DFE weights [-0.048]
passivity 0.9933 Scd21 1.4e-04 precursor 3.7e-04
```

DFE 가중치는 이상적 DFE가 제거하는 후행 커서입니다. 수치 환경이 다르면 작은 차이가 생길 수
있습니다. 저장된 네트워크와 설정을 사용하면 입력 변경과 실행 환경 변경의 영향을 구분할 수
있습니다. 다음 진단을 포함한 영수증 전체를 보관하세요.

| 진단 | 기준 실행 | 다음 확인 |
|---|---|---|
| 선행 응답 면적 경고 | 3.72e-4, 기준 1e-4 초과 | 저주파 모델을 확인하고 0 이전 시간과 전체 창을 늘려 비교하세요. 이 수치 하나로 원인이 정해지지는 않습니다. |
| 창 꼬리 경고 | 1.77e-8, 기준 1e-8 초과 | `window_ui`를 늘려 여유 값과 꼬리 진단을 비교하세요. |
| 대역 끝 경고 | 정형한 전달 함수 비율 0.00566 | 유효한 데이터 대역을 넓히거나 더 느린 에지로 비교하세요. 현재 네트워크는 40 GHz에서 끝납니다. |
| 신뢰하기 어려운 DC 메모 | 두 저주파 외삽의 차이 0.00428 V/V | 측정이나 적용 가능한 저주파 모델에서 근거 있는 0 Hz 응답을 구하세요. 임의 DC 값을 넣지 마세요. |
| Nyquist 메모 | 격자 200 GHz, 데이터 40 GHz | 데이터 대역 위의 전달 함수는 0입니다. 시간 표본만 늘려도 채널 대역폭이 늘지는 않습니다. |

표본별 수동성 검사를 통과해도 이 문제가 해결되지는 않습니다. 입력은 도체 표면 모델을
사용하므로 별도의 유효한 DC 모델 없이 그 AC 근사를 0 Hz까지 연장해서는 안 됩니다.
[`dc` 고르기](../eye_document.md#dc-고르기),
[채널 진단](12-channel-pulse-response.md),
[재료와 아이](18-materials-and-the-eye.md)를 참고하세요.

계산 실패 시 종료 코드는 1입니다. 실패 영수증이 기록되면 그 상태는 `"failed"`입니다.
Ctrl+C로 중단하면 종료 코드는 130이며 영수증이 남지 않을 수 있으므로, 재실행 전에
출력 경로를 확인하세요. `max_seconds`는 계산 단계·비트 블록·통계 위상 사이에서
확인하는 시간 예산입니다. 진행 중인 연산을 프로세스 전체의 정확한 제한 시각에
강제로 멈추는 기능은 아닙니다. 입력과 진단을 확인한 뒤 [등화](14-equalization.md),
[누화](15-crosstalk-aggressors.md), [PAM4](17-pam4.md)로 이어서 설계 가정을 하나씩 바꾸세요.
