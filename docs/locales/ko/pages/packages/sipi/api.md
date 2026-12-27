# 공개 API 참조

[English](../../../../../packages/sipi/api.md)

`sipi`가 내보내는 모든 이름(`sipi.__all__`)을 정의한 모듈별로 모았습니다. 이름과
시그니처는 코드 그대로이고, 설명은 각 이름을 다루는 한국어 문서로 연결합니다.
docstring 원문은 [영문 페이지](../../../../../packages/sipi/api.md)에 있습니다.
이 문서는 `python tools/api_reference.py --write`가 설치된 코드에서 만들므로 직접
고치지 마세요. 개별 설명에서 별도 단위를 명시하지 않으면 길이는 미터이며
모든 물리량은 SI 단위를 사용합니다.

모듈 133개, 이름 389개.

## `sipi`

### `__version__`

```text
__version__: str
```

상수.

### `COPPER_CONDUCTIVITY`

```text
COPPER_CONDUCTIVITY = 58000000.0
```

상수. 설명: [overview](overview.md).

### `MeshPointLimitWarning`

```text
MeshPointLimitWarning(...)
```

클래스. 설명: [default-mesh](default-mesh.md).

### `ThinLayerMeshWarning`

```text
ThinLayerMeshWarning(...)
```

클래스. 설명: [default-mesh](default-mesh.md).

## `sipi.adaptive_shape_panel_resolution`

### `AdaptiveShapePanelResolution`

```text
AdaptiveShapePanelResolution(tolerances: collections.abc.Mapping, evaluations: tuple, comparisons: tuple, refinement_levels: int, expected_outer_evaluations: int, stop_reason: str, failure: sipi.line_resolution.ResolutionFailure | None = None) -> None
```

클래스. 설명: [adaptive_shape_panel_resolution](adaptive_shape_panel_resolution.md).

### `refine_shape_panel_line_resolution`

```text
refine_shape_panel_line_resolution(line, *, refinements, tolerances, refinement_factor=0.5, max_solves=16)
```

함수. 설명: [adaptive_shape_panel_resolution](adaptive_shape_panel_resolution.md).

### `ShapePanelResolutionRefinement`

```text
ShapePanelResolutionRefinement(panel_options: collections.abc.Mapping, outer_documents: tuple) -> None
```

클래스. 설명: [adaptive_shape_panel_resolution](adaptive_shape_panel_resolution.md).

## `sipi.adaptive_shape_panel_resolution_document`

### `AdaptiveShapePanelResolutionDocument`

```text
AdaptiveShapePanelResolutionDocument(line, *, refinements, tolerances, refinement_factor=0.5, max_solves=16)
```

클래스. 설명: [adaptive_shape_panel_resolution_document](adaptive_shape_panel_resolution_document.md).

## `sipi.aperture`

### `ApertureDocument`

```text
ApertureDocument(section: 'CircularAperture', *, mesh=None)
```

클래스. 설명: [circular_aperture](circular_aperture.md).

### `CircularAperture`

```text
CircularAperture(conductor_diameter: 'float', aperture_diameter: 'float', offset_x: 'float' = 0.0, offset_y: 'float' = 0.0, eps_r: 'float' = 1.0, tan_delta: 'float' = 0.0) -> None
```

클래스. 설명: [circular_aperture](circular_aperture.md).

## `sipi.aperture_section`

### `ApertureSectionDocument`

```text
ApertureSectionDocument(section: 'EllipticalAperture', *, mesh=None)
```

클래스. 설명: [elliptical_aperture](elliptical_aperture.md).

### `EllipticalAperture`

```text
EllipticalAperture(width: 'float', height: 'float', conductors: 'tuple[RoundConductor, ...]', eps_r: 'float' = 1.0, tan_delta: 'float' = 0.0) -> None
```

클래스. 설명: [elliptical_aperture](elliptical_aperture.md).

### `MeshedAperture`

```text
MeshedAperture(mesh: 'object', signals: 'dict', ground: 'np.ndarray') -> None
```

클래스. 설명: [elliptical_aperture](elliptical_aperture.md).

### `RoundConductor`

```text
RoundConductor(name: 'str', diameter: 'float', x: 'float' = 0.0, y: 'float' = 0.0) -> None
```

클래스. 설명: [elliptical_aperture](elliptical_aperture.md).

## `sipi.aperture_study`

### `ApertureDesignDocument`

```text
ApertureDesignDocument(document: 'ApertureSectionDocument', *, variable, bounds, target, quantity='c11', tolerance=1e-13, max_evaluations=40)
```

클래스. 설명: [aperture_studies](aperture_studies.md).

### `ApertureStudyDocument`

```text
ApertureStudyDocument(document: 'ApertureSectionDocument', *, sampling, quantity='c11')
```

클래스. 설명: [aperture_studies](aperture_studies.md).

### `CapacitanceDesign`

```text
CapacitanceDesign(parameter: 'float', target: 'float', capacitance: 'float', refined_capacitance: 'float', quantity: 'str', document: 'ApertureSectionDocument', history: 'tuple[CapacitanceEvaluation, ...]', input_json: 'str') -> None
```

클래스. 설명: [aperture_studies](aperture_studies.md).

### `CapacitanceEvaluation`

```text
CapacitanceEvaluation(parameter: 'float', capacitance: 'float', stage: 'str') -> None
```

클래스. 설명: [aperture_studies](aperture_studies.md).

### `CapacitanceGoalError`

```text
CapacitanceGoalError(message, history, *, parameter=None)
```

클래스. 설명: [aperture_studies](aperture_studies.md).

### `CapacitanceStudy`

```text
CapacitanceStudy(input_json: 'str', quantity: 'str', rows: 'tuple[CapacitanceStudyRow, ...]', summary: 'object | None') -> None
```

클래스. 설명: [aperture_studies](aperture_studies.md).

### `CapacitanceStudyRow`

```text
CapacitanceStudyRow(index: 'int', parameters: 'object', document: 'ApertureSectionDocument | None', capacitance: 'float | None', error_type: 'str | None', error: 'str | None') -> None
```

클래스. 설명: [aperture_studies](aperture_studies.md).

## `sipi.assembly_document`

### `NetworkAssemblyDocument`

```text
NetworkAssemblyDocument(network, *, connections, schema='sipi.network-assembly/1')
```

클래스. 설명: [network_assembly](network_assembly.md).

### `NetworkAssemblyResult`

```text
NetworkAssemblyResult(network: 'LineNetwork', input_json: 'str', source_networks: 'tuple[LineNetwork, ...]', extractions: 'tuple[object | None, ...]') -> None
```

클래스. 설명: [network_assembly](network_assembly.md).

## `sipi.asymmetric_volume_grid_pair`

### `asymmetric_volume_grid_pair_cell`

```text
asymmetric_volume_grid_pair_cell(*, pitch, grid_width, left_trace_width, right_trace_width, height, top_clearance, backside_depth, eps_substrate, eps_above, eps_below, transverse_periods, cells_per_pitch, cells_substrate, cells_above, cells_below, ground_thickness, cells_grid, trace_thickness, cells_trace, trace_gap)
```

함수. 설명: [asymmetric_volume_grid_pair](asymmetric_volume_grid_pair.md).

### `AsymmetricVolumeGridPairCapacitance`

```text
AsymmetricVolumeGridPairCapacitance(cell: sipi.asymmetric_volume_grid_pair.AsymmetricVolumeGridPairCell, field: sipi.capacitance3d.Capacitance3D) -> None
```

클래스. 설명: [asymmetric_volume_grid_pair](asymmetric_volume_grid_pair.md).

### `AsymmetricVolumeGridPairCell`

```text
AsymmetricVolumeGridPairCell(input_json: str, resolved_grid_width: float, resolved_left_trace_width: float, resolved_right_trace_width: float, grid_edge_cells: int, left_trace_edge_cells: int, right_trace_edge_cells: int, gap_edge_cells: int, resolved_trace_gap: float, nodes: numpy.ndarray, tets: numpy.ndarray, left_nodes: numpy.ndarray, right_nodes: numpy.ndarray, ground_nodes: numpy.ndarray, relative_permittivity: numpy.ndarray, mesh_volume_relative_error: float, uncut_num_nodes: int, uncut_num_tets: int, ground_metal_volume: float, trace_metal_volume: float, dielectric_volume: float) -> None
```

클래스. 설명: [asymmetric_volume_grid_pair](asymmetric_volume_grid_pair.md).

### `extract_asymmetric_volume_grid_pair_capacitance`

```text
extract_asymmetric_volume_grid_pair_capacitance(*, pitch, grid_width, left_trace_width, right_trace_width, height, top_clearance, backside_depth, eps_substrate, eps_above, eps_below, transverse_periods, cells_per_pitch, cells_substrate, cells_above, cells_below, ground_thickness, cells_grid, trace_thickness, cells_trace, trace_gap)
```

함수. 설명: [asymmetric_volume_grid_pair](asymmetric_volume_grid_pair.md).

## `sipi.asymmetric_volume_grid_pair_document`

### `AsymmetricVolumeGridPairCapacitanceDocument`

```text
AsymmetricVolumeGridPairCapacitanceDocument(*, pitch, grid_width, left_trace_width, right_trace_width, height, top_clearance, backside_depth, eps_substrate, eps_above, eps_below, transverse_periods, cells_per_pitch, cells_substrate, cells_above, cells_below, ground_thickness, cells_grid, trace_thickness, cells_trace, trace_gap)
```

클래스. 설명: [asymmetric_volume_grid_pair_document](asymmetric_volume_grid_pair_document.md).

## `sipi.characteristic`

### `LineCharacteristic`

```text
LineCharacteristic(frequency: numpy.ndarray, names: tuple[str, ...], gamma_voltage: numpy.ndarray, z_characteristic: numpy.ndarray, y_characteristic: numpy.ndarray, basis: str = 'single-ended') -> None
```

클래스. 설명: [mixed_characteristic](mixed_characteristic.md).

### `rlgc_characteristic`

```text
rlgc_characteristic(frequency, *, R, L, G, C, names=None)
```

함수. 설명: [characteristic](characteristic.md).

## `sipi.conductivity_profile`

### `ConductivityProfileResult`

```text
ConductivityProfileResult(profile: 'GaussianConductivityProfile', frequency: 'np.ndarray', impedance: 'np.ndarray', cutoff_rms: 'float' = 8.0) -> None
```

클래스. 설명: [conductivity_profile](conductivity_profile.md).

### `GaussianConductivityProfile`

```text
GaussianConductivityProfile(*, conductivity: 'float', rms_m: 'float') -> None
```

클래스. 설명: [conductivity_profile](conductivity_profile.md).

## `sipi.conductivity_profile_document`

### `ConductivityProfileDocument`

```text
ConductivityProfileDocument(profile, frequency, *, cutoff_rms=8.0)
```

클래스. 설명: [conductivity_profile_document](conductivity_profile_document.md).

## `sipi.connection`

### `cascade_networks`

```text
cascade_networks(left, right, *, port_names=None)
```

함수. 설명: [connection](connection.md).

### `connect_networks`

```text
connect_networks(left, right, connections, *, port_names=None)
```

함수. 설명: [named_connections](named_connections.md).

### `deembed_network`

```text
deembed_network(measured, *, left=None, right=None, port_names=None)
```

함수. 설명: [connection](connection.md).

### `ideal_junction`

```text
ideal_junction(frequency, *, port_names, z_ref=50.0)
```

함수. 설명: [named_connections](named_connections.md).

## `sipi.corner_document`

### `CornerCrossSectionDocument`

```text
CornerCrossSectionDocument(cross_section: sipi.document.CrossSectionDocument, corner_size)
```

클래스. 설명: [corner_document](corner_document.md).

## `sipi.corner_fem_goal`

### `CornerFEMShapeLineQuantityDesign`

```text
CornerFEMShapeLineQuantityDesign(parameter: float, target: float, tolerance: float, quantity: str, value: float, refined_value: float, history: tuple[sipi.line_goal.LineQuantityEvaluation, ...], result: sipi.line_model.TransmissionLineResult, refined_result: sipi.line_model.TransmissionLineResult) -> None
```

클래스. 설명: [corner_fem_goal](corner_fem_goal.md).

### `seek_corner_fem_shape_line_quantity`

```text
seek_corner_fem_shape_line_quantity(factory, bounds, target, *, quantity, tolerance, max_evaluations=40)
```

함수. 설명: [corner_fem_goal](corner_fem_goal.md).

## `sipi.corner_fem_goal_document`

### `CornerFEMShapeLineQuantityDesignDocument`

```text
CornerFEMShapeLineQuantityDesignDocument(design: sipi.fem_shape_goal_document.FEMShapeLineQuantityDesignDocument, corner_size)
```

클래스. 설명: [corner_fem_goal_document](corner_fem_goal_document.md).

## `sipi.corner_fem_line`

### `CornerFEMShapeTransmissionLineDocument`

```text
CornerFEMShapeTransmissionLineDocument(line: sipi.fem_shape_line.FEMShapeTransmissionLineDocument, corner_size)
```

클래스. 설명: [corner_fem_line](corner_fem_line.md).

## `sipi.corner_fem_resolution`

### `assess_corner_fem_shape_line_resolution`

```text
assess_corner_fem_shape_line_resolution(line, *, outer_documents, tolerances, refinement_factor=0.5, max_solves=4)
```

함수. 설명: [corner_fem_resolution](corner_fem_resolution.md).

## `sipi.corner_fem_resolution_document`

### `CornerFEMShapeResolutionDocument`

```text
CornerFEMShapeResolutionDocument(line, *, outer_documents, tolerances, refinement_factor=0.5, max_solves=4)
```

클래스. 설명: [corner_fem_resolution](corner_fem_resolution.md).

## `sipi.corner_fem_study`

### `CornerFEMShapeLineQuantityStudyDocument`

```text
CornerFEMShapeLineQuantityStudyDocument(study: sipi.fem_shape_study.FEMShapeLineQuantityStudyDocument, corner_size)
```

클래스. 설명: [corner_fem_study](corner_fem_study.md).

## `sipi.corner_goal`

### `seek_corner_impedance`

```text
seek_corner_impedance(factory, bounds, target, *, corner_size, quantity='z0', tolerance=0.1, mesh=None, max_evaluations=40, frequency=None, materials=None, material_factory=None, return_line=False, search_tolerance=None)
```

함수. 설명: [corner_goal](corner_goal.md).

## `sipi.corner_goal_document`

### `CornerImpedanceDesignDocument`

```text
CornerImpedanceDesignDocument(design: sipi.design_document.ImpedanceDesignDocument, corner_size)
```

클래스. 설명: [corner_goal_document](corner_goal_document.md).

## `sipi.corner_study`

### `CornerImpedanceStudyDocument`

```text
CornerImpedanceStudyDocument(study: sipi.study.ImpedanceStudyDocument, corner_size)
```

클래스. 설명: [corner_study](corner_study.md).

## `sipi.coupled_boundary_startup`

### `coupled_boundary_ladder_response`

```text
coupled_boundary_ladder_response(time, source_voltages, *, R, L, G, C, length, cells, source_resistance, load_resistance)
```

