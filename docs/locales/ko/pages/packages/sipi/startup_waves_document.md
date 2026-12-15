# 포트 파형 기준을 포함한 시작 응답 입력 저장

[English](../../../../../packages/sipi/startup_waves_document.md)

`StartupPortWavesDocument`는 기본 **sipi.startup-port-waves/1**으로 완전한 시작 응답 문서와
[파형 진단](startup_waves.md)의 명시적 실수 기준 임피던스를 함께 저장합니다. 생성자는
지원 문서 객체·`z_ref`와 선택적인 정수 버전 1–16을 받습니다. 기본값은 1이며,
중첩한 시작 응답 모델을 지원하는 버전을 명시해서 고르세요. 버전 1–9는 아래에서,
그 뒤에 추가된 다신호 모델은 버전 [10](startup_waves_document_v10.md),
[11](startup_waves_document_v11.md), [12](startup_waves_document_v12.md),
[13](startup_waves_document_v13.md), [14](startup_waves_document_v14.md),
[15](startup_waves_document_v15.md), [16](startup_waves_document_v16.md)에서 설명합니다.
이미 계산한 응답이 아닌 정규화된 입력을 복사합니다.

```python
import numpy as np
from sipi import LosslessStartupDocument, StartupPortWavesDocument
from sipi.execution import normalize_saved, execute_saved

startup = LosslessStartupDocument(np.linspace(0., 8e-9, 801),
    source_times=[0., 1e-9], source_voltages=[0., 1.], z0_ohm=50., delay_s=1e-9,
    source_resistance=50., load_resistance=None, max_terms=100)
document = StartupPortWavesDocument(startup, z_ref=[35., 75.])
text = document.dumps()
assert normalize_saved(text) == text
# Matched source requires one forward delay term, despite 801 output rows.
out = execute_saved(text, max_evaluations=2)
assert out['status'] == 'complete' and out['input']['startup'] == startup.to_dict()
assert out['input']['startup']['max_terms'] == 100
assert len(out['result']['time_s']) == 801
waves = document.analyze(max_evaluations=2)
assert waves.power_balance_relative_error <= 1e-10
np.testing.assert_array_equal(waves.z_ref, [35., 75.])
```

## 필수 root 키 3개

root 키는 정확히 `schema`, `startup`, `z_ref_ohm`입니다. version1의 중첩 `startup`은
`sipi.lossless-startup/1`, `sipi.rlgc-startup/1`, 또는 `sipi.coupled-rlgc-startup/1`,
`/2`, `/3`, `/4` 중 하나의 완전한 원래 payload입니다. 기존 validator와 버전을 유지합니다.
다른 스키마·미지원 버전·파형 문서의 재귀 중첩은 거부합니다. 자동 승격이나 물리 입력
추정은 없습니다.

`z_ref_ohm`는 scalar 문서에는 유한 양의 실수 2개, coupled 문서에는 4개를 요구합니다.
스칼라·복소수/bool/비유한·0/음수·잘못된 길이/형상·누락/추가 키·모든 JSON 깊이의
중복 키를 거부합니다. 파싱은 상태 전파나 파형 변환 없이 전체 중첩 문서와 기준을
검증합니다. 정규화된 중첩 배열과 기준은 복사합니다.

## 원래 예산 의미 유지

호출자 정수 `max_evaluations`(2..10000, 기본128)는 원래 문서로 그대로 전달합니다.
무손실 시작 응답은 실제 필요한 forward 지연 항을 세며 저장 `max_terms` 상한과
출력 행 수는 별개입니다. 유한 RLGC 시작 응답은 실제 시간 행을 세며 명시적 셀 수·
도체·파형 배열 수와 별개입니다. 정합 무손실 소스의1001행은 예산2에 들어가고,
RLGC3행·128셀은 예산3에 들어가지만 예산2에는 실패합니다. 상한을 줄이거나 포트 수를
곱하지 않습니다. 실행 시간이나 수렴을 인증하는 제어는 아닙니다.

