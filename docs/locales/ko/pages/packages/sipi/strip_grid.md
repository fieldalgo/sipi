# 정해진 영역에서 얇은 신호선과 격자 접지의 정전용량

[English](../../../../../packages/sipi/strip_grid.md)

`strip_grid_cell`은 정합하는 사면체 셀을 준비하고, `extract_strip_grid_capacitance`는
공유 [3D 정전용량 추출기](capacitance3d.md)로 그 **전체 정적 C를 패럿 단위로** 풉니다.
`StripGridCell`과 `StripGridCapacitance`는 기하, 유전율 값, 장 결과를 보존합니다.
이것은 [넓은 평판 기준 셀](grid_plate.md)을 유한 폭의 얇은 트레이스와 세 유전체 영역으로
확장합니다. 단위 길이 RLGC, 특성 임피던스, 귀환 전류 인덕턴스, 전파, 방사는 추론하지
않습니다.

```python
from sipi import strip_grid_cell

inputs = dict(pitch=1e-3, grid_width=.5e-3, trace_width=.5e-3,
              height=.5e-3, top_clearance=1e-3, backside_depth=1e-3,
              eps_substrate=3.8, eps_above=1., eps_below=1.,
              transverse_periods=3, cells_per_pitch=4,
              cells_substrate=2, cells_above=4, cells_below=4)
cell = strip_grid_cell(**inputs)
mesh = cell.to_mesh()  # detached shared Mesh3D; electrode node sets stay explicit
assert cell.relative_permittivity.shape == (len(cell.tets),)
```

x 범위는 피치 p 하나이고, y는 0부터 M*p까지 M개 피치에 걸칩니다. M은 홀수입니다.
두께 0인 접지 격자는 z=0에 있으며, 폭 g인 띠가 정수 피치 x/y 선에서 교차합니다.
z=h에 있는 두께 0인 트레이스는 x 전체를 가로지르고 y=M*p/2를 중심으로 폭 w를
가집니다. 트레이스는 1V, 격자는 0V로 구동합니다. 유전체는 아래로 z=-backside_depth,
위로 h+top_clearance까지 이어집니다. 0 아래, 0..h 사이, h 위는 각각 eps_below,
eps_substrate, eps_above를 씁니다. 경계면은 메시에 정확히 정렬됩니다.

전위를 지정하지 않은 외곽 면은 모두 절연 경계입니다. x 끝은 격자 중심의 반사면에
놓입니다. 횡방향 양옆, 위, 아래는 유한하게 고른 경계이며, 자동으로 열린 공간이나 주기
파동 포트가 되지는 않습니다. 횡방향 범위와 두 수직 여유는 메시 크기와 따로 평가해야
합니다. 유한 도체 두께, 기울어진 트레이스, 중심에서 벗어난 트레이스, 변하는 피치는
추론하지 않습니다. 풀이가 성공했다고 해서 완전한 인터커넥트 모델이나 측정 검증이
되는 것은 아닙니다.

```python
from sipi import extract_strip_grid_capacitance

result = extract_strip_grid_capacitance(**inputs)
assert result.capacitance_f > 0
compact = result.to_dict()
assert compact['stored_energy_j_at_one_volt'] == .5*result.field.energy_C[0, 0]
assert not compact['fields_included']
expanded = result.to_dict(include_fields=True)
assert len(expanded['potential_v_at_one_volt']) == len(result.cell.nodes)
```

14개 입력은 모두 필수입니다. 치수와 상대 유전율은 불리언을 제외한 유한한 양의 실수
스칼라입니다. grid_width<=pitch와 trace_width<=M*pitch를 요구합니다. M은 1..9의
홀수 정수이고, cells_per_pitch는 4..32의 짝수입니다. 각 수직 영역은 1..128 범위의
독립 정수 셀 수를 가집니다. 위 좌표는 유한해야 하며 부동소수점 정밀도에서 h보다
엄격히 위에 있어야 합니다. 두 반폭은 상대 1e-12 반올림 범위에서 측면 메시 절점과
일치해야 합니다. 격자에 맞지 않는 기하는 모델링 근사로 반올림하지 않고 거부하며,
요청한 폭과 실제로 쓰인 폭은 따로 보존합니다.

