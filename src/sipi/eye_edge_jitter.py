# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Deprecated module: the transmitted-edge jitter functions are in ``sipi.eye_diagram``.

``edge_jitter_waveform``, ``waveform_eye`` and ``MAX_EXACT_TERMS`` moved to
``sipi.eye_diagram``; this module only re-exports them and warns when first
imported. It goes away in the release after next to ship. Not exported from
the ``sipi`` namespace.
"""
import warnings

from .eye_diagram import MAX_EXACT_TERMS, edge_jitter_waveform, waveform_eye

__all__ = ['edge_jitter_waveform', 'waveform_eye', 'MAX_EXACT_TERMS']

warnings.warn('sipi.eye_edge_jitter is deprecated; import edge_jitter_waveform, waveform_eye '
              'and MAX_EXACT_TERMS from sipi.eye_diagram (the old module goes away in the '
              'release after next to ship)', DeprecationWarning, stacklevel=2)
