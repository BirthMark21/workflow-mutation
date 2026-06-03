"""Aggregates package — consistency boundaries.

Aggregate roots are the entities through which all member access flows:
- WorkflowAggregate: Workflow + Steps + Edges + OutputSpec + EffectSpec
- MutationRunAggregate: MutationRun + applied mutations + provenance refs

The aggregate-root entities themselves live under `domain/entities/`; this
package documents the consistency boundary and re-exports them.
"""

from workflow_mutation.domain.entities.mutation_run import MutationRun as MutationRunAggregate
from workflow_mutation.domain.entities.workflow import Workflow as WorkflowAggregate

__all__ = ["WorkflowAggregate", "MutationRunAggregate"]
