#!/usr/bin/env python3
"""Regression test for the existing rank page generator."""
import unittest
from pathlib import Path
from html.parser import HTMLParser
from montar_site import ROOT, format_rank_page

class RankParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.tabs = []
        self.panels = []
        self.sections = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a: self.ids.append(a["id"])
        if tag == "a" and a.get("id", "").startswith("tab-"): self.tabs.append(a["href"][1:])
        if "data-rank-panel" in a: self.panels.append(a["id"])
        if tag == "section" and a.get("class") == "panel": self.sections.append(a["id"])

class RankTests(unittest.TestCase):
    def test_all_rank_pages(self):
        files = sorted((ROOT / "patentes").glob("*/*.html"))
        self.assertGreater(len(files), 0)
        for path in files:
            with self.subTest(path=path):
                rel = path.relative_to(ROOT)
                source = path.read_text(encoding="utf-8")
                original = RankParser()
                original.feed(source)
                rendered = RankParser()
                rendered.feed(format_rank_page(source, rel, "../../"))
                self.assertEqual(rendered.tabs, rendered.panels)
                self.assertEqual(len(rendered.tabs), 4)
                self.assertCountEqual(rendered.sections, original.sections)
                self.assertEqual(len(rendered.ids), len(set(rendered.ids)))

if __name__ == "__main__":
    unittest.main()
