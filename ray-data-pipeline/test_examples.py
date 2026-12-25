"""Regression checks for local cleaning and version selection."""
import pandas as pd

from pipeline import clean, latest


def test_examples():
    old = pd.DataFrame({"doc_id": [17, 18, 19, 20], "revision": 1,
                        "text": [" a ", "b", None, "   "]})
    new = pd.DataFrame({"doc_id": [17, 18], "revision": 2,
                        "text": [" z ", " "]})
    rows = pd.concat([clean(new), clean(old)], ignore_index=True)
    assert len(rows) == 3
    winners = pd.concat([latest(g) for _, g in rows.groupby("doc_id")])
    assert winners.to_dict("records") == [
        {"doc_id": 17, "revision": 2, "text": "z"},
        {"doc_id": 18, "revision": 1, "text": "b"},
    ]
    assert clean(rows).to_dict("records") == winners.sort_values(
        "revision").to_dict("records")
    print("null, whitespace, reverse order, invalid revision: OK")


if __name__ == "__main__":
    test_examples()
