"""Value objects — immutable, no identity, equal-by-value."""

from workflow_mutation.domain.value_objects.confidence_score import ConfidenceScore
from workflow_mutation.domain.value_objects.edge import Edge, EdgeKind
from workflow_mutation.domain.value_objects.effect_spec import (
    EffectKind,
    EffectMutation,
    EffectSpec,
)
from workflow_mutation.domain.value_objects.ids import (
    ApprovalRequestId,
    MutationRunId,
    RowHash,
    StepId,
    WorkflowId,
)
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.numeric_evidence import NumericEvidence
from workflow_mutation.domain.value_objects.output_spec import OutputSpec
from workflow_mutation.domain.value_objects.policy import Policy
from workflow_mutation.domain.value_objects.risk_level import RISK_ORDER, RiskLevel
from workflow_mutation.domain.value_objects.step import (
    ActionType,
    AppFamily,
    Step,
    StepInput,
    StepOutput,
    TargetKind,
)
from workflow_mutation.domain.value_objects.step_diff import StepDiff, StepDiffOp
from workflow_mutation.domain.value_objects.trigger import Trigger, TriggerKind
from workflow_mutation.domain.value_objects.verification_result import VerificationResult
from workflow_mutation.domain.value_objects.workflow_parameter import WorkflowParameter

__all__ = [
    # IDs
    "WorkflowId",
    "StepId",
    "MutationRunId",
    "ApprovalRequestId",
    "RowHash",
    # Step + atoms
    "Step",
    "StepInput",
    "StepOutput",
    "ActionType",
    "AppFamily",
    "TargetKind",
    # Edges + triggers + parameters
    "Edge",
    "EdgeKind",
    "Trigger",
    "TriggerKind",
    "WorkflowParameter",
    # Specs
    "OutputSpec",
    "EffectSpec",
    "EffectKind",
    "EffectMutation",
    # Match + diff + results
    "Match",
    "StepDiff",
    "StepDiffOp",
    "MutationResult",
    "VerificationResult",
    "ConfidenceScore",
    "NumericEvidence",
    # Policy + risk
    "Policy",
    "RiskLevel",
    "RISK_ORDER",
]
