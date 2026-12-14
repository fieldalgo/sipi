# 전송선 네트워크 검증

[English](../../../../../packages/sipi/network_validation.md)

[계약](network.md)

판정 기준은 구현 전에 정했습니다. 이 검사는 주어진 RLGC의 전파를 검증하며, 구리·재료 추출이나
FEM 정확도를 검증하지 않습니다. 기존 단면의 정확도·메시 수렴 기준은 바뀌지 않습니다.

| 시험 | 기준 |
|---|---|
| 정합 무손실 선로, 음의 전파 위상, DC 직렬 R, 길이 0 | S 절대 오차 <=1e-10 |
| 스칼라 손실/부정합 선로와 독립적으로 작성한 ABCD 식 | S 절대 오차 <=1e-10 |
| 무손실 유니터리 S, 상반 S, 수동 특이값 | 오차/초과 <=1e-10 |
| 대칭 결합 선로와 독립 odd/even ABCD | S 절대 오차 <=1e-10 |
| 교환하지 않는 비대칭 2도체 행렬, 비결합 3도체 포트 대응 | 같은 항등식과 절대 1e-10 |
| 정합 alpha*length=4000 | 유한 출력, S 절댓값 <=1e-10 |
| scikit-rf DistributedCircuit 단일 선로와 odd/even 선로, se2gmm | S 절대 차이 <=1e-10 |
| Touchstone 2.0 독립 판독기, 일부러 비상반으로 만든 2/4포트 표본 | 절대 1e-14와 정확히 같은 주파수 |
| 기준 변경: 복소 부하, 이상 통과, 개방/단락, 항등/왕복, 상반성/수동성 | 절대 오차/초과 <=1e-12 |
| 기준 변경과 scikit-rf 2.2.0 비교, 1/2/4포트, 스칼라/포트별 기준, 비상반 표본과 손실 선로 | S 절대 차이 <=1e-10 |

`tests/sipi/test_line_network.py`는 해석적 검사, 실제 손실 스트립라인 추출 연결, 엄격한 입력
검증, 스냅숏을 다룹니다. `tests/sipi/test_crosscheck_skrf_network.py`는 `sipi[test]` extra의
scikit-rf **2.2.0**을 지연 import해 실행합니다. 필수 CI에서는 이것이 없으면 실패합니다. SIPI는 이를
import하거나 번들하지 않습니다. [라이선스 목록](../../../../../third-party.ko.md)에 정확한 버전,
소스 라이선스, 시험 전용 의존성을 기록합니다.

로컬 Linux 관측(2026-10-30): Python 3.12.14, NumPy 2.5.4, SciPy 1.18.1, scikit-rf 2.2.0,
pandas 3.0.3. 네트워크 시험 36개가 통과했습니다. 최대 차이: 단일 선로 S 1.53e-11, odd/even S
1.83e-14, 혼합 변환 2.49e-16. 분리된 기준 환경은 수치 핀을 바꾸지 않고 wheel에서 약 2.2 s 만에
설치되었고 의존성 검사를 통과했습니다. import를 포함한 기준 시험 3개는 0.67 s 동안 실행되었고
최대 RSS는 66.3 MiB였습니다. 이 값은 한 컴퓨터에서의 관측입니다. 이미 있던 별도의 개발 환경은
불완전하므로(`simcase` 없음) 그 환경의 의존성 검사는 통과로 보고하지 않습니다.

설정된 검증 환경에서 저장소 루트를 기준으로 다음과 같이 재현합니다.

```bash
OPENPHYSICS_REQUIRE_CROSSCHECK=1 OPENBLAS_NUM_THREADS=1 \
  python -m pytest -q tests/sipi/test_line_network.py tests/sipi/test_crosscheck_skrf_network.py
```

출력되는 crosscheck 기록은 같은 RLGC 입력에 대한 알고리즘 비교를 해석적 판정과 구분합니다.
저장된 기준값이나 golden 값은 다시 만들지 않습니다. R/G가 0인 DC는 해석적으로 검사해 기준 도구의
0/0 특성 임피던스를 피합니다. 고주파 분산, 풀웨이브(full-wave) 해석, 표피 효과, 거칠기, 측정 시편,
브라우저, Windows 앱 검증을 뜻하지 않습니다.

`tests/sipi/test_renormalization.py`는 명시적인 양의 실수 기준 변경, 메타데이터/불변성, 특이하거나
잘못된 입력의 엄격한 거절을 검증합니다. 시험 전용으로 지연 호출하는 `scikit-rf`는 별도의
`s-renormalization-*` 기록을 남깁니다. 이 비교는 같은 S 배열의 파동 정규화에 관한 것이며, 선로의
물리적 정확도나 외부 측정의 타당성에 관한 것이 아닙니다.
