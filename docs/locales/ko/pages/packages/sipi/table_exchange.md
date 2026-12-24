# 적층·결과 표 (CSV)

[English](../../../../../packages/sipi/table_exchange.md)

PCB·적층판 실무에서는 적층, 재료값, 결과 표를 스프레드시트로 주고받는 경우가 많습니다.
`sipi table`은 그런 표와 기존 버전 있는 JSON 문서 사이를 변환합니다. 표는 전달
형식일 뿐입니다. 가져오기는 항상 기존 문서를 만들고, 그 문서의 엄격한 로더가 다시
검사하며, 계산은 하지 않습니다. 기본값·메시 설정·허용오차는 문서의 것을 그대로
쓰며 표가 새로 정하는 것은 없습니다.

| 방향 | 명령 | 받는 것 | 만드는 것 |
|---|---|---|---|
| 표 → 입력 | `sipi table import stackup.csv` | `stackup/1` 표 | `sipi.cross-section/1`·`/2`, `sipi.template-section/1`·`/2`, `sipi.transmission-line/2` |
| 입력 → 표 | `sipi table export input.json` | 위 네 문서 | `stackup/1` 표 |
| 영수증 → 표 | `sipi table results result.json` | `sipi run` 영수증 | `result/1` 표 |
| IPC-2581 → 표 | `sipi table ipc2581 board.xml` | IPC-2581 rev. B/C 적층 | 채워 넣을 `stackup/1` 초안 |

