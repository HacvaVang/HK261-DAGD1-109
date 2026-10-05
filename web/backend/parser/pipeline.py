
from .loader import load_spec, detect_spec_version, SpecLoadError
from .extractors.endpoint_extractor import extract_endpoints
from .models import ParseResultModel, EndpointModel


def run(content: bytes, filename: str = "spec.yaml") -> ParseResultModel:
    """
    Raises:
        SpecLoadError nếu file không parse được -> service layer sẽ bắt
        exception này và format lại thành ParseResponse(status="error").
    """
    spec = load_spec(content, filename=filename)

    version = detect_spec_version(spec)
    title = spec.get("info", {}).get("title")

    raw_endpoints = extract_endpoints(spec)
    endpoints = [EndpointModel(**e) for e in raw_endpoints]

    return ParseResultModel(
        spec_version=version,
        title=title,
        endpoint_count=len(endpoints),
        endpoints=endpoints,
    )