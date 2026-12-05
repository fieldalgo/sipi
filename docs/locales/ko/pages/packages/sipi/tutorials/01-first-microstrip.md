# 1. 이 배선의 특성 임피던스는 얼마인가?

[English](../../../../../../packages/sipi/tutorials/01-first-microstrip.md)

<span id="1-설치와-첫-마이크로스트립"></span>

[안내서](README.md) · 다음: [2. 차동 쌍](02-differential-pair.md)

PCB의 신호 트레이스 하나를 계산한 뒤 폭만 바꿉니다. 실습을 마치면 결과를 해석하고
입력을 다시 실행할 수 있습니다. 아래의 작업 화면 또는 Python 경로를 선택하세요.
두 경로는 같은 무손실 단면을 계산합니다.

설치 없이 실행하려면 [브라우저에서 같은 단면 계산하기](../../../../../../getting-started.ko.md)를 여세요.

## 설치

먼저 [처음 실행을 위한 설치](../../../../../../local-install.ko.md#개발-빌드-설치하기-install)를
완료하세요. 격리된 Python 환경을 만들고 두 저장소를 받아, `dependencies.json`에
기록된 엔진 커밋을 설치한 뒤 SIPI 로컬 작업 화면을 빌드하는 절차입니다. 환경을
활성화해 두세요. 이 실습은 설치된 패키지를 사용하므로 소스 저장소 안에서 스크립트를
실행할 필요는 없습니다.

## 첫 마이크로스트립

접지면 위에 두께 0.20 mm의 유전체가 있고, 그 위에 폭 0.35 mm, 구리 두께 35 µm인
트레이스가 있습니다. 예제의 상대 유전율 4.3은 FR-4급 재료를 가정한 설명용 값입니다.
실제 기판에는 조건에 맞는 공급업체의 재료 데이터를 사용하세요.

![치수가 표시된 마이크로스트립 단면과 폭을 0.35 mm에서 0.50 mm로 바꿨을 때의 계산 임피던스.](../../../../../../figures/first-microstrip-ko.svg)

그림은 트레이스에 수직인 단면의 개략도입니다. 실제 계산 상자는 위와 양옆으로
더 넓습니다. 이 첫 준정적 계산에는 선로 길이나 주파수 입력이 없습니다.

| 입력 | 작업 화면 값 | Python 값 | 의미 |
| --- | --- | --- | --- |
| 폭 `w` | `0.35` mm | `0.35e-3` m | 신호 트레이스 폭 |
| 기판 높이 `h` | `0.20` mm | `0.20e-3` m | 접지면부터 트레이스 바닥까지의 유전체 두께 |
| 두께 `t` | `0.035` mm | `35e-6` m | 구리 두께 35 µm |
| 상대 유전율 `eps_r` | `4.3` | `4.3` | 단위 없는 유전체 상수 |

**Python 길이는 미터, 작업 화면의 길이 입력은 밀리미터입니다.**
특히 35 µm를 작업 화면에 입력할 때는 `35`가 아니라 `0.035` mm입니다.

### 작업 화면 경로 (Workbench)

1. `python -m sipi gui --no-browser --port 0`을 실행합니다.
   [로컬 작업 화면 실행 절차](../local_ui.md#모듈-작업-화면-열기)에 따라 출력된 세션
   토큰으로 `/sipi.html`을 여세요. 첫 모듈은 **Impedance & stackup**입니다.
2. **Add any cross-section**을 누르고 **Cross-section**에서 **microstrip**을 고릅니다.
   표의 네 값을 입력하세요. **Tan δ**는 `0`, **Box width**, **Air height**,
   **Top width**를 포함한 선택 항목은 **Automatic**으로 둡니다.
3. **Check geometry**를 누르고 폼 위에 **Geometry checked by the engine; no field
   solve**가 표시되는지 확인하세요. 현재 로컬 빌드에서는 검사 성공 뒤에도 카탈로그
   미리보기가 숨겨진 채 남을 수 있습니다. 입력 치수는 위의 치수 그림과 비교하세요.
   성공 상태는 형상 검증을 뜻하며 임피던스를 계산한 것은 아닙니다.
4. **Calculate impedance**를 누릅니다. 특성 임피던스는 약 **50.66 Ω**입니다.
   **Calculation details & resolved mesh**를 펼쳐 결과를 확인하세요.
5. **Save design**을 누르고 내려받은 JSON을 `microstrip-035.json`으로 보관합니다.
   편집 가능한 입력과 확정 메시를 저장합니다. **Export calculation record**는
   이 계산의 결과 기록을 따로 저장합니다.
6. **Width**만 `0.50` mm로 바꿉니다. 이전 결과는 **Out of date**로 표시됩니다.
   다시 계산하면 약 **41.11 Ω**입니다. 필요하면 다른 파일명으로 저장하세요.
7. **Open design**으로 `microstrip-035.json`을 다시 엽니다. Width가 `0.35` mm로
   돌아왔는지 확인하고 다시 계산하세요. 입력 재열기만으로 결과가 복원되지는 않습니다.

카탈로그의 새 설계는 `sipi.template-section/2`를 사용합니다. 아래 Python 템플릿과
같은 입력을 같은 물리 단위로 저장합니다. 저장 입력과 결과 기록은
[튜토리얼 5](05-saved-inputs-and-receipts.md)에서 이어집니다.

### Python 경로

아래 전체 블록을 작업 폴더의 `first_microstrip.py`로 저장한 뒤, 활성화한 환경에서
`python first_microstrip.py`를 실행하세요. 설치된 패키지를 가리므로 스크립트 파일명을
`sipi.py`로 정하지 마세요.

```python
from sipi import microstrip

section = microstrip(width=0.35e-3, substrate_height=0.20e-3, eps_r=4.3,
                     thickness=35e-6)
line = section.analyze()
print(f"Z0 = {line.z0:.2f} ohm, eps_eff = {line.eps_eff:.3f}, "
      f"delay = {line.delay * 1e9:.3f} ns/m")
print(f"C = {line.C[0, 0] * 1e12:.2f} pF/m; "
      f"L = {line.L[0, 0] * 1e9:.2f} nH/m")
assert 49 < line.z0 < 52

wider_section = microstrip(width=0.50e-3, substrate_height=0.20e-3, eps_r=4.3,
                           thickness=35e-6)
wider = wider_section.analyze()
print(f"Wider trace: Z0 = {wider.z0:.2f} ohm, "
      f"eps_eff = {wider.eps_eff:.3f}, delay = {wider.delay * 1e9:.3f} ns/m")
print(f"Change in Z0 = {wider.z0 - line.z0:.2f} ohm")
assert wider.z0 < line.z0
```

실제 실행 결과를 반올림한 예상 출력입니다.

```text
Z0 = 50.66 ohm, eps_eff = 3.125, delay = 5.897 ns/m
C = 116.39 pF/m; L = 298.75 nH/m
Wider trace: Z0 = 41.11 ohm, eps_eff = 3.250, delay = 6.013 ns/m
Change in Z0 = -9.55 ohm
```

기준 실행은 SIPI 0.1.0 개발 빌드와 OpenPhysics 엔진 커밋
`0514fce834e87db5a5b63162217f66e8e9061626`, 기본 v2 상자와 메시를 사용했습니다.
환경에 따라 끝자리에는 작은 차이가 있을 수 있습니다. 이 반올림된 값은 실습 확인용이며
제조 공차가 아닙니다.

### 결과 읽기 (Results)

| 출력 | 해석 |
| --- | --- |
| `z0`, Ω | 이 단일 신호 도체 선로 모델의 특성 임피던스입니다. 폭만 늘리자 약 9.55 Ω 낮아졌습니다. |
| `eps_eff`, 단위 없음 | 유효 상대 유전율입니다. 전계가 공기와 기판에 걸쳐 있으므로 여기서는 공기(1)와 기판(4.3) 사이입니다. |
| `delay`, s/m | 미터당 전파 지연입니다. 선로 길이(m)를 곱하면 이 모델의 전파 시간을 얻습니다. 스크립트에는 ns/m로 표시합니다. |
| `C`, F/m; `L`, H/m | 미터당 행렬입니다. 신호 트레이스가 하나이므로 각각 1 × 1입니다. 스크립트에는 pF/m, nH/m로 표시합니다. |

도체 폭을 넓히면 접지에 대한 정전용량가 증가하고 특성 임피던스가 낮아집니다.
이 결과만으로 삽입 손실, 커넥터 반사, 아이 다이어그램이나 기판 규격 적합성을
알 수는 없습니다. 추가 모델, 주파수 또는 시간 입력, 명시한 소스·부하 조건이 필요합니다.

## 템플릿이 만든 것

단면은 보통의 `CrossSection`입니다. 아래 접지 위로 쌓은 층, 위치가 정해진 트레이스,
그 둘레의 유한한 상자로 구성됩니다. 아래 코드를 `first_microstrip.py`에 덧붙이고
파일을 다시 실행해 확인하세요.

```python
print([(layer.name, layer.thickness, layer.eps_r) for layer in section.layers])
print("box", section.width, "m wide,", section.height, "m high;",
      "walls:", section.bottom, section.top, section.sides)
print("mesh:", section.mesh_settings())
```

`analyze()`는 단면을 메시하고 유전체가 있을 때와 진공일 때 정전기장을 풉니다.
아래쪽 경계는 접지이고 위쪽과 양옆은 열린(절연) 벽입니다. 이 템플릿의 v2 기본 상자는
폭이 기판 높이의 80배이며 트레이스 위의 공기는 기판 높이의 최소 40배입니다.
이 실습에서 출력되는 상자는 폭 16 mm, 높이 8.34 mm입니다. 개략도를 계산 영역으로
간주하지 말고 확정된 실제 치수를 확인하세요.

유한한 상자와 메시는 답에 영향을 줍니다. 설계에 임피던스 값을 사용하기 전에는
[튜토리얼 6](06-reading-accuracy.md)에서 둘을 바꾸고 결과를 비교하세요.
첫 계산의 성공만으로 수렴을 입증하지는 못합니다.

## 내 적층 단면

한 번에 입력 하나만 바꾸고 고정한 조건을 기록하세요. 다음 실습으로 폭을
0.35 mm로 되돌린 뒤 기판 높이를 바꿔 보세요. 계산 전에 임피던스가 어느 방향으로
변할지 예상해 보세요. 재료 데이터는 실제 기판에 맞는 값을 사용합니다.

이 템플릿 밖의 형상은 [개요](../overview.md)에서 `CrossSection`, `Layer`, `Trace`를
직접 구성하는 방법을, [템플릿 참고](../design.md)에서 내장 선택지를 확인하세요.
신호 트레이스 두 개가 결합된 모델은 [차동 쌍](02-differential-pair.md)으로 이어집니다.
