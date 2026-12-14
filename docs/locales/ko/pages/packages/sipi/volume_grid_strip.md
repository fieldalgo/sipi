# 유한 두께 신호선·접지 격자 체적

[English](../../../../../packages/sipi/volume_grid_strip.md)

`volume_grid_strip_cell`과 `extract_volume_grid_strip_capacitance`는 유한한 PEC
체적 두 개, 즉 직사각형 트레이스와 사각 접지 격자를 담은 유한 정전장 셀을 준비하고
풉니다. `VolumeGridStripCell`과 `VolumeGridStripCapacitance`는 기하·재료와
**전체 C[F]**를 보존합니다. [두꺼운 접지 위의 얇은 트레이스](thick_grid_strip.md)는
별도 API로 남습니다.

```python
from sipi import volume_grid_strip_cell

inputs = dict(pitch=1e-3, grid_width=.5e-3, trace_width=.5e-3,
              height=.5e-3, top_clearance=1e-3, backside_depth=1e-3,
              ground_thickness=.25e-3, trace_thickness=.25e-3,
              eps_substrate=3.8, eps_above=1., eps_below=1.,
              transverse_periods=3, cells_per_pitch=4, cells_substrate=2,
              cells_above=4, cells_below=3, cells_grid=1, cells_trace=1)
cell = volume_grid_strip_cell(**inputs)
assert cell.ground_metal_volume > 0 and cell.trace_metal_volume > 0
assert cell.relative_permittivity.shape == (len(cell.tets),)
```

x는 피치 p 하나에 걸치고 y는 홀수 M개 피치에 걸칩니다. 폭 g인 접지 띠는 정수 피치
x/y 선에서 교차하며 -tg..0을 차지하고 0V입니다. 가운데 놓인 폭 w인 트레이스는 x 방향으로
가로지르며 h..h+ts를 차지하고 1V입니다. **높이 h는 유전체 간격**이며, 위 경계는
h+ts+top_clearance, 아래 경계는 -backside_depth입니다. 제거된 금속 밖에서 0 아래,
0..h 사이, h 위에 각각 양의 실수 상대 유전율을 적용합니다. 전위를 지정하지 않은 면은
모두 절연·반사 경계입니다. 유한하게 고른 외곽이 자동으로 열린 공간이나 파동 포트가
되지는 않습니다.

18개 입력은 모두 필수입니다. 치수와 유전율은 불리언을 제외한 유한한 양의 실수
스칼라이며, 0<tg<backside_depth, g<=p, w<=M*p, 1..9의 홀수 M, 4..32의 짝수 피치당
셀 수를 요구합니다. 반폭은 상대 1e-12 반올림 범위에서 정렬되고, 요청한 폭과 실제로
쓰인 폭을 모두 보존합니다. 1..128 범위의 수직 정수 셀 수 다섯 개를 명시합니다.
`cells_below`는 -d..-tg, `cells_grid`는 -tg..0, `cells_substrate`는 0..h,
`cells_trace`는 h..h+ts, `cells_above`는 h+ts..h+ts+a 구간입니다. 트레이스 윗면은
유한하고 h보다 엄격히 위에 있어야 하며, 표현 가능한 양의 위 여유가 있어야 합니다.

금속을 잘라 내기 전 예산은 할당 전에 절점 100000개와 사면체 500000개입니다. 상자
체적은 유한한 양수여야 합니다. 두 PEC 체적을 제거하고, 쓰이지 않는 절점을 버린 뒤
인덱스를 다시 매깁니다. 금속을 대신하는 가상 유전체는 쓰지 않습니다. 양의 사면체
체적의 합은 상자에서 두 금속을 뺀 값과 상대 1e-12 안에서 일치해야 합니다. 전극
표면과 세 재료 영역은 명시적입니다. 완전한 격자와 전폭 트레이스는 유전체를 세
성분으로 나누며, 위쪽 성분은 트레이스에만 닿아 일정한 1V를 가집니다.
[분할 영역 추출기](partitioned_capacitance.md)는 모든 영역에 지정 전극이 있고 전체
전극 네트워크가 접지에 이어지는지 검사합니다.

