"""Load structural IR/ODG and semantic results using existing endpoint identities."""
import json
from pathlib import Path
from typing import Any

from .models.context import InstantiationContext


def load_context(
    ir_path: str | Path,
    semantic_path: str | Path,
    actor_pool: list[dict[str, Any]] | None = None,
) -> InstantiationContext:
    ir = json.loads(Path(ir_path).read_text(encoding="utf-8-sig"))["data"]
    results = json.loads(Path(semantic_path).read_text(encoding="utf-8-sig"))
    semantic_results = {}
    for entry in results["endpoints"]:
        endpoint = entry["endpoint"]
        endpoint_id = endpoint["endpoint_id"]
        if endpoint_id in semantic_results:
            raise ValueError(f"Duplicate semantic endpoint_id: {endpoint_id}")
        semantic_results[endpoint_id] = endpoint
    missing = {e["endpoint_id"] for e in ir["endpoints"]} - semantic_results.keys()
    return InstantiationContext(
        endpoints=ir["endpoints"],
        dependency_edges=ir["dependency_stats"]["edges"],
        resource_tree=ir["resource_tree"]["root"],
        semantic_results=semantic_results,
        actor_pool=actor_pool if actor_pool is not None else [],
        unresolved_information=[f"Missing semantic result: {key}" for key in sorted(missing)],
    )