원래 문서가 물리 응답 동일성을 검사한 뒤 파형을 변환합니다. wrapper는 파형 응답 타입·
정확한 시간/V/I/기준/포트 이름/원응답 종류와 입사/반사/전력 형상을 확인합니다.
Python은 복사된 읽기 전용 `StartupPortWaves`를 반환합니다. 공통 실행은 전체 중첩
입력과 유한 파형 출력을 보존하며 기존 byte/진단 제약을 유지합니다. 원래 전파·척도·
파형 상쇄 실패는 예외로 남고 부분 성공이나 자동 clipping은 없습니다.

지원 중첩6버전×ramp/pulse의12개 직접/복원/공통 실행을 정확히 재현합니다. 기존 정규화
보존·무전파 파싱·중첩 복사/키·기준 검증·두 종류의 원래 예산·잘못된 출력 동일성·수치
실패 전파를 검사합니다. 독립 지연 반사/phasor/전력 기준은 파형 API와 같습니다.
물리 솔버·모드 추출·일반 TDR 역산·브라우저/Windows 연결을 추가하는 저장 계약은 아닙니다.

[포트 파형](startup_waves.md) · [무손실 저장](startup_document.md) ·
[RL 부하 저장](coupled_reactive_startup_document.md) · [공통 실행](execution.md)

## 전류원을 위한 명시적 version2

`version=2`는 **sipi.startup-port-waves/2**를 선택합니다. 닫힌 레지스트리는 원래 6종과
[sipi.norton-rlgc-startup/1](norton_startup_document.md)을 허용합니다. root 키는 여전히
3개입니다. 기본/명시 version1은 Norton을 계속 거부합니다. 입력에 따른 자동 승격은
없으며 bool·float·문자열·미지원 생성자 버전을 거부합니다. 로딩/정규화는 root와 모든
중첩 물리 버전을 유지합니다. 이전 전압 문서를 담은 version2도 그대로 version2입니다.

```python
import numpy as np
from sipi import NortonReactiveRLGCLadderDocument
from sipi.execution import normalize_saved, execute_saved

t = np.linspace(0., 12e-9, 121)
drive = np.column_stack((.02*np.minimum(t/2e-9, 1.), -.01*np.minimum(t/3e-9, 1.)))
document = NortonReactiveRLGCLadderDocument(t, drive,
    R=[[25., 2.], [2., 17.]], L=np.array([[510., 70.], [70., 430.]])*1e-9,
    G=[[.003, -.0002], [-.0002, .0015]],
    C=np.array([[230., -30.], [-30., 190.]])*1e-12,
    length=.1, cells=32, source_shunt_resistance=[None, 37.], load_resistance=[91., None],
    load_capacitance=np.array([[20., -4.], [-4., 30.]])*1e-12,
    load_branch_resistance=[[13., 1.], [1., 9.]],
    load_branch_inductance=np.array([[12., 2.], [2., 8.]])*1e-9)
text = document.dumps()
assert normalize_saved(text) == text and document.samples == 121
out = execute_saved(text, max_evaluations=121)
assert out['input']['schema'] == 'sipi.norton-rlgc-startup/1'
assert out['status'] == 'complete' and not out['result']['states_included']
response = document.analyze(max_evaluations=121)
assert np.array_equal(response.total_energy,
    response.energy + response.load_capacitor_energy + response.load_branch_energy)
assert response.total_power_balance_relative_error <= 1e-10

from sipi import StartupPortWavesDocument
wrapped = StartupPortWavesDocument(document, z_ref=[35., 45., 55., 65.], version=2)
assert normalize_saved(wrapped.dumps()) == wrapped.dumps()
result = execute_saved(wrapped.dumps(), max_evaluations=121)
assert result['input']['schema'] == 'sipi.startup-port-waves/2'
assert result['input']['startup']['schema'] == 'sipi.norton-rlgc-startup/1'
assert result['result']['source_kind'] == 'NortonReactiveRLGCLadderResponse'
np.testing.assert_allclose(np.array(result['result']['port_power_w'])[:, :2].sum(axis=1),
    response.source_power - response.source_shunt_resistor_loss, rtol=1e-10, atol=1e-12)
```