함수. 설명: [coupled_boundary_startup](coupled_boundary_startup.md).

### `MixedBoundaryRLGCLadderResponse`

```text
MixedBoundaryRLGCLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, power_balance_relative_error: float) -> None
```

클래스. 설명: [coupled_boundary_startup](coupled_boundary_startup.md).

## `sipi.coupled_boundary_startup_document`

### `MixedBoundaryRLGCLadderDocument`

```text
MixedBoundaryRLGCLadderDocument(time, source_voltages, *, R, L, G, C, length, cells, source_resistance, load_resistance)
```

클래스. 설명: [coupled_boundary_startup_document](coupled_boundary_startup_document.md).

## `sipi.coupled_capacitive_startup`

### `CapacitiveRLGCLadderResponse`

```text
CapacitiveRLGCLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, power_balance_relative_error: float, load_capacitor_current: numpy.ndarray, load_capacitor_energy: numpy.ndarray, load_capacitor_power: numpy.ndarray, total_power_balance_relative_error: float) -> None
```

클래스. 설명: [coupled_capacitive_startup](coupled_capacitive_startup.md).

### `coupled_capacitive_ladder_response`

```text
coupled_capacitive_ladder_response(time, source_voltages, *, R, L, G, C, length, cells, source_resistance, load_resistance, load_capacitance)
```

함수. 설명: [coupled_capacitive_startup](coupled_capacitive_startup.md).

## `sipi.coupled_capacitive_startup_document`

### `CapacitiveRLGCLadderDocument`

```text
CapacitiveRLGCLadderDocument(time, source_voltages, *, R, L, G, C, length, cells, source_resistance, load_resistance, load_capacitance)
```

클래스. 설명: [coupled_capacitive_startup_document](coupled_capacitive_startup_document.md).

## `sipi.coupled_debye_startup`

### `coupled_debye_rlgc_ladder_response`

```text
coupled_debye_rlgc_ladder_response(time, source_voltages, *, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance)
```

함수. 설명: [coupled_debye_startup](coupled_debye_startup.md).

### `CoupledDebyeRLGCLadderResponse`

```text
CoupledDebyeRLGCLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, polarization_voltage: numpy.ndarray, polarization_charge: numpy.ndarray, polarization_current: numpy.ndarray, polarization_energy: numpy.ndarray, polarization_energy_rate: numpy.ndarray, relaxation_loss: numpy.ndarray, power_balance_relative_error: float, total_power_balance_relative_error: float) -> None
```

클래스. 설명: [startup_waves](startup_waves.md).

## `sipi.coupled_debye_startup_document`

### `CoupledDebyeRLGCLadderDocument`

```text
CoupledDebyeRLGCLadderDocument(time, source_voltages, *, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance)
```

클래스. 설명: [coupled_debye_startup_document](coupled_debye_startup_document.md).

## `sipi.coupled_reactive_startup`

### `coupled_reactive_ladder_response`

```text
coupled_reactive_ladder_response(time, source_voltages, *, R, L, G, C, length, cells, source_resistance, load_resistance, load_capacitance, load_branch_resistance, load_branch_inductance)
```

함수. 설명: [coupled_reactive_startup](coupled_reactive_startup.md).

### `ReactiveRLGCLadderResponse`

```text
ReactiveRLGCLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, power_balance_relative_error: float, load_capacitor_current: numpy.ndarray, load_capacitor_energy: numpy.ndarray, load_capacitor_power: numpy.ndarray, total_power_balance_relative_error: float, load_branch_current: numpy.ndarray, load_branch_energy: numpy.ndarray, load_branch_energy_rate: numpy.ndarray, load_branch_resistor_loss: numpy.ndarray) -> None
```

클래스. 설명: [coupled_reactive_startup](coupled_reactive_startup.md).

## `sipi.coupled_reactive_startup_document`

### `ReactiveRLGCLadderDocument`

```text
ReactiveRLGCLadderDocument(time, source_voltages, *, R, L, G, C, length, cells, source_resistance, load_resistance, load_capacitance, load_branch_resistance, load_branch_inductance)
```

클래스. 설명: [coupled_reactive_startup_document](coupled_reactive_startup_document.md).

## `sipi.coupled_startup`

### `coupled_rlgc_ladder_response`

```text
coupled_rlgc_ladder_response(time, source_voltages, *, R, L, G, C, length, cells, source_resistance, load_resistance)
```

함수. 설명: [coupled_startup](coupled_startup.md).

### `CoupledRLGCLadderResponse`

```text
CoupledRLGCLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, power_balance_relative_error: float) -> None
```

클래스. 설명: [coupled_startup](coupled_startup.md).

## `sipi.coupled_startup_document`

### `CoupledRLGCLadderDocument`

```text
CoupledRLGCLadderDocument(time, source_voltages, *, R, L, G, C, length, cells, source_resistance, load_resistance)
```

클래스. 설명: [coupled_startup_document](coupled_startup_document.md).

## `sipi.crosssection`

### `CrossSection`

```text
CrossSection(layers, traces, width: 'float', *, bottom: 'str' = 'ground', top: 'str' = 'open', sides: 'str' = 'open', dielectric_regions=())
```

클래스. 설명: [overview](overview.md).

### `Layer`

```text
Layer(name: 'str', thickness: 'float', eps_r: 'float' = 1.0, tan_delta: 'float' = 0.0) -> None
```

클래스. 설명: [overview](overview.md).

### `MeshedCrossSection`

```text
MeshedCrossSection(mesh: 'Mesh', eps_r: 'np.ndarray', tan_delta: 'np.ndarray', signals: 'dict', ground: 'np.ndarray') -> None
```

클래스. 설명: [overview](overview.md).

### `Trace`

```text
Trace(name: 'str', x: 'float', width: 'float', y: 'float', thickness: 'float' = 0.0, ground: 'bool' = False, top_width: 'float | None' = None) -> None
```

클래스. 설명: [panel_shape_faces](panel_shape_faces.md).

## `sipi.debye_capacitive_startup`

### `DebyeCapacitiveLadderResponse`

```text
DebyeCapacitiveLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, polarization_voltage: numpy.ndarray, polarization_charge: numpy.ndarray, polarization_current: numpy.ndarray, polarization_energy: numpy.ndarray, polarization_energy_rate: numpy.ndarray, relaxation_loss: numpy.ndarray, power_balance_relative_error: float, total_power_balance_relative_error: float, load_capacitor_current: numpy.ndarray, load_capacitor_energy: numpy.ndarray, load_capacitor_power: numpy.ndarray) -> None
```

클래스. 설명: [startup_waves](startup_waves.md).

### `psd_coupled_debye_capacitive_ladder_response`

```text
psd_coupled_debye_capacitive_ladder_response(time, source_voltages, *, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance, load_capacitance)
```

함수. 설명: [debye_capacitive_startup](debye_capacitive_startup.md).

## `sipi.debye_capacitive_startup_document`

### `DebyeCapacitiveLadderDocument`

```text
DebyeCapacitiveLadderDocument(time, source_voltages, *, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance, load_capacitance)
```

클래스. 설명: [debye_capacitive_startup_document](debye_capacitive_startup_document.md).

## `sipi.debye_reactive_startup`

### `DebyeReactiveLadderResponse`

```text
DebyeReactiveLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, polarization_voltage: numpy.ndarray, polarization_charge: numpy.ndarray, polarization_current: numpy.ndarray, polarization_energy: numpy.ndarray, polarization_energy_rate: numpy.ndarray, relaxation_loss: numpy.ndarray, power_balance_relative_error: float, total_power_balance_relative_error: float, load_capacitor_current: numpy.ndarray, load_capacitor_energy: numpy.ndarray, load_capacitor_power: numpy.ndarray, load_branch_current: numpy.ndarray, load_branch_energy: numpy.ndarray, load_branch_energy_rate: numpy.ndarray, load_branch_resistor_loss: numpy.ndarray) -> None
```

클래스. 설명: [startup_waves](startup_waves.md).

### `psd_coupled_debye_reactive_ladder_response`

```text
psd_coupled_debye_reactive_ladder_response(time, source_voltages, *, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance, load_capacitance, load_branch_resistance, load_branch_inductance)
```

함수. 설명: [debye_reactive_startup](debye_reactive_startup.md).

## `sipi.debye_reactive_startup_document`

### `DebyeReactiveLadderDocument`

```text
DebyeReactiveLadderDocument(time, source_voltages, *, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance, load_capacitance, load_branch_resistance, load_branch_inductance)
```

클래스. 설명: [debye_reactive_startup_document](debye_reactive_startup_document.md).

## `sipi.debye_startup`

### `debye_rlgc_ladder_response`

```text
debye_rlgc_ladder_response(time, source_voltages, *, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance)
```

함수. 설명: [debye_startup](debye_startup.md).

### `DebyeRLGCLadderResponse`

```text
DebyeRLGCLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, polarization_voltage: numpy.ndarray, polarization_charge: numpy.ndarray, polarization_current: numpy.ndarray, polarization_energy: numpy.ndarray, polarization_energy_rate: numpy.ndarray, relaxation_loss: numpy.ndarray, power_balance_relative_error: float, total_power_balance_relative_error: float) -> None
```

클래스. 설명: [startup_waves](startup_waves.md).

## `sipi.debye_startup_document`

### `DebyeRLGCLadderDocument`

```text
DebyeRLGCLadderDocument(time, source_voltages, *, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance)
```

클래스. 설명: [debye_startup_document](debye_startup_document.md).

## `sipi.design`

### `DesignEvaluation`

```text
DesignEvaluation(parameter: 'float', impedance: 'float', stage: 'str') -> None
```

클래스. 설명: [design](design.md).

### `GoalMeshSizeLimitError`

```text
GoalMeshSizeLimitError(message, history, *, parameter, stage, cause_type, input_json, material_evaluation_json=None)
```

클래스. 설명: [design](design.md).

### `GoalSeekError`

```text
GoalSeekError(message, history)
```

클래스. 설명: [design](design.md).

### `ImpedanceDesign`

```text
ImpedanceDesign(parameter: 'float', target: 'float', impedance: 'float', refined_impedance: 'float', quantity: 'str', document: 'CrossSectionDocument | CornerCrossSectionDocument', history: 'tuple[DesignEvaluation, ...]', material_evaluation_json: 'str | None' = None, basis: 'str | None' = None, search_parameter: 'float | None' = None) -> None
```

클래스. 설명: [design](design.md).

### `seek_impedance`

```text
seek_impedance(factory, bounds, target, *, quantity='z0', tolerance=0.1, mesh=None, max_evaluations=40, frequency=None, materials=None, material_factory=None, return_line=False, search_tolerance=None, refinement=None, max_points=INHERIT)
```

함수. 설명: [design](design.md).

## `sipi.design_document`

### `ImpedanceDesignDocument`

```text
ImpedanceDesignDocument(template, parameters, *, variable, bounds, target, quantity='z0', tolerance=0.1, max_evaluations=40, mesh=None, fixed_pitch_m=None, fixed_plane_spacing_m=None, frequency=None, materials=None, material_variables=None, search_tolerance=None, refinement=None, box_rule='v1')
```

클래스. 설명: [design](design.md).

## `sipi.document`

### `CrossSectionDocument`

```text
CrossSectionDocument(section: 'CrossSection', *, mesh=None)
```

클래스. 설명: [default_line](default_line.md).

## `sipi.eye_diagram`

### `bit_eye`

```text
bit_eye(pulse: 'TimeResponse', bits, *, amplitude=1.0, dfe_taps=0, aggressors=(), post_cursors=None, voltage_bins=256, block_bits=4096, max_seconds=30.0, should_stop: 'Callable[[], bool] | None' = None, mask: 'EyeMask | None' = None, mask_centre_ui=0.0, dfe_limit=None) -> 'BitEye'
```

함수. 설명: [eye_document](eye_document.md).

### `BitEye`

```text
BitEye(metrics: 'EyeMetrics', histogram: 'np.ndarray', voltage_edges: 'np.ndarray', dfe_weights: 'np.ndarray', bits: 'int', mask: 'MaskResult | None' = None) -> None
```

클래스. 설명: [eye_diagram](eye_diagram.md).

### `ctle_spectrum`

```text
ctle_spectrum(frequency, *, dc_gain_db, fz, fp1, fp2, dc_gain2_db=None, f_lf=None)
```

함수. 설명: [eye_diagram](eye_diagram.md).

### `Cursors`

```text
Cursors(phase: 'np.ndarray', lags: 'np.ndarray', values: 'np.ndarray', peak: 'int') -> None
```

클래스. 설명: [eye_diagram](eye_diagram.md).

### `cursors`

```text
cursors(pulse: 'TimeResponse', *, peak=None, post_cursors=None) -> 'Cursors'
```

함수. 설명: [eye_diagram](eye_diagram.md).

### `EyeCancelled`

```text
EyeCancelled(...)
```

클래스. 설명: [eye_document](eye_document.md).

### `EyeMask`

```text
EyeMask(points: 'object') -> None
```

클래스. 설명: [eye_diagram](eye_diagram.md).

### `EyeMetrics`

```text
EyeMetrics(phase: 'np.ndarray', heights: 'np.ndarray', best_phase: 'float', height: 'float', width: 'float') -> None
```

클래스. 설명: [eye_diagram](eye_diagram.md).

### `MaskResult`

```text
MaskResult(centre_phase_ui: 'float', centre_v: 'float', violations: 'int | None', margin_v: 'float', passed: 'bool') -> None
```

클래스. 설명: [eye_diagram](eye_diagram.md).

### `peak_distortion`

```text
peak_distortion(pulse: 'TimeResponse', *, amplitude=1.0, dfe_taps=0, aggressors=(), post_cursors=None, dfe_limit=None) -> 'PeakDistortion'
```

함수. 설명: [eye_diagram](eye_diagram.md).

### `PeakDistortion`

```text
PeakDistortion(metrics: 'EyeMetrics', dfe_weights: 'np.ndarray') -> None
```

클래스. 설명: [eye_diagram](eye_diagram.md).

### `prbs`

```text
prbs(order, bits=None)
```

함수. 설명: [eye_diagram](eye_diagram.md).

### `statistical_eye`

```text
statistical_eye(pulse: 'TimeResponse', *, amplitude=1.0, noise_sigma=0.0, dfe_taps=0, aggressors=(), post_cursors=None, rj=0.0, dj=0.0, sj=0.0, voltage_bins=512, isi_oversample=16, target_ber=1e-12, max_seconds=30.0, should_stop: 'Callable[[], bool] | None' = None, mask: 'EyeMask | None' = None, mask_centre_ui=0.0, dfe_limit=None) -> 'StatisticalEye'
```

함수. 설명: [eye_document](eye_document.md).

### `StatisticalEye`

```text
StatisticalEye(phase: 'np.ndarray', voltage: 'np.ndarray', ber: 'np.ndarray', target_ber: 'float', best_phase: 'float', height: 'float', width: 'float', dfe_weights: 'np.ndarray', mask: 'MaskResult | None' = None) -> None
```

클래스. 설명: [eye_diagram](eye_diagram.md).

### `tx_ffe`

```text
tx_ffe(pulse: 'TimeResponse', taps, main) -> 'TimeResponse'
```

함수. 설명: [eye_diagram](eye_diagram.md).

## `sipi.eye_document`

### `EyeDocument`

```text
EyeDocument(network, *, signal, link, tx, rx, time_domain, analysis, budgets)
```

클래스. 설명: [eye_document](eye_document.md).

### `EyeResult`

```text
EyeResult(input_json: 'str', network: 'LineNetwork', extraction: 'object | None', grid: 'TimeGrid', transfer: 'TerminatedTransfer', resampled: 'ResampledTransfer', pulse: 'TimeResponse', cursors: 'Cursors', network_diagnostics: 'NetworkDiagnostics', causality: 'CausalityReport', mode_conversion: 'ModeConversion | None', peak_distortion: 'PeakDistortion | Pam4PeakDistortion', bit_eye: 'BitEye | Pam4BitEye | None', statistical_eye: 'StatisticalEye | Pam4StatisticalEye | None', aggressor_names: 'tuple[str, ...]', band_edge_fraction: 'float' = 0.0, edge_jitter_eye: 'dict | None' = None, equalization_search: 'EqualizationSearch | None' = None) -> None
```

클래스. 설명: [eye_document](eye_document.md).

## `sipi.eye_engine`

### `causality_report`

```text
causality_report(response: 'TimeResponse') -> 'CausalityReport'
```

함수. 설명: [eye_engine](eye_engine.md).

### `CausalityReport`

```text
CausalityReport(precursor_energy_fraction: 'float', precursor_area_fraction: 'float', window_tail_energy_fraction: 'float', warnings: 'tuple[str, ...]') -> None
```

클래스. 설명: [eye_engine](eye_engine.md).

### `gaussian_limit`

```text
gaussian_limit(frequency, t20_80, *, delay=None) -> 'GaussianLimit'
```

함수. 설명: [eye_engine](eye_engine.md).

### `GaussianLimit`

```text
GaussianLimit(frequency: 'np.ndarray', spectrum: 'np.ndarray', sigma: 'float', delay: 'float') -> None
```

클래스. 설명: [eye_engine](eye_engine.md).

### `impulse_response`

```text
impulse_response(grid: 'TimeGrid', spectrum) -> 'TimeResponse'
```

함수. 설명: [eye_engine](eye_engine.md).

### `mode_conversion`

```text
mode_conversion(network: 'LineNetwork') -> 'ModeConversion'
```

함수. 설명: [eye_engine](eye_engine.md).

### `ModeConversion`

```text
ModeConversion(frequency: 'np.ndarray', scd21: 'np.ndarray', sdc21: 'np.ndarray') -> None
```

클래스. 설명: [eye_engine](eye_engine.md).

### `network_diagnostics`

```text
network_diagnostics(network: 'LineNetwork') -> 'NetworkDiagnostics'
```

함수. 설명: [eye_engine](eye_engine.md).

### `NetworkDiagnostics`

```text
NetworkDiagnostics(frequency: 'np.ndarray', sigma_max: 'np.ndarray', reciprocity_error: 'np.ndarray') -> None
```

클래스. 설명: [eye_engine](eye_engine.md).

### `pulse_response`

```text
pulse_response(grid: 'TimeGrid', spectrum) -> 'TimeResponse'
```

함수. 설명: [eye_diagram](eye_diagram.md).

### `resample_transfer`

```text
resample_transfer(frequency, transfer, grid: 'TimeGrid', *, dc, band_taper=0.1) -> 'ResampledTransfer'
```

함수. 설명: [eye_engine](eye_engine.md).

### `ResampledTransfer`

```text
ResampledTransfer(frequency: 'np.ndarray', transfer: 'np.ndarray', fitted_delay: 'float', data_band: 'float', nyquist: 'float', dc_value: 'float', dc_method: 'str', notes: 'tuple[str, ...]') -> None
```

클래스. 설명: [eye_engine](eye_engine.md).

### `terminated_transfer`

```text
terminated_transfer(network: 'LineNetwork', *, drive, observe, terminations=None) -> 'TerminatedTransfer'
```

함수. 설명: [eye_engine](eye_engine.md).

### `TerminatedTransfer`

```text
TerminatedTransfer(frequency: 'np.ndarray', transfer: 'np.ndarray', drive: 'np.ndarray', observe: 'np.ndarray', terminations: 'np.ndarray', port_names: 'tuple[str, ...]', condition_number: 'np.ndarray') -> None
```

클래스. 설명: [eye_engine](eye_engine.md).

### `TimeGrid`

```text
TimeGrid(unit_interval: 'float', samples_per_ui: 'int', window_ui: 'int', pre_ui: 'int' = 4) -> None
```

클래스. 설명: [eye_engine](eye_engine.md).

### `TimeResponse`

```text
TimeResponse(grid: 'TimeGrid', time: 'np.ndarray', values: 'np.ndarray', kind: 'str') -> None
```

클래스. 설명: [eye_engine](eye_engine.md).

## `sipi.fem_shape_adaptive_document`

### `FEMShapeAdaptiveResolutionDocument`

```text
FEMShapeAdaptiveResolutionDocument(line, *, outer_documents, tolerances, refinement_factor=0.5, max_levels=4, max_solves=8)
```

클래스. 설명: [fem_shape_adaptive_document](fem_shape_adaptive_document.md).

## `sipi.fem_shape_adaptive_resolution`

### `FEMShapeAdaptiveResolution`

```text
FEMShapeAdaptiveResolution(tolerances: collections.abc.Mapping, evaluations: tuple, comparisons: tuple, mesh_levels: int, expected_outer_evaluations: int, stop_reason: str, failure: sipi.line_resolution.ResolutionFailure | None = None) -> None
```

클래스. 설명: [fem_shape_adaptive_resolution](fem_shape_adaptive_resolution.md).

### `refine_fem_shape_line_resolution`

```text
refine_fem_shape_line_resolution(line, *, outer_documents, tolerances, refinement_factor=0.5, max_levels=4, max_solves=8)
```

함수. 설명: [fem_shape_adaptive_resolution](fem_shape_adaptive_resolution.md).

## `sipi.fem_shape_conductor`

### `fem_shape_current_factors`

```text
fem_shape_current_factors(mesh, signals, ground)
```

함수. 설명: [fem_shape_conductor](fem_shape_conductor.md).

### `FEMShapeCurrentError`

```text
FEMShapeCurrentError(message, *, stage, base=None, extension_parts=None, finite_difference_parts=None, samples=(), request=None, diagnostics=None)
```

클래스. 설명: [fem_shape_conductor](fem_shape_conductor.md).

### `FEMShapeCurrentFactors`

```text
FEMShapeCurrentFactors(base: sipi.conductor.SurfaceCurrentFactors, extension_parts: numpy.ndarray, finite_difference_parts: numpy.ndarray, step_m: float, samples: tuple, diagnostics: object) -> None
```

클래스. 설명: [fem_shape_loss](fem_shape_loss.md).

### `FEMShapeSample`

```text
FEMShapeSample(extension: int, group: int, level: int, sign: int, displacement_m: float, capacitance_per_permittivity: numpy.ndarray) -> None
```

클래스. 설명: [fem_shape_conductor](fem_shape_conductor.md).

## `sipi.fem_shape_goal`

### `FEMShapeLineQuantityDesign`

```text
FEMShapeLineQuantityDesign(parameter: float, target: float, tolerance: float, quantity: str, value: float, refined_value: float, history: tuple[sipi.line_goal.LineQuantityEvaluation, ...], result: sipi.line_model.TransmissionLineResult, refined_result: sipi.line_model.TransmissionLineResult) -> None
```

클래스. 설명: [fem_shape_goal](fem_shape_goal.md).

### `FEMShapeLineQuantityGoalError`

```text
FEMShapeLineQuantityGoalError(message, history, *, attempts, quantity, failed_parameter=None, stage, cause_type=None, input_json=None)
```

클래스. 설명: [fem_shape_goal](fem_shape_goal.md).

### `seek_fem_shape_line_quantity`

```text
seek_fem_shape_line_quantity(factory, bounds, target, *, quantity, tolerance, max_evaluations=40)
```

함수. 설명: [fem_shape_goal](fem_shape_goal.md).

## `sipi.fem_shape_goal_document`

### `FEMShapeLineQuantityDesignDocument`

```text
FEMShapeLineQuantityDesignDocument(study, *, target, tolerance, max_evaluations=40)
```

클래스. 설명: [fem_shape_goal_document](fem_shape_goal_document.md).

## `sipi.fem_shape_line`

### `FEMShapeLineError`

```text
FEMShapeLineError(cause, *, stage, input_json, factors, mesh_observation)
```

클래스. 설명: [fem_shape_line](fem_shape_line.md).

### `FEMShapeTransmissionLineDocument`

```text
FEMShapeTransmissionLineDocument(cross_section, frequency, *, materials, conductors, reference, ground_thickness, length, z_ref=50.0)
```

클래스. 설명: [fem_shape_line](fem_shape_line.md).

### `FEMShapeTransmissionLineResult`

```text
FEMShapeTransmissionLineResult(dielectric: 'DielectricSweep', conductor: 'ConductorLoss | BoundaryConductorLoss | FaceConductorLoss | None', network: 'LineNetwork', input_json: 'str', mesh_settings: 'Mapping', current_factors: sipi.fem_shape_conductor.FEMShapeCurrentFactors, mesh_json: str) -> None
```

클래스. 설명: [fem_shape_line](fem_shape_line.md).

## `sipi.fem_shape_loss`

### `fem_shape_conductor_loss_by_boundary`

```text
fem_shape_conductor_loss_by_boundary(section, frequency, *, conductors, reference, ground_thickness, **mesh_options)
```

함수. 설명: [fem_shape_loss](fem_shape_loss.md).

## `sipi.fem_shape_resolution`

### `assess_fem_shape_line_resolution`

```text
assess_fem_shape_line_resolution(line, *, outer_documents, tolerances, refinement_factor=0.5, max_solves=4)
```

함수. 설명: [fem_shape_resolution](fem_shape_resolution.md).

### `FEMShapeResolutionAssessment`

```text
FEMShapeResolutionAssessment(tolerances: collections.abc.Mapping, evaluations: tuple, comparisons: tuple, expected_evaluations: int, failure: sipi.line_resolution.ResolutionFailure | None = None) -> None
```

클래스. 설명: [fem_shape_resolution](fem_shape_resolution.md).

### `FEMShapeResolutionFailure`

```text
FEMShapeResolutionFailure(stage: str, input_json: str, kind: str, message: str, details_json: str | None = None) -> None
```

클래스. 설명: [fem_shape_resolution](fem_shape_resolution.md).

## `sipi.fem_shape_resolution_document`

### `FEMShapeResolutionDocument`

```text
FEMShapeResolutionDocument(line, *, outer_documents, tolerances, refinement_factor=0.5, max_solves=4)
```

클래스. 설명: [fem_shape_resolution_document](fem_shape_resolution_document.md).

## `sipi.fem_shape_study`

### `FEMShapeLineQuantityStudy`

```text
FEMShapeLineQuantityStudy(input_json: str, quantity: str, variable_names: tuple[str, ...], rows: tuple[sipi.line_study.LineQuantityStudyRow, ...], summary: object | None) -> None
```

클래스. 설명: [fem_shape_study](fem_shape_study.md).

### `FEMShapeLineQuantityStudyDocument`

```text
FEMShapeLineQuantityStudyDocument(study, *, conductors, reference, ground_thickness, quantity)
```

클래스. 설명: [fem_shape_study](fem_shape_study.md).

### `FEMShapeLineQuantityStudyRow`

```text
FEMShapeLineQuantityStudyRow(index: int, sample_values: tuple[float, ...], parameters_json: str | None, material_evaluation_json: str | None, input_json: str | None, value: float | None, phase: str, error_type: str | None, error: str | None, result: object | None = None, cause_details_json: str | None = None) -> None
```

클래스. 설명: [fem_shape_study](fem_shape_study.md).

## `sipi.grid_plate`

### `extract_grid_plate_capacitance`

```text
extract_grid_plate_capacitance(*, pitch, width, height, backside_depth, eps_r, cells_xy, cells_above, cells_below)
```

함수. 설명: [grid_plate](grid_plate.md).

### `grid_plate_cell`

```text
grid_plate_cell(*, pitch, width, height, backside_depth, eps_r, cells_xy, cells_above, cells_below)
```

함수. 설명: [grid_plate](grid_plate.md).

### `GridPlateCapacitance`

```text
GridPlateCapacitance(cell: sipi.grid_plate.GridPlateCell, field: sipi.capacitance3d.Capacitance3D) -> None
```

클래스. 설명: [grid_plate](grid_plate.md).

### `GridPlateCell`

```text
GridPlateCell(input_json: str, resolved_width: float, edge_cells: int, nodes: numpy.ndarray, tets: numpy.ndarray, plate_nodes: numpy.ndarray, ground_nodes: numpy.ndarray, mesh_volume_relative_error: float) -> None
```

클래스. 설명: [grid_plate](grid_plate.md).

## `sipi.grid_plate_document`

### `GridPlateCapacitanceDocument`

```text
GridPlateCapacitanceDocument(*, pitch, width, height, backside_depth, eps_r, cells_xy, cells_above, cells_below)
```

클래스. 설명: [grid_plate_document](grid_plate_document.md).

## `sipi.group_delay`

### `group_delay`

```text
group_delay(network, output_port, input_port, *, magnitude_floor=0.0, reference_delay_s=0.0)
```

함수. 설명: [group_delay](group_delay.md).

### `GroupDelay`

```text
GroupDelay(frequency: 'np.ndarray', group_delay_s: 'np.ndarray', valid: 'np.ndarray', unwrapped_phase_rad: 'np.ndarray', output_port: 'str', input_port: 'str', magnitude_floor: 'float', reference_delay_s: 'float') -> None
```

클래스. 설명: [group_delay](group_delay.md).

## `sipi.hybrid_parameters`

### `hybrid_network`

```text
hybrid_network(frequency, hybrid, *, z_ref, names=None)
```

함수. 설명: [hybrid_parameters](hybrid_parameters.md).

### `inverse_hybrid_network`

```text
inverse_hybrid_network(frequency, inverse_hybrid, *, z_ref, names=None)
```

함수. 설명: [hybrid_parameters](hybrid_parameters.md).

## `sipi.layered_metal`

### `layered_surface_impedance`

```text
layered_surface_impedance(frequency, *, conductivity, relative_permeability=1.0, layers=())
```

함수. 설명: [layered_metal](layered_metal.md).

### `LayeredSurfaceImpedance`

```text
LayeredSurfaceImpedance(frequency: numpy.ndarray, impedance: numpy.ndarray, skin_depth: numpy.ndarray, layers: tuple[sipi.layered_metal.MetalLayer, ...], conductivity: float, relative_permeability: float) -> None
```

클래스. 설명: [layered_metal](layered_metal.md).

### `MetalLayer`

```text
MetalLayer(thickness_m: float, conductivity: float, relative_permeability: float = 1.0) -> None
```

