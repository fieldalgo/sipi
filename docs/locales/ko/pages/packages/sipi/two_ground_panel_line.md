# 양면 접지 패널 선로 저장

[English](../../../../../packages/sipi/two_ground_panel_line.md)

저장 선로 API는 `sipi.two_ground_panel_line`에서
`TwoGroundPanelTransmissionLineDocument`를 엄격한 스키마
`sipi.two-ground-panel-transmission-line/1`과 함께 제공한다. 이 API는
[양면 접지 표면 전류](two_ground_conductor.md)를 기존의 같은 기하 유전체 추출 및
RLGC 네트워크와 조합한다. `dependencies.json`의 리비전이 제공하는 명시적 공유 기능이
필요하다. 저장 실행은 따로 등록되며, 브라우저 검증을 뜻하지 않는다.

```python
from sipi import CrossSection, CrossSectionDocument, Layer, Trace
from sipi.two_ground_panel_line import TwoGroundPanelTransmissionLineDocument

metal = dict(conductivity=58e6, relative_permeability=1.,
             roughness={"kind": "smooth"})
section = CrossSection([Layer("uniform", .002, 4., tan_delta=.003)],
    [Trace("signal", 0., .0007, .0006, .00005)], .008, top="ground")
saved = TwoGroundPanelTransmissionLineDocument(
    CrossSectionDocument(section, mesh=dict(edge_size=5e-6, far_size=.0001, grade=.05)),
    [2e9, 5e9], materials={}, conductors={"signal": metal},
    reference=dict(kind="surfaces", bottom=metal, top=metal, sides=None, conductors={}),
    ground_thickness=35e-6, length=.02, panels_per_edge=64)
assert saved.loads(saved.dumps()).to_dict() == saved.to_dict()
result = saved.analyze()
assert result.current_record()["boundary_labels"] == [
    "signal:signal", "reference:bottom", "reference:top"]
```

최상위 키는 schema, cross_section, frequency_hz, materials, conductors,
reference, ground_thickness_m, length_m, reference_ohms, panel이다. panel 키는
panels_per_edge, ground_modes, interpolation_degree이다. 좌표와 두께는
미터, 주파수는 Hz, 길이는 미터, 기준 임피던스는 옴이다. 기존
CrossSectionDocument 기하·메시와 유전체 모델 스키마를 재사용한다.
신호·기준 전체 표면 금속 JSON은 기존의 명시적 벌크, 거칠기와 적층 코팅 계약을 쓴다.
빠지거나 남거나 중복되거나 비유한 값은 거부한다. 정규화는 분리된 정규형 입력을
반환하며 전계를 풀거나 선택적 공유 기능을 요구하지 않는다.

생성은 재료 표본, 기하·자원 제어값, 국소 표피 깊이와 남은 코어 한계를 검사한다.
analyze는 먼저 전류를 요청한 다음, 정확히 같은 저장 단면을 메시해 유전체 C/G를
구하고, 신호 순서를 확인하고, 기존 네트워크를 만든다. 전류 솔버가 진공 C0와
외부 L을 제공한다. 기존 유전체 구현은 정확히 균질한 스칼라 계수에서는 C0를
배율 조정하고, 비균질이거나 텐서인 계수는 저장된 체적 메시를 쓴다. 입력 기하와
모든 수치 설정이 결과에 남는다. 실제 메시 절점, 요소와 경계 집합 해시는
`mesh_record()`가 제공한다.

`TwoGroundPanelLineError`는 단계, 원인 종류, 정규형 입력, 완료된
전류 결과와 완료된 유전체 메시 식별을 보존한다. 단계는 재료 수락,
도체 수락, 전류, 메시, 유전체, 네트워크이다. 공유 기능이 없으면 명시적인
전류 단계 실패이며, 결과나 수렴을 지어내지 않는다. 접근자가 반환하는 기록은
객체와 분리되어 있다.

검증에는 실제 균일 선로 여섯 개가 포함된다: 스칼라, 대칭 쌍과 비대칭 쌍이며, 각각
위·아래 동박 법칙이 같거나 다른 경우를 2 및 5GHz에서 검사한다.
C=epsilon_r*C0, G=omega*tan_delta*C, L_external*C0=mu0*epsilon0*I와
독립적으로 조립한 행렬 지수 포트 파 변환을 확인한다. 원래의 직류 전류 재료 관측과
관련된 128개 검사도 모두 여전히 필요하다. 별도로 등록된 비균일 스칼라 연구는
1mm 두 층(epsilon_r3/tan_delta.002와 epsilon_r5/tan_delta.004), 체적 메시 설정
세 가지와 가장 촘촘한 메시의 복소 P2 scikit-fem 기준을 쓴다. 원래의 1%
인접 C/G 기준과 독립 C/G 기준을 유지하며, 동반 기록에 통과 여부가 남는다.
이 연구는 적층 외곽 영역 수렴이 아니다.

전류 패널 수렴과 유전체 체적 수렴은 서로 다른 검사이다.
이 제한된 검사는 일반 정확도, 공간적으로 자성인 외부, 체적 도체 확산,
실측 일치나 새 플랫폼 지원을 입증하지 않는다. 기존 입력 스키마, 기준값, fixture,
실패 결과, 기본 솔버, 공개 배포나 Windows 실행 파일은 바뀌지 않는다.

별도의 [저장 실행](two_ground_execution.md)은 호스트·요청·기록·CLI 전달을 더한다.

[선로 물리량 표집](two_ground_line_study.md)은 스칼라 임피던스,
감쇠 또는 선택한 쌍 여기를 순서 있는 기하·재료 표본에 연결한다.

[유한 해상도 평가](two_ground_resolution.md)는 체적, 패널, 동시 세분과
명시적 외곽 폭 관측을 선택한 SI 허용값으로 분리한다.
