# 격리된 메시 후보 진단

[English](README.md)

이 비배포 개발 연구는 동결된 manifest 리비전에서 원본 meshine과, scalar 길이 계산
호출 4곳을 바꾼 후보를 비교합니다. 이 연구를 실행해도 `dependencies.json`은 편집하지
않습니다. 현재 제품 기준선은 그 파일에 따로 기록되어 있습니다. 이 과거 manifest나 그
기준값을 더 새로운 의존성 리비전으로 대체하지 마세요.
`manifest.json`은 정확한 공유 커밋, 패키지·시험 파일 해시, 검토할 수 있는 patch, 후보
소스 해시, 입력과 runtime 기준값을 기록합니다.
잘못된 커밋, 바뀐 바이트, 이미 있는 출력 디렉터리는 거부합니다.
검증한 파일만 복사하며 상류 checkout은 편집하지 않습니다.

후보는 `_treated_apices`와 `_lattice_point`의 scalar 2D 길이에 `math.hypot`을
사용합니다. 이전에 관측된 `numpy.linalg.norm`의 1 ULP 차이가 작은각 격자점과 이후
세분을 바꿨습니다. 후보는 점을 반올림하거나 수치 기준을 바꾸지 않습니다. 이 문제는
직사각형 PCB 도체 세분 실패와는 별개입니다.

## 실행

manifest의 정확한 커밋을 checkout한 것을 사용해 새 사본을 준비합니다.

```sh
python tools/mesh_diagnostics/run.py prepare UPSTREAM_CHECKOUT ORIGINAL_COPY original
python tools/mesh_diagnostics/run.py prepare UPSTREAM_CHECKOUT CANDIDATE_COPY candidate
```

`COPY/packages/meshine`에서 meshine을 빌드합니다. 빌드하는 동안
`OPENPHYSICS_DOCS_REF`를 manifest 커밋으로, `GIT_CEILING_DIRECTORIES`를 사본
디렉터리의 절대경로로 지정해 문서 링크가 상류 패키지 경로를 쓰게 합니다. Apache-2.0
LICENSE/NOTICE를 보존하세요. 다른 공유 wheel은 바꾸지 않은 상류 checkout에서, SIPI는
자체의 독립 checkout에서 빌드합니다. 각 변형을 별도 환경에 설치하고
`tools/verify_install.py`로 정확한 wheel payload를 검사한 뒤 `PYTHONPATH`를 비웁니다.
패키지 버전만으로는 후보 빌드를 식별할 수 없습니다.

복사한 `tests/meshine` 디렉터리에서 manifest에 적힌 바꾸지 않은 2D 시험 파일 6개를
실행한 뒤, 대응하는 설치 환경으로 probe를 실행합니다. BLAS/OpenMP thread는 하나로
설정하고 새 출력 경로를 사용하세요.

```sh
python tools/mesh_diagnostics/run.py probe original ORIGINAL_REPORT
python tools/mesh_diagnostics/run.py probe candidate CANDIDATE_REPORT
```

`Mesh candidate diagnostics` workflow는 Linux, macOS, Windows에서 원본·후보를 별도
job으로 나누어 이 검사를 자동화합니다. 정확한 SIPI commit/tree, 공유 커밋, 소스·wheel
해시와 라이브러리 버전을 기록합니다. NumPy 2.5.4, SciPy 1.18.1, Shapely 2.2.0을
사용하고, 기존 wheel 의존성을 설치하며, 패키지·실행 파일·웹사이트는 게시하지 않습니다.
도구 회귀 시험은 `python -m pytest -q tools/tests`로 실행합니다.

이 개발 도구에는 `threadpoolctl==3.6.0`을 설치합니다. 그 BSD-3-Clause 라이선스는
재배포할 때 저작권 표시, 조건과 면책 조항을 유지하도록 요구하고 저작권자의 이름으로
보증·추천하는 것을 금지합니다. 검토한 패키지에는 번들된 native 라이브러리가 없으며 그
라이선스는 설치된 wheel에 남아 있습니다. 진단·CI 의존성이며 SIPI runtime이나 EXE
의존성은 아닙니다.
`environment.json`은 NumPy runtime CPU 기능과 실제로 쓰인 BLAS 라이브러리, 버전,
아키텍처 선택과 thread 수를 기록합니다. 관측은 CPU 선택, 부동소수점 모드나 thread
제한을 설정하지 않습니다.

## 근거 해석

