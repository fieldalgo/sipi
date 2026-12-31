# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Transport-independent execution of saved engine documents.

No file, network, process or browser operations occur here. Callers own process
isolation, cancellation and resource limits; an input-byte/sample budget alone
does not bound a field solve's memory or time.
"""
from __future__ import annotations

import json

import numpy as np

from ._mesh_input import INHERIT, check_max_points, point_limit
from ._validation import _unique_object, _integer, _reject_number, _float, _json_loads
from .document import CrossSectionDocument
from .template_document import TemplateSectionDocument
from .corner_document import CornerCrossSectionDocument
from .corner_study import CornerImpedanceStudyDocument
from .corner_goal_document import CornerImpedanceDesignDocument
from .quasistatic_line_document import QuasistaticLineDocument
from .study import ImpedanceStudyDocument
from .design_document import ImpedanceDesignDocument
from .design import GoalSeekError, GoalMeshSizeLimitError
from .aperture import ApertureDocument
from .aperture_section import ApertureSectionDocument
from .aperture_study import ApertureStudyDocument, ApertureDesignDocument, CapacitanceGoalError
from .line_model import TransmissionLineDocument
from .line_resolution_document import LineResolutionDocument, resolution_record
from .panel_resolution_document import PanelResolutionDocument
from .adaptive_panel_resolution_document import AdaptivePanelResolutionDocument
from .panel_line import PanelTransmissionLineDocument, PanelCurrentError
from .open_panel_line import OpenPanelTransmissionLineDocument
from .method_line import MethodTransmissionLineDocument
from .recovered_line import RecoveredTransmissionLineDocument
from .default_line import DefaultPanelTransmissionLineDocument
from .fem_shape_line import FEMShapeTransmissionLineDocument, FEMShapeLineError
from .corner_fem_line import CornerFEMShapeTransmissionLineDocument
from .two_ground_panel_line import TwoGroundPanelTransmissionLineDocument, TwoGroundPanelLineError
from .two_ground_conductor import TwoGroundConductorLoss
from .two_ground_face_panel_line import TwoGroundFacePanelTransmissionLineDocument
from .grounded_face_panel_line import GroundedFacePanelTransmissionLineDocument
from .grounded_corner_face_panel_line import GroundedCornerFacePanelTransmissionLineDocument
from .two_ground_corner_face_panel_line import TwoGroundCornerFacePanelTransmissionLineDocument
from .two_ground_linear_corner_face_panel_line import TwoGroundLinearCornerFacePanelTransmissionLineDocument
from .two_ground_harmonic_guard_corner_face_panel_line import TwoGroundHarmonicGuardCornerFacePanelTransmissionLineDocument
from .two_ground_harmonic_three_active_corner_face_panel_line import TwoGroundHarmonicThreeActiveCornerFacePanelTransmissionLineDocument
from .two_ground_pair_goal_document import TwoGroundForwardPairDesignDocument
from .two_ground_face_pair_goal_document import TwoGroundFaceForwardPairDesignDocument
from .two_ground_pair_study import TwoGroundForwardPairStudyDocument
from .two_ground_face_pair_study import TwoGroundFaceForwardPairStudyDocument
from .two_ground_pair_yield import TwoGroundForwardPairYieldDocument
from .two_ground_face_pair_yield import TwoGroundFaceForwardPairYieldDocument
from .two_ground_sampled_pair_yield import TwoGroundSampledForwardPairYieldDocument
from .two_ground_face_sampled_pair_yield import TwoGroundFaceSampledForwardPairYieldDocument
from .two_ground_sampled_pair_selection import TwoGroundSampledForwardPairSelectionDocument
from .two_ground_face_sampled_pair_selection import TwoGroundFaceSampledForwardPairSelectionDocument
from .two_ground_line_study import TwoGroundLineQuantityStudyDocument
from .two_ground_face_line_study import TwoGroundFaceLineQuantityStudyDocument
from .two_ground_corner_face_line_study import TwoGroundCornerFaceLineQuantityStudyDocument
from .two_ground_linear_corner_face_line_study import TwoGroundLinearCornerFaceLineQuantityStudyDocument
from .two_ground_line_goal_document import TwoGroundLineQuantityDesignDocument
from .two_ground_face_line_goal_document import TwoGroundFaceLineQuantityDesignDocument
from .two_ground_corner_face_line_goal_document import TwoGroundCornerFaceLineQuantityDesignDocument
from .two_ground_linear_corner_face_line_goal_document import TwoGroundLinearCornerFaceLineQuantityDesignDocument
from .two_ground_corner_face_line_goal import TwoGroundCornerFaceLineQuantityGoalError
from .two_ground_linear_corner_face_line_goal import TwoGroundLinearCornerFaceLineQuantityGoalError
from .two_ground_face_line_goal import TwoGroundFaceLineQuantityGoalError
from .two_ground_line_goal import TwoGroundLineQuantityGoalError
from .two_ground_line_yield import TwoGroundLineQuantityYieldDocument
from .two_ground_face_line_yield import TwoGroundFaceLineQuantityYieldDocument
from .two_ground_resolution_document import TwoGroundResolutionDocument
from .two_ground_face_resolution_document import TwoGroundFaceResolutionDocument
from .two_ground_corner_face_resolution_document import TwoGroundCornerFaceResolutionDocument
from .two_ground_linear_corner_face_resolution_document import TwoGroundLinearCornerFaceResolutionDocument
from .two_ground_harmonic_guard_corner_face_resolution_document import TwoGroundHarmonicGuardCornerFaceResolutionDocument
from .two_ground_harmonic_three_active_corner_face_resolution_document import TwoGroundHarmonicThreeActiveCornerFaceResolutionDocument
from .two_ground_sampled_pair_study import TwoGroundSampledForwardPairStudyDocument
from .two_ground_face_sampled_pair_study import TwoGroundFaceSampledForwardPairStudyDocument
from .two_ground_sampled_pair_goal_document import TwoGroundSampledForwardPairDesignDocument
from .two_ground_face_sampled_pair_goal_document import TwoGroundFaceSampledForwardPairDesignDocument
from .fem_shape_resolution_document import FEMShapeResolutionDocument
from .corner_fem_resolution_document import CornerFEMShapeResolutionDocument
from .fem_shape_adaptive_document import FEMShapeAdaptiveResolutionDocument
from .shape_panel_line import (ShapePanelTransmissionLineDocument, ShapePanelLineError,
                               shape_current_record)
from .shape_reference_panel_line import ShapeReferencePanelTransmissionLineDocument
from .shape_reference_conductor import ShapeReferenceConductorLoss
from .shape_face_conductor import ShapeFaceConductorLoss
from .shape_face_panel_line import (ShapeFacePanelTransmissionLineDocument, ShapeFacePanelLineError,
    shape_face_current_record)
from .shape_panel_resolution_document import ShapePanelResolutionDocument
from .adaptive_shape_panel_resolution_document import AdaptiveShapePanelResolutionDocument
from .adaptive_two_ground_face_resolution_document import AdaptiveTwoGroundFaceResolutionDocument
from .volume_line import VolumeLineDocument
from .lumped import LumpedNetworkDocument
from .assembly_document import NetworkAssemblyDocument
from .via import ViaDocument
from .via_pair import DifferentialViaDocument
from .via_board import BoardViaDocument
from .network_document import NetworkTransformDocument
from .circuit_document import CircuitDocument
from .modes import ModeTrackingError
from .capacitance3d_document import Capacitance3DDocument
from .band import NetworkBandDocument, BandAssessment
from .network_comparison import NetworkComparisonDocument, NetworkComparisonResult
from .pdn import PdnDocument
from .ir_drop_document import IRDropDocument, IRDropStackDocument
from .decap_selection import DecapSelectionDocument
from .com_document import ComEstimateDocument
from .length_design import LineLengthDesignDocument, LengthGoalError
from .ports3d_document import TEMPorts3DDocument
from .boundary_conductor import BoundaryConductorLoss
from .face_conductor import FaceConductorLoss
from .yield_assessment import ImpedanceYieldDocument
from .yield_design import YieldDesignDocument
from .dielectric_fit import DebyeFitDocument
from .roughness_fit_document import HurayFitDocument
from .loss_inference_document import ShuntLossInferenceDocument
from .tensor_dielectric_fit_document import TensorDebyeFitDocument
from .line_goal_document import LineQuantityDesignDocument
from .fem_shape_goal_document import FEMShapeLineQuantityDesignDocument
from .corner_fem_goal_document import CornerFEMShapeLineQuantityDesignDocument
from .fem_shape_goal import FEMShapeLineQuantityGoalError
from .line_goal import LineQuantityGoalError
from .fem_shape_study import FEMShapeLineQuantityStudyDocument
from .corner_fem_study import CornerFEMShapeLineQuantityStudyDocument
from .line_study import LineQuantityStudyDocument
from .line_yield import LineQuantityYieldDocument
from .periodic_document import PeriodicNetworkDocument
from .eye_document import EyeDocument
from .tdr_document import TdrDocument, TdrCancelled
from .eye_diagram import EyeCancelled
from .periodic_circuit import PeriodicCircuitDocument
from .norton_circuit import NortonCircuitDocument
from .mixed_circuit import MixedCircuitDocument
from .periodic_mixed_circuit import PeriodicMixedCircuitDocument
from .periodic_norton_circuit import PeriodicNortonCircuitDocument
from .conductivity_profile_document import ConductivityProfileDocument
from .pair_design_document import PairImpedanceDesignDocument
from .pair_design import PairImpedanceGoalError
from .pair_line_goal_document import ForwardPairDesignDocument
from .panel_pair_goal_document import PanelForwardPairDesignDocument
from .shape_panel_pair_goal_document import ShapePanelForwardPairDesignDocument
from .shape_sampled_panel_pair_goal_document import ShapeSampledPanelForwardPairDesignDocument
from .panel_pair_study import PanelForwardPairStudyDocument
from .shape_panel_pair_study import ShapePanelForwardPairStudyDocument
from .shape_sampled_panel_pair_study import ShapeSampledPanelForwardPairStudyDocument
from .sampled_panel_pair_study import SampledPanelForwardPairStudyDocument
from .panel_pair_yield import PanelForwardPairYieldDocument
from .shape_panel_pair_yield import ShapePanelForwardPairYieldDocument
from .shape_sampled_panel_pair_yield import ShapeSampledPanelForwardPairYieldDocument
from .panel_resolution_yield_document import PanelResolutionYieldDocument
from .sampled_panel_resolution_yield_document import SampledPanelResolutionYieldDocument
from .two_ground_face_sampled_resolution_yield_document import TwoGroundFaceSampledResolutionYieldDocument
from .sampled_panel_pair_yield import SampledPanelForwardPairYieldDocument
from .panel_pair_selection import PanelForwardPairSelectionDocument
from .sampled_panel_pair_selection import SampledPanelForwardPairSelectionDocument
from .sampled_panel_pair_goal_document import SampledPanelForwardPairDesignDocument
from .sampled_panel_pair_goal import SampledPanelForwardPairGoalError
from .pair_line_goal import ForwardPairGoalError
from .sampled_design_document import SampledImpedanceDesignDocument
from .sampled_design import SampledImpedanceGoalError
from .startup_document import LosslessStartupDocument
from .rlgc_startup_document import RLGCLadderDocument
from .coupled_startup_document import CoupledRLGCLadderDocument
from .multiconductor_startup_document import MulticonductorRLGCLadderDocument
from .multiconductor_boundary_startup_document import MixedBoundaryMulticonductorRLGCLadderDocument
from .multiconductor_debye_startup_document import MulticonductorDebyeRLGCLadderDocument
from .psd_multiconductor_debye_startup_document import PSDMulticonductorDebyeRLGCLadderDocument
from .multiconductor_debye_capacitive_startup_document import MulticonductorDebyeCapacitiveLadderDocument
from .multiconductor_debye_reactive_startup_document import MulticonductorDebyeReactiveLadderDocument
from .multiconductor_debye_norton_startup_document import NortonMulticonductorDebyeReactiveLadderDocument
from .multiconductor_debye_mixed_startup_document import MixedSourceMulticonductorDebyeReactiveLadderDocument
from .grid_plate_document import GridPlateCapacitanceDocument
from .strip_grid_document import StripGridCapacitanceDocument
from .thick_grid_strip_document import ThickGridStripCapacitanceDocument
from .volume_grid_strip_document import VolumeGridStripCapacitanceDocument
from .volume_grid_pair_document import VolumeGridPairCapacitanceDocument
from .asymmetric_volume_grid_pair_document import AsymmetricVolumeGridPairCapacitanceDocument
from .coupled_boundary_startup_document import MixedBoundaryRLGCLadderDocument
from .coupled_capacitive_startup_document import CapacitiveRLGCLadderDocument

from .coupled_reactive_startup_document import ReactiveRLGCLadderDocument

from .startup_waves_document import StartupPortWavesDocument

from .norton_startup_document import NortonReactiveRLGCLadderDocument
from .mixed_startup_document import MixedSourceRLGCLadderDocument
from .debye_startup_document import DebyeRLGCLadderDocument
from .coupled_debye_startup_document import CoupledDebyeRLGCLadderDocument
from .psd_debye_startup_document import PSDCoupledDebyeRLGCLadderDocument
from .debye_capacitive_startup_document import DebyeCapacitiveLadderDocument
from .debye_reactive_startup_document import DebyeReactiveLadderDocument

__all__ = ['saved_schemas', 'normalize_saved', 'execute_saved']

_REGISTRY = {
    'sipi.sampled-panel-forward-pair-yield/1': SampledPanelForwardPairYieldDocument,
    'sipi.sampled-panel-forward-pair-yield/2': SampledPanelForwardPairYieldDocument,
    'sipi.sampled-panel-forward-pair-study/1': SampledPanelForwardPairStudyDocument,
    'sipi.sampled-panel-forward-pair-study/2': SampledPanelForwardPairStudyDocument,
    'sipi.sampled-panel-forward-pair-design/1': SampledPanelForwardPairDesignDocument,
    'sipi.sampled-panel-forward-pair-design/2': SampledPanelForwardPairDesignDocument,
    'sipi.panel-forward-pair-design/1': PanelForwardPairDesignDocument,
    'sipi.shape-panel-forward-pair-design/1': ShapePanelForwardPairDesignDocument,
    'sipi.shape-sampled-panel-forward-pair-design/1': ShapeSampledPanelForwardPairDesignDocument,
    'sipi.panel-forward-pair-design/2': PanelForwardPairDesignDocument,
    'sipi.panel-forward-pair-study/1': PanelForwardPairStudyDocument,
    'sipi.panel-forward-pair-study/2': PanelForwardPairStudyDocument,
    'sipi.shape-panel-forward-pair-study/1': ShapePanelForwardPairStudyDocument,
    'sipi.shape-sampled-panel-forward-pair-study/1': ShapeSampledPanelForwardPairStudyDocument,
    'sipi.shape-panel-forward-pair-yield/1': ShapePanelForwardPairYieldDocument,
    'sipi.shape-sampled-panel-forward-pair-yield/1': ShapeSampledPanelForwardPairYieldDocument,
    'sipi.panel-forward-pair-yield/1': PanelForwardPairYieldDocument,
    'sipi.panel-forward-pair-yield/2': PanelForwardPairYieldDocument,
    'sipi.panel-resolution-yield/1': PanelResolutionYieldDocument,
    'sipi.sampled-panel-resolution-yield/1': SampledPanelResolutionYieldDocument,
    'sipi.two-ground-face-sampled-resolution-yield/1': TwoGroundFaceSampledResolutionYieldDocument,
    'sipi.panel-forward-pair-selection/1': PanelForwardPairSelectionDocument,
    'sipi.sampled-panel-forward-pair-selection/1': SampledPanelForwardPairSelectionDocument,
    'sipi.method-transmission-line/1': MethodTransmissionLineDocument,
    'sipi.method-transmission-line/2': MethodTransmissionLineDocument,
    'sipi.method-transmission-line/3': MethodTransmissionLineDocument,
    'sipi.method-transmission-line/4': MethodTransmissionLineDocument,
    'sipi.method-transmission-line/5': MethodTransmissionLineDocument,
    'sipi.method-transmission-line/6': MethodTransmissionLineDocument,
    'sipi.method-transmission-line/7': MethodTransmissionLineDocument,
    'sipi.recovered-transmission-line/1': RecoveredTransmissionLineDocument,
    'sipi.panel-transmission-line/1': PanelTransmissionLineDocument,
    'sipi.panel-transmission-line/2': PanelTransmissionLineDocument,
    'sipi.open-panel-transmission-line/1': OpenPanelTransmissionLineDocument,
    'sipi.shape-panel-transmission-line/1': ShapePanelTransmissionLineDocument,
    'sipi.shape-reference-panel-transmission-line/1': ShapeReferencePanelTransmissionLineDocument,
    'sipi.shape-face-panel-transmission-line/1': ShapeFacePanelTransmissionLineDocument,
    'sipi.fem-shape-transmission-line/1': FEMShapeTransmissionLineDocument,
    'sipi.corner-fem-shape-transmission-line/1': CornerFEMShapeTransmissionLineDocument,
    'sipi.two-ground-panel-transmission-line/1': TwoGroundPanelTransmissionLineDocument,
    'sipi.two-ground-face-panel-transmission-line/1': TwoGroundFacePanelTransmissionLineDocument,
    'sipi.two-ground-face-panel-transmission-line/2': TwoGroundFacePanelTransmissionLineDocument,
    'sipi.grounded-face-panel-transmission-line/1': GroundedFacePanelTransmissionLineDocument,
    'sipi.grounded-face-panel-transmission-line/2': GroundedFacePanelTransmissionLineDocument,
    'sipi.grounded-corner-face-panel-transmission-line/1': GroundedCornerFacePanelTransmissionLineDocument,
    'sipi.grounded-corner-face-panel-transmission-line/2': GroundedCornerFacePanelTransmissionLineDocument,
    'sipi.grounded-corner-face-panel-transmission-line/3': GroundedCornerFacePanelTransmissionLineDocument,
    'sipi.two-ground-corner-face-panel-transmission-line/1': TwoGroundCornerFacePanelTransmissionLineDocument,
    'sipi.two-ground-corner-face-panel-transmission-line/2': TwoGroundCornerFacePanelTransmissionLineDocument,
    'sipi.two-ground-linear-corner-face-panel-transmission-line/1': TwoGroundLinearCornerFacePanelTransmissionLineDocument,
    'sipi.two-ground-harmonic-guard-corner-face-panel-transmission-line/1': TwoGroundHarmonicGuardCornerFacePanelTransmissionLineDocument,
    'sipi.two-ground-harmonic-three-active-corner-face-panel-transmission-line/1': TwoGroundHarmonicThreeActiveCornerFacePanelTransmissionLineDocument,
    'sipi.two-ground-forward-pair-design/1': TwoGroundForwardPairDesignDocument,
    'sipi.two-ground-face-forward-pair-design/1': TwoGroundFaceForwardPairDesignDocument,
    'sipi.two-ground-forward-pair-study/1': TwoGroundForwardPairStudyDocument,
    'sipi.two-ground-face-forward-pair-study/1': TwoGroundFaceForwardPairStudyDocument,
    'sipi.two-ground-forward-pair-yield/1': TwoGroundForwardPairYieldDocument,
    'sipi.two-ground-face-forward-pair-yield/1': TwoGroundFaceForwardPairYieldDocument,
    'sipi.two-ground-sampled-forward-pair-yield/1': TwoGroundSampledForwardPairYieldDocument,
    'sipi.two-ground-face-sampled-forward-pair-yield/1': TwoGroundFaceSampledForwardPairYieldDocument,
    'sipi.two-ground-sampled-forward-pair-selection/1': TwoGroundSampledForwardPairSelectionDocument,
    'sipi.two-ground-face-sampled-forward-pair-selection/1': TwoGroundFaceSampledForwardPairSelectionDocument,
    'sipi.two-ground-line-quantity-study/1': TwoGroundLineQuantityStudyDocument,
    'sipi.two-ground-face-line-quantity-study/1': TwoGroundFaceLineQuantityStudyDocument,
    'sipi.two-ground-corner-face-line-quantity-study/1': TwoGroundCornerFaceLineQuantityStudyDocument,
    'sipi.two-ground-linear-corner-face-line-quantity-study/1': TwoGroundLinearCornerFaceLineQuantityStudyDocument,
    'sipi.two-ground-line-quantity-design/1': TwoGroundLineQuantityDesignDocument,
    'sipi.two-ground-face-line-quantity-design/1': TwoGroundFaceLineQuantityDesignDocument,
    'sipi.two-ground-corner-face-line-quantity-design/1': TwoGroundCornerFaceLineQuantityDesignDocument,
    'sipi.two-ground-linear-corner-face-line-quantity-design/1': TwoGroundLinearCornerFaceLineQuantityDesignDocument,
    'sipi.two-ground-line-quantity-yield/1': TwoGroundLineQuantityYieldDocument,
    'sipi.two-ground-face-line-quantity-yield/1': TwoGroundFaceLineQuantityYieldDocument,
    'sipi.two-ground-resolution/1': TwoGroundResolutionDocument,
    'sipi.two-ground-face-resolution/1': TwoGroundFaceResolutionDocument,
    'sipi.two-ground-corner-face-resolution/1': TwoGroundCornerFaceResolutionDocument,
    'sipi.two-ground-linear-corner-face-resolution/1': TwoGroundLinearCornerFaceResolutionDocument,
    'sipi.two-ground-harmonic-guard-corner-face-resolution/1': TwoGroundHarmonicGuardCornerFaceResolutionDocument,
    'sipi.two-ground-harmonic-three-active-corner-face-resolution/1': TwoGroundHarmonicThreeActiveCornerFaceResolutionDocument,
    'sipi.two-ground-sampled-forward-pair-study/1': TwoGroundSampledForwardPairStudyDocument,
    'sipi.two-ground-face-sampled-forward-pair-study/1': TwoGroundFaceSampledForwardPairStudyDocument,
    'sipi.two-ground-sampled-forward-pair-design/1': TwoGroundSampledForwardPairDesignDocument,
    'sipi.two-ground-face-sampled-forward-pair-design/1': TwoGroundFaceSampledForwardPairDesignDocument,
    'sipi.fem-shape-resolution/1': FEMShapeResolutionDocument,
    'sipi.corner-fem-shape-resolution/1': CornerFEMShapeResolutionDocument,
    'sipi.fem-shape-adaptive-resolution/1': FEMShapeAdaptiveResolutionDocument,
    'sipi.fem-shape-line-quantity-study/1': FEMShapeLineQuantityStudyDocument,
    'sipi.corner-fem-shape-line-quantity-study/1': CornerFEMShapeLineQuantityStudyDocument,
    'sipi.fem-shape-line-quantity-design/1': FEMShapeLineQuantityDesignDocument,
    'sipi.corner-fem-shape-line-quantity-design/1': CornerFEMShapeLineQuantityDesignDocument,
    'sipi.shape-panel-resolution/1': ShapePanelResolutionDocument,
    'sipi.adaptive-shape-panel-resolution/1': AdaptiveShapePanelResolutionDocument,
    'sipi.adaptive-two-ground-face-resolution/1': AdaptiveTwoGroundFaceResolutionDocument,
    'sipi.line-resolution/1': LineResolutionDocument,
    'sipi.line-resolution/2': LineResolutionDocument,
    'sipi.panel-resolution/1': PanelResolutionDocument,
    'sipi.adaptive-panel-resolution/1': AdaptivePanelResolutionDocument,
    **{f'sipi.cross-section/{v}': CrossSectionDocument for v in (1, 2, 3)},
    'sipi.template-section/1': TemplateSectionDocument,
    'sipi.template-section/2': TemplateSectionDocument,
    'sipi.corner-cross-section/1': CornerCrossSectionDocument,
    'sipi.corner-impedance-study/1': CornerImpedanceStudyDocument,
    'sipi.corner-impedance-design/1': CornerImpedanceDesignDocument,
    'sipi.corner-impedance-design/2': CornerImpedanceDesignDocument,
    'sipi.quasistatic-line/1': QuasistaticLineDocument,
    **{f'sipi.impedance-study/{v}': ImpedanceStudyDocument for v in (1, 2, 3, 4, 5)},
    **{f'sipi.impedance-design/{v}': ImpedanceDesignDocument for v in (1, 2, 3, 4, 5, 6)},
    'sipi.circular-aperture/1': ApertureDocument,
    'sipi.aperture-section/1': ApertureSectionDocument,
    'sipi.aperture-study/1': ApertureStudyDocument,
    'sipi.aperture-design/1': ApertureDesignDocument,
    **{f'sipi.transmission-line/{v}': TransmissionLineDocument for v in (1, 2, 3, 4, 5, 6, 7, 8)},
    'sipi.transmission-line/8': DefaultPanelTransmissionLineDocument,
    'sipi.transmission-line/9': DefaultPanelTransmissionLineDocument,
    'sipi.transmission-line/10': DefaultPanelTransmissionLineDocument,
    'sipi.transmission-line/11': DefaultPanelTransmissionLineDocument,
    'sipi.transmission-line/12': DefaultPanelTransmissionLineDocument,
    'sipi.transmission-line/13': DefaultPanelTransmissionLineDocument,
    'sipi.transmission-line/14': DefaultPanelTransmissionLineDocument,
    'sipi.volume-line/1': VolumeLineDocument,
    'sipi.volume-line/2': VolumeLineDocument,
    'sipi.volume-line/3': VolumeLineDocument,
    'sipi.volume-line/4': VolumeLineDocument,
    'sipi.lumped-network/1': LumpedNetworkDocument,
    'sipi.pdn/1': PdnDocument,
    'sipi.ir-drop/1': IRDropDocument,
    'sipi.ir-drop/2': IRDropStackDocument,
    'sipi.decap-selection/1': DecapSelectionDocument,
    'sipi.com-estimate/1': ComEstimateDocument,
    'sipi.network-assembly/1': NetworkAssemblyDocument,
    'sipi.network-assembly/2': NetworkAssemblyDocument,
    'sipi.network-assembly/3': NetworkAssemblyDocument,
    'sipi.network-assembly/4': NetworkAssemblyDocument,
    'sipi.network-assembly/5': NetworkAssemblyDocument,
    'sipi.network-assembly/6': NetworkAssemblyDocument,
    'sipi.network-assembly/7': NetworkAssemblyDocument,
    'sipi.network-assembly/8': NetworkAssemblyDocument,
    'sipi.network-assembly/9': NetworkAssemblyDocument,
    'sipi.via/1': ViaDocument,
    'sipi.via/2': BoardViaDocument,
    'sipi.differential-via/1': DifferentialViaDocument,
    **{f'sipi.network-transforms/{v}': NetworkTransformDocument for v in (1, 2, 3, 4, 5, 6, 7, 8, 9)},
    'sipi.circuit/1': CircuitDocument,
    'sipi.circuit/2': CircuitDocument,
    'sipi.circuit/3': CircuitDocument,
    'sipi.circuit/4': CircuitDocument,
    'sipi.circuit/5': CircuitDocument,
    'sipi.circuit/6': CircuitDocument,
    'sipi.circuit/7': CircuitDocument,
    'sipi.circuit/8': CircuitDocument,
    'sipi.capacitance-3d/1': Capacitance3DDocument,
    'sipi.network-band/1': NetworkBandDocument,
    'sipi.network-band/2': NetworkBandDocument,
    'sipi.network-comparison/1': NetworkComparisonDocument,
    'sipi.network-band/3': NetworkBandDocument,
    'sipi.network-band/4': NetworkBandDocument,
    'sipi.network-band/5': NetworkBandDocument,
    'sipi.network-band/6': NetworkBandDocument,
    'sipi.network-band/7': NetworkBandDocument,
    'sipi.network-band/8': NetworkBandDocument,
    'sipi.line-length-design/1': LineLengthDesignDocument,
    'sipi.line-length-design/2': LineLengthDesignDocument,
    'sipi.line-length-design/3': LineLengthDesignDocument,
    'sipi.line-length-design/4': LineLengthDesignDocument,
    'sipi.line-length-design/5': LineLengthDesignDocument,
    'sipi.line-length-design/6': LineLengthDesignDocument,
    'sipi.line-length-design/7': LineLengthDesignDocument,
    'sipi.line-length-design/8': LineLengthDesignDocument,
    'sipi.tem-ports-3d/1': TEMPorts3DDocument,
    'sipi.impedance-yield/1': ImpedanceYieldDocument,
    'sipi.yield-design/1': YieldDesignDocument,
    'sipi.yield-design/2': YieldDesignDocument,
    'sipi.yield-design/3': YieldDesignDocument,
    'sipi.yield-design/4': YieldDesignDocument,
    'sipi.dielectric-fit/1': DebyeFitDocument,
    'sipi.roughness-fit/1': HurayFitDocument,
    'sipi.shunt-loss-inference/1': ShuntLossInferenceDocument,
    'sipi.tensor-dielectric-fit/1': TensorDebyeFitDocument,
    'sipi.line-quantity-design/1': LineQuantityDesignDocument,
    'sipi.line-quantity-design/2': LineQuantityDesignDocument,
    'sipi.line-quantity-design/3': LineQuantityDesignDocument,
    'sipi.line-quantity-design/4': LineQuantityDesignDocument,
    'sipi.line-quantity-study/1': LineQuantityStudyDocument,
    'sipi.line-quantity-study/2': LineQuantityStudyDocument,
    'sipi.line-quantity-study/3': LineQuantityStudyDocument,
    'sipi.line-quantity-study/4': LineQuantityStudyDocument,
    'sipi.line-quantity-yield/1': LineQuantityYieldDocument,
    'sipi.line-quantity-yield/2': LineQuantityYieldDocument,
    'sipi.line-quantity-yield/3': LineQuantityYieldDocument,
    'sipi.periodic-network/1': PeriodicNetworkDocument,
    'sipi.eye/1': EyeDocument,
    'sipi.tdr/1': TdrDocument,
    'sipi.periodic-circuit/1': PeriodicCircuitDocument,
    'sipi.norton-circuit/1': NortonCircuitDocument,
    'sipi.mixed-circuit/1': MixedCircuitDocument,
    'sipi.periodic-mixed-circuit/1': PeriodicMixedCircuitDocument,
    'sipi.periodic-norton-circuit/1': PeriodicNortonCircuitDocument,
    'sipi.conductivity-profile/1': ConductivityProfileDocument,
    'sipi.pair-impedance-design/1': PairImpedanceDesignDocument,
    'sipi.pair-impedance-design/2': PairImpedanceDesignDocument,
    'sipi.pair-impedance-design/3': PairImpedanceDesignDocument,
    'sipi.forward-pair-design/1': ForwardPairDesignDocument,
    'sipi.sampled-impedance-design/1': SampledImpedanceDesignDocument,
    'sipi.sampled-impedance-design/2': SampledImpedanceDesignDocument,
    'sipi.lossless-startup/1': LosslessStartupDocument,
    'sipi.rlgc-startup/1': RLGCLadderDocument,
    'sipi.coupled-rlgc-startup/1': CoupledRLGCLadderDocument,
    'sipi.multiconductor-rlgc-startup/1': MulticonductorRLGCLadderDocument,
    'sipi.multiconductor-boundary-startup/1': MixedBoundaryMulticonductorRLGCLadderDocument,
    'sipi.multiconductor-debye-rlgc-startup/1': MulticonductorDebyeRLGCLadderDocument,
    'sipi.psd-multiconductor-debye-rlgc-startup/1': PSDMulticonductorDebyeRLGCLadderDocument,
    'sipi.multiconductor-debye-capacitive-startup/1': MulticonductorDebyeCapacitiveLadderDocument,
    'sipi.multiconductor-debye-reactive-startup/1': MulticonductorDebyeReactiveLadderDocument,
    'sipi.multiconductor-debye-norton-startup/1': NortonMulticonductorDebyeReactiveLadderDocument,
    'sipi.multiconductor-debye-mixed-startup/1': MixedSourceMulticonductorDebyeReactiveLadderDocument,
    'sipi.grid-plate-capacitance/1': GridPlateCapacitanceDocument,
    'sipi.strip-grid-capacitance/1': StripGridCapacitanceDocument,
    'sipi.thick-grid-strip-capacitance/1': ThickGridStripCapacitanceDocument,
    'sipi.volume-grid-strip-capacitance/1': VolumeGridStripCapacitanceDocument,
    'sipi.volume-grid-pair-capacitance/1': VolumeGridPairCapacitanceDocument,
    'sipi.asymmetric-volume-grid-pair-capacitance/1': AsymmetricVolumeGridPairCapacitanceDocument,
    'sipi.coupled-rlgc-startup/2': MixedBoundaryRLGCLadderDocument,
    'sipi.coupled-rlgc-startup/3': CapacitiveRLGCLadderDocument,
    'sipi.coupled-rlgc-startup/4': ReactiveRLGCLadderDocument,
    **{f'sipi.startup-port-waves/{v}': StartupPortWavesDocument for v in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16)},
    'sipi.norton-rlgc-startup/1': NortonReactiveRLGCLadderDocument,
    'sipi.mixed-rlgc-startup/1': MixedSourceRLGCLadderDocument,
    'sipi.debye-rlgc-startup/1': DebyeRLGCLadderDocument,
    'sipi.coupled-debye-rlgc-startup/1': CoupledDebyeRLGCLadderDocument,
    'sipi.psd-coupled-debye-rlgc-startup/1': PSDCoupledDebyeRLGCLadderDocument,
    'sipi.debye-capacitive-startup/1': DebyeCapacitiveLadderDocument,
    'sipi.debye-reactive-startup/1': DebyeReactiveLadderDocument,
}


def saved_schemas():
    """Return supported input schema names, independent of their ordering."""
    return tuple(sorted(_REGISTRY))


def _load(text, max_input_bytes):
    limit = _integer('max_input_bytes', max_input_bytes, 1)
    if not isinstance(text, str):
        raise TypeError('saved input must be JSON text')
    if len(text.encode('utf-8')) > limit:
        raise ValueError('saved input exceeds max_input_bytes')
    data = _json_loads(text, object_pairs_hook=_unique_object,
                       parse_constant=_reject_number, parse_float=_float)
    if not isinstance(data, dict) or not isinstance(data.get('schema'), str):
        raise ValueError('saved input must be an object with a schema string')
    cls = _REGISTRY.get(data['schema'])
    if cls is None:
        raise ValueError(f'unsupported saved schema: {data["schema"]!r}')
    return cls.from_dict(data)


def normalize_saved(text, *, max_input_bytes=262144):
    """Validate and return the existing document's canonical JSON.

    Parsing never performs a field solve. Some network validators do small
    algebraic calculations. No new input schema or default mesh is introduced.
    """
    return _load(text, max_input_bytes).dumps()


def _array(value):
    data = np.asarray(value)
    if not np.all(np.isfinite(data)):
        raise ValueError('execution result contains nonfinite numbers')
    if np.iscomplexobj(data):
        return dict(real=data.real.tolist(), imag=data.imag.tolist())
    return data.tolist()


def _network(network):
    return dict(frequency_hz=_array(network.frequency), port_names=list(network.port_names),
                basis=network.basis, reference_ohms=_array(network.z_ref), s=_array(network.s))


def _history(history, value):
    return [dict(parameter=row.parameter, value=getattr(row, value), stage=row.stage) for row in history]


def _study(result, value, unit):
    return dict(quantity=result.quantity, unit=unit, failed=result.failed,
        summary=None if result.summary is None else dict(result.summary),
        rows=[dict(index=row.index, parameters=dict(row.parameters),
            document=None if row.document is None else row.document.to_dict(),
            value=getattr(row, value), error_type=row.error_type, error=row.error,
            **({} if getattr(row, 'material_evaluation_json', None) is None else
               {'material_evaluation': json.loads(row.material_evaluation_json)}))
            for row in result.rows])


def _design(result, value, unit):
    out = dict(quantity=result.quantity, unit=unit, parameter=result.parameter,
        target=result.target, value=getattr(result, value),
        refined_value=getattr(result, 'refined_'+value), residual=result.residual,
        refined_residual=result.refined_residual, document=result.document.to_dict(),
        history=_history(result.history, value))
    if value == 'impedance':
        out['material_evaluation'] = (None if result.material_evaluation_json is None
                                      else json.loads(result.material_evaluation_json))
    if getattr(result, 'basis', None) is not None:
        # Refinement policy 'root' only; other results keep their keys.
        out.update(basis=result.basis, search_parameter=result.search_parameter)
    return out


def _diagnostics(result, requested):
    out = {}
    for name in requested:
        try:
            value = getattr(result, name)()
        except ValueError as exc:
            # Diagnostic rejection must not erase the already extracted RLGC/S.
            error = dict(type=type(exc).__name__, message=str(exc))
            if isinstance(exc, ModeTrackingError):
                error.update(index=exc.index, frequency_hz=exc.frequency)
            out[name] = dict(status='failed', error=error)
            continue
        keys = (('gamma_voltage', 'z_characteristic', 'y_characteristic') if name == 'characteristic'
                else ('gamma', 'voltage', 'current', 'alpha_conductor', 'alpha_dielectric',
                      'overlap', 'assignment_gap'))
        out[name] = dict(status='complete', **{key: _array(getattr(value, key)) for key in keys})
    return out


def _circuit(result):
    response = result.response
    out = dict(network=_network(result.network), response={key: _array(getattr(response, key))
        for key in ('source_voltages', 'terminations', 'a', 'b', 'voltage', 'current',
                    'condition_number', 'kvl_residual', 'wave_residual', 'network_power')},
        crosstalk=None)
    if result.crosstalk is not None:
        c = result.crosstalk
        out['crosstalk'] = dict(aggressor=c.aggressor, near_victim=c.near_victim,
            far_victim=c.far_victim, next_ratio=_array(c.next_ratio), fext_ratio=_array(c.fext_ratio))
    return out


def _norton_circuit(result):
    r = result.response
    return dict(coverage='sampled-frequency-boundary',
        power_convention='dc-weight-one-positive-peak',
        source_network=_network(result.source_network), network=_network(result.network),
        response=dict(source_current_a=_array(r.source_currents),
            termination_admittance_s=_array(r.termination_admittances),
            incident_sqrt_w=_array(r.a), reflected_sqrt_w=_array(r.b),
            voltage_v=_array(r.voltage), current_a=_array(r.current),
            condition_number=_array(r.condition_number), kcl_residual=_array(r.kcl_residual),
            wave_residual=_array(r.wave_residual)),
        frequency_power_w={name:_array(getattr(r, attribute)) for name,attribute in
            [('network','network_power'), ('terminations','termination_power'), ('sources','source_power')]})


def _mixed_response(r):
    return dict(kinds=list(r.kinds), source_voltage_v=_array(r.source_voltages),
        series_impedance_ohms=_array(r.series_impedances),
        source_current_a=_array(r.source_currents), shunt_admittance_s=_array(r.shunt_admittances),
        incident_sqrt_w=_array(r.a), reflected_sqrt_w=_array(r.b),
        voltage_v=_array(r.voltage), current_a=_array(r.current),
        condition_number=_array(r.condition_number), boundary_residual=_array(r.boundary_residual),
        wave_residual=_array(r.wave_residual))


def _mixed_circuit(result):
    r = result.response
    return dict(coverage='sampled-frequency-boundary',
        power_convention='dc-weight-one-positive-peak',
        source_network=_network(result.source_network), network=_network(result.network),
        response=_mixed_response(r),
        frequency_power_w={name:_array(getattr(r, attribute)) for name,attribute in
            [('network','network_power'), ('terminations','termination_power'), ('sources','source_power')]})


def _periodic_time(r):
    return dict(time_s=_array(r.time), period_s=r.period, dt_s=r.dt,
        incident_sqrt_w=_array(r.incident), reflected_sqrt_w=_array(r.reflected),
        voltage_v=_array(r.voltage), current_a=_array(r.current))


def _periodic(result):
    h = result.impulse
    return dict(coverage='sampled-periodic-steady-state', network=_network(result.network),
        source_network=_network(result.source_network),
        response=_periodic_time(result.response),
        impulse=None if h is None else dict(lag_s=_array(h.lag), weights=_array(h.weights)))


def _periodic_circuit(result):
    solution = result.solution
    frequency = solution.frequency_solution
    powers = {key:_array(getattr(frequency, attr)) for key,attr in
              [('network','network_power'), ('terminations','termination_power'), ('sources','source_power')]}
    # Replay the exported scalar lists, rather than a different NumPy reduction.
    with np.errstate(over='ignore', invalid='ignore'):
        mean = {key:_array(sum(value)) for key,value in powers.items()}
    return dict(coverage='sampled-periodic-steady-state', network=_network(result.network),
        source_network=_network(result.source_network), response=_periodic_time(solution.response),
        source_voltage_v=_array(solution.source_voltages),
        termination_voltage_v=_array(solution.termination_voltages),
        harmonics=dict(convention='dc-mean-positive-peak',
            source_voltage_v=_array(frequency.source_voltages), termination_ohms=_array(frequency.terminations),
            incident_sqrt_w=_array(frequency.a), reflected_sqrt_w=_array(frequency.b),
            voltage_v=_array(frequency.voltage), current_a=_array(frequency.current),
            condition_number=_array(frequency.condition_number),
            kvl_residual=_array(frequency.kvl_residual), wave_residual=_array(frequency.wave_residual),
            frequency_power_w=powers), mean_power_w=mean)


def _periodic_norton_circuit(result):
    solution = result.solution
    frequency = solution.frequency_solution
    powers = {key:_array(getattr(frequency, attr)) for key,attr in
              [('network','network_power'), ('terminations','termination_power'), ('sources','source_power')]}
    with np.errstate(over='ignore', invalid='ignore'):
        mean = {key:_array(sum(value)) for key,value in powers.items()}
    return dict(coverage='sampled-periodic-steady-state', network=_network(result.network),
        source_network=_network(result.source_network), response=_periodic_time(solution.response),
        source_current_a=_array(solution.source_currents),
        termination_current_a=_array(solution.termination_currents),
        harmonics=dict(convention='dc-mean-positive-peak',
            source_current_a=_array(frequency.source_currents), termination_admittance_s=_array(frequency.termination_admittances),
            incident_sqrt_w=_array(frequency.a), reflected_sqrt_w=_array(frequency.b),
            voltage_v=_array(frequency.voltage), current_a=_array(frequency.current),
            condition_number=_array(frequency.condition_number),
            kcl_residual=_array(frequency.kcl_residual), wave_residual=_array(frequency.wave_residual),
            frequency_power_w=powers), mean_power_w=mean)


def _periodic_mixed_circuit(result):
    solution = result.solution
    frequency = solution.frequency_solution
    powers = {key:_array(getattr(frequency, attr)) for key,attr in
              [('network','network_power'), ('terminations','termination_power'), ('sources','source_power')]}
    with np.errstate(over='ignore', invalid='ignore'):
        mean = {key:_array(sum(value)) for key,value in powers.items()}
    harmonics = _mixed_response(frequency)
    harmonics.update(convention='dc-mean-positive-peak', frequency_power_w=powers)
    return dict(coverage='sampled-periodic-steady-state', network=_network(result.network),
        source_network=_network(result.source_network), response=_periodic_time(solution.response),
        source_voltage_v=_array(solution.source_voltages), source_current_a=_array(solution.source_currents),
        termination_voltage_v=_array(solution.termination_voltages),
        termination_current_a=_array(solution.termination_currents),
        harmonics=harmonics, mean_power_w=mean)


def _execute_method(doc, data, max_input_bytes, budget, diagnostics):
    """Run the existing document a method line selects and record the selection."""
    inner = doc.equivalent_document().dumps()
    nested = execute_saved(inner, max_input_bytes=max(max_input_bytes, len(inner.encode('utf-8'))),
                           max_evaluations=budget, diagnostics=diagnostics)
    out = dict(schema='sipi.execution/1', input=data, status=nested['status'],
               result=nested['result'], error=nested['error'])
    if out['result'] is not None:
        out['result']['current_method'] = dict(method=doc.current_method,
                                               equivalent_schema=json.loads(inner)['schema'])
    return json.loads(json.dumps(out, ensure_ascii=False, allow_nan=False))


def _cross_section_result(result):
    """Execution record of a cross-section's line parameters."""
    out = dict(names=list(result.names), C_f_per_m=_array(result.C),
               C0_f_per_m=_array(result.C0), C_loss_f_per_m=_array(result.C_loss),
               L_h_per_m=_array(result.L))
    if len(result.names) == 1:
        out.update(z0_ohm=result.z0, eps_eff=result.eps_eff, delay_s_per_m=result.delay)
    return out


