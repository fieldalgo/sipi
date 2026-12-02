# 저장 문서의 JSON Schema

[English](../../../../../packages/sipi/json_schemas.md)

`schemas/`에는 `sipi.execution.saved_schemas()`가 등록한 모든 저장 문서 버전마다 JSON Schema(draft 2020-12)가
하나씩 `schemas/<이름>/<버전>.schema.json`으로 있습니다(예: `sipi.quasistatic-line/1`은
`schemas/quasistatic-line/1.schema.json`). `schemas/document.schema.json`은 등록된 모든 문서를 받고 `schema`
필드로 버전별 스키마를 고릅니다. 웹 페이지나 다른 도구가 파일을 SIPI에 보내기 전에 형태를 확인할 때 씁니다.

각 스키마가 확인하는 것:

- 값이 객체이고 `schema`가 정확히 그 버전 이름인지;
- 최상위 필드 이름: 필수 필드가 모두 있고 모르는 필드가 없는지.

값의 타입·범위·단위·배열 모양, 중첩 객체(quasistatic line의 `section` 같은 중첩 문서 포함), 주파수 엄격 증가나
기하 일치 같은 필드 간 규칙은 확인하지 **않습니다**. 이것들은 엔진이 확인하며 엔진이 최종 권한입니다:
`sipi.execution.normalize_saved(text)`가 문서를 받거나 `ValueError`를 냅니다. 스키마가 받은 문서도 엔진이 거부할
수 있지만, 엔진이 받는 문서를 스키마가 거부하지는 않습니다(아래 시험).

파일은 손으로 쓰지 않고 생성합니다. `tools/json_schemas.py`가 각 버전의 레지스트리 표본(시험이 이미 모든 등록
버전에 요구하는 표본, 그리고 표본 하나로 그 버전의 선택 필드를 다 쓸 수 없을 때
`tests/sipi/test_execution.schema_samples()`의 필드 범위 표본)을 엔진의 `from_dict`로 읽으면서 문서 전체에 대한 필드 검사를 기록하고, 다시 엔진에
묻습니다: 표본에서 그 필드를 빼면 엔진이 거부할 때만 필수로, 모르는 필드를 엔진이 거부할 때만 닫힌 객체로
적습니다. 예를 들어 `sipi.transmission-line/9`는 엔진이 기본값을 채우므로 `recovery`를 생략할 수 있습니다.

```sh
PYTHONPATH=src python tools/json_schemas.py          # schemas/ 다시 생성
PYTHONPATH=src python tools/json_schemas.py --check  # 다르면 종료 코드 1
```

저장 버전을 추가하거나 바꾸면 다시 생성하세요. `schemas/`가 맞을 때까지 시험이 실패합니다.

`tools/tests/test_json_schemas.py`는 생성기가 쓰는 키워드만 평가하는 작은 내장 검사기로(JSON Schema 라이브러리
의존성 없음) 다음을 확인합니다:

- 파일이 최신이고 등록 버전마다 하나씩 있는지;
- 모든 레지스트리 표본, 그 안에 중첩된 문서, 저장소 JSON fixture의 모든 SIPI 문서가 자기 스키마와
  `document.schema.json`을 통과하는지;
- 모든 버전에서 모르는 필드, 등록되지 않은 `schema` 이름, 객체가 아닌 값, 필수 필드 하나씩 빠진 문서를 엔진과
  스키마가 모두 거부하는지;
- 아래의 느슨한 경우는 엔진이 거부하고 스키마는 받는지.

스키마가 엔진보다 느슨한 곳:

| 경우 | `sipi.quasistatic-line/1`의 예 |
|---|---|
| 값 타입 | 문자열로 준 `frequency_hz` |
| 범위 | 음수 `length_m` |
| 중첩 객체 필드 | `section` 안의 모르는 필드 |
| 중첩 문서 버전 | 등록되지 않은 `section.schema` 버전 |
| 필드 간 규칙 | 감소하는 `frequency_hz` |

각 파일의 `$id`는 main 브랜치의 주소(`https://raw.githubusercontent.com/fieldalgo/sipi/main/schemas/...`)이고,
색인은 버전별 파일을 상대 경로로 참조합니다.
