# 전원/접지 평면 쌍 임피던스

[English](../../../../../packages/sipi/plane_pair.md) · [개요](overview.md) · [유전체 모델](dielectrics.md)

`sipi.plane_pair`는 유전체를 사이에 둔 평행한 두 구리 평면의 임피던스 행렬
Z(포트 × 포트 × 주파수)를 구합니다. 전원 분배망의 평면을 소자·커패시터·
레귤레이터의 패드에서 본 값입니다. `PlanePair`, `PlanePort`와 그 결과는 `sipi`
최상위에서 내보냅니다. 평면 쌍만의 저장 문서는 없습니다([보드 비아](via_board.md)는
`sipi.via/2`로 공동마다 하나씩 저장합니다). 디커플링 커패시터, 레귤레이터, 목표 임피던스는 [`sipi.pdn`](pdn.md)이
연결합니다. 이 모듈은 평면만의 Z와 그 S-파라미터/Touchstone 변환을 줍니다.

```python
import numpy as np
from sipi import circle, rectangle_outline
from sipi.dielectric import WidebandDielectric
from sipi.plane_pair import PlanePair, PlanePort

pair = PlanePair(
    rectangle_outline(0, 0, 100e-3, 80e-3),             # outline (m), as for PowerPlane
    separation=100e-6,                                  # dielectric thickness d
    dielectric=WidebandDielectric(4.2, 0.02, 1e9),      # eps_r 4.2, tan delta 0.02 at 1 GHz
    holes=[rectangle_outline(40e-3, 25e-3, 48e-3, 60e-3), circle((75e-3, 20e-3), 5e-3)],
    ports=[PlanePort("ic", rectangle_outline(19e-3, 19e-3, 21e-3, 21e-3)),
           PlanePort("cap", circle((70e-3, 55e-3), 1e-3, n=16))])

result = pair.impedance(np.geomspace(1e6, 3e9, 400))    # method="modal"
result.z                    # (400, 2, 2) ohm, port order result.port_names
result.network(50.0)        # sipi LineNetwork (power-wave S)
result.touchstone(50.0)     # Touchstone 2.0 text; no file is written
pair.modes(3e9).frequency   # resonances up to 3 GHz
```

`impedance`는 `PlaneImpedance`를 돌려줍니다. `frequency`[Hz], `port_names` 순서의
대칭 `z`[ohm], 사용한 `method`와 그 `diagnostics`를 담고, `network(z_ref)`와
`touchstone(z_ref)`로 변환합니다. `modes`는 오름차순 `wavenumber`[rad/m]와 공진
`frequency`[Hz]를 담은 `PlaneModes`를 돌려줍니다.

`modes(f, method="cavity")`는 직사각형 외곽의 닫힌 식 공진을 메시 없이 줍니다.

[`examples/sipi/plane_pair_impedance.py`](../../../../../../examples/sipi/plane_pair_impedance.py)가
이 평면 쌍의 정전용량, 처음 공진 몇 개, 진단을 출력합니다.

## 모델

두 평면의 간격 d는 파장보다 훨씬 작으므로 평면 사이 전압 V(x, y)는 간격
방향으로 변하지 않습니다. `exp(+j omega t)` 규약에서 면전류 Js(A/m)와 주입
전류 밀도 J(A/m²)는 다음을 만족합니다.

    grad V = -Zs Js,    div Js = -Ys V + J
    Zs = j omega mu0 d + 2 (1 + j) / (sigma delta)     ohm per square
    Ys = j omega eps0 eps_r(f) / d                     S/m^2

