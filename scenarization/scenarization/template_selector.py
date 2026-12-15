from collections.abc import Mapping, Sequence
from typing import Any

from .models import AbstractTemplate
from .template_library import TemplateLibrary

_CRUD_ALIASES = {
    "C": "CREATE",
    "R": "READ",
    "RM": "READ_MULTI",
    "U": "UPDATE",
    "D": "DELETE",
}
_SUPPORTED_CRUD = {"CREATE", "READ", "READ_MULTI", "UPDATE", "DELETE", "NONE", "UNKNOWN"}
_SECURITY_CATEGORIES = {"BOLA", "BOPLA", "BFLA"}


def select_candidates(
    operation_metadata: Mapping[str, Any], library: TemplateLibrary
) -> list[AbstractTemplate]:
    """Return security templates whose declared applicability matches an operation."""
    crud = operation_metadata.get("crud")
    if not isinstance(crud, str):
        raise ValueError("operation_metadata must include a string 'crud'")

    normalized_crud = crud.strip().upper()
    normalized_crud = _CRUD_ALIASES.get(normalized_crud, normalized_crud)
    if normalized_crud not in _SUPPORTED_CRUD:
        raise ValueError(f"Unsupported CRUD value: {crud}")

    requires_object_reference = operation_metadata.get("requires_object_reference")
    if requires_object_reference is not None and not isinstance(
        requires_object_reference, bool
    ):
        raise ValueError("'requires_object_reference' must be a boolean when provided")

    categories = operation_metadata.get("categories")
    if categories is not None:
        if isinstance(categories, str):
            categories = [categories]
        if not isinstance(categories, Sequence) or isinstance(categories, bytes):
            raise ValueError("'categories' must be a category name or a sequence of names")
        if any(not isinstance(category, str) for category in categories):
            raise ValueError("'categories' must contain only category names")
        requested_categories = {category.upper() for category in categories}
        invalid_categories = requested_categories - _SECURITY_CATEGORIES
        if invalid_categories:
            raise ValueError(f"Unsupported security categories: {sorted(invalid_categories)}")
    else:
        requested_categories = _SECURITY_CATEGORIES

    candidates = []
    for template in library.get_all():
        if template.category not in requested_categories:
            continue

        template_crud = template.applicability["crud"]
        if template_crud != "ANY" and template_crud != normalized_crud:
            continue

        if (
            requires_object_reference is False
            and template.applicability.get("requires_object_reference") is True
        ):
            continue
        candidates.append(template)

    return candidates
