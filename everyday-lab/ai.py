"""Deterministic examples only. No external model or service."""
from collections import deque


def lookup(args, allowed):
    if type(args) is not dict or set(args) != {"order_id"}:
        raise ValueError("unexpected fields")
    key = args["order_id"]
    if type(key) is not str or key not in allowed:
        raise PermissionError("outside scope")
    return {"A1": "shipped"}[key]


def recall(user, now, records):
    return [text for owner, expiry, text in records if owner == user and now < expiry]


def kv_bytes(tokens, kv_heads, batch=1, layers=32, dim=128, size=2):
    return 2 * layers * kv_heads * dim * size * tokens * batch


if __name__ == "__main__":
    for args in ({"order_id": "A1"}, {"order_id": "B2"}, {"order_id": "A1", "admin": True}):
        try:
            print(lookup(args, {"A1"}))
        except (PermissionError, ValueError) as exc:
            print(type(exc).__name__)
    window = deque(["Chinese", "task", "follow-up"], maxlen=2)
    assert list(window) == ["task", "follow-up"]
    records = [("a", 10, "Chinese"), ("b", 20, "English")]
    values = [recall("a", 9, records), recall("a", 10, records), recall("b", 10, records)]
    assert values == [["Chinese"], [], ["English"]]
    print(values)
    sizes = [kv_bytes(n, h, b) // 2**30 for n, h, b in
             [(8192, 8, 1), (32768, 8, 1), (32768, 8, 4), (32768, 32, 1)]]
    print(sizes)
    assert sizes == [1, 4, 16, 16]
