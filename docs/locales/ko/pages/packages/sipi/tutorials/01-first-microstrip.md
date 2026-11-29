# 1. 설치와 첫 마이크로스트립

[English](../../../../../../packages/sipi/tutorials/01-first-microstrip.md)

[안내서](README.md) · 다음: [2. 차동 쌍](02-differential-pair.md)

## 설치

SIPI는 엔진 패키지 두 개, galerkin(유한요소)과 meshine(메시 생성)을 씁니다. 둘 다
`dependencies.json`에 적힌 커밋에서 빌드합니다. 아직 PyPI에 없으므로 그 커밋에서 설치한
뒤, SIPI는 의존성 해석 없이 설치합니다.

```sh
git clone https://github.com/fieldalgo/openphysics
git -C openphysics checkout <commit from sipi/dependencies.json>
python -m pip install ./openphysics/packages/meshine ./openphysics/packages/galerkin
python -m pip install numpy scipy shapely
python -m pip install --no-deps ./sipi
python -m sipi --version
```

정확한 커밋이 왜 중요한지, 설치된 빌드를 어떻게 확인하는지는 [개발](../../../../../../development.ko.md)에
있습니다.

## 첫 마이크로스트립

템플릿은 기판 치수 몇 개로 완전한 단면을 만듭니다. 접지면 위 0.2 mm FR-4급 유전체(εr 4.3)에
놓인 35 µm 구리, 폭 0.35 mm 트레이스입니다.

```python
from sipi import microstrip

section = microstrip(width=0.35e-3, substrate_height=0.2e-3, eps_r=4.3,
                     thickness=35e-6)
line = section.analyze()
print(f"Z0 = {line.z0:.2f} ohm, eps_eff = {line.eps_eff:.3f}, "
      f"delay = {line.delay * 1e9:.3f} ns/m")
print("C =", line.C, "F/m;  L =", line.L, "H/m")
assert 49 < line.z0 < 52
```

Z0 ≈ 50.7 Ω, εeff ≈ 3.13이 출력됩니다. `analyze()`는 단면을 메시하고 유전체가 있을 때와
진공일 때 정전기장을 한 번씩 풀어 미터당 행렬을 돌려줍니다. `z0`, `eps_eff`, `delay`는
신호 도체가 하나일 때의 값입니다.

## 템플릿이 만든 것

결과는 보통의 `CrossSection`입니다. 아래 접지에서부터 쌓은 층, 위치가 정해진 트레이스,
그리고 그 둘레의 유한한 상자입니다.

```python
print([(layer.name, layer.thickness, layer.eps_r) for layer in section.layers])
print("box", section.width, "m wide,", section.height, "m high;",
      "walls:", section.bottom, section.top, section.sides)
print("mesh:", section.mesh_settings())
```

전계는 이 상자 안에서 풀리므로 상자 크기가 결과에 영향을 줍니다. 2026-11-28부터
마이크로스트립 템플릿은 폭이 기판 높이의 80배이고 공기가 40배인 상자(상자 규칙 `v2`)를
쓰며, 벽은 열린(절연) 벽입니다. 상자와 메시가 답을 얼마나 바꾸는지, 어떻게 확인하는지는
6편에서 다룹니다. 템플릿 목록과 매개변수는 [템플릿과 설계](../design.md)에 있습니다.

## 내 적층 단면

템플릿은 지름길입니다. 다른 적층은 층과 트레이스를 직접 적습니다.

```python
from sipi import CrossSection, Layer, Trace

custom = CrossSection(
    layers=[Layer("core", 0.2e-3, eps_r=4.3), Layer("air", 4e-3)],
    traces=[Trace("sig", x=0.0, width=0.35e-3, y=0.2e-3, thickness=35e-6)],
    width=8e-3)
print(f"Z0 = {custom.analyze().z0:.2f} ohm")
```

이 상자(8 mm × 4.2 mm)는 템플릿 상자보다 작아서 Z0가 약 0.1 Ω 높게 나옵니다(6편 참고).
`CrossSection`, `Layer`, `Trace`의 전체 설명과 테이퍼·다각형 트레이스, 국소 유전체 영역은
[개요](../overview.md)에 있습니다.
