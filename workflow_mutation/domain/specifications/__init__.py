"""Specifications — encapsulated, composable business rules.

Each spec answers `is_satisfied_by(...) -> bool` for the relevant input. Specs
compose via AND/OR/NOT to express richer rules without scattered if-blocks.
"""

from workflow_mutation.domain.specifications.base import Specification
from workflow_mutation.domain.specifications.duration_sane import DurationSaneSpec
from workflow_mutation.domain.specifications.effect_preserved import EffectPreservedSpec
from workflow_mutation.domain.specifications.output_preserved import OutputPreservedSpec

__all__ = [
    "Specification",
    "OutputPreservedSpec",
    "EffectPreservedSpec",
    "DurationSaneSpec",
]
