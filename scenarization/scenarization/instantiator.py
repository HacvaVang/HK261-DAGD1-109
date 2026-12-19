"""Deterministic template instantiation without network requests or predicate execution."""
import re
from typing import Any

from .models.context import InstantiationContext, InstantiationRequest
from .models.scenario import AbstractTestScenario, CallStep, Predicate, Term, Variable
from .models.template import AbstractTemplate


class InstantiationError(ValueError):
    """Input lacks a deterministic, supported binding."""


CRUD = {"C": "CREATE", "R": "READ", "RM": "READ_MULTI", "U": "UPDATE", "D": "DELETE"}


def tree_index(root):
    """Inherit the resource of an item for property operations below that item."""
    out = {}

    def visit(node, item_resource=None):
        resource = item_resource or node.get("resource")
        if node.get("kind") == "item":
            resource = node.get("resource") or resource
        for operation in node.get("operations", []):
            out[operation["endpoint_id"]] = (resource, node.get("kind"), operation.get("action"))
        for child in node.get("children", []):
            visit(child, resource if node.get("kind") == "item" or item_resource else None)

    visit(root)
    return out


def creates_by_put(context, endpoint):
    """PUT on a collection creates a member when the members have their own PUT/PATCH for updates."""
    if endpoint["method"].upper() != "PUT" or endpoint.get("path_params"):
        return False
    member = re.compile(re.escape(endpoint["path"].rstrip("/")) + r"/\{[^/{}]+\}/?")
    return any(e["method"].upper() in {"PUT", "PATCH"} and member.fullmatch(e["path"]) for e in context.endpoints)


def operation_metadata(context, endpoint):
    """Return effective hints and retain disagreements as explicit assumptions."""
    eid = endpoint["endpoint_id"]
    semantic = context.semantic_results.get(eid, {}).get("semantic_metadata", {})
    resource, kind, action = tree_index(context.resource_tree).get(eid, (None, None, None))
    crud = semantic.get("crud", "UNKNOWN")
    notes = []
    method = endpoint["method"].upper()
    structural = {"PUT": "UPDATE", "PATCH": "UPDATE", "DELETE": "DELETE"}.get(method)
    if creates_by_put(context, endpoint):
        structural = "CREATE"
    if method == "GET" and kind == "item":
        structural = "READ"
    if method == "GET" and kind == "collection" and action == "list":
        # Only call it a collection read when the IR response actually contains an array.
        if any("[]" in p for p in response_fields(endpoint)):
            structural = "READ_MULTI"
    if structural and crud != structural:
        notes.append(f"CRUD disagreement for {eid}: LLM={crud}, IR-derived={structural}")
        crud = structural
    if str(semantic.get("action", "")).lower() in {"login", "authenticate", "authentication"}:
        crud = "NONE"
        notes.append(f"Authentication action excluded from resource CREATE matching: {eid}")
    state = semantic.get("state_effect", "UNKNOWN")
    if method == "GET" and state in {"RESOURCE_CREATED", "RESOURCE_DELETED", "RESOURCE_UPDATED"}:
        notes.append(f"Unresolved state_effect disagreement for {eid}: {state}")
    if method in {"PUT", "PATCH", "DELETE"} and state == "NONE":
        notes.append(f"Unresolved state_effect disagreement for {eid}: NONE")
    return {"crud": crud, "resource_type": resource or semantic.get("resource_type"),
            "requires_object_reference": bool(endpoint.get("path_params") or any(
                e["consumer"] == eid and e.get("kind") == "resource_id"
                for e in context.dependency_edges))}, notes


def response_fields(endpoint):
    fields = {}

    def walk(schema, prefix):
        if schema.get("type") == "array":
            walk(schema.get("items", {}), prefix + "[]")
        for name, child in schema.get("properties", {}).items():
            path = f"{prefix}.{name}" if prefix else name
            fields[path] = child
            walk(child, path)

    for response in endpoint.get("responses", []):
        if str(response.get("status_code", "")).startswith("2"):
            walk(response.get("json_schema") or {}, "")
    return fields