def _execute_accuracy(doc, max_points=INHERIT):
    """Plain cross-section execution plus the accuracy report, solving the base once.

    The base mesh is the document's own (as in ``doc.analyze()``), so the record
    without 'accuracy' is the plain execution record; the estimate reuses that
    solve and adds only the refined one.
    """
    from meshine import MeshSizeLimitError
    from .accuracy import _estimate
    cross = doc.cross_section if isinstance(doc, TemplateSectionDocument) else doc
    settings = cross.section.mesh_settings(**cross.mesh_options)
    base_meshed = cross.section.mesh(**settings)
    base = base_meshed.line_parameters()
    out = dict(schema='sipi.execution/1', input=doc.to_dict(), status='complete',
               result=_cross_section_result(base), error=None)
    try:
        out['result']['accuracy'] = _estimate(doc, settings, base_meshed, base, max_points=max_points)
    except (MeshSizeLimitError, ValueError) as exc:
        out['result']['accuracy'] = dict(status='failed', error=dict(type=type(exc).__name__, message=str(exc)))
    return json.loads(json.dumps(out, ensure_ascii=False, allow_nan=False))


def execute_saved(text, *, max_input_bytes=262144, max_evaluations=128, diagnostics=(),
                  max_points=INHERIT):
    """Run a strict saved document and return a finite sipi.execution/1 dict.

    Study sample counts and saved goal budgets must not exceed max_evaluations
    (2..10000); goals keep their original budget, never silently clamp it.
    Sampled impedance goals count parameter batches, not internal frequency solves;
    their separate frequency count is capped at 64 by the saved input contract.
    Bounded TEM-port 3D counts one evaluation per frequency before field work.
    Panel lines count frequencies before any panel or volume field solve.
    A pdn document with the direct method counts its frequencies (given, target
    band ends and refinement budget) before meshing; its modal and cavity
    methods are bounded by the document's own budgets instead.
    Method lines and transmission-line/8, /9 and /10 run the existing document their
    method selects, with the same limits. Recovered lines count frequencies
    before any field solve and record their current method and diagnostics.
    Conductivity profiles count frequencies before constitutive integration.
    Lossless startup counts required forward delay terms before waveforms,
    separately from its saved hard cap and output sample count.
    Scalar and two-signal finite RLGC startup count time samples before state propagation, retaining
    the separate explicit cell count and its hard bound.
    Dielectric fitting counts input frequencies before matrix/optimizer work;
    completed execution keeps the fit's accepted flag as a separate decision.
    diagnostics may contain 'characteristic' and/or 'modes', only for top-level
    transmission/volume/panel lines, or 'accuracy', only for a top-level
    cross-section or template section (sipi.accuracy.estimate_accuracy: one
    refined solve and, for default template boxes, the recorded truncation
    bound; result gains 'accuracy'). A failed diagnostic preserves the base output.
    Failed goals return status='failed' with completed history. Impedance goal
    mesh point limits also retain failed-input context; malformed input and
    other solver failures raise their original exceptions. Study failures
    remain rows with status='incomplete', without a partial summary.
    max_points sets the point limit of every cross-section mesh of this run: an
    integer >= 1, or None for no limit. Without it meshine's 300,000 points
    apply (see CrossSection.mesh).
    It is not part of the saved input or the output, except that an accuracy
    report records it when given: a mesh that fits is the same under any limit.
    """
    max_points = check_max_points(max_points)
    with point_limit(max_points):
        return _execute_saved(text, max_input_bytes, max_evaluations, diagnostics, max_points)