클래스. 설명: [layered_metal](layered_metal.md).

## `sipi.loss_inference`

### `infer_shunt_loss`

```text
infer_shunt_loss(frequency, *, alpha, R, L, C, max_error_np_per_m)
```

함수. 설명: [loss_inference](loss_inference.md).

### `ShuntLossInference`

```text
ShuntLossInference(propagation: sipi.propagation.LinePropagation, alpha_input: numpy.ndarray, resistance: numpy.ndarray, inductance: numpy.ndarray, capacitance: numpy.ndarray, conductance: numpy.ndarray, alpha_zero_shunt: numpy.ndarray, evaluations: numpy.ndarray, error_limit_np_per_m: float) -> None
```

클래스. 설명: [loss_inference](loss_inference.md).

## `sipi.lumped`

### `lumped_network`

```text
lumped_network(frequency, *, resistance=0.0, inductance=0.0, capacitance=None, placement='series', z_ref=50.0, port_names=('near', 'far'))
```

함수. 설명: [lumped_network](lumped_network.md).

### `LumpedNetworkDocument`

```text
LumpedNetworkDocument(frequency, *, resistance=0.0, inductance=0.0, capacitance=None, placement='series', z_ref=50.0, port_names=('near', 'far'))
```

클래스. 설명: [lumped_network](lumped_network.md).

## `sipi.mixed_startup`

### `coupled_mixed_source_ladder_response`

```text
coupled_mixed_source_ladder_response(time, sources, *, R, L, G, C, length, cells, load_resistance, load_capacitance, load_branch_resistance, load_branch_inductance)
```

함수. 설명: [mixed_startup](mixed_startup.md).

### `MixedSourceRLGCLadderResponse`

```text
MixedSourceRLGCLadderResponse(input_json: str, time: numpy.ndarray, source_values: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_series_resistor_loss: numpy.ndarray, source_shunt_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, power_balance_relative_error: float, load_capacitor_current: numpy.ndarray, load_capacitor_energy: numpy.ndarray, load_capacitor_power: numpy.ndarray, total_power_balance_relative_error: float, load_branch_current: numpy.ndarray, load_branch_energy: numpy.ndarray, load_branch_energy_rate: numpy.ndarray, load_branch_resistor_loss: numpy.ndarray) -> None
```

클래스. 설명: [startup_waves](startup_waves.md).

## `sipi.mixed_startup_document`

### `MixedSourceRLGCLadderDocument`

```text
MixedSourceRLGCLadderDocument(time, sources, *, R, L, G, C, length, cells, load_resistance, load_capacitance, load_branch_resistance, load_branch_inductance)
```

클래스. 설명: [mixed_startup_document](mixed_startup_document.md).

## `sipi.mixed_termination`

### `MixedTerminatedNetwork`

```text
MixedTerminatedNetwork(network: 'LineNetwork', kinds: 'tuple[str, ...]', source_voltages: 'np.ndarray', series_impedances: 'np.ndarray', source_currents: 'np.ndarray', shunt_admittances: 'np.ndarray', a: 'np.ndarray', b: 'np.ndarray', voltage: 'np.ndarray', current: 'np.ndarray', condition_number: 'np.ndarray', boundary_residual: 'np.ndarray', wave_residual: 'np.ndarray') -> None
```

클래스. 설명: [mixed_circuit](mixed_circuit.md).

### `terminate_mixed_network`

```text
terminate_mixed_network(network: 'LineNetwork', boundaries) -> 'MixedTerminatedNetwork'
```

함수. 설명: [mixed_termination](mixed_termination.md).

## `sipi.modes`

### `LineModes`

```text
LineModes(frequency: numpy.ndarray, names: tuple[str, ...], gamma: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, alpha_conductor: numpy.ndarray, alpha_dielectric: numpy.ndarray, overlap: numpy.ndarray, assignment_gap: numpy.ndarray) -> None
```

클래스. 설명: [modes](modes.md).

### `ModeTrackingError`

```text
ModeTrackingError(message, *, index, frequency)
```

클래스. 설명: [modes](modes.md).

### `rlgc_modes`

```text
rlgc_modes(frequency, *, R, L, G, C, names=None)
```

함수. 설명: [modes](modes.md).

## `sipi.multiconductor_boundary_startup`

### `MixedBoundaryMulticonductorRLGCLadderResponse`

```text
MixedBoundaryMulticonductorRLGCLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, power_balance_relative_error: float, total_power_balance_relative_error: float) -> None
```

클래스. 설명: [multiconductor_boundary_startup_waves](multiconductor_boundary_startup_waves.md).

### `multiconductor_boundary_ladder_response`

```text
multiconductor_boundary_ladder_response(time, source_voltages, *, signals, R, L, G, C, length, cells, source_resistance, load_resistance)
```

함수. 설명: [multiconductor_boundary_startup](multiconductor_boundary_startup.md).

## `sipi.multiconductor_boundary_startup_document`

### `MixedBoundaryMulticonductorRLGCLadderDocument`

```text
MixedBoundaryMulticonductorRLGCLadderDocument(time, source_voltages, *, signals, R, L, G, C, length, cells, source_resistance, load_resistance)
```

클래스. 설명: [multiconductor_boundary_startup_document](multiconductor_boundary_startup_document.md).

## `sipi.multiconductor_debye_capacitive_startup`

### `MulticonductorDebyeCapacitiveLadderResponse`

```text
MulticonductorDebyeCapacitiveLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, polarization_voltage: numpy.ndarray, polarization_charge: numpy.ndarray, polarization_current: numpy.ndarray, polarization_energy: numpy.ndarray, polarization_energy_rate: numpy.ndarray, relaxation_loss: numpy.ndarray, power_balance_relative_error: float, total_power_balance_relative_error: float, load_capacitor_current: numpy.ndarray, load_capacitor_energy: numpy.ndarray, load_capacitor_power: numpy.ndarray) -> None
```

클래스. 설명: [multiconductor_debye_capacitive_startup_waves](multiconductor_debye_capacitive_startup_waves.md).

### `psd_multiconductor_debye_capacitive_ladder_response`

```text
psd_multiconductor_debye_capacitive_ladder_response(time, source_voltages, *, signals, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance, load_capacitance)
```

함수. 설명: [multiconductor_debye_capacitive_startup](multiconductor_debye_capacitive_startup.md).

## `sipi.multiconductor_debye_capacitive_startup_document`

### `MulticonductorDebyeCapacitiveLadderDocument`

```text
MulticonductorDebyeCapacitiveLadderDocument(time, source_voltages, *, signals, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance, load_capacitance)
```

클래스. 설명: [multiconductor_debye_capacitive_startup_document](multiconductor_debye_capacitive_startup_document.md).

## `sipi.multiconductor_debye_mixed_startup`

### `MixedSourceMulticonductorDebyeReactiveLadderResponse`

```text
MixedSourceMulticonductorDebyeReactiveLadderResponse(input_json: str, time: numpy.ndarray, source_values: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_series_resistor_loss: numpy.ndarray, source_shunt_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, polarization_voltage: numpy.ndarray, polarization_charge: numpy.ndarray, polarization_current: numpy.ndarray, polarization_energy: numpy.ndarray, polarization_energy_rate: numpy.ndarray, relaxation_loss: numpy.ndarray, power_balance_relative_error: float, total_power_balance_relative_error: float, load_capacitor_current: numpy.ndarray, load_capacitor_energy: numpy.ndarray, load_capacitor_power: numpy.ndarray, load_branch_current: numpy.ndarray, load_branch_energy: numpy.ndarray, load_branch_energy_rate: numpy.ndarray, load_branch_resistor_loss: numpy.ndarray) -> None
```

클래스. 설명: [multiconductor_debye_mixed_startup_waves](multiconductor_debye_mixed_startup_waves.md).

### `psd_multiconductor_debye_mixed_reactive_ladder_response`

```text
psd_multiconductor_debye_mixed_reactive_ladder_response(time, sources, *, signals, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, load_resistance, load_capacitance, load_branch_resistance, load_branch_inductance)
```

함수. 설명: [multiconductor_debye_mixed_startup](multiconductor_debye_mixed_startup.md).

## `sipi.multiconductor_debye_mixed_startup_document`

### `MixedSourceMulticonductorDebyeReactiveLadderDocument`

```text
MixedSourceMulticonductorDebyeReactiveLadderDocument(time, sources, *, signals, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, load_resistance, load_capacitance, load_branch_resistance, load_branch_inductance)
```

클래스. 설명: [multiconductor_debye_mixed_startup_document](multiconductor_debye_mixed_startup_document.md).

## `sipi.multiconductor_debye_norton_startup`

### `NortonMulticonductorDebyeReactiveLadderResponse`

```text
NortonMulticonductorDebyeReactiveLadderResponse(input_json: str, time: numpy.ndarray, source_currents: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_shunt_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, polarization_voltage: numpy.ndarray, polarization_charge: numpy.ndarray, polarization_current: numpy.ndarray, polarization_energy: numpy.ndarray, polarization_energy_rate: numpy.ndarray, relaxation_loss: numpy.ndarray, power_balance_relative_error: float, total_power_balance_relative_error: float, load_capacitor_current: numpy.ndarray, load_capacitor_energy: numpy.ndarray, load_capacitor_power: numpy.ndarray, load_branch_current: numpy.ndarray, load_branch_energy: numpy.ndarray, load_branch_energy_rate: numpy.ndarray, load_branch_resistor_loss: numpy.ndarray) -> None
```

클래스. 설명: [multiconductor_debye_norton_startup_waves](multiconductor_debye_norton_startup_waves.md).

### `psd_multiconductor_debye_norton_reactive_ladder_response`

```text
psd_multiconductor_debye_norton_reactive_ladder_response(time, source_currents, *, signals, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_shunt_conductance, load_resistance, load_capacitance, load_branch_resistance, load_branch_inductance)
```

함수. 설명: [multiconductor_debye_norton_startup](multiconductor_debye_norton_startup.md).

## `sipi.multiconductor_debye_norton_startup_document`

### `NortonMulticonductorDebyeReactiveLadderDocument`

```text
NortonMulticonductorDebyeReactiveLadderDocument(time, source_currents, *, signals, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_shunt_conductance, load_resistance, load_capacitance, load_branch_resistance, load_branch_inductance)
```

클래스. 설명: [multiconductor_debye_norton_startup_document](multiconductor_debye_norton_startup_document.md).

## `sipi.multiconductor_debye_reactive_startup`

### `MulticonductorDebyeReactiveLadderResponse`

```text
MulticonductorDebyeReactiveLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, polarization_voltage: numpy.ndarray, polarization_charge: numpy.ndarray, polarization_current: numpy.ndarray, polarization_energy: numpy.ndarray, polarization_energy_rate: numpy.ndarray, relaxation_loss: numpy.ndarray, power_balance_relative_error: float, total_power_balance_relative_error: float, load_capacitor_current: numpy.ndarray, load_capacitor_energy: numpy.ndarray, load_capacitor_power: numpy.ndarray, load_branch_current: numpy.ndarray, load_branch_energy: numpy.ndarray, load_branch_energy_rate: numpy.ndarray, load_branch_resistor_loss: numpy.ndarray) -> None
```

클래스. 설명: [multiconductor_debye_reactive_startup_waves](multiconductor_debye_reactive_startup_waves.md).

### `psd_multiconductor_debye_reactive_ladder_response`

```text
psd_multiconductor_debye_reactive_ladder_response(time, source_voltages, *, signals, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance, load_capacitance, load_branch_resistance, load_branch_inductance)
```

함수. 설명: [multiconductor_debye_reactive_startup](multiconductor_debye_reactive_startup.md).

## `sipi.multiconductor_debye_reactive_startup_document`

### `MulticonductorDebyeReactiveLadderDocument`

```text
MulticonductorDebyeReactiveLadderDocument(time, source_voltages, *, signals, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance, load_capacitance, load_branch_resistance, load_branch_inductance)
```

클래스. 설명: [multiconductor_debye_reactive_startup_document](multiconductor_debye_reactive_startup_document.md).

## `sipi.multiconductor_debye_startup`

### `multiconductor_debye_rlgc_ladder_response`

```text
multiconductor_debye_rlgc_ladder_response(time, source_voltages, *, signals, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance)
```

함수. 설명: [multiconductor_debye_startup](multiconductor_debye_startup.md).

### `MulticonductorDebyeRLGCLadderResponse`

```text
MulticonductorDebyeRLGCLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, polarization_voltage: numpy.ndarray, polarization_charge: numpy.ndarray, polarization_current: numpy.ndarray, polarization_energy: numpy.ndarray, polarization_energy_rate: numpy.ndarray, relaxation_loss: numpy.ndarray, power_balance_relative_error: float, total_power_balance_relative_error: float) -> None
```

클래스. 설명: [multiconductor_debye_startup_waves](multiconductor_debye_startup_waves.md).

## `sipi.multiconductor_debye_startup_document`

### `MulticonductorDebyeRLGCLadderDocument`

```text
MulticonductorDebyeRLGCLadderDocument(time, source_voltages, *, signals, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance)
```

클래스. 설명: [multiconductor_debye_startup_document](multiconductor_debye_startup_document.md).

## `sipi.multiconductor_startup`

### `multiconductor_rlgc_ladder_response`

```text
multiconductor_rlgc_ladder_response(time, source_voltages, *, signals, R, L, G, C, length, cells, source_resistance, load_resistance)
```

함수. 설명: [multiconductor_startup](multiconductor_startup.md).

### `MulticonductorRLGCLadderResponse`

```text
MulticonductorRLGCLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, power_balance_relative_error: float, total_power_balance_relative_error: float) -> None
```

클래스. 설명: [startup_waves](startup_waves.md).

## `sipi.multiconductor_startup_document`

### `MulticonductorRLGCLadderDocument`

```text
MulticonductorRLGCLadderDocument(time, source_voltages, *, signals, R, L, G, C, length, cells, source_resistance, load_resistance)
```

클래스. 설명: [multiconductor_startup_document](multiconductor_startup_document.md).

## `sipi.network`

### `LineNetwork`

```text
LineNetwork(frequency: 'np.ndarray', s: 'np.ndarray', z_ref: 'np.ndarray', port_names: 'tuple[str, ...]', basis: 'str' = 'single-ended') -> None
```

클래스. 설명: [connection](connection.md).

### `quasistatic_network`

```text
quasistatic_network(parameters, frequency, *, length, R, z_ref=50.0)
```

함수. 설명: [network](network.md).

### `rlgc_network`

```text
rlgc_network(frequency, *, R, L, G, C, length, z_ref=50.0, names=None)
```

함수. 설명: [tdr](tdr.md).

## `sipi.network_document`

### `NetworkTransformDocument`

```text
NetworkTransformDocument(network, *, operations, schema='sipi.network-transforms/1')
```

클래스. 설명: [network_assembly](network_assembly.md).

### `NetworkTransformResult`

```text
NetworkTransformResult(network: 'LineNetwork', source_network: 'LineNetwork', input_json: 'str', extraction: 'object | None', fixture_networks: 'tuple[LineNetwork, ...]' = (), fixture_extractions: 'tuple[object | None, ...]' = ()) -> None
```

