# 접지 격자 체적 위의 서로 다른 폭의 유한 두께 쌍 신호선

[English](../../../../../packages/sipi/asymmetric_volume_grid_pair.md)

`asymmetric_volume_grid_pair_cell`과 `extract_asymmetric_volume_grid_pair_capacitance`는
사각 PEC 접지 격자 위에 있는, 폭을 따로 정하는 직사각형 PEC 트레이스 두 개를 준비하고
풀며, 두 금속의 두께를 모두 명시합니다. `AsymmetricVolumeGridPairCell`과
`AsymmetricVolumeGridPairCapacitance`는 기하와 **유한 셀 전체 Maxwell 정전용량
C[F]**를 `left, right` 순서로 보존합니다. [같은 폭 쌍 API](volume_grid_pair.md)와 그
저장 입력은 바뀌지 않습니다.

```python
from sipi import asymmetric_volume_grid_pair_cell

inputs = dict(pitch=1e-3, grid_width=.5e-3, left_trace_width=.5e-3, right_trace_width=1e-3,
              trace_gap=.5e-3, height=.5e-3,
              top_clearance=1e-3, backside_depth=1e-3,
              ground_thickness=.125e-3, trace_thickness=.125e-3,
              eps_substrate=3.8, eps_above=1., eps_below=1.,
              transverse_periods=3, cells_per_pitch=4, cells_substrate=2,
              cells_above=4, cells_below=4, cells_grid=1, cells_trace=1)
cell = asymmetric_volume_grid_pair_cell(**inputs)
assert len(cell.inputs) == 20
assert cell.trace_metal_volume > 0 and cell.ground_metal_volume > 0
```

상자는 x=0..p, y=0..M*p에 걸치며 M은 홀수입니다. 트레이스는 x 방향으로 지나고, 독립
폭 wL/wR은 y=M*p/2를 중심으로 한 양의 간격 s에서 바깥쪽으로 뻗습니다.
y 구간은 [M*p/2-s/2-wL, M*p/2-s/2]와 [M*p/2+s/2, M*p/2+s/2+wR]입니다. 둘 다
z=h..h+ts를 차지합니다. 폭 g인 격자 띠는 정수 피치 선에서 교차하며 -tg..0을
차지합니다. 높이 h는 기판 간격이고, 아래 경계는 -d, 위 경계는 h+ts+a입니다. 금속
밖에서 0 아래, 0..h, h 위의 상대 유전율을 각각 명시합니다. 전위를 지정하지 않은 외곽
면은 절연·반사 경계이며, 유한한 상자가 자동으로 열린 공간을 나타내지는 않습니다.

20개 입력은 모두 필수입니다. 치수와 세 유전율 값은 불리언을 제외한 유한한 양의 실수
스칼라입니다. 0<tg<d, g<=p, 2*max(wL,wR)+s<=M*p, 1..9의 홀수 M, n4..32의 짝수
피치당 셀 수를 요구합니다. 반폭과 반간격은 상대 1e-12 반올림 범위에서 p/n에
정렬되며, 요청값과 실제 값을 모두 보존합니다. 1..128 범위의 명시적 수직 정수 셀 수
다섯 개가 -d..-tg, -tg..0, 0..h, h..h+ts, h+ts..h+ts+a를 덮습니다. 트레이스
윗면과 위 여유는 표현 가능해야 합니다. 금속을 잘라 내기 전 절점 100000개·사면체
500000개 예산을 할당 전에 적용합니다.

두 트레이스와 접지 금속을 유전체 메시에서 제거하고, 쓰이지 않는 절점을 버린 뒤
인덱스를 다시 매깁니다. 양의 사면체 체적은 상자에서 두 금속 체적을 뺀 값과 상대
1e-12 안에서 맞아야 합니다. 세 재료 영역과 서로 겹치지 않는 left/right/ground
표면이 명시적으로 남습니다. [분할 추출기](partitioned_capacitance.md)는 성분마다
고정 전극이 있는지와 전극 네트워크가 전체적으로 접지 기준을 갖는지 검사합니다. 알 수
없는 부유 도체 전압을 풀지는 않습니다.

```python
import numpy as np
from sipi import extract_asymmetric_volume_grid_pair_capacitance

result = extract_asymmetric_volume_grid_pair_capacitance(**inputs)
assert result.field.names == ('left', 'right')
c = result.capacitance_matrix_f
assert c.shape == (2, 2) and np.min(np.linalg.eigvalsh(c)) > 0
voltage = np.array([1., -1.])
stored_energy_j = .5 * voltage @ result.field.energy_C @ voltage
assert stored_energy_j > 0
assert not result.to_dict()['fields_included']
assert len(result.to_dict(include_fields=True)['potential_v_per_basis']) == len(cell.nodes)
```

