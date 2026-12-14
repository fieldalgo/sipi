# 측정-모델 네트워크 비교

[English](../../../../../packages/sipi/network_comparison.md) · [저장 실행](execution.md) · [Touchstone 입력](touchstone.md)

`NetworkComparisonDocument`(`sipi.network-comparison/1`)는 측정 S-파라미터와 모델
네트워크를 어떻게 맞춰 비교했는지 저장합니다. 포트 대응, 기준 임피던스, 제거한 포트
지연, 주파수 격자, 보간, 출력 기저, 비교할 양과 한계를 모두 기록하므로 저장된
비교를 다시 실행하고 검토할 수 있습니다. 추정은 하지 않습니다. 짝이 없는 포트, 명시적
재정규화 없이 다른 기준 임피던스, 외삽, 정의되지 않는 dB·위상 값은 거절합니다.
`compare_networks`는 메모리 안에서 쓰는 작은 도구로 남고, 이 문서는 저장·검토용 형식입니다.

```python
import hashlib
from sipi import rlgc_network
from sipi.network_comparison import NetworkComparisonDocument

frequency = [1e8, 5e8, 1e9, 2e9]
line = dict(L=[[400e-9]], C=[[160e-12]], R=[[2.0]], G=[[0.0]])   # 50 ohm, 8 ns/m
model = dict(kind='rlgc', frequency_hz=frequency, length_m=0.10,
             reference_ohms=50.0, names=['sig'], **line)
# Stand-in for a coupon file: the same line, 20 mm longer.
text = rlgc_network(frequency, length=0.12, names=['sig'], **line).touchstone()
measured = dict(kind='touchstone', text=text, ports=2, port_names=['P1', 'P2'])

doc = NetworkComparisonDocument(
    measured, model,
    provenance=dict(label='coupon A, synthetic', file_name='coupon_a.s2p',
                    sha256=hashlib.sha256(text.encode()).hexdigest()),
    ports=[dict(measured='P1', model='near:sig'), dict(measured='P2', model='far:sig')],
    reference=dict(kind='require-equal'),
    port_delay_s=dict(measured_s=[8e-9*0.02/2]*2, model_s=[0.0, 0.0]),
    frequency=dict(grid='model', interpolation='none', outside='reject'),
    quantities=[dict(name='S21 dB', kind='magnitude_db', output_port='far:sig',
                     input_port='near:sig', limit=0.05),
                dict(name='S21 phase', kind='phase_deg', output_port='far:sig',
                     input_port='near:sig', limit=1.0)],
    bands=[dict(name='to 1 GHz', frequency_hz=[0, 1e9])])
result = NetworkComparisonDocument.loads(doc.dumps()).analyze().to_dict()
assert result['passed']
```

`port_delay_s`가 없으면 위상 차이가 ω·τ·Δℓ(여기서는 8 ns/m ×
20 mm)로 커지며, 길이 차이는 이렇게 드러납니다. 지연을 제거하면 dB 차이에는 더 긴 시편의
추가 손실만 남습니다. `sipi validate`와 `sipi run`은 저장된 문서를 다른 입력처럼 받습니다.

## 필드

- `measured.network`: 표본 자료, `touchstone`(엄격한 판독기, 포트 수와 이름 명시),
  `rlgc` 또는 `lumped-network`.
- `measured.provenance`: `label`(필수)과 선택 항목인 한 줄 `file_name`, `instrument`,
  `date`, 여러 줄 `notes`, 그리고 UTF-8 Touchstone 글자의 SHA-256이어야 하는 `sha256`.
  Touchstone 입력이면 결과에 항상 `text_sha256`을 적습니다.
- `model`: 회로 컨테이너가 받는 모든 네트워크(`rlgc`, `touchstone`, `lumped-network`,
  /8·/9를 포함한 `transmission-line`, `volume-line`, /2를 포함한 `network-assembly`,
  /3을 포함한 `network-transform`), 또는 완료된 `sipi.execution-receipt/1`을 담은
  `execution-receipt`. 영수증의 `execution.result.network`를 다시 계산하지 않고 씁니다.
  영수증의 `input_sha256`과 `request_id`가 입력·제어값과 맞아야 하며, 결과에
  `model_receipt_request_id`를 적습니다.
