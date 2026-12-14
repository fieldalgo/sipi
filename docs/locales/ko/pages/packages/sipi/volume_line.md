# 동일 기하의 유한 금속·유전체 선로 모델

[English](../../../../../packages/sipi/volume_line.md)

[도체 내부 확산](conductor_diffusion.md) · [유전체 재료](dielectrics.md) ·
[균일 선로 네트워크](network.md)

`sipi.volume_line`은 유한 도체 내부의 DC·AC R과 전체 L, 그리고 **바로 그 금속
표면**을 둘러싼 유전체의 C/G를 추출합니다. 엄격한 `sipi.volume-line/1`(공통
전도도) 또는 `/2`(이름별 금속) JSON 문서는 기하, 재료 모델, 전도도, 부피 메시
제어값, 주파수, 길이, 기준 임피던스를 저장합니다. 이 문서는 진공 속의 유한 유전체
상자와 유한 기준 판을 기술하며, 기존의 상자 접지 유전체 추출을 대신하지 않습니다.

```python
from sipi import CrossSectionDocument, microstrip
from sipi.volume_line import VolumeLineDocument

section = microstrip(width=.4e-3, substrate_height=.5e-3, thickness=.1e-3,
                     eps_r=4, tan_delta=.02, air_height=.5e-3, box_width=2e-3)
doc = VolumeLineDocument(CrossSectionDocument(section), [0, 1e3, 1e5],
    materials={}, conductivity=58e6, relative_permeability=1, length=.1, z_ref=50,
    mesh=dict(ground_thickness=.1e-3, padding=2e-3, metal_size=12.5e-6,
              far_size=.125e-3, grade=.05, min_angle=28))
result = VolumeLineDocument.loads(doc.dumps()).analyze()
print(result.R, result.L, result.G, result.C)  # per-metre SI, (F,N,N)
print(result.network.s)                     # (F,2N,2N)
```

실행 가능한 [예제](../../../../../../examples/sipi/volume_line.py)는 입력을 저장했다가
되읽고 표본 값을 보고합니다. 이것은 해상도와 재료 한계를 명시한 quasi-TEM/MQS
근사이며, 전파장 해석이나 광대역 정확도 인증이 아닙니다. 금속 메시와 외부 메시를
세분하고 상자를 키우는 일은 각각 따로 하세요.

## 공유하는 물리 기하

`mesh_conductor_section(..., dielectric_interfaces=True)`는 모든 금속 다각형을
보존하면서, 층 높이와 유전체 상자의 두 수직 벽에도 정합합니다. 층은
`[-width/2,width/2] × [0,height]`에서 금속을 뺀 영역만 차지하며, 나머지 비전도
부피는 진공입니다. 접지 판 두께와 자기 여백은
[부피 도체 계약](conductor_diffusion.md)을 따릅니다. 단독 자기 메시 API에서는 이
옵션의 기본값이 False이므로 원래 메시 동작이 보존됩니다. 선로 문서는 항상 이 옵션을
켭니다.

`dielectric_view(volume)`는 금속 삼각형을 제거하고, 남은 절점 인덱스를 압축하며,
각 전극에서 남은 **같은 좌표**를 신호·기준 전위 집합에 대응시킵니다. 반환값은
`(mesh, signals, ground, original_nonmetal_triangle_ids)`입니다. 보간이나 두 번째
기하 메셔는 쓰지 않습니다. 모든 금속 내부는 자기 풀이에 남습니다.

