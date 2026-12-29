"""The guide, the public entry points and local exports should agree on the project name."""

import json
import unittest
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


class ProjectIdentity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = BeautifulSoup(
            (ROOT / "index.html").read_text(encoding="utf-8"), "html.parser"
        )
        cls.data = json.loads(cls.book.select_one("#localdata").string)
        cls.intro = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_identity_is_visible_on_both_entry_points(self):
        self.assertIn("从词元到集群", self.book.title.get_text())
        self.assertIn("从词元到集群", self.book.select_one("#home h1").get_text())
        brand = self.book.select_one("a.brand")
        self.assertIn("Token to Cluster", brand.get_text())
        self.assertIn("从词元到集群", brand["aria-label"])
        self.assertTrue(
            self.book.select_one('link[rel="icon"]')["href"].startswith("data:image/svg+xml")
        )
        self.assertIn("从词元到集群", self.intro.splitlines()[0])
        self.assertIn("Token to Cluster", self.intro.splitlines()[0])
        self.assertIn("12 周", self.book.select_one("#home .facts").get_text())
        self.assertEqual(len(self.data["weeks"]), 12)

    def test_clone_and_pages_urls_match_the_reader(self):
        repo = "https://github.com/EthyleneC2H4/token-to-cluster"
        site = "https://ethylenec2h4.github.io/token-to-cluster/"
        self.assertIn("git clone " + repo + ".git", self.intro)
        self.assertIn("(" + site + ")", self.intro)
        self.assertIsNotNone(self.book.select_one(f'footer a[href="{repo}"]'))
        self.assertEqual(self.book.select_one('link[rel="canonical"]')["href"], site)
        self.assertEqual(self.data["project"]["slug"], "token-to-cluster")
        self.assertEqual(self.data["project"]["name"], "从词元到集群")
