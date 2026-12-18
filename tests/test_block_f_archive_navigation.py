"""Keep the current project UI distinct from its immutable Block F archive."""

import re
import unittest
from pathlib import Path

from scripts.block_f_release_guard import ORIGINAL, PIN
from scripts.verify_block_f_archive import INDEX


ROOT = Path(__file__).resolve().parents[1]
RELEASE = (
    "https://github.com/susayold/financial-risk-analytics-portfolio/releases/tag/"
    + ORIGINAL
)


class ArchiveNavigationTest(unittest.TestCase):
    def test_front_door_links_current_architecture_and_exact_archive_separately(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        trail = re.search(r'<p id="release-scope">(.*?)</p>', html, flags=re.S)
        self.assertIsNotNone(trail)
        self.assertIn('href="architecture/">Current delivery architecture', trail[1])
        self.assertIn(f'href="{RELEASE}">Original Block F v1.0 release (archived)', trail[1])
        card = re.search(r'<a class="pipeline-node node-cyan" href="architecture/"[^>]*>.*?</a>', html, flags=re.S)
        self.assertIsNotNone(card)
        self.assertNotIn("IN PROGRESS", card[0])

    def test_architecture_has_pinned_archive_link_without_stale_static_state(self):
        html = (ROOT / "architecture" / "index.html").read_text(encoding="utf-8")
        hero = re.search(r'<div class="hero-actions">(.*?)</div>', html, flags=re.S)
        self.assertIsNotNone(hero)
        self.assertIn(f'href="{RELEASE}"', hero[1])
        self.assertIn("Original Block F v1.0 release notes", hero[1])
        index_url = (
            "https://raw.githubusercontent.com/susayold/financial-risk-analytics-portfolio/"
            f"{PIN}/{INDEX}"
        )
        self.assertIn(f'href="{index_url}">Archived artifact index · 40 files (CSV)', hero[1])
        docs = (ROOT / "docs" / "BLOCK_F_RELEASE_VERIFICATION.md").read_text(encoding="utf-8")
        self.assertIn(index_url, docs)
        self.assertIn("The current site may differ from the archived release.", html)
        self.assertNotIn("Block F: IN_PROGRESS", html)
        self.assertNotIn("7-page · IN_PROGRESS", html)


if __name__ == "__main__":
    unittest.main()
