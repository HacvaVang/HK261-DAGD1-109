**Scenarization MVP ? Level 1 to Level 2**

The package consumes IR/ODG, LLM results and YAML templates, then exports ordered API calls and formal predicates as JSON. It sends no HTTP requests.

Run from the scenarization directory.

```powershell
python -B -m pytest tests -q -p no:cacheprovider
python -B -m scenarization --ir ../prompt_architecture/openapi_ir/response_1796387236965.json --semantic ../prompt_architecture/output/result_20261215_024635.json --actors fixtures/actors.logical.json --out fixtures/vampi_mvp.generated.json
```

Install pydantic v2, PyYAML and pytest in the Python environment used for these commands.

| File | Responsibility |
| --- | --- |
| models/template.py | YAML template contract |
| models/context.py | Context and per-template request |
| models/scenario.py | Level 2 output contract |
| template_loader.py | YAML deserialization |
| template_library.py | Collection and unique template IDs |
| template_selector.py | CRUD/category/reference candidate selection |
| context_loader.py | IR and semantic-result identity join |
| instantiator.py | Resolution, binding, dependency ordering and predicate instantiation |
| validator.py | Operation, variable, dependency and predicate references |
| scenarizer.py | Hybrid generation and coverage report |
| __main__.py | JSON input/output command |

**Configuration and provenance**

The example actor pool declares logical users and an administrator. Credentials are external symbolic inputs. It contains no real accounts or tokens. Roles and access restrictions remain assumptions until the executor checks preconditions. Actor A/B identities are distinct. BOLA requires equal roles. The MVP uses different roles for BFLA.

The engine preserves the original semantic result in provenance. IR structure helps disambiguate collection reads and nested property operations. Known authentication actions are excluded from resource CREATE matching. Disagreements are recorded, and upstream JSON is preserved.

Hypothesis-driven requests retain the finding. Coverage-driven requests can propose a property from the IR schema and explicitly label its restriction as unconfirmed. Candidate selection checks CRUD applicability before instantiation. Failed bindings and findings without an applicable template appear in report.

**Output interpretation**

Actors, variables, resource/property/operation bindings, ordered calls, precondition, security_policy and postcondition constitute the output contract. Every call identifies an endpoint from IR. Symbolic request values use $variable.name. Generated inputs carry their IR schemas for the executor to generate actual values. External inputs must be supplied by configuration. Extracted values identify a producer step and a response path.

Extraction paths start with $.body. Array producers select [0] deterministically. EXTRACTED_VALUE_PRESENT prevents an empty result from satisfying setup. Dependencies include variable producers and sequence ordering. Cycles fail explicitly. Alternative ODG producers are ranked by score and endpoint ID without backtracking.

Predicates are structured nodes with name, negated and typed arguments. Resource terms refer to bindings containing identity fields and observation step IDs. Property f contains a response/request field path and a candidate value. Operation X identifies the target and its observation steps. PERMITTED and RESTRICTED are policy assumptions. STEP_SUCCEEDED refers to a concrete prerequisite call. DIFFERENT_FROM_FIELD requires an update candidate to differ from its baseline response field.

precondition_before identifies the target call checkpoint. Preconditions and policy assumptions are evaluated after prerequisites and before that call. Postconditions apply after all verification calls. For T08, EQUIVALENT_CONTEXT compares the same actor, operation and non-identity/non-injected input fields. For T05, CHILD_OF describes the proposed parent-link relationship of the creation request.

The executor must implement predicate semantics and stop or mark the test inconclusive when a precondition fails. EXECUTED requires a business-specific execution oracle. The MVP emits this obligation without inferring arbitrary side effects.

**Limits and coverage**

Baseline and security endpoint coverage are separate. Security coverage measures generated conditional scenarios, with security_policy_status set to conditional_unverified. It does not establish that every endpoint has a real authorization boundary or a vulnerability. BFLA coverage proposals for public endpoints depend on unconfirmed PERMITTED assumptions.

VAmPI can instantiate ten template IDs. T05 has a synthetic parent/child test with an explicit body resource-link ODG edge. The real VAmPI input provides no such binding. Missing resource creators and unobservable injected/update fields are reported instead of producing those scenarios. Password changes cannot be verified through a response schema that hides passwords.

The implementation does not automatically provision accounts, run requests, evaluate predicates or perform dynamic scanning. The legacy scenario_models.py remains for existing model exports and is unused by this pipeline.

tests/test_context.py verifies real input joins. tests/test_instantiator.py covers ten real templates, synthetic T05, deterministic generation, actor constraints, independent resources for mutating BFLA calls, extraction dependencies, cycle failures, missing credentials, invalid references and source preservation.
