"""Operation-level context selection for the VAmPI-style API IR."""
import json
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path


# Experiment configuration: edit here, no command-line arguments.
IR_FILE = Path(__file__).with_name('response_1796387236965.json')
OUTPUT_FILE = Path(__file__).with_name('selected_context.json')
TARGET_ENDPOINT = 'GET /books/v1/{book_title}'
DEPENDENCY_HOPS = 1  # Maximum graph distance in each direction.


class APIContextSelector:
    def __init__(self, ir_data):
        self.ir = ir_data.get('data', ir_data)
        self.operations_by_id = {o['endpoint_id']: o for o in self.ir['endpoints']}
        if len(self.operations_by_id) != len(self.ir['endpoints']) or not self.operations_by_id:
            raise ValueError('Expected nonempty endpoints with unique endpoint_id')
        self.operation_ids = list(self.operations_by_id)
        self.edges = self.ir['dependency_stats']['edges']
        self.producers_by_consumer = defaultdict(set)
        self.consumers_by_producer = defaultdict(set)
        for e in self.edges:
            p, c = e['producer'], e['consumer']
            if p in self.operations_by_id and c in self.operations_by_id:
                self.producers_by_consumer[c].add(p)
                # Every authenticated operation consumes the login token. Keep login as a producer of its
                # consumers, but do not let a login target pull in the whole API as its consumers.
                if e.get('kind') != 'auth_token':
                    self.consumers_by_producer[p].add(c)
        self.resource_root = self.ir['resource_tree']['root']

    def dependency_selection(self, target, hops=DEPENDENCY_HOPS):
        # Traverse each direction independently; do not jump through a shared login to siblings.
        result = set()
        for adjacency in (self.producers_by_consumer, self.consumers_by_producer):
            seen, frontier = {target}, {target}
            for _ in range(hops):
                frontier = {v for u in frontier for v in adjacency[u]} - seen
                seen.update(frontier)
            result.update(seen - {target})
        return result

    def resource_selection(self, target):
        def ids(node):
            return {o['endpoint_id'] for o in node.get('operations', [])} | set().union(*(ids(c) for c in node.get('children', [])))
        # Walk down towards the target and stop at the outermost collection: it holds the resource, its items and
        # sub-resources. Namespaces are only path prefixes (/identity/api is a whole service in crAPI), so the
        # nearest one is used only when the target is not inside any collection. Root operations stay isolated.
        node = self.resource_root
        while True:
            branch = next((c for c in node.get('children', []) if target in ids(c)), None)
            if branch is None:
                break
            if branch.get('kind') == 'action' and node is not self.resource_root:
                break  # e.g. login: its siblings in the namespace are the context, not the action alone
            node = branch
            if node.get('kind') == 'collection':
                break
        members = {o['endpoint_id'] for o in node.get('operations', [])} if node is self.resource_root else ids(node)
        return (members & self.operations_by_id.keys()) - {target}

    def select(self, target, hops=DEPENDENCY_HOPS):
        if target not in self.operations_by_id:
            raise KeyError(target)
        if hops < 0:
            raise ValueError('hops must be nonnegative')
        dependency_ids = self.dependency_selection(target, hops)
        resource_ids = self.resource_selection(target)
        selected_ids = {target} | dependency_ids | resource_ids
        edges = [deepcopy(e) for e in self.edges if e['producer'] in selected_ids and e['consumer'] in selected_ids]
        endpoints = [deepcopy(self.operations_by_id[key]) for key in self.operation_ids if key in selected_ids]
        for op in endpoints:
            if 'depends_on' in op:
                op['depends_on'] = [e for e in op['depends_on'] if e.get('producer') in selected_ids]
        kinds = Counter()
        missing = []
        def prune(node, root=False):
            children = [n for c in node.get('children', []) if (n := prune(c)) is not None]
            operations = [deepcopy(o) for o in node.get('operations', []) if o['endpoint_id'] in selected_ids]
            if not (root or children or operations):
                return None
            n = deepcopy(node)
            n.update(children=children, operations=operations, id_sources=[deepcopy(s) for s in node.get('id_sources', []) if s.get('producer') in selected_ids])
            kinds[n['kind']] += 1
            if n['kind'] == 'item' and not n['id_sources']:
                missing.append(n['path'])
            return n
        root = prune(self.resource_root, True)
        login = self.ir['dependency_stats']['stats'].get('login_endpoint')
        context = {k: deepcopy(v) for k, v in self.ir.items() if k not in ('endpoints', 'dependency_stats', 'resource_tree', 'endpoint_count')}
        context.update(endpoint_count=len(endpoints), endpoints=endpoints,
                       dependency_stats={'edges': edges, 'stats': {'endpoints': len(endpoints), 'edges': len(edges), 'by_kind': dict(Counter(e['kind'] for e in edges)), 'login_endpoint': login if login in selected_ids else None}},
                       resource_tree={'root': root, 'stats': {'nodes_by_kind': dict(kinds), 'items_without_id_source': missing}})
        debug = {'target': target, 'dependency': sorted(dependency_ids), 'resource': sorted(resource_ids), 'selected': sorted(selected_ids), 'original_count': len(self.operation_ids), 'selected_count': len(selected_ids)}
        return context, debug


def api_context_selector(selector, endpoint, hops=DEPENDENCY_HOPS):
    """Reuse an initialized selector across operations. Return (filtered IR, debug)."""
    target = endpoint['endpoint_id'] if isinstance(endpoint, dict) else endpoint
    return selector.select(target, hops=hops)


if __name__ == '__main__':
    ir_data = json.loads(IR_FILE.read_text(encoding='utf-8-sig'))
    selector = APIContextSelector(ir_data)
    context, debug = api_context_selector(selector, TARGET_ENDPOINT)
    OUTPUT_FILE.write_text(json.dumps(context, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(debug, ensure_ascii=False, indent=2))