원래 저장 연구 입력 9개(각각 폭 표본 2개)와 원래 쌍 도체 coarse/fine 메시로 20회
풀이합니다. 완료한 사례는 다음 사례 전에 저장합니다. 오류가 나면 완료한 이름, 진행 중인
입력과 부분 trace를 남깁니다. JSON/NPZ는 배타적으로 생성하므로 다시 실행해도 실패
기록을 덮어쓸 수 없습니다. 관측 hook은 성공하든 실패하든 원래대로 복원됩니다. 새 단일
프로세스 probe를 사용하세요. 관측기는 thread-safe하지 않으므로 애플리케이션 안에서
실행하면 안 됩니다.

`reference.json`은 정확한 소스 리비전·환경과 함께 native 임피던스 관측값 18개를
보존합니다. 모든 임피던스는 기존 runtime 상대 한계 **1e-9**를 만족해야 합니다. 이는
재현성 검사이지 독립적인 물리 정확도가 아닙니다. 20회 풀이를 모두 기록한 뒤 비교하며,
실패하면 `comparison.json`, `failure.json`을 쓰고 실패 종료 코드를 반환합니다.
이 비교를 통과시키려고 기준값을 다시 만들거나 형상을 바꾸지 마세요.

각 사례는 실제 Domain.build의 점·선분·영역, 첫 Delaunay 점·simplex, 이후 호출의
해시·shape, triangle-data 해시, 처리한 꼭짓점(treated-apex) 단위, 최종 메시 식별값과
C/C0/C_loss/L을 기록합니다. 도체 NPZ snapshot 두 개에는 실제 진공 표면 전류 입력이
들어 있으며 `numpy.load(path, allow_pickle=False)`로 읽습니다. 행렬 성분과 도체
계수는 관측값이며 원래의 수치·수렴 기준을 대체하지 않습니다.

첫 triangle-data 호출은 점, 삼각형 인덱스, 출력 배열 4개와 Delaunay 반복 번호도
보존합니다. 정확히 이 배열로 `_triangle_data`를 재생하면 연산 차이와 서로 다른
삼각분할을 분리할 수 있습니다. 관측기는 세분에 반환하는 배열을 바꾸지 않습니다.
다음 두 Delaunay 호출과 두 번째 triangle-data 호출도 크기가 제한된 `snapshot` 배열을
보존합니다. 그 해시는 원래 행에 남아 있습니다. `compare.py`의
`delaunay_snapshot(record, index)` 또는 `triangle_snapshot(record, index)`로 검증해
읽으세요. 옛 기록에 snapshot이 없으면 `None`을 반환하며, 빈 비교를 성공으로 돌려주지
않습니다.

전계 풀이를 다시 실행하지 않고 내려받은 두 probe 디렉터리를 비교합니다.

```sh
python tools/mesh_diagnostics/compare.py LEFT_PROBE RIGHT_PROBE NEW_REPORT.json
```

비교는 저장된 배열 해시를 확인하고, 삼각형 순서와 연결성의 차이를 구분하며, 달라진
내부 변을 기록된 binary64 좌표에 대한 정확한 유리수 방향·incircle 술어로 평가합니다.
incircle 행렬식이 0이면 네 꼭짓점이 정확히 같은 원 위에 있다는 뜻이며, 전체
삼각분할의 유효성이나 최종 오차 한계를 보장하지는 않습니다. 좌표가 바뀌면 같은 절점
인덱스로 취급하지 않고 보고합니다. 양쪽 trace에 첫 triangle-data 배열이 있으면 전체
입력 배열이 같을 때만 출력 차이를 측정합니다. 옛 trace는 이 배열이 없다고 명시적으로
보고합니다. 보고서는 배타적으로 생성합니다.

`21624a9`의 진단 run `43549799850`에서 job 6개 모두 원래 메시 시험 265개를
통과했습니다. Windows 원본·후보와 Linux 후보는 임피던스 비교 18개를 통과했습니다.
Linux 원본은 1개가 실패했고, macOS 원본과 후보는 유지한 1e-9 한계에서 각각 18개 모두
실패했습니다. 후보의 Linux/macOS trace에서 초기 점 집합 20개는 모두 같았습니다. 초기
삼각분할 6개는 연결성이 달랐고, 양쪽에서 달라진 내부 변 32개는 모두 incircle
행렬식이 정확히 0이었습니다. 나머지 14개 사례는 초기 연결성이 같았으며 이후 갈라지는
원인은 아직 밝혀지지 않았습니다. 이 관측은 후보를 수락하거나 이후 변화 전체를
설명하지 않습니다.

도체의 초기 삼각분할만 기록된 macOS 연결성으로 바꾸고 Linux에서 계속 계산하면 두 메시
크기 모두에서 원래 Linux의 최종 메시와 도체 값이 정확히 재현되었습니다. 따라서 초기
대각선 선택만으로는 최종 플랫폼 차이를 설명할 수 없습니다. macOS의 첫 triangle-data
입력 20개를 모두 Linux에서 재생하면 외심, 반지름과 무게중심이 정확히 같았고, 각도는
최대 4.44e-16 radians 달랐으며 원래의 28도 분류는 같았습니다. 이후 세분 문제는 아직
해결되지 않았습니다.

NumPy 2.5.4와 OpenBLAS 0.3.34.106.0으로 CPU dispatch를 통제한 실험에서 별개의 scalar
길이 불일치를 재현했습니다. 같은 Linux 설치에서 SkylakeX와 Haswell 경로는 유지한
비대칭 unbacked 표본에 대해 98.87655849123043 ohms와 98.87641768741268 ohms를
냈습니다. 격리 후보는 98.87655849123043 ohms와 98.87655849123048 ohms를 냈습니다.
이는 통제된 관측이며, 이전 CI job이 어떤 CPU 경로를 썼는지에 대한 근거가 아니고 macOS
도체 기준 문제도 해결하지 않습니다.

같은 사례와 단계를 비교하세요. 절점 해시가 다르다는 것만으로 물리 오차가 있다고 할 수
없고, 임피던스가 같다고 메시가 같음이 증명되지도 않습니다. 이 연구는 3D 세분, 임의
형상, 재료 자료, 도체 손실이나 실행 파일 배포를 검증하지 않습니다. 원래의 macOS 5%
도체 기준과 보류된 브라우저 실패는 별개로 남습니다. 진단을 통과해도 제품 pin 변경이
허가되거나 UI 후보가 수락되는 것은 아닙니다.

## 정확한 공원점 동률 실험

`ties.canonical_ties(points, triangles)`는 이미 유효한 비제약 삼각분할을 위한
비배포 진단입니다. 정렬된 CCW 삼각형과 flip 횟수를 반환합니다. 좌표는 바뀌지
않습니다. 꼭짓점은 좌표 쌍으로 순위를 매기며, 내부 대각선은 네 binary64 점이
**정확히** 같은 원 위에 있고 사각형이 볼록할 때에만 순위가 더 작은 대안으로
바뀝니다. Fraction 술어에는 근접 문턱값이 없습니다. 모든 flip은 순위를 매긴 변의
다중집합을 줄이므로 flip 순환이 생기지 않습니다. 이 도우미는 전체 영역을 검증하거나
내부 제약을 보존하거나 Delaunay가 아닌 입력을 복구하지 않습니다. 제품 메셔는 이를
호출하지 않으며, 기존 `legacy`나 `stable` 후보 순서 계약도 바꾸지 않습니다.

시험은 직사각형의 순서·배율·평행이동 조합 288가지, 정확한 반지름 5 원 위 정수 좌표
점 12개로 만든 fan 60개, 동률로 취급하면 안 되는 인접 binary64 값, 멱등성, 경계·면적
보존과 잘못된 기록의 거부를 다룹니다. 이는 이 계약들을 확인할 뿐, 일반적인 삼각분할
정확도나 플랫폼 수렴을 확인하지는 않습니다.

유지한 `0a7395d` Linux/macOS 후보 trace에서 처음 세 단계의 쌍 60개 중 58개는 점
집합이 같습니다. 그중 14쌍은 정규화 전 연결성이 다르며, 실험 후에는 58쌍 모두 정렬된
삼각형이 같습니다. 나머지 두 쌍은 좌표가 달라 이 같은 입력 비교에서 제외합니다.

전체 메시 실험은 여전히 별개의 실패입니다. 축에 정렬된 직각삼각형의 외심만 바꾸면
도체 coarse/fine 계수 변화가 0.050451984547489746이 되고 원래 runtime 비교 18개 중
17개가 실패합니다. 이 정확한 동률·순서 개입만 Linux에서 설치한 scalar 길이 후보에
적용하면 coarse/fine 절점은 19,598/75,121개, 도체 계수 변화는 0.05765770656716615가
됩니다. 둘 다 바꾸지 않은 0.05 도체 기준을 넘습니다. 두 번째 실험은 그 호스트에서 두
메시에 약 123초가 걸리며, 이식 가능한 성능 보증은 아닙니다. 어느 실험도 제품 수정이
아니며 원래 실패 기록, fixture나 기준을 대체할 근거도 아닙니다.
