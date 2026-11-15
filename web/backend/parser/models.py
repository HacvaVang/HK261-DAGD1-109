from pydantic import BaseModel
from typing import Optional, List, Any, Dict


class ParameterModel(BaseModel):
    name: str
    location: str  # "path" | "query" | "header"
    type: Optional[str] = None          # "any" nếu spec không khai báo
    format: Optional[str] = None
    required: bool = False
    nullable: bool = False
    type_inferred: bool = False         # True nếu type do parser suy luận, không có trong spec
    default: Optional[Any] = None
    enum: Optional[List[Any]] = None
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    min_length: Optional[int] = None
    max_length: Optional[int] = None
    pattern: Optional[str] = None
    items: Optional[Dict[str, Any]] = None


class RequestBodyModel(BaseModel):
    required: bool = False
    content_type: Optional[str] = None
    other_content_types: List[str] = []
    json_schema: Optional[Dict[str, Any]] = None  # schema đã simplify (đệ quy)


class ResponseModel(BaseModel):
    status_code: str
    description: Optional[str] = None
    content_type: Optional[str] = None
    json_schema: Optional[Dict[str, Any]] = None  # None = spec không mô tả cấu trúc


class DependencyEdge(BaseModel):
    param: str
    location: str                       # "path" | "query" | "body" | "header"
    producer: str                       # endpoint_id của endpoint cung cấp giá trị
    producer_field: Optional[str] = None
    kind: str                           # "resource_id" | "path_structure" | "auth_token"
    confidence: str                     # "high" | "medium" | "low"
    score: int = 0
    evidence: List[str] = []


class EndpointModel(BaseModel):
    endpoint_id: Optional[str] = None   # "METHOD path"
    path: str
    method: str
    operation_id: Optional[str] = None
    summary: Optional[str] = None
    tags: List[str] = []
    deprecated: bool = False
    auth_required: bool = False
    auth_schemes: List[str] = []
    path_params: List[ParameterModel] = []
    query_params: List[ParameterModel] = []
    header_params: List[ParameterModel] = []
    request_body: Optional[RequestBodyModel] = None
    responses: List[ResponseModel] = []
    depends_on: List[DependencyEdge] = []


class ParseResultModel(BaseModel):
    spec_version: Optional[str] = None
    title: Optional[str] = None
    endpoint_count: int
    dependency_stats: Optional[Dict[str, Any]] = None
    endpoints: List[EndpointModel]


class ParseResponse(BaseModel):
    status: str  # "success" | "error"
    message: Optional[str] = None
    data: Optional[ParseResultModel] = None