Norton은 명시적 기준 4개와 실제 시간 행 예산을 사용합니다. 출력은 주입 전류 대신
단자 전류를 사용하며 Norton 응답 클래스명을 보존합니다. 근단 파동 전력은 공급 전력에서
소스 병렬 손실을 뺀 값입니다. 물리 전파·에너지와 파동 공식은 바뀌지 않으며 유한 파동
출력에 물리 응답 내부 상태를 추가로 포함하지 않습니다.

7종 중첩 스키마의 ramp/pulse 14개 재실행과 원래 6종의 v1/v2 파동 출력 동일성을
검사합니다. Norton 혼합 경계6종, 엄격한 버전/단위/재귀 거부, 무전파 파싱, 입력 복사,
원래 지연 항/시간 행 예산, 출력 동일성과 실행 실패를 검사합니다. 원version1 시험은
그대로 유지합니다. 물리 범위·소스 수렴·실측 검증·앱 통합의 확대를 뜻하지 않습니다.

## 단위가 명시된 혼합 소스를 위한 version3

`version=3`는 **sipi.startup-port-waves/3**를 선택하고 version2의7종에
[sipi.mixed-rlgc-startup/1](mixed_startup_document.md)을 추가합니다. version1은6종,
version2는7종 그대로입니다. 생성자 기본값은version1이므로 혼합 입력에는 명시적인
version3가 필요합니다. 로딩은 root버전과 중첩 물리/소스 단위 키를 보존하며 자동 승격·
종류 변환을 하지 않습니다. root3키·기준·재귀 금지·원래 물리 예산도 그대로입니다.

```python
import numpy as np
from sipi import MixedSourceRLGCLadderDocument

time = np.linspace(0., 12e-9, 121)
sources = [dict(kind='voltage', voltage_v=np.minimum(time/2e-9, 1.),
                series_resistance_ohm=0.),
           dict(kind='current', current_a=-.008*np.minimum(time/3e-9, 1.),
                shunt_resistance_ohm=None)]
document = MixedSourceRLGCLadderDocument(time, sources,
    R=[[25., 2.], [2., 17.]], L=np.array([[510., 70.], [70., 430.]])*1e-9,
    G=[[.003, -.0002], [-.0002, .0015]], C=np.array([[230., -30.], [-30., 190.]])*1e-12,
    length=.1, cells=16, load_resistance=[91., None],
    load_capacitance=np.array([[20., -4.], [-4., 30.]])*1e-12,
    load_branch_resistance=[[13., 1.], [1., 9.]],
    load_branch_inductance=np.array([[12., 2.], [2., 8.]])*1e-9)
from sipi.execution import normalize_saved, execute_saved
text = document.dumps()
assert normalize_saved(text) == text and document.samples == 121
out = execute_saved(text, max_evaluations=121)
assert out['status'] == 'complete'
assert out['input']['schema'] == 'sipi.mixed-rlgc-startup/1'
assert out['result']['source_units'] == ['V', 'A']
response = document.analyze(max_evaluations=121)
assert response.source_kinds == ('voltage', 'current')
assert response.source_units == ('V', 'A')
np.testing.assert_array_equal(response.voltage[:, 0], sources[0]['voltage_v'])
np.testing.assert_array_equal(response.current[:, 1], sources[1]['current_a'])
assert response.total_power_balance_relative_error <= 1e-10
assert not response.to_dict()['states_included']
assert np.all(response.source_series_resistor_loss == 0.)
assert np.all(response.source_shunt_resistor_loss == 0.)

from sipi import StartupPortWavesDocument
wrapped = StartupPortWavesDocument(document, z_ref=[35., 45., 55., 65.], version=3)
assert normalize_saved(wrapped.dumps()) == wrapped.dumps()
result = execute_saved(wrapped.dumps(), max_evaluations=121)
assert result['input']['schema'] == 'sipi.startup-port-waves/3'
assert result['input']['startup']['schema'] == 'sipi.mixed-rlgc-startup/1'
assert result['result']['source_kind'] == 'MixedSourceRLGCLadderResponse'
np.testing.assert_allclose(np.array(result['result']['port_power_w'])[:, :2].sum(axis=1),
    response.source_power - response.source_series_resistor_loss
    - response.source_shunt_resistor_loss, rtol=1e-10, atol=1e-12)
```

혼합 결과는4개 단자V/I 열과 혼합 응답 클래스명을 보존합니다. 근단 파동 전력은 공급
전력에서 소스 직렬/병렬 손실 모두를 뺀 값입니다. V/A 단위가 다른 입력값을 단자
전류로 사용하지 않습니다.

version3의8종 스키마×ramp/pulse16개를 재실행합니다. 원6종은v1/v2/v3 결과가 같고
Norton은v2/v3가 같습니다. 혼합6경계와 동종 소스2한계도 정확한 파동을 유지합니다.
기본/v1/v2의 혼합 거부·엄격 버전·중첩 단위·재귀·복사·예산·출력 동일성과 전파/상쇄
실패를 검사합니다. 이전 미지원 생성자version3 시험은 미지원999로 바꾸며 새version3의
양성 동작을 별도로 검사합니다. 저장 진단 계약의 확장이며 물리 전파 모델이나
브라우저/Windows 통합의 추가를 뜻하지 않습니다.

## 명시적 버전 4: 단일 신호 Debye 입력

`version=4`는 **sipi.startup-port-waves/4**를 선택하고 버전 3의 8종에
**sipi.debye-rlgc-startup/1**을 추가합니다. Debye 입력은 명시적 실수 포트
기준 2개를 사용합니다. 극점 순서, 0을 포함한 강도, 완화 주파수, C_inf와
전체 시간 배열은 원래 중첩 문서에 보존합니다. 버전 1/2/3은 기존 목록을
유지하고 Debye를 거부하며 생성자 기본값도 버전 1입니다.
모든 버전에서 파동 문서의 재귀 중첩을 거부합니다.

```python
from sipi import DebyeRLGCLadderDocument, StartupPortWavesDocument
from sipi.execution import execute_saved

startup = DebyeRLGCLadderDocument([0., 1e-9, 2e-9], [0., 1., 1.],
    R=20., L=500e-9, G=.002, C_inf=200e-12,
    delta_C=[150e-12, 50e-12], relaxation_hz=[1e9, 1e8],
    length=.1, cells=8, source_resistance=25., load_resistance=100.)
document = StartupPortWavesDocument(startup, z_ref=[35., 75.], version=4)
out = execute_saved(document.dumps(), max_evaluations=3)
assert out['input']['startup'] == startup.to_dict()
assert out['result']['source_kind'] == 'DebyeRLGCLadderResponse'
assert out['result'] == document.analyze(max_evaluations=3).to_dict()
```

9종의 ramp/pulse 총 18개 재실행과 해당하는 모든 구버전의 결과 일치를
검증합니다. Debye 6종 경계·1–4극점, 실제 시간 행 예산, 중첩 단위 검증,
결과 오염 검사와 물리 예외 전달도 확인합니다. 시간을 자동 연장하거나
기하 추출·주파수 의존 모드·TDR 해석을 수행하지 않습니다.
물리 제한은 [Debye 저장 계약](debye_startup_document.md)을 따릅니다.

## 명시적 버전 5: 두 신호 Debye 입력

`version=5`는 **sipi.startup-port-waves/5**를 선택하고 버전4의 9종에
**sipi.coupled-debye-rlgc-startup/1**을 추가합니다. 이 종류는 near_0,
near_1, far_0, far_1 순서로 네 개의 유한한 양의 실수 기준 임피던스가
필요합니다. 대칭 행렬, 1–2개의 선언된 극점, 강도0, 원래 극점 순서,
유한한 양의 종단 저항과 PWL 시간 표본을 보존합니다. 물리 셀·극점 제한과
실제 시간 행 예산의 의미도 같습니다. root는 schema, startup, z_ref_ohm
세 키만 가집니다. 소스 합성·재표본화·중첩 버전 자동 승격은 없습니다.
기본 버전1과 기존 버전1..4의 등록 목록은 그대로이며 결합 Debye를 거부합니다.