- `delta = sqrt(2 / (omega mu0 sigma))`는 표피 깊이이고, 계수 2는 두 평면을
  셉니다. `conductivity=None`이면 평면에 손실이 없습니다. 표피 깊이보다 얇은
  구리는 [도체 손실](#도체-손실)을 보세요.
- `dielectric`은 실수(무손실)이거나 `permittivity(frequency)`가
  `eps' - j eps''`을 돌려주는 모델입니다. 예: `WidebandDielectric`(인과적),
  `ConstantDielectric`(인과적이지 않음, 진단 참고).
- `holes`의 가장자리는 열려 있어 전류가 건너지 않습니다. 외곽은 기본값이 열린
  가장자리입니다. [가장자리, 단락, 도체 포트](#가장자리-단락-도체-포트)를 보세요.
  가장자리의 방사와 프린지 전계는 다루지 않습니다.
- `PlanePort`는 전류 밀도가 균일한 패치(다각형 또는 `circle`)이고, 포트 전압은
  패치 평균입니다. 패치 포트는 열린 다각형 외곽의 변에 붙을 수 있습니다. 그 밖에는
  포트, 구멍, 단락, 외곽이 서로 닿으면 안 됩니다.

평면 모양 위의 P1 유한요소(galerkin 강성 K, 질량 M)로
`(K / Zs + Ys M) v = B i`, `Z = B^T (K / Zs + Ys M)^-1 B`를 얻습니다. 포트 패치는
메시 영역이어서 포트 벡터 B의 적분이 정확합니다. 질량 행렬은 P1 일관 질량
절반과 그 행 합 절반입니다. 둘은 참 파수의 반대쪽으로 어긋나며, 평균을 쓰자
아래 직사각형의 공진 오차가 같은 메시에서 25~50분의 1로 줄었습니다.

## 도체 손실

`surface_impedance`는 `Zs = j omega mu0 d + 2 Zc`에서 평면 하나의 표면
임피던스 Zc를 고릅니다.

- `"skin"`(기본): `Zc = (1 + j) / (sigma delta)`, 두꺼운 구리의 식입니다.
  표피 깊이가 `thickness`와 같아지는 주파수(35 µm 구리에서 3.57 MHz) 아래에서는
  평면 저항을 실제보다 작게 주며, 이 값은 주파수와 함께 0으로 갑니다. 그때
  결과에 경고가 붙습니다. 이 기본값의 결과는 선택지가 생기기 전과 같습니다.
- `"finite"`: 안쪽 면으로 전류가 흐르는 두께 t의 구리에 대한
  `Zc = (1 + j) / (sigma delta) coth((1 + j) t / delta)`입니다. 저주파에서
  면저항 `1 / (sigma t)`와 내부 인덕턴스 `mu0 t / 3`으로, 고주파에서 `"skin"`
  식으로 갑니다(경계 주파수에서 둘의 차이는 25 %). 경고는 없습니다.

100 × 2 mm 띠의 먼 끝에 레귤레이터를 두면, 10 Hz에서 본 저항은 `"finite"`로
48.94 mΩ(닫힌 식 48.95 mΩ), `"skin"`으로 1.08 mΩ였습니다. 훑기가 경계 주파수
아래로 내려가고 평면 저항이 중요할 때, 예를 들어 레귤레이터를 연결할 때는
`"finite"`를 쓰세요([전원 분배망](pdn.md)).

## 방법

| `method` | 하는 일 | 쓰임 |
|---|---|---|
| `"modal"` (기본) | 고유모드 `K phi = lambda M phi`를 한 번 구하고 주파수마다 합을 냅니다. 파수가 해석 대역 최대 파수의 `mode_ratio`배를 넘는 모드는 희소 풀이 두 번으로 얻는 주파수 무관 합 세 개로 들어갑니다(3차까지의 정적 보정). | 임의 모양의 주파수 훑기 |
| `"direct"` | 주파수마다 희소 분해 한 번, 균일 모드는 닫힌 식. | `"modal"` 검산 |
| `"cavity"` | 직사각형과 직사각형 포트의 닫힌 식 모드 합, 메시 없음. 꼭짓점 넷의 축 정렬 외곽, 구멍 없음, 축 정렬 직사각형 포트가 필요합니다. | 기준, 직사각형의 빠른 검토 |

`mode_ratio`의 기본값은 3입니다. 위의 구멍 있는 평면에서 같은 메시의
`"direct"`와 비교하면, 1 MHz~3 GHz의 200개 주파수에서 가장 큰 상대 차이는
비 1.3(22모드)에서 2.3e-2, 2(49모드)에서 1.0e-3, 3(103모드)에서 7.3e-5였습니다.
1차 보정만 쓰면 아래 직사각형에서 비 3일 때 3 %가 남았습니다.

2026-11-29(Linux, Python 3.12, 코어 4개)에 예제를 4488절점, 400개 주파수로 잰
시간: 메시 0.29 s, 모드 0.47 s, 정적 합 0.03 s, 400개 주파수 합 0.001 s.
`"direct"`는 10.7 s였습니다.

## 메시

`pair.mesh(edge_size=, far_size=, grade=)`는 galerkin 메시를 돌려주고
`impedance(mesh=...)`와 `modes(mesh=...)`가 이를 다시 씁니다. 메시 옵션을 두
호출에 바로 넘겨도 됩니다.

- `edge_size`: 포트 패치의 변 길이. 기본값은 가장 작은 포트 크기 / 8.
- `far_size`: 가장 긴 변 길이. 기본값은 외곽 크기 / 30. `impedance`와 `modes`는
  이 값을 가장 짧은 파장 / `cells_per_wavelength`(기본 20) 이하로도 묶습니다.
- `grade`: 포트에서 멀어질 때 단위 거리당 변 길이 증가. 기본값 0.15.

`impedance(..., max_frequency=f)`는 모드 집합과 기본 메시를 마지막 표본이 아니라
f에 맞춥니다. 같은 메시와 같은 `max_frequency`의 호출은 모드를 다시 쓰므로,
대역 안의 표본을 더 계산하는 비용은 표본마다 합 한 번입니다(첫 호출 0.57 s에
견주어 표본 134개에 3.6 ms). `max_modes=n`은 그보다 많은 모드가 필요한
훑기를 거부합니다.

포트의 자기 임피던스에는 패치 주변의 국소 퍼짐 인덕턴스가 들어 있고, 이
값은 패치 근처 메시에 달려 있습니다. 아래 직사각형(무손실, 저주파)에서 기본
메시는 닫힌 식 모드 합에 견주어 두 포트의 자기 인덕턴스를 0.26 %, 0.32 %
낮게, 상호 인덕턴스를 0.015 % 낮게 주었습니다. `edge_size`, `far_size`,
`grade`를 함께 절반으로 줄이면 자기 인덕턴스 오차가 매번 4분의 1이
되었습니다: 변 0.5 mm, 먼 곳 3.3 mm, grade 0.2에서 시작해 −0.67 %, −0.17 %,
−0.044 %. `edge_size`만 줄이면 수렴하지 않습니다. 그때는 증가율 `grade`가
오차를 정합니다.

## 진단

`result.diagnostics`에 측정값이 들어 있습니다. 모델 범위를 벗어난 조건은
`PlanePairWarning`으로도 알리고 `diagnostics["warnings"]`에 적습니다.

- `passivity`: 해석 대역에서 Re(Z)의 가장 작은 고유값을 그 주파수의 가장 큰
  |Z| 원소로 나눈 값. −1e-9 이상이면 `passive`입니다.
- `dielectric_kk`: `dielectric_kk_mismatch(model, f_min, f_max)`. 인과성은 모든
  주파수의 eps''(f)로부터 eps'(f)를 상수 하나만 남기고 정합니다. 이 값은
  eps'에서 그 Kramers–Kronig 적분을 뺀 양이 해석 대역에서 벌어지는 폭을
  eps'으로 나눈 것입니다. 상수 손실 탄젠트는 D 디케이드에서
  `(2/pi) ln(10) tan_delta D`가 됩니다(0.02, 여섯 디케이드에서 17.6 %).
  `WidebandDielectric`과 Debye 모델은 1e-13 아래로 측정되었습니다. 1 %를 넘으면
  경고합니다. 표로 준 모델은 표 밖에서 계산할 수 없으므로 값이 `None`이고
  이유를 적습니다.
- `skin_depth`: 표피 깊이가 `thickness`를 넘는 경계 주파수(35 µm 구리에서
  3.57 MHz), 그 아래 표본 수, 쓰인 `model`. `"skin"`이면 그 표본들에 대해
  경고합니다.
- `ports`: 포트마다 크기, 가장 짧은 파장에 대한 크기 비(0.1을 넘으면 경고),
  삼각형 수.
- `modes`, `mesh`: 모드 수, 절점·삼각형 수, 가장 긴 변의 최단 파장 대비 길이.
  `"cavity"`의 `static_change_from_half`는 두 방향 모드 수를 절반으로 줄일 때
  정적 합의 상대 변화입니다.

`dielectric_kk_mismatch`는 `permittivity(f)`를 가진 어떤 모델이든 받습니다. 상수 손실
탄젠트는 위의 식을 주고, `WidebandDielectric`은 인과적입니다:

```python
import numpy as np
from sipi import dielectric_kk_mismatch
from sipi.dielectric import WidebandDielectric


class ConstantLoss:
    def permittivity(self, f):
        return np.full(np.shape(f), 4.2*(1 - 0.02j))


assert dielectric_kk_mismatch(WidebandDielectric(4.2, 0.02, 1e9), 1e6, 1e10) < 1e-13
mismatch = dielectric_kk_mismatch(ConstantLoss(), 1e3, 1e9)  # six decades
assert abs(mismatch - 2/np.pi*np.log(10)*0.02*6) < 1e-6
```

## 검증 (`tests/sipi/test_plane_pair.py`)

2026-11-29, Linux, Python 3.12, 고정한 엔진에서 측정했습니다. 직사각형:
100 × 80 mm, d = 100 µm, eps_r 4.2, 1 GHz에서 tan delta 0.02(광대역 모델),
35 µm 구리, (20, 20) mm와 (70, 50) mm의 2 mm 정사각형 포트 둘, 1 MHz~3 GHz.
"최대"는 해석 대역에서 가장 큰 상대 오차입니다.

| 사례 | 기준 | 판정 기준 | 측정값 |
|---|---|---|---|
| V0 K, M, 포트 벡터 | numpy로 풀어 쓴 요소 공식 | 1e-13 | 3.1e-16, 4.7e-16, 2.8e-16 |
| V1 구멍 있는 평면, 100 Hz, 1 kHz, 10 kHz, 무손실 | `Z = 1 / (j omega C)`, `C = eps0 eps_r A / d` | 100 Hz에서 3e-13, 10 kHz에서 3e-9, f²로 증가 | 1.15e-13, 1.15e-9 (modal, direct 모두) |
| V2 처음 공진 12개, far_size 4, 2, 1 mm | `f = c / (2 sqrt(eps_r)) sqrt((m/a)² + (n/b)²)` | 5e-4, 1e-4, 2e-5; 기본 메시 2e-4 | 1.9e-4, 3.6e-5, 6.6e-6; 6.2e-5 |
| V3 닫힌 식 모드 합 | 시험 안에 풀어 쓴 이중 합 | 1e-12 | 8.2e-15 |
| V3 모드 합, `cavity_lobes` 4→8→16→32 | 스스로의 두 배 늘림 | 3e-4, 4e-5, 5e-6 | 9.1e-5, 1.2e-5, 1.5e-6 |
| V3 FEM, 메시 셋(매번 절반) | 모드 합, `cavity_lobes` 32 | 매번 2.5배 이상 감소; 가장 고운 메시 Z21 4e-3, Z11/Z22 2e-2 | Z11 0.100, 0.026, 0.0065; Z21 0.027, 0.0074, 0.0015; Z22 0.122, 0.032, 0.0080 |
| V3 FEM, 기본 메시 | 모드 합 | 최대 Z11/Z22 0.1, Z21 0.02; 중앙값 3e-4 | 최대 0.035, 0.044, 0.0065; 중앙값 9.4e-5 (Z11, Z22), 6.5e-7 (Z21) |
| V4 띠 100 × 2 mm, 양 끝 전체 폭 2 mm 포트, 크기 1, 0.5, 0.25 mm | 끝을 패치 평균한 개방 선로의 닫힌 식 | 매번 2.5배 이상 감소; 가장 고운 메시 Z11/Z22 2.5e-3, Z21 1.5e-4 | Z11 1.4e-2, 3.2e-3, 8.4e-4; Z21 1.4e-3, 2.7e-4, 4.6e-5 |
| V5 구멍 둘 있는 평면, 비 1.3, 2, 3 | 같은 메시의 `"direct"` | 6e-2, 3e-3, 2e-4 | 2.3e-2, 1.0e-3, 7.3e-5 |
| V5 모든 모드를 쓰는 작은 메시 | `"direct"` | 1e-10 | 4.6e-14 |
| 원판 r = 30 mm, 중심 포트 | `J0'(k r) = 0`: k r = 3.8317, 7.0156 | 2e-4 | 4.6e-5, 2.2e-5 |
| Kramers–Kronig 값, 상수 tan delta 0.02, 1, 3, 6 디케이드 | `(2/pi) ln(10) tan_delta D` | 상대 1e-9 | 1e-13 |
| Z에서 S | `(Z − Zr)(Z + Zr)^-1`, `LineNetwork.renormalized`, scikit-rf `z2s` | 1e-10 | 통과 |

FEM의 최대 오차는 |Z|의 날카로운 최소·최대에 있습니다. 거기서는 공진이 그
폭의 일부만큼만 옮겨도 차이가 그대로 드러나므로, 최대 오차(기본 메시의 Z11
3.5 %, 285 MHz 최소점)가 중앙값(0.009 %)보다 훨씬 큽니다.

### 독립 시제품과 나란히

이 방법은 먼저 독립 시제품(구조 격자, 1차 정적 보정, 일관 질량)에서
검토했습니다. 그 문제들을 그 오차 지표, 곧 해석 대역의 max |ΔZ| / max |Z|로
여기서 다시 계산했습니다. 이 지표는 봉우리가 기준 크기가 되므로 위의 점별
지표보다 훨씬 작습니다. 공통 자료: 50 × 40 mm, d = 0.1 mm, eps_r 4.3, 상수
tan delta 0.02, 구리 5.8e7 S/m, (10, 10), (40, 30), (25, 20) mm의 1 mm 정사각형
포트. 이 계산은 측정이며 시험 묶음에는 없습니다(2026-11-29).

| 문제 | 시제품 | 여기 |
|---|---|---|
| 모드 합 대 방향당 400모드의 자신, Z11, 1 MHz~3 GHz 120개 주파수 | 100: 1.3e-5; 200: 1.5e-6 | 100: 1.4e-5; 200: 1.9e-6 |
| FEM 대 모드 합, 같은 훑기 | h = 0.5, 0.25, 0.125 mm: Z21 1.5e-4, 3.8e-5, 9.5e-6; Z11 2.9e-4, 1.0e-4, 5.1e-5 | 4615, 18230, 72362절점(far_size 1, 0.5, 0.25 mm): Z21 4.9e-6, 1.0e-6, 2.4e-7; Z11 5.4e-5, 1.4e-5, 4.0e-6. 기본 메시(4942절점): Z21 6.9e-5, Z11 8.5e-5 |
| 띠 100 × 2 mm, 끝 패치 0.4, 0.1 mm, 10 MHz~3 GHz 200개 주파수, 무손실과 손실: 모드 합(띠 방향 2000모드) 대 선로 닫힌 식 | ≤ 2.4e-7 | Z11 1.1e-8~2.3e-7; Z21 ≤ 6e-15 |
| 같은 띠: 패치 포트 대 점 포트 `Z0 / tanh(gamma L)` | 1.1e-3 (0.4 mm), 2.7e-4 (0.1 mm) | 무손실 1.1e-3, 2.7e-4; 손실 1.5e-3, 3.8e-4 |
| 같은 띠: FEM(far_size 0.25 mm) 대 선로 닫힌 식 | 계산 안 함 | Z11 8.4e-6~3.1e-5; Z21 3.7e-6~8.5e-6 |
| 30 × 25 mm 모서리를 잘라낸 평면, 포트 1과 2, 60개 주파수: 모드 + 정적 보정 대 direct | 5, 20, 80모드: 4.2e-4, 1.9e-4, 2.4e-5 | 5, 20, 78모드(비 1.4, 3, 6.3; 22536절점): 3.9e-5, 3.3e-7, 3.1e-9 |

## 가장자리, 단락, 도체 포트

```python
import numpy as np
from sipi import PlanePair, PlanePort, circle

mm = 1e-3
pair = PlanePair(
    circle((0, 0), 8*mm, n=128), separation=0.4*mm, dielectric=4.0, conductivity=None,
    rim="shorted",                                                  # "open" (default), "shorted", "matched"
    shorts=[circle((0.6*mm*np.cos(a), 0.6*mm*np.sin(a)), 0.125*mm)  # ground vias: V = 0
            for a in np.pi/4 + np.pi/2*np.arange(4)],
    ports=[PlanePort("barrel", circle((0, 0), 0.125*mm), contact="conductor")])
pair.impedance([1e7, 5e9]).z[:, 0, 0]          # barrel impedance between the planes (ohm)
pair.modes(10e9).frequency                      # resonances with the barrel open (Hz)
```

- `rim="open"`(기본값)은 위에서 말한 맨 가장자리입니다. `rim="shorted"`는 외곽을 V = 0으로
  둡니다. 두 평면을 잇는 비아 울타리나 금속 벽입니다. 이때는 균일 모드가 없고, 낮은
  주파수에서 임피던스가 유도성입니다. `rim="matched"`는 원형 외곽에서만 쓰며, 바깥으로
  나가는 원통파를 내보냅니다. `dV/dn = −k H1(kR) / H0(kR) V`이고 `k = sqrt(−Zs Ys)`, H는
  제2종 한켈 함수입니다. 원의 중심에 대해 축대칭인 장 성분에는 정확하므로, 중심 가까이의
  원천을 둘러싼 무한 평면 쌍을 대신합니다. 이 조건은 주파수에 따라 바뀌므로 정합 가장자리는
  `method="direct"`가 필요하고 모드가 없습니다.
- `shorts`는 두 평면을 잇는 도체(접지 비아 등)입니다. 가장자리를 V = 0으로 둔 구멍입니다.
- `PlanePort(name, shape, contact="conductor")`는 가장자리 전체가 한 전위(포트 전압)인
  구멍이고, 포트 전류가 그 가장자리로 들어갑니다. 두 평면을 지나는 비아 배럴입니다. 같은
  크기의 균일 전류 패치는 낮은 주파수 인덕턴스를 더 크게 읽습니다. 패치 평균이 약
  `μ0 d / (8π)`를 더하기 때문입니다.
- `method="cavity"`(닫힌 식 직사각형)는 단락 가장자리도 받습니다. 패치 포트만 있고
  단락이 없어야 합니다.

## 한계

- 균질한 유전체 하나를 둔 평면 쌍 하나. 비아, 다른 층, 구멍을 통한 다른
  평면 쌍과의 결합은 없습니다.
- 프린지 전계와 방사가 없는 가장자리(정합 가장자리는 바깥으로 나가는 축대칭 파만
  정확히 다룸), 전도도가 같은 두 평면, 표면 거칠기 없음.
- 기본 `sqrt(f)` 도체 손실은 표피 깊이가 구리 두께보다 작은 곳에서
  성립합니다(진단에서 알립니다). `surface_impedance="finite"`에는 이 한계가
  없습니다.
- 주파수는 0보다 커야 합니다. 단락이나 단락 가장자리가 없으면 평면 쌍만으로는 DC에서
  개방 회로입니다.
- 디커플링 커패시터, 레귤레이터, 목표 임피던스, 저장 문서는
  [`sipi.pdn`](pdn.md)에 있습니다.
