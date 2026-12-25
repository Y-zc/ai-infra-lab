import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pipeline as p


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        p.seed(self.root)
        self.db = p.connect(self.root)
        self.addCleanup(self.db.close)

    def test_reclaim(self):
        self.db.execute("DELETE FROM jobs WHERE id>1")
        old = p.claim(self.db, 0)
        self.assertIsNone(p.claim(self.db, 4))
        new = p.claim(self.db, 5)
        self.assertEqual(new, (1, 2))
        self.assertEqual(p.finish(self.db, old, "ok", "late"), 0)
        self.assertEqual(p.finish(self.db, new, "ok", "new"), 1)

    def test_expiry(self):
        self.db.execute("UPDATE jobs SET state='running', attempt=3, due=5")
        self.assertEqual(p.run_round(self.root, 5), {"dead": 12})

    def test_claim_once(self):
        def take(_):
            db = p.connect(self.root)
            try:
                return p.claim(db, 0)
            finally:
                db.close()

        with ThreadPoolExecutor(4) as pool:
            jobs = list(pool.map(take, range(20)))
        self.assertEqual(jobs.count(None), 8)
        self.assertEqual(sorted(filter(None, jobs)), [(i, 1) for i in range(1, 13)])
