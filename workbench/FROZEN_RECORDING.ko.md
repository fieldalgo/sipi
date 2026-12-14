# Windows 단일 EXE 후보의 계산 기록

[English](FROZEN_RECORDING.md)

후보의 컴파일된 host는 `saved-record`를 풀린 번들(unpacked bundle) provider로
연결한다. 이 provider는 [설치본·브라우저 host](RECORDING.ko.md)와 입력·영수증·기록·프로젝트
계약을 공유한다. 클라이언트 JSON은 runtime 경로, 배포물 선언, provider를 지정할 수
없다. 다른 계산은 동작이 그대로다.

이 provider에는 Windows x64, CPython 3.13.17, Nuitka 2.8.10 standalone onefile 표시,
명시적인 `--onefile-no-dll` 빌드, 실행 중인 payload 옆의 helper가 필요하다. 그렇지
않으면 Windows 임시 onefile 빌드는 기본적으로 DLL payload를 쓰고, 프로세스 실행 파일은
외부 launcher로 남는다. 그 모드는 이 기록 계약을 충족하지 않는다. 검토한 실행 파일
payload 모드에서는 `sys.executable`이 풀린 실행 파일을 가리킨다. `argv[0]`과
`__compiled__.containing_dir`는 외부 launcher를 가리킬 수 있으므로 사용하지 않는다.
helper는 payload 안에 컴파일되므로 검사할 수 있는 Python 원본 파일이나 설치 wheel
목록은 필요하지 않다.

저장 계산을 정확히 한 번 실행하기 전과 후에, provider는 풀린 디렉터리의 모든 일반
파일을 해시한다. 실행 파일, native 라이브러리, UI, 빌드 정보, 고지가 포함된다.
링크/reparse point, 일반 파일이 아닌 항목, 필수 파일 누락, snapshot 변화를 거부한다.
한도는 디렉터리 항목 20,000개, 파일 바이트 512 MiB, 경로 단계 64개, 상대 경로당
1,024글자, 빌드 정보 1 MiB, 생성 manifest 8 MiB다. 읽기는 크기가 제한되며, 해시
전후에 파일별 식별값/크기/timestamp를 확인한다. snapshot은 정렬한 상대 경로를 쓰며
설치 디렉터리는 담지 않는다.

원문 `sipi.frozen-runtime/1` 환경 manifest는 `unpacked-bundle-files/1` 선택 정책,
정확한 파일 크기/해시, 실행 중인 payload 파일 이름, runtime 버전, 내장 빌드 정보를
기술한다. 빌드 정보의 source-wheel 해시는 빌드 입력을 설명하며, 컴파일된 payload가
그 원본 wheel이라고 선언하지 않는다. 기록의 배포물 항목은 다음과 같다.

- `sipi`, kind `executable`: 실제 풀린 실행 파일의 SHA-256.
- `sipi-frozen-runtime`, kind `runtime`: 기록과 함께 반환한 정확한 UTF-8 환경
  manifest의 SHA-256.

이는 여전히 `host-declared` 파일 식별값이며, 서명, 신뢰된 게시자 체인, 메모리에
로드된 내용의 인증, 원자적 filesystem snapshot이 아니다. 번들 밖의 시스템 DLL은
제외한다. 압축된 외부 EXE는 해시가 다르며, 패키징 목록과 외부 smoke 보고서가 이를
따로 식별한다. 해시가 일치해도 수치 정확도나 실측 물리 정확도가 입증되지는 않는다.
기존의 기록 크기, 실패/불완전 결과, 취소, 명시적 프로젝트 선택 규칙은 그대로
적용된다. 프로젝트나 기록을 자동으로 쓰지 않는다.

## 수락 범위

`workbench/tests/test_frozen_recording.py`는 합성 번들의 경계, 파일 변화,
기록/프로젝트 왕복, 독립 smoke 검증을 시험한다. 합성 파일은 Windows 실행을
입증하지 않는다. 실제 Windows 빌드는 `workbench/packaging/smoke.py`도 실행해야 한다.
이 smoke는 spawn한 계산 worker로 기록 실행을 두 번 하여 요청/영수증은 같지만 실행
ID는 서로 다름을 확인하고, 살아 있는 풀린 파일을 독립적으로 해시하고, 원문 프로젝트
추가/조회, 정상 종료, 빈 추출 디렉터리를 확인한다. 실패하면 실패 보고서를 남긴다.
실패 시 smoke는 먼저 정상 종료를 요청하고, 필요할 때만 자신이 소유한 프로세스 트리를
종료한다. 정리 오류는 원래 실패를 대체하지 않고 그 옆에 기록한다. 나머지가 성공한
실행이라도 정리에 실패하면 여전히 실패다. 후보는 정확한 커밋과 EXE에 대해 이 검사를
통과한 뒤에만 Windows에서 수락된다.

빌드는 검토한 패키징/runtime 고정 버전과 고지를 유지한다. 이 기능은 별도의
native/static 재배포, Windows 10/11 대화형 실행, 격리 네트워크, 서명 관문을 해소하지
않는다. EXE에 브라우저 엔진을 추가하지 않는다.
