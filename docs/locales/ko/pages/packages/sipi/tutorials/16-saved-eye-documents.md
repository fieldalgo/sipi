# 16. 아이를 `sipi.eye/1`로 저장하기

[English](../../../../../../packages/sipi/tutorials/16-saved-eye-documents.md)

[안내서](README.md) · 이전: [15. 누화 공격자](15-crosstalk-aggressors.md) ·
다음: [17. PAM4](17-pam4.md)

아이 함수는 실험 기능이지만, 저장 문서 `sipi.eye/1`은 아이 계산을 보관하는 지원 방법입니다.
네트워크, 구동·관찰·종단, 송신 에지와 FFE, CTLE와 DFE, 시간 격자, 계산할 아이, 시간 예산을
기록하며 다른 저장 입력처럼 `sipi run`으로 실행됩니다([5편](05-saved-inputs-and-receipts.md)).

## 문서 만들기

12편의 채널을 Touchstone 텍스트로 담아 문서가 실제 S 파라미터를 갖게 하고, 14편의 등화(CTLE와
1탭 DFE)를 씁니다.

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

```python
import subprocess
import sys

size = Path("eye.json").stat().st_size
subprocess.run([sys.executable, "-m", "sipi", "run", "eye.json", "--output", "receipt.json",
                "--max-input-bytes", str(2 * size)], check=True)
receipt = json.loads(Path("receipt.json").read_text(encoding="utf-8"))
result = receipt["execution"]["result"]
print(receipt["execution"]["status"])
print(f"bit eye {result['bit_eye']['height_v']:.3f} V; statistical eye "
      f"{result['statistical_eye']['height_v']:.3f} V, {result['statistical_eye']['width_ui']:.3f} UI")
print("DFE weights", [round(w, 4) for w in result["statistical_eye"]["dfe_weights_v"]])
diagnostics = result["diagnostics"]
print("passivity", round(diagnostics["passivity_max_sigma"], 4),
      "Scd21", f"{diagnostics['max_abs_scd21']:.1e}",
      "precursor", f"{diagnostics['precursor_area_fraction']:.1e}")
print("warnings:", [w[:50] for w in diagnostics["warnings"]])
```

결과는 14편의 CTLE + 1탭 DFE 아이와 같습니다. BER 1e-12에서 0.235 V, 0.562 UI이고 PRBS9 비트
아이는 0.312 V입니다. DFE 가중치는 DFE가 빼는 후행 커서입니다. 경고가 두 개 보고되며, 이를 읽는
것도 결과의 일부입니다.

- **선행 응답 면적 1.0e-4**: 여기서는 진단을 CTLE 뒤에서 잽니다. CTLE의 고주파 증폭이 12편의
  작은 선행 응답(5e-5)을 경고 수준 1e-4 바로 위로 올립니다.
- **대역 끝**: 대역 테이퍼가 시작하는 36 GHz에서 정형한 전달 함수가 아직 최대값의 0.0057이라,
  데이터 끝(40 GHz)에서 잘린 부분이 창에 조금 울립니다. 더 높은 주파수까지의 데이터나 더 느린
  에지로 없앨 수 있습니다.

여기서는 둘 다 아이를 눈에 띄게 바꾸지 않지만, 측정했거나 추출한 네트워크의 아이를 믿기 전에
바로 이것을 확인해야 합니다. 실패하거나 중단된 실행은 `status: "failed"`와 종료 코드 1로
보고되며, `max_seconds`가 실행 시간을 제한합니다.
