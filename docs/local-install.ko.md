# 로컬 설치와 Python

[English](local-install.md)

저장한 설계를 명령줄에서 다시 실행하거나 Python 예제를 쓰려면 Git과 Python 3.12 이상을 준비하세요. 웹 계산기로 시작하려면 [첫 계산](getting-started.ko.md)을 여세요.

## 개발 빌드 설치하기 (Install)

터미널을 열고 두 소스 저장소를 받을 폴더를 만드세요.

```sh
mkdir sipi-work
cd sipi-work
git clone https://github.com/fieldalgo/sipi
git clone https://github.com/fieldalgo/openphysics
```

격리된 환경을 만듭니다. Linux 또는 macOS에서는 다음을 실행하세요.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell에서는 위의 두 명령 대신 다음을 실행하세요.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

이 환경을 활성화한 상태로 `sipi-work`에서 나머지 명령을 실행합니다. 현재 SIPI
체크아웃에 기록된 엔진 커밋을 읽어 두 프로젝트를 맞춥니다. 최신 OpenPhysics
브랜치로 바꾸지 마세요.

```sh
python -c "import json, subprocess; pin=json.load(open('sipi/dependencies.json'))['development_source']['commit']; subprocess.run(['git', '-C', 'openphysics', 'checkout', '--detach', pin], check=True)"
python -m pip install ./openphysics/packages/meshine ./openphysics/packages/galerkin "shapely>=2.0.2"
python -m pip install --no-deps ./sipi
python -m pip check
python -m sipi --version
python -c "from sipi import microstrip; print('SIPI import OK')"
```

첫 설치 명령은 `meshine`(메시 생성), `galerkin`(유한요소), 관련 의존성을 설치합니다.
다음 명령은 작업 화면 자산을 포함한 SIPI를 빌드하고 설치합니다. `pip check`에는
**No broken requirements found**가 표시되어야 합니다. 이 개발 체크아웃의 계획 버전은 **0.0.2**입니다.
버전 문자열만으로 빌드를 구분할 수 없으므로 결과를 공유할 때는
`git -C sipi rev-parse HEAD`도 기록하세요. 저장소 복제와 첫 패키지 설치에는 인터넷
연결이 필요합니다. 예제를 실행하는 동안 이 환경을 활성화해 두세요.

`python -m sipi`에서 SIPI를 가져오지 못하면 설치한 환경을 사용 중인지 확인하세요.
`galerkin` 또는 `meshine`이 없으면 위의 의존성 설치를 다시 실행하세요.
설치 산출물 검증과 의존성의 자세한 내용은 [개발 안내](development.ko.md)를 참고하세요.

## 계산 방법 선택하기

| 사용 방법 | 첫 동작 | 용도 |
| --- | --- | --- |
| 로컬 작업 화면 | `python -m sipi gui --no-browser --port 0` 실행 후 [실행 안내](locales/ko/pages/packages/sipi/local_ui.md) 따르기 | 치수 편집, 단면 그림 확인, 편집 가능한 설계 저장 |
| Python | [첫 마이크로스트립 스크립트](locales/ko/pages/packages/sipi/tutorials/01-first-microstrip.md#첫-마이크로스트립)를 저장하고 실행 | 배열 확인과 비교 자동화 |
| 저장 입력과 명령줄 | 첫 계산 뒤 [저장 입력과 영수증](locales/ko/pages/packages/sipi/tutorials/05-saved-inputs-and-receipts.md) 따라 하기 | 브라우저 없이 기록한 입력 다시 실행 |

작업 화면과 Python은 같은 설치 엔진을 사용합니다. 설치 뒤 작업 화면을 실행할
때는 소스 체크아웃이 필요 없습니다. 설치된 Linux 빌드에서 브라우저 상호작용을
검증했으며 Windows/macOS 기본 브라우저 실행은 별도 수용 검사 대상입니다.
