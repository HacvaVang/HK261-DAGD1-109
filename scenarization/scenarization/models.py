import re
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, model_validator

CRUD = Literal["C", "R", "RM", "U", "D", "NONE", "UNKNOWN"]
Category = Literal["BOLA", "BOPLA", "BFLA"]
TestKind = Literal["OBJECT_READ", "OBJECT_READ_MULTI", "OBJECT_UPDATE", "OBJECT_DELETE",
                   "PROPERTY_READ", "CREATE_INJECTION", "UPDATE_INJECTION", "FUNCTION_ACCESS"]

# ---------- INPUT: LLM output (tối giản của 04_output.v2.schema.json) ----------
class ResourceId(BaseModel):
    name: str
    location: Literal["path", "query", "body", "header"] = "path"
    response_field: Optional[str] = None          # field trong response chứa id (nếu có)

class Operation(BaseModel):
    operation_id: str
    method: str
    path: str
    crud: CRUD = "UNKNOWN"
    action: Optional[str] = None                  # vd AUTHENTICATE, APPROVE, DELETE_USER
    resource_type: Optional[str] = None
    resource_identifiers: list[ResourceId] = []
    state_effect: Optional[Literal["none", "create", "modify", "delete"]] = None
    auth_required: bool = True
    request_fields: list[str] = []
    response_fields: list[str] = []
    token_field: str = "token"                    # dùng cho op AUTHENTICATE
    evidence: list[str] = []
    path_params: list[str] = []

    @model_validator(mode="after")
    def _derive(self):
        if not self.path_params:
            self.path_params = re.findall(r"{(\w+)}", self.path)
        self.method = self.method.upper()
        return self

class Finding(BaseModel):
    finding_id: str
    category: Category
    operation_id: str
    status: str = "potential"
    test_kind: Optional[TestKind] = None
    target_identifiers: list[str] = []
    target_properties: list[str] = []
    authorized_actor: str = "owner"
    test_actor: str = "attacker"
    expected_policy: str = "deny"
    policy_source: Literal["declared", "inferred"] = "inferred"

class LLMOutput(BaseModel):
    operations: list[Operation]
    findings: list[Finding]

class Edge(BaseModel):                            # consumer phụ thuộc producer
    consumer: str
    producer: str
    field: str                                    # tên param ở consumer
    producer_field: Optional[str] = None

class ODG(BaseModel):
    edges: list[Edge] = []

# ---------- OUTPUT: Abstract Test Scenario (Level 2) ----------
class CallStep(BaseModel):
    step_id: str
    purpose: Literal["AUTHENTICATION", "SETUP", "BASELINE", "SECURITY_TEST", "VERIFICATION"]
    operation: dict[str, str]
    actor: str
    request: dict[str, Any] = {}
    depends_on: list[str] = []
    extract: dict[str, str] = {}
    save_response: bool = False
    assertions: list[dict] = []

class TestScenario(BaseModel):
    scenario_id: str
    finding_id: str
    target_operation: dict[str, str]
    owasp_category: str
    vulnerability_type: str
    template_id: str
    abstract_sequence: str
    actors: dict[str, dict[str, str]]
    variables: dict[str, dict[str, str]]
    security_assumptions: list[str]
    pre_condition: dict
    call_sequence: list[CallStep]
    post_condition: dict
    metadata: dict[str, Any] = {}
    warnings: list[str] = []
