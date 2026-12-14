# 계산 저장·재현·자동화

[English](reproduce.md)

명령줄 도구로 제작사의 적층표를 검토할 수 있는 결과로 바꿉니다. 이 예제는 mm와 µm로 지정한 스트립라인에서 시작해 임피던스와 지연을 담은 CSV 한 행으로 끝납니다. 설치한 `sipi` 명령을 사용합니다. [설치와 첫 실행](getting-started.ko.md)에서 준비할 수 있습니다.

## 적층 CSV에서 결과 한 행까지

**1. 새 디렉터리에 적층표를 `stackup.csv`로 저장합니다.** 아래 표를 복사하거나 [예제 CSV 파일](_static/examples/stackup.csv)을 사용하세요. 두 기준면 사이 0.5 mm를 유전체가 채우고, 트레이스의 폭은 200 µm, 두께는 17.5 µm입니다. `v2` 상자 규칙은 템플릿이 주변 상자를 고르는 방법을 기록합니다.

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

**2. 가져오기, 검증, 계산을 차례로 실행합니다.** CSV를 저장한 디렉터리에서 다음 명령을 입력하세요. 이름을 지정한 각 출력에는 새 파일명이 필요합니다.

```sh
sipi table import stackup.csv --output section.json
sipi validate section.json --output canonical.json
sipi run canonical.json --output receipt.json
sipi table results receipt.json --section modes --output modes.csv
```

첫 명령은 표에 명시한 단위를 SI로 환산해 `sipi.template-section/2` 입력을 만듭니다. 두 번째 명령은 장 계산 없이 검증한 입력을 정규 JSON으로 씁니다. 세 번째 명령이 실제로 계산하고 영수증을 저장합니다. 네 번째 명령은 그 영수증을 읽어 모드 표를 내보내므로, 다른 보기를 내보낼 때 다시 풀 필요가 없습니다.

**3. `modes.csv`를 엽니다.** 머리글은 `mode,z[ohm],eps_eff,delay[s/m]`입니다. 이 예제의 단일 모드는 약 **53.77 Ω**, 유효 유전율은 **3.7**, 지연은 **6.416 ns/m**입니다. CSV 지연 열의 단위는 s/m이므로 약 `6.416e-9`로 표시됩니다. `--section modes`를 생략하면 행렬을 포함한 결과 표 전체를 내보냅니다. [CSV 단위와 지원 스키마](locales/ko/pages/packages/sipi/table_exchange.md)

## 일괄 계산에서 영수증 읽기

이 스크립트는 정규 입력으로 실행을 한 번 더 시작하고 저장된 영수증을 읽습니다. 종료 코드와 실행 상태를 확인한 뒤 임피던스를 한 줄로 출력합니다. `canonical.json`이 있는 디렉터리에서 실행하고 실행마다 새 출력 파일명을 지정하세요.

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

이 예제에서 스크립트는 `53.77 ohm`을 출력합니다. 연구나 피팅이면 해당하는 경우 실패 행, 한계나 `accepted` 필드도 확인하세요. 종료 코드 1에도 쓸모 있는 근거를 담은 실패 또는 미완료 영수증이 있을 수 있습니다. 종료 코드 2는 입력, 사용법 또는 요청 준비 문제를 뜻합니다. 종료 코드 3은 이미 있는 파일명 같은 출력 문제를 뜻합니다. 자동 실행이 실패하면 영수증과 stderr를 남기세요. [명령줄 종료 코드와 예산](locales/ko/pages/packages/sipi/cli.md)

## 재현에 필요한 파일

| 다음에 할 일 | 남길 자료 | 사용법 |
|---|---|---|
| 같은 질문을 다시 실행 | 원본 적층표와 저장 입력, 정규 JSON, 진단·평가 예산 같은 제어값 | 계산 입력을 `sipi run`에 다시 넣습니다. 새 출력 파일명을 쓰세요. |
| 특정 실행이 돌려준 결과 검토 | 영수증, 정확한 SIPI·의존성 빌드 식별자와 실제로 사용한 휠 파일의 SHA-256 | 저장된 `execution`과 요청 식별자를 읽습니다. 입력과 제어값이 같은 두 호출은 요청 ID를 공유할 수 있습니다. |
| A/B 설계 다시 열기 또는 비교 | 원본 입력, 호스트 실행 ID와 선언한 산출물을 담은 저장 실행 기록, 또는 대안에 이름을 붙인 저장 프로젝트 | 계산하지 않고 저장된 기록을 엽니다. 새 결과가 필요하면 명시적으로 다시 실행합니다. 단위, 포트, 메시 설정과 비교 한계를 버전과 함께 남기세요. |

CSV 결과는 스프레드시트용으로 고른 열을 제공합니다. 검토자가 모든 입력과 결과를 되찾을 수 있도록 영수증과 정규 입력을 옆에 함께 두세요. CSV 변환 없이 스프레드시트를 쓰려면 선택 기능인 XLSX 지원으로 통합 문서를 읽고 씁니다. IPC-2581 가져오기는 적층 초안을 만들며, 계산 전에 빠진 형상과 시뮬레이션 선택을 채워야 합니다. [실행 요청](locales/ko/pages/packages/sipi/execution_request.md) · [실행 기록](locales/ko/pages/packages/sipi/execution_record.md) · [프로젝트 파일](locales/ko/pages/packages/sipi/project_io.md) · [결과 해석](interpretation.ko.md)