```python
from sipi import CoupledDebyeRLGCLadderDocument, StartupPortWavesDocument
from sipi.execution import execute_saved
import numpy as np

startup = CoupledDebyeRLGCLadderDocument([0., 1e-9, 2e-9],
    [[0., 0.], [1., -.4], [1., -.4]], R=[[20., 3.], [3., 20.]],
    L=np.array([[500., 100.], [100., 500.]])*1e-9,
    G=[[.002, -.0003], [-.0003, .002]], C_inf=np.array([[220., -40.], [-40., 220.]])*1e-12,
    delta_C=np.array([[[150., -25.], [-25., 150.]]])*1e-12,
    relaxation_hz=[1e9], length=.1, cells=16,
    source_resistance=[25., 25.], load_resistance=[100., 100.])
document = StartupPortWavesDocument(startup, z_ref=[35., 45., 55., 65.], version=5)
out = execute_saved(document.dumps(), max_evaluations=3)
assert out['result']['source_kind'] == 'CoupledDebyeRLGCLadderResponse'
assert out['input']['startup'] == startup.to_dict()
assert len(out['result']['incident_sqrt_w'][0]) == 4
```

10종×ramp/pulse 20개와 각각 지원되는 이전 버전의 재실행 결과를 비교합니다.
대각·교환대칭·비가환 행렬, 단일/강도0/중복/순서변경 극점, 엄격한 중첩
단위·재귀, 입력 복사, 시간·셀 예산 분리, 결과 동일성과 원래 물리·파동
실패를 검사합니다. 기존 v4 시험의 미지원 버전5 상수만999로 바꾸며 양의
v5 경로를 별도로 검증합니다. 웹·Windows 연결이나 실측 정확도 검증은
아닙니다. 물리 제한은 [결합 Debye 저장](coupled_debye_startup_document.md),
기준 임피던스 의미는 [단자 파동](startup_waves.md)을 따릅니다.

## 명시적 버전 6: PSD 강도 Debye 입력

`version=6`은 **sipi.startup-port-waves/6**을 선택하고 버전5의 10종에
**sipi.psd-coupled-debye-rlgc-startup/1**을 추가합니다. near_0,near_1,far_0,
far_1 순서의 네 양의 실수 기준 임피던스를 지정합니다. 특이·거의 특이한
PSD 강도, 극점 순서·강도0·중복, 유한 종단 저항과 원래 PWL 시간을
그대로 보존합니다. 고유값 보정·rank 클리핑·재표본화·중첩 버전 자동 승격은
없습니다. root는 schema,startup,z_ref_ohm 세 키만 가지며 셀·극점 제한과
실제 시간 행 예산을 구분합니다. 기본 버전1 및 기존 버전1..5의 등록
목록은 유지하고 PSD 저장 입력을 거부합니다.

```python
from sipi import PSDCoupledDebyeRLGCLadderDocument, StartupPortWavesDocument
from sipi.execution import execute_saved
import numpy as np

startup = PSDCoupledDebyeRLGCLadderDocument([0., 1e-9, 2e-9],
    [[0., 0.], [1., -.4], [1., -.4]], R=[[20., 3.], [3., 20.]],
    L=np.array([[500., 100.], [100., 500.]])*1e-9,
    G=[[.002, -.0003], [-.0003, .002]], C_inf=np.array([[220., -40.], [-40., 220.]])*1e-12,
    delta_C=np.array([[[150., -150.], [-150., 150.]]])*1e-12,
    relaxation_hz=[1e9], length=.1, cells=16,
    source_resistance=[25., 25.], load_resistance=[100., 100.])
document = StartupPortWavesDocument(startup, z_ref=[35., 45., 55., 65.], version=6)
out = execute_saved(document.dumps(), max_evaluations=3)
assert out['result']['source_kind'] == 'PSDCoupledDebyeRLGCLadderResponse'
assert out['input']['startup'] == startup.to_dict()
assert len(out['result']['incident_sqrt_w'][0]) == 4
```

