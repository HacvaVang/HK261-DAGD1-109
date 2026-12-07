from pydantic import BaseModel
from typing import Optional, List, Any, Dict


class ParameterModel(BaseModel):
    name: str
    location: str  # "path" | "query" | "header"
    description: Optional[str] = None
    type: Optional[str] = None         # "any" nếu spec không khai báo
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
    description: Optional[str] = None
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
    description: Optional[str] = None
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


class IdSourceModel(BaseModel):
    producer: str                       # endpoint_id cung cấp giá trị id
    producer_field: Optional[str] = None
    kind: str
    confidence: str
    score: int = 0


class ResourceOperationModel(BaseModel):
    endpoint_id: str
    method: str
    action: str                         # "list" | "create" | "read" | "update" | "delete" | "action"
    auth_required: bool = False


class ResourceNodeModel(BaseModel):
    segment: str
    path: str
    kind: str                           # "namespace" | "collection" | "item" | "action"
    resource: Optional[str] = None
    id_param: Optional[str] = None      # chỉ có ở node item
    operations: List[ResourceOperationModel] = []
    id_sources: List[IdSourceModel] = []
    children: List["ResourceNodeModel"] = []


ResourceNodeModel.model_rebuild()


class ResourceTreeModel(BaseModel):
    root: ResourceNodeModel
    stats: Dict[str, Any] = {}


class ParseResultModel(BaseModel):
    spec_version: Optional[str] = None
    title: Optional[str] = None
    endpoint_count: int
    warnings: List[str] = []            # vd spec không qua kiểm tra hợp lệ, phải đọc thô
    dependency_stats: Optional[Dict[str, Any]] = None
    resource_tree: Optional[ResourceTreeModel] = None
    endpoints: List[EndpointModel]


class ParseResponse(BaseModel):
    status: str  # "success" | "error"
    message: Optional[str] = None
    data: Optional[ParseResultModel] = None