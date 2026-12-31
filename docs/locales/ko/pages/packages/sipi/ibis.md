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
실행하지도 않으므로** 브라우저에서도 동작합니다. `AMI_Init` 실행은 일반 Python 설치에서만 따로 켜는
단계입니다(아래).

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

## AMI_Init 실행 (일반 Python 설치)

> **경고.** 모델 라이브러리의 네이티브 코드를 사용자 권한으로 실행합니다. 별도
> 프로세스는 모델이 죽거나 멈춰도 SIPI가 함께 멈추지 않게 할 뿐, 보안 격리가
> **아닙니다**. 믿을 수 있는 모델만 실행하세요.

둘째 Python 인터프리터를 띄우므로 일반 Python 설치(명령줄이나 직접 쓴
스크립트)에서만 동작합니다. 브라우저 엔진은 네이티브 라이브러리를 불러올 수
없고, 패키지된 데스크톱 프로그램(컴파일된 Windows 실행 파일)은 띄울
인터프리터가 없어서 둘 다 `AmiNativeCodeUnavailable`을 올립니다. 저장된 아이
문서를 이 함수로 돌리는 `sipi ami-eye` 명령은 아래에 있고, `sipi gui
--allow-native-code`는 같은 실행을 아이 모듈에서 제공합니다([로컬 작업
화면](local_ui.md#ibis-ami-모델-실험-일반-python-설치)).

`sipi.ibis_ami_run.run_ami_init(ibs_folder, executable, impulse, parameters_in,
aggressors=(), allow_native_code=False, timeout=60.0)`은 모델의 `AMI_Init`과
`AMI_Close`를 자식 Python 프로세스에서 차례로 부르고 `AmiInitResult`를
돌려줍니다: 같은 격자의 등화된 임펄스, 등화된 공격자 열, `AMI_parameters_out`,
모델 메시지. `ami_pulse`는 그 임펄스를 `statistical_eye`, `bit_eye` 등 아이 함수에
쓸 펄스로 바꿉니다.

<!-- example: not run, needs a compiled AMI model -->
```python
from pathlib import Path
from sipi.eye_diagram import statistical_eye
from sipi.eye_engine import TimeGrid, impulse_response
from sipi.ibis import loads_ibis
from sipi.ibis_ami import loads_ami, ami_parameters_in
from sipi.ibis_ami_run import run_ami_init, ami_pulse

folder = Path('vendor_kit')                      # your own model kit, on your own computer
model = loads_ibis((folder / 'serdes.ibs').read_text(encoding='ascii')).models['rx']
entry = next(e for e in model.algorithmic if e.os.lower().startswith('linux') and e.bits == 64)
ami = loads_ami((folder / entry.ami_file).read_text(encoding='ascii'))

grid = TimeGrid(unit_interval=100e-12, samples_per_ui=32, window_ui=64)
channel = impulse_response(grid, channel_spectrum)   # the channel's transfer on grid.frequency
result = run_ami_init(folder, entry, channel, ami_parameters_in(ami), allow_native_code=True, timeout=60)
eye = statistical_eye(ami_pulse(result.impulse))
print(result.message, eye.height, eye.width)
```

- `allow_native_code=True`를 넘기지 않으면 아무것도 실행하지 않고
  `AmiNativeCodeNotAllowed`를 올립니다. `.ibs`·`.ami` 파일을 읽는 것만으로는
  실행기를 import하지 않습니다.
- 실행하기 전에 실행 파일이 `.ibs` 폴더 안으로 풀려야 하고(심볼릭 링크 포함),
  일반 파일이어야 하며, 이 Python처럼 64비트여야 하고, 이 시스템의 라이브러리
  형식(Linux는 ELF, Windows는 PE, macOS는 Mach-O)과 머신(x86-64 또는 arm64)이
  맞아야 합니다. 아니면 `ValueError`를 올립니다.
- 단위: AMI 모델은 연속 임펄스 응답의 표본(단위 임펄스는 1/sample_interval인
  표본 하나)을, SIPI는 표본마다의 가중치를 씁니다. 실행기는 가중치/dt를 넘기고
  표본·dt를 돌려주며, dt는 격자 간격, `symbol_time`은 격자의 단위 구간입니다.
- 한계: `timeout` 0.1–3600 s(넘으면 자식을 끝냄), `msg`와
  `AMI_parameters_out`은 각각 최대 1 MiB, 표본 2–2^24개, 공격자 열 최대 64개.
  자식의 표준 출력과 오류는 실행 중에 비우고 마지막 64 KiB만 남깁니다. 메모리
  한계는 없습니다. Windows에서는 시간 초과 때 자식만 끝내므로 모델이 직접 띄운
  프로세스는 남을 수 있습니다(Linux와 macOS는 자식의 세션 전체를 끝냄).
- `AmiRunError.kind`가 무엇이 잘못됐는지 알려 줍니다: `crashed`, `timeout`,
  `failed`(함수가 0을 돌려줌, 모델 메시지는 보존), `output_too_large`,
  `bad_output`, `load_failed`. `AMI_Close` 뒤에 0이 아닌 상태로 끝난 자식(예:
  라이브러리를 내릴 때)도 `crashed`입니다. `AMI_Close`는 돌아온 `AMI_Init`마다
  한 번 부릅니다.
- 지원하지 않는 것: `AMI_GetWave`, `AMI_Resolve`, 32비트 모델, `sipi.eye/1`
  문서 안의 AMI 모델. 이 모듈은 실험 기능이며 `sipi`에서 내보내지 않습니다. SIPI
  시험은 시험 중에 컴파일하는 작은 자체 모델만 실행하며, 제조사 모델은 넣지도
  실행하지도 않습니다.

## AMI 모델로 본 아이: `sipi ami-eye` (일반 Python 설치)

> **경고.** 위와 같이 모델의 네이티브 코드는 사용자 권한으로 실행되고, 별도
> 프로세스는 보안 격리가 **아닙니다**. 믿을 수 있는 모델만 실행하세요.
> `--allow-native-code`는 실행할 때마다 직접 적어야 합니다. 저장 문서, `.ibs`나
> `.ami` 파일, 환경 변수, 설정은 이 허용을 대신하지 못합니다.

`sipi ami-eye`는 저장된 `sipi.eye/1` 문서(바뀌지 않음)를 읽고 Tx 모델, Rx 모델
또는 둘 다의 `AMI_Init`을 실행한 뒤 문서의 아이를 계산합니다. AMI 선택은 명령줄로만
주며 문서에 저장하지 않습니다.

```sh
sipi ami-eye eye.json --allow-native-code \
    --rx-ibs kit/serdes.ibs --rx-model serdes_rx --rx-param Model_Specific.ctle_boost=6 \
    --output ami-eye.json
```

- **방향.** `--tx-…`와 `--rx-…`가 쪽을 정하고, 파일과 맞아야 합니다.
  `Executable_Tx`는 Tx에만, `Executable_Rx`는 Rx에만 쓰입니다. 그냥 `Executable`은
  Model_type이 Input이나 Input_ECL이면 Rx, 다른 형이면 Tx입니다. 이 시스템에 맞는
  실행 파일이 여럿이면 `--tx-executable`/`--rx-executable`로 하나를 고릅니다.
  `--tx-param`/`--rx-param PATH=VALUE`는 In과 InOut 매개변수를 `.ami` 경로로
  정하고, Type·Format·범위를 검사합니다.
- **체인**(IBIS 8.0 10.2절, Statistical Simulation Reference Flow). Tx 모델은
  등화가 전혀 없는 채널 임펄스(네트워크 전달 × 문서의 `tx.rise`)를 받습니다. Rx
  모델은 Tx 출력(Tx 모델의 것, 또는 문서의 `tx.ffe`)을 받고, 아이는 마지막 출력을
  씁니다. 모델로 준 쪽은 그 쪽의 문서 등화를 **대신**하므로 그 항목은 null이어야
  합니다: Tx 모델이면 `tx.ffe`, Rx 모델이면 `rx.ctle`와 `rx.dfe`. Tx 모델만 쓰면
  문서의 `rx.ctle`와 `rx.dfe`는 그 뒤에 그대로 적용됩니다. 명령은 체인을 출력합니다.
  예: `channel -> tx.rise -> tx AMI_Init -> rx.ctle -> rx.dfe`.
- **누화.** 동기 공격자는 같은 `AMI_Init` 호출의 추가 열이 되고, 모델의 필터가
  그 열에도 적용됩니다. Rx 모델에서는 이것이 참조 흐름 그대로입니다. Tx 모델에서는
  공격자 송신기를 피해자 송신기의 복사본으로 봅니다(문서의 `tx.ffe`도 이미 그렇게
  가정함). 입력에 따라 바뀌지 않는 Tx 모델이면 정확합니다. 이 가정은 출력되고
  결과에도 기록됩니다(`aggressor_tx: "victim-copy"`). 모델의
  `Max_Init_Aggressors`(없으면 0)보다 공격자가 많으면 거절합니다.
- **실행 전에 거절**하고 이유를 알려 줍니다: `Init_Returns_Impulse`가 False인
  모델(`AMI_GetWave`가 필요하며 SIPI는 지원하지 않음), 문서의
  `analysis.equalization_search`, `tx.edge_jitter`, 자유 동작 공격자, 모델 쪽의
  문서 등화. `GetWave_Exists`가 True인 모델은 `AMI_Init`만으로 실행하고, 결과에 그
  사실을 적습니다.
- **실행 전에** 라이브러리마다 풀린 경로와 SHA-256, 그리고 경고 문장을 출력합니다.
  해시는 각 `AMI_Init` 직전에 다시 확인합니다.
- **결과.** 새 `sipi.ibis-ami-eye/1` JSON입니다. `eye`는 아이 실행 결과와 같은
  객체이고, `ami`에는 체인, `aggressor_tx`, 쪽마다 `.ibs`와 라이브러리 SHA-256,
  모델, 방향, `parameters_in`, `parameters_out`, 모델 메시지, `close_returned`,
  `getwave_not_used`, 그리고 경고 문장, 메모, 한계가 들어 있습니다. 결과 전용이므로
  `sipi run`과 `sipi validate`는 이를 거절합니다.
- **종료 상태**: 0 성공. 2는 `--allow-native-code`가 없을 때(필드 계산을 포함해
  아무것도 실행하지 않음), 컴파일된 프로그램에서, 거절된 입력일 때. 1은 모델이나
  계산이 실패했을 때. 3은 출력을 쓸 수 없을 때(이미 있는 경로는 덮어쓰지 않음).
- `sipi gui --allow-native-code --ami-ibs FILE.ibs`로 시작한 로컬 작업 화면도 같은
  실행을 제공하며, 실행마다 확인을 묻습니다([로컬 작업
  화면](local_ui.md#ibis-ami-모델-실험-일반-python-설치)).
- **한계**: 라이브러리 해시와 로드는 따로 일어나므로 그 사이에 바뀐 파일은 잡지
  못합니다. 모델이 스스로 싣는 라이브러리는 해시하지 않습니다. 쪽마다 `AMI_Init`
  한 번이며 `AMI_GetWave`는 부르지 않습니다. 위의 실행기 한계도 적용됩니다.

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
