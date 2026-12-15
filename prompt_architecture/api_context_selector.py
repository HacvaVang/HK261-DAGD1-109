"""Operation-level context selection for the VAmPI-style API IR.
Install: pip install scikit-learn
Run: python api_context_selector.py (edit constants below).
"""
import json
import re
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# Experiment configuration: edit here, no command-line arguments.
IR_FILE = Path(__file__).with_name('response_1796387236965.json')
OUTPUT_FILE = Path(__file__).with_name('selected_context.json')
TARGET_ENDPOINT = 'GET /books/v1/{book_title}'
TOP_K = 5  # Maximum additional operations from lexical similarity.
DEPENDENCY_HOPS = 1  # Maximum graph distance in each direction.
PATH_WEIGHT = 1 / 3
DESCRIPTION_WEIGHT = 1 / 3
SCHEMA_WEIGHT = 1 / 3


def tokens(text):
    text = re.sub(r'([a-z0-9])([A-Z])', r'\1 \2', str(text))
    return re.findall(r'[a-z0-9]+', text.lower())


def schema_fields(value):
    """Extract property names, including nested objects and array items."""
    if isinstance(value, dict):
        for key, child in value.items():
            if key == 'properties' and isinstance(child, dict):
                for name, schema in child.items():
                    yield name
                    yield from schema_fields(schema)
            elif isinstance(child, (dict, list)):
                yield from schema_fields(child)
    elif isinstance(value, list):
        for child in value:
            yield from schema_fields(child)


def features(op):
    segments = [s for s in op['path'].split('/') if s and not s.startswith('{')
                and s.lower() != 'api' and not re.fullmatch(r'v\d+', s.lower())]
    description = ' '.join(str(op.get(k) or '') for k in ('summary', 'description'))
    fields = list(schema_fields(op.get('request_body'))) + list(schema_fields(op.get('responses', [])))
    return [' '.join(tokens(' '.join(segments))), ' '.join(tokens(description)),
            ' '.join(tokens(' '.join(fields)))]


class APIContextSelector:
    def __init__(self, ir_data):
        self.ir = ir_data.get('data', ir_data)
        self.operations_by_id = {o['endpoint_id']: o for o in self.ir['endpoints']}
        if len(self.operations_by_id) != len(self.ir['endpoints']) or not self.operations_by_id:
            raise ValueError('Expected nonempty endpoints with unique endpoint_id')
        self.operation_ids = list(self.operations_by_id)
        self.operation_index = {key: i for i, key in enumerate(self.operation_ids)}
        weights = np.asarray([PATH_WEIGHT, DESCRIPTION_WEIGHT, SCHEMA_WEIGHT], dtype=float)
        if weights.shape != (3,) or not np.isfinite(weights).all() or (weights < 0).any() or weights.sum() <= 0:
            raise ValueError('Expected three nonnegative weights with positive sum')
        self.similarity_matrix = np.zeros((len(self.operation_ids), len(self.operation_ids)))
        for weight, docs in zip(weights / weights.sum(), zip(*(features(o) for o in self.operations_by_id.values()))):
            if any(docs):
                vectors = TfidfVectorizer(token_pattern=r'(?u)\b\w+\b').fit_transform(docs)
                self.similarity_matrix += weight * cosine_similarity(vectors)
        self.edges = self.ir['dependency_stats']['edges']
        self.producers_by_consumer = defaultdict(set)
        self.consumers_by_producer = defaultdict(set)
        for e in self.edges:
            p, c = e['producer'], e['consumer']
            if p in self.operations_by_id and c in self.operations_by_id:
                self.producers_by_consumer[c].add(p)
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
        # Use the first-level branch containing the target; root operations stay isolated.
        for branch in self.resource_root.get('children', []):
            members = ids(branch)
            if target in members:
                return (members & self.operations_by_id.keys()) - {target}
        return {o['endpoint_id'] for o in self.resource_root.get('operations', [])} & self.operations_by_id.keys() - {target}

    def similarity_selection(self, target, top_k=TOP_K):
        row = self.similarity_matrix[self.operation_index[target]]
        ranked = sorted(((key, float(row[i])) for i, key in enumerate(self.operation_ids) if key != target), key=lambda x: (-x[1], x[0]))
        return [(key, score) for key, score in ranked if score > 0][:top_k]

    def select(self, target, top_k=TOP_K, hops=DEPENDENCY_HOPS):
        if target not in self.operations_by_id:
            raise KeyError(target)
        if top_k < 0 or hops < 0:
            raise ValueError('top_k and hops must be nonnegative')
        dependency_ids = self.dependency_selection(target, hops)
        resource_ids = self.resource_selection(target)
        similarity_results = self.similarity_selection(target, top_k)
        selected_ids = {target} | dependency_ids | resource_ids | {key for key, _ in similarity_results}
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
        debug = {'target': target, 'dependency': sorted(dependency_ids), 'resource': sorted(resource_ids), 'similarity': similarity_results, 'selected': sorted(selected_ids), 'original_count': len(self.operation_ids), 'selected_count': len(selected_ids)}
        return context, debug


def api_context_selector(selector, endpoint, top_k=TOP_K, hops=DEPENDENCY_HOPS):
    """Reuse an initialized selector across operations. Return (filtered IR, debug)."""
    target = endpoint['endpoint_id'] if isinstance(endpoint, dict) else endpoint
    return selector.select(target, top_k=top_k, hops=hops)


if __name__ == '__main__':
    ir_data = json.loads(IR_FILE.read_text(encoding='utf-8-sig'))
    selector = APIContextSelector(ir_data)
    context, debug = api_context_selector(selector, TARGET_ENDPOINT)
    OUTPUT_FILE.write_text(json.dumps(context, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(debug, ensure_ascii=False, indent=2))