클래스. 설명: [network_document](network_document.md).

## `sipi.network_repair`

### `diagnose_network`

```text
diagnose_network(network, *, passivity_tolerance=0.0, causality=None, causality_bound=1.0)
```

함수. 설명: [network_repair](network_repair.md).

### `NetworkDiagnosis`

```text
NetworkDiagnosis(frequency: 'np.ndarray', max_singular_value: 'np.ndarray', reciprocity_residual: 'np.ndarray', passivity_tolerance: 'float', record: 'dict') -> None
```

클래스. 설명: [network_repair](network_repair.md).

### `NetworkRepair`

```text
NetworkRepair(original: 'LineNetwork', repaired: 'LineNetwork', changes: 'tuple', before: 'NetworkDiagnosis', after: 'NetworkDiagnosis') -> None
```

클래스. 설명: [network_repair](network_repair.md).

### `repair_network`

```text
repair_network(network, *, dc_method=None, dc_value=None, symmetrize=False, passivity_limit=None)
```

함수. 설명: [network_repair](network_repair.md).

## `sipi.norton_startup`

### `coupled_norton_reactive_ladder_response`

```text
coupled_norton_reactive_ladder_response(time, source_currents, *, R, L, G, C, length, cells, source_shunt_resistance, load_resistance, load_capacitance, load_branch_resistance, load_branch_inductance)
```

함수. 설명: [norton_startup](norton_startup.md).

### `NortonReactiveRLGCLadderResponse`

```text
NortonReactiveRLGCLadderResponse(input_json: str, time: numpy.ndarray, source_currents: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_shunt_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, power_balance_relative_error: float, load_capacitor_current: numpy.ndarray, load_capacitor_energy: numpy.ndarray, load_capacitor_power: numpy.ndarray, total_power_balance_relative_error: float, load_branch_current: numpy.ndarray, load_branch_energy: numpy.ndarray, load_branch_energy_rate: numpy.ndarray, load_branch_resistor_loss: numpy.ndarray) -> None
```

클래스. 설명: [startup_waves](startup_waves.md).

## `sipi.norton_startup_document`

### `NortonReactiveRLGCLadderDocument`

```text
NortonReactiveRLGCLadderDocument(time, source_currents, *, R, L, G, C, length, cells, source_shunt_resistance, load_resistance, load_capacitance, load_branch_resistance, load_branch_inductance)
```

클래스. 설명: [norton_startup_document](norton_startup_document.md).

## `sipi.norton_termination`

### `NortonTerminatedNetwork`

```text
NortonTerminatedNetwork(network: 'LineNetwork', source_currents: 'np.ndarray', termination_admittances: 'np.ndarray', a: 'np.ndarray', b: 'np.ndarray', voltage: 'np.ndarray', current: 'np.ndarray', condition_number: 'np.ndarray', kcl_residual: 'np.ndarray', wave_residual: 'np.ndarray') -> None
```

클래스. 설명: [norton_termination](norton_termination.md).

### `terminate_norton_network`

```text
terminate_norton_network(network, *, source_currents, termination_admittances=None)
```

함수. 설명: [norton_termination](norton_termination.md).

## `sipi.pair_design`

### `PairImpedanceDesign`

```text
PairImpedanceDesign(parameters: tuple[float, float], targets: tuple[float, float], tolerances: tuple[float, float], impedances: tuple[float, float], refined_impedances: tuple[float, float], input_json: str, refined_input_json: str, history: tuple[sipi.pair_design.PairImpedanceEvaluation, ...], material_evaluation_json: str | None = None) -> None
```

클래스. 설명: [pair_design](pair_design.md).

### `PairImpedanceEvaluation`

```text
PairImpedanceEvaluation(parameters: tuple[float, float], impedances: tuple[float, float], stage: str, input_json: str, material_evaluation_json: str | None = None) -> None
```

클래스. 설명: [pair_material_design](pair_material_design.md).

### `PairImpedanceGoalError`

```text
PairImpedanceGoalError(message, history, *, attempts, stage, failed_parameters=None, cause_type=None, input_json=None, material_evaluation_json=None)
```

클래스. 설명: [pair_design](pair_design.md).

### `seek_pair_impedances`

```text
seek_pair_impedances(factory, bounds, targets, *, tolerances, initial=None, mesh=None, max_evaluations=64, frequency=None, materials=None, material_factory=None)
```

함수. 설명: [pair_design](pair_design.md).

## `sipi.pair_design_document`

### `PairImpedanceDesignDocument`

```text
PairImpedanceDesignDocument(template, parameters, *, variables, bounds, targets, tolerances, initial=None, max_evaluations=64, mesh=None, fixed_pitch_m=None, fixed_plane_spacing_m=None, frequency=None, materials=None, material_variables=None, box_rule='v1')
```

클래스. 설명: [pair_design_document](pair_design_document.md).

## `sipi.panel_shape_face_conductor`

### `panel_shape_face_current_factors`

```text
panel_shape_face_current_factors(section, *, panels_per_edge=32, ground_modes=512, interpolation_degree=16, step_fraction=0.001)
```

함수. 설명: [panel_shape_faces](panel_shape_faces.md).

### `PanelShapeFaceCurrentError`

```text
PanelShapeFaceCurrentError(message, *, base, samples, request=None, step_parts=None)
```

클래스. 설명: [panel_shape_faces](panel_shape_faces.md).

### `PanelShapeFaceCurrentFactors`

```text
PanelShapeFaceCurrentFactors(base: sipi.panel_shape_conductor.PanelShapeCurrentFactors, trace_names: tuple, trace_ground: tuple, step_parts: numpy.ndarray, samples: tuple, diagnostics: object) -> None
```

클래스. 설명: [panel_shape_faces](panel_shape_faces.md).

## `sipi.parameter_network`

### `admittance_network`

```text
admittance_network(frequency, admittance, *, z_ref, names=None)
```

함수. 설명: [parameter_network](parameter_network.md).

### `impedance_network`

```text
impedance_network(frequency, impedance, *, z_ref, names=None)
```

함수. 설명: [parameter_network](parameter_network.md).

## `sipi.partitioned_capacitance`

### `extract_partitioned_capacitance_3d`

```text
extract_partitioned_capacitance_3d(mesh, *, eps_r=1.0, conductors, ground) -> sipi.capacitance3d.Capacitance3D
```

함수. 설명: [partitioned_capacitance](partitioned_capacitance.md).

## `sipi.periodic`

### `periodic_impulse`

```text
periodic_impulse(network: 'LineNetwork') -> 'PeriodicImpulse'
```

함수. 설명: [periodic](periodic.md).

### `periodic_response`

```text
periodic_response(network: 'LineNetwork', incident) -> 'PeriodicResponse'
```

함수. 설명: [periodic](periodic.md).

### `PeriodicImpulse`

```text
PeriodicImpulse(lag: 'np.ndarray', period: 'float', dt: 'float', weights: 'np.ndarray', z_ref: 'np.ndarray', port_names: 'tuple[str, ...]', basis: 'str') -> None
```

클래스. 설명: [periodic](periodic.md).

### `PeriodicResponse`

```text
PeriodicResponse(time: 'np.ndarray', period: 'float', dt: 'float', incident: 'np.ndarray', reflected: 'np.ndarray', voltage: 'np.ndarray', current: 'np.ndarray', z_ref: 'np.ndarray', port_names: 'tuple[str, ...]', basis: 'str') -> None
```

클래스. 설명: [periodic_mixed](periodic_mixed.md).

## `sipi.periodic_mixed`

### `periodic_mixed_response`

```text
periodic_mixed_response(network: 'LineNetwork', boundaries) -> 'PeriodicMixedResponse'
```

함수. 설명: [periodic_mixed](periodic_mixed.md).

### `PeriodicMixedResponse`

```text
PeriodicMixedResponse(source_voltages: 'np.ndarray', source_currents: 'np.ndarray', termination_voltages: 'np.ndarray', termination_currents: 'np.ndarray', response: 'PeriodicResponse', frequency_solution: 'MixedTerminatedNetwork') -> None
```

클래스. 설명: [periodic_mixed](periodic_mixed.md).

## `sipi.periodic_norton`

### `periodic_norton_response`

```text
periodic_norton_response(network: 'LineNetwork', *, source_currents, termination_admittances=None) -> 'PeriodicNortonResponse'
```

함수. 설명: [periodic_norton](periodic_norton.md).

### `PeriodicNortonResponse`

```text
PeriodicNortonResponse(source_currents: 'np.ndarray', termination_currents: 'np.ndarray', response: 'PeriodicResponse', frequency_solution: 'NortonTerminatedNetwork') -> None
```

클래스. 설명: [periodic_norton](periodic_norton.md).

## `sipi.periodic_termination`

### `periodic_terminated_response`

```text
periodic_terminated_response(network: 'LineNetwork', *, source_voltages, terminations=None) -> 'PeriodicTerminatedResponse'
```

함수. 설명: [periodic_termination](periodic_termination.md).

### `PeriodicTerminatedResponse`

```text
PeriodicTerminatedResponse(source_voltages: 'np.ndarray', termination_voltages: 'np.ndarray', response: 'PeriodicResponse', frequency_solution: 'TerminatedNetwork') -> None
```

클래스. 설명: [periodic_circuit](periodic_circuit.md).

## `sipi.plane`

### `circle`

```text
circle(center, radius: 'float', n: 'int' = 32) -> 'Circle'
```

함수. 설명: [plane_pair](plane_pair.md).

### `edge`

```text
edge(p0, p1) -> '_Edge'
```

함수. 설명: [tdr](tdr.md).

### `IRDropResult`

```text
IRDropResult(mesh: 'Mesh', potential: 'np.ndarray', current_density: 'np.ndarray', sheet_current: 'np.ndarray', power_loss: 'float', terminals: 'dict', thickness: 'float', temperature: 'np.ndarray | None' = None, element_conductivity: 'np.ndarray | None' = None, thermal: 'object' = None) -> None
```

클래스. 설명: [overview](overview.md).

### `PowerPlane`

```text
PowerPlane(outline, thickness: 'float', *, conductivity: 'float' = 58000000.0, holes=(), sources=(), sinks=(), thermal=None)
```

클래스. 설명: [overview](overview.md).

### `rectangle_outline`

```text
rectangle_outline(x0: 'float', y0: 'float', x1: 'float', y1: 'float') -> 'np.ndarray'
```

함수. 설명: [plane_pair](plane_pair.md).

### `Sink`

```text
Sink(name: 'str', shape: 'object', current: 'float') -> None
```

클래스. 설명: [overview](overview.md).

### `Source`

```text
Source(name: 'str', shape: 'object', voltage: 'float') -> None
```

클래스. 설명: [norton_startup](norton_startup.md).

## `sipi.plane_pair`

### `dielectric_kk_mismatch`

```text
dielectric_kk_mismatch(model, f_min: 'float', f_max: 'float', *, points_per_decade: 'int' = 60, margin_decades: 'float' = 8.0)
```

함수. 설명: [plane_pair](plane_pair.md).

### `PlaneImpedance`

```text
PlaneImpedance(frequency: 'np.ndarray', z: 'np.ndarray', port_names: 'tuple', method: 'str', diagnostics: 'dict') -> None
```

클래스. 설명: [plane_pair](plane_pair.md).

### `PlaneModes`

```text
PlaneModes(wavenumber: 'np.ndarray', frequency: 'np.ndarray') -> None
```

클래스. 설명: [plane_pair](plane_pair.md).

### `PlanePair`

```text
PlanePair(outline, separation: 'float', dielectric, *, holes=(), ports=(), conductivity: 'float | None' = 58000000.0, thickness: 'float' = 3.5e-05, surface_impedance: 'str' = 'skin', rim: 'str' = 'open', shorts=())
```

클래스. 설명: [plane_pair](plane_pair.md).

### `PlanePairWarning`

```text
PlanePairWarning(...)
```

클래스. 설명: [plane_pair](plane_pair.md).

### `PlanePort`

```text
PlanePort(name: 'str', shape: 'object', contact: 'str' = 'patch') -> None
```

클래스. 설명: [plane_pair](plane_pair.md).

## `sipi.polygons`

### `DielectricRegion`

```text
DielectricRegion(name: str, vertices: tuple, eps_r: float = 1.0, tan_delta: float = 0.0) -> None
```

클래스. 설명: [polygon_sections](polygon_sections.md).

### `PolygonTrace`

```text
PolygonTrace(name: str, vertices: tuple, ground: bool = False) -> None
```

클래스. 설명: [polygon_sections](polygon_sections.md).

## `sipi.propagation`

### `LinePropagation`

```text
LinePropagation(frequency: numpy.ndarray, modes: tuple[str, ...], gamma: numpy.ndarray, z_characteristic: numpy.ndarray, alpha_conductor: numpy.ndarray, alpha_dielectric: numpy.ndarray) -> None
```

클래스. 설명: [propagation](propagation.md).

### `rlgc_propagation`

```text
rlgc_propagation(frequency, *, R, L, G, C)
```

함수. 설명: [propagation](propagation.md).

## `sipi.psd_debye_startup`

### `psd_coupled_debye_rlgc_ladder_response`

```text
psd_coupled_debye_rlgc_ladder_response(time, source_voltages, *, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance)
```

함수. 설명: [psd_debye_startup](psd_debye_startup.md).

### `PSDCoupledDebyeRLGCLadderResponse`

```text
PSDCoupledDebyeRLGCLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, polarization_voltage: numpy.ndarray, polarization_charge: numpy.ndarray, polarization_current: numpy.ndarray, polarization_energy: numpy.ndarray, polarization_energy_rate: numpy.ndarray, relaxation_loss: numpy.ndarray, power_balance_relative_error: float, total_power_balance_relative_error: float) -> None
```

클래스. 설명: [startup_waves](startup_waves.md).

## `sipi.psd_debye_startup_document`

### `PSDCoupledDebyeRLGCLadderDocument`

```text
PSDCoupledDebyeRLGCLadderDocument(time, source_voltages, *, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance)
```

클래스. 설명: [psd_debye_startup_document](psd_debye_startup_document.md).

## `sipi.psd_multiconductor_debye_startup`

### `psd_multiconductor_debye_rlgc_ladder_response`

```text
psd_multiconductor_debye_rlgc_ladder_response(time, source_voltages, *, signals, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance)
```

함수. 설명: [psd_multiconductor_debye_startup](psd_multiconductor_debye_startup.md).

### `PSDMulticonductorDebyeRLGCLadderResponse`

```text
PSDMulticonductorDebyeRLGCLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, polarization_voltage: numpy.ndarray, polarization_charge: numpy.ndarray, polarization_current: numpy.ndarray, polarization_energy: numpy.ndarray, polarization_energy_rate: numpy.ndarray, relaxation_loss: numpy.ndarray, power_balance_relative_error: float, total_power_balance_relative_error: float) -> None
```

클래스. 설명: [psd_multiconductor_debye_startup_waves](psd_multiconductor_debye_startup_waves.md).

## `sipi.psd_multiconductor_debye_startup_document`

