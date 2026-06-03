"""CLIApprovalGateway — stdin/stdout approval gate for dev + small ops use.

Implements application.ports.gateways.ApprovalGateway. Prompts the user to
approve / reject one mutation at a time.

For production, prefer a persisted queue-based gateway (QueueApprovalGateway,
Phase 2).
"""

from __future__ import annotations

import sys

from workflow_mutation.domain.value_objects.mutation_result import MutationResult


class CLIApprovalGateway:
    """Prompt-the-operator approval gate."""

    def __init__(self, *, auto_approve: bool = False, auto_reject: bool = False) -> None:
        """auto_approve / auto_reject flags are for unattended runs and tests."""
        if auto_approve and auto_reject:
            raise ValueError("cannot set both auto_approve and auto_reject")
        self._auto_approve = auto_approve
        self._auto_reject = auto_reject

    def decide(self, result: MutationResult) -> bool:
        if self._auto_approve:
            return True
        if self._auto_reject:
            return False

        print("─" * 60, file=sys.stderr)
        print(f"Pending approval: {result.name} (v{result.version})", file=sys.stderr)
        print(f"  risk:       {result.risk}", file=sys.stderr)
        print(f"  confidence: {result.confidence:.2f}", file=sys.stderr)
        print(f"  rationale:  {result.rationale}", file=sys.stderr)
        print(f"  diffs:      {len(result.diffs)} change(s)", file=sys.stderr)
        print("─" * 60, file=sys.stderr)

        while True:
            choice = input("Approve? [y/N]: ").strip().lower()
            if choice in ("y", "yes"):
                return True
            if choice in ("", "n", "no"):
                return False
            print("please answer 'y' or 'n'", file=sys.stderr)
