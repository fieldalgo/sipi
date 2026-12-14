# 설치 런타임 파일 snapshot

[English](ARTIFACTS.md)

`sipi._workbench.artifacts.capture_installed_artifacts()`는 실제 설치된 SIPI,
galerkin, meshine, NumPy, SciPy, Shapely, array-api-compat 파일의 목록을 수집한다.
정규 `manifest_text`와, 기록과 호환되는 `kind=runtime`인 `artifacts` 선언을
반환한다. 계산 UI를 바꾸거나 결과를 연결하거나 파일을 쓰지는 않는다. 브라우저와
frozen 실행 파일의 출처에는 별도 호스트 경로가 필요하며, 이 helper에는 검사할 수
있는 설치본이 필요하다.

각 `sipi.installed-component/1` manifest는 component/version,
`policy=distribution-files/1`, 상대 import 경로, 정렬한 파일 행(`path`, byte 수,
실제 SHA-256)을 담는다. 이 manifest를 키 정렬·compact·non-ASCII를 escape하지 않는
UTF-8 정규 JSON으로 만든 SHA-256이 선언 digest다. 이를 감싸는
`sipi.installed-runtime/1`에는 참고용 Python 버전, OS, machine이 들어 있다.
이 런타임 표시는 바이너리 식별값이 아니며 component digest도 아니다.

선택 정책은 배포물 파일 목록을 사용하며 bytecode, `__pycache__`, 설치 관리 파일
(dist-info 안의 `RECORD`, `INSTALLER`, `REQUESTED`, `direct_url.json`), 경로가
배포물 root 밖에 있는 script를 제외한다. 포함한 metadata, license, Python 파일,
등록된 데이터, 번들 native library는 실제 byte로 해시한다. 절대/비정상/중복 경로,
누락 파일, 소스가 가린 import, 등록되지 않은 package module은 거부한다.
package 탐색은 `.py`, `.so`, `.pyd`, `.dll`, `.dylib`를 검사하며, 등록되지 않은
모든 데이터 파일이나 외부에서 불러온 library를 찾는다고 주장하지는 않는다.

기본 한도는 배포물 목록 항목 20000개(제외 항목 포함), import한 package당 탐색 경로
20000개, 포함 파일 전체 512 MiB다. 두 한도 모두 양의 정수여야 한다. 해시는 파일을
stream으로 읽으며 각 읽기 전후에 크기와 파일 식별값/timestamp를 검사한다. 이로써
관찰된 동시 변경을 감지하지만 원자적 filesystem snapshot이나 메모리에 로드된 내용의
인증은 아니다.

이것은 실제 파일 식별값이며 **원본 wheel 해시가 아니고**, 서명, 독립 출처 감사,
물리 정확도 근거, Python/OS library 전체 목록도 아니다. 기록 metadata는
`host-declared`로 남는다. 앞으로 만들 기록과 함께 원문 manifest를 보관해야 digest의
범위를 검토할 수 있다.

소스 checkout 밖에서, 빌드한 wheel로 실행한다.

```python
import json
from sipi._workbench.artifacts import capture_installed_artifacts

snapshot = capture_installed_artifacts()
manifest = json.loads(snapshot['manifest_text'])
assert len(manifest['components']) == len(snapshot['artifacts']) == 7
assert {row['kind'] for row in snapshot['artifacts']} == {'runtime'}
```

[프로젝트 기록](PROJECTS.ko.md) · [English](ARTIFACTS.md)
