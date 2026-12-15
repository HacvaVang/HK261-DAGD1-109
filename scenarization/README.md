# Scenarization Prototype (Giai đoạn 1)
`LLM Output (JSON) + ODG  ->  Abstract Test Scenario (Level 2, JSON)`

Chạy: `pip install pydantic pytest && python -m scenarization fixtures/vampi_llm_output.json -o out.json && pytest -q`
(không truyền `--odg` thì `odg.py` tự dựng ODG heuristic; khi có ODG từ Dependency Analysis thì truyền file `{"edges":[{"consumer","producer","field"}]}`).

| File | Vai trò |
|---|---|
| models.py | Pydantic: input (Operation, Finding, ODG) & output (TestScenario, CallStep) |
| templates.py | Template Library (8 mẫu BOLA/BOPLA/BFLA) + CRUD-aware `select_template` |
| resolver.py | Duyệt ODG (producer chain, topological, chống chu trình) |
| builder.py | Sinh Call Sequence: auth -> setup -> baseline -> security test -> verify; bind biến `$var.*` |
| conditions.py | Pre/Post condition dạng AST (expr.py = Predicate Registry) |
| validator.py | Kiểm tra step_id, depends_on, biến dùng-trước-khi-định-nghĩa, predicate hợp lệ |
| scenarizer.py | Orchestrator + report (skipped / unsupported / failed + lý do) |

```
scenarization/
├── models/
│   ├── enums.py
│   ├── actor.py
│   ├── resource.py
│   ├── expression.py
│   ├── template.py
│   └── step.py
├── templates/
│   ├── bola/
│   │   ├── read.json
│   │   ├── read_multi.json
│   │   ├── update.json
│   │   ├── delete.json
│   │   └── create.json
│   ├── bopla/
│   │   ├── read.json
│   │   ├── read_multi.json
│   │   ├── create.json
│   │   └── update.json
│   ├── bfla/
│   │   └── function_access.json
│   └── baseline.json
├── template_library.py
└── tests/
    └── test_template_library.py
```