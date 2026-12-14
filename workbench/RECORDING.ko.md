# 설치 native workbench의 계산 기록 생성

[English](RECORDING.md)

`saved-record`는 저장 입력 원문 `text`와 선택 사항인 완전한 `controls`를 받으며,
[saved-receipt](RECEIPTS.ko.md)와 같은 허용 규칙을 적용한다. 입력 200 KiB, compact
인코딩 요청 256 KiB, 평가 최대 128회다. 호출자가 준 실행 ID, 배포물 선언, 기타 옵션은
거부한다. 기존 분석 작업과 영수증 작업은 응답과 수치 동작이 그대로다.

이 작업에는 검사할 수 있는 설치 SIPI wheel 안에 현재 recording helper가 있어야 한다.
[실제 설치 파일 목록](ARTIFACTS.ko.md)을 수집하고, 불변 요청을 한 번 실행한 뒤, 목록을
다시 수집한다. 두 snapshot이 다르면 기록 생성을 거부한다. 누락된 metadata, 소스가 가린
import, 일치하지 않는 helper는 계산 전에 거부한다. 일반 솔버 예외는 오류로 남으며,
실패한 목표와 완료되지 않은 연구의 영수증은 원래 이력을 유지한다.

응답에는 `engine`, 원문 `record_text`, 원문 `runtime_manifest_text`가 들어 있다.
기록에는 UUID 기반의 새 실행 ID가 있으며, 입력·영수증·선언을 포함해 200 KiB로
제한된다. 너무 큰 출력은 잘라내지 않고 거부한다. 별도의 manifest는 요청/프로젝트
한도를 넘을 수 있다. 이것은 출처 근거이지 또 하나의 프로젝트 입력이 아니다. 내보낼 때
두 원문 문자열을 모두 보존한다. 기록을 `project-attach`에 보내기 전에 기록의 숫자를
파싱/재직렬화하지 않는다. 프로젝트 합계 크기와 명시적 선택 규칙은 그대로 적용된다.

파일 비교는 원자적 filesystem snapshot, 메모리에 로드된 내용의 인증, 원본 wheel 식별,
물리 정확도 주장이 아니다. 선언은 `host-declared`로 남는다. 고유 실행 ID가 취소나 늦은
응답 검사를 대신하지 않는다. 파일을 쓰지 않으며, 이 작업은 프로젝트 결과를 선택하지
않는다.

브라우저는 별도의 [배포 원본 출처 경로](BROWSER_RECORDING.ko.md)를 사용하고, Windows
단일 EXE 후보는 [풀린 번들 provider](FROZEN_RECORDING.ko.md)를 사용한다. host마다 자체
수락 근거가 필요하다. 기존 계산은 그대로 쓸 수 있다. [프로젝트 이력](PROJECTS.ko.md)이
저장 분석 화면에서 이 전달 작업들을 연결한다.

## 저장 분석 화면에서 실행 기록 보관

**Saved analysis**를 열고 입력을 불러온 뒤 해당하는 선로 진단을 고른다.
**Run and keep record**는 그 설정을 한 번 실행한다. **Run analysis**와 같은 결과를
보여 주고 **Save execution record**와 **Save environment**를 활성화한다. 입력을
고치거나 닫기 전에 두 파일을 모두 내려받는다. 디스크나 클라우드 자동 저장은 없다.
기록은 원문 입력 텍스트, 완전한 실행 제어값, 실패/불완전 이력을 보존한다. 환경 파일은
위에서 설명한 host-declared 설치 payload 또는 브라우저 배포 원본을 식별한다.

두 다운로드는 기록 digest에 쓰인 숫자 표기를 포함해 반환된 원문 문자열을 그대로
보존한다. **Save result**는 여전히 일반 결과 내보내기이며 실행 기록을 대신하지 않는다.
기록한 실행을 반복하면 입력과 결과가 같아도 다른 실행 ID가 생긴다. 입력이나 진단 설정을
바꾸거나, 다른 작업을 시작하거나, 취소하거나, 닫으면 기록 내보내기가 해제된다. 늦게
끝난 결과는 이를 되살리지 못한다.

기록은 검사할 수 있는 설치 wheel과 검토한 staged 브라우저 runtime에서 지원한다.
Windows 후보에는 별도의 번들 provider와 실제 빌드 수락 관문이 있다. 파일 목록
provider가 없는 소스 전용 launcher는 기록할 수 없으며, 일반 **Run analysis**는 그대로
쓸 수 있다. 저장 분석의 [프로젝트 흐름](PROJECTS.ko.md)은 기록한 실행을 보관하고 선택할
수 있다. 개별 기록 파일 가져오기와 자동 수치 비교는 별도 작업으로 남는다.

실제 화면/다운로드 수락 검사: `SIPI_PYTHON`을 빌드한 wheel 환경으로 지정하고
`node workbench/tests/record-ui-browser.mjs OUTPUT`을 실행한다. Worker 수락 검사에는
staged web 디렉터리를 두 번째 인자로 더한다.

빌드한 wheel로 다음 예제를 checkout 밖에서 실행한다.

```python
from sipi import LumpedNetworkDocument
from sipi.project import SavedProject
from sipi._workbench.engine import execute

text = LumpedNetworkDocument([0, 1e9], resistance=10).dumps()
project = execute(dict(action='project-create', text=text, project_id='example',
    design_id='a', title='Recorded calculation', label='A'))
result = execute(dict(action='saved-record', text=text))
updated = execute(dict(action='project-attach', project_text=project['project_text'],
    design_id='a', record_text=result['record_text'], select=True))
current = SavedProject.loads(updated['project_text']).current_record('a')
assert current.dumps() == result['record_text']
assert current.receipt['execution']['status'] == 'complete'
```

## 해상도 계산의 부분 실패 보존

지원하는 해상도 계산이 부분 결과를 만든 뒤 실패하면, 공유 recording helper는
`sipi.execution-record/2`를 명시적으로 사용한다. 원래 영수증, 실패 상세, 완료한 평가를
보존하며, 기록을 다시 열거나 첨부해도 다시 계산하지 않는다. 적응 예산 소진도 같은
경로를 쓴다. 완료되었지만 수락되지 않은 수치 비교는 여전히 완료된 계산이며 예외가
아니다.

complete/incomplete 결과와 결과가 null인 실패 영수증은 version1을 유지한다. 코어 기록
검증기는 여전히 지원하지 않는 부분 결과 출처나 잘못된 실패 metadata를 거부한다. 버전
선택은 200KiB 기록 한도, 출처 검사, 취소 규칙을 완화하지 않으며, 어떤 출력도 잘라내지
않는다. native, browser-source, frozen-bundle provider가 이 helper를 공유하지만,
단위/native 설치 검사가 새 브라우저나 Windows 빌드를 입증하지는 않는다.
