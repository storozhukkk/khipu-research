"""Offline checks for the repository file policy."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.ci import check_files


class FileChecks(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def check(self, name, text):
        (self.root / name).write_text(text, encoding="utf8", newline="")
        check_files.check_file(self.root, name, "100644")

    def test_ignored_material_is_rejected_even_when_tracked(self):
        for name in ("private/notes", "Data/Raw/input", "data/derived/index",
                     ".env", "nested/.env.local", ".ssh/id_ed25519", "copy.DB",
                     "input.SQLite3", "archive.tar.gz", "raw.zip", "key.pem"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                check_files.check_file(self.root, name, "100644")

    def test_symlink_mode_and_size_limit(self):
        with self.assertRaisesRegex(ValueError, "regular"):
            check_files.check_file(self.root, "link", "120000")
        with patch.object(check_files, "MAX_BYTES", 4):
            self.check("note.md", "1234")
            with self.assertRaisesRegex(ValueError, "exceeds"):
                self.check("note.md", "12345")

    def test_renamed_source_files(self):
        for prefix in ("SQLite format 3\0", "PK\x03\x04"):
            with self.subTest(prefix=prefix), self.assertRaisesRegex(ValueError, "content"):
                self.check("note.txt", prefix)

    def test_csv_including_quoted_newlines(self):
        self.check("data.csv", '\ufeffid,value\n1,"a,b\nc"\n2,\n')
        for text in ("", "a,\n", "a, a\n", "a,b\n1\n", "a,b\n1,2,3\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.check("data.csv", text)

    def test_json_including_nested_duplicates(self):
        self.check("data.json", '[{"n":0},{"n":null}]')
        for text in ('[{"n":1,"n":2}]', '[NaN]', '[Infinity]', '[-Infinity]', '{"n":}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.check("data.json", text)
