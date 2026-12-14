# 다신호 Debye 외부 커패시터 단자 파동 저장

[English](../../../../../packages/sipi/startup_waves_document_v12.md)

명시한 `StartupPortWavesDocument(..., version=12)`는 지원하는 중첩 startup
종류에 `sipi.multiconductor-debye-capacitive-startup/1`을 더합니다. 최상위 키는 정확히
`schema`, `startup`, `z_ref_ohm`입니다. 기본 버전 1과 모든 버전 1–11은
기존 허용 범위와 정규 출력을 유지하며, 이 새 중첩 종류는 승격하지 않고 거부합니다.

```python
import numpy as np
from sipi import MulticonductorDebyeCapacitiveLadderDocument, StartupPortWavesDocument
from sipi.execution import execute_saved, normalize_saved

t = np.linspace(0., 4e-9, 41)
startup = MulticonductorDebyeCapacitiveLadderDocument(
    t, np.minimum(t/1e-9, 1.)[:, None]*[1., -.4, .2], signals=3,
    R=np.diag([20., 0., 26.]), L=np.diag([450., 480., 510.])*1e-9,
    G=np.diag([.002, .0022, 0.]), C_inf=np.diag([210., 220., 230.])*1e-12,
    delta_C=np.array([np.diag([130., 0., 0.]), np.zeros((3,3))])*1e-12,
    relaxation_hz=[8e7, 7e8], length=.1, cells=4,
    source_resistance=[25.]*3, load_resistance=[100.]*3,
    load_capacitance=np.diag([30.,0.,20.])*1e-12)
request = StartupPortWavesDocument(
    startup, z_ref=[35., 45., 55., 65., 75., 85.], version=12)
text = request.dumps()
assert normalize_saved(text) == text
assert request.to_dict()['schema'] == 'sipi.startup-port-waves/12'
assert request.to_dict()['startup'] == startup.to_dict()
```

중첩 입력에 명시한 `signals` 값은 3 또는 4이며, 양의 유한 실수 기준값이 6개 또는
8개 필요합니다. 포트 순서는 near N개 다음 far N개이고, 양쪽 전류는 모두 선로 안으로
들어가는 방향입니다. 스칼라 기준값, 복소 기준값, 포트 수 추측, 재귀 파동 문서,
중복/미지정 키, 유한하지 않은 값은 거부합니다.
[저장된 물리 회로](multiconductor_debye_capacitive_startup_document.md)는 15개 키 계약, 선언한 1–2개 pole, PSD 강도/손실,
양의 저항 종단, F 단위로 명시한 PSD 외부 정전용량, cells 1–64를 그대로
유지합니다. 읽기/정규화는 전파 없이 검증하며 시간 표본, pole 순서, 강도, 부하
정전용량, 기준 저항을 바꾸지 않습니다.

```python
from sipi import startup_port_waves
out = execute_saved(text, max_evaluations=41)
expected = startup_port_waves(startup.analyze(max_evaluations=41),
                             z_ref=[35., 45., 55., 65., 75., 85.]).to_dict()
assert out['status'] == 'complete' and out['error'] is None
assert out['input'] == request.to_dict() and out['result'] == expected
assert out['result']['source_kind'] == 'MulticonductorDebyeCapacitiveLadderResponse'
assert len(out['result']['incident_sqrt_w'][0]) == 6
```

해석은 물리 엔진을 한 번, [파동 변환](multiconductor_debye_capacitive_startup_waves.md)을 한 번 실행합니다. 예산은 cell/신호
수와 관계없이 실제 시간 행 수 2–10000을 셉니다. 무손실 중첩 입력은 원래의 지연 항
예산을 유지합니다. 너무 작은 예산은 전파 전에 실패합니다. 기존의 출력 형식, 시간,
V/I, 기준값, 포트 이름, source-kind, 파동 배열 형상 검사는 바뀌지 않습니다.
원래의 물리 복원 실패와 파동 복원 실패는 clipping이나 재시도 없이 그대로
전달됩니다. 전체 단자 전력은 순간/분극 에너지 변화율과 직렬, 병렬, 완화 손실을
유지합니다.
far 전력은 저항 손실의 음수에서 외부 커패시터 전력을 뺀 값입니다. 이것은 선로
저장 수지이며, 외부 저장을 total_energy_rate로 두 번 세지 않습니다. 커패시터
전력은 방전 중에 음수일 수 있지만 그 저장 에너지는 음수가 되지 않습니다.

검증은 21개 소스 변형을 ramp 구동과 pulse 구동으로 직접 실행, 저장 실행,
공통 실행을 통해 재생하며, 해당하는 모든 이전 버전은 결과를 유지합니다. 수정 전
정규 입력/전체 파동 해시 254개를 소스 실행과 설치본 실행에서 정확히
비교합니다. pole이 하나·없음·순서가 바뀐 경우, 엔진/변환 단일 호출, 엄격한 중첩
입력, 예산, 출력 identity 손상을 다룹니다. 이 기능을 추가한 시점의 검증은 84개 스키마와 37개 단면 템플릿을 다루며, 전체 스키마 픽스처는 실제 버전 12 문서를 포함하고 정확한 집합 일치를 유지합니다.
수치 엔진/파동 식과 기존 수치 시험은 바뀌지 않았습니다. 이 저장 어댑터는 물리
모델, 정확도 인증, TDR/FFT, 응용 프로그램 또는 플랫폼 연동을 추가하지 않습니다.
[모든 저장 파동 버전](startup_waves_document.md)을 참고하세요.

추가 재생 검사는 rank-one R/G, 0에 가까운 강도 0/1e-13/1e-20, null 성분만 있는
구동을 보존합니다. 정규 null 보조 전압은 분극 전하나 완화 손실 없이 0이 아닐
수 있으며, 단자 전력도 이 구분을 유지합니다.

외부 정전용량이 0, rank-one, 0에 가까운 재생 사례는 모든 SI 원소, 단자 전력,
선로 저장과 전체 저장의 구분을 유지합니다. 없거나 잘못된 외부 행렬은 전파 전에
실패하며, rank 복구나 숨은 승격은 없습니다.
