import json
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "experiments"))
import check_missing_cords as check
import missing_cords as study


class MissingCords(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE cord(cord_id INTEGER PRIMARY KEY, khipu_id);
            INSERT INTO cord VALUES (10,1),(14,1),(17,1);
            CREATE TABLE ascher_cord_color(cord_id, khipu_id, full_color, created_by, pcord_flag);
            INSERT INTO ascher_cord_color VALUES
                (9,1,'B','a',0), (11,1,'B','a',0), (11,1,'W','a',0),
                (12,1,'','a',0), (15,2,'W','b',0), (13,1,'R','a',1), (14,2,'K','b',0);
        """)

    def test_no_knot_or_metadata_tables_needed_to_freeze(self):
        self.assertEqual(study.candidates(self.db), {9: None, 11: (11, 13), 12: (11, 13), 15: (15, 16)})

    def test_require_both_frozen_bytes_and_source_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "forecast"
            digest = Path(directory) / "digest"
            original = study.serialize(study.candidates(self.db))
            digest.write_text(sha256(original).hexdigest())
            with patch.multiple(study, FORECAST=path, DIGEST=digest):
                path.write_bytes(original + b"extra")
                with self.assertRaises(ValueError):
                    study.checked_forecast(self.db)
                path.write_bytes(original)
                self.db.execute("DELETE FROM ascher_cord_color WHERE cord_id=11")
                with self.assertRaises(ValueError):
                    study.checked_forecast(self.db)

    def test_overlap_and_rotations_with_duplicates_and_abstention(self):
        self.db.executescript("""
            CREATE TABLE khipu_main(khipu_id, archive_num);
            INSERT INTO khipu_main VALUES (1,0),(2,100);
            CREATE TABLE primary_cord(pcord_id, khipu_id);
            INSERT INTO primary_cord VALUES (9,1),(9,1);
            CREATE TABLE knot(cord_id, knot_value_type, cluster_id);
            INSERT INTO knot VALUES (9,1,7),(11,0,8),(11,2,8),(13,3,9),(15,NULL,10);
            CREATE TABLE knot_cluster(cluster_id, cord_id, num_knots);
            INSERT INTO knot_cluster VALUES (8,11,2),(9,13,4);
        """)
        result = study.analyze(self.db, study.candidates(self.db))
        counts, expected, weights = check.recount(self.db)
        self.assertEqual(counts, {key: result["counts"][key] for key in counts})
        self.assertEqual((counts["shared_ids"], counts["shared_color_rows"],
                          counts["shared_knot_rows"]), (3, 4, 4))
        self.assertEqual((counts["hits"], counts["issued"]), (2, 3))
        # Three rotations give 1, 1, 2 hits. The other gap gives 1 or 0.
        self.assertEqual(weights, {"1": 2, "2": 3, "3": 1})
        self.assertEqual(expected, "11/6")
        primary = result["primary"]
        self.assertEqual((primary["weights"], primary["expected_hits"]), (weights, expected))
        self.assertEqual((primary["gain"], primary["upper_tail"]), ("1/18", "2/3"))
        self.assertEqual(primary["null_95_hits"], [1, 3])
        self.assertEqual(result["counts"]["other_object_color_rows"], 1)
        self.assertEqual(result["counts"]["unknown_missing_knot_rows"], 1)
        self.assertEqual(result["counts"]["zero_missing_knot_rows"], 1)
        self.assertEqual(result["post_score"]["primary_same_object"], 1)
        self.assertEqual(result["post_score"]["cluster_count_mismatches"],
                         [dict(cluster=9, declared=4, observed=1)])
        self.assertEqual(result["omissions"]["archive"][0]["issued"], 1)

    def test_fixed_masks_cannot_show_specificity(self):
        fixed = study.compare({1: (1, 2), 2: (1, 2)}, {2})
        self.assertEqual(fixed["hits"], 1)
        self.assertFalse(fixed["identifiable"])
        self.assertFalse(fixed["passes"])
        self.assertIsNone(study.compare({}, {2})["gain"])

    def test_can_detect_exact_alignment(self):
        result = study.compare({3: (1, 20)}, {3})
        self.assertEqual((result["upper_tail"], result["gain"]), ("1/20", "19/20"))
        self.assertTrue(result["passes"])


@unittest.skipUnless((study.RAW / "khipu.db").exists(), "Fetch S01 for E03 checks")
class Snapshot(unittest.TestCase):
    def test_report_and_digest(self):
        study.require("S01")
        report = json.loads((ROOT / "reports/missing_cords.json").read_text())
        with closing(sqlite3.connect((study.RAW / "khipu.db").as_uri() + "?mode=ro", uri=True)) as db:
            # SQLite can also report an empty column for table-level access.
            def only_keys(action, table, column, database, trigger):
                if action == sqlite3.SQLITE_READ and (table.lower(), column.lower()) not in {
                    ("cord", "cord_id"), ("cord", ""),
                    ("ascher_cord_color", "cord_id"), ("ascher_cord_color", "pcord_flag"),
                }:
                    return sqlite3.SQLITE_DENY
                return sqlite3.SQLITE_OK

            db.set_authorizer(only_keys)
            with self.assertRaises(sqlite3.DatabaseError):
                db.execute("SELECT cord_id FROM knot")
            forecast = study.candidates(db)
            digest = sha256(study.serialize(forecast)).hexdigest()
            self.assertEqual(digest, study.DIGEST.read_text().strip())
            db.set_authorizer(None)
            self.assertEqual(report, dict(study.analyze(db, forecast), forecast_sha256=digest))
            counts, expected, weights = check.recount(db)
            self.assertEqual(counts, {key: report["counts"][key] for key in counts})
            self.assertEqual(expected, report["primary"]["expected_hits"])
            self.assertEqual(weights, report["primary"]["weights"])
