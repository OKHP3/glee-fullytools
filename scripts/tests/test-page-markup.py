"""Check that public pages close every tag they open and link somewhere real.

A missing </div> in a Toolbox hero once pulled the rest of the page into the
tilted hero card, so the text ran off the paper and over the stripes.
"""
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]
VOID = set("area base br col embed hr img input link meta source track wbr".split())


class TagBalance(HTMLParser):
    def __init__(self):
        super().__init__()
        self.open, self.problems = [], []

    def handle_starttag(self, tag, attrs):
        if tag == "a" and dict(attrs).get("href") == "#":
            self.problems.append(f"line {self.getpos()[0]}: link goes nowhere (href=\"#\")")
        if tag not in VOID:
            self.open.append((tag, self.getpos()[0]))

    def handle_startendtag(self, tag, attrs):
        pass  # <path /> in an inline SVG opens and closes itself.

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if tag not in [name for name, _ in self.open]:
            self.problems.append(f"line {self.getpos()[0]}: </{tag}> closes nothing")
            return
        while self.open[-1][0] != tag:
            name, line = self.open.pop()
            self.problems.append(f"line {line}: <{name}> is never closed")
        self.open.pop()


def problems(html):
    parser = TagBalance()
    parser.feed(html)
    parser.close()
    return parser.problems + [f"line {line}: <{name}> is never closed" for name, line in parser.open]


class PageMarkupTests(unittest.TestCase):
    def test_public_pages_are_balanced_and_links_go_somewhere(self):
        listed = subprocess.run(["git", "ls-files", "*.html"], cwd=ROOT, check=True, stdout=subprocess.PIPE, text=True)
        pages = [name for name in listed.stdout.splitlines() if not name.startswith(("assets/", ".agents/", "scripts/"))]
        self.assertGreater(len(pages), 60)
        for name in pages:
            with self.subTest(page=name):
                self.assertEqual(problems((ROOT / name).read_text(encoding="utf-8")), [])

    def test_the_check_reports_each_kind_of_mistake(self):
        self.assertEqual(problems("<div><p>ok</p><br><svg><path /></svg></div>"), [])
        self.assertEqual(problems("<article><div></article>"), ["line 1: <div> is never closed"])
        self.assertEqual(problems("<p></p></header>"), ["line 1: </header> closes nothing"])
        self.assertEqual(problems("<main>"), ["line 1: <main> is never closed"])
        self.assertEqual(problems('<a href="#">x</a>'), ['line 1: link goes nowhere (href="#")'])


if __name__ == "__main__":
    unittest.main()
