"""Small adversarial cases for E10. No source download required."""
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import sqlite3
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from cord_neighbors import encode, performance, predict, score


def fixture():
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE cord(cord_id, khipu_id);
        INSERT INTO cord VALUES (10,1), (20,1), (30,2);
        CREATE TABLE khipu_main(khipu_id,okr_num,archive_num);
        INSERT INTO khipu_main VALUES (1,'A',NULL), (2,'B',2);
        CREATE TABLE ascher_cord_color(cord_id,khipu_id,pcord_flag);
        INSERT INTO ascher_cord_color VALUES
            (1,2,0), (10,1,0), (11,2,0), (11,2,0), (12,2,1), (25,1,0), (31,2,0);
        CREATE TABLE knot(cord_id);
        INSERT INTO knot VALUES (10), (14), (14), (26);
    """)
    return db


class NeighborTests(unittest.TestCase):
    def test_only_missing_keys_and_no_access_to_targets(self):
        with closing(fixture()) as db:
            def mask(op, table, field, *args):
                if (op, table, field) == (sqlite3.SQLITE_READ, "ascher_cord_color", "khipu_id"):
                    return sqlite3.SQLITE_DENY
                return sqlite3.SQLITE_OK
            db.set_authorizer(mask)
            self.assertEqual(list(predict(db)), [
                ("color", 1, None, 10, 1, None),
                ("color", 11, 10, 20, 1, 1),
                ("color", 25, 20, 30, 1, None),
                ("color", 31, 30, None, 2, None),
                ("knot", 14, 10, 20, 1, 1),
                ("knot", 26, 20, 30, 2, None),
            ])
            with self.assertRaises(sqlite3.DatabaseError):
                db.execute("SELECT khipu_id FROM ascher_cord_color")

    def test_neighbors_can_be_confidently_wrong(self):
        with closing(fixture()) as db:
            raw = encode(predict(db))
            data = score(db, raw, sha256(raw).hexdigest())
            self.assertEqual(data["colors"]["agreement"], dict(issued=1, errors=1, correct=0, abstained=3))
            self.assertEqual(data["colors"]["nearest"]["correct"], 2)
            self.assertFalse(data["colors"]["passed"])
            self.assertEqual(data["knots"]["leads"], {"A": 1})

    def test_repeated_conflicting_labels_do_not_create_a_hit(self):
        with closing(fixture()) as db:
            db.execute("INSERT INTO ascher_cord_color VALUES (11,1,0)")
            raw = encode(predict(db))
            data = score(db, raw, sha256(raw).hexdigest())
            self.assertEqual(data["unlabelled"], 1)
            self.assertEqual(data["colors"]["agreement"]["correct"], 0)

    def test_reject_changed_predictions_even_with_recomputed_hash(self):
        with closing(fixture()) as db:
            raw = encode(predict(db)) + b"1"
            with self.assertRaisesRegex(ValueError, "before opening"):
                score(db, raw, sha256(raw).hexdigest())

    def test_both_forecast_margins_required(self):
        at_limit = [(1, 1, 1)] * 9 + [(1, 2, 2)] + [(1, 1, None)] * 10
        self.assertTrue(performance(at_limit)["passed"])
        self.assertFalse(performance(at_limit + [(1, 2, 2)])["passed"])
        self.assertFalse(performance(at_limit + [(1, 1, None)])["passed"])
        self.assertFalse(performance([])["passed"])
