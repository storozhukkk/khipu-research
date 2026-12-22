"""Exercise publication metadata adapters offline, including truncated feeds."""
from datetime import date
import json
import unittest
from unittest.mock import patch
from urllib.parse import unquote_plus

from scripts.ci import literature_sources as sources

START, END = date(2026, 12, 1), date(2026, 12, 22)


def fetch(name, response):
    body = response if isinstance(response, bytes) else json.dumps(response).encode()
    with patch.object(sources, "_fetch", return_value=body):
        return sources.SOURCES[name](START, END)


def atom(entries, total):
    return f"""<feed xmlns="http://www.w3.org/2005/Atom"
        xmlns:os="http://a9.com/-/spec/opensearch/1.1/">
        <os:totalResults>{total}</os:totalResults>{entries}</feed>""".encode()


class LiteratureSources(unittest.TestCase):
    def test_requests_bound_the_query_and_exclude_github_credentials(self):
        responses = {
            "Crossref": b'{"status":"ok","message":{"total-results":0,"items":[]}}',
            "arXiv": atom("", 0),
            "OpenAlex": b'{"meta":{"count":0},"results":[]}',
        }
        self.assertEqual(list(sources.SOURCES), list(responses))
        with (patch.object(sources.os, "environ", {"GH_TOKEN": "private", "GITHUB_TOKEN": "token"}),
              patch.object(sources.subprocess, "run") as run):
            for name, loader in sources.SOURCES.items():
                run.return_value.stdout = responses[name]
                self.assertEqual(loader(START, END), [])
                args, options = run.call_args
                self.assertFalse({"GH_TOKEN", "GITHUB_TOKEN"} & options["env"].keys())
                url = unquote_plus(args[0][-1])
                for term in ("khipu", "khipus", "quipu", "quipus"):
                    self.assertIn(term, url)
                self.assertIn("=100", url)
                if name != "arXiv":
                    self.assertIn(str(START), url)
                    self.assertIn(str(END), url)

    def test_crossref_earliest_exact_publication_date_and_clean_names(self):
        item = {"title": ["<i>Quipus</i> &amp; accounting"], "DOI": "10.1234/Q.22",
                "author": [{"given": "A.", "family": "Smith"}, {"name": "Research team"}],
                "type": "journal-article", "published": {"date-parts": [[2026, 12, 1]]}}
        rows = [item, dict(item, type="dataset"), dict(item, DOI="https://example.org/not-a-doi"),
                dict(item, published={"date-parts": [[2026, 12]]}),
                item | {"published-online": {"date-parts": [[2026, 11, 30]]}}]
        response = {"status": "ok", "message": {"items": rows, "total-results": len(rows)}}
        self.assertEqual(fetch("Crossref", response), [sources.Work(
            "Quipus & accounting", "A. Smith, Research team", START, "Crossref", "journal article", "10.1234/q.22")])

    def test_openalex_repository_types_and_canonical_fallback_identifiers(self):
        item = {"title": "Khipu archive", "type": "article", "publication_date": str(END),
                "id": "https://openalex.org/W1234", "doi": "https://doi.org/10.5281/ZENODO.789",
                "authorships": [{"author": {"display_name": n}} for n in "ABCDEF"]}
        arxiv = dict(item, doi=None, primary_location={"landing_page_url": "https://arxiv.org/abs/2612.31802v2"})
        other = dict(item, doi=None, primary_location={"landing_page_url": "https://example.org/paper"})
        rows = [item, arxiv, other, dict(other, id="https://example.org/W1234"),
                dict(item, type="software"), dict(item, publication_date="2026-12-23")]
        results = fetch("OpenAlex", {"meta": {"count": len(rows)}, "results": rows})
        self.assertEqual([(r.kind, r.identifier) for r in results], [
            ("repository record", "10.5281/zenodo.789"), ("preprint", "10.48550/arxiv.2612.31802"),
            ("article", "https://openalex.org/W1234")])
        self.assertEqual(results[0].authors, "A, B, C, D, E, et al.")

    def test_arxiv_first_submission_and_revisions(self):
        entry = """<entry><id>http://arxiv.org/abs/2612.08613v2</id>
          <title>Andean
          khipus</title><author><name>Someone</name></author>
          <published>2026-12-01T01:00:00Z</published><updated>2026-12-21T02:00:00Z</updated></entry>"""
        older = entry.replace("2026-12-01", "2026-11-20")
        self.assertEqual(fetch("arXiv", atom(entry + older, 102)), [
            sources.Work("Andean khipus", "Someone", START, "arXiv", "preprint", "10.48550/arxiv.2612.08613")])
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            fetch("arXiv", atom(entry, 101))
        with self.assertRaisesRegex(ValueError, "error feed"):
            fetch("arXiv", atom("<entry><id>https://arxiv.org/api/errors</id></entry>", 1))

    def test_truncation_is_visible(self):
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            fetch("OpenAlex", {"meta": {"count": 101}, "results": []})
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            fetch("Crossref", {"status": "ok", "message": {"total-results": 101, "items": []}})
