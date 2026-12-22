import unittest

from scripts.ci.summary import render


class ResearchSummary(unittest.TestCase):
    def setUp(self):
        self.spec = {
            "id": "E02", "title": "Color transfer", "outcome": "negative",
            "baseline": "Group position", "limitation": "Four families",
            "reports": ["reports/color_transfer.json"],
            "metrics": {"Dictionary hits": "pooled.dictionary"},
        }

    def report(self, value):
        return {self.spec["reports"][0]: {"pooled": {"dictionary": value}}}

    def test_negative_result_and_nested_indices(self):
        color = self.report(68)
        spec = dict(self.spec, id="E01", title="Puruchuco", outcome="reproduction",
                    reports=["reports/puruchuco.json"], metrics={"Hits": "okr.067.all.0"})
        data = {"reports/puruchuco.json": {"okr": {"067": {"all": [16, 20]}}}}
        text = render([(spec, data, data), (self.spec, color, color)], inputs=9, tests=19)
        self.assertIn("| Hits | 16 | 16 |", text)
        self.assertIn("| Dictionary hits | 68 | 68 |", text)
        self.assertIn("negative", text)
        self.assertIn("no independent observations", text)

    def test_mismatch_or_missing_metric_fails(self):
        for submitted, reproduced in [(68, 67), (0, False), (None, None), ([], []),
                                       (float("inf"), float("inf"))]:
            with self.subTest(value=submitted), self.assertRaises(ValueError):
                render([(self.spec, self.report(submitted), self.report(reproduced))],
                       inputs=9, tests=19)
        for missing in [{}, {"reports/color_transfer.json": {"pooled": {}}}]:
            with self.assertRaises(ValueError):
                render([(self.spec, self.report(68), missing)], inputs=9, tests=19)

    def test_untrusted_markdown_cannot_add_rows_or_links(self):
        self.spec["title"] = "<b>title</b>\n## Fake"
        self.spec["metrics"] = {"Hits |\n![x](https://example.org)": "pooled.dictionary"}
        data = self.report(0)
        text = render([(self.spec, data, data)], inputs=9, tests=19)
        for token in ("<b>", "\n## Fake", "![x]", "Hits |"):
            self.assertNotIn(token, text)
        self.assertIn("| 0 | 0 |", text)
