from .loader import load_spec, detect_spec_version, SpecLoadError
from .extractors.endpoint_extractor import extract_endpoints
from .graph.dependency_graph import build_dependency_graph, attach_depends_on
from .graph.resource_tree import build_resource_tree
from .models import ParseResultModel, EndpointModel


def run(content: bytes, filename: str = "spec.yaml") -> ParseResultModel:
    """
    Raises:
        SpecLoadError nếu file không parse được -> service layer sẽ bắt
        exception này và format lại thành ParseResponse(status="error").
    """
    spec, warnings = load_spec(content, filename=filename)

    version = detect_spec_version(spec)
    title = spec.get("info", {}).get("title")

    raw_endpoints = extract_endpoints(spec)

    # Dependency Graph: gắn endpoint_id + depends_on vào từng endpoint
    graph = build_dependency_graph(raw_endpoints)
    raw_endpoints = attach_depends_on(raw_endpoints, graph)

    # Resource Tree: cây tài nguyên theo path, node item kèm nguồn cung cấp id (từ depends_on)
    tree = build_resource_tree(raw_endpoints)

    endpoints = [EndpointModel(**e) for e in raw_endpoints]

    return ParseResultModel(
        spec_version=version,
        title=title,
        endpoint_count=len(endpoints),
        warnings=warnings,
        dependency_stats=graph["stats"],
        resource_tree=tree,
        endpoints=endpoints,
    )