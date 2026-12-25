"""Synthetic PDFs only. SQLite and a logical clock model a durable job queue."""
import sqlite3
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError
from reportlab.pdfgen.canvas import Canvas

LIMIT = 3


def connect(root):
    return sqlite3.connect(root / "jobs.sqlite", isolation_level=None, timeout=10)


def seed(root):
    db = connect(root)
    db.executescript("""
        CREATE TABLE jobs (
            id INTEGER PRIMARY KEY, state TEXT DEFAULT 'ready',
            attempt INTEGER DEFAULT 0, due INTEGER DEFAULT 0,
            body TEXT, reason TEXT
        );
    """)
    for i in range(1, 13):
        path = root / f"{i}.pdf"
        if i == 11:
            path.write_bytes(b"%PDF-1.4\ntruncated")
        else:
            pdf = Canvas(str(path))
            if i != 10:
                pdf.drawString(72, 720, f"Document {i}")
            pdf.showPage()
            pdf.save()
        db.execute("INSERT INTO jobs(id) VALUES (?)", (i,))
    db.close()


def claim(db, now):
    return db.execute("""
        UPDATE jobs SET state='running', attempt=attempt+1, due=?+5
        WHERE id=(
            SELECT id FROM jobs WHERE state IN ('ready','retry','running')
            AND due<=? AND attempt<? ORDER BY id LIMIT 1
        ) RETURNING id, attempt
    """, (now, now, LIMIT)).fetchone()


def finish(db, job, state, body=None, reason=None, due=0):
    # Commit the output and state together. The attempt fences stale workers.
    return db.execute("""
        UPDATE jobs SET state=?, body=?, reason=?, due=?
        WHERE id=? AND state='running' AND attempt=?
    """, (state, body, reason, due, *job)).rowcount


def worker(root, now):
    db = connect(root)
    try:
        while job := claim(db, now):
            i, attempt = job
            if i == 9 and attempt == 1:
                # Simulate a lost worker: leave the lease outstanding.
                continue
            try:
                if (i == 8 and attempt == 1) or i == 12:
                    raise TimeoutError("injected")
                reader = PdfReader(root / f"{i}.pdf", strict=True)
                text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
            except TimeoutError:
                finish(db, job, "dead" if attempt == LIMIT else "retry",
                       reason="timeout", due=now + 2 ** (attempt - 1))
            except PdfReadError:
                finish(db, job, "quarantine", reason="invalid PDF")
            else:
                if text:
                    finish(db, job, "ok", body=text)
                else:
                    finish(db, job, "review", reason="no text")
    finally:
        db.close()


def run_round(root, now):
    db = connect(root)
    db.execute("""UPDATE jobs SET state='dead', reason='lease expired'
                  WHERE state='running' AND attempt>=? AND due<=?""", (LIMIT, now))
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(worker, root, now) for _ in range(2)]
        for future in futures:
            future.result()
    counts = dict(db.execute("SELECT state,count(*) FROM jobs GROUP BY state ORDER BY state"))
    print(now, counts)
    db.close()
    return counts


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        seed(root)
        for tick in (0, 1, 3, 5, 10):
            run_round(root, tick)
        db = connect(root)
        assert finish(db, (9, 1), "ok", body="stale") == 0
        rows = db.execute("SELECT id, state, attempt, body FROM jobs ORDER BY id").fetchall()
        expected = [(i, "ok", 1 if i < 8 else 2, f"Document {i}") for i in range(1, 10)]
        expected += [(10, "review", 1, None), (11, "quarantine", 1, None),
                     (12, "dead", 3, None)]
        assert rows == expected, rows
        print("jobs", len(rows), "attempts", sum(r[2] for r in rows))
        db.close()


if __name__ == "__main__":
    main()
