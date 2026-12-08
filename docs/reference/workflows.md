# Saved workflows and applications

[한국어](workflows.ko.md)

For stackup tables and batch results, follow [save and reproduce](../reproduce.md).
To run a saved calculation, start with the
[saved-input and receipt tutorial](../packages/sipi/tutorials/05-saved-inputs-and-receipts.md)
or the [local Workbench](../packages/sipi/local_ui.md). A receipt identifies the accepted input,
execution status and result; retain failed and partial records as well.

Choose the CLI for reproducible file execution and the documented UI for its
available modules. Project/graph SDK formats have separate support boundaries:
an experimental graph format is not automatically executable by the CLI or
available as a Workbench screen. The pages below state those contracts.

## Run a saved input and inspect its receipt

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

## Projects, exchange and advanced SDK workflows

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
