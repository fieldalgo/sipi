# IBIS 버퍼 자료 (실험)

[English](../../../../../packages/sipi/ibis.md) · [집중 소자 네트워크](lumped_network.md) · [네트워크 조립](network_assembly.md)

`sipi.ibis`는 IBIS `.ibs` 파일의 기본(비-AMI) 내용을 읽어, 실무자가 이미 가진 값(에지 시간,
출력 저항, 다이·패키지 정전용량과 인덕턴스)을 다시 쓸 수 있게 합니다. 실험용이며 읽기 전용입니다.
버퍼 모델로 시뮬레이션하지 않고, 만든 초안은 검토한 뒤에 실행해야 합니다.

```python
from sipi.ibis import loads_ibis, edge_times, output_resistance, eye_tx_draft, package_draft

text = """[IBIS Ver] 7.1
[File Name] demo.ibs
[Component] DEMO
[Package]
R_pkg 0.25 0.2 0.3
L_pkg 2.0nH 1.5nH 2.5nH
C_pkg 0.5pF 0.4pF 0.6pF
[Pin] signal_name model_name R_pin L_pin C_pin
1 DQ0 drv NA NA NA
[Model] drv
Model_type Output
C_comp 1.5pF 1.2pF 1.8pF
[Voltage Range] 1.8V 1.7V 1.9V
[Pulldown]
-0.5 -25mA -20mA -30mA
 0.0   0     0      0
 0.5  25mA  20mA   30mA
[Ramp]
dV/dt_r 1.08/0.12n 1.0/0.15n 1.2/0.1n
dV/dt_f 1.08/0.11n 1.0/0.14n 1.2/0.1n
R_load = 50
[End]
"""
ibis = loads_ibis(text)
model = ibis.models['drv']
assert edge_times(model)['ramp']['rise'] == 0.12e-9
assert abs(output_resistance(model, 'Pulldown') - 20.0) < 1e-12
tx = eye_tx_draft(model)['tx']          # {'model': 'builtin', 'rise': {...}, 'ffe': None}
package = package_draft(ibis, 'DEMO', [0.0, 1e9, 5e9], pin='1')
assert package['status'] == 'draft-needs-review'
```

## 읽는 것

- 머리말 키워드: `[IBIS Ver]`(처음이어야 함, 5.x–7.x 외 버전은 읽되 보고), `[File Name]`,
  `[File Rev]`, `[Date]`, `[Source]`, `[Notes]`, `[Disclaimer]`, `[Copyright]`. `[End]`는
  마지막이어야 합니다.
- `[Component]`와 `[Manufacturer]`, `[Package]`(R_pkg, L_pkg, C_pkg), `[Pin]`(signal_name,
  model_name, 선택 R_pin, L_pin, C_pin).
- `[Model]`의 Model_type, Polarity, Enable, Vinl, Vinh, Vmeas, Cref, Rref, Vref, C_comp(레일별
  변형 포함), `[Voltage Range]`, `[Temperature Range]`와 기준 키워드, V-I 표 `[Pulldown]`,
  `[Pullup]`, `[GND Clamp]`, `[POWER Clamp]`, `[Ramp]`(dV/dt_r, dV/dt_f, R_load),
  `[Rising Waveform]`·`[Falling Waveform]`의 fixture 값과 V-t 표.
- 형식에 typ·min·max 열이 있으면 모두 읽습니다. `NA`는 `None`(표에서는 NaN)이고 typ 열은 NA일
  수 없습니다. 수는 배율 글자 T, G, M, k, m, u, n, p, f를 받으며(십진 배율이라 `1.5n`은 정확히
  반올림된 1.5e-9) 뒤의 단위 글자는 무시합니다.
- `[Comment Char]`로 주석 글자를 바꿀 수 있고, 키워드 이름은 대소문자를 가리지 않으며 공백과
  밑줄을 같게 봅니다. 120자를 넘는 줄은 `max_line_length=None`이 아니면 거절합니다. ASCII가 아닌
  글자, 빠진 열, 증가하지 않는 표, 잘못된 수는 줄 번호와 함께 거절합니다.

## 읽지 않는 것 (보고)

다른 키워드나 `[Model]` 매개변수는 첫 줄과 횟수와 함께 `unsupported`에 적습니다. 예:
`[Algorithmic Model]`(IBIS-AMI), `[External Model]`, `[External Circuit]`, `[Model Selector]`,
`[Submodel]`, `[Diff Pin]`, `[Series Pin Mapping]`, `[Driver Schedule]`, `[Receiver Thresholds]`,
`[Model Spec]`, `[Composite Current]`, `[ISSO PU]`/`[ISSO PD]`, `[Define Package Model]` 같은
패키지 모델 키워드, EBD 보드 기술. 별도 패키지(`.pkg`)·EBD 파일은 읽지 않습니다.

## 도우미

- `edge_times(model, corner)`: `[Ramp]`(그 dt)와 각 파형 표(표의 처음·마지막 값 사이 20 %·80 %,
  선형 보간)에서 20–80 % 상승·하강 시간과 파형 빼기 램프 차이를 줍니다. 둘은 부하와 fixture가
  달라 합치지 않고 따로 보고합니다.
- `output_resistance(model, table, corner, at_v=0)`: 동작점에서 V-I 표의 |dV/dI|. `at_v`가 표본이면
  중앙 차분, 아니면 둘러싼 표본의 할선입니다. Pullup 표는 pullup 전원 기준입니다.
- `eye_tx_draft(model, corner, source='ramp'|'waveform', edge)`: 아이 문서용 `tx` 조각
  (`model: builtin`, 그 t20_80의 가우스 에지)과 검토 메모. 아이의 가우스 에지는 버퍼를 근사할
  뿐입니다.
- `package_draft(ibis, component, frequency_hz, pin=None, model=None, corner)`: 다이 – 접지로 가는
  C_comp – 직렬 R·L – 접지로 가는 C – 핀 구성의 검증된 `sipi.network-assembly/1` 문서. 핀 RLC가
  있으면 패키지 값을 대신하고 빠진 값은 적습니다. 실행하지 않습니다.

시험 파일은 시험용으로 직접 쓴 작은 합성 `.ibs`이며, 라이선스가 있는 제조사 모델은 넣지
않았습니다. IBIS 사양 본문은 옮기지 않고 키워드 이름만 씁니다.

웹 워크벤치는 아이 모듈(**IBIS 송신기**)에서 IBIS 파일을 읽습니다. 읽은 내용을 보여 주고, `eye_tx_draft`로
송신기 상승 시간을 정하고, `package_draft` 문서를 저장합니다. 같은 함수가 실행되므로 값과 초안은 이
페이지의 것과 같습니다. [아이 모듈](../../../../../../workbench/EYE.ko.md)을 보세요.