class Instantiator:
    def __init__(self, context: InstantiationContext):
        self.context = context
        ids = [a.get("actor_id") for a in context.actor_pool]
        if len(ids) != len(set(ids)) or any(not isinstance(a.get("actor_id"), str) or not a.get("role")
                                           for a in context.actor_pool):
            raise InstantiationError("Actor pool requires unique actor_id and a role")
        self.endpoints = {e["endpoint_id"]: e for e in context.endpoints}
        self.meta = {k: operation_metadata(context, e)[0] for k, e in self.endpoints.items()}

    def instantiate(self, template: AbstractTemplate, request: InstantiationRequest) -> AbstractTestScenario:
        self.context.validate_request(request)
        if request.template_id != template.template_id:
            raise InstantiationError("Request/template ID mismatch")
        return _Build(self, template, request).run()


class _Build:
    def __init__(self, engine, template, request):
        self.engine, self.context = engine, engine.context
        self.template, self.request = template, request
        self.target = engine.endpoints[request.target_endpoint_id]
        self.resource = engine.meta[request.target_endpoint_id]["resource_type"]
        self.steps, self.variables, self.bindings, self.actors = [], {}, {}, {}
        self.notes = operation_metadata(self.context, self.target)[1]
        self.notes.append("Predicates and security policies are test assumptions, not verified facts")
        self.resources = {}
        self.last_reads = {}
        self.resource_steps = {}
        self.target_step = None
        self.serial = 0

    def variable(self, name, source="generated", schema=None, actor=None):
        if name not in self.variables:
            self.variables[name] = Variable(source=source, schema_definition=schema or {}, actor_id=actor)
        return "$" + name

    def bind_actors(self):
        pool = sorted(self.context.actor_pool, key=lambda a: a.get("actor_id", ""))
        if self.template.category == "BOLA" and "A" in self.template.actors:
            pool = [a for a in pool if a.get("role") and any(
                b.get("actor_id") != a.get("actor_id") and b.get("role") == a.get("role") for b in pool)]
        used = set()
        for symbol in self.template.actors:
            candidates = [a for a in pool if a.get("actor_id") and a["actor_id"] not in used]
            if symbol == "B" and "A" in self.actors and self.template.category == "BOLA":
                candidates = [a for a in candidates if a.get("role") == self.actors["A"].get("role")]
            if self.template.category == "BFLA" and symbol == "B" and "A" in self.actors:
                candidates = [a for a in candidates if a.get("role") != self.actors["A"].get("role")]
            if not candidates:
                raise InstantiationError(f"No configured actor for {symbol} with required identity/role constraints")
            self.actors[symbol] = dict(candidates[0])
            used.add(candidates[0]["actor_id"])
        self.actors["ANONYMOUS"] = {"actor_id": "ANONYMOUS", "role": "anonymous"}
        self.notes.append("Configured actors and external credentials must be provisioned before execution")
        if self.template.category == "BFLA":
            self.notes.append("EXECUTED is a formal execution-denial obligation; a business-specific side-effect oracle is not inferred")

    def resolve(self, crud, resource=None):
        resource = resource or self.resource
        candidates = [e for eid, e in self.engine.endpoints.items()
                      if self.engine.meta[eid]["crud"] == CRUD.get(crud, crud)
                      and str(self.engine.meta[eid]["resource_type"]).lower() == str(resource).lower()]
        if not candidates and crud == "C":
            candidates = self.collection_creators()
        if not candidates:
            raise InstantiationError(f"No operation for {crud} on resource {resource}")
        # Prefer the exact target, then fewer input parameters and stable identity.
        return min(candidates, key=lambda e: (e["endpoint_id"] != self.target["endpoint_id"],
                                              len(e.get("path_params", [])), e["endpoint_id"]))

    def collection_creators(self):
        """Creators on the collection that holds the target item, when resource names differ (/menu vs {item_id})."""
        if "/{" not in self.target["path"]:
            return []
        collection = self.target["path"].rsplit("/{", 1)[0]
        found = [e for eid, e in self.engine.endpoints.items()
                 if e["path"].rstrip("/") == collection and self.engine.meta[eid]["crud"] == "CREATE"]
        if found:
            self.notes.append(f"Creator chosen by collection path {collection}, not by resource name")
        return found

    def created_identifier(self, name, resource_symbol):
        """Take an identifier from the response that created this resource, if the IR declares it there."""
        for step_id in self.resource_steps.get(resource_symbol, []):
            step = next(s for s in self.steps if s.step_id == step_id)
            if self.engine.meta[step.endpoint_id]["crud"] != "CREATE":
                continue
            fields = response_fields(self.engine.endpoints[step.endpoint_id])
            field = next((f for f in (name, "id") if f in fields), None)
            if field:
                variable = f"extract.{step_id}.{name}"
                step.extract[variable] = "$.body." + field
                self.variables[variable] = Variable(source="extracted", produced_by=step_id,
                                                    extraction=step.extract[variable], actor_id=step.actor)
                self.notes.append(f"{name} taken from {step.endpoint_id} response field {field}; name match unconfirmed")
                return "$" + variable
        return None

    def generated(self, schema, prefix, actor):
        if schema.get("type") == "object" or "properties" in schema:
            return {k: self.generated(v, f"{prefix}.{k}", actor)
                    for k, v in schema.get("properties", {}).items()}
        if schema.get("type") == "array":
            return [self.generated(schema.get("items", {}), prefix + ".item", actor)]
        return self.variable(prefix, schema=schema, actor=actor)

    def emit(self, endpoint, actor, purpose, resource_symbol=None, inject=False, stack=()):
        eid = endpoint["endpoint_id"]
        if eid in stack:
            raise InstantiationError(f"Dependency cycle: {' -> '.join((*stack, eid))}")
        refs = self.resources.setdefault(resource_symbol, {}) if resource_symbol else {}
        request = {}
        dependencies = set()
        for location, key in (("path", "path_params"), ("query", "query_params"), ("header", "header_params")):
            for param in endpoint.get(key, []):
                if location != "path" and not param.get("required"):
                    continue
                name = param["name"]
                if name.lower() == "authorization" and endpoint.get("auth_required"):
                    continue
                value = refs.get(name)
                edges = [e for e in self.context.dependency_edges if e["consumer"] == eid
                         and e.get("param") == name and e.get("location") == location]
                if value is None and edges and not any(e.get("producer_field") for e in edges):
                    # The ODG knows the producer only from the path structure and names no field.
                    value = self.created_identifier(name, resource_symbol)
                    if value is not None:
                        refs[name] = value
                if value is None and edges:
                    edge = sorted(edges, key=lambda e: (-e.get("score", 0), e["producer"]))[0]
                    producer = self.engine.endpoints[edge["producer"]]
                    field = edge["producer_field"]
                    if field not in response_fields(producer):
                        raise InstantiationError(f"ODG extraction not found in IR: {edge['producer']} {field}")
                    step = self.emit(producer, actor, "SETUP", stack=(*stack, eid))
                    variable = f"extract.{step.step_id}.{name}"
                    step.extract[variable] = "$.body." + field.replace("[]", "[0]")
                    self.variables[variable] = Variable(source="extracted", produced_by=step.step_id,
                                                        extraction=step.extract[variable], actor_id=actor)
                    value = "$" + variable
                    self.notes.append(f"ODG candidate chosen for {eid}.{name}: {edge['producer']}; ownership unconfirmed")
                if value is None:
                    if location == "path":
                        raise InstantiationError(f"No resource binding or ODG producer for {eid}.{name}")
                    value = self.variable(f"input.{len(self.steps)}.{name}", schema=param, actor=actor)
                request.setdefault(key, {})[name] = value
        body = endpoint.get("request_body")
        if body:
            schema = body.get("json_schema") or {}
            if not schema:
                raise InstantiationError(f"Missing request body schema: {eid}")
            self.serial += 1
            request["body"] = self.generated(schema, f"input.{self.serial}", actor)
            if self.template.template_id == "T08" and inject:
                first = next(s for s in self.steps if s.purpose == "SETUP" and s.endpoint_id == eid)
                identity_fields = {p["name"] for other_id, other in self.engine.endpoints.items()
                                   if self.engine.meta[other_id]["resource_type"] == self.resource
                                   for p in other.get("path_params", [])}
                for name, value in first.request.get("body", {}).items():
                    if name not in identity_fields:
                        request["body"][name] = value
            if self.template.template_id == "T05" and endpoint == self.target:
                link = self.bindings["p"]["link_parameter"]
                request["body"][link] = self.resources["p"][link]
            if inject:
                prop = self.bindings["f"]["name"]
                if not isinstance(request["body"], dict):
                    raise InstantiationError("Property injection requires an object body")
                request["body"][prop] = self.variable(f"injection.{prop}", schema=self.bindings["f"]["schema"])
            for name, value in (request["body"].items() if isinstance(request["body"], dict) else []):
                if resource_symbol and isinstance(value, str):
                    refs.setdefault(name, value)
        if endpoint.get("auth_required"):
            config = self.actors[actor]
            if not config.get("credentials_source"):
                raise InstantiationError(f"Actor {actor} has no credentials_source for {eid}")
            request["auth_token"] = self.variable(f"actor.{actor}.token", "external", actor=actor)
        for name in re.findall(r'\$([\w.-]+)', str(request)):
            producer = self.variables[name].produced_by
            if producer:
                dependencies.add(producer)
        if self.steps:
            dependencies.add(self.steps[-1].step_id)
        step = CallStep(step_id=f"s{len(self.steps) + 1}", endpoint_id=eid, actor=actor,
                        purpose=purpose, request=request, depends_on=sorted(dependencies))
        self.steps.append(step)
        if resource_symbol:
            self.bindings[resource_symbol] = {"resource_type": self.resource, "fields": dict(refs)}
            self.resource_steps.setdefault(resource_symbol, []).append(step.step_id)
        return step

    def setup(self, symbol, actor):
        if symbol in self.resources:
            return
        self.emit(self.resolve("C"), actor, "SETUP", symbol)

    def bind_property(self):
        testing = (self.request.finding or {}).get("testing_context", {})
        suggested = testing.get("target_properties") or []
        if self.template.applicability["crud"] in {"CREATE", "UPDATE"}:
            available = (self.target.get("request_body") or {}).get("json_schema", {}).get("properties", {})
        else:
            available = response_fields(self.target)
        candidates = [p for p in suggested if p in available]
        if not candidates:
            identifiers = {p["name"] for eid, e in self.engine.endpoints.items()
                           if self.engine.meta[eid]["resource_type"] == self.resource for p in e.get("path_params", [])}
            candidates = sorted(p for p, s in available.items() if s.get("type") not in {"object", "array"}
                                and p not in identifiers)
        if not candidates:
            raise InstantiationError("No property supported by target IR schema")
        prop = candidates[0]
        self.bindings["f"] = {"name": prop, "schema": available[prop]}
        self.bindings["f"]["candidate_value"] = self.variable(f"injection.{prop}", schema=available[prop])
        self.notes.append(f"Restriction on property {prop} is an unconfirmed test hypothesis")

    def conditions(self, expressions):
        result = []
        for expression in expressions:
            match = re.fullmatch(r"(NOT )?([A-Z_]+)\((.*)\)", expression)
            if not match:
                raise InstantiationError(f"Unsupported predicate syntax: {expression}")
            terms = []
            for value in (a.strip() for a in match[3].split(",")):
                if value in self.actors:
                    kind = "actor"
                elif value == "f" and value in self.bindings:
                    kind = "property"
                elif value in self.bindings:
                    kind = "operation" if value == "X" else "resource"
                elif value in {"READ", "READ_MULTI", "WRITE", "UPDATE", "DELETE", "CREATE_CHILD"}:
                    kind = "literal"
                else:
                    raise InstantiationError(f"Unbound predicate symbol: {value}")
                terms.append(Term(kind=kind, value=value))
            result.append(Predicate(name=match[2], negated=bool(match[1]), arguments=terms))
        return result

    def run(self):
        self.bind_actors()
        expected = self.template.applicability["crud"]
        actual = self.engine.meta[self.target["endpoint_id"]]["crud"]
        if expected != "ANY" and expected != actual:
            raise InstantiationError(f"Template CRUD {expected} does not match target {actual}")
        if self.template.template_id == "T05":
            links = [e for e in self.context.dependency_edges if e["consumer"] == self.target["endpoint_id"]
                     and e.get("kind") == "resource_id" and e.get("location") == "body"]
            if len(links) != 1:
                raise InstantiationError("Parent/child creation requires one explicit body parent-link ODG edge")
            edge = links[0]
            parent = self.engine.endpoints[edge["producer"]]
            if self.engine.meta[parent["endpoint_id"]]["crud"] != "CREATE":
                raise InstantiationError("Parent-link requires an ownership-establishing CREATE producer")
            step = self.emit(parent, "A", "SETUP", "p")
            field = edge["producer_field"]
            if field not in response_fields(parent):
                raise InstantiationError("Parent-link extraction missing in IR")
            name = "parent.identifier"
            step.extract[name] = "$.body." + field.replace("[]", "[0]")
            self.variables[name] = Variable(source="extracted", produced_by=step.step_id, extraction=step.extract[name])
            self.resources["p"][edge["param"]] = "$" + name
            self.bindings["p"].update(link_parameter=edge["param"], fields=dict(self.resources["p"]))
        if "f" in self.template.resources:
            self.bind_property()
        self.bindings["X"] = {"endpoint_id": self.target["endpoint_id"]}
        target_crud = expected if expected != "ANY" else actual
        for expression in self.template.sequence:
            match = re.fullmatch(r"([A-Z]+)\((.*)\)", expression)
            if not match:
                raise InstantiationError(f"Unsupported sequence syntax: {expression}")
            verb, args = match[1], [x.strip() for x in match[2].split(",")]
            if verb == "SETUP":
                if args[0] != "X":
                    self.setup(args[0], "A" if "A" in self.actors else "B")
                continue
            if verb == "VERIFY":
                # Baseline is verified by a formal success predicate. Function access
                # checks execution denial and cannot infer arbitrary business side effects.
                if self.template.template_id == "T05":
                    self.emit(self.resolve("R"), "A", "VERIFICATION", "c")
                continue
            actor = args[0]
            symbol = next((a for a in args[1:] if a in self.template.resources and a != "f"), None)
            is_target = verb == "X" or CRUD.get(verb) == target_crud
            is_attack = is_target and (actor == "B" or self.template.category == "BASELINE")
            # T08's first CREATE is its control, second CREATE is the injection attempt.
            if self.template.template_id == "T08":
                is_attack = verb == "C" and "+f" in args
            if verb == "X":
                endpoint = self.target
                symbol = "function_resource"
                if endpoint.get("path_params"):
                    if actor == "B" and actual in {"UPDATE", "DELETE"}:
                        symbol = "function_resource_B"
                    self.setup(symbol, "A" if "A" in self.actors else actor)
            elif is_target:
                endpoint = self.target
            else:
                endpoint = self.resolve(verb)
            if verb == "C" and not is_attack:
                purpose = "SETUP"
            elif is_attack:
                purpose = "BASELINE" if self.template.category == "BASELINE" else "SECURITY_TEST"
            elif self.target_step:
                purpose = "VERIFICATION"
            else:
                purpose = "BASELINE"
            step = self.emit(endpoint, actor, purpose, symbol, inject="+f" in args)
            if verb in {"R", "RM"} and symbol:
                self.last_reads[symbol] = step.step_id
            if is_attack:
                self.target_step = step.step_id
        if not self.target_step:
            raise InstantiationError("Template produced no target step")
        if self.template.category == "BOPLA" and expected in {"CREATE", "UPDATE"}:
            reads = [s for s in self.steps if s.purpose == "VERIFICATION"]
            prop = self.bindings["f"]["name"]
            if not reads or not any(p == prop or p.endswith("." + prop)
                                    for p in response_fields(self.engine.endpoints[reads[-1].endpoint_id])):
                raise InstantiationError(f"Injected property {prop} cannot be observed through verification IR")
        # Resource predicates refer to both concrete identity bindings and observation steps.
        for symbol, binding in self.bindings.items():
            if symbol not in {"X", "f"}:
                binding["observations"] = self.resource_steps.get(symbol, [])
        self.bindings["X"]["observations"] = [s.step_id for s in self.steps if s.endpoint_id == self.target["endpoint_id"]]
        prerequisites = [Predicate(name="STEP_SUCCEEDED", arguments=[Term(kind="step", value=s.step_id)])
                         for s in self.steps[:next(i for i, s in enumerate(self.steps) if s.step_id == self.target_step)]]
        prerequisites += [Predicate(name="EXTRACTED_VALUE_PRESENT", arguments=[Term(kind="variable", value=name)])
                          for name, var in self.variables.items() if var.source == "extracted"
                          and next(i for i, s in enumerate(self.steps) if s.step_id == var.produced_by)
                          < next(i for i, s in enumerate(self.steps) if s.step_id == self.target_step)]
        if expected == "UPDATE":
            attack = next(s for s in self.steps if s.step_id == self.target_step)
            baseline = next((s for s in self.steps if s.purpose == "BASELINE"), None)
            verification = next((s for s in self.steps if s.purpose == "VERIFICATION"), None)
            observable = []
            if baseline and verification:
                for name, value in attack.request.get("body", {}).items():
                    if not isinstance(value, str) or not value.startswith("$"):
                        continue
                    for path in response_fields(self.engine.endpoints[baseline.endpoint_id]):
                        if (path == name or path.endswith("." + name)) and path in response_fields(self.engine.endpoints[verification.endpoint_id]):
                            observable.append((value[1:], path))
            if not observable:
                raise InstantiationError("UPDATE has no observable field for detecting a state change")
            for name, path in observable:
                prerequisites.append(Predicate(name="DIFFERENT_FROM_FIELD", arguments=[
                    Term(kind="variable", value=name), Term(kind="step", value=baseline.step_id), Term(kind="literal", value=path)]))
        scenario = AbstractTestScenario(
            scenario_id=f"{self.template.template_id}:{self.target['endpoint_id']}:{self.request.generation_strategy}",
            template_id=self.template.template_id, category=self.template.category,
            target_endpoint_id=self.target["endpoint_id"], generation_strategy=self.request.generation_strategy,
            actors=self.actors, variables=self.variables, bindings=self.bindings, call_sequence=self.steps,
            precondition=self.conditions(self.template.actor_constraints + self.template.resource_constraints + self.template.precondition) + prerequisites,
            security_policy=self.conditions(self.template.security_policy),
            postcondition=self.conditions(self.template.postcondition),
            precondition_before=self.target_step,
            policy_source=(self.request.finding or {}).get("testing_context", {}).get("policy_source", "inferred"),
            assumptions=self.notes,
            provenance={"finding": self.request.finding, "semantic_result": self.context.semantic_results.get(self.target["endpoint_id"]),
                        "template_sequence": self.template.sequence})
        from .validator import validate_scenario
        errors = validate_scenario(scenario, self.context)
        if errors:
            raise InstantiationError("; ".join(errors))
        return scenario
