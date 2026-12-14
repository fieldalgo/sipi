# 유한 두께 접지 격자 위의 얇은 트레이스

[English](../../../../../packages/sipi/thick_grid_strip.md)

`thick_grid_strip_cell`은 유한한 사면체 기하를 준비하고,
`extract_thick_grid_strip_capacitance`는 그 **전체 정적 C를 패럿 단위로** 계산합니다.
`ThickGridStripCell`과 `ThickGridStripCapacitance`는 기하와 장을 보존합니다.
[얇은 격자 모델](strip_grid.md)은 바뀌지 않습니다. 둘 다 공유
[3D 정전용량 추출기](capacitance3d.md)를 다시 쓰며, 실수 유전체 영역은 세 개입니다.

```python
from sipi import thick_grid_strip_cell

inputs = dict(pitch=1e-3, grid_width=.5e-3, trace_width=.5e-3,
              height=.5e-3, top_clearance=1e-3, backside_depth=1e-3,
              ground_thickness=.25e-3, eps_substrate=3.8, eps_above=1., eps_below=1.,
              transverse_periods=3, cells_per_pitch=4, cells_substrate=2,
              cells_above=4, cells_below=3, cells_grid=1)
cell = thick_grid_strip_cell(**inputs)
assert cell.to_dict()['removed_num_tets'] > 0
assert cell.relative_permittivity.shape == (len(cell.tets),)
```

x는 피치 p 하나에 걸치고 y는 홀수 M개 피치에 걸칩니다. 폭 g인 접지 띠는 정수 피치
x/y 선을 따라 교차하며 -t<=z<=0을 차지하고 0V입니다. 가운데 놓인 폭 w인 얇은
트레이스는 z=h에서 x 방향으로 가로지르며 1V입니다. 아래 경계는 -d, 위 경계는
h+a입니다. 유전율은 z<0에서 eps_below, 0<z<h에서 eps_substrate, z>h에서
eps_above입니다. 다른 모든 면은 절연·반사 경계이며, 자동으로 열린 공간이나 파동
포트가 되지는 않습니다.

16개 입력은 모두 필수입니다. SI 치수와 상대 유전율은 유한한 양수이고, 0<t<d,
g<=p, w<=M*p, 1..9의 홀수 M, 4..32의 짝수 피치당 셀 수를 요구합니다. 네 수직
구간은 각각 1..128 범위의 독립 정수 셀 수를 가집니다. `cells_below`는 -d..-t,
`cells_grid`는 -t..0, `cells_substrate`는 0..h, `cells_above`는 h..h+a 구간입니다.
불리언은 거부합니다. 두 측면 반폭은 상대 1e-12 반올림 범위에서 정렬되어야 하며,
요청한 폭과 실제로 쓰인 폭은 따로 남습니다.

금속을 잘라 내기 전 메시는 할당 전에 절점 100000개와 사면체 500000개 안에 들어야
합니다. 상자 체적은 유한한 양수여야 하고 위 여유는 표현 가능해야 합니다. PEC 체적에
속한 사면체를 제거하고, 쓰이지 않는 절점을 버린 뒤 인덱스를 다시 매깁니다. 금속을
가상의 유전체로 채우지 않습니다. 남은 모든 사면체는 양의 체적을 가지며, 그 합은
상자에서 금속을 뺀 값과 상대 1e-12 안에서 일치합니다. 표면 접지 절점은
명시적입니다. 꽉 찬 접지판은 유전체를 두 성분으로 나누며 각 성분은 접지됩니다. 장
추출기의 성분 검사는 바뀌지 않습니다.

```python
from sipi import extract_thick_grid_strip_capacitance

result = extract_thick_grid_strip_capacitance(**inputs)
assert result.capacitance_f > 0
compact = result.to_dict()
assert compact['stored_energy_j_at_one_volt'] == .5*result.field.energy_C[0, 0]
assert not compact['fields_included']
expanded = result.to_dict(include_fields=True)
assert len(expanded['potential_v_at_one_volt']) == len(result.cell.nodes)
```