모든 표 명령은 CSV와 함께 `.xlsx`도 읽고 씁니다. [통합 문서](#통합-문서-xlsx)를 보십시오.

`--output`, `--max-input-bytes`는 [저장 입력 명령](cli.md)과 같습니다. 이미 있는
출력 경로는 덮어쓰지 않고(종료 코드 3), 거절된 표나 문서는 이유를 stderr에 쓰고
종료 코드 2를 냅니다. `-`는 stdin/stdout입니다. `export`와 `results`의 `--bom`은
파일 앞에 UTF-8 BOM을 붙입니다. 일부 스프레드시트 프로그램은 BOM이 있어야 ASCII가
아닌 이름을 바르게 보여 줍니다.

```sh
sipi table import stackup.csv --output line.json
sipi run line.json --output result.json
sipi table results result.json --output result.csv
sipi table results result.json --section propagation --output loss.csv
sipi table export line.json --length-unit um --frequency-unit GHz --output check.csv
```

Python 함수는 `sipi.table_exchange`에 있습니다: `stackup_table_to_json(text)`,
`json_to_stackup_table(text, length_unit=, frequency_unit=, layer_order=)`,
`receipt_to_result_table(text, section=)`, `read_result_table(text)`. 표 오류는
`ValueError`의 하위 클래스 `TableError`로 납니다.

## 파일 규칙

- UTF-8, 쉼표 구분, 출력 줄바꿈은 CRLF입니다. 앞의 BOM은 받아들입니다. 세미콜론
  구분 파일은 그 이유를 밝히고 거절합니다.
- 비어 있지 않은 첫 줄이 버전 줄입니다: `#sipi-table,stackup/1` 또는
  `#sipi-table,result/1`. 다른 버전은 거절합니다.
- 그 뒤 첫 칸이 `#`로 시작하는 줄은 주석입니다. 빈 줄과 (스프레드시트가 쓰는)
  끝쪽 빈 칸은 무시합니다.
- 한 줄에 `[name]`만 있으면 구역이 시작됩니다. 다음 줄이 머리글이고, 그 뒤 줄들이
  다음 구역 전까지 자료입니다. 같은 구역은 한 번만 쓸 수 있습니다.
- 머리글 칸은 `name` 또는 `name[unit]`입니다. 수는 소수점 `.`, 천 단위 구분 없음,
  지수 표기(`1.5e-3`) 가능입니다. `nan`, `inf`, 소수점 쉼표는 거절합니다.
- 키/값 구역의 머리글은 `key,value,unit`입니다. 글자 값이나 무차원 수는 unit 칸을
  비워 두거나 `-`를 씁니다.
- 오류 메시지는 CSV 줄 번호, 구역, 열 또는 키를 밝힙니다. `[mesh]` 행을 포함해 행 오류는
  자기 줄 번호와 함께 한 번만 알립니다.

### 단위

| 양 | 단위 | 저장 단위 |
|---|---|---|
| 길이 | `m`, `mm`, `um`, `mil`, `in` | m |
| 주파수 | `Hz`, `kHz`, `MHz`, `GHz` | Hz |
| 전도도 | `S/m`, `MS/m` | S/m |
| 임피던스 | `ohm` | ohm |
| 각도 | `deg` | 도 |
| 무차원 | 빈 칸 또는 `-` | — |

단위는 대소문자를 구분합니다. 변환은 십진 연산입니다. `um` 단위의 `100`은
`100*1e-6`의 곱이 아니라 1e-4 m에 가장 가까운 double로 정확히 반올림됩니다.
`oz`는 두께가 아니라 구리 무게이므로 거절합니다. 제조사의 공칭 두께를 `um`으로
적으십시오. 내보내기는 고른 단위로 다시 읽었을 때 저장된 double과 정확히 같아지는
가장 짧은 십진 문자열을 쓰므로, 어느 단위로 내보낸 표든 바이트 단위로 같은 JSON으로
돌아옵니다.

## `stackup/1` 구역

단면에는 `[layers]`, `[traces]`, `[box]`가 필요하고 `[mesh]`는 선택입니다.
`[line]`, `[frequencies]`, `[conductor]`를 모두 더하면 `sipi.transmission-line/2`가
됩니다. 형상 구역 대신 `[template]`을 쓰면 필수인 `box_rule` 줄에 따라 `sipi.template-section/1` 또는 `/2`가 됩니다.

```csv
#sipi-table,stackup/1
[template]
key,value,unit
template,stripline
box_rule,v2
width,200,um
plane_spacing,0.5,mm
eps_r,3.7
thickness,17.5,um
tan_delta,0.01
```

```csv
#sipi-table,stackup/1
# 2-layer microstrip, values from the laminate datasheet

[layers]
name,thickness[um],eps_r,tan_delta
air,500,1,0
substrate,500,4,0.02

[traces]
name,x[mm],width[um],layer,face,thickness[um],ground
signal,0,400,substrate,top,35,false

[box]
key,value,unit
width,2,mm
bottom,ground
top,open
sides,open
layer_order,top-down

[mesh]
key,value,unit
edge_size,5,um
far_size,0.2,mm
grade,0.1

[line]
key,value,unit
length,1,in
reference,50,ohm

[frequencies]
frequency[GHz]
0.1
2.5
10

[conductor]
key,value,unit
kind,surface
conductivity,58,MS/m
relative_permeability,1
ground_thickness,35,um
roughness,groiss
roughness_rms,0.4,um
```

이 예시는 보이는 그대로 실행됩니다. 표면 도체는 표면 전류 선속 오차가 5 %를 넘는 메시를
거절하므로("refine the mesh"), 여기서 `edge_size` 20 um은 이 검사를 통과하지 못하고 5 um은
통과합니다.

- `[layers]`: 유전층마다 `name`, `thickness`, `eps_r`, `tan_delta` 한 줄.
  `[box] layer_order`는 필수이며 줄 순서가 `top-down`(제조사 표에서 흔한 위→아래)인지
  `bottom-up`(JSON 순서)인지 밝힙니다.
- `[traces]`: `name`, `x`(중심), `width`(아랫면 폭), `thickness`, `ground`
  (`true`/`false`), 선택 `top_width`, 그리고 `y`(아랫면) 또는 `layer`와 `face`(그 층의
  `bottom`·`top`) 중 하나. 구리 두께는 트레이스 `thickness`입니다. `top_width` 열이
  있으면 `sipi.cross-section/2`를 유지합니다.
- `[box]`: `width`, `bottom`/`top`/`sides`(`ground` 또는 `open`), `layer_order`.
- `[mesh]`: `edge_size`, `far_size`, `grade`, `min_angle`(`deg`) 중 필요한 것.
- `[line]`: `length`, `reference`(`ohm`). `[frequencies]`: `frequency` 열 하나.
- `[conductor]`: `kind`가 `perfect`이면 그것만, `surface`이면 `conductivity`,
  `relative_permeability`, `ground_thickness`, `roughness`(`smooth`, `roughness_rms`가
  필요한 `hammerstad`·`groiss`, `rz_10point`가 필요한 `cannonball-huray`). 표면 도체와
  거칠기 모델의 적용 한계는 [거칠기](roughness.md)와 [선로 JSON](line_model.md) 문서를 따릅니다.
- `[template]`: [단면 템플릿](design.md) 이름을 적은 `template` 줄, `box_rule` 줄, 그다음 매개변수마다
  한 줄. 길이 단위는 m로 바꾸고, 빈 칸이나 `-`는 저장된 SI 값 그대로입니다. 빈 값은
  `null`입니다.
  `box_rule`은 형상을 바꾸므로 필수입니다. `v1`은 `sipi.template-section/1`(v1 기본 상자),
  `v2`는 기본 `TemplateSectionDocument`인 `sipi.template-section/2`를 만들며, 템플릿에 있는
  `box_width`, `air_height`, `lower_air_height`를 v2 규칙으로 풀어 저장합니다. /2 문서를
  내보내면 풀린 값과 `box_rule,v2`를 쓰므로 이후 상자 규칙이 바뀌어도 같은 JSON으로
  돌아옵니다.

표로 나타낼 수 없어 내보내기에서 이유와 함께 거절하는 것: 다각형 단면
(`sipi.cross-section/3`), 분산 재료 모델, causal-Huray 목록, 면별·경계별 도체 모델,
/2가 아닌 transmission-line 버전. 이런 문서는 JSON으로 두십시오.

## `result/1` 표

`sipi table results`는 완료된 영수증(`sipi run`의 `sipi.execution-receipt/1` 또는 그 안의
`sipi.execution/1`)을 읽습니다. 값은 SI이고 머리글에 단위가 있으며, 같은 double로 다시
읽히는 가장 짧은 문자열로 씁니다. 실패하거나 미완료인 영수증은 거절합니다.

| 입력 스키마 | 구역 |
|---|---|
| cross-section, template-section/1–/2 | `[matrices]` row, column, C, C0, C_loss, L; `[modes]` mode, z, eps_eff, delay |
| transmission-line/1–/7 | `[rlgc]` frequency, row, column, R, L, G, C; `[propagation]` frequency, mode, z_real, z_imag, eps_eff, delay, alpha, loss, conductor_loss, dielectric_loss |
| impedance-study/1–/4 | `[study]` index, `parameter:<name>`…, impedance, error_type, error; `[summary]` |
| impedance-design/1–/4 | `[design]` quantity, 해의 매개변수 값, target, value, refined 값과 잔차; `[history]` |

모드 줄은 새 해석 없이 기존 `rlgc_propagation` 계약으로 구합니다. 도체 하나면
`single`, 교환 대칭인 쌍이면 `differential`(Zdiff = 2·Zodd)과 `common`(Zcomm =
Zeven/2)입니다. `delay`는 위상 지연 β/ω(s/m), `eps_eff`는 (c·β/ω)²입니다. 손실 분해는
기존의 정확한 전력 분배를 dB/m로 나타낸 것입니다. 단일 단면의 `[modes]` 줄은 영수증의
`z0_ohm`, `eps_eff`, `delay_s_per_m`을 그대로 옮깁니다. 추출 행렬의 대각이 1e-12까지
같지 않은 쌍(비대칭 메시만으로도 생김)은 `[rlgc]`/`[matrices]` 줄을 그대로 두고, 모드 표는
비운 채 이유를 적은 `# omitted:` 주석을 붙입니다. 근사 대칭화는 하지 않습니다. DC 줄은
`[propagation]`에서 뺍니다.

`--section NAME`은 그 표 하나만, 버전 줄 없이 머리글 한 줄과 함께 씁니다. 스프레드시트나
그래프 도구에 바로 넣을 때 씁니다.

## 통합 문서 (.xlsx)

통합 문서는 표의 행을 그대로 담습니다. 첫 시트 `sipi`에 버전 줄과 앞쪽 주석이 있고, 나머지
시트는 구역 하나씩이며 이름이 구역 이름(`layers`, `traces`, `box` …)이고 머리글 행과 자료 행을
가집니다. 읽을 때는 CSV 글자로 되돌려 같은 판독기를 쓰므로 위의 규칙이 모두 적용되고, 오류는
시트와 행을 밝힙니다. 수식 셀과 날짜 셀은 거절합니다(값으로 붙여 넣으십시오). Excel TRUE/FALSE는
`true`/`false`로 읽습니다. 값은 유효숫자 15자리로 정확히 담기고 같은 글자로 다시 읽힐 때만
스프레드시트 숫자로 쓰고, 아니면 글자 셀로 써서 반올림되는 값이 없습니다. 그래서 내보낸 표는
CSV → .xlsx → CSV 뒤에도 같은 CSV 글자입니다.

```python
from sipi import microstrip, CrossSectionDocument
from sipi.stackup_formats import json_to_stackup_xlsx, stackup_xlsx_to_json, xlsx_to_table

doc = CrossSectionDocument(microstrip(width=0.3e-3, substrate_height=0.17e-3, eps_r=4.1,
                                      thickness=35e-6, air_height=1e-3, box_width=4e-3))
book = json_to_stackup_xlsx(doc.dumps(), length_unit='um')   # bytes of a .xlsx file
assert stackup_xlsx_to_json(book) == doc.dumps()
assert xlsx_to_table(book).startswith('#sipi-table,stackup/1')
```

`.xlsx`에는 선택 extra `pip install 'sipi[xlsx]'`(openpyxl 3.1.5, MIT, et-xmlfile 2.0.0 MIT 포함)가
필요합니다. 없으면 `.xlsx` 함수가 설치 방법을 적은 ImportError를 내고, CSV는 영향을 받지 않습니다.
CLI는 파일 확장자(`import`는 입력, 나머지는 출력)나 `--format xlsx`로 `.xlsx`를 고릅니다.
`--bom`과 `--section`은 CSV에만 씁니다. 입력은 `--max-input-bytes`로 제한되고, 풀었을 때 64 MiB를
넘는 통합 문서는 거절합니다.

웹 워크벤치는 **저장 분석 → Tables (CSV)**에서 CSV 명령을 제공합니다. 파일은 CLI가 쓰는 바이트와
같으며(`--bom` 없이), 브라우저 드라이버 `workbench/tests/table-browser.mjs`가 확인합니다. 브라우저 실행
환경에는 openpyxl이 없으므로 그곳에서는 `.xlsx`를 쓸 수 없습니다.

## IPC-2581 적층 초안

`sipi table ipc2581 board.xml --output draft.csv`(또는 `read_ipc2581_stackup`)는 IPC-2581
revision B·C 문서의 적층을 읽어 `stackup/1` 초안을 씁니다. 읽는 범위(요소 로컬 이름, 이름공간
무시): `CadHeader@units`(MILLIMETER, MICRON, INCH), `Spec`의 `Dielectric@type`
DIELECTRIC_CONSTANT·LOSS_TANGENT와 `Conductor@type` CONDUCTIVITY(각각 `Property@value`),
`Layer@name/@layerFunction/@side`,
`Stackup/StackupGroup/StackupLayer@layerOrGroupRef/@thickness/@sequence`와 `SpecRef@id`.
층은 `sequence` 순서(위가 먼저)이며, 수가 아닌 `sequence`는 층 이름과 함께 거부합니다. 두께는
머리말 단위에서 십진 연산으로 바꿉니다.

초안은 유전층을 Dk·Df와 함께 `[layers]`에 적고, 구리층마다 두께와 놓이는 층·면을 주석으로
적습니다. 트레이스(어느 구리가 선로인지, x, 폭, 간격은 적층에 없음), 바깥층 위의 공기, 상자 폭과
경계, 빠진 두께·Dk·Df(빈 칸으로 둠)를 사용자가 넣기 전에는 일부러 가져오기가 되지 않습니다. 쓰지 않은 것은 조용히
버리지 않고 모두 적습니다: 다른 요소(`Step`, `Bom`, `Content` …), 다른 `Spec` 항목(재료, 표면
처리, 임피던스), 유전체도 도체도 아닌 층(솔더 마스크, 실크스크린 …). 초안의 `# not used:`,
`# missing:` 주석과 표준 오류에 나옵니다.

```python
from sipi.stackup_formats import read_ipc2581_stackup

xml = """<IPC-2581 revision="C" xmlns="http://webstds.ipc.org/2581"><Ecad name="demo">
<CadHeader units="MILLIMETER"><Spec name="PP"><Dielectric type="DIELECTRIC_CONSTANT">
<Property value="3.8"/></Dielectric><Dielectric type="LOSS_TANGENT"><Property value="0.018"/>
</Dielectric></Spec></CadHeader><CadData>
<Layer name="TOP" layerFunction="SIGNAL" side="TOP"/>
<Layer name="PP1" layerFunction="DIELPREG" side="INTERNAL"/>
<Layer name="GND" layerFunction="PLANE" side="INTERNAL"/>
<Stackup name="main"><StackupGroup name="all">
<StackupLayer layerOrGroupRef="TOP" thickness="0.035" sequence="1"/>
<StackupLayer layerOrGroupRef="PP1" thickness="0.1" sequence="2"><SpecRef id="PP"/></StackupLayer>
<StackupLayer layerOrGroupRef="GND" thickness="0.0175" sequence="3"/>
</StackupGroup></Stackup></CadData></Ecad></IPC-2581>"""
stackup = read_ipc2581_stackup(xml)
assert [layer['name'] for layer in stackup.layers] == ['TOP', 'PP1', 'GND']
assert 'PP1,100,3.8,0.018' in stackup.to_table(length_unit='um')
```

표준 라이브러리 XML 판독기만 쓰며 DTD나 엔티티 선언이 있는 문서는 거절합니다. 판독기는 위 요소
이름으로 만들고 시험용으로 직접 쓴 작은 합성 문서로 시험했으며, 설계 도구가 내보낸 파일로는 아직
확인하지 않았습니다. 사용 전에 초안을 제조사 적층과 비교하십시오. IPC-2581 표준 본문은 IPC
간행물이며 여기에 옮기지 않았습니다.

## 설계 메모와 제안

아래는 설계일 뿐이며 이번 변경에서 구현하지 않았습니다.

**로컬 UI 연결.** 워크벤치의 **Saved analysis** 화면은 이미 등록된 계약의 JSON을 열고
엔진 호스트(로컬 Python)나 브라우저 Worker로 실행합니다. 제안은 여기에 세 동작을 더하는
것입니다. *표 가져오기*는 고른 CSV 파일을 글자로 읽어 엔진 쪽에서
`stackup_table_to_json`을 부르고, 정규 JSON을 기존 편집기에 넣습니다(검사는 문서 로더만
하며 그 메시지를 CSV 줄 번호와 함께 보여 줌). *표 내보내기*는 현재 입력에
`json_to_stackup_table`을, *결과 표*는 보이는 영수증에 `receipt_to_result_table`을 부르고
`--section`에 해당하는 구역 선택을 둡니다. 내려받기는 다른 내보내기처럼 명시적으로만
합니다. 새 스키마, 프로젝트 필드, 저장 상태는 필요 없습니다. 모듈은 불러올 때 표준
라이브러리만 쓰고(엔진과 NumPy는 필요할 때 불러옴) 브라우저 Worker에 새 패키지가
필요 없습니다. 기본 양식과 차동 쌍 미리보기는 이 제안으로 바뀌지 않습니다.

**통합 문서와 IPC-2581**은 여기서 제안이었으며 이제 위의 두 절에 구현되어 있습니다. 남은 생산
자료 후보는 위→아래 재료 적층을 두께·유전율·손실 탄젠트와 함께 적는 Gerber job 파일(`.gbrjob`,
JSON, Ucamco 무료 공개)입니다.
