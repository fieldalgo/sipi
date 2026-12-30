# IBIS 버퍼 자료 (실험)

[English](../../../../../packages/sipi/ibis.md) · [집중 소자 네트워크](lumped_network.md) · [네트워크 조립](network_assembly.md)

`sipi.ibis`는 IBIS `.ibs` 파일의 기본 내용을 읽어, 실무자가 이미 가진 값(에지 시간,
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
`[External Model]`, `[External Circuit]`, `[Model Selector]`,
`[Submodel]`, `[Diff Pin]`, `[Series Pin Mapping]`, `[Driver Schedule]`, `[Receiver Thresholds]`,
`[Model Spec]`, `[Composite Current]`, `[ISSO PU]`/`[ISSO PD]`, `[Define Package Model]` 같은
패키지 모델 키워드, EBD 보드 기술. 별도 패키지(`.pkg`)·EBD 파일은 읽지 않습니다.

## IBIS-AMI 매개변수 파일

IBIS-AMI 모델은 `[Model]`에 `[Algorithmic Model]` 블록이 있는 `.ibs` 파일, `.ami` 매개변수 정의
파일, 컴파일된 실행 파일(`.dll`/`.so`)로 옵니다. SIPI는 두 텍스트 파일만 읽고 **실행 파일은 불러오지도
실행하지도 않으므로** 브라우저에서도 동작합니다. AMI 모델 실행은 지원하지 않습니다.

```python
from sipi.ibis import loads_ibis
from sipi.ibis_ami import loads_ami, ami_parameters_in, parse_parameter_string, ami_capabilities

ibs = """[IBIS Ver] 7.1
[File Name] serdes.ibs
[Component] SERDES
[Pin] signal_name model_name
1 TXP tx
[Model] tx
Model_type Output
C_comp 1.0pF 0.8pF 1.2pF
[Algorithmic Model]
Executable Linux_gcc12_64 tx.so tx.ami
Executable Windows_VisualStudio17_64 tx.dll tx.ami
[End Algorithmic Model]
[End]
"""
ami_text = """(tx
  (Reserved_Parameters
    (AMI_Version (Usage Info) (Type String) (Value "7.1"))
    (Init_Returns_Impulse (Usage Info) (Type Boolean) (Value True))
    (GetWave_Exists (Usage Info) (Type Boolean) (Value False))
  )
  (Model_Specific
    (taps
      (-1 (Usage In) (Type Tap) (Range -0.1 -0.25 0))
      (0 (Usage In) (Type Tap) (Range 0.8 0.5 1.0))
    )
    (swing (Usage In) (Type Integer) (List 600 800 1000) (Default 800)
      (List_Tip "low" "mid" "high"))
  )
)
"""
executables = loads_ibis(ibs).models['tx'].algorithmic
assert [(e.os, e.bits, e.executable) for e in executables] == [('Linux', 64, 'tx.so'),
                                                              ('Windows', 64, 'tx.dll')]
ami = loads_ami(ami_text)
report = ami_capabilities(ami, executables)
assert report.init_returns_impulse and not report.getwave_exists
text = ami_parameters_in(ami, {('Model_Specific', 'swing'): 1000})
assert text == '(tx (taps (-1 -0.1) (0 0.8)) (swing 1000))'
assert parse_parameter_string(text, ami)[('Model_Specific', 'swing')] == 1000
```

- `loads_ibis`는 `[Algorithmic Model]`의 `Executable`, `Executable_Tx`, `Executable_Rx` 줄을
  `IbisModel.algorithmic`(`AmiExecutable`: 방향, `Platform_Compiler_Bits`의 os·compiler·bits 필드,
  실행 파일과 `.ami` 파일)로 읽습니다. 파일 규칙을 어기는 블록은 읽지 않습니다: I/O 모델의 `Executable`이나
  다른 모델의 `Executable_Tx/_Rx`, `os_compiler_32|64` 꼴이 아닌 `Platform_Compiler_Bits`, 절대 경로나
  `..`, 같은 플랫폼의 반복, Tx와 Rx가 같은 `.ami` 파일, 한 `[Model]`의 둘째 `[Algorithmic Model]`,
  `[Submodel]` 아래의 것, 빠진 `[End Algorithmic Model]`. 기본값(`algorithmic='report'`)에서는 그런 블록을
  `unsupported`에 적고 `IbisFile.problems`에 `[Algorithmic Model] (line N: reason)`을 남기므로 파일의
  나머지는 그대로 읽힙니다. `algorithmic='strict'`이면 대신 `ValueError`를 올립니다. 읽은 블록이 없는
  모델은 `algorithmic == ()`입니다.
- `sipi.ibis_ami.loads_ami(text)`는 매개변수 트리를 `AmiFile`(`Reserved_Parameters`, 선택적
  `Model_Specific`, 그룹과 Usage·Type·Format·형이 정해진 값을 가진 `AmiParameter`)로 읽습니다.
  Usage(In, Out, Info, InOut, Dep), Type(Float, Integer, String, Boolean, Tap, UI), Format(Value, Range,
  List와 List_Tip, Corner, Increment, Steps, Labels와 열별 Type을 가진 Table, Gaussian, Dual-Dirac, DjRj)
  낱말, Format마다 받는 Type, Default 규칙(허용 값의 원소, Value·Usage Out·Table·지터 형식과 함께
  쓰지 않음), `Init_Returns_Impulse`와 `GetWave_Exists`의 존재, AMI_Version 5.1부터
  Reserved_Parameters가 먼저 오는지를 검사합니다. AMI_Version이 없는 파일은 5.1보다 오래된 것으로
  읽습니다. 오류는 줄과 열을 알려 줍니다. 파일은 ASCII, 최대 4 MiB, 깊이 64까지입니다. `dumps_ami`는
  트리를 다시 씁니다.
- `ami_parameters_in(ami, selections, corner='typ')`는 `AMI_Init`에 넘길 `AMI_parameters_in` 문자열을
  만듭니다: 루트 이름과, 고른 값 또는 기본값을 가진 Usage In·InOut 매개변수이며, 그룹 구조는 유지하고
  Table 행은 펼칩니다. 고른 값은 List, Range, Corner, Increment/Steps 값에 맞는지 검사합니다.
  `parse_parameter_string`은 그런 문자열(또는 `usages=('Out', 'InOut')`로 `AMI_parameters_out`
  문자열)을 다시 읽습니다.
- `ami_capabilities(ami, executables)`는 AMI_Version, `AMI_Init`이 임펄스 응답을 돌려주는지,
  `AMI_GetWave`가 있는지, 실행 파일의 플랫폼, 알아보지 못한 Reserved_Parameters 이름을 보고합니다.
  의미까지 검사하는 예약 매개변수는 필수 세 개뿐입니다. 다른 예약 이름은 이름으로만 알아보며, 개별
  예약 매개변수의 판 제한(6.1부터인 Usage Dep 말고)은 검사하지 않습니다.

이 모듈은 Python 표준 라이브러리만 쓰고 `sipi`에서 내보내지 않습니다. IBIS 8.0 규칙은 인터페이스
사실로만 쓰고 규격 본문은 옮기지 않았습니다. 시험은 직접 쓴 파일만 씁니다.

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
