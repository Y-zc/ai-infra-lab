-- Only in a fresh scratch database.
CREATE TABLE people (id INT PRIMARY KEY);
CREATE TABLE purchases (id INT PRIMARY KEY, uid INT NULL, KEY by_uid(uid));
INSERT INTO people WITH RECURSIVE seq(n) AS (
  SELECT 1 UNION ALL SELECT n+1 FROM seq WHERE n<1000
) SELECT n FROM seq;
INSERT INTO purchases
SELECT (p.id-1)*10+q.id, p.id FROM people p CROSS JOIN people q
WHERE p.id <= 500 AND q.id <= 10;
INSERT INTO purchases VALUES (5001, NULL);
ANALYZE TABLE people, purchases;
EXPLAIN ANALYZE SELECT COUNT(*) FROM people p
WHERE EXISTS (SELECT 1 FROM purchases o WHERE o.uid=p.id);
EXPLAIN ANALYZE SELECT COUNT(*) FROM people p
WHERE p.id IN (SELECT uid FROM purchases);
SELECT COUNT(*) FROM people p WHERE p.id NOT IN (SELECT uid FROM purchases);
SELECT COUNT(*) FROM people p WHERE NOT EXISTS (SELECT 1 FROM purchases o WHERE o.uid=p.id);
SELECT COUNT(*) FROM people p WHERE p.id NOT IN (SELECT uid FROM purchases WHERE uid IS NOT NULL);