메시를 할당하기 전에 절점 100000개, 사면체 500000개 이하와 유한한 양의 상자 체적을
요구합니다. 실제 사면체 체적은 유한한 양수여야 하며, 그 합은 상자 체적과 상대 1e-12
안에서 같아야 합니다. 명시적 전극 평면과 구간별 유전율 할당을 보존합니다. 이 자원
한계가 수치 정확도를 보장하지는 않습니다. 표현할 수 있는 매우 작은 기하라도 장 조립이나
풀이에서 실패할 수 있습니다.

`cell.inputs`는 새로 만든 14키 SI 스냅샷을 돌려줍니다. 절점, 사면체, 트레이스·접지
절점 집합, `relative_permittivity`는 복사된 읽기 전용 값입니다. `to_mesh()`는 면
태그를 추론하지 않은 분리된 공유 Mesh3D를 돌려줍니다. 다른 솔버에는 전극 집합과
사면체별 유전율을 명시적으로 넘기세요. `to_dict()`는 간결하며, `include_mesh=True`가
그 배열을 더합니다. 데이터클래스를 직접 생성해도 팩토리 검증을 대신하지 않습니다.

결과는 `capacitance_f`, 원래의 원시 에너지·전하·Maxwell 진단, `Capacitance3D` 장을
제공합니다. 직렬화는 에너지 정전용량을 F로, 1V에서 저장된 에너지를 그 값의 절반으로
J 단위로, 1V에서의 접지 전하를 C로 보고합니다. `include_fields=True`는 메시·재료와
1V 전위를 포함합니다. 기본은 간결 출력입니다. 버전이 있는 입력은 별도의
[저장 입력 어댑터](strip_grid_document.md)를 씁니다. 원래 장 기준 1e-8은 바뀌지
않으며, 정확한 결과 동일성, 형태, 유한한 양의 정전용량·에너지, 음의 접지 전하, 지정
전위를 검사합니다.

`tests/sipi/test_strip_grid.py`의 검증에는 꽉 찬 판·전폭 평행판 극한 세 가지
C=eps0*eps_substrate*p*(M*p)/h(상대 1e-11 이내), 격자·트레이스 폭을 포개어 늘릴
때의 단조성, 길이·모든 영역 유전율 배율(1e-10)이 포함됩니다. 독립적인 scikit-fem
12.0.2 P1 약형식 경우 네 개는 같은 명시적 메시, 좌표 기반 재료 할당, 별도의
조립·풀이를 쓰며, C·에너지·접지 전하가 상대 1e-10 안에서 일치해야 합니다. 이것은
독립적인 장 조립이지 독립적인 메시 생성이 아닙니다. 기존 넓은 평판 API와의 균일
유전체·전폭 연결은 독립 근거와 따로 기록합니다.

p=1mm, g=w=.5p, h=.5p, 기판 eps 3.8, 외부 eps 1에서 등록한 연속 변화 검사는 다음과
같습니다.

| 변경 | 고정 조건 | 예비 연구의 마지막 변화 | 요구 기준 |
|---|---|---|---|
| 피치당 메시 셀 8/16/24 | M1, 위·뒷면 여유 p, 수직 간격 p/n |1.2840%|감소하며 <3%|
| 횡방향 M3/5/7 | n8, 위·뒷면 p |0.0569%|감소하며 <1%|
| 위 여유 .5p/p/2p | n8, M5, 뒷면 p, 간격 고정 |0.6739%|감소하며 <1%|
| 뒷면 .5p/p/2p | n8, M5, 위 p, 간격 고정 |0.000393%|감소하며 <0.1%|

이것은 서로 다른 계열의 연속 변화이며 참오차 한계나 통합된 열린 경계 극한이
아닙니다. 다른 기하·재료와 결합 세분은 다시 평가하세요. 엄격한 입력, 할당 전 예산,
층 체적, 전극 라벨, 읽기 전용 복사본, 장 손상, 원래 솔버 실패도 시험합니다.
BSD-3-Clause 기준 도구는 시험 전용으로 남으며 새 의존성은 없습니다.

얇은 트레이스와 유한 접지 두께에는 별도의
[두꺼운 접지 격자 셀](thick_grid_strip.md)을 쓰세요.
