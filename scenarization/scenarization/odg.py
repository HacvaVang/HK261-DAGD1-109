"""Fallback: dựng ODG heuristic (nếu Dependency Analysis chưa cung cấp).
Consumer.path_param == tên resource_identifier của producer (op crud=C, ưu tiên) -> edge."""
from .models import Operation, ODG, Edge

def _n(s: str) -> str: return s.lower().replace("_", "")

def build_odg(ops: list[Operation]) -> ODG:
    edges = []
    for c in ops:
        own = {_n(i.name) for i in c.resource_identifiers}
        for p in c.path_params:
            if _n(p) in own and c.resource_type:        # id của chính resource -> do create op lo
                continue
            for kind in ("C", "RM"):
                prods = [o for o in ops if o.operation_id != c.operation_id and o.crud == kind
                         and any(_n(i.name) == _n(p) for i in o.resource_identifiers)]
                if prods:
                    pid = next(i.name for i in prods[0].resource_identifiers if _n(i.name) == _n(p))
                    edges.append(Edge(consumer=c.operation_id, producer=prods[0].operation_id, field=p, producer_field=pid))
                    break
    return ODG(edges=edges)
