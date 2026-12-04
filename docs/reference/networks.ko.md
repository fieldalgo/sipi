# 네트워크와 주파수 응답

[English](networks.md)

네트워크 표현보다 수행할 작업을 먼저 고르세요.

| 작업 | 시작할 경로 |
|---|---|
| 측정 S 파라미터 읽기·비교 | [Touchstone 예제](../locales/ko/pages/packages/sipi/tutorials/08-touchstone.md), [네트워크 비교](../locales/ko/pages/packages/sipi/network_comparison.md) |
| 채널 구간이나 픽스처 포트 연결 | [채널 예제](../locales/ko/pages/packages/sipi/tutorials/10-cascading-a-channel.md), [이름 기반 연결](../locales/ko/pages/packages/sipi/named_connections.md), [네트워크 조립](../locales/ko/pages/packages/sipi/network_assembly.md) |
| 삽입 손실, 지연과 누화 읽기 | [대역 지표](../locales/ko/pages/packages/sipi/band.md), [군지연](../locales/ko/pages/packages/sipi/group_delay.md), [혼합 모드 예제](../locales/ko/pages/packages/sipi/tutorials/09-mixed-mode-and-crosstalk.md) |
| 실제 소스와 부하 추가 | [종단](../locales/ko/pages/packages/sipi/termination.md), [회로 문서](../locales/ko/pages/packages/sipi/circuit_document.md) |

포트 순서, 주파수 격자와 기준 임피던스를 명시하세요. S 파라미터 기준 임피던스는 파동의
기준을 정하며 실제 소스·부하를 자동으로 뜻하지는 않습니다. 네트워크 보정은 명시적인
변환이지 원래 측정이나 모델이 물리적으로 옳다는 근거가 아닙니다.

## 측정 네트워크 읽기, 비교와 평가

```{toctree}
:maxdepth: 1

../packages/sipi/touchstone
../packages/sipi/touchstone2
../packages/sipi/touchstone_parameters
../packages/sipi/touchstone_normalized
../packages/sipi/touchstone_hybrid
../packages/sipi/network_comparison
../packages/sipi/network_validation
../packages/sipi/network_repair
```

## 채널, 소스와 부하 연결

```{toctree}
:maxdepth: 1

../packages/sipi/connection
../packages/sipi/named_connections
../packages/sipi/network_assembly
../packages/sipi/lumped_network
../packages/sipi/circuit_document
../packages/sipi/termination
../packages/sipi/mixed_termination
../packages/sipi/mixed_circuit
../packages/sipi/norton_termination
../packages/sipi/norton_circuit
../packages/sipi/ibis
```

## 손실, 지연, 모드와 임피던스 읽기

```{toctree}
:maxdepth: 1

../packages/sipi/band
../packages/sipi/characteristic
../packages/sipi/extracted_length
../packages/sipi/group_delay
../packages/sipi/hybrid_parameters
../packages/sipi/mixed_characteristic
../packages/sipi/modal_projection
../packages/sipi/modes
../packages/sipi/network
../packages/sipi/network_document
../packages/sipi/parameter_network
../packages/sipi/port_reduction
../packages/sipi/propagation
```
