"""Check publication identity using only catalogue metadata and local issue fixtures."""
from pathlib import Path
import unittest

from scripts.ci.literature_keys import keys, known

ROOT = Path(__file__).resolve().parents[1]


class LiteratureKeys(unittest.TestCase):
    def test_doi_aliases_and_delimiters(self):
        for doi, aliases in {
            "10.48550/arxiv.2612.08613": ["https://arxiv.org/abs/2612.08613v2",
                                        "https://arxiv.org/pdf/2612.08613v1.pdf",
                                        "doi:10.48550/arXiv.2612.08613v3", "arXiv:2612.08613"],
            "10.5281/zenodo.18395875": ["https://zenodo.org/records/18395875",
                                       "https://doi.org/10.5281/ZENODO.18395875"],
            "10.1234/abc(42)": ["[source](https://doi.org/10.1234/ABC(42)).",
                                "https://dx.doi.org/10.1234%2Fabc%2842%29?source=x#page=2"],
        }.items():
            for value in aliases:
                with self.subTest(value=value):
                    self.assertEqual(keys("", value), {"doi:" + doi})

    def test_titles_without_shared_id(self):
        first = keys("El quipu — interpretación &amp; memoria", "10.1234/one")
        second = keys(" EL   QUIPU: INTERPRETACION, memoria.", "10.1234/two")
        self.assertEqual(first & second, {"title:el quipu interpretacion memoria"})
        self.assertFalse(first & keys("El quipu: Interpretación y memoria", ""))
        self.assertEqual(keys(" … ", ""), set())

    def test_repository_catalogue_and_published_sources(self):
        seen = known(ROOT, [])
        self.assertIn("title:how can data science contribute to understanding the khipu code", seen)
        self.assertIn("doi:10.1017/laq.2026.10171", seen)
        self.assertIn("doi:10.48550/arxiv.2607.00185", seen)
        self.assertIn("doi:10.5281/zenodo.18395875", seen)
        self.assertIn("doi:10.5281/zenodo.24610674", seen)
        self.assertIn("doi:10.26188/25661322.v6", seen)

    def test_open_closed_and_retitled_issues_without_unrelated_citations(self):
        issues = [
            {"title": "[Literature] A new analysis", "state": "closed", "body": None},
            {"title": "Retitled by reviewer", "state": "open",
             "body": "<!-- khipu-literature:10.1234/ABC -->\nCompare with https://doi.org/10.1234/other"},
            {"title": "[Literature] A different paper", "body": "See https://doi.org/10.1234/def"},
            {"title": "Archived review", "body": "<!-- khipu-literature:https://openalex.org/W123 -->"},
            {"title": "General discussion", "body": "See https://doi.org/10.1234/cited"},
            {"title": "[Literature] Pull request", "body": "10.1234/pr", "pull_request": {}},
        ]
        self.assertEqual(known(ROOT, issues) - known(ROOT, []), {
            "title:a new analysis", "title:retitled by reviewer", "title:a different paper",
            "title:general discussion", "doi:10.1234/abc", "doi:10.1234/def",
            "title:archived review", "openalex:w123",
        })
