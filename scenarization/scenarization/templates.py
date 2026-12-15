"""Abstract Security Test Template Library (Level 1). A = authorized actor, B = tester."""
from dataclasses import dataclass

@dataclass(frozen=True)
class StepSpec:
    role: str                  # SETUP | DEPS | BASE_READ | TARGET | VERIFY_READ
    actor: str = "authorized"  # authorized | tester
    purpose: str = "SETUP"
    inject: bool = False
    fresh: bool = False        # tạo instance mới (BFLA mutating)

@dataclass(frozen=True)
class Template:
    template_id: str
    category: str
    abstract: str
    steps: tuple[StepSpec, ...]

S = StepSpec
_T = [
 Template("BOLA_OBJECT_READ", "BOLA", "C^A,R^A,R^B",
   (S("SETUP"), S("BASE_READ", "authorized", "BASELINE"), S("TARGET", "tester", "SECURITY_TEST"))),
 Template("BOLA_OBJECT_READ_MULTI", "BOLA", "C^A,RM^A,RM^B",
   (S("SETUP"), S("TARGET", "authorized", "BASELINE"), S("TARGET", "tester", "SECURITY_TEST"))),
 Template("BOLA_OBJECT_UPDATE", "BOLA", "C^A,R^A,U^B,R^A",
   (S("SETUP"), S("BASE_READ", "authorized", "BASELINE"), S("TARGET", "tester", "SECURITY_TEST"),
    S("VERIFY_READ", "authorized", "VERIFICATION"))),
 Template("BOLA_OBJECT_DELETE", "BOLA", "C^A,R^A,D^B,R^A",
   (S("SETUP"), S("BASE_READ", "authorized", "BASELINE"), S("TARGET", "tester", "SECURITY_TEST"),
    S("VERIFY_READ", "authorized", "VERIFICATION"))),
 Template("BOPLA_PROPERTY_READ", "BOPLA", "Setup,R^H,R^L",
   (S("SETUP"), S("TARGET", "authorized", "BASELINE"), S("TARGET", "tester", "SECURITY_TEST"))),
 Template("BOPLA_CREATE_INJECTION", "BOPLA", "C^{+f},R",
   (S("DEPS"), S("TARGET", "tester", "SECURITY_TEST", inject=True), S("VERIFY_READ", "authorized", "VERIFICATION"))),
 Template("BOPLA_UPDATE_INJECTION", "BOPLA", "C,R,U^{+f},R",
   (S("SETUP"), S("BASE_READ", "authorized", "BASELINE"), S("TARGET", "tester", "SECURITY_TEST", inject=True),
    S("VERIFY_READ", "authorized", "VERIFICATION"))),
 Template("BFLA_FUNCTION_ACCESS", "BFLA", "Setup,F^H,F^L,Verify",
   (S("SETUP"), S("TARGET", "authorized", "BASELINE"), S("SETUP", fresh=True),
    S("TARGET", "tester", "SECURITY_TEST"), S("VERIFY_READ", "authorized", "VERIFICATION"))),
]
LIBRARY = {t.template_id: t for t in _T}

def select_template(category: str, crud: str, test_kind: str | None):
    """CRUD-aware selection. Ưu tiên test_kind do LLM đề xuất nếu hợp lệ với category, ngược lại suy từ CRUD."""
    if test_kind and f"{category}_{test_kind}" in LIBRARY:
        return LIBRARY[f"{category}_{test_kind}"]
    table = {
        "BOLA": {"R": "OBJECT_READ",
                 "RM": "OBJECT_READ_MULTI",
                 "U": "OBJECT_UPDATE",
                 "D": "OBJECT_DELETE"},
        "BOPLA": {"R": "PROPERTY_READ", "RM": "PROPERTY_READ", "C": "CREATE_INJECTION", "U": "UPDATE_INJECTION"},
        "BFLA": {k: "FUNCTION_ACCESS" for k in ("C", "R", "RM", "U", "D", "NONE", "UNKNOWN")},
    }
    k = table.get(category, {}).get(crud)
    return LIBRARY.get(f"{category}_{k}") if k else None
