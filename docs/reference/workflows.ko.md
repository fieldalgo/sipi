# 저장 작업 흐름과 응용 프로그램

[English](workflows.md)

적층 표와 일괄 계산 결과는 [저장과 재현](../reproduce.ko.md)을 따라 하세요.
저장 계산 실행은 [입력과 실행 기록 예제](../locales/ko/pages/packages/sipi/tutorials/05-saved-inputs-and-receipts.md) 또는
[로컬 Workbench](../locales/ko/pages/packages/sipi/local_ui.md)에서 시작하세요. 실행 기록에는 받아들인 입력, 실행 상태와
결과가 남습니다. 실패하거나 일부만 끝난 기록도 함께 보존하세요.

재현 가능한 파일 실행에는 CLI를, 화면에서 제공되는 모듈에는 문서화된 UI를 선택합니다.
프로젝트·그래프 SDK 형식은 지원 범위가 따로 있습니다. 실험 그래프 형식이 존재한다고
CLI 실행이나 Workbench 화면까지 제공되는 것은 아닙니다. 아래 문서에서 해당 계약을
확인하세요.

## 저장 입력 실행과 실행 기록 확인

```{toctree}
:maxdepth: 1

../packages/sipi/local_ui
../packages/sipi/cli
../packages/sipi/execution_request
../packages/sipi/execution
../packages/sipi/execution_record
../packages/sipi/partial_execution_record
../packages/sipi/saved_fixtures
```

## 프로젝트, 교환과 고급 SDK 작업

```{toctree}
:maxdepth: 1

../packages/sipi/graph_project
../packages/sipi/project
../packages/sipi/project_bundle
../packages/sipi/project_cli
../packages/sipi/project_graph
../packages/sipi/project_io
../packages/sipi/table_exchange
../packages/sipi/web_cost
```
