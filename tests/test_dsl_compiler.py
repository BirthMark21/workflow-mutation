"""Tests for the DSL compiler."""

from __future__ import annotations

from pathlib import Path

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.step import Step
from workflow_mutation.dsl.compiler import compile_yaml


_DSL_YAML = """
name: dsl_remove_idle
risk: safe
version: "1.0.0"
detect:
  primitive: find_runs
  args:
    predicate:
      field: preceded_by_idle
      op: eq
      value: true
    min_length: 1
apply:
  operation: remove_steps
  target: matched_steps
verify:
  tier1: structural
rationale_template: "DSL removed {count} idle step(s)"
"""


def test_dsl_compiles_and_detects(tmp_path: Path) -> None:
    yaml_file = tmp_path / "m.yaml"
    yaml_file.write_text(_DSL_YAML, encoding="utf-8")
    cls = compile_yaml(yaml_file)
    assert cls.name == "dsl_remove_idle"
    instance = cls()
    wf = Workflow(
        id="w",
        name="t",
        goal="t",
        source_user="u",
        steps=(
            Step(id="a", action_type="click"),
            Step(id="b", action_type="click", preceded_by_idle=True),
        ),
    )
    matches = instance.detect(wf)
    assert len(matches) == 1
    result = instance.apply(wf, matches[0])
    assert len(result.after.steps) == 1
    assert result.after.steps[0].id == "a"