`cell.inputs`는 새로 만든 16키 스냅샷을 돌려줍니다. 기하, 전극, 사면체별 유전율은
분리된 읽기 전용 값이며, `to_mesh()`는 면 태그를 추론하지 않은 분리된 Mesh3D를
돌려줍니다. 간결 출력에는 자르기 전·제거된 개수와 금속·유전체 체적(m³)이 들어갑니다.
`include_mesh=True`는 배열을 더하고, 결과의 `include_fields=True`는 1V 전위도
더합니다. 데이터클래스를 직접 생성해도 팩토리 검증을 대신하지 않습니다. 결과 동일성,
형태, 유한한 양의 C·에너지, 음의 접지 전하, 지정 전위를 바뀌지 않은 원시 장 기준
1e-8과 함께 검사합니다. 버전이 있는 입력은 별도의
[저장 입력 어댑터](thick_grid_strip_document.md)를 씁니다.

시험은 꽉 찬 판·전폭 트레이스의 세 가지 해석 극한 C=eps0*eps_substrate*p²M/h
(1e-11 이내), 폭 단조성, 길이·전체 유전율 배율(1e-10), 분리된 접지 성분, 표면
라벨, 체적·재료 분할, 절점 정리, 엄격한 입력·예산, 복사본과 원래 실패를 다룹니다.
독립적인 scikit-fem 12.0.2 P1 비교 네 개는 같은 명시적 정리 메시에서 좌표 기반
재료 할당, 조립, 풀이를 따로 쓰며, C·에너지·접지 전하가 1e-10 이내로 일치합니다.
이 비교는 장 조립을 확인할 뿐, 독립적인 메시 생성이나 측정을 확인하지는 않습니다.

p=1mm, g=w=.5p, h=.5p, t=.25p, 기판 3.8, 외부 1에서 따로 등록한 세분의 마지막
변화는 메시 8/16/24 **1.2373%**(<3%), 횡방향 M3/5/7 **0.0568%**(<1%), 위 여유
.5p/p/2p **0.6738%**(<1%), 뒷면 .5p/p/2p **0.0000123%**(<0.1%)입니다. 각 계열은
줄어듭니다. 외곽 계열은 p/8 간격을 유지하고 위·뒷면에는 M5를 씁니다. 메시 계열은
M1과 위·뒷면 p를 씁니다. 이것은 연속 변화이며 참오차 한계나 통합된 열린 경계 극한이
아닙니다.

두께 비교에는 공통 유한요소 공간이 필요합니다. 초기 예비 연구는 얇은 8층 기준과,
따로 재메싱한 두꺼운 8+2층 경우를 썼습니다. 네 차이 중 셋이 음수였고 최저
-0.01511%였습니다. 그 단조성 검사는 실패했으며, 통과로 바꾸어 부르지 않고 한계로
남겨 둡니다. 맞춘 각 메시를 금속 두께 없이 풀면, 양의 금속 효과와 더 큰 음의 메시
기준 이동이 분리됩니다.

조건을 갖춘 비교는 아래 간격 p/32와 같은 얇은 32층 기준을 유지합니다.
t/p=.25, .125, .0625, .03125에서 `(cells_below,cells_grid)` =
`(24,8),(28,4),(30,2),(31,1)`과 n8/기판 4/위 8을 씁니다. 상대 차이는 0.05638%에서
0.02376%로 줄고, 1e-10 안에서 음수가 아니며, 마지막에 1% 아래입니다. 임의 재메싱에
걸친 단조성은 약속하지 않습니다. 다른 기하와 이산화는 따로 평가하세요. 원래 솔버와
수치 기준은 바뀌지 않습니다.

이 유한 정전장 모델은 유한 트레이스 두께, 귀환 전류 인덕턴스, 단위 길이 RLGC,
임피던스, 도체 손실, 전파, 방사, 실측 정확도를 추론하지 않습니다. 기준 도구는 시험
전용으로 남으며, 런타임 의존성, 웹사이트, 실행 파일 변경은 포함하지 않습니다.


두 금속 두께를 모두 명시할 때는 [유한 트레이스·접지 체적](volume_grid_strip.md)이 별도 모델을 제공합니다.
