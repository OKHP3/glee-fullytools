"""Check direct-entry coverage, graceful fallback and unchanged launch destinations."""
import importlib.util
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from public_inventory import collect_indexable_html_files, derive_url

spec = importlib.util.spec_from_file_location("transition_sync", ROOT / "scripts/sync-transition-notices.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


class TransitionNoticeTests(unittest.TestCase):
    def test_transition_remains_reachable_in_every_indexed_footer(self):
        for page in collect_indexable_html_files(ROOT):
            source = page.read_text(encoding="utf-8")
            with self.subTest(page=page):
                self.assertIn('href="/next-chapter/"', source[source.index('<footer'):])

    def test_all_catalog_entries_have_inline_disclosures(self):
        catalog = [p for p in collect_indexable_html_files(ROOT) if derive_url(p, ROOT).startswith("/toolbox/")]
        self.assertEqual(len(catalog), 50)
        for page in catalog:
            with self.subTest(page=page):
                source = page.read_text(encoding="utf-8")
                self.assertEqual(source.count('class="glee-transition-notice container"'), 1)
                self.assertIn("December 11, 2026", source)
                self.assertIn("does not mean a replacement is ready", source)
                self.assertIn('class="glee-transition-link" href="/next-chapter/"', source)
                self.assertNotRegex(source, r'class="construction-overlay"(?!\s+hidden\b)')
                self.assertEqual(sync.synchronize(source, derive_url(page, ROOT)), source)

    def test_no_public_page_can_open_a_transition_dialog(self):
        for page in collect_indexable_html_files(ROOT):
            with self.subTest(page=page):
                source = page.read_text(encoding="utf-8")
                self.assertNotIn('class="glee-transition-dialog"', source)
                self.assertNotRegex(source, r'\bdata-transition-(?:auto|open|close)\b')

    def test_landing_page_is_a_transition_page_with_its_own_identity(self):
        source = (ROOT / "next-chapter/index.html").read_text(encoding="utf-8")
        self.assertIn('<title>Our Next Chapter | Glee-fully Personalizable Tools', source)
        self.assertIn("December 11, 2026", source)
        self.assertIn("Your past conversations do not automatically move", source)
        self.assertNotIn('id="how-it-works"', source)
        self.assertIn('https://glee-fully.tools/next-chapter/', source)

    def test_sync_preserves_external_destinations_and_publication_labels(self):
        fixture = '''<div class="construction-overlay" data-wip-key="example"></div>
        <main id="main" class="stripe-bg"><h1>Example Tool</h1>
        <a class="btn btn-primary" href="https://chatgpt.com/g/g-123-example">Launch</a>
        <span data-status="beta">Beta</span></main>
        <footer><ul><li><a href="/search/">Search</a></li></ul></footer>'''
        result = sync.synchronize(fixture, "/toolbox/01-careers/01a-example/")
        self.assertIn('<a class="btn btn-primary" href="https://chatgpt.com/g/g-123-example">Launch</a>', result)
        self.assertIn('<span data-status="beta">Beta</span>', result)
        self.assertIn('<div class="construction-overlay" hidden data-wip-key="example">', result)
        self.assertIn("Example Tool is part of our original Custom GPT catalog", result)
        self.assertEqual(sync.synchronize(result, "/toolbox/01-careers/01a-example/"), result)

    def test_homepage_inline_notice_has_accessible_name_and_link(self):
        source = (ROOT / "index.html").read_text(encoding="utf-8")
        notice = re.search(r'<aside[^>]*aria-labelledby="transition-notice-title".*?</aside>', source, re.S)
        self.assertIsNotNone(notice)
        self.assertIn('id="transition-notice-title"', notice[0])
        self.assertIn('href="/next-chapter/"', notice[0])


if __name__ == "__main__":
    unittest.main()
