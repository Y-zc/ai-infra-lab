"""Two append batches, three readers, one reproducible correctness check."""
from pathlib import Path
from tempfile import TemporaryDirectory

import lance
import pyarrow as pa
import pyarrow.parquet as pq
from pyiceberg.catalog import load_catalog


def batch(start):
    keys = list(range(start, start + 1000))
    return pa.table({"id": keys, "text": [f"doc-{key}" for key in keys]})


def check(name, first, current):
    def counts(data):
        ids = data["id"].to_pylist()
        assert sorted(zip(ids, data["text"].to_pylist())) == sorted(
            (i, f"doc-{i}") for i in ids
        )
        return len(ids), len(set(ids)), ids.count(900)

    assert sorted(first["id"].to_pylist()) == list(range(1000))
    assert sorted(current["id"].to_pylist()) == sorted(
        list(range(1000)) + list(range(800, 1800))
    )
    print(name, counts(first), counts(current))


def run(root):
    one, two = batch(0), batch(800)
    paths = [root / "a.parquet", root / "b.parquet"]
    pq.write_table(one, paths[0])
    manifest = paths[:1]
    pq.write_table(two, paths[1])
    check("Parquet", pq.read_table(manifest), pq.read_table(paths))

    path = str(root / "docs.lance")
    version = lance.write_dataset(one, path).version
    lance.write_dataset(two, path, mode="append")
    check("Lance", lance.dataset(path, version=version).to_table(),
          lance.dataset(path).to_table())

    catalog = load_catalog("lab", type="in-memory", warehouse=root.as_uri(), **{"py-io-impl": "pyiceberg.io.fsspec.FsspecFileIO"})
    catalog.create_namespace("lab")
    table = catalog.create_table("lab.docs", schema=one.schema)
    table.append(one)
    snapshot = table.current_snapshot().snapshot_id
    table.append(two)
    check("Iceberg", table.scan(snapshot_id=snapshot).to_arrow(),
          table.scan().to_arrow())
    print("Iceberg data files:", [str(task.file.file_format)
                                  for task in table.scan().plan_files()])


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        run(Path(directory).resolve())
