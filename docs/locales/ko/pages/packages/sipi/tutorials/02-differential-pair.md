# 2. 100 Ω 차동 쌍의 선폭 찾기

[English](../../../../../../packages/sipi/tutorials/02-differential-pair.md)

[안내서](README.md) · 이전: [1. 첫 마이크로스트립](01-first-microstrip.md) ·
다음: [3. 재료·금속 손실 계산](03-materials-and-loss.md)

간격 0.2 mm, 기판 두께 0.1 mm, 구리 두께 35 µm를 고정하고 100 Ω 차동 쌍의 선폭을
찾습니다. 먼저 0.15 mm 선폭의 두 모드 임피던스를 읽고, 0.12–0.20 mm 사이에서 탐색한 뒤
더 촘촘한 메시에서도 목표의 1 Ω 이내인지 확인합니다. 예제는 필요한 단면을 직접 만듭니다.
실제 보드에 같은 탐색을 적용하기 전에는 [정확도 점검](06-reading-accuracy.md)을 해 두세요.

## even, odd, 차동 임피던스

나란한 두 트레이스에는 모드가 두 개 있습니다. `even_odd()`는 두 모드와 거기서 나온 차동
임피던스(`z_diff = 2 z_odd`), 공통 임피던스(`z_common = z_even / 2`)를 돌려줍니다.

```python
from sipi import coupled_microstrip

def pair(width):
    return coupled_microstrip(width=width, gap=0.2e-3, substrate_height=0.1e-3,
                              eps_r=3.8, thickness=35e-6)

modes = pair(0.15e-3).analyze().even_odd()
print({name: round(value, 2) for name, value in modes.items()})
```

트레이스 0.15 mm, 간격 0.2 mm이면 차동 임피던스가 약 102 Ω입니다. `even_odd()`는 두
트레이스가 실제로 대칭 쌍인지 확인하고 아니면 거부합니다. 폭이 다른 쌍은
[비대칭 쌍](../asymmetric_pair.md)의 순방향 전류 물리량 `z_diff_forward`를 쓰세요.

## 선폭 탐색

`seek_impedance`는 매개변수 하나를 두 경계 사이에서 바꾸며 물리량이 목표의 `tolerance` 안에
들 때까지 찾습니다. 그다음 `edge_size`, `far_size`, `grade`를 절반으로 줄인 메시에서 한 번 더
풀고, 그 세분 결과도 허용오차를 만족할 때만 설계를 받아들입니다.

```python
from sipi import seek_impedance

design = seek_impedance(pair, (0.12e-3, 0.2e-3), 100.0, quantity="z_diff",
                        tolerance=1.0, max_evaluations=12)
print(f"width = {design.parameter * 1e3:.4f} mm, Zdiff = {design.impedance:.2f} ohm, "
      f"refined = {design.refined_impedance:.2f} ohm, solves = {len(design.history)}")
assert abs(design.refined_impedance - 100.0) <= 1.0
```

0.155 mm 근처의 폭을 찾습니다. `max_evaluations`는 세분 풀이를 포함한 모든 전계 풀이 수이며,
확인되지 않은 폭을 돌려주는 대신 (완료된 이력을 담은) `GoalSeekError`로 멈춥니다. 한쪽 끝이 이미 허용오차를 만족하면 그 값을 고른 뒤 세분한 메시에서
확인할 수 있습니다. 그렇지 않으면 양쪽 끝의 임피던스가 목표를 사이에 두어야 합니다.

알아 둘 점:

- 여기서는 간격을 고정했으므로 폭과 함께 피치가 바뀝니다. 피치를 고정하려면
  `fixed_pitch_m`이 있는 저장 목표를 쓰세요([템플릿과 설계](../design.md#목표-임피던스)).
- `ImpedanceDesignDocument`는 같은 탐색을 JSON으로 저장해 다시 실행하고 보관할 수 있게
  합니다. 저장 입력을 실행하는 방법은 5편에 있습니다.
- 허용오차는 계산값에 대한 것입니다. [6편](06-reading-accuracy.md)처럼 자신의 단면에서
  메시와 외곽 상자의 영향을 각각 확인하세요.
