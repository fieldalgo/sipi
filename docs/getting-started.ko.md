# 시작하기

[English](getting-started.md)

PCB 단면의 임피던스를 계산하거나 SIPI의 Python 예제를 실행하려면 여기서
시작하세요. 첫 실습에는 측정 데이터가 필요 없습니다. 마이크로스트립을 계산한
뒤 트레이스 폭을 넓히고 결과를 비교합니다. 컴퓨터, Git, Python 3.12 이상이
필요합니다. 이 절차는 Python 3.12에서 검증했습니다.

## 개발 빌드 설치하기 (Install)

공개 웹사이트는 SIPI를 소개하고 이 안내서를 제공합니다. 아래 절차는 로컬 계산
엔진과 브라우저 작업 화면을 설치합니다. Python wheel은 Python 자체가 들어 있는
실행 프로그램이 아니라 설치용 패키지입니다. 공개 패키지 호환성과 무설치 데스크톱
배포 상태는 [릴리스 준비 상태](release.ko.md)에서 관리합니다.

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
**No broken requirements found**가 표시되어야 합니다. 현재 개발 버전은 0.1.0입니다.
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

## 첫 단계

[1. 이 배선의 특성 임피던스는 얼마인가?](locales/ko/pages/packages/sipi/tutorials/01-first-microstrip.md)을
여세요. 치수가 표시된 그림, 정확한 입력값, 두 실행 방법, 폭 변경 실습이 있습니다.
다른 입력을 그대로 두었을 때 **0.35 mm에서 약 50.66 Ω**, **0.50 mm에서 약 41.11 Ω**이
나오는지 확인하세요.

설계 판단에 사용하기 전에는 [메시와 계산 상자 민감도](locales/ko/pages/packages/sipi/tutorials/06-reading-accuracy.md)를
확인하세요. 전체 순서는 [튜토리얼 목록](locales/ko/pages/packages/sipi/tutorials/README.md)에,
작업에 맞는 경로는 [사용 가이드](guide.ko.md)에 있습니다.

## 손실과 채널

임피던스 계산은 단면을 설명합니다. 감쇠와 유한 길이 채널을 계산하려면
[재료와 손실](locales/ko/pages/packages/sipi/tutorials/03-materials-and-loss.md),
[전송선 S-파라미터](locales/ko/pages/packages/sipi/tutorials/07-line-s-parameters.md)로 이어가세요.
주파수, 선로 길이, 기준 임피던스도 필요합니다.

## 아이와 신호 품질

실험 단계의 아이 분석은 [채널 펄스 응답](locales/ko/pages/packages/sipi/tutorials/12-channel-pulse-response.md)부터
시작한 뒤 [아이 문서 저장과 재실행](locales/ko/pages/packages/sipi/tutorials/16-saved-eye-documents.md)으로
이어가세요. 아이 개구나 BER 추정에는 명시한 채널·신호·수신기 가정이 필요합니다.
입력과 모델 한계는 [참고 문서 목록](reference.ko.md)에서 확인하세요.