11종×ramp/pulse 22개와 지원되는 이전 버전의 출력을 비교합니다. 대각
rank-one·교환대칭·비가환 행렬, 단일/강도0/중복/순서변경 극점과 거의
특이한 행렬·null 방향 입력을 보존합니다. 엄격한 단위·재귀·복사·예산·
결과 동일성 및 원래 물리·파동 실패를 검사합니다. 기존 v5의 미지원6
상수만999로 바꾸고 양의 v6 경로를 별도로 검사합니다. 앱·플랫폼이나
실측 정확도 수락은 아닙니다. 물리 조건은 [PSD 저장](psd_debye_startup_document.md),
기준 임피던스·null 상태 의미는 [단자 파동](startup_waves.md)을 따릅니다.

## 명시적 버전 7: 외부 정전용량 Debye 입력

`version=7`은 **sipi.startup-port-waves/7**을 선택하고 버전6의 11종에
**sipi.debye-capacitive-startup/1**을 추가합니다. near_0,near_1,far_0,
far_1 순서의 네 양의 실수 기준 임피던스를 지정합니다. 특이·거의 특이한
PSD 강도, 극점 순서·강도0·중복, 유한 종단 저항과 원래 PWL 시간을
그대로 보존합니다. 고유값 보정·rank 클리핑·재표본화·중첩 버전 자동 승격은
없습니다. root는 schema,startup,z_ref_ohm 세 키만 가지며 셀·극점 제한과
실제 시간 행 예산을 구분합니다. 기본 버전1 및 기존 버전1..6의 등록
목록은 유지하고 외부 정전용량 Debye 입력을 거부합니다.

```python
from sipi import DebyeCapacitiveLadderDocument, StartupPortWavesDocument
from sipi.execution import execute_saved
import numpy as np

startup = DebyeCapacitiveLadderDocument([0., 1e-9, 2e-9],
    [[0., 0.], [1., -.4], [1., -.4]], R=[[20., 3.], [3., 20.]],
    L=np.array([[500., 100.], [100., 500.]])*1e-9,
    G=[[.002, -.0003], [-.0003, .002]], C_inf=np.array([[220., -40.], [-40., 220.]])*1e-12,
    delta_C=np.array([[[150., -150.], [-150., 150.]]])*1e-12,
    relaxation_hz=[1e9], length=.1, cells=16,
    source_resistance=[25., 25.], load_resistance=[100., 100.],
    load_capacitance=np.array([[30., -5.], [-5., 30.]])*1e-12)
document = StartupPortWavesDocument(startup, z_ref=[35., 45., 55., 65.], version=7)
out = execute_saved(document.dumps(), max_evaluations=3)
assert out['result']['source_kind'] == 'DebyeCapacitiveLadderResponse'
assert out['input']['startup'] == startup.to_dict()
assert len(out['result']['incident_sqrt_w'][0]) == 4
```

12종×ramp/pulse 24개와 지원되는 이전 버전의 출력을 비교합니다. 대각
rank-one·교환대칭·비가환 행렬, 단일/강도0/중복/순서변경 극점과 거의
특이한 행렬·null 방향 입력을 보존합니다. 엄격한 단위·재귀·복사·예산·
결과 동일성 및 원래 물리·파동 실패를 검사합니다. 기존 v6의 미지원7
상수만999로 바꾸고 양의 v7 경로를 별도로 검사합니다. 앱·플랫폼이나
실측 정확도 수락은 아닙니다. 물리 조건은 [외부 정전용량 저장](debye_capacitive_startup_document.md),
기준 임피던스·null 상태 의미는 [단자 파동](startup_waves.md)을 따릅니다.

외부 `load_capacitance_f`는 F이며 내부 재료 강도의 F/m와 구분합니다.
0/rank-one/full 행렬과 pulse 재실행은 커패시터 전류와 충·방전 전력을
보존합니다. 단자 전력 합은 내부 선로 에너지 변화율과 손실의 합이고,
전체 회로 에너지는 외부 커패시터도 포함합니다. 누락된 부하 C를 추측하거나
기본값으로 채우지 않습니다.

## 명시적 버전 8: 외부 직렬 RL Debye 입력