바깥 전기 경계는 법선 D가 0이고, 바깥 자기 경계는 Az=0으로 고정합니다. 이것은
명시적인 유한 영역 근사이며, 같은 장 경계 방정식이 아닙니다. 접지된 모든 판·
트레이스는 하나의 공통 기준을 이룹니다. 유전체 재료 계면은 전도도를 바꾸지 않습니다.
전도도는 금속 밖에서 0입니다. 저장된 v1 입력은 금속 안에서 공통 양의 값 하나를
씁니다. 직접 API는 전체 부피 메시에서 요소별 양의 금속 전도도장도 받습니다.
[전도도 계약](conductor_diffusion.md#금속-영역의-조각별-전도도)을 보세요. 상대
투자율은 자기 영역 전체에서 균일합니다. 메시 수렴과 경계 수렴은 별개입니다.

`volume_line(volume, frequency, materials=..., conductivity=..., length=...,
z_ref=50, relative_permeability=1, keep_fields=False)`는 직접 메시 API입니다.
`MeshedConductors.layer_triangles` 매핑은 모든 재료에 대해 서로 겹치지 않는 비금속
삼각형 집합을 지정해야 하며, 목록에 없는 비금속 삼각형은 진공입니다. `materials`는
지원하는 [유전체 모델](dielectrics.md)로 매핑된 모든 층을 정확히 한 번씩 지정해야
합니다. 메시 수준에서 명시적으로 호출하는 쪽이 영역 분류를 책임지며, 이 경로에서
라이브러리는 좌표로부터 재료를 추론하지 않습니다. 분수·불리언 영역 인덱스는 정수로
조용히 잘라 내지 않고 스냅샷을 만들기 전에 거부합니다.

요청한 각 주파수에서 C*는 유전체 부분 메시의 복소 정전용량입니다. exp(+jωt)에 대해
C=Re C*, G=−ω Im C*입니다. 네트워크는 부피 전류의 R과 **전체 L을 한 번만** 쓰며,
µεC0⁻¹을 다시 더하지 않습니다. 도체의 표피 깊이, 양도체, 전류, 에너지, 상반성 검사는
그대로 작동합니다. DC 네트워크는 유한 직렬 저항을 유지합니다. 암묵적인 이상적 통과,
표면·부피 전환, 거칠기 외삽은 없습니다.

## 버전 문서와 출력

모든 키를 정확히 검사합니다. 알 수 없거나 빠진 필드, 중복 JSON 키, 유한하지 않은
수, 수 자리에 쓴 불리언, 알 수 없는 스키마 버전을 거부합니다.

| 최상위 키 | 계약 |
|---|---|
| `schema` | 스칼라 전도도는 `sipi.volume-line/1`, 이름별 도체 전도도는 `/2` |
| `cross_section` | 기존 `sipi.cross-section/1` 또는 `/2`, 길이 단위 m. 직사각형 v2를 포함해 원래 버전을 보존합니다. 유전체 전용 메시 제어값은 여기에 적용되지 않으므로 그 `mesh`는 비어 있어야 합니다. 모든 트레이스는 양의 두께가 필요합니다. |
| `mesh` | `ground_thickness`, `padding`, `metal_size`, `far_size`, `grade`, `min_angle` 여섯 키 모두. 유한한 양의 길이·각도, grade>=0, far_size>=metal_size, angle<34. |
| `materials` | 층 이름 → 버전 있는 유전체 모델. 생략한 층 항목은 단면의 상수 eps_r/tan_delta로 확정되어 명시적으로 저장됩니다. 알 수 없는 이름과 표 외삽·DC 오류는 메싱 전에 실패합니다. |
| `conductor` | 정확히 `conductivity`(S/m)와 양의 `relative_permeability`(균일). v1 전도도는 양의 스칼라, v2는 아래의 이름별 객체입니다. 거칠기 매개변수는 없습니다. |
| `frequency_hz` | 비어 있지 않고 음이 아니며 엄격히 증가하는 Hz 배열 |
| `length_m`, `reference_ohms` | 음이 아닌 길이와 양의 실수 스칼라 기준 임피던스 |

`dumps()`는 입력 JSON만 만들고, `loads()`와 `from_dict()`는 같은 검증을 씁니다.
파일·네트워크 I/O는 없습니다. 호출자가 딕셔너리나 반환된 단면을 바꿔도 저장된 문서는
바뀌지 않습니다. `analyze(keep_fields=True)`는 도체 결과를 통해 Az/J를 보존하며,
기본값은 이 큰 배열을 피합니다. 입력이 메싱 전에는 유효해도, 메싱 후 실제 금속 변·
표피 해상도 기준에서 실패할 수 있습니다. 그 실패를 성공으로 돌려주지 않습니다.

`VolumeLineResult`는 `conductor`, 복소 `(F,N,N)` `C_complex`, `network`를 담습니다.
`frequency`, `names`, `R`, `L`, `G`, `C` 속성은 같은 신호 순서를 씁니다.
`input_json`은 `VolumeLineDocument`로 해석했을 때 확정된 문서를 담고, 직접 API에서는
None입니다. C*는 복사된 읽기 전용 값이며, 도체 결과는 자체 불변 스냅샷과 진단을
보존합니다. 결과를 직접 생성한 것은 검증 인증이 아닙니다. 포트 순서와 Touchstone
내보내기는 [네트워크 계약](network.md)을 따릅니다.

## 검증과 제한

시험: `tests/sipi/test_volume_line.py`와 도체 부피·메시 시험.
Python 3.12.14, NumPy 2.5.4, SciPy 1.18.1, 시험 전용 scikit-fem 12.0.2.
새 런타임 의존성은 없습니다.

| 검사 | 수락 기준과 측정 결과 |
|---|---|
| 유한 동축, a=.5/b=1.5/c=2 mm | C*=2πε*/ln(b/a). 각도 셀 256개에서 반경 8/16/32는 오차가 줄며 가장 세밀한 경우 <.1%. 균일 Debye 배율 C*=ε*(f)C0는 1e-10 이내로 일치. |
| 같은 동축 메시의 복소 전기 풀이 | 독립 조립한 scikit-fem 복소 P1 Dirichlet 풀이: C* 상대 차이 4.00e-15, 기준 1e-9. 같은 메시에서의 일치만으로 메시 정확도가 입증되지는 않음. |
| 동일 직렬 모델 | R/L이 단독 부피 임피던스와 1e-12 이내로 일치. 전체 L을 두 번 세지 않음. |
| 사다리꼴을 자르는 층 경계 | 정확한 유전체 다각형 면적이 1e-10 이내. 금속 삼각형 제거 후 전극 좌표 집합이 정확히 보존됨. |
| 유한 상자 마이크로스트립, 금속 50→25→12.5 µm, 외부 크기 .5→.25→.125 mm, grade .2→.1→.05 | C 변화 1.3478%→.53066%, G 1.7727%→.75816%. 가장 세밀한 변화는 원래 1% 기준을 충족. 더 거친 쌍은 충족하지 못함. |
| 가장 세밀한 마이크로스트립, padding 2→4 mm | C 변화 .24126%, G .04903%, 둘 다 <2%. 유한 경계 오차는 별개로 남음. |
| Debye 유전체가 있는 닫힌 접지 상자 | C*가 다른 세분 메시의 기존 유전체 솔버와 1% 이내로 일치. 이 비교는 닫힌 상자 기하에 적용되며 열린 무한 접지에는 적용되지 않음. |
| JSON과 네트워크 | R/L/G/C 왕복 1e-12 이내, S 1e-10 이내. 해석마다 기하 메시 하나. 직사각형 v1/v2와 사다리꼴 v2 보존. 비대칭 두 신호 포트 순서, 상반성·수동성 1e-10 이내. |

초기 동축 메시(반경 8, 각도 128)는 .22878%로 .1% 기준을 놓쳤습니다. 허용오차를
완화하지 않고 메시를 세분했습니다. 유한 상자의 재료 정의와 전기 경계는 기존 열린
상자 추출과 다르므로, 두 값을 조용히 바꿔 써서는 안 됩니다. 이 문서는 표면 모델 입력
계약과 별개입니다. 비균일 투자율, 자동 도체 거칠기, 방사, 임의 마스크 윤곽, 3D 전이는
구현되어 있지 않습니다. 재료 피팅은 여전히 독립적인 실측 검증이 필요합니다.

[주축 방향별 분산 재료](principal_dielectrics.md)는 저장된 선로의 재료 매핑을 다시 씁니다.

[전체 행렬 전방파 진단](characteristic.md)은 스칼라 모드 계약을 바꾸지 않고 비대칭 상반 RLGC를 지원합니다.

## 이름별 금속 입력 (v2)

`VolumeLineDocument`에 `conductivity={'signals': {name: sigma, ...}, 'ground': sigma}`를
넘기면 `sipi.volume-line/2`를 선택합니다. 두 키 모두 필수이며, `signals`는 접지되지
않은 모든 트레이스 이름을 정확히 담아야 합니다. 모든 전도도는 S/m 단위의 유한한 양의
실수 스칼라이며 불리언은 안 됩니다. 접지된 트레이스 이름은 별도 신호 재료가 아닙니다.
모든 기준 판·트레이스는 하나의 `ground` 값과 기존 공통 종방향 장을 공유합니다. 중첩
매핑이므로 이름이 `ground`인 신호와 공통 귀환 값이 구분됩니다.

```python
from sipi import CrossSectionDocument, coupled_microstrip
from sipi.volume_line import VolumeLineDocument
from sipi.execution import normalize_saved

section = coupled_microstrip(
    width=.4e-3, gap=.3e-3, substrate_height=.5e-3, thickness=.1e-3,
    eps_r=4., tan_delta=.02, box_width=.003, air_height=.001,
)
doc = VolumeLineDocument(
    CrossSectionDocument(section), [0, 1e3, 1e4], materials={}, length=.1,
    conductivity=dict(signals={'positive': 58e6, 'negative': 20e6}, ground=10e6),
    mesh=dict(ground_thickness=.1e-3, padding=.002, metal_size=50e-6,
              far_size=.5e-3, grade=.2, min_angle=28.),
)
assert doc.to_dict()['schema'] == 'sipi.volume-line/2'
assert normalize_saved(doc.dumps()) == doc.dumps()
result = VolumeLineDocument.loads(doc.dumps()).analyze()
assert result.names == ('positive', 'negative')
```

검증은 메싱 전에 정확한 이름을 확정합니다. 새 부피 메시마다 그 이름에서 새 계수를
받으므로, 저장 입력에는 삼각형 인덱스가 들어가지 않습니다. 알 수 없거나 빠진 이름,
숫자 배열, 잘못된 값, 추가 키는 실패합니다. v1은 이름별 매핑을 받지 않고, v2는
스칼라를 조용히 받지 않습니다. 기존 v1 JSON은 바이트 단위로 그대로입니다. 균일 재료인
v2 경우는 조각별 솔버 경로를 쓰며, v1과 정규화 1e-12 이내로 일치하는지 검사합니다.

공통 저장 실행기와 회로의 `kind='volume-line'` 소스는 같은 엔진으로 v2를 재생합니다.
시험은 모든 R/L/C/G와 네트워크 값을 명시적 메시 수준 전도도장과 비교하고, 두 신호의
DC 면적 저항 해석값을 1e-10으로 검사하며, 재메싱 후에도 할당이 보존되는지
확인합니다. 기존 혼합 금속 Bessel·독립 조립 검사와 부피 메시·경계 기준은 따로
남습니다. 이 형식은 이름 붙은 도체마다 재료 하나를 할당합니다. 한 도체 안의 도금
계면, 임의 공간장, 온도 법칙, 보정된 거칠기를 생성하거나 저장하지 않습니다.

명시적 코어·도금 계면에는 [volume-line v3](metal_cores.md#계면과-재료-저장)를 쓰세요.

[Volume-line v4](spatial_permeability.md#volume-line-v4의-이름별-자기-재료-저장)는 이름별 선형 자기 재료를 저장합니다.
