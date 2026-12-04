# SIPI 시작 안내서

[English](../../../../../../packages/sipi/tutorials/README.md)

배선 폭을 바꿀지, 측정 파일을 비교할지, 아이 다이어그램의 경고를 조사할지 먼저 고르세요. 서로 같은 채널이나 단면을 쓰는 예제도 각 페이지에서 필요한 입력을 만들 수 있습니다.

- **처음 계산할 때**는 [마이크로스트립](01-first-microstrip.md)을 계산하고 [메시와 계산 영역](06-reading-accuracy.md)을 바꿔 결과를 확인합니다.
- **이미 측정 파일이 있으면** [Touchstone 읽기](08-touchstone.md)에서 시작해 포트 순서와 기준 임피던스를 확인합니다.
- **아이 다이어그램을 바로 보고 싶으면** [25 Gb/s 예제 재실행](16-saved-eye-documents.md)에서 시작하세요. 직접 채널을 만드는 과정은 [펄스 응답](12-channel-pulse-response.md)으로 이어집니다.
- **전원 평면을 설계하고 있다면** [부하의 DC 전압 강하](../../../../../../power-plane-drop.ko.md)를 확인하세요.

## 첫걸음

| # | 안내서 | 배우는 것 | 실행 시간 |
|---|---|---|---|
| 1 | [첫 배선의 특성 임피던스 계산하기](01-first-microstrip.md) | 개발 wheel 설치, 템플릿으로 단면 만들기, Z0·εeff·지연·C·L 읽기 | 몇 초 |
| 2 | [100 Ω 차동 쌍의 선폭 찾기](02-differential-pair.md) | even/odd·차동 임피던스, 세분 검사가 붙은 범위 제한 선폭 탐색 | 약 15초 |
| 3 | [적층 재료와 손실](03-materials-and-loss.md) | 층별 주파수 의존(인과) 유전체 모델, 금속 손실, R·G·삽입 손실 | 몇 초 |
| 4 | [공차 연구와 수율](04-tolerance-and-yield.md) | 제조 편차 표집, 실패 행 보존, 신뢰 한계가 있는 수율 | 몇 초 |
| 5 | [같은 입력으로 계산하고 실행 기록 읽기](05-saved-inputs-and-receipts.md) | 계산을 JSON으로 저장하고 명령줄에서 실행해 재현하기 | 몇 초 |
| 6 | [결과의 정확도 읽기](06-reading-accuracy.md) | 메시 오차, 상자 절단, v1/v2 기본 상자, 공개된 독립 비교 결과 | 약 6초 |

## 손실과 채널

7–11편은 3편의 선로 모델 위에서 진행합니다.

| # | 안내서 | 배우는 것 | 실행 시간 |
|---|---|---|---|
| 7 | [선로의 S 파라미터와 RLGC](07-line-s-parameters.md) | 선로의 2포트 네트워크, 삽입·반사 손실, 다른 길이에 RLGC 다시 쓰기 | 몇 초 |
| 8 | [Touchstone 파일과 기준 임피던스](08-touchstone.md) | Touchstone 2.0 쓰기·읽기, 네트워크 비교, 포트 재정규화 | 몇 초 |
| 9 | [혼합 모드 S 파라미터와 누화](09-mixed-mode-and-crosstalk.md) | 결합 쌍의 Sdd/Scc/Scd, 종단된 NEXT·FEXT | 몇 초 |
| 10 | [집중 소자와 채널 연결하기](10-cascading-a-channel.md) | 커패시터·선로·패드의 저장 네트워크 조립 | 몇 초 |
| 11 | [주기 시간 응답](11-periodic-response.md) | 고조파에서 표본화한 S 파라미터로 선로를 지나는 클록 파형 | 몇 초 |

## 아이와 신호 품질(실험 기능)

12–18편은 실험 단계의 아이 해석 함수를 씁니다. 결과를 보관하는 지원 방법은 16편의 저장 문서
`sipi.eye/1`입니다.

| # | 안내서 | 배우는 것 | 실행 시간 |
|---|---|---|---|
| 12 | [채널에서 펄스 응답까지](12-channel-pulse-response.md) | 종단 전달 함수, 재표본화, 펄스 응답과 진단 읽는 법 | 약 5초 |
| 13 | [비트 아이와 통계 아이](13-bit-and-statistical-eyes.md) | 비트 아이, 피크 왜곡, BER 지도, 목표 BER의 높이와 폭 | 약 5초 |
| 14 | [FFE, CTLE, DFE로 아이 열기](14-equalization.md) | 송신 FFE, 수신 CTLE, 이상적 DFE 비교 | 약 5초 |
| 15 | [인접 선로의 누화 비교하기](15-crosstalk-aggressors.md) | NEXT·FEXT 공격자, 마이크로스트립과 스트립라인 | 약 9초 |
| 16 | [25 Gb/s 아이 다이어그램 저장·재실행](16-saved-eye-documents.md) | Touchstone 채널을 담은 저장 아이, `sipi run`과 진단 | 약 7초 |
| 17 | [같은 비트율에서 NRZ와 PAM4 비교](17-pam4.md) | 같은 비트율의 NRZ와 PAM4, 준위 불일치 | 약 5초 |
| 18 | [재료 모델과 아이](18-materials-and-the-eye.md) | 일정한 tan δ와 인과 모델: 선행 응답 경고와 아이 | 약 9초 |

모든 길이는 미터이고 결과는 SI 단위(Ω, F/m, H/m, Ω/m, S/m)입니다. 시간은 데스크톱
코어 하나 기준의 참고값이며 보장값이 아닙니다.

[개요](../overview.md)에 모든 기능과 한계가 정리되어 있고, 영어·한국어 용어는
[용어집](../glossary.md)에 있습니다.

```{toctree}
:hidden:
:maxdepth: 1

01-first-microstrip
02-differential-pair
03-materials-and-loss
04-tolerance-and-yield
05-saved-inputs-and-receipts
06-reading-accuracy
07-line-s-parameters
08-touchstone
09-mixed-mode-and-crosstalk
10-cascading-a-channel
11-periodic-response
12-channel-pulse-response
13-bit-and-statistical-eyes
14-equalization
15-crosstalk-aggressors
16-saved-eye-documents
17-pam4
18-materials-and-the-eye
```