`version=8`은 **sipi.startup-port-waves/8**을 선택하고 버전7의 12종에
**sipi.debye-reactive-startup/1**을 추가합니다. near_0,near_1,far_0,
far_1 순서의 네 양의 실수 기준 임피던스를 지정합니다. 특이·거의 특이한
PSD 강도, 극점 순서·강도0·중복, 유한 종단 저항과 원래 PWL 시간을
그대로 보존합니다. 고유값 보정·rank 클리핑·재표본화·중첩 버전 자동 승격은
없습니다. root는 schema,startup,z_ref_ohm 세 키만 가지며 셀·극점 제한과
실제 시간 행 예산을 구분합니다. 기본 버전1 및 기존 버전1..7의 등록
목록은 유지하고 외부 직렬 RL Debye 입력을 거부합니다.

```python
from sipi import DebyeReactiveLadderDocument, StartupPortWavesDocument
from sipi.execution import execute_saved
import numpy as np

startup = DebyeReactiveLadderDocument([0., 1e-9, 2e-9],
    [[0., 0.], [1., -.4], [1., -.4]], R=[[20., 3.], [3., 20.]],
    L=np.array([[500., 100.], [100., 500.]])*1e-9,
    G=[[.002, -.0003], [-.0003, .002]], C_inf=np.array([[220., -40.], [-40., 220.]])*1e-12,
    delta_C=np.array([[[150., -150.], [-150., 150.]]])*1e-12,
    relaxation_hz=[1e9], length=.1, cells=16,
    source_resistance=[25., 25.], load_resistance=[100., 100.],
    load_capacitance=np.array([[30., -5.], [-5., 30.]])*1e-12,
    load_branch_resistance=[[150., 20.], [20., 150.]],
    load_branch_inductance=np.array([[200., 30.], [30., 200.]])*1e-9)
document = StartupPortWavesDocument(startup, z_ref=[35., 45., 55., 65.], version=8)
out = execute_saved(document.dumps(), max_evaluations=3)
assert out['result']['source_kind'] == 'DebyeReactiveLadderResponse'
assert out['input']['startup'] == startup.to_dict()
assert len(out['result']['incident_sqrt_w'][0]) == 4
```

13종×ramp/pulse 26개와 지원되는 이전 버전의 출력을 비교합니다. 대각
rank-one·교환대칭·비가환 행렬, 단일/강도0/중복/순서변경 극점과 거의
특이한 행렬·null 방향 입력을 보존합니다. 엄격한 단위·재귀·복사·예산·
결과 동일성 및 원래 물리·파동 실패를 검사합니다. 기존 버전별 시험은 변경하지 않고 양의 v8 경로를 별도로 검사합니다. 앱·플랫폼이나
실측 정확도 수락은 아닙니다. 물리 조건은 [외부 직렬 RL 저장](debye_reactive_startup_document.md),
기준 임피던스·null 상태 의미는 [단자 파동](startup_waves.md)을 따릅니다.

외부 `load_capacitance_f`는 F이며 내부 재료 강도의 F/m와 구분합니다.
0/rank-one/full 행렬과 pulse 재실행은 커패시터 전류와 충·방전 전력을
보존합니다. 단자 전력 합은 내부 선로 에너지 변화율과 손실의 합이고,
전체 회로 에너지는 외부 커패시터도 포함합니다. 누락된 부하 C를 추측하거나
기본값으로 채우지 않습니다.

외부 가지 저항·인덕턴스는 필수 Ω·H 행렬이며 내부 선로 행렬은 단위 길이당
입력을 유지합니다. PSD 가지 저항, 엄격한 SPD 인덕턴스와 초기 가지
전류0을 보존합니다. far 단자 전력에는 병렬 저항 손실·커패시터 전력·
가지 에너지 변화율·가지 저항 손실이 포함됩니다. 0/rank-one/full 가지
저항과 pulse 재실행이 직접 결과를 보존하며 가지 기본값·구조 추론은 없습니다.


## 3·4신호 시작 응답의 명시적 버전9

`version=9`를 명시하면 `sipi.startup-port-waves/9`를 선택하고
`sipi.multiconductor-rlgc-startup/1`만 추가하여 중첩 종류가14개가 됩니다.
새 종류는 검증된 명시 정수 `signals=3/4`에 따라6/8개의 유한 양수 실수
기준 저항을 요구합니다. 기존 종류는2/4개를 유지합니다. 기본 버전1과
기존v1..8 등록은 그대로이며 새 종류를 계속 거부합니다. 중첩 버전을
자동 승격하지 않습니다.

