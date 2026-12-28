"""Run with Python 3.11 and Git 2.28+. No network or API keys."""
import os
import sqlite3
import subprocess
import sys
import tempfile
import venv
from pathlib import Path


def git_demo(root):
    def git(*args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Example", "-c", "user.email=demo@example.org",
             "-c", "commit.gpgsign=false", "-c", "core.hooksPath=unused-hooks", *args],
            cwd=root, env={k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}, text=True).rstrip()

    git("init", "-q", "-b", "main")
    file = root / "note.txt"
    file.write_text("v1")
    git("add", "note.txt")
    git("commit", "-qm", "base")
    file.write_text("v2")
    git("add", "note.txt")
    file.write_text("v3")
    for cmd, expected in [((), "MM"), (("restore", "--staged", "note.txt"), " M")]:
        if cmd:
            git(*cmd)
        status = git("status", "--short")
        print(status)
        assert status[:2] == expected and file.read_text() == "v3"
    git("add", "note.txt")
    git("commit", "-qm", "edit")
    git("reset", "--soft", "HEAD~1")
    assert git("status", "--short") == "M  note.txt"
    git("commit", "-qm", "replacement")
    git("revert", "--no-edit", "HEAD")
    assert file.read_text() == "v1" and git("rev-list", "--count", "HEAD") == "3"
    print("after revert", file.read_text())


def join_demo():
    db = sqlite3.connect(":memory:")
    db.executescript("""
    CREATE TABLE users(id INTEGER PRIMARY KEY);
    CREATE TABLE orders(id INTEGER PRIMARY KEY, uid INTEGER, state TEXT);
    INSERT INTO users VALUES (1),(2),(3);
    INSERT INTO orders VALUES (11,1,'paid'),(12,1,'paid'),(13,2,'pending');
    """)
    for clause, expected in [
        ("WHERE o.state='paid'", [(1, 2, 2)]),
        ("WHERE o.state='paid' OR o.id IS NULL", [(1, 2, 2), (3, 0, 1)]),
        ("AND o.state='paid'", [(1, 2, 2), (2, 0, 1), (3, 0, 1)])]:
        rows = db.execute("""SELECT u.id, COUNT(o.id), COUNT(*) FROM users u
            LEFT JOIN orders o ON o.uid=u.id """ + clause +
            " GROUP BY u.id ORDER BY u.id").fetchall()
        print(rows)
        assert rows == expected
    db.close()


def report(records):
    if any(value is None for value in records):
        return "missing"
    return "review" if sum(records) >= 1000 else "draft"


def imports(root):
    for name in ("a", "b"):
        env = root / name
        venv.create(env, with_pip=False)
        exe = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        def run(code):
            return subprocess.check_output([exe, "-I", "-c", code], text=True).strip()
        if name == "a":
            packages = Path(run("import sysconfig; print(sysconfig.get_path('purelib'))"))
            (packages / "example_marker.py").write_text("VALUE = 42")
        found = run("import importlib.util as u; print(u.find_spec('example_marker') is not None)")
        print(name, found)
        assert found == str(name == "a")


def retries():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE orders(k TEXT PRIMARY KEY, amount INTEGER NOT NULL)")
    def submit(key, amount):
        with db:
            db.execute("INSERT INTO orders VALUES (?,?) ON CONFLICT(k) DO NOTHING",
                       (key, amount))
            row = db.execute("SELECT rowid,amount FROM orders WHERE k=?", (key,)).fetchone()
            if row[1] != amount:
                raise ValueError("key reused with different amount")
            return row[0]

    try:
        submit("req1", 500)
        raise TimeoutError("simulated lost response after commit")
    except TimeoutError:
        assert submit("req1", 500) == 1
    try:
        submit("req1", 700)
    except ValueError as err:
        print(err)
    else:
        raise AssertionError("conflict expected")
    assert db.execute("SELECT count(*) FROM orders").fetchone()[0] == 1
    assert submit("req2", 500) == 2
    print(db.execute("SELECT * FROM orders ORDER BY k").fetchall())
    db.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        git_demo(Path(tmp))
        imports(Path(tmp))
    join_demo()
    states = [report(x) for x in ([600, 399], [600, 400], [600, None])]
    print(states)
    assert states == ["draft", "review", "missing"]
    retries()