def _execute_saved(text, max_input_bytes, max_evaluations, diagnostics, max_points):
    """execute_saved inside its point-limit scope."""
    budget = _integer('max_evaluations', max_evaluations, 2, 10000)
    if (not isinstance(diagnostics, (tuple, list))
            or any(not isinstance(x, str) or x not in ('characteristic', 'modes', 'accuracy') for x in diagnostics)
            or len(set(diagnostics)) != len(diagnostics)):
        raise ValueError('diagnostics must contain unique characteristic/modes/accuracy selections')
    doc = _load(text, max_input_bytes)
    if 'accuracy' in diagnostics:
        if not isinstance(doc, (CrossSectionDocument, TemplateSectionDocument)) or len(diagnostics) != 1:
            raise ValueError('the accuracy diagnostic requires a top-level cross-section or template section, alone')
        return _execute_accuracy(doc, max_points)
    data = doc.to_dict()
    if isinstance(doc, TEMPorts3DDocument) and len(data['frequency_hz']) > budget:
        raise ValueError('saved 3D frequency count exceeds max_evaluations before any field solve')
    if isinstance(doc, (PanelTransmissionLineDocument, OpenPanelTransmissionLineDocument)) and len(data['line']['frequency_hz']) > budget:
        raise ValueError('saved panel-line frequency count exceeds max_evaluations before any field solve')
    if isinstance(doc, PdnDocument) and doc.field_solves() > budget:
        raise ValueError('saved pdn direct-method frequency count (with refinement) exceeds max_evaluations before any field solve')
    if isinstance(doc, RecoveredTransmissionLineDocument) and len(data['line']['frequency_hz']) > budget:
        raise ValueError('saved recovered-line frequency count exceeds max_evaluations before any field solve')
    if isinstance(doc, ShapePanelTransmissionLineDocument) and len(data['line']['line']['frequency_hz']) > budget:
        raise ValueError('saved shape-panel-line frequency count exceeds max_evaluations before any field solve')
    if isinstance(doc, (ShapeReferencePanelTransmissionLineDocument, ShapeFacePanelTransmissionLineDocument, FEMShapeTransmissionLineDocument, TwoGroundPanelTransmissionLineDocument, GroundedFacePanelTransmissionLineDocument)) and len(data['frequency_hz']) > budget:
        raise ValueError('saved shape-reference line frequency count exceeds max_evaluations before any field solve')
    if isinstance(doc, CornerFEMShapeTransmissionLineDocument) and len(data['line']['frequency_hz']) > budget:
        raise ValueError('saved corner FEM line frequency count exceeds max_evaluations before any field solve')
    if isinstance(doc, (MethodTransmissionLineDocument, DefaultPanelTransmissionLineDocument)):
        return _execute_method(doc, data, max_input_bytes, budget, diagnostics)
    if diagnostics and not isinstance(doc, (TransmissionLineDocument, VolumeLineDocument, PanelTransmissionLineDocument, OpenPanelTransmissionLineDocument, RecoveredTransmissionLineDocument, ShapePanelTransmissionLineDocument, ShapeReferencePanelTransmissionLineDocument, ShapeFacePanelTransmissionLineDocument, FEMShapeTransmissionLineDocument, CornerFEMShapeTransmissionLineDocument, TwoGroundPanelTransmissionLineDocument, GroundedFacePanelTransmissionLineDocument)):
        raise ValueError('diagnostics require a top-level transmission-line, volume-line or panel-line')
    out = dict(schema='sipi.execution/1', input=data, status='complete', result=None, error=None)
    if isinstance(doc, (MixedBoundaryMulticonductorRLGCLadderDocument, MixedSourceMulticonductorDebyeReactiveLadderDocument, NortonMulticonductorDebyeReactiveLadderDocument, MulticonductorDebyeReactiveLadderDocument, MulticonductorDebyeCapacitiveLadderDocument, PSDMulticonductorDebyeRLGCLadderDocument, MulticonductorDebyeRLGCLadderDocument, MulticonductorRLGCLadderDocument, LosslessStartupDocument, RLGCLadderDocument, CoupledRLGCLadderDocument, MixedBoundaryRLGCLadderDocument, CapacitiveRLGCLadderDocument, ReactiveRLGCLadderDocument, StartupPortWavesDocument, NortonReactiveRLGCLadderDocument, MixedSourceRLGCLadderDocument, DebyeRLGCLadderDocument, CoupledDebyeRLGCLadderDocument, PSDCoupledDebyeRLGCLadderDocument, DebyeCapacitiveLadderDocument, DebyeReactiveLadderDocument)):
        out['result'] = doc.analyze(max_evaluations=budget).to_dict()
    elif isinstance(doc, (GridPlateCapacitanceDocument, StripGridCapacitanceDocument, ThickGridStripCapacitanceDocument, VolumeGridStripCapacitanceDocument, VolumeGridPairCapacitanceDocument, AsymmetricVolumeGridPairCapacitanceDocument)):
        out['result'] = doc.analyze(max_evaluations=budget).to_dict()
    elif isinstance(doc, ConductivityProfileDocument):
        profile = doc.analyze(max_evaluations=budget)
        out['result'] = dict(frequency_hz=_array(profile.frequency),
            surface_impedance_ohms=_array(profile.impedance),
            skin_depth_m=_array(profile.skin_depth),
            reference_plane_m=profile.reference_plane_m, cutoff_rms=profile.cutoff_rms)
    elif isinstance(doc, AdaptiveTwoGroundFaceResolutionDocument):
        result = doc.analyze(max_evaluations=budget)
        out['result'] = result.to_dict()
        if result.failure is not None:
            out['status'] = 'failed'
            out['error'] = out['result']['failure']
        elif not result.completed:
            out['status'] = 'failed'
            out['error'] = dict(kind='ResolutionBudgetExceeded',stage='budget',input=data,
                message='adaptive two-ground face resolution stopped within the available evaluation budget',details=None)
    elif isinstance(doc, AdaptiveShapePanelResolutionDocument):
        assessment = doc.analyze(max_evaluations=budget)
        record = assessment.to_dict()
        if assessment.completed:
            out['result'] = record
        elif assessment.failure is not None:
            failure = assessment.failure
            out.update(status='failed', error=dict(type='ShapePanelResolutionFailure',
                message=failure.message, stage=failure.stage, cause_type=failure.kind,
                input=json.loads(failure.input_json), partial_assessment=record))
        else:
            out.update(status='failed', error=dict(type='ResolutionBudgetExceeded',
                message='adaptive shape resolution stopped before completion within the available evaluation budget',
                stage='budget', input=data, partial_assessment=record))
    elif isinstance(doc, ShapePanelResolutionDocument):
        assessment = doc.analyze(max_evaluations=budget)
        record = assessment.to_dict()
        if assessment.failure is None:
            out['result'] = record
        else:
            failure = assessment.failure
            out.update(status='failed', error=dict(type='ShapePanelResolutionFailure',
                message=failure.message, stage=failure.stage, cause_type=failure.kind,
                input=json.loads(failure.input_json), partial_assessment=record))
    elif isinstance(doc, (LineResolutionDocument,PanelResolutionDocument,AdaptivePanelResolutionDocument)):
        result = doc.analyze(max_evaluations=budget)
        out['result'] = resolution_record(result)
        if result.failure is not None:
            out['status'] = 'failed'
            out['error'] = out['result']['failure']
        elif not result.completed:
            out['status'] = 'failed'
            out['error'] = dict(kind='ResolutionBudgetExceeded',stage='budget',input=data,
                message='adaptive resolution stopped before completion within the available evaluation budget')
    elif isinstance(doc, (FEMShapeResolutionDocument,CornerFEMShapeResolutionDocument,FEMShapeAdaptiveResolutionDocument,TwoGroundResolutionDocument)):
        result = doc.analyze(max_evaluations=budget)
        out['result'] = result.to_dict()
        if result.failure is not None:
            out['status'] = 'failed'
            out['error'] = out['result']['failure']
        elif not result.completed:
            out['status'] = 'failed'
            out['error'] = dict(kind='ResolutionBudgetExceeded',stage='budget',input=data,
                message='adaptive FEM resolution stopped within the available evaluation budget',details=None)
    elif isinstance(doc, (DebyeFitDocument, TensorDebyeFitDocument, HurayFitDocument, ShuntLossInferenceDocument)):
        if len(data['frequency_hz']) > budget:
            raise ValueError('saved fit frequency count exceeds max_evaluations before fitting')
        out['result'] = doc.analyze().to_dict()
    elif isinstance(doc, EyeDocument):
        try:
            out['result'] = doc.analyze(max_evaluations=budget).to_dict()
        except EyeCancelled as exc:
            out.update(status='failed', error=dict(type=type(exc).__name__, message=str(exc)))
    elif isinstance(doc, TdrDocument):
        try:
            out['result'] = doc.analyze(max_evaluations=budget).to_dict()
        except TdrCancelled as exc:
            out.update(status='failed', error=dict(type=type(exc).__name__, message=str(exc)))
    elif isinstance(doc, ComEstimateDocument):
        try:
            out['result'] = doc.result_record(doc.analyze())
        except EyeCancelled as exc:
            out.update(status='failed', error=dict(type=type(exc).__name__, message=str(exc)))
    elif isinstance(doc, PeriodicNetworkDocument):
        out['result'] = _periodic(doc.analyze(max_evaluations=budget))
    elif isinstance(doc, PeriodicCircuitDocument):
        out['result'] = _periodic_circuit(doc.analyze(max_evaluations=budget))
    elif isinstance(doc, PeriodicNortonCircuitDocument):
        out['result'] = _periodic_norton_circuit(doc.analyze(max_evaluations=budget))
    elif isinstance(doc, PeriodicMixedCircuitDocument):
        out['result'] = _periodic_mixed_circuit(doc.analyze(max_evaluations=budget))
    elif isinstance(doc, MixedCircuitDocument):
        out['result'] = _mixed_circuit(doc.analyze(max_evaluations=budget))
    elif isinstance(doc, NortonCircuitDocument):
        out['result'] = _norton_circuit(doc.analyze(max_evaluations=budget))
    elif isinstance(doc, (ImpedanceYieldDocument, YieldDesignDocument, LineQuantityYieldDocument,
                          PanelForwardPairYieldDocument, ShapePanelForwardPairYieldDocument, ShapeSampledPanelForwardPairYieldDocument, PanelResolutionYieldDocument, SampledPanelResolutionYieldDocument, PanelForwardPairSelectionDocument, SampledPanelForwardPairYieldDocument, SampledPanelForwardPairSelectionDocument, TwoGroundForwardPairYieldDocument, TwoGroundLineQuantityYieldDocument, TwoGroundSampledForwardPairYieldDocument, TwoGroundSampledForwardPairSelectionDocument)):
        result = doc.analyze(max_evaluations=budget)
        out['result'] = result.to_dict()
        if result.unresolved:
            out['status'] = 'incomplete'
    elif isinstance(doc, (CornerFEMShapeLineQuantityStudyDocument, FEMShapeLineQuantityStudyDocument, LineQuantityStudyDocument, PanelForwardPairStudyDocument, SampledPanelForwardPairStudyDocument, ShapePanelForwardPairStudyDocument, ShapeSampledPanelForwardPairStudyDocument, TwoGroundForwardPairStudyDocument, TwoGroundLineQuantityStudyDocument, TwoGroundSampledForwardPairStudyDocument)):
        result = doc.analyze(max_evaluations=budget)
        out['result'] = result.to_dict()
        if result.failed:
            out['status'] = 'incomplete'
    elif isinstance(doc, SampledImpedanceDesignDocument):
        if data['max_evaluations'] > budget:
            raise ValueError('saved goal batch budget exceeds max_evaluations before any solve')
        try:
            out['result'] = doc.solve().to_dict()
        except SampledImpedanceGoalError as exc:
            out.update(status='failed', error=dict(type=type(exc).__name__, message=str(exc),
                quantity=exc.quantity, frequencies_hz=list(exc.frequencies), unit='ohm',
                attempts=exc.attempts, stage=exc.stage, failed_parameters=exc.failed_parameters,
                cause_type=exc.cause_type, input=None if exc.input_json is None else json.loads(exc.input_json),
                material_sweep=None if exc.material_sweep_json is None else json.loads(exc.material_sweep_json),
                history=[row.to_dict() for row in exc.history]))
    elif isinstance(doc, PairImpedanceDesignDocument):
        if data['max_evaluations'] > budget:
            raise ValueError('saved goal budget exceeds max_evaluations before any solve')
        try:
            out['result'] = doc.solve().to_dict()
        except PairImpedanceGoalError as exc:
            out.update(status='failed', error=dict(type=type(exc).__name__, message=str(exc),
                quantities=['z_diff', 'z_common'], unit='ohm', attempts=exc.attempts,
                stage=exc.stage, failed_parameters=exc.failed_parameters, cause_type=exc.cause_type,
                input=None if exc.input_json is None else json.loads(exc.input_json),
                material_evaluation=(None if exc.material_evaluation_json is None
                                     else json.loads(exc.material_evaluation_json)),
                history=[row.to_dict() for row in exc.history]))
    elif isinstance(doc, (SampledPanelForwardPairDesignDocument, ShapeSampledPanelForwardPairDesignDocument, TwoGroundSampledForwardPairDesignDocument)):
        goal_data = data['design'] if isinstance(doc, ShapeSampledPanelForwardPairDesignDocument) else data
        if goal_data['max_evaluations'] > budget:
            raise ValueError('saved goal batch budget exceeds max_evaluations before any solve')
        try:
            out['result'] = doc.solve().to_dict()
        except SampledPanelForwardPairGoalError as exc:
            out.update(status='failed', error=dict(type=type(exc).__name__, message=str(exc),
                quantities=['differential_forward_impedance_real', 'common_forward_impedance_real'],
                unit='ohm', frequencies_hz=list(exc.frequencies), attempts=exc.attempts,
                stage=exc.stage, failed_parameters=exc.failed_parameters, cause_type=exc.cause_type,
                input=None if exc.input_json is None else json.loads(exc.input_json),
                history=[row.to_dict() for row in exc.history]))
            if isinstance(doc, ShapeSampledPanelForwardPairDesignDocument) and isinstance(exc.__cause__, ShapePanelLineError):
                out['error']['cause_details'] = exc.__cause__.to_dict()
            if isinstance(doc, TwoGroundSampledForwardPairDesignDocument) and isinstance(exc.__cause__, TwoGroundPanelLineError):
                out['error']['cause_details'] = exc.__cause__.to_dict()
    elif isinstance(doc, (ForwardPairDesignDocument, PanelForwardPairDesignDocument, ShapePanelForwardPairDesignDocument, TwoGroundForwardPairDesignDocument)):
        goal_data = doc.goal_input if isinstance(doc, (PanelForwardPairDesignDocument, ShapePanelForwardPairDesignDocument, TwoGroundForwardPairDesignDocument)) else data
        if goal_data['max_evaluations'] > budget:
            raise ValueError('saved goal budget exceeds max_evaluations before any solve')
        try:
            out['result'] = doc.solve().to_dict()
        except ForwardPairGoalError as exc:
            out.update(status='failed', error=dict(type=type(exc).__name__, message=str(exc),
                quantities=['differential_forward_impedance_real', 'common_forward_impedance_real'],
                unit='ohm', attempts=exc.attempts, stage=exc.stage,
                failed_parameters=exc.failed_parameters, cause_type=exc.cause_type,
                input=None if exc.input_json is None else json.loads(exc.input_json),
                history=[row.to_dict() for row in exc.history]))
            if isinstance(doc, ShapePanelForwardPairDesignDocument) and isinstance(exc.__cause__, ShapePanelLineError):
                out['error']['cause_details'] = exc.__cause__.to_dict()
            if isinstance(doc, TwoGroundForwardPairDesignDocument) and isinstance(exc.__cause__, TwoGroundPanelLineError):
                out['error']['cause_details'] = exc.__cause__.to_dict()
    elif isinstance(doc, TwoGroundLinearCornerFaceLineQuantityDesignDocument):
        if data['max_evaluations'] > budget:
            raise ValueError('saved two-ground corner face goal budget exceeds max_evaluations before any solve')
        try:
            out['result'] = doc.solve().to_dict()
        except TwoGroundLinearCornerFaceLineQuantityGoalError as exc:
            out.update(status='failed', error=exc.to_dict())
    elif isinstance(doc, TwoGroundCornerFaceLineQuantityDesignDocument):
        if data['max_evaluations'] > budget:
            raise ValueError('saved two-ground corner face goal budget exceeds max_evaluations before any solve')
        try:
            out['result'] = doc.solve().to_dict()
        except TwoGroundCornerFaceLineQuantityGoalError as exc:
            out.update(status='failed', error=exc.to_dict())
    elif isinstance(doc, TwoGroundFaceLineQuantityDesignDocument):
        if data['max_evaluations'] > budget:
            raise ValueError('saved two-ground face goal budget exceeds max_evaluations before any solve')
        try:
            out['result'] = doc.solve().to_dict()
        except TwoGroundFaceLineQuantityGoalError as exc:
            out.update(status='failed', error=exc.to_dict())
    elif isinstance(doc, TwoGroundLineQuantityDesignDocument):
        if data['max_evaluations'] > budget:
            raise ValueError('saved two-ground goal budget exceeds max_evaluations before any solve')
        try:
            out['result'] = doc.solve().to_dict()
        except TwoGroundLineQuantityGoalError as exc:
            out.update(status='failed', error=exc.to_dict())
    elif isinstance(doc, (FEMShapeLineQuantityDesignDocument, CornerFEMShapeLineQuantityDesignDocument)):
        goal_data = data['design'] if isinstance(doc, CornerFEMShapeLineQuantityDesignDocument) else data
        if goal_data['max_evaluations'] > budget:
            raise ValueError('saved FEM goal budget exceeds max_evaluations before any solve')
        try:
            out['result'] = doc.solve().to_dict()
        except FEMShapeLineQuantityGoalError as exc:
            out.update(status='failed', error=exc.to_dict())
    elif isinstance(doc, LineQuantityDesignDocument):
        if data['max_evaluations'] > budget:
            raise ValueError('saved goal budget exceeds max_evaluations before any solve')
        try:
            out['result'] = doc.solve().to_dict()
        except LineQuantityGoalError as exc:
            out.update(status='failed', error=dict(type=type(exc).__name__, message=str(exc),
                quantity=exc.quantity, unit=exc.unit, attempts=exc.attempts, stage=exc.stage,
                failed_parameter=exc.failed_parameter, cause_type=exc.cause_type,
                input=None if exc.input_json is None else json.loads(exc.input_json),
                history=[row.to_dict() for row in exc.history]))
    elif isinstance(doc, LineLengthDesignDocument):
        if data['max_evaluations'] > budget:
            raise ValueError('saved goal budget exceeds max_evaluations before any solve')
        try:
            out['result'] = doc.solve().to_dict()
        except LengthGoalError as exc:
            out.update(status='failed', error=dict(type=type(exc).__name__, message=str(exc),
                failed_length_m=exc.failed_length_m, cause_type=exc.cause_type,
                history=[dict(length_m=row.length_m, passed=row.passed, minimum_margin=row.minimum_margin)
                         for row in exc.history]))
            if exc.source_evaluation is not None:
                out['error']['source_evaluation'] = exc.source_evaluation
    elif isinstance(doc, (ImpedanceDesignDocument, ApertureDesignDocument, CornerImpedanceDesignDocument)):
        goal_data = data['design'] if isinstance(doc, CornerImpedanceDesignDocument) else data
        if goal_data['max_evaluations'] > budget:
            raise ValueError('saved goal budget exceeds max_evaluations before any solve')
        value, unit = ('impedance', 'ohm') if isinstance(doc, (ImpedanceDesignDocument, CornerImpedanceDesignDocument)) else ('capacitance', 'F/m')
        try:
            out['result'] = _design(doc.solve(), value, unit)
        except (GoalSeekError, CapacitanceGoalError) as exc:
            out.update(status='failed', error=dict(type=type(exc).__name__, message=str(exc),
                unit=unit, history=_history(exc.history, value), parameter=getattr(exc, 'parameter', None)))
            if isinstance(exc, GoalMeshSizeLimitError):
                out['error'].update(stage=exc.stage, attempts=exc.attempts,
                    cause_type=exc.cause_type, input=json.loads(exc.input_json),
                    material_evaluation=(None if exc.material_evaluation_json is None
                                         else json.loads(exc.material_evaluation_json)))
    elif isinstance(doc, (ImpedanceStudyDocument, ApertureStudyDocument, CornerImpedanceStudyDocument)):
        result = doc.analyze(max_evaluations=budget)
        value, unit = ('impedance', 'ohm') if isinstance(doc, (ImpedanceStudyDocument, CornerImpedanceStudyDocument)) else ('capacitance', 'F/m')
        out['result'] = _study(result, value, unit)
        if result.failed:
            out['status'] = 'incomplete'
    else:
        try:
            result = doc.analyze()
        except (ShapePanelLineError, ShapeFacePanelLineError, FEMShapeLineError, TwoGroundPanelLineError, PanelCurrentError) as exc:
            if not isinstance(doc, (ShapePanelTransmissionLineDocument, ShapeReferencePanelTransmissionLineDocument, ShapeFacePanelTransmissionLineDocument, FEMShapeTransmissionLineDocument, CornerFEMShapeTransmissionLineDocument, TwoGroundPanelTransmissionLineDocument, PanelTransmissionLineDocument, OpenPanelTransmissionLineDocument, GroundedFacePanelTransmissionLineDocument)):
                raise
            out.update(status='failed', error=exc.to_dict())
            return json.loads(json.dumps(out, ensure_ascii=False, allow_nan=False))
        if isinstance(result, (BandAssessment, NetworkComparisonResult)):
            out['result'] = result.to_dict()
        elif isinstance(doc, (CrossSectionDocument, TemplateSectionDocument, CornerCrossSectionDocument)):
            out['result'] = _cross_section_result(result)
        elif isinstance(doc, (ApertureDocument, ApertureSectionDocument)):
            names = ['signal'] if isinstance(doc, ApertureDocument) else list(doc.section.names)
            out['result'] = dict(names=names, capacitance_f_per_m=_array(result))
        elif isinstance(doc, Capacitance3DDocument):
            out['result'] = dict(model='bounded-static-3d', names=list(result.names),
                capacitance_f=_array(result.C), energy_capacitance_f=_array(result.energy_C),
                ground_charge_c_at_unit_voltage=_array(result.ground_charge),
                mesh=dict(nodes=len(result.potentials), tetrahedra=result.num_tets),
                consistency={key: getattr(result, key) for key in
                    ('free_residual_relative', 'charge_balance_relative',
                     'energy_charge_relative', 'symmetry_relative')})
        elif isinstance(doc, TEMPorts3DDocument):
            out['result'] = dict(model='bounded-homogeneous-3d-local-tem-admittance',
                network=_network(result.network), port_norm=_array(result.port_norm),
                mesh=dict(nodes=len(data['mesh']['nodes']), tetrahedra=result.num_tets, edges=result.num_edges),
                consistency={key: _array(getattr(result, key)) for key in
                    ('linear_residual', 'power_balance', 'reciprocity',
                     'projected_unitarity', 'unprojected_port_power')})
        elif isinstance(doc, QuasistaticLineDocument):
            line = result.line
            out['result'] = dict(names=list(line.names), C_f_per_m=_array(line.C),
                C0_f_per_m=_array(line.C0), C_loss_f_per_m=_array(line.C_loss),
                L_h_per_m=_array(line.L), network=_network(result.network),
                model='constant diagonal series R; quasi-static C/L and constant-tangent G(f)')
        elif isinstance(doc, (TransmissionLineDocument, VolumeLineDocument, PanelTransmissionLineDocument, OpenPanelTransmissionLineDocument, RecoveredTransmissionLineDocument, ShapePanelTransmissionLineDocument, ShapeReferencePanelTransmissionLineDocument, ShapeFacePanelTransmissionLineDocument, FEMShapeTransmissionLineDocument, CornerFEMShapeTransmissionLineDocument, TwoGroundPanelTransmissionLineDocument, GroundedFacePanelTransmissionLineDocument)):
            out['result'] = dict(names=list(result.names), frequency_hz=_array(result.frequency),
                R_ohm_per_m=_array(result.R), L_h_per_m=_array(result.L),
                G_s_per_m=_array(result.G), C_f_per_m=_array(result.C),
                network=_network(result.network), diagnostics=_diagnostics(result, diagnostics))
            if isinstance(doc, (TransmissionLineDocument, PanelTransmissionLineDocument, OpenPanelTransmissionLineDocument, RecoveredTransmissionLineDocument, ShapePanelTransmissionLineDocument, ShapeReferencePanelTransmissionLineDocument, ShapeFacePanelTransmissionLineDocument, FEMShapeTransmissionLineDocument, CornerFEMShapeTransmissionLineDocument, TwoGroundPanelTransmissionLineDocument, GroundedFacePanelTransmissionLineDocument)) and isinstance(result.conductor, (BoundaryConductorLoss, FaceConductorLoss, ShapeReferenceConductorLoss, ShapeFaceConductorLoss, TwoGroundConductorLoss)):
                loss = result.conductor
                out['result']['conductor_boundaries'] = dict(labels=list(loss.boundary_labels),
                    skin_depth_m=_array(loss.skin_depth), roughness_factor=_array(loss.roughness_factor),
                    surface_impedance_ohms=_array(loss.surface_impedance),
                    resistance_ohm_per_m=_array(loss.resistance_parts))
                if isinstance(loss, FaceConductorLoss):
                    out['result']['conductor_boundaries'].update(
                        surface_current_factors_per_m=_array(loss.factors.parts),
                        current_integrals=_array(loss.factors.current_integrals),
                        whole_boundary_current_integrals=_array(loss.factors.base.current_integrals),
                        current_flux_error=loss.factors.current_error)
            if isinstance(result.conductor, (ShapeReferenceConductorLoss, ShapeFaceConductorLoss)):
                out['result']['conductor_boundaries']['surface_current_factors_per_m'] = _array(result.conductor.boundary_parts)
            if isinstance(doc, RecoveredTransmissionLineDocument):
                out['result']['current_solver'] = result.current_record()
            elif isinstance(doc, GroundedFacePanelTransmissionLineDocument):
                out['result']['current_solver'] = result.current_record()
            elif isinstance(doc, TwoGroundFacePanelTransmissionLineDocument):
                out['result']['current_solver'] = result.current_record()
                out['result']['dielectric_mesh'] = result.mesh_record()
            elif isinstance(doc, TwoGroundPanelTransmissionLineDocument):
                out['result']['current_solver'] = result.current_record()
                out['result']['dielectric_mesh'] = result.mesh_record()
                out['result']['conductor_boundaries'].update(
                    surface_current_factors_per_m=_array(result.current_factors.boundary_parts),
                    current_integrals=_array(result.current_factors.boundary_integrals))
            elif isinstance(doc, (FEMShapeTransmissionLineDocument, CornerFEMShapeTransmissionLineDocument)):
                out['result']['current_solver'] = result.current_record()
            elif isinstance(doc, ShapeFacePanelTransmissionLineDocument):
                out['result']['current_solver'] = shape_face_current_record(result.current_factors, result.panel_settings)
            elif isinstance(doc, (ShapePanelTransmissionLineDocument, ShapeReferencePanelTransmissionLineDocument)):
                out['result']['current_solver'] = shape_current_record(result.current_factors, result.panel_settings)
            elif isinstance(doc, (PanelTransmissionLineDocument, OpenPanelTransmissionLineDocument)):
                factors = result.current_factors
                out['result']['current_solver'] = dict(
                    kind=('open-rectangle-panels' if isinstance(doc, OpenPanelTransmissionLineDocument)
                          else 'grounded-rectangle-panels'), settings=dict(result.panel_settings),
                    ground_trace_names=list(factors.ground_trace_names),
                    vacuum_capacitance_f_per_m=_array(factors.C0),
                    surface_current_factors_per_m=_array(factors.parts),
                    current_integrals=_array(factors.current_integrals),
                    diagnostics=dict(factors.diagnostics))
        elif isinstance(doc, CircuitDocument):
            out['result'] = _circuit(result)
        elif isinstance(doc, LumpedNetworkDocument):
            out['result'] = dict(network=_network(result))
        elif isinstance(doc, PdnDocument):
            out['result'] = result.to_dict()
        elif isinstance(doc, (IRDropDocument, IRDropStackDocument, DecapSelectionDocument)):
            out['result'] = doc.result_record(result)
        elif isinstance(doc, (ViaDocument, DifferentialViaDocument)):
            out['result'] = dict(network=_network(result.network), model=result.record())
        elif isinstance(doc, NetworkAssemblyDocument):
            out['result'] = dict(network=_network(result.network),
                                source_networks=[_network(n) for n in result.source_networks])
        elif isinstance(doc, NetworkTransformDocument):
            out['result'] = dict(network=_network(result.network), source_network=_network(result.source_network),
                                fixture_networks=[_network(n) for n in result.fixture_networks])
        else:  # Every registry addition needs an explicit output contract.
            raise TypeError('saved schema has no execution serializer')
    # Also check scalar metadata/history, and detach every mutable value.
    return json.loads(json.dumps(out, ensure_ascii=False, allow_nan=False))
