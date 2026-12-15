# 다중 길이 선로의 전파 상수 추출 (실험)

[English](../../../../../packages/sipi/multiline.md)

[균일 선로 네트워크](network.md) · [Touchstone 입력](touchstone.md)

`sipi.multiline.extract_multiline(networks, lengths, eps_eff_hint=None)`는 **같은 선로를 길이만 달리하고 동일한
접속부(launch)를 사용해 측정한** 2포트 측정 2개 이상에서 다음을 구합니다.

- 전파 상수 γ(f) = α + jβ
- 감쇠 α (Np/m, dB/m)
- εeff(f) = (βc/ω)²

접속부(커넥터·패드·비아)와 선로 임피던스는 몰라도 됩니다. 실험 API라서 이름과 반환 필드가 바뀔 수 있습니다.

<!-- example: not run, fragment, needs measured line_25mm.s2p, line_75mm.s2p and line_150mm.s2p files -->
```python
from pathlib import Path
from sipi.touchstone import loads_touchstone
from sipi.multiline import extract_multiline

files = ["line_25mm.s2p", "line_75mm.s2p", "line_150mm.s2p"]
nets = [loads_touchstone(Path(p).read_text(encoding="ascii"), ports=2) for p in files]
result = extract_multiline(nets, [0.025, 0.075, 0.150])
result.eps_eff          # (beta c / omega)^2 per frequency
result.alpha_db_per_m   # attenuation in dB/m
result.residual_beta    # pair scatter, rad/m (needs three or more lines)
```

`eps_eff`는 주파수별 (beta c / omega)^2이고, `alpha_db_per_m`은 dB/m 단위 감쇠이며,
`residual_beta`는 선로 쌍 사이의 산포(rad/m)로 선로가 세 개 이상이어야 합니다.

## 방법

각 측정은 접속부 A, 선로, 접속부 B의 종속(T) 행렬 곱 A·T(L)·B입니다. 선로 i < j에 대해 다음이 성립합니다.

M_j M_i⁻¹ = A T(L_j − L_i) A⁻¹

이는 diag(e^(−γΔL), e^(+γΔL))와 닮은 행렬이므로, 고유값에서 A, B, 선로 임피던스 없이 γ를 얻습니다.
이것은 TRL 보정의 line 단계입니다(Engen, Hoer 1979). 재료 물성 결정에 쓰는 것도 같은 생각입니다(Janezic, Jargon 1999).

- **쌍:** 선로가 3개 이상이면 모든 쌍을 풉니다.
- **결합:** 쌍별 추정을 가중치 ΔL²·|sinh(γΔL)|²로 결합합니다.
  - 이 가중치는 같은 크기의 독립 S 잡음에서 고유값 추정의 1차 역분산입니다.
  - 길이 차가 반파장 정수배에 가까운 쌍은 두 고유값이 만나 조건이 나빠지므로 가중치가 작아집니다.
  - multiline 방법(Marks 1991)의 가중 생각을 따랐습니다. Marks의 Gauss–Markov 추정 전체는 아니며, VNA 보정도 하지 않습니다.
- **가지 추적:**
  - 주파수마다 결합 γ를 이전 두 결합값에서 선형 예측합니다. 모든 쌍은 이 공통 예측에 가장 가까운 고유값 배정과 2π 가지를 고릅니다.
  - 쌍마다 자기 이력이 아니라 결합값으로 예측하는 것은 **반파장 퇴화점**에서 중요합니다.
    - 어떤 쌍의 βΔL이 π의 정수배이면 두 고유값 e^(∓γΔL)이 만나고, 잡음이 둘을 바꿔 놓을 수 있습니다.
    - 자기 이력을 따르는 쌍은 교차 뒤에도 틀린 고유값에 머물 수 있습니다.
    - 결합값을 따르면 다른 쌍들이 되돌려 놓습니다.
  - 첫 표본은 주 가지(모든 쌍에서 0 < βΔL < π)를 쓰거나, `eps_eff_hint`에 가장 가까운 가지를 씁니다.

## 반환값

| 필드 | 뜻 |
|---|---|
| `frequency`, `lengths` | 입력 주파수, 오름차순 길이 |
| `gamma` | 결합한 γ, 1/m (`alpha`, `alpha_db_per_m`, `beta`, `eps_eff`는 여기서 계산) |
| `pairs`, `pair_gamma`, `weights` | `lengths`의 쌍 색인, 쌍별 γ, 가중치 |
| `separation` | 쌍들 중 가장 큰 \|sinh(γΔL)\|. 0에 가까우면 그 주파수는 조건이 나쁨 |
| `residual_alpha`, `residual_beta` | 결합 `gamma`에 대한 쌍 추정의 가중 RMS 산포 (선로 2개면 NaN) |
| `branch_consistent` | 어떤 쌍의 β가 결합 β와 그 쌍 가지 간격 2π/ΔL의 1/4보다 더 다르면 False (선로 2개면 None). **False인 주파수의 결과는 쓰지 마십시오** |

잔차는 일관성 지표이지 보정된 불확도가 아닙니다.