루트 키는 `schema`, `startup`, `z_ref_ohm` 세 개 그대로입니다.
중첩 다신호 문서의 엄격12키·SI단위·행렬·양수 종단 저항·신호 순서·셀 수·
시간 행을 보존합니다. 검증 과정에서는 상태를 전파하지 않으며 파동 문서
재귀·잘못된 기준 저항 개수·신호 수 추론·스칼라 확장을 거부합니다.

```python
import numpy as np
from sipi import MulticonductorRLGCLadderDocument, StartupPortWavesDocument
from sipi.execution import normalize_saved, execute_saved

startup = MulticonductorRLGCLadderDocument(
    [0., 1e-9, 2e-9], [[0., 0., 0., 0.], [1., -.4, .2, -.1], [1., -.4, .2, -.1]],
    signals=4, R=np.diag([20., 23., 26., 29.]),
    L=np.diag([450., 470., 490., 510.])*1e-9,
    G=np.diag([.002, .0022, .0024, .0026]),
    C=np.diag([210., 220., 230., 240.])*1e-12,
    length=.1, cells=16, source_resistance=[25.]*4, load_resistance=[100.]*4)
document = StartupPortWavesDocument(startup,
    z_ref=[35., 40., 45., 50., 65., 70., 75., 80.], version=9)
assert normalize_saved(document.dumps()) == document.dumps()
out = execute_saved(document.dumps(), max_evaluations=3)
assert out['input']['schema'] == 'sipi.startup-port-waves/9'
assert out['input']['startup'] == startup.to_dict()
assert out['result']['source_kind'] == 'MulticonductorRLGCLadderResponse'
assert len(out['result']['incident_sqrt_w'][0]) == 8
```

기존13종과 새 신호 수3/4의 두 경우를 합쳐15개 입력 변형, 램프/펄스30개
정확 재현을 검사하고 지원되는 모든 구버전 결과와 대조합니다.
결합/대각/무손실 시험은 near/소스 저항, far/부하 저항과 전체 선로의
전력 구분을 보존합니다. 실제 시간 행 예산은 셀/신호 수와 독립이며
무손실 입력의 지연 항 예산 의미도 유지합니다. 복사·엄격 단위/행렬/신호 수,
중복/비유한 값·재귀·결과 동일성 훼손과 물리/파동 원래 실패를 검사합니다.
구버전 시험과 물리·파동 수치 구현은 변경하지 않습니다.

[다신호 입력 저장](multiconductor_startup_document.md)은 물리 유효범위를,
[단자 파동](startup_waves.md)은 기준 저항의 의미를 정의합니다. 저장 계약은
앱·플랫폼 통합, 실측 정확도나 일반 과도 전자기장 솔버 완료를 뜻하지 않습니다.


[명시 저장 파동 버전10](startup_waves_document_v10.md)은 버전1–9를 유지하며3·4신호 Debye 입력을 추가합니다.


[명시 저장 파동 버전11](startup_waves_document_v11.md)은 버전1–10을 유지하며3·4신호 PSD Debye 입력을 추가합니다.


[명시 저장 파동 버전12](startup_waves_document_v12.md)은 버전1–11을 유지하며 다신호 Debye 외부 커패시터 입력을 추가합니다.


[명시 저장 파동 버전13](startup_waves_document_v13.md)은 v1–12를 유지하며 다신호 Debye 직렬 RL 입력을 추가합니다.


[명시 저장 파동 버전14](startup_waves_document_v14.md)는 v1–13을 유지하며 다신호 Debye 전류원 입력을 추가합니다.


[명시 저장 파동 버전15](startup_waves_document_v15.md)는 v1–14를 유지하며 다신호 Debye 혼합 입력을 추가합니다. 이 추가로90스키마·37템플릿입니다.


[명시 저장 파동 버전16](startup_waves_document_v16.md)은 v1–15를 유지하며 다신호 혼합 종단 입력을 추가합니다. 이 추가로92스키마·37템플릿입니다.