열 j는 트레이스 j를 1V로 여기하고 다른 트레이스와 접지는 0V로 둡니다. Maxwell C는
트레이스 전압을 전하로 대응시키며, 비대각 성분은 음수입니다. `energy_C`는 이차 형식의
정전 에너지를 주고, `ground_charge`는 두 기저 응답의 접지 전하를 담습니다. 공통 또는
차동 전압 벡터를 이 행렬에 적용할 수 있습니다. 이것이 자동으로 전송선로 모드가 되지는
않습니다.

기하·재료·절점 배열은 분리된 읽기 전용 복사본이며, `to_mesh()`는 태그를 추론하지 않은
분리된 Mesh3D입니다. 간결한 셀 출력에는 실제 왼쪽·오른쪽 폭, 간격과 각각의 경계
인덱스, 자르기 전·제거된 개수, 접지 금속 체적, 트레이스 금속 총체적, 유전체 체적이
들어갑니다. `include_mesh=True`는 배열을 더합니다. 결과의 `include_fields=True`는
N×2 기저 전위를 더합니다. 정전용량 속성은 분리된 행렬을 돌려줍니다. 데이터클래스를
직접 생성해도 팩토리 검증을 대신하지 않습니다. 기존 원시 1e-8 기준, 정확한 이름·형태,
양의 정부호 C·에너지, Maxwell 부호, 지정 전위를 검사합니다. 이제 별도의 엄격한 저장
입력 어댑터를 쓸 수 있습니다.

독립적인 scikit-fem 12.0.2 P1 약형식 네 개가 전체 C, 에너지, 접지 전하, 전위 행렬을
상대 1e-10 이내로 비교합니다. 좌표 기반 재료 할당, 조립, 해는 독립적이며 정리된
메시는 공유합니다. 해석적 불변식으로 길이·전체 유전율 배율, 전극 순서 순열, 이차
에너지, 꽉 찬 접지의 뒷면 차폐를 검사합니다. 기하 시험은 두 금속 체적, 표면 절점, 재료
분할, 쓰이지 않는 절점 제거, 횡방향 상자 벽에 닿는 트레이스를 다룹니다. 서로 다른 자기
정전용량은 원래 값 그대로 남으며, 거울 대칭을 강제하거나 보정하지 않습니다. 전극 순서
순열은 같은 메시의 이름을 바꾼 것이지, 거울 메시와 정확히 같다는 주장이 아닙니다. 같은
폭인 세 경우는 원래 기하 및 모든 C·에너지·접지 전하·전위 배열과 정확히 일치합니다.

등록된 예비 연구: p=1mm, g=wL=s=.5p, wR=.75p, h=.5p, tg=ts=.125p,
기판 3.8, 외부 1. M3, 위·뒷면 .5p에서 메시 n8/16/24의 Frobenius 연속 변화는
4.1330%, 다음 1.2633%(<5%)입니다. n8, 위·뒷면 p에서 M3/5/7은 3.6459%, 다음
0.2533%(<1%)입니다. M5, n8에서 위 여유 .5p/p/2p는 2.0341%, 다음 0.6593%
(<1%)이고, 뒷면 .5p/p/2p는 0.0003210%, 다음 0.00004344%(<0.1%)입니다. 다른
외곽은 p로 두고, 수직 셀 수는 p/n 간격을 유지합니다. 각 계열은 메시나 외곽 매개변수
하나만 바꿉니다. 이것은 연속 변화이며 참오차 한계나 통합된 열린 경계 극한이
아닙니다. 다른 기하는 따로 평가해야 하며, 임의 재메싱에 대한 두께 단조성은 약속하지
않습니다.

이것은 유한한 완전도체 정전장 셀입니다. 유한 전도도, 거칠기, 귀환 전류 인덕턴스,
선로 임피던스/RLGC, 주파수 유효 범위, 전파, 방사, 실측 정확도를 추론하지 않습니다.
공유 솔버와 기존 API·스키마는 바뀌지 않으며, 새 의존성이나 앱·플랫폼 지원은 없습니다.


[독립 폭 체적 저장 입력](asymmetric_volume_grid_pair_document.md)은 두 폭, 자원 예산, 전체 기하 동일성을 보존합니다.
