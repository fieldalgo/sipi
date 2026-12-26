# Time response and eyes

[한국어](time.ko.md)

First decide which time-domain question you are asking.

| Question | Route | Scope |
|---|---|---|
| What does a repeating clock look like after the line? | [Periodic response tutorial](../packages/sipi/tutorials/11-periodic-response.md) | Steady-state response using DC and specified harmonics. |
| How does an initially unenergized modeled line start up? | [Startup](../packages/sipi/startup.md), [explicit RLGC startup](../packages/sipi/rlgc_startup.md) | Finite-ladder models; choose signal count, material poles, source and termination. |
| What reflection is implied by frequency data? | [TDR](../packages/sipi/tdr.md) | A frequency-data route with its own band and window assumptions. |
| What eye results from a channel and receiver assumptions? | [Saved-eye tutorial](../packages/sipi/tutorials/16-saved-eye-documents.md) | Supported `sipi.eye/1` execution; lower-level [eye functions](../packages/sipi/eye_engine.md) remain experimental. |

Startup is not a general measured-channel solver. For pulse/eye work, follow the
[pulse diagnostics](../packages/sipi/tutorials/12-channel-pulse-response.md) and
[material example](../packages/sipi/tutorials/18-materials-and-the-eye.md) before interpreting a
result. Below, find the exact scalar, coupled or multiconductor startup model,
then its saved-input and spatial-wave variant where available.

## Build and assess an eye from frequency data

```{toctree}
:maxdepth: 1

../packages/sipi/eye_document
../packages/sipi/eye_engine
../packages/sipi/eye_diagram
../packages/sipi/com_estimate
../packages/sipi/tdr
```

## Periodic steady-state response

```{toctree}
:maxdepth: 1

../packages/sipi/periodic
../packages/sipi/periodic_circuit
../packages/sipi/periodic_document
../packages/sipi/periodic_mixed
../packages/sipi/periodic_mixed_circuit
../packages/sipi/periodic_norton
../packages/sipi/periodic_norton_circuit
../packages/sipi/periodic_termination
```

## Scalar startup: line, loss and termination choices

```{toctree}
:maxdepth: 1

../packages/sipi/debye_capacitive_startup
../packages/sipi/debye_capacitive_startup_document
../packages/sipi/debye_reactive_startup
../packages/sipi/debye_reactive_startup_document
../packages/sipi/debye_startup
../packages/sipi/debye_startup_document
../packages/sipi/mixed_startup
../packages/sipi/mixed_startup_document
../packages/sipi/norton_startup
../packages/sipi/norton_startup_document
../packages/sipi/psd_debye_startup
../packages/sipi/psd_debye_startup_document
../packages/sipi/rlgc_startup
../packages/sipi/rlgc_startup_document
../packages/sipi/startup
../packages/sipi/startup_document
```

## Coupled and multiconductor startup

```{toctree}
:maxdepth: 1

../packages/sipi/coupled_boundary_startup
../packages/sipi/coupled_boundary_startup_document
../packages/sipi/coupled_capacitive_startup
../packages/sipi/coupled_capacitive_startup_document
../packages/sipi/coupled_debye_startup
../packages/sipi/coupled_debye_startup_document
../packages/sipi/coupled_reactive_startup
../packages/sipi/coupled_reactive_startup_document
../packages/sipi/coupled_startup
../packages/sipi/coupled_startup_document
../packages/sipi/multiconductor_boundary_startup
../packages/sipi/multiconductor_boundary_startup_document
../packages/sipi/multiconductor_debye_capacitive_startup
../packages/sipi/multiconductor_debye_capacitive_startup_document
../packages/sipi/multiconductor_debye_mixed_startup
../packages/sipi/multiconductor_debye_mixed_startup_document
../packages/sipi/multiconductor_debye_norton_startup
../packages/sipi/multiconductor_debye_norton_startup_document
../packages/sipi/multiconductor_debye_reactive_startup
../packages/sipi/multiconductor_debye_reactive_startup_document
../packages/sipi/multiconductor_debye_startup
../packages/sipi/multiconductor_debye_startup_document
../packages/sipi/multiconductor_startup
../packages/sipi/multiconductor_startup_document
../packages/sipi/psd_multiconductor_debye_startup
../packages/sipi/psd_multiconductor_debye_startup_document
```

## Spatial wave outputs and their saved formats

```{toctree}
:maxdepth: 1

../packages/sipi/multiconductor_boundary_startup_waves
../packages/sipi/multiconductor_debye_capacitive_startup_waves
../packages/sipi/multiconductor_debye_mixed_startup_waves
../packages/sipi/multiconductor_debye_norton_startup_waves
../packages/sipi/multiconductor_debye_reactive_startup_waves
../packages/sipi/multiconductor_debye_startup_waves
../packages/sipi/psd_multiconductor_debye_startup_waves
../packages/sipi/startup_waves
../packages/sipi/startup_waves_document
../packages/sipi/startup_waves_document_v10
../packages/sipi/startup_waves_document_v11
../packages/sipi/startup_waves_document_v12
../packages/sipi/startup_waves_document_v13
../packages/sipi/startup_waves_document_v14
../packages/sipi/startup_waves_document_v15
../packages/sipi/startup_waves_document_v16
```