- 합성 시험에서 잔차 중앙값은 실제 β 오차와 같은 크기이고, 더한 S 잡음에 비례해 커졌습니다.
- 모든 선로가 공유하는 오차는 잡지 못합니다. 예를 들어 선로마다 접속부가 다르거나 길이 눈금이 틀린 경우입니다.

## 조건과 한계

- **입력:**
  - 2포트 `LineNetwork`(포트 1 가까운 쪽, 포트 2 먼 쪽)
  - 같은 주파수와 기준 임피던스
  - 서로 다른 음이 아닌 길이. 길이 차만 쓰입니다.
- **동일한 접속부:** 접속부는 모든 선로에서 같아야 하고 선로는 균일해야 합니다.
  - 자료만으로는 이를 증명할 수 없습니다.
  - 선로 2개이고 접속부가 서로 다르면, 잔차 증가 없이 γ가 치우칩니다.
- **주파수 간격:** β를 분해해야 합니다. 가장 긴 길이 차에서 한 간격 동안 βΔL 변화가 대략 π/2보다 작아야 합니다.
  - 힌트가 없으면 가장 낮은 주파수에서 모든 쌍이 βΔL < π여야 합니다.
  - 그렇지 않으면 β 기준으로 참값에서 π/ΔL 안의 `eps_eff_hint`를 주십시오.
  - 틀린 힌트는 쌍들이 서로 다른 가지에서 시작하는 첫 표본들에서 `branch_consistent` False로 드러납니다.
  - 그 뒤에는 모든 쌍이 결합된 (틀린) 예측을 따르므로 나중 표본은 일관돼 보일 수 있습니다. 대역 시작 부분을 확인하십시오.
  - 선로 2개로는 알 수 없습니다.
- **`branch_consistent` 사용:** False인 주파수는 버리고 원인을 확인하십시오. 원인 후보는 다음과 같습니다.
  - 틀린 시작
  - 너무 성긴 주파수 간격
  - 고유값 간격과 비슷한 잡음
  - 길이 외에 서로 다른 선로
  - 시험에서는 큰 잡음(5선, S 잡음 1e-2)에서도 True를 유지합니다(6000 표본 중 최대 5개 False).
  - 2026-11-29 공개 측정 비교에서는 이전의 자기 이력 추적이 주파수의 22 %를 False로 남겼고, 100 GHz 이상에서 εeff를 약 0.5 % 치우치게 했습니다.
- **믿을 수 있는 대역:** 관심 주파수마다 적어도 한 쌍의 \|sinh(γΔL)\|가 0에서 충분히 떨어지도록 길이를 고르십시오. TRL의 흔한 규칙은 위상 차 20°–160°입니다.
- **제공하지 않는 것:** 선로 임피던스, 발 디임베딩 S, 인과성·수동성 검사, VNA 보정입니다. 측정 네트워크와 모델 비교는 [Touchstone](touchstone.md) 문서를 보십시오.
- **단위와 규약:** SI 단위, exp(+jωt)입니다. 앞방향 투과의 위상이 음수이므로 β > 0입니다.

## 검증

`tests/sipi/test_multiline.py`는 추출 코드와 독립된 닫힌 꼴 ABCD 행렬로 선로와 비대칭 집중 소자 발을 만들어 다음을 확인합니다.

- **복원:** 정확한 γ = √((R+jωL)(G+jωC))를 상대 1e-9로 되찾습니다. R(f)는 표피 효과형, G(f)는 일정 손실 탄젠트입니다.
  - 선로 2개와 3개, 입력 순서 무관, 2π를 여러 번 감는 경우
  - 1 GHz 이상에서 첫 표본 힌트를 준 경우, Touchstone 왕복, DC 표본 포함
- **틀린 힌트:** 첫 표본에서 가지 불일치로 표시됩니다.
- **반파장 퇴화:** βΔL = π를 지나는 짧은 쌍(10, 14 mm)이 S 잡음 3e-3(씨앗 10개)에서 가지 일관성을 유지합니다. β 오차 중앙값은 1.5e-4 미만입니다.
- **큰 잡음, 선로 5개** (S 잡음 1e-2, 씨앗 20개):
  - 6000 표본 중 False 최대 5개, β 오차 중앙값 5e-4 미만
  - 같은 자료에서 scikit-rf `NISTMultilineTRL` 대비 β 오차 중앙값이 1.5배 이하입니다(교차 검사, scikit-rf가 없으면 로컬에서 건너뜀; 측정값 1.33).
- **잡음:** S 잡음을 10배 늘릴 때마다(1e-5 → 1e-3) 잔차도 약 10배 커집니다.
- **거부:** 잘못된 입력은 거부합니다.

외부 측정 자료는 쓰지 않았습니다. 실제 측정과의 일치는 이 시험으로 확인되지 않습니다.

## 참고 문헌

- G. F. Engen, C. A. Hoer, "Thru-Reflect-Line: An improved technique for calibrating the dual six-port automatic network analyzer," *IEEE Trans. MTT*, 27(12):987–993, 1979.
- R. B. Marks, "A multiline method of network analyzer calibration," *IEEE Trans. MTT*, 39(7):1205–1215, 1991.
- M. D. Janezic, J. A. Jargon, "Complex permittivity determination from propagation constant measurements," *IEEE Microwave and Guided Wave Letters*, 9(2):76–78, 1999.
