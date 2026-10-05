from pydantic import BaseModel
from typing import Optional, List


class ParameterModel(BaseModel):
    name: str
    location: str  # "path" | "query" | "header"
    type: Optional[str] = None
    format: Optional[str] = None
    required: bool = False


class EndpointModel(BaseModel):
    path: str
    method: str
    operation_id: Optional[str] = None
    summary: Optional[str] = None
    auth_required: bool = False
    auth_schemes: List[str] = []
    path_params: List[ParameterModel] = []
    query_params: List[ParameterModel] = []


class ParseResultModel(BaseModel):
    spec_version: Optional[str] = None
    title: Optional[str] = None
    endpoint_count: int
    endpoints: List[EndpointModel]


class ParseResponse(BaseModel):
    status: str  # "success" | "error"
    message: Optional[str] = None
    data: Optional[ParseResultModel] = None