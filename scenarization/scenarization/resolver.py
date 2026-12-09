from .models import Operation, ODG

class Unresolved(Exception): pass

class Index:
    def __init__(self, ops: list[Operation], odg: ODG):
        self.ops = {o.operation_id: o for o in ops}
        self.odg = odg

    def producers(self, op_id: str):
        return [e for e in self.odg.edges if e.consumer == op_id]

    def chain(self, op_id: str, _seen=None) -> list[str]:
        """Các op producer cần chạy trước op_id (topological, bỏ qua chu trình)."""
        seen = _seen if _seen is not None else {op_id}
        out: list[str] = []
        for e in self.producers(op_id):
            if e.producer in seen: continue
            seen.add(e.producer)
            out += self.chain(e.producer, seen) + [e.producer]
        return out

    def find(self, rtype: str | None, crud: str, exclude: str | None = None) -> Operation | None:
        c = [o for o in self.ops.values() if o.resource_type == rtype and o.crud == crud and o.operation_id != exclude]
        return min(c, key=lambda o: len(self.chain(o.operation_id)), default=None) if rtype else None

    def reads(self, rtype: str | None) -> list[Operation]:
        return [o for o in self.ops.values() if o.resource_type == rtype and o.crud == "R"] if rtype else []

    def auth_op(self) -> Operation | None:
        return next((o for o in self.ops.values() if (o.action or "").upper() in ("AUTHENTICATE", "LOGIN")), None)