### `PSDMulticonductorDebyeRLGCLadderDocument`

```text
PSDMulticonductorDebyeRLGCLadderDocument(time, source_voltages, *, signals, R, L, G, C_inf, delta_C, relaxation_hz, length, cells, source_resistance, load_resistance)
```

클래스. 설명: [psd_multiconductor_debye_startup_document](psd_multiconductor_debye_startup_document.md).

## `sipi.quasistatic`

### `capacitance_matrix`

```text
capacitance_matrix(mesh: 'Mesh', eps_r, signals: 'dict', ground) -> 'np.ndarray'
```

함수. 설명: [tensor_electrostatics](tensor_electrostatics.md).

### `line_parameters`

```text
line_parameters(mesh: 'Mesh', eps_r, signals: 'dict', ground, tan_delta=0.0) -> 'LineParameters'
```

함수. 설명: [tensor_electrostatics](tensor_electrostatics.md).

### `LineParameters`

```text
LineParameters(names: 'tuple[str, ...]', C: 'np.ndarray', C0: 'np.ndarray', L: 'np.ndarray', C_loss: 'np.ndarray') -> None
```

클래스. 설명: [asymmetric_pair](asymmetric_pair.md).

## `sipi.rlgc_startup`

### `rlgc_ladder_response`

```text
rlgc_ladder_response(time, source_voltages, *, R, L, G, C, length, cells, source_resistance, load_resistance)
```

함수. 설명: [rlgc_startup](rlgc_startup.md).

### `RLGCLadderResponse`

```text
RLGCLadderResponse(input_json: str, time: numpy.ndarray, source_voltages: numpy.ndarray, node_voltage: numpy.ndarray, segment_current: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, energy: numpy.ndarray, energy_rate: numpy.ndarray, series_loss: numpy.ndarray, shunt_loss: numpy.ndarray, line_power: numpy.ndarray, source_power: numpy.ndarray, source_resistor_loss: numpy.ndarray, load_resistor_loss: numpy.ndarray, power_balance_relative_error: float) -> None
```

클래스. 설명: [startup_waves](startup_waves.md).

## `sipi.rlgc_startup_document`

### `RLGCLadderDocument`

```text
RLGCLadderDocument(time, source_voltages, *, R, L, G, C, length, cells, source_resistance, load_resistance)
```

클래스. 설명: [rlgc_startup_document](rlgc_startup_document.md).

## `sipi.sampled_design`

### `SampledImpedanceDesign`

```text
SampledImpedanceDesign(parameters: tuple[float, float], quantity: str, frequencies: tuple[float, ...], targets: tuple[float, ...], tolerances: tuple[float, ...], impedances: tuple[float, ...], refined_impedances: tuple[float, ...], input_json: str, refined_input_json: str, material_sweep_json: str, history: tuple[sipi.sampled_design.SampledImpedanceEvaluation, ...]) -> None
```

클래스. 설명: [sampled_design](sampled_design.md).

### `SampledImpedanceEvaluation`

```text
SampledImpedanceEvaluation(parameters: tuple[float, float], impedances: tuple[float, ...], stage: str, input_json: str, material_sweep_json: str, quantity: str) -> None
```

클래스. 설명: [sampled_design](sampled_design.md).

### `SampledImpedanceGoalError`

```text
SampledImpedanceGoalError(message, history, *, quantity, frequencies, attempts, stage, failed_parameters=None, cause_type=None, input_json=None, material_sweep_json=None)
```

클래스. 설명: [sampled_design](sampled_design.md).

### `seek_sampled_impedance`

```text
seek_sampled_impedance(factory, bounds, frequencies, targets, *, tolerances, quantity='z0', initial=None, mesh=None, max_evaluations=64, materials=None, material_factory=None)
```

함수. 설명: [sampled_design](sampled_design.md).

## `sipi.sampled_design_document`

### `SampledImpedanceDesignDocument`

```text
SampledImpedanceDesignDocument(template, parameters, *, variables, bounds, frequencies, targets, tolerances, quantity='z0', initial=None, max_evaluations=64, mesh=None, fixed_pitch_m=None, fixed_plane_spacing_m=None, materials=None, material_variables=None, box_rule='v1')
```

클래스. 설명: [sampled_design_document](sampled_design_document.md).

## `sipi.shape_face_conductor`

### `panel_shape_conductor_loss_by_face`

```text
panel_shape_conductor_loss_by_face(section, frequency, *, conductors, reference, ground_thickness, panels_per_edge=32, ground_modes=512, interpolation_degree=16, step_fraction=0.001)
```

함수. 설명: [shape_face_conductor](shape_face_conductor.md).

### `ShapeFaceConductorLoss`

```text
ShapeFaceConductorLoss(frequency: numpy.ndarray, R: numpy.ndarray, L_internal: numpy.ndarray, skin_depth: numpy.ndarray, roughness_factor: numpy.ndarray, surface_impedance: numpy.ndarray, metals: tuple, factors: sipi.panel_shape_face_conductor.PanelShapeFaceCurrentFactors, boundary_labels: tuple, boundary_parts: numpy.ndarray) -> None
```

클래스. 설명: [shape_face_conductor](shape_face_conductor.md).

## `sipi.shape_face_panel_line`

### `ShapeFacePanelLineError`

```text
ShapeFacePanelLineError(cause, *, stage, input_json, factors, settings)
```

클래스. 설명: [shape_face_panel_line](shape_face_panel_line.md).

### `ShapeFacePanelTransmissionLineDocument`

```text
ShapeFacePanelTransmissionLineDocument(cross_section, frequency, *, materials, conductors, reference, ground_thickness, length, z_ref=50.0, panels_per_edge=32, ground_modes=512, interpolation_degree=16, step_fraction=0.001)
```

클래스. 설명: [shape_face_panel_line](shape_face_panel_line.md).

### `ShapeFacePanelTransmissionLineResult`

```text
ShapeFacePanelTransmissionLineResult(dielectric: 'DielectricSweep', conductor: 'ConductorLoss | BoundaryConductorLoss | FaceConductorLoss | None', network: 'LineNetwork', input_json: 'str', mesh_settings: 'Mapping', current_factors: sipi.panel_shape_face_conductor.PanelShapeFaceCurrentFactors, panel_settings: object) -> None
```

클래스. 설명: [shape_face_panel_line](shape_face_panel_line.md).

## `sipi.shape_reference_conductor`

### `panel_shape_conductor_loss_with_reference_metals`

```text
panel_shape_conductor_loss_with_reference_metals(section, frequency, *, conductors, reference, ground_thickness, panels_per_edge=32, ground_modes=512, interpolation_degree=16, step_fraction=0.001)
```

함수. 설명: [shape_reference_conductor](shape_reference_conductor.md).

### `ShapeReferenceConductorLoss`

```text
ShapeReferenceConductorLoss(frequency: numpy.ndarray, R: numpy.ndarray, L_internal: numpy.ndarray, skin_depth: numpy.ndarray, roughness_factor: numpy.ndarray, surface_impedance: numpy.ndarray, metals: tuple[sipi.boundary_conductor.SurfaceMetal, ...], factors: sipi.panel_shape_conductor.PanelShapeCurrentFactors, boundary_labels: tuple[str, ...], boundary_parts: numpy.ndarray) -> None
```

클래스. 설명: [shape_reference_conductor](shape_reference_conductor.md).

## `sipi.shape_reference_panel_line`

### `ShapeReferencePanelTransmissionLineDocument`

```text
ShapeReferencePanelTransmissionLineDocument(cross_section, frequency, *, materials, conductors, reference, ground_thickness, length, z_ref=50.0, panels_per_edge=32, ground_modes=512, interpolation_degree=16, step_fraction=0.001)
```

클래스. 설명: [shape_reference_panel_line](shape_reference_panel_line.md).

## `sipi.shape_sampled_panel_pair_goal_document`

### `ShapeSampledPanelForwardPairDesignDocument`

```text
ShapeSampledPanelForwardPairDesignDocument(design, *, step_fraction=0.001)
```

클래스. 설명: [shape_sampled_panel_pair_goal_document](shape_sampled_panel_pair_goal_document.md).

## `sipi.startup`

### `lossless_line_response`

```text
lossless_line_response(time, *, source_times, source_voltages, z0_ohm, delay_s, source_resistance, load_resistance, max_terms=10000)
```

함수. 설명: [startup](startup.md).

### `LosslessLineResponse`

```text
LosslessLineResponse(time: numpy.ndarray, source_times: numpy.ndarray, source_voltages: numpy.ndarray, z0_ohm: float, delay_s: float, source_resistance: float, load_resistance: float | None, max_terms: int, terms: int, drive_voltage: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, forward_voltage: numpy.ndarray, backward_voltage: numpy.ndarray) -> None
```

클래스. 설명: [startup_waves](startup_waves.md).

## `sipi.startup_document`

### `LosslessStartupDocument`

```text
LosslessStartupDocument(time, *, source_times, source_voltages, z0_ohm, delay_s, source_resistance, load_resistance, max_terms=10000)
```

클래스. 설명: [startup_document](startup_document.md).

## `sipi.startup_waves`

### `startup_port_waves`

```text
startup_port_waves(response, *, z_ref)
```

함수. 설명: [startup_waves](startup_waves.md).

### `StartupPortWaves`

```text
StartupPortWaves(time: numpy.ndarray, voltage: numpy.ndarray, current: numpy.ndarray, z_ref: numpy.ndarray, incident: numpy.ndarray, reflected: numpy.ndarray, port_power: numpy.ndarray, port_names: tuple[str, ...], source_kind: str, voltage_reconstruction_relative_error: float, current_reconstruction_relative_error: float, power_balance_relative_error: float) -> None
```

클래스. 설명: [startup_waves](startup_waves.md).

## `sipi.startup_waves_document`

### `StartupPortWavesDocument`

```text
StartupPortWavesDocument(startup, *, z_ref, version=1)
```

클래스. 설명: [startup_waves_document](startup_waves_document.md).

## `sipi.strip_grid`

### `extract_strip_grid_capacitance`

```text
extract_strip_grid_capacitance(*, pitch, grid_width, trace_width, height, top_clearance, backside_depth, eps_substrate, eps_above, eps_below, transverse_periods, cells_per_pitch, cells_substrate, cells_above, cells_below)
```

함수. 설명: [strip_grid](strip_grid.md).

### `strip_grid_cell`

```text
strip_grid_cell(*, pitch, grid_width, trace_width, height, top_clearance, backside_depth, eps_substrate, eps_above, eps_below, transverse_periods, cells_per_pitch, cells_substrate, cells_above, cells_below)
```

함수. 설명: [strip_grid](strip_grid.md).

### `StripGridCapacitance`

```text
StripGridCapacitance(cell: sipi.strip_grid.StripGridCell, field: sipi.capacitance3d.Capacitance3D) -> None
```

클래스. 설명: [strip_grid](strip_grid.md).

### `StripGridCell`

```text
StripGridCell(input_json: str, resolved_grid_width: float, resolved_trace_width: float, grid_edge_cells: int, trace_edge_cells: int, nodes: numpy.ndarray, tets: numpy.ndarray, trace_nodes: numpy.ndarray, ground_nodes: numpy.ndarray, relative_permittivity: numpy.ndarray, mesh_volume_relative_error: float) -> None
```

클래스. 설명: [strip_grid](strip_grid.md).

## `sipi.strip_grid_document`

### `StripGridCapacitanceDocument`

```text
StripGridCapacitanceDocument(*, pitch, grid_width, trace_width, height, top_clearance, backside_depth, eps_substrate, eps_above, eps_below, transverse_periods, cells_per_pitch, cells_substrate, cells_above, cells_below)
```

클래스. 설명: [strip_grid_document](strip_grid_document.md).

## `sipi.tdr`

### `StepResponse`

```text
StepResponse(kind: 'str', entry: 'tuple[str, ...]', basis: 'str', reference_ohms: 'float', t20_80: 'float', time: 'np.ndarray', values: 'np.ndarray', impedance: 'np.ndarray | None', distance: 'np.ndarray | None', velocity: 'float | None', data_band: 'float', notes: 'tuple[str, ...]', peeled_impedance: 'np.ndarray | None' = None) -> None
```

클래스. 설명: [tdr](tdr.md).

### `tdr`

```text
tdr(network, port, *, t20_80, dt, duration, pre_time=0.0, dc='given', mixed_mode=False, band_taper=0.1, velocity=None, eps_eff=None, peel_until=None)
```

함수. 설명: [tdr](tdr.md).

### `tdt`

```text
tdt(network, input_port, output_port, *, t20_80, dt, duration, pre_time=0.0, dc='given', mixed_mode=False, band_taper=0.1, velocity=None, eps_eff=None)
```

함수. 설명: [tdr](tdr.md).

## `sipi.tdr_document`

### `TdrCancelled`

```text
TdrCancelled(...)
```

클래스. 설명: [tdr](tdr.md).

### `TdrDocument`

```text
TdrDocument(network, *, measurement, rise, time_domain, distance, budgets)
```

클래스. 설명: [tdr](tdr.md).

### `TdrResult`

```text
TdrResult(input_json: 'str', network: 'LineNetwork', extraction: 'object | None', step: 'StepResponse') -> None
```

클래스. 설명: [tdr](tdr.md).

## `sipi.templates`

### `asymmetric_coupled_coated_grounded_coplanar`

