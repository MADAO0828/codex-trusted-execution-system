"""Trusted Codex static validation and deployment helpers.

The package intentionally uses only the Python standard library so that it can
run in the same constrained environments as the Codex runtime.  Public
helpers are re-exported here for callers that prefer a small API surface.
"""

from .constants import EXIT_PASS, EXIT_DRIFT, EXIT_UNTRUSTED
from .correction import FailureClass, validate_correction_packet
from .dispatch import calculate_dispatch, filter_ready_tasks, validate_package_fields
from .manifest import CandidateManifest, build_candidate_manifest
from .runtime import probe_runtime
from .validation import validate_project

__all__ = [
    "EXIT_PASS",
    "EXIT_DRIFT",
    "EXIT_UNTRUSTED",
    "FailureClass",
    "CandidateManifest",
    "build_candidate_manifest",
    "calculate_dispatch",
    "filter_ready_tasks",
    "validate_package_fields",
    "probe_runtime",
    "validate_correction_packet",
    "validate_project",
]

__version__ = "0.1.0"
