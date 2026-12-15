from collections.abc import Iterable

from .models import AbstractTemplate, TemplateCategory


class TemplateLibrary:
    def __init__(self, templates: Iterable[AbstractTemplate]) -> None:
        self._templates: dict[str, AbstractTemplate] = {}
        for template in templates:
            if not isinstance(template, AbstractTemplate):
                raise TypeError("TemplateLibrary accepts AbstractTemplate instances")
            if template.template_id in self._templates:
                raise ValueError(f"Duplicate template_id: {template.template_id}")
            self._templates[template.template_id] = template

    def get_by_id(self, template_id: str) -> AbstractTemplate:
        try:
            return self._templates[template_id]
        except KeyError:
            raise KeyError(f"Unknown template_id: {template_id}") from None

    def get_by_category(self, category: TemplateCategory) -> list[AbstractTemplate]:
        return [
            template
            for template in self._templates.values()
            if template.category == category
        ]

    def get_all(self) -> list[AbstractTemplate]:
        return list(self._templates.values())

    def count(self) -> int:
        return len(self._templates)
