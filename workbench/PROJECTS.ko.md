# 프로젝트 전달 계약

[English](PROJECTS.md)

desktop/Worker의 내부 adapter는 계산이나 파일 쓰기 없이 기존
[SavedProject](../docs/locales/ko/pages/packages/sipi/project.md) 형식을 변환한다.
[입력 프로젝트 화면](README.ko.md#ab-단면-입력을-프로젝트로-유지하기)은 입력 동작을
사용한다. **Saved analysis**는 아래 설명처럼 같은 계약을 프로젝트 입력, 기록한 실행,
명시적 이력 선택에 사용한다. 엔진이 받아들이는 입력이라고 해서 그 입력을 편집할 폼이
있다는 뜻은 아니다.

| 동작 | `action` 외 필수 키 | 선택 키 |
|---|---|---|
| `project-create` | `text`, `project_id`, `design_id`, `title`, `label` | `controls` |
| `project-open` | `project_text` | 없음 |
| `project-duplicate` | `project_text`, `source_id`, `design_id`, `label` | 없음 |
| `project-update` | `project_text`, `design_id`, `text` | `controls`, `label` |
| `project-attach` | `project_text`, `design_id`, `record_text`, `select` | 없음 |
| `project-select` | `project_text`, `design_id`, `run_id` | 없음 |
| `project-remove-record` | `project_text`, `design_id`, `run_id` | 없음 |
| `project-record` | `project_text`, `design_id`, `run_id` | 없음 |

`text`는 원문 엔진 입력 JSON이고, `project_text`와 `record_text`는 원문 프로젝트
JSON과 실행 기록 JSON이다. 누락되었거나 알 수 없는 옵션, 그 원문들 안의 중복 키,
지원하지 않는 버전, 잘못된 값, 일치하지 않는 프로젝트 digest는 거부한다. 응답에는
`engine`(기존 버전/빌드 정보)과 정규 `project_text`가 들어 있다. 이 작업은 배포물 인증을
더하지 않으며 결과 기록을 지어내지도 않는다. 읽기 전용 `project-record`의 응답에는
대신 `engine`, 원문 `record_text`, boolean인 `selected`와 `matches_current`가 들어
있으며, 대체 프로젝트는 반환하지 않는다.

인코딩한 UTF-8 요청은 256 KiB로 제한된다. 새 입력 텍스트, 들어오는 프로젝트 텍스트,
들어오는 기록 텍스트, 정규 출력 프로젝트는 각각 200 KiB로 제한된다. adapter는 크기
검사에 non-ASCII를 escape하지 않는 compact JSON을 쓰며, native HTTP 호스트는 추가
escape/공백을 포함해 실제로 받은 본문도 제한한다. 한도를 넘는 증가는 잘라내거나 기록을
자동으로 삭제하지 않고 거부한다. 오류가 나면 호스트는 이전 snapshot을 유지해야 한다.
코어 API의 더 큰 설정 가능 한도는 이와 별개다.

`controls`를 지정하면 정확히 `max_input_bytes`, `max_evaluations`, `diagnostics`만
있어야 하며 기존 실행 요청 검증을 적용한다. 생성 기본값은 204800 바이트, 평가 128회,
진단 없음이다. 수정할 때 생략하면 현재 controls를 유지한다. 준비 단계가 모델별 계산
예산을 허용하거나 수렴을 보증하지는 않는다.

복제는 현재 입력/controls를 빈 이력과 함께 새 ID로 복사하며, 다른 설계는 유지한다.
입력/controls의 의미가 바뀌는 수정은 선택을 해제하지만 모든 이력을 유지한다. 서식만
바뀌는 수정은 선택과 새로운 정확한 원문을 유지한다. 열기는 검증된 기록과 명시적 선택을
보존한다.

`project-attach`는 기존 기록과 필수 boolean `select`를 받는다. 실행 ID는 프로젝트
전체에서 고유해야 한다. `select=true`이면 기록의 입력과 controls가 현재 설계와 같아야
한다. `false`이면 현재 선택을 바꾸지 않고 과거 요청을 이력으로 남길 수 있다.
`project-select`는 일치하는 기존 실행을 선택하거나, `run_id=null`이면 선택을 해제한다.
`project-remove-record`는 기존 실행을 제거하고 필요하면 선택을 해제한다. 없는
설계/실행, 오래된 선택, 변조, 지나친 결합 크기 증가는 오류이며, 원래 snapshot은 바뀌지
않는다. 어떤 동작도 최신 결과를 자동으로 고르지 않으며, 응답이 활성 호출에 속한다고
보증하지 않는다.

`project-record`는 실행·선택·변경 없이 지정한 기존 실행을 읽는다. 들어온 프로젝트
전체를 먼저 검증한 뒤, Python이 직렬화한 기록 텍스트를 숫자 표기와 digest가 그대로인
채로 반환한다. 과거 입력/controls도 읽을 수 있다. `matches_current=false`는 그것이
현재 설계의 결과가 아니라 이력임을 표시한다. 서식만 바뀐 입력은 의미상 일치를 바꾸지
않는다. `selected`는 기존의 명시적 선택을 알려 준다. 일치한다는 이유만으로 실행이
선택되지는 않는다. 기록의 host-declared 배포물 metadata로부터 runtime manifest를
지어내거나 재구성하지 않는다.

JavaScript를 거칠 때 직렬화된 원래 기록 텍스트를 전달한다. 숫자를 파싱하고 다시
직렬화하면 content digest가 바뀔 수 있다. 배포물 선언은 `host-declared`로 남으며,
기록을 붙인다고 그 출처를 감사하거나 인증하지 않는다. 호출 ID, 늦은 응답 처리, 실행,
실제 배포물 근거, 파일 게시는 호스트의 일로 남는다. 폼 42종의 입력 프로젝트 화면은 새로
기록한 결과를 붙이지 않는다. 그 흐름에는 **Saved analysis**를 쓴다.

## 분석 변형과 실행 이력 보관

**Saved analysis**에서 저장 입력을 불러오고 **Start project from input**을 고른다.
설계 이름을 정하고, 원문 JSON이나 선택 진단을 고치고, **Duplicate current input**으로
다른 변형을 만든다. 복제는 현재 입력과 controls를 빈 이력과 함께 복사한다. 설계를
바꾸면 먼저 현재 편집을 검증해 저장한 뒤 다른 입력과 진단을 복원한다. 입력이 잘못되면
현재 프로젝트와 설계를 유지한다. **Save project**는 원문 전체인
`sipi-analysis-project.json`을 내려받고, **Open project**는 현재 작업 공간을 바꾸기
전에 파일을 검증한다. 두 동작 모두 업로드하거나 파일을 자동으로 쓰지 않는다.

활성 프로젝트에서 **Run and keep record**는 현재 입력과 controls를 한 번 실행한 뒤, 그
실행을 설계에 붙이고 명시적으로 선택한다. 실패한 목표와 완료되지 않은 연구도 원래
상태의 기록으로 남는다. 결합된 프로젝트가 한도를 넘게 되면 이전 프로젝트를 유지하고,
새 단독 실행 기록은 분명한 오류와 함께 내려받을 수 있게 남는다. 일반 **Run analysis**는
이력을 만들지 않는다. 프로젝트 안에서는 기록 실행과 같은 저장된 바이트/평가 controls와
선택 진단을 사용한다. 가져온 controls는 보존된다. workbench의 128회 평가 한도를 넘는
예산은 열고 저장할 수 있지만, 실행은 몰래 줄이지 않고 거부한다.

**Project history**에서 실행을 고른 뒤 **View saved run**을 누른다. 다시 계산하거나,
선택하거나, 편집 중인 입력을 바꾸지 않고 원문 기록을 읽는다. 화면은 선택된 요청,
일치하지만 선택되지 않은 요청, 과거 요청을 구분하며, 저장하지 않은 편집은 명시적으로
표시한다. **Select as current**는 기록이 검증된 현재 입력과 controls와 일치해야 한다.
**Clear selection**은 모든 이력을 유지한다. **Remove from project**는 고른 실행을
제거하고 필요하면 선택을 해제한다. 이런 변경을 남기려면 프로젝트 파일을 저장한다.

입력/controls 편집은 과거 기록을 유지하며, 다음 검증된 프로젝트 갱신에서 맞지 않는
선택을 해제한다. 서식만으로는 의미상 일치가 바뀌지 않는다. 프로젝트 텍스트와 기록
텍스트는 digest에 쓰이는 숫자를 JavaScript로 재직렬화하지 않고 전달하고 내려받는다.
열람한 기록은 내보낼 수 있지만, 별도의 runtime manifest는 프로젝트 안에 없다. 그래서
이력만 볼 때는 **Save environment**를 쓸 수 없다. 나중에 환경 파일이 필요하면 새로 기록한
실행 직후에 저장한다. 이력을 보는 동안 일반 결과 내보내기는 비활성화되며, 원문 기록을
내보낸다.

취소된 작업, 늦은 파일 읽기, 늦은 첨부 응답은 현재 프로젝트를 바꾸거나 오래된 실행을
덧붙이지 못한다. UI 편집은 필요한 프로젝트 변환이 모두 성공한 뒤에만 확정된다. 프로젝트
한도는 그대로 200 KiB이고 인코딩한 요청은 256 KiB다. 잘라내거나 오래된 실행을 자동으로
삭제하지 않는다. 개별 기록 파일 가져오기, 자동 수치 비교, 환경 manifest 보관소는 이
화면에 포함되지 않는다.

실제 브라우저 수락 검사는 `SIPI_PYTHON`이 빌드한 wheel 환경을 가리키게 하고
`node workbench/tests/project-history-browser.mjs OUTPUT`을 실행하는 것이다. 두 번째
인자로 staged 브라우저 디렉터리를 주면 Worker 경로를 시험한다.

빌드한 개발 wheel로 전계 계산 없이 A/B snapshot을 만드는 예제:

```python
import json
from sipi.template_document import TemplateSectionDocument
from sipi._workbench.engine import execute

design = TemplateSectionDocument('stripline',
    dict(width=.0005, plane_spacing=.001, eps_r=4))
created = execute(dict(action='project-create', text=design.dumps(),
    project_id='example', design_id='a', title='Width study', label='A'))
copied = execute(dict(action='project-duplicate', project_text=created['project_text'],
    source_id='a', design_id='b', label='B'))
variant = TemplateSectionDocument('stripline',
    dict(width=.0006, plane_spacing=.001, eps_r=4), mesh=design.cross_section.mesh_options)
updated = execute(dict(action='project-update', project_text=copied['project_text'],
    design_id='b', text=variant.dumps()))
opened = execute(dict(action='project-open', project_text=updated['project_text']))
assert opened['project_text'] == updated['project_text']
assert len(json.loads(opened['project_text'])['designs']) == 2
cleared = execute(dict(action='project-select', project_text=opened['project_text'],
    design_id='a', run_id=None))
assert cleared['project_text'] == opened['project_text']
```

adapter/HTTP 수락 검사와 실제 브라우저/플랫폼 수락 검사는 별개의 검사다. 현재 사용
흐름과 한도는 [workbench 안내](README.ko.md)를 참고한다.

파싱한 숫자 값을 다시 보내지 않고 실제 설치 기록을 읽는 예제:

```python
from sipi import LumpedNetworkDocument
from sipi._workbench.engine import execute

text = LumpedNetworkDocument([0, 1e9], resistance=10).dumps()
created = execute(dict(action='project-create', text=text, project_id='records',
    design_id='a', title='Recorded analysis', label='A'))
recorded = execute(dict(action='saved-record', text=text))
import json
run_id = json.loads(recorded['record_text'])['run_id']
attached = execute(dict(action='project-attach', project_text=created['project_text'],
    design_id='a', record_text=recorded['record_text'], select=True))
read = execute(dict(action='project-record', project_text=attached['project_text'],
    design_id='a', run_id=run_id))
assert read['record_text'] == recorded['record_text']
assert read['selected'] and read['matches_current']
```
