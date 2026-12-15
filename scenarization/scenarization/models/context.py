"""Input contracts preserving upstream payloads without correcting LLM claims."""
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class InstantiationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    template_id: str = Field(min_length=1)
    target_endpoint_id: str = Field(min_length=1)
    generation_strategy: Literal["HYPOTHESIS_DRIVEN", "COVERAGE_DRIVEN"]
    finding: dict[str, Any] | None = None

    @model_validator(mode="after")
    def require_hypothesis(self):
        if self.generation_strategy == "HYPOTHESIS_DRIVEN" and not self.finding:
            raise ValueError("HYPOTHESIS_DRIVEN requires a finding")
        return self


class InstantiationContext(BaseModel):
    model_config = ConfigDict(extra="forbid")
    endpoints: list[dict[str, Any]]
    dependency_edges: list[dict[str, Any]]
    resource_tree: dict[str, Any]
    semantic_results: dict[str, dict[str, Any]]
    actor_pool: list[dict[str, Any]] = Field(default_factory=list)
    unresolved_information: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_links(self):
        ids = [e["endpoint_id"] for e in self.endpoints]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate IR endpoint_id")
        index = dict(zip(ids, self.endpoints))
        for key, result in self.semantic_results.items():
            if key not in index or result.get("endpoint_id") != key:
                raise ValueError(f"Invalid semantic endpoint_id: {key}")
            for field in ("path", "method", "operation_id"):
                if result.get(field) != index[key].get(field):
                    raise ValueError(f"Identity mismatch for {key}: {field}")
        for edge in self.dependency_edges:
            if edge.get("consumer") not in index or edge.get("producer") not in index:
                raise ValueError("ODG references an unknown endpoint")
        return self

    def validate_request(self, request: InstantiationRequest) -> None:
        if request.target_endpoint_id not in {e["endpoint_id"] for e in self.endpoints}:
            raise ValueError("Unknown target_endpoint_id")
        if request.finding is not None:
            result = self.semantic_results.get(request.target_endpoint_id, {})
            if request.finding not in result.get("findings", []):
                raise ValueError("Finding does not belong to target endpoint")
