# 계산 저장·재현·자동화

[English](reproduce.md)

제작사에서 받은 적층표로 임피던스를 계산하고 결과를 스프레드시트로 전달하는 과정을 따라 해 보세요. mm와 µm로 작성한 스트립라인 표 한 장에서 시작해 임피던스와 지연을 담은 CSV 한 행을 얻습니다. 명령줄의 `sipi`가 필요합니다. [설치와 첫 실행](getting-started.ko.md)에서 준비할 수 있습니다.

## 적층 CSV에서 결과 한 행까지

**1. 새 디렉터리에 적층표를 `stackup.csv`로 저장합니다.** 아래 표를 복사하거나 [예제 CSV 파일](_static/examples/stackup.csv)을 사용하세요. 두 기준면 사이 0.5 mm를 유전체가 채우고, 트레이스의 폭은 200 µm, 두께는 17.5 µm입니다. `v2`는 템플릿이 주변 계산 상자의 크기를 정하는 규칙입니다.

```csv
#sipi-table,stackup/1
[template]
key,value,unit
template,stripline
box_rule,v2
width,200,um
plane_spacing,0.5,mm
eps_r,3.7
thickness,17.5,um
```

**2. 가져오기, 검증, 계산을 차례로 실행합니다.** CSV를 저장한 디렉터리에서 다음 명령을 입력하세요. 각 출력은 새 파일명이어야 합니다.

```sh
sipi table import stackup.csv --output section.json
sipi validate section.json --output canonical.json
sipi run canonical.json --output receipt.json
sipi table results receipt.json --section modes --output modes.csv
```

첫 명령은 표에 명시한 단위를 SI로 환산해 `sipi.template-section/2` 입력을 만듭니다. 두 번째 명령은 장 계산 없이 검증한 입력을 정규 JSON으로 씁니다. 세 번째 명령이 실제로 계산하고 영수증을 저장합니다. 마지막 명령은 기존 영수증에서 모드 표를 추출합니다. 다른 표를 꺼낼 때 다시 계산할 필요가 없습니다.

**3. `modes.csv`를 엽니다.** 머리글은 `mode,z[ohm],eps_eff,delay[s/m]`입니다. 이 예제의 단일 모드는 약 **53.77 Ω**, 유효 유전율은 **3.7**, 지연은 **6.416 ns/m**입니다. CSV 지연 열의 단위는 s/m이므로 약 `6.416e-9`로 표시됩니다. `--section modes`를 생략하면 행렬을 포함한 결과 표 전체를 내보냅니다. [CSV 단위와 지원 스키마](locales/ko/pages/packages/sipi/table_exchange.md)

## 일괄 계산에서 영수증 읽기

아래 스크립트는 같은 정규 입력으로 한 번 더 계산하고 새 영수증을 읽습니다. 종료 코드와 실행 상태를 확인한 뒤 단일 선로 임피던스를 출력합니다. `canonical.json`이 있는 디렉터리에서 실행하고 실행마다 새 출력 파일명을 지정하세요.

<!-- example: not run, reads canonical.json from the preceding CLI steps -->
```python
import json
from pathlib import Path
import subprocess
import sys

output = Path("batch-receipt.json")
subprocess.run(
    [sys.executable, "-m", "sipi", "run", "canonical.json", "--output", str(output)],
    check=True,
)
execution = json.loads(output.read_text(encoding="utf-8"))["execution"]
if execution["status"] != "complete":
    raise ValueError(execution["status"])
print(f'{execution["result"]["z0_ohm"]:.2f} ohm')
```

예제의 출력은 `53.77 ohm`입니다. 공차 분석이나 피팅이면 해당하는 실패 행, 한계값, `accepted` 여부도 확인합니다. 종료 코드 1이면 실패하거나 미완료된 영수증에 원인과 중간 결과가 남을 수 있습니다. 2면 입력·명령 사용법·요청 준비를 확인하고, 3이면 기존 파일명 등 출력 경로를 확인하세요. 자동 실행이 실패하면 영수증과 표준 오류 출력을 함께 보존합니다. [명령줄 종료 코드와 예산](locales/ko/pages/packages/sipi/cli.md)

## 재현에 필요한 파일

| 다음에 할 일 | 남길 자료 | 사용법 |
|---|---|---|
| 같은 조건으로 다시 계산 | 원본 적층표와 저장 입력, 정규 JSON, 진단 옵션·평가 횟수 예산 등 실행 조건 | 계산 입력으로 `sipi run`을 다시 실행하고 결과는 새 파일명으로 저장합니다. |
| 특정 실행의 결과 검토 | 영수증, 실제 사용한 SIPI·의존 패키지의 정확한 빌드 식별자와 wheel 파일의 SHA-256 | 저장된 `execution`과 요청 식별자를 읽습니다. 입력과 제어 조건이 같은 두 실행은 요청 ID가 같을 수 있습니다. |
| 저장된 설계 열기 또는 A/B 비교 | 원문 입력·호스트 실행 ID·사용 파일 선언을 담은 실행 기록, 또는 두 설계에 이름을 붙인 프로젝트 | 기록을 열면 기존 결과를 읽습니다. 새 결과가 필요할 때 다시 계산합니다. 단위, 포트, 메시, 비교 기준을 해당 버전과 함께 남기세요. |

결과 CSV는 스프레드시트에서 읽을 열을 골라 제공합니다. 검토자가 모든 입력과 결과를 확인할 수 있도록 영수증과 정규 입력도 함께 보존하세요. 선택 기능인 XLSX를 사용하면 통합 문서를 직접 읽고 쓸 수 있습니다. IPC-2581을 가져오면 적층표 초안이 만들어지므로, 계산 전에 빠진 형상과 해석 조건을 채워야 합니다. [실행 요청](locales/ko/pages/packages/sipi/execution_request.md) · [실행 기록](locales/ko/pages/packages/sipi/execution_record.md) · [프로젝트 파일](locales/ko/pages/packages/sipi/project_io.md) · [결과 해석](interpretation.ko.md)
