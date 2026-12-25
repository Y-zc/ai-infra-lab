"""Run a local Ray Data pipeline. All inputs are synthetic."""
import os
import tempfile
from pathlib import Path

os.environ.setdefault("RAY_USAGE_STATS_ENABLED", "0")
import pandas as pd
import pyarrow.dataset as pa_ds
import ray
import pyarrow.parquet as pq


def clean(frame):
    result = frame.copy()
    result["text"] = result["text"].fillna("").str.strip()
    valid = result.loc[result["text"] != ""]
    return valid.sort_values("revision").drop_duplicates("doc_id", keep="last")


def latest(group):
    # Each (doc_id, revision) is unique in this experiment.
    return group.sort_values("revision").tail(1)


def run(root):
    total = 0
    for rev, size in [(1, 1000), (2, 200)]:
        frame = pd.DataFrame({
            "doc_id": range(size),
            "revision": rev,
            "text": ["   " if i % 10 == 0 else f"  doc-{i}-v{rev}  "
                     for i in range(size)],
        })
        total += len(frame)
        frame.to_parquet(root / f"v{rev}.parquet", index=False)

    # Separate readers ensure revisions meet only at the global group step.
    parts = []
    for rev in (1, 2):
        source = ray.data.from_arrow(
            pq.read_table(root / f"v{rev}.parquet"), override_num_blocks=4
        )
        parts.append(source.map_batches(clean, batch_format="pandas",
                                        batch_size=64))
    valid = parts[0].union(parts[1]).materialize()
    count = valid.count()
    assert total == 1200 and count == 1080
    print(f"input={total} after_local={count}")

    output = root / "result"
    valid.groupby("doc_id", num_partitions=4).map_groups(
        latest, batch_format="pandas"
    ).write_parquet(str(output))

    final = pa_ds.dataset(str(output), format="parquet").to_table().to_pandas()
    expected = {i: (2 if i < 200 else 1) for i in range(1000) if i % 10}
    assert len(final) == len(expected) and final.doc_id.is_unique
    assert dict(zip(final.doc_id, final.revision)) == expected
    assert all(r.text == f"doc-{r.doc_id}-v{r.revision}"
               for r in final.itertuples())
    counts = final.revision.value_counts()
    print(f"output={len(final)} v1={counts[1]} v2={counts[2]}")
    print("id=17", final.loc[final.doc_id == 17, "text"].item())


if __name__ == "__main__":
    ray.init(address="local", num_cpus=2, include_dashboard=False)
    try:
        with tempfile.TemporaryDirectory() as directory:
            run(Path(directory))
    finally:
        ray.shutdown()
