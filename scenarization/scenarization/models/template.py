from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, field_validator

TemplateCategory = Literal["BOLA", "BOPLA", "BFLA", "BASELINE"]
_CRUD_VALUES = {"CREATE", "READ", "READ_MULTI", "UPDATE", "DELETE", "ANY"}


class AbstractTemplate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    template_id: str
    name: str
    category: TemplateCategory
    description: str
    applicability: dict[str, Any]
    actors: list[str]
    actor_constraints: list[str]
    resources: list[str]
    resource_constraints: list[str]
    sequence: list[str]
    precondition: list[str]
    security_policy: list[str]
    postcondition: list[str]

    @field_validator("template_id", "name", "description")
    @classmethod
    def require_non_empty_text(cls, value: str) -> str:
        if not value:
            raise ValueError("must not be empty")
        return value

    @field_validator("applicability")
    @classmethod
    def validate_applicability(cls, value: dict[str, Any]) -> dict[str, Any]:
        crud = value.get("crud")
        if not isinstance(crud, str) or crud not in _CRUD_VALUES:
            raise ValueError(f"applicability.crud must be one of {sorted(_CRUD_VALUES)}")

        if "requires_object_reference" in value and not isinstance(
            value["requires_object_reference"], bool
        ):
            raise ValueError("applicability.requires_object_reference must be a boolean")
        return value

    @field_validator("sequence")
    @classmethod
    def require_non_empty_sequence(cls, value: list[str]) -> list[str]:
        if not value or any(not step.strip() for step in value):
            raise ValueError("sequence must contain at least one non-empty step")
        return value
