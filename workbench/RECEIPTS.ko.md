# 실행 결과의 입력 연결

[English](RECEIPTS.md)

공유 Python adapter는 저장 입력 원문 `text`와 선택 사항인 `controls`를 담은
`saved-receipt`를 받습니다. `engine`과 기존 `sipi.execution-receipt/1` 봉투를
반환합니다. 이것은 호스트 연결용 계약이며, 입력 프로젝트 UI는 아직 새 계산 결과를
붙이지 않습니다.

controls를 지정하면 정확히 `max_input_bytes`, `max_evaluations`, `diagnostics`만
있어야 합니다. 기본값은 204800, 128, `[]`입니다. 입력 원문은 200 KiB까지,
compact UTF-8 JSON 요청은 256 KiB까지로 제한합니다. 더 큰 입력 한도를 선언하면 그
값은 의미상 식별에 보존되며, 별도의 전달 한도는 그대로 적용됩니다. 128을 넘는 평가
한도는 줄이지 않고 거부합니다. 엔진의 모델 실행 허용 검사와 선로 전용 diagnostics
제한은 유지됩니다. 준비가 계산 성공을 약속하지는 않습니다.

영수증은 정규형 입력과 모든 제어값을 실행 출력에 연결합니다. 표시 형식만 바꾸면
요청 식별자가 유지되지만, 제어값이 바뀌면 유지되지 않습니다. 실패한 목표와 완료되지
않은 연구는 상태/이력을 유지합니다. 다른 예외는 기존 호스트 오류 경로를 따릅니다.
`saved-analyze`는 바뀌지 않습니다.

같은 요청을 반복하면 의미상 ID가 같습니다. 그래도 호스트는 프로젝트 기록을 만들기
전에 고유한 실행 ID를 부여하고, 늦게 도착한 응답을 거부하고, 실제 배포물 출처를
제공해야 합니다. 영수증과 `engine` 버전 문자열은 wheel을 식별하거나 물리 정확도를
입증하지 않습니다. 이 작업은 파일을 쓰지 않으며 기록을 붙이지 않습니다. JavaScript를
거칠 때 직렬화한 프로젝트/기록 원문을 보존하세요. 파싱한 숫자를 다시 직렬화하면
`0.0`이 `0`이 되는 경우처럼 digest가 바뀔 수 있습니다.

다음 엔진 예제는 같은 기본 영수증 계약을 사용합니다. adapter는 여기에 위의 전달
한도를 더합니다.

```python
from sipi import LumpedNetworkDocument
from sipi.execution_request import SavedExecutionRequest

text = LumpedNetworkDocument([0, 1e9], resistance=10).dumps()
request = SavedExecutionRequest(text, max_input_bytes=204800,
                               max_evaluations=128, diagnostics=[])
receipt = request.run()
assert receipt['request']['request_id'] == request.request_id
assert receipt['execution']['status'] == 'complete'
```

[프로젝트 전달](PROJECTS.ko.md) · [English](RECEIPTS.md)
