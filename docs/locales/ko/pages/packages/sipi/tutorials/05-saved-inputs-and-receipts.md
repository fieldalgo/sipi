# 5. 입력을 저장하고 `sipi run`으로 재실행하기

[English](../../../../../../packages/sipi/tutorials/05-saved-inputs-and-receipts.md)

<span id="5-저장-입력-sipi-run-영수증"></span>

[안내서](README.md) · 이전: [4. 임피던스 수율 추정](04-tolerance-and-yield.md) ·
다음: [6. 수치 설정 의존성 확인](06-reading-accuracy.md)

선폭 0.35 mm 마이크로스트립을 `microstrip.json`으로 저장하고, 풀이 없이 검증한 뒤
실행하여 `receipt.json`을 만듭니다. 결과와 요청 식별자를 읽고 같은 설치 빌드에서 계산을
반복합니다. 아래 출력 파일 이름을 쓸 수 있도록 새 작업 폴더에서 시작하세요.

버전이 붙은 저장 문서는 단면, 재료와 금속이 있는 선로, 설계 목표, 연구, 회로를 다룹니다.
기본값을 포함한 확정 입력을 보존하므로 같은 설정으로 다시 실행할 수 있습니다. 이 페이지
끝의 설명대로 정확한 소프트웨어 빌드도 입력과 함께 보관하세요.

## 입력 저장

`TemplateSectionDocument`는 템플릿 이름과 매개변수를 저장합니다. 현재 버전
`sipi.template-section/2`는 정해진 상자와 메시도 적으므로, 나중에 바뀔 수 있는 기본값에
기대지 않습니다.

```python
import json
from pathlib import Path
from sipi.template_document import TemplateSectionDocument

section = TemplateSectionDocument("microstrip",
    dict(width=0.35e-3, substrate_height=0.2e-3, eps_r=4.3, thickness=35e-6))
Path("microstrip.json").write_text(section.dumps(), encoding="utf-8")
saved = json.loads(Path("microstrip.json").read_text(encoding="utf-8"))
print(saved["schema"], saved["box_rule"], saved["parameters"]["box_width"])
```

## 명령줄에서 실행

다음 두 블록은 같은 명령을 실행하고 같은 출력 파일을 만듭니다. **둘 중 하나만** 실행하세요.
셸 블록을 실행했다면 Python 대안은 건너뛰고 **영수증 읽기**로 이어갑니다.

```sh
sipi validate microstrip.json --output canonical.json
sipi run microstrip.json --output receipt.json
```

`validate`는 풀지 않고 입력을 검사해 정규형을 씁니다. `run`은 풀어서 영수증을 씁니다.
`python -m sipi`도 같은 명령입니다. Python에서 따라 하고 있다면 위 셸 블록 대신 아래
대안을 실행하세요. 문서 테스트도 이 블록으로 CLI를 실행합니다.

```python
import subprocess
import sys

for command in (["validate", "microstrip.json", "--output", "canonical.json"],
                ["run", "microstrip.json", "--output", "receipt.json"]):
    subprocess.run([sys.executable, "-m", "sipi", *command], check=True)
```

실행이 끝나면 종료 코드는 0입니다. 다른 코드는 [명령 참조](../cli.md)에 있습니다. 출력 파일은
덮어쓰지 않으므로 실행마다 새 이름을 고르세요.

## 영수증 읽기

```python
receipt = json.loads(Path("receipt.json").read_text(encoding="utf-8"))
execution = receipt["execution"]
print(receipt["schema"], execution["status"])
print({key: float(f"{value:.6g}") for key, value in execution["result"].items()
       if isinstance(value, float)})
print("request", receipt["request"]["request_id"][:16], "...")
assert execution["status"] == "complete"
```

영수증(`sipi.execution-receipt/1`)에는 정규형 입력, 실행 제어값(계산 예산, 입력 크기 한도),
이 둘로 계산한 요청 식별자, 결과가 들어 있습니다. 실패한 실행도 오류와 이미 계산한 행을
남깁니다. [저장 실행 요청](../execution_request.md)과 [실행할 수 있는 입력](../execution.md)을
참고하세요.

## 재현

같은 설치 빌드에서 이 입력을 다시 실행하면 이 예제의 요청 식별자와 결과가 같습니다.

```python
from sipi.execution_request import SavedExecutionRequest

again = SavedExecutionRequest(Path("microstrip.json").read_text(encoding="utf-8")).run()
assert again["request"]["request_id"] == receipt["request"]["request_id"]
assert again["execution"]["result"] == execution["result"]
```

영수증에는 어떤 SIPI·엔진 빌드가 실행했는지 적히지 않습니다. 개발 빌드 여러 개가 같은 버전
번호를 가질 수 있으므로 wheel 파일의 SHA-256 해시를 입력·영수증과 함께 보관하세요
([개발](../../../../../../development.ko.md)).

스프레드시트와 적층·결과를 주고받으려면 [적층·결과 표](../table_exchange.md)를, 입력과
영수증을 묶으려면 [템플릿과 프로젝트](../template_document.md)를 보세요.