```text
asymmetric_coupled_coated_grounded_coplanar(*, left_width, right_width, gap, ground_gap, ground_width, substrate_height, eps_r, coating_height, coating_eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [asymmetric_coated_coplanar](asymmetric_coated_coplanar.md).

### `asymmetric_coupled_coated_microstrip`

```text
asymmetric_coupled_coated_microstrip(*, left_width, right_width, gap, substrate_height, eps_r, coating_height, coating_eps_r, left_thickness=0.0, right_thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [asymmetric_coated_microstrip](asymmetric_coated_microstrip.md).

### `asymmetric_coupled_coated_unbacked_coplanar`

```text
asymmetric_coupled_coated_unbacked_coplanar(*, left_width, right_width, gap, ground_gap, ground_width, substrate_height, eps_r, coating_height, coating_eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [asymmetric_coated_unbacked_coplanar](asymmetric_coated_unbacked_coplanar.md).

### `asymmetric_coupled_conformal_coated_grounded_coplanar`

```text
asymmetric_coupled_conformal_coated_grounded_coplanar(*, left_width, right_width, gap, ground_gap, ground_width, substrate_height, eps_r, coating_thickness, coating_eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [asymmetric_conformal_coplanar](asymmetric_conformal_coplanar.md).

### `asymmetric_coupled_conformal_coated_microstrip`

```text
asymmetric_coupled_conformal_coated_microstrip(*, left_width, right_width, gap, substrate_height, eps_r, coating_thickness, coating_eps_r, left_thickness=0.0, right_thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [asymmetric_conformal_microstrip](asymmetric_conformal_microstrip.md).

### `asymmetric_coupled_conformal_coated_unbacked_coplanar`

```text
asymmetric_coupled_conformal_coated_unbacked_coplanar(*, left_width, right_width, gap, ground_gap, ground_width, substrate_height, eps_r, coating_thickness, coating_eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [asymmetric_conformal_unbacked](asymmetric_conformal_unbacked.md).

### `asymmetric_coupled_coplanar_stripline`

```text
asymmetric_coupled_coplanar_stripline(*, left_width, right_width, gap, ground_gap, ground_width, plane_spacing, trace_height, eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, tan_delta=0.0, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [asymmetric_coplanar_stripline](asymmetric_coplanar_stripline.md).

### `asymmetric_coupled_grounded_coplanar`

```text
asymmetric_coupled_grounded_coplanar(*, left_width, right_width, gap, ground_gap, ground_width, substrate_height, eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, tan_delta=0.0, air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [asymmetric_coplanar](asymmetric_coplanar.md).

### `asymmetric_coupled_layered_coated_grounded_coplanar`

```text
asymmetric_coupled_layered_coated_grounded_coplanar(*, coating_height, coating_eps_r, coating_tan_delta=0.0, left_width, right_width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [layered_coated_coplanar](layered_coated_coplanar.md).

### `asymmetric_coupled_layered_coated_microstrip`

```text
asymmetric_coupled_layered_coated_microstrip(*, left_width, right_width, gap, lower_height, upper_height, lower_eps_r, upper_eps_r, coating_height, coating_eps_r, left_thickness=0.0, right_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [layered_coated_microstrip](layered_coated_microstrip.md).

### `asymmetric_coupled_layered_coated_unbacked_coplanar`

```text
asymmetric_coupled_layered_coated_unbacked_coplanar(*, coating_height, coating_eps_r, coating_tan_delta=0.0, left_width, right_width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [layered_coated_coplanar](layered_coated_coplanar.md).

### `asymmetric_coupled_layered_conformal_coated_grounded_coplanar`

```text
asymmetric_coupled_layered_conformal_coated_grounded_coplanar(*, coating_thickness, coating_eps_r, coating_tan_delta=0.0, left_width, right_width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [layered_conformal_coplanar](layered_conformal_coplanar.md).

### `asymmetric_coupled_layered_conformal_coated_microstrip`

```text
asymmetric_coupled_layered_conformal_coated_microstrip(*, left_width, right_width, gap, lower_height, upper_height, lower_eps_r, upper_eps_r, coating_thickness, coating_eps_r, left_thickness=0.0, right_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [layered_conformal_microstrip](layered_conformal_microstrip.md).

### `asymmetric_coupled_layered_conformal_coated_unbacked_coplanar`

```text
asymmetric_coupled_layered_conformal_coated_unbacked_coplanar(*, coating_thickness, coating_eps_r, coating_tan_delta=0.0, left_width, right_width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [layered_conformal_coplanar](layered_conformal_coplanar.md).

### `asymmetric_coupled_layered_coplanar_stripline`

```text
asymmetric_coupled_layered_coplanar_stripline(*, left_width, right_width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [study](study.md).

### `asymmetric_coupled_layered_grounded_coplanar`

```text
asymmetric_coupled_layered_grounded_coplanar(*, left_width, right_width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [layered_grounded_coplanar](layered_grounded_coplanar.md).

### `asymmetric_coupled_layered_microstrip`

```text
asymmetric_coupled_layered_microstrip(*, left_width, right_width, gap, lower_height, upper_height, lower_eps_r, upper_eps_r, left_thickness=0.0, right_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [asymmetric_layered_microstrip](asymmetric_layered_microstrip.md).

### `asymmetric_coupled_layered_stripline`

```text
asymmetric_coupled_layered_stripline(*, left_width, right_width, gap, lower_height, upper_height, lower_eps_r, upper_eps_r, left_thickness=0.0, right_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [study](study.md).

### `asymmetric_coupled_layered_unbacked_coplanar`

```text
asymmetric_coupled_layered_unbacked_coplanar(*, left_width, right_width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [layered_unbacked_coplanar](layered_unbacked_coplanar.md).

### `asymmetric_coupled_microstrip`

```text
asymmetric_coupled_microstrip(*, left_width, right_width, gap, substrate_height, eps_r, left_thickness=0.0, right_thickness=0.0, tan_delta=0.0, air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [asymmetric_pitch](asymmetric_pitch.md).

### `asymmetric_coupled_stripline`

```text
asymmetric_coupled_stripline(*, left_width, right_width, gap, plane_spacing, eps_r, left_thickness=0.0, right_thickness=0.0, tan_delta=0.0, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [asymmetric_stripline](asymmetric_stripline.md).

### `asymmetric_coupled_unbacked_coplanar`

```text
asymmetric_coupled_unbacked_coplanar(*, left_width, right_width, gap, ground_gap, ground_width, substrate_height, eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, left_top_width=None, right_top_width=None)
```

함수. 설명: [asymmetric_unbacked_coplanar](asymmetric_unbacked_coplanar.md).

### `asymmetric_layered_broadside_stripline`

```text
asymmetric_layered_broadside_stripline(*, lower_width, upper_width, gap, lower_height, upper_height, lower_eps_r, gap_eps_r, upper_eps_r, lower_thickness, upper_thickness, offset=0.0, lower_tan_delta=0.0, gap_tan_delta=0.0, upper_tan_delta=0.0, box_width=None)
```

함수. 설명: [asymmetric_broadside](asymmetric_broadside.md).

### `coated_grounded_coplanar`

```text
coated_grounded_coplanar(*, width, gap, ground_width, substrate_height, eps_r, coating_height, coating_eps_r, thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [coated_coplanar](coated_coplanar.md).

### `coated_unbacked_coplanar`

```text
coated_unbacked_coplanar(*, width, gap, ground_width, substrate_height, eps_r, coating_height, coating_eps_r, thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None)
```

함수. 설명: [coated_unbacked](coated_unbacked.md).

### `conformal_coated_grounded_coplanar`

```text
conformal_coated_grounded_coplanar(*, width, gap, ground_width, substrate_height, eps_r, coating_thickness, coating_eps_r, thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [conformal_coplanar](conformal_coplanar.md).

### `conformal_coated_microstrip`

```text
conformal_coated_microstrip(*, width, substrate_height, eps_r, coating_thickness, coating_eps_r, thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [conformal_coating](conformal_coating.md).

### `conformal_coated_unbacked_coplanar`

```text
conformal_coated_unbacked_coplanar(*, width, gap, ground_width, substrate_height, eps_r, coating_thickness, coating_eps_r, thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None)
```

함수. 설명: [conformal_coplanar](conformal_coplanar.md).

### `coplanar_stripline`

```text
coplanar_stripline(*, width, gap, ground_width, plane_spacing, trace_height, eps_r, thickness=0.0, tan_delta=0.0, box_width=None, top_width=None)
```

함수. 설명: [layered_coplanar_stripline](layered_coplanar_stripline.md).

### `coupled_coated_grounded_coplanar`

```text
coupled_coated_grounded_coplanar(*, width, gap, ground_gap, ground_width, substrate_height, eps_r, coating_height, coating_eps_r, thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [coated_coplanar](coated_coplanar.md).

### `coupled_coated_microstrip`

```text
coupled_coated_microstrip(*, width, gap, substrate_height, eps_r, coating_height, coating_eps_r, thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [coated_pair](coated_pair.md).

### `coupled_coated_unbacked_coplanar`

```text
coupled_coated_unbacked_coplanar(*, width, gap, ground_gap, ground_width, substrate_height, eps_r, coating_height, coating_eps_r, thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None)
```

함수. 설명: [coated_unbacked](coated_unbacked.md).

### `coupled_conformal_coated_grounded_coplanar`

```text
coupled_conformal_coated_grounded_coplanar(*, width, gap, ground_gap, ground_width, substrate_height, eps_r, coating_thickness, coating_eps_r, thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [conformal_coplanar](conformal_coplanar.md).

### `coupled_conformal_coated_microstrip`

```text
coupled_conformal_coated_microstrip(*, width, gap, substrate_height, eps_r, coating_thickness, coating_eps_r, thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [conformal_coating](conformal_coating.md).

### `coupled_conformal_coated_unbacked_coplanar`

```text
coupled_conformal_coated_unbacked_coplanar(*, width, gap, ground_gap, ground_width, substrate_height, eps_r, coating_thickness, coating_eps_r, thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None)
```

함수. 설명: [conformal_coplanar](conformal_coplanar.md).

### `coupled_coplanar_stripline`

```text
coupled_coplanar_stripline(*, width, gap, ground_gap, ground_width, plane_spacing, trace_height, eps_r, thickness=0.0, tan_delta=0.0, box_width=None, top_width=None)
```

함수. 설명: [coplanar_stripline](coplanar_stripline.md).

### `coupled_dual_stripline`

```text
coupled_dual_stripline(*, width, gap, lower_height, middle_height, upper_height, lower_eps_r, middle_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, middle_tan_delta=0.0, upper_tan_delta=0.0, box_width=None, top_width=None)
```

함수. 설명: [dual_stripline](dual_stripline.md).

### `coupled_grounded_coplanar`

```text
coupled_grounded_coplanar(*, width, gap, ground_gap, ground_width, substrate_height, eps_r, thickness=0.0, tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [coupled_coplanar](coupled_coplanar.md).

### `coupled_layered_coated_grounded_coplanar`

```text
coupled_layered_coated_grounded_coplanar(*, coating_height, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_coated_coplanar](layered_coated_coplanar.md).

### `coupled_layered_coated_microstrip`

```text
coupled_layered_coated_microstrip(*, width, gap, lower_height, upper_height, lower_eps_r, upper_eps_r, coating_height, coating_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_coated_microstrip](layered_coated_microstrip.md).

### `coupled_layered_coated_unbacked_coplanar`

```text
coupled_layered_coated_unbacked_coplanar(*, coating_height, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_coated_coplanar](layered_coated_coplanar.md).

### `coupled_layered_conformal_coated_grounded_coplanar`

```text
coupled_layered_conformal_coated_grounded_coplanar(*, coating_thickness, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_conformal_coplanar](layered_conformal_coplanar.md).

### `coupled_layered_conformal_coated_microstrip`

```text
coupled_layered_conformal_coated_microstrip(*, width, gap, lower_height, upper_height, lower_eps_r, upper_eps_r, coating_thickness, coating_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_conformal_microstrip](layered_conformal_microstrip.md).

### `coupled_layered_conformal_coated_unbacked_coplanar`

```text
coupled_layered_conformal_coated_unbacked_coplanar(*, coating_thickness, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_conformal_coplanar](layered_conformal_coplanar.md).

### `coupled_layered_coplanar_stripline`

```text
coupled_layered_coplanar_stripline(*, width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, box_width=None, top_width=None)
```

함수. 설명: [layered_coplanar_stripline](layered_coplanar_stripline.md).

### `coupled_layered_grounded_coplanar`

```text
coupled_layered_grounded_coplanar(*, width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_grounded_coplanar](layered_grounded_coplanar.md).

### `coupled_layered_microstrip`

```text
coupled_layered_microstrip(*, width, gap, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_microstrip](layered_microstrip.md).

### `coupled_layered_stripline`

```text
coupled_layered_stripline(*, width, gap, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, box_width=None, top_width=None)
```

함수. 설명: [layered_stripline](layered_stripline.md).

### `coupled_layered_unbacked_coplanar`

```text
coupled_layered_unbacked_coplanar(*, width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_unbacked_coplanar](layered_unbacked_coplanar.md).

### `coupled_microstrip`

```text
coupled_microstrip(*, width, gap, substrate_height, eps_r, thickness=0.0, tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [study](study.md).

### `coupled_unbacked_coplanar`

```text
coupled_unbacked_coplanar(*, width, gap, ground_gap, ground_width, substrate_height, eps_r, thickness=0.0, tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None)
```

함수. 설명: [study](study.md).

### `cutout_reference_microstrip`

```text
cutout_reference_microstrip(*, width, cutout_width, plane_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, plane_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [cutout_reference_microstrip](cutout_reference_microstrip.md).

### `dual_stripline`

```text
dual_stripline(*, width, lower_height, middle_height, upper_height, lower_eps_r, middle_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, middle_tan_delta=0.0, upper_tan_delta=0.0, box_width=None, top_width=None)
```

함수. 설명: [dual_stripline](dual_stripline.md).

### `grounded_coplanar`

```text
grounded_coplanar(*, width, gap, ground_width, substrate_height, eps_r, thickness=0.0, tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [one_sided_coplanar](one_sided_coplanar.md).

### `layered_broadside_stripline`

```text
layered_broadside_stripline(*, width, gap, lower_height, upper_height, lower_eps_r, gap_eps_r, upper_eps_r, thickness, offset=0.0, lower_tan_delta=0.0, gap_tan_delta=0.0, upper_tan_delta=0.0, box_width=None)
```

함수. 설명: [layered_broadside](layered_broadside.md).

### `layered_coated_grounded_coplanar`

```text
layered_coated_grounded_coplanar(*, coating_height, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_coated_coplanar](layered_coated_coplanar.md).

### `layered_coated_microstrip`

```text
layered_coated_microstrip(*, width, lower_height, upper_height, lower_eps_r, upper_eps_r, coating_height, coating_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_coated_microstrip](layered_coated_microstrip.md).

### `layered_coated_unbacked_coplanar`

```text
layered_coated_unbacked_coplanar(*, coating_height, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_coated_coplanar](layered_coated_coplanar.md).

### `layered_conformal_coated_grounded_coplanar`

```text
layered_conformal_coated_grounded_coplanar(*, coating_thickness, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_conformal_coplanar](layered_conformal_coplanar.md).

### `layered_conformal_coated_microstrip`

```text
layered_conformal_coated_microstrip(*, width, lower_height, upper_height, lower_eps_r, upper_eps_r, coating_thickness, coating_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_conformal_microstrip](layered_conformal_microstrip.md).

### `layered_conformal_coated_unbacked_coplanar`

```text
layered_conformal_coated_unbacked_coplanar(*, coating_thickness, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_conformal_coplanar](layered_conformal_coplanar.md).

### `layered_coplanar_stripline`

```text
layered_coplanar_stripline(*, width, gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, box_width=None, top_width=None)
```

함수. 설명: [layered_coplanar_stripline](layered_coplanar_stripline.md).

### `layered_grounded_coplanar`

```text
layered_grounded_coplanar(*, width, gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_grounded_coplanar](layered_grounded_coplanar.md).

### `layered_microstrip`

```text
layered_microstrip(*, width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_microstrip](layered_microstrip.md).

### `layered_stripline`

```text
layered_stripline(*, width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, box_width=None, top_width=None)
```

함수. 설명: [layered_stripline](layered_stripline.md).

### `layered_unbacked_coplanar`

```text
layered_unbacked_coplanar(*, width, gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None)
```

함수. 설명: [layered_unbacked_coplanar](layered_unbacked_coplanar.md).

### `microstrip`

```text
microstrip(*, width, substrate_height, eps_r, thickness=0.0, tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [default_line](default_line.md).

### `one_sided_grounded_coplanar`

```text
one_sided_grounded_coplanar(*, width, gap, ground_width, substrate_height, eps_r, thickness=0.0, tan_delta=0.0, air_height=None, box_width=None, top_width=None)
```

함수. 설명: [one_sided_coplanar](one_sided_coplanar.md).

### `split_gap_broadside_stripline`

```text
split_gap_broadside_stripline(*, lower_width, upper_width, lower_top_width, upper_top_width, gap, gap_lower_height, lower_height, upper_height, lower_eps_r, gap_lower_eps_r, gap_upper_eps_r, upper_eps_r, lower_thickness, upper_thickness, offset=0.0, lower_tan_delta=0.0, gap_lower_tan_delta=0.0, gap_upper_tan_delta=0.0, upper_tan_delta=0.0, box_width=None)
```

함수. 설명: [split_gap_broadside](split_gap_broadside.md).

### `stripline`

```text
stripline(*, width, plane_spacing, eps_r, thickness=0.0, tan_delta=0.0, box_width=None, top_width=None)
```

함수. 설명: [design](design.md).

### `tapered_layered_broadside_stripline`

```text
tapered_layered_broadside_stripline(*, lower_width, upper_width, lower_top_width, upper_top_width, gap, lower_height, upper_height, lower_eps_r, gap_eps_r, upper_eps_r, lower_thickness, upper_thickness, offset=0.0, lower_tan_delta=0.0, gap_tan_delta=0.0, upper_tan_delta=0.0, box_width=None)
```

함수. 설명: [tapered_broadside](tapered_broadside.md).

### `unbacked_coplanar`

```text
unbacked_coplanar(*, width, gap, ground_width, substrate_height, eps_r, thickness=0.0, tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None)
```

함수. 설명: [open_panel_line](open_panel_line.md).

## `sipi.termination`

### `terminate_ports`

```text
terminate_ports(network, loads)
```

함수. 설명: [named_connections](named_connections.md).

## `sipi.thick_grid_strip`

### `extract_thick_grid_strip_capacitance`

```text
extract_thick_grid_strip_capacitance(*, pitch, grid_width, trace_width, height, top_clearance, backside_depth, eps_substrate, eps_above, eps_below, transverse_periods, cells_per_pitch, cells_substrate, cells_above, cells_below, ground_thickness, cells_grid)
```

함수. 설명: [thick_grid_strip](thick_grid_strip.md).

### `thick_grid_strip_cell`

```text
thick_grid_strip_cell(*, pitch, grid_width, trace_width, height, top_clearance, backside_depth, eps_substrate, eps_above, eps_below, transverse_periods, cells_per_pitch, cells_substrate, cells_above, cells_below, ground_thickness, cells_grid)
```

함수. 설명: [thick_grid_strip](thick_grid_strip.md).

### `ThickGridStripCapacitance`

```text
ThickGridStripCapacitance(cell: sipi.thick_grid_strip.ThickGridStripCell, field: sipi.capacitance3d.Capacitance3D) -> None
```

클래스. 설명: [thick_grid_strip](thick_grid_strip.md).

### `ThickGridStripCell`

```text
ThickGridStripCell(input_json: str, resolved_grid_width: float, resolved_trace_width: float, grid_edge_cells: int, trace_edge_cells: int, nodes: numpy.ndarray, tets: numpy.ndarray, trace_nodes: numpy.ndarray, ground_nodes: numpy.ndarray, relative_permittivity: numpy.ndarray, mesh_volume_relative_error: float, uncut_num_nodes: int, uncut_num_tets: int, metal_volume: float, dielectric_volume: float) -> None
```

클래스. 설명: [thick_grid_strip](thick_grid_strip.md).

## `sipi.thick_grid_strip_document`

### `ThickGridStripCapacitanceDocument`

```text
ThickGridStripCapacitanceDocument(*, pitch, grid_width, trace_width, height, top_clearance, backside_depth, eps_substrate, eps_above, eps_below, transverse_periods, cells_per_pitch, cells_substrate, cells_above, cells_below, ground_thickness, cells_grid)
```

클래스. 설명: [thick_grid_strip_document](thick_grid_strip_document.md).

## `sipi.via`

### `Backdrill`

```text
Backdrill(depth: 'float', diameter: 'float') -> None
```

클래스. 설명: [via](via.md).

### `EquivalentRadius`

```text
EquivalentRadius(radius: 'float', method: 'str', mesh_nodes: 'int' = 0) -> None
```

클래스. 설명: [via](via.md).

### `ground_ring_equivalent_radius`

```text
ground_ring_equivalent_radius(drill_diameter, ring, *, refinement=0, method='auto')
```

함수. 설명: [via](via.md).

### `GroundViaRing`

```text
GroundViaRing(count: 'int', ring_radius: 'float', drill_diameter: 'float') -> None
```

클래스. 설명: [via](via.md).

### `Via`

```text
Via(metals: 'tuple', dielectrics: 'tuple', drill_diameter: 'float', pads: 'Mapping', antipads: 'Mapping', ground_vias: 'GroundViaRing', entry: 'str', exit: 'str', backdrill: 'Backdrill | None' = None) -> None
```

클래스. 설명: [via_tm0](via_tm0.md).

### `ViaCapacitance`

```text
ViaCapacitance(capacitance: 'float', energy_capacitance: 'float', sections: 'tuple', loss_tangents: 'tuple', mesh_nodes: 'int', coaxial: 'tuple' = (), end_capacitance: 'tuple' = (0.0, 0.0)) -> None
```

클래스. 설명: [via](via.md).

### `ViaDielectric`

```text
ViaDielectric(thickness: 'float', eps_r: 'float', tan_delta: 'float' = 0.0) -> None
```

클래스. 설명: [via](via.md).

### `ViaDocument`

```text
ViaDocument(via, frequency, *, z_ref=50.0, refinement=0)
```

클래스. 설명: [via](via.md).

### `ViaMetal`

```text
ViaMetal(name: 'str', role: 'str') -> None
```

클래스. 설명: [via](via.md).

### `ViaResult`

```text
ViaResult(network: 'LineNetwork', sections: 'tuple', capacitance: 'float', energy_capacitance: 'float', equivalent_radius: 'EquivalentRadius', inductance_per_length: 'float', f_max: 'float', f_max_basis: 'tuple', mesh_nodes: 'int', refinement: 'int', end_capacitance: 'tuple' = (0.0, 0.0), warnings: 'tuple' = ()) -> None
```

클래스. 설명: [via](via.md).

### `ViaSection`

```text
ViaSection(top: 'float', bottom: 'float', role: 'str', capacitance: 'float', inductance: 'float', loss_tangent: 'float', excess_capacitance: 'float' = 0.0) -> None
```

클래스. 설명: [via](via.md).

## `sipi.via_board`

### `Board`

```text
Board(outline: 'object', rim: 'str', via_position: 'tuple', ground_start_angle_deg: 'float' = 0.0) -> None
```

클래스. 설명: [via_board](via_board.md).

### `BoardVia`

```text
BoardVia(metals: 'tuple', dielectrics: 'tuple', drill_diameter: 'float', pads: 'Mapping', antipads: 'Mapping', ground_vias: 'GroundViaRing', entry: 'str', exit: 'str', backdrill: 'Backdrill | None' = None, board: 'Board | None' = None, plane_conductor: 'PlaneConductor | None' = None) -> None
```

클래스. 설명: [via_board](via_board.md).

### `BoardViaDocument`

```text
BoardViaDocument(via, frequency, *, z_ref=50.0, refinement=0)
```

클래스. 설명: [via_board](via_board.md).

### `BoardViaResult`

```text
BoardViaResult(network: 'LineNetwork', sections: 'tuple', capacitance: 'float', energy_capacitance: 'float', equivalent_radius: 'EquivalentRadius', inductance_per_length: 'float', f_max: 'float', f_max_basis: 'tuple', mesh_nodes: 'int', refinement: 'int', end_capacitance: 'tuple' = (0.0, 0.0), warnings: 'tuple' = (), cavities: 'tuple' = (), rim: 'str | None' = None) -> None
```

클래스. 설명: [via_board](via_board.md).

### `Cavity`

```text
Cavity(top_plane: 'str', bottom_plane: 'str', top: 'float', bottom: 'float', eps_eff: 'complex', sections: 'tuple', impedance: 'np.ndarray', resonances: 'tuple', mesh_nodes: 'int', solved_to_hz: 'float', warnings: 'tuple' = ()) -> None
```

클래스. 설명: [via_board](via_board.md).

### `PlaneConductor`

```text
PlaneConductor(conductivity: 'float' = 58000000.0, thickness: 'float' = 3.5e-05) -> None
```

클래스. 설명: [via_board](via_board.md).

## `sipi.via_pair`

### `DifferentialVia`

```text
DifferentialVia(metals: 'tuple', dielectrics: 'tuple', drill_diameter: 'float', pads: 'Mapping', antipads: 'Mapping', ground_vias: 'GroundViaRing', entry: 'str', exit: 'str', backdrill: 'Backdrill | None' = None, *, pitch: 'float') -> None
```

클래스. 설명: [via_pair](via_pair.md).

### `DifferentialViaDocument`

```text
DifferentialViaDocument(via, frequency, *, z_ref=50.0, refinement=0)
```

클래스. 설명: [via_pair](via_pair.md).

### `DifferentialViaResult`

```text
DifferentialViaResult(network: 'LineNetwork', sections: 'tuple', pair_capacitance: 'PairCapacitance', self_radius: 'EquivalentRadius', single_capacitance: 'float', single_energy_capacitance: 'float', f_max: 'float', f_max_basis: 'tuple', mesh_nodes: 'int', refinement: 'int', end_capacitance: 'tuple' = (0.0, 0.0), warnings: 'tuple' = ()) -> None
```

클래스. 설명: [network_assembly](network_assembly.md).

### `pair_capacitance_2d`

```text
pair_capacitance_2d(drill_diameter, pitch, ring, *, refinement=0)
```

함수. 설명: [via_pair](via_pair.md).

### `PairCapacitance`

```text
PairCapacitance(matrix: 'np.ndarray', asymmetry: 'float', mesh_nodes: 'int') -> None
```

클래스. 설명: [via_pair](via_pair.md).

### `PairSection`

```text
PairSection(top: 'float', bottom: 'float', role: 'str', capacitance: 'np.ndarray', inductance_per_length: 'np.ndarray', loss_tangent: 'float', excess_capacitance: 'float', odd_impedance: 'float', even_impedance: 'float') -> None
```

클래스. 설명: [via_pair](via_pair.md).

## `sipi.volume_grid_pair`

### `extract_volume_grid_pair_capacitance`

```text
extract_volume_grid_pair_capacitance(*, pitch, grid_width, trace_width, height, top_clearance, backside_depth, eps_substrate, eps_above, eps_below, transverse_periods, cells_per_pitch, cells_substrate, cells_above, cells_below, ground_thickness, cells_grid, trace_thickness, cells_trace, trace_gap)
```

함수. 설명: [volume_grid_pair](volume_grid_pair.md).

### `volume_grid_pair_cell`

```text
volume_grid_pair_cell(*, pitch, grid_width, trace_width, height, top_clearance, backside_depth, eps_substrate, eps_above, eps_below, transverse_periods, cells_per_pitch, cells_substrate, cells_above, cells_below, ground_thickness, cells_grid, trace_thickness, cells_trace, trace_gap)
```

함수. 설명: [volume_grid_pair](volume_grid_pair.md).

### `VolumeGridPairCapacitance`

```text
VolumeGridPairCapacitance(cell: sipi.volume_grid_pair.VolumeGridPairCell, field: sipi.capacitance3d.Capacitance3D) -> None
```

클래스. 설명: [volume_grid_pair](volume_grid_pair.md).

### `VolumeGridPairCell`

```text
VolumeGridPairCell(input_json: str, resolved_grid_width: float, resolved_trace_width: float, grid_edge_cells: int, trace_edge_cells: int, gap_edge_cells: int, resolved_trace_gap: float, nodes: numpy.ndarray, tets: numpy.ndarray, left_nodes: numpy.ndarray, right_nodes: numpy.ndarray, ground_nodes: numpy.ndarray, relative_permittivity: numpy.ndarray, mesh_volume_relative_error: float, uncut_num_nodes: int, uncut_num_tets: int, ground_metal_volume: float, trace_metal_volume: float, dielectric_volume: float) -> None
```

클래스. 설명: [volume_grid_pair](volume_grid_pair.md).

## `sipi.volume_grid_pair_document`

### `VolumeGridPairCapacitanceDocument`

```text
VolumeGridPairCapacitanceDocument(*, pitch, grid_width, trace_width, height, top_clearance, backside_depth, eps_substrate, eps_above, eps_below, transverse_periods, cells_per_pitch, cells_substrate, cells_above, cells_below, ground_thickness, cells_grid, trace_thickness, cells_trace, trace_gap)
```

클래스. 설명: [volume_grid_pair_document](volume_grid_pair_document.md).

## `sipi.volume_grid_strip`

### `extract_volume_grid_strip_capacitance`

```text
extract_volume_grid_strip_capacitance(*, pitch, grid_width, trace_width, height, top_clearance, backside_depth, eps_substrate, eps_above, eps_below, transverse_periods, cells_per_pitch, cells_substrate, cells_above, cells_below, ground_thickness, cells_grid, trace_thickness, cells_trace)
```

함수. 설명: [volume_grid_strip](volume_grid_strip.md).

### `volume_grid_strip_cell`

```text
volume_grid_strip_cell(*, pitch, grid_width, trace_width, height, top_clearance, backside_depth, eps_substrate, eps_above, eps_below, transverse_periods, cells_per_pitch, cells_substrate, cells_above, cells_below, ground_thickness, cells_grid, trace_thickness, cells_trace)
```

함수. 설명: [volume_grid_strip](volume_grid_strip.md).

### `VolumeGridStripCapacitance`

```text
VolumeGridStripCapacitance(cell: sipi.volume_grid_strip.VolumeGridStripCell, field: sipi.capacitance3d.Capacitance3D) -> None
```

클래스. 설명: [volume_grid_strip](volume_grid_strip.md).

### `VolumeGridStripCell`

```text
VolumeGridStripCell(input_json: str, resolved_grid_width: float, resolved_trace_width: float, grid_edge_cells: int, trace_edge_cells: int, nodes: numpy.ndarray, tets: numpy.ndarray, trace_nodes: numpy.ndarray, ground_nodes: numpy.ndarray, relative_permittivity: numpy.ndarray, mesh_volume_relative_error: float, uncut_num_nodes: int, uncut_num_tets: int, ground_metal_volume: float, trace_metal_volume: float, dielectric_volume: float) -> None
```

클래스. 설명: [volume_grid_strip](volume_grid_strip.md).

## `sipi.volume_grid_strip_document`

### `VolumeGridStripCapacitanceDocument`

```text
VolumeGridStripCapacitanceDocument(*, pitch, grid_width, trace_width, height, top_clearance, backside_depth, eps_substrate, eps_above, eps_below, transverse_periods, cells_per_pitch, cells_substrate, cells_above, cells_below, ground_thickness, cells_grid, trace_thickness, cells_trace)
```

클래스. 설명: [volume_grid_strip_document](volume_grid_strip_document.md).
