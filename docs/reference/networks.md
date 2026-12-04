# Networks and frequency response

[한국어](networks.ko.md)

Choose the task before choosing a network representation.

| Task | Starting route |
|---|---|
| Read or compare measured S-parameters | [Touchstone tutorial](../packages/sipi/tutorials/08-touchstone.md), then [network comparison](../packages/sipi/network_comparison.md) |
| Connect channel sections or fixture ports | [Channel tutorial](../packages/sipi/tutorials/10-cascading-a-channel.md), [named connections](../packages/sipi/named_connections.md) and [network assembly](../packages/sipi/network_assembly.md) |
| Read insertion loss, delay or crosstalk | [Band metrics](../packages/sipi/band.md), [group delay](../packages/sipi/group_delay.md) and [mixed-mode tutorial](../packages/sipi/tutorials/09-mixed-mode-and-crosstalk.md) |
| Add a physical source and load | [Terminations](../packages/sipi/termination.md) and [circuit documents](../packages/sipi/circuit_document.md) |

Keep port order, frequency grids and reference impedances explicit. An S-parameter
reference impedance defines a wave basis; it is not automatically the physical
source/load. Network repair is an explicit transformation, not evidence that a
measurement or model was physically correct.

## Read, compare and assess measured networks

```{toctree}
:maxdepth: 1

../packages/sipi/touchstone
../packages/sipi/touchstone2
../packages/sipi/touchstone_parameters
../packages/sipi/touchstone_normalized
../packages/sipi/touchstone_hybrid
../packages/sipi/network_comparison
../packages/sipi/network_validation
../packages/sipi/network_repair
```

## Connect channels, sources and loads

```{toctree}
:maxdepth: 1

../packages/sipi/connection
../packages/sipi/named_connections
../packages/sipi/network_assembly
../packages/sipi/lumped_network
../packages/sipi/circuit_document
../packages/sipi/termination
../packages/sipi/mixed_termination
../packages/sipi/mixed_circuit
../packages/sipi/norton_termination
../packages/sipi/norton_circuit
../packages/sipi/ibis
```

## Read loss, delay, modes and impedance

```{toctree}
:maxdepth: 1

../packages/sipi/band
../packages/sipi/characteristic
../packages/sipi/extracted_length
../packages/sipi/group_delay
../packages/sipi/hybrid_parameters
../packages/sipi/mixed_characteristic
../packages/sipi/modal_projection
../packages/sipi/modes
../packages/sipi/network
../packages/sipi/network_document
../packages/sipi/parameter_network
../packages/sipi/port_reduction
../packages/sipi/propagation
```