```python
from sipi import extract_volume_grid_strip_capacitance

result = extract_volume_grid_strip_capacitance(**inputs)
assert result.capacitance_f > 0
compact = result.to_dict()
assert compact['stored_energy_j_at_one_volt'] == .5*result.field.energy_C[0, 0]
assert not compact['fields_included']
expanded = result.to_dict(include_fields=True)
assert len(expanded['potential_v_at_one_volt']) == len(result.cell.nodes)
```

입력은 분리된 18키 스냅샷입니다. 기하, 절점 집합, 사면체별 재료는 복사된 읽기 전용
값입니다. `to_mesh()`는 면 태그를 추론하지 않은 분리된 Mesh3D를 돌려줍니다. 간결
직렬화에는 자르기 전·제거된 개수, 별도의 `ground_metal_volume_m3`와
`trace_metal_volume_m3`, 유전체 체적, 실제 폭과 경계 인덱스가 들어갑니다.
`include_mesh=True`는 배열을 더하고, 결과의 `include_fields=True`는 1V 전위도
더합니다. 데이터클래스를 직접 생성해도 팩토리 검증을 대신하지 않습니다. 원시 장의
1e-8 기준, 결과 동일성, 형태, 유한한 양의 C·에너지, 음의 접지 전하, 지정 전위를
검사합니다. 버전이 있는 입력은 별도의 [저장 입력 어댑터](volume_grid_strip_document.md)를
씁니다.

검증에는 세 가지 꽉 찬 판·전폭 극한 C=eps0*eps_substrate*p²M/h(1e-11 이내),
위아래 일정 전위(1e-10 이내), 폭을 늘릴 때의 단조성, 길이·전체 유전율 배율(1e-10),
두 체적·재료 분할과 전극 표면, 절점 정리, 분리된 성분, 엄격한 입력·자원 검사,
복사본과 원래 오류가 포함됩니다. 독립적인 scikit-fem 12.0.2 P1 약형식 네 개가 같은
정리된 메시에서 좌표 기반 재료 할당과 조립·풀이를 따로 써서 C·에너지·접지 전하를
1e-10 이내로 비교합니다. 독립 메시는 아닙니다.

p=1mm, g=w=.5p, h=.5p, tg=ts=.25p, 기판 3.8, 외부 1에서 따로 등록한 세분의 마지막
변화는 메시 8/16/24 **1.0299%**(<3%), 횡방향 M3/5/7 **0.1806%**(<1%), 위 여유
.5p/p/2p **0.6933%**(<1%), 뒷면 .5p/p/2p **0.00001154%**(<0.1%)입니다. 각 계열에서
변화는 줄어듭니다. 메시 연구는 M1과 위·뒷면 p를 쓰고, 외곽 연구는 p/8 간격을
유지하며 위·뒷면 연구는 M5를 씁니다. 이것은 연속 변화이며 참오차 한계나 통합된 열린
경계 극한이 아닙니다.

얇은 트레이스 비교는 절대 위 경계 h+p와 위쪽 간격 p/128을 고정합니다.
n8, 기판 4, 아래 6, 격자 2이며 얇은 트레이스 기준은 위쪽 셀이 128개입니다.
ts/p=1/16, 1/32, 1/64, 1/128에서 트레이스 셀 8/4/2/1, 위쪽 셀
120/124/126/127을 쓰고 top_clearance=p-ts입니다. C/Cthin-1은 0.31088%에서
0.05165%로 줄고, 1e-10 안에서 음수가 아니며, 마지막에 1% 아래입니다. 절대 위 경계와
공통 유한요소 공간을 유지하므로 두께 효과를 경계·재메싱 효과와 분리합니다. 임의
재메싱에 대한 단조성은 약속하지 않으며, 다른 기하는 따로 평가해야 합니다.

이것은 직사각형 완전도체 정전장 모델입니다. 유한 전도도, 거칠기, 귀환 전류 인덕턴스,
선로 RLGC, 임피던스, 전파, 방사, 실측 정확도를 추론하지 않습니다. 기존 API·스키마와
공유 솔버는 바뀌지 않으며, 새 의존성이나 응용·플랫폼 지원은 없습니다.


[유한 체적 쌍 트레이스](volume_grid_pair.md)는 두 신호의 Maxwell 정전용량 행렬을 따로 제공합니다.
