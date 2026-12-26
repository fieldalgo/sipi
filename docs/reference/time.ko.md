# 시간 응답과 아이

[English](time.md)

먼저 어떤 시간 영역 문제를 풀려는지 정하세요.

| 질문 | 경로 | 범위 |
|---|---|---|
| 반복 클록은 선로를 지난 뒤 어떤 모양입니까? | [주기 응답 예제](../locales/ko/pages/packages/sipi/tutorials/11-periodic-response.md) | DC와 지정 고조파를 쓰는 정상 상태 응답입니다. |
| 처음에 에너지가 없는 모델 선로는 어떻게 시작합니까? | [시작 응답](../locales/ko/pages/packages/sipi/startup.md), [명시적 RLGC 시작 응답](../locales/ko/pages/packages/sipi/rlgc_startup.md) | 유한 사다리망 모델입니다. 신호 수, 재료 극점, 소스와 종단을 고릅니다. |
| 주파수 자료가 뜻하는 반사는 무엇입니까? | [TDR](../locales/ko/pages/packages/sipi/tdr.md) | 자체 대역과 창 가정이 있는 주파수 자료 경로입니다. |
| 채널과 수신기 가정에서 어떤 아이가 나옵니까? | [아이 저장 예제](../locales/ko/pages/packages/sipi/tutorials/16-saved-eye-documents.md) | `sipi.eye/1` 실행은 지원 경로이며 저수준 [아이 함수](../locales/ko/pages/packages/sipi/eye_engine.md)는 실험 상태입니다. |

시작 응답 모델은 범용 측정 채널 풀이가 아닙니다. 펄스·아이 결과를 해석하기 전에
[펄스 진단](../locales/ko/pages/packages/sipi/tutorials/12-channel-pulse-response.md)과
[재료 예제](../locales/ko/pages/packages/sipi/tutorials/18-materials-and-the-eye.md)를 확인하세요. 아래에서 정확한 단일,
결합 또는 다도체 시작 응답 모델을 찾은 뒤 제공되는 저장 입력과 위치별 파형 변형을
선택할 수 있습니다.

## 주파수 자료에서 아이를 만들고 평가

```{toctree}
:maxdepth: 1

../packages/sipi/eye_document
../packages/sipi/eye_engine
../packages/sipi/eye_diagram
../packages/sipi/com_estimate
../packages/sipi/tdr
```

## 주기 정상 상태 응답

```{toctree}
:maxdepth: 1

../packages/sipi/periodic
../packages/sipi/periodic_circuit
../packages/sipi/periodic_document
../packages/sipi/periodic_mixed
../packages/sipi/periodic_mixed_circuit
../packages/sipi/periodic_norton
../packages/sipi/periodic_norton_circuit
../packages/sipi/periodic_termination
```

## 단일 선로 시작 응답: 선로, 손실과 종단 선택

```{toctree}
:maxdepth: 1

../packages/sipi/debye_capacitive_startup
../packages/sipi/debye_capacitive_startup_document
../packages/sipi/debye_reactive_startup
../packages/sipi/debye_reactive_startup_document
../packages/sipi/debye_startup
../packages/sipi/debye_startup_document
../packages/sipi/mixed_startup
../packages/sipi/mixed_startup_document
../packages/sipi/norton_startup
../packages/sipi/norton_startup_document
../packages/sipi/psd_debye_startup
../packages/sipi/psd_debye_startup_document
../packages/sipi/rlgc_startup
../packages/sipi/rlgc_startup_document
../packages/sipi/startup
../packages/sipi/startup_document
```

## 결합·다도체 시작 응답

```{toctree}
:maxdepth: 1

../packages/sipi/coupled_boundary_startup
../packages/sipi/coupled_boundary_startup_document
../packages/sipi/coupled_capacitive_startup
../packages/sipi/coupled_capacitive_startup_document
../packages/sipi/coupled_debye_startup
../packages/sipi/coupled_debye_startup_document
../packages/sipi/coupled_reactive_startup
../packages/sipi/coupled_reactive_startup_document
../packages/sipi/coupled_startup
../packages/sipi/coupled_startup_document
../packages/sipi/multiconductor_boundary_startup
../packages/sipi/multiconductor_boundary_startup_document
../packages/sipi/multiconductor_debye_capacitive_startup
../packages/sipi/multiconductor_debye_capacitive_startup_document
../packages/sipi/multiconductor_debye_mixed_startup
../packages/sipi/multiconductor_debye_mixed_startup_document
../packages/sipi/multiconductor_debye_norton_startup
../packages/sipi/multiconductor_debye_norton_startup_document
../packages/sipi/multiconductor_debye_reactive_startup
../packages/sipi/multiconductor_debye_reactive_startup_document
../packages/sipi/multiconductor_debye_startup
../packages/sipi/multiconductor_debye_startup_document
../packages/sipi/multiconductor_startup
../packages/sipi/multiconductor_startup_document
../packages/sipi/psd_multiconductor_debye_startup
../packages/sipi/psd_multiconductor_debye_startup_document
```

## 위치별 파형 출력과 저장 형식

```{toctree}
:maxdepth: 1

../packages/sipi/multiconductor_boundary_startup_waves
../packages/sipi/multiconductor_debye_capacitive_startup_waves
../packages/sipi/multiconductor_debye_mixed_startup_waves
../packages/sipi/multiconductor_debye_norton_startup_waves
../packages/sipi/multiconductor_debye_reactive_startup_waves
../packages/sipi/multiconductor_debye_startup_waves
../packages/sipi/psd_multiconductor_debye_startup_waves
../packages/sipi/startup_waves
../packages/sipi/startup_waves_document
../packages/sipi/startup_waves_document_v10
../packages/sipi/startup_waves_document_v11
../packages/sipi/startup_waves_document_v12
../packages/sipi/startup_waves_document_v13
../packages/sipi/startup_waves_document_v14
../packages/sipi/startup_waves_document_v15
../packages/sipi/startup_waves_document_v16
```
