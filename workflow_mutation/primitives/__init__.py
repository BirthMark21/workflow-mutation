"""Primitives — reusable deterministic algorithms used by mutations."""

from workflow_mutation.primitives.graph import (
    find_articulation_points,
    find_independent_paths,
    has_cycle,
    topological_order,
)
from workflow_mutation.primitives.preservation import (
    causal_chain_intact,
    compute_effect_set,
    compute_output_set,
    effects_preserved,
    outputs_preserved,
)
from workflow_mutation.primitives.sequence import find_runs
from workflow_mutation.primitives.statistical import (
    compute_quantiles,
    day_of_week_distribution,
    detect_cadence,
    extract_varying_values,
    time_of_day_histogram,
)

__all__ = [
    # graph
    "topological_order",
    "find_independent_paths",
    "find_articulation_points",
    "has_cycle",
    # sequence
    "find_runs",
    # statistical
    "time_of_day_histogram",
    "day_of_week_distribution",
    "detect_cadence",
    "extract_varying_values",
    "compute_quantiles",
    # preservation
    "compute_output_set",
    "compute_effect_set",
    "outputs_preserved",
    "effects_preserved",
    "causal_chain_intact",
]
