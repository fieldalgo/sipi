# 양면 접지 저장 실행

[English](../../../../../packages/sipi/two_ground_execution.md)

공통 실행 레지스트리는 `sipi.two-ground-panel-transmission-line/1`을 기존 정규화,
실행 요청, 결과 기록, 프로젝트와 CLI API에 포함한다.
[저장 선로 계약](two_ground_panel_line.md)과
[표면 전류 제한](two_ground_conductor.md)은 바뀌지 않는다. 검증된 공유 기능은
`dependencies.json`의 정확한 리비전이 제공한다. 기존 추출 기본값은 바뀌지 않으며,
기능을 쓸 수 없으면 명시적으로 실패한다. 설치된 산출물 검사로 실제로 쓰인 구현을 식별한다.

```python
from sipi import CrossSection, CrossSectionDocument, Layer, Trace
from sipi.two_ground_panel_line import TwoGroundPanelTransmissionLineDocument
from sipi.execution_request import SavedExecutionRequest

metal = dict(conductivity=58e6, relative_permeability=1., roughness={"kind":"smooth"})
section = CrossSection([Layer("uniform", .002, 4.)],
    [Trace("signal", 0., .0007, .0006, .00005)], .008, top="ground")
doc = TwoGroundPanelTransmissionLineDocument(CrossSectionDocument(section),
    [2e9, 5e9], materials={}, conductors={"signal": metal},
    reference=dict(kind="surfaces", bottom=metal, top=metal, sides=None, conductors={}),
    ground_thickness=35e-6, length=.02, panels_per_edge=64)
request = SavedExecutionRequest(doc.dumps(), max_evaluations=2,
                                diagnostics=["characteristic"])
assert request.input_json == doc.dumps()
# request.run() calculates using the explicitly installed shared capability.
```

준비와 정규화에는 여전히 전계 계산이 없다. 전류나 체적 풀이 전에 주파수 개수가
max_evaluations를 넘으면 안 된다. 예산은 내부 행렬 연산이 아니라 완전한 주파수 평가를
센다. 기존 일반 예산 최소·최대값과 입력 바이트 한도도 그대로 적용된다. 선택적
characteristic/mode 진단은 기존 계약을 쓰며, 진단이 입력을 거부해도 완료된 기본 결과를
보존한다.

완료된 결과는 SI R/L/G/C, 네트워크와 진단, 개별 도체 경계 이름, 표면 임피던스,
표피 깊이, 거칠기 계수, 저항 기여, 경계 전류 Gram 행렬과 부호 있는 전류를 보존한다.
`current_solver`는 정확한 패널 설정, 진공 C0, 묶은 전류 관측과 개별 전류 관측,
수치 진단을 보존한다. `dielectric_mesh`는 실제 체적 메시를 식별한다. 식별자나 작은
잔차만으로는 수렴이 입증되지 않는다.

형식이 있는 선로 실패는 failed 상태, null 결과와 바뀌지 않은
단계·원인·입력·전류·메시 기록을 만든다. 공유 기능이 없으면 전류 단계의
RuntimeError이며, 성공 결과나 자동 대체 계산이 되지 않는다.
SavedExecutionRecord는 영수증과 원문을 요청 다이제스트에 묶고,
SavedProject는 기존 API로 이를 보존하고 선택한다. 산출물 항목은 호스트가 선언한
것이며, 저장 기록에 나타났다는 이유만으로 검증된 것이 아니다.
실제 산출물 동일성의 증거는 별도의 설치 wheel 감사가 제공한다.

기존 `python -m sipi validate input.json` 또는
`python -m sipi run input.json --output result.json`을 쓴다. 기존 CLI 상태는
바뀌지 않는다. 입력·준비 오류는 2를 반환하고, 전계 계산 전에 실행 단계에서 거부된
모델 예산을 포함한 계산 실패는 1을 반환한다. 출력 거부·오류는 3을 반환한다.
실패한 계산 영수증이 있으면 보존한다. 출력 경로는 조용히 덮어쓰지 않는다.
이 단위는 브라우저 Worker/UI, 목표 솔버, 공차 연구, 공개 배포나 Windows 실행 파일
지원을 추가하지 않는다.