- `ports`: 두 네트워크의 모든 포트에 대해 `{measured, model}` 짝 하나씩, 각 포트는 한
  번만. 출력 순서는 짝 순서, 출력 이름은 모델 이름입니다.
- `reference`: `require-equal`(짝지은 기준 임피던스가 같아야 함) 또는 `reference_ohms`
  (스칼라 또는 짝마다 하나)를 가진 `renormalize`. 두 네트워크를 `LineNetwork.renormalized`로
  재정규화합니다.
- `port_delay_s`: `null`, 또는 짝마다 지연 하나씩인 `measured_s`, `model_s`. 주파수 정렬
  전에 S_ij에 exp(jω(τ_i + τ_j))를 곱합니다(포트 연장과 같음).
- `frequency`: `grid`는 `model` 또는 `measured`, `interpolation`은 `none`(표본이 정확히
  일치) 또는 `linear`(실수·허수부를 Hz에 대해, 다른 네트워크 범위 안에서만), `outside`는
  다른 네트워크가 줄 수 없는 격자 점에 대해 `reject` 또는 `drop`. 뺀 점은 결과에 적습니다.
  표본 집합의 교집합은 `interpolation: none`과 `outside: drop`입니다. 외삽은 하지 않습니다.
- `basis`: `single-ended`, 또는 near+, near−, far+, far− 순서의 짝 네 개와 공통 기준
  하나를 가진 `mixed-mode`. 포트가 `d_near`, `d_far`, `c_near`, `c_far`가 되며 포트 선택으로
  Sdd·Scc·Sdc·Scd를 고릅니다.
- `quantities`(1–64개): `name`, `kind`, `output_port`, `input_port`, `limit`.
  `complex`는 S를 직접(|ΔS|), `magnitude_db`는 20·log10|S|(dB), `phase_deg`는
  [−180°, 180°)로 감싼 위상을 비교합니다. `limit`(또는 `null`)은 정렬된 모든 표본에서
  차이의 절댓값 상한입니다. 어느 한쪽 S가 정확히 0이면 dB·위상을 거절합니다.
  `group_delay_s`는 정렬된 각 네트워크에서 구한 [군지연](group_delay.md)을 초 단위로
  비교하며, 명시적 `magnitude_floor`(0이면 정확히 0인 점만)가 필요합니다. 어느 한쪽 지연이
  정의되지 않는 표본은 목록에서 `null`, `undefined_frequency_hz`에 기록되고 요약과 한계
  판정에서 빠집니다(`defined_samples`가 나머지 수). 정의된 표본이 없는 양이나 대역은
  거절합니다. 지연 제거와 주파수 격자가 먼저 적용됩니다.
- `bands`(0–16개): 요약용 이름 있는 닫힌 구간. 정렬된 표본이 하나 이상 있어야 합니다.

## 결과

차이는 모델 빼기 측정입니다. 양마다 측정·모델 값, `difference`, `abs_difference`,
`max_abs_difference`, `rms_difference`, `worst_frequency_hz`, 대역별 요약, 그리고 한계가
있으면 `passed`와 `minimum_margin`을 줍니다. 한계를 가진 양이 없으면 최상위
`passed`는 `null`입니다. `diagnostics`는 정렬된 각 네트워크에 대해 S의 최대 특이값, 그것이
1을 넘는 표본 수, 최대 |S − Sᵀ|를 원시 값으로 줍니다. 수동성·상반성 허용오차를 적용하거나
판정하지도 않습니다. `coverage`는 `aligned-frequency-samples-only`입니다.

비교는 맞춤(fit), 고정구 제거([네트워크 변환](network_document.md)을 쓰십시오), 측정
불확도 추정, 인과성 확인을 하지 않습니다. 저장소에는 측정 파일이 없으며 시험은 합성
네트워크를 씁니다.
