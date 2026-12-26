"""Four deterministic counterexamples. Python 3.11, standard library only."""
import sqlite3


def windows():
    # Positions are character offsets in extracted text, not PDF bytes or tokens.
    text = "".join(f"{i:04}" for i in range(250))
    spans = [(p, p + 20) for p in range(981)]
    for overlap in (0, 10, 19, 20, 50):
        chunks = []
        for start in range(0, len(text), 100 - overlap):
            end = min(start + 100, len(text))
            chunks.append((start, end))
            if end == len(text):
                break
        covered = sum(any(a <= i and j <= b for a, b in chunks) for i, j in spans)
        print(overlap, len(chunks), sum(b-a for a, b in chunks), covered, len(spans)-covered)
        assert len(spans)-covered == (len(chunks)-1) * max(19-overlap, 0)


def metrics():
    gold = [set("abc"), set("d"), set("e"), set("fg")]
    for model, ranked in {"A": ["axy", "xdy", "xye", "xyz"],
                          "B": ["abc", "xyz", "xyz", "fgx"]}.items():
        scores = []
        for relevant, top in zip(gold, ranked, strict=True):
            hits = relevant.intersection(top)
            rr = next((1/r for r, doc in enumerate(top, 1) if doc in relevant), 0)
            scores.append((bool(hits), len(hits)/len(relevant), rr, hits == relevant))
        result = [round(sum(c)/len(c), 4) for c in zip(*scores)]
        print(model, result)
        assert result == {"A": [0.75, 0.5833, 0.4583, 0.5],
                          "B": [0.5, 0.5, 0.5, 0.5]}[model]


def permissions():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE docs(id TEXT, tenant TEXT, score REAL)")
    db.executemany("INSERT INTO docs VALUES(?,?,?)",
                   [(f"D{i}", owner, 1-i/100) for i, owner in enumerate("BBBAABA", 1)])
    for n in (2, 4, 6):
        pool = db.execute("SELECT id,tenant FROM docs ORDER BY score DESC,id LIMIT ?", (n,))
        result = [key for key, tenant in pool if tenant == "A"][:2]
        print(n, result)
        assert result == {2: [], 4: ["D4"], 6: ["D4", "D5"]}[n]
    query = "SELECT id FROM docs WHERE tenant=? ORDER BY score DESC,id LIMIT ?"
    for tenant, expected in [("A", ["D4", "D5"]), ("B", ["D1", "D2"]), ("C", [])]:
        ids = [r[0] for r in db.execute(query, (tenant, 2))]
        print(tenant, ids)
        assert ids == expected
    db.close()


def versions():
    db = sqlite3.connect(":memory:", isolation_level=None)
    db.executescript("""
        CREATE TABLE head(doc TEXT PRIMARY KEY, rev INTEGER);
        CREATE TABLE parts(doc TEXT, rev INTEGER, pos INTEGER, body TEXT,
                           PRIMARY KEY(doc,rev,pos));
        INSERT INTO head VALUES('manual',1);
        INSERT INTO parts VALUES ('manual',1,0,'A'),('manual',1,1,'B'),('manual',1,2,'C');
    """)

    def read():
        return "".join(r[0] for r in db.execute(
            "SELECT body FROM parts JOIN head USING(doc,rev) WHERE doc=? ORDER BY pos",
            ("manual",)))

    def publish(old, new, expected):
        db.execute("BEGIN IMMEDIATE")
        try:
            actual = list(db.execute("SELECT pos,body FROM parts WHERE doc=? AND rev=? ORDER BY pos",
                                     ("manual", new)))
            if new <= old or not expected or actual != list(enumerate(expected)):
                db.rollback()
                return 0
            changed = db.execute("UPDATE head SET rev=? WHERE doc=? AND rev=?",
                                 (new, "manual", old)).rowcount
            db.commit()
            return changed
        except Exception:
            db.rollback()
            raise

    def stage(rev, pos, body):
        db.execute("INSERT INTO parts VALUES('manual',?,?,?)", (rev, pos, body))

    print("naive", "XY" + "ABC"[2:])
    stage(2, 0, "X")
    for step in ("incomplete", "complete", "late"):
        if step == "complete":
            stage(2, 1, "Y")
        if step == "late":
            stage(3, 0, "Z")
        changed = publish(1, 3, "Z") if step == "late" else publish(1, 2, "XY")
        value = read()
        print(step, changed, value)
        assert (changed, value) == {"incomplete": (0, "ABC"), "complete": (1, "XY"),
                                    "late": (0, "XY")}[step]
    db.close()


if __name__ == "__main__":
    for experiment in (windows, metrics, permissions, versions):
        print(experiment.__name__)
        experiment()
