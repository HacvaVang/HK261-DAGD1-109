"""Serializable Level 2 contract. Predicate evaluation belongs to stage 2."""
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Variable(Contract):
    source: Literal["generated", "external", "extracted"]
    schema_definition: dict[str, Any] = Field(default_factory=dict)
    produced_by: str | None = None
    extraction: str | None = None
    actor_id: str | None = None


class Term(Contract):
    kind: Literal["actor", "resource", "property", "operation", "step", "variable", "literal"]
    value: str


class Predicate(Contract):
    name: str
    negated: bool = False
    arguments: list[Term]


class CallStep(Contract):
    step_id: str
    endpoint_id: str
    actor: str
    purpose: Literal["SETUP", "AUTHENTICATION", "BASELINE", "SECURITY_TEST", "VERIFICATION"]
    request: dict[str, Any] = Field(default_factory=dict)
    depends_on: list[str] = Field(default_factory=list)
    extract: dict[str, str] = Field(default_factory=dict)


class AbstractTestScenario(Contract):
    scenario_id: str
    template_id: str
    category: Literal["BOLA", "BOPLA", "BFLA", "BASELINE"]
    target_endpoint_id: str
    generation_strategy: Literal["HYPOTHESIS_DRIVEN", "COVERAGE_DRIVEN"]
    actors: dict[str, dict[str, Any]]
    variables: dict[str, Variable]
    bindings: dict[str, dict[str, Any]]
    call_sequence: list[CallStep]
    precondition: list[Predicate]
    security_policy: list[Predicate]
    postcondition: list[Predicate]
    precondition_before: str
    policy_source: str = "inferred"
    assumptions: list[str] = Field(default_factory=list)
    provenance: dict[str, Any] = Field(default_factory=dict)
