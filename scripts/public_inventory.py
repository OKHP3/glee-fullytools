#!/usr/bin/env python3
"""Shared public-inventory scope for discovery and release tooling.

The JSON contract in ``config/public-inventory.json`` is intentionally small:
it defines which HTML files are public discovery pages, which URL shapes are
catalog entries, and which output families include each page. Generators still
read titles and descriptions from HTML, but they must not invent their own
scope rules.
"""
from __future__ import annotations

import hashlib
import json
import re
import stat
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "public-inventory.json"


# Release companions for the shared stylesheet. These do not select Glee's fonts.
# Source and upstream OFL records: OKHP3/overkill-hill, assets/fonts/provenance.json
# at d2104422be66a728dd06da43f87ed0b8b88cf529. Only these files are public.
SHARED_FONTS = {
    "alfa-slab-one-400-latin-ext.woff2": "7b891f87cdd8387776924bc9c30cdc8e7cfe5e97161f54e89a6a710961ca6110",
    "alfa-slab-one-400-latin.woff2": "48a110c7fda81f9921a6437e1a813dcea56df5a9f52f778c7b2f2151e36e4f2c",
    "alfa-slab-one-400-vietnamese.woff2": "ca82c6db9cf1fd3d493c641d1613025828896e25eb4c4896a1438f0c0d344cf5",
    "alfa-slab-one-license.txt": "e315abc82a78710c7242e2f2e6529651fd631d4d50e6ad98ea194f9b54c3d701",
    "dm-sans-400-latin-ext.woff2": "a5d38fe99f930275684999b462c7123faa063d9e44e73b4b241723d884aa0f49",
    "dm-sans-400-latin.woff2": "9fea608a947e67020c33cad9a6fe3d60c54119dfb8cff87768a8117a15ed7543",
    "dm-sans-license.txt": "9af36190332437f5ecd09974de43c1f7c77a310a996cdd8ceb25628b458840e1",
    "jetbrains-mono-400-cyrillic-ext.woff2": "62213be8a78b42f1e29d1452d91e2f8b3e745572a9dd98d3941e39fa00b37d76",
    "jetbrains-mono-400-cyrillic.woff2": "e17cfd15fb96909d64095015f958207063a0c07191da3512df7d560a781aebdf",
    "jetbrains-mono-400-greek.woff2": "0a557721b1f8b36d3f3f84442689a71ca4a744300abcb46a1953f51bfc663b66",
    "jetbrains-mono-400-latin-ext.woff2": "db5ff4db83e580426280e9337a58dc57d3a83784a1b03ad80914651594441d52",
    "jetbrains-mono-400-latin.woff2": "83c005d49d8a6a50474c73a5a36ac0468076e9c4a29da7bdb14995d80560a5be",
    "jetbrains-mono-400-vietnamese.woff2": "c89b9cc0bc6262bd4f8d8494b6961601f3aefa829d08c2e3635f4d501d3a47c2",
    "jetbrains-mono-license.txt": "b2fe5e8987594e9ffd1d2ca52a2f5d73eb8335243893c5d6254b5ad69269591d",
}


def safe_path(path: Path, root: Path) -> None:
    """Reject symlinks and Windows junction/reparse points before reading."""
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise ValueError(f"link or reparse point is not allowed: {path}")
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"path escapes artifact boundary: {path}")


def verified_font_paths(root: Path) -> set[str]:
    """Require the complete, flat set of reviewed WOFF2 subsets and OFL texts."""
    folder = root / "assets/fonts"
    safe_path(root / "assets", root)
    safe_path(folder, root)
    actual = {entry.name for entry in folder.iterdir()}
    missing = SHARED_FONTS.keys() - actual
    extra = actual - SHARED_FONTS.keys()
    if missing or extra:
        raise ValueError(f"font inventory mismatch, missing={sorted(missing)}, unexpected={sorted(extra)}")
    for name, expected in SHARED_FONTS.items():
        path = folder / name
        safe_path(path, root)
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"font or license differs from reviewed bytes: {name}")
    return {f"assets/fonts/{name}" for name in SHARED_FONTS}


def load_inventory() -> dict[str, Any]:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def site_origin() -> str:
    return load_inventory()["site"].rstrip("/")


def _excluded_parts() -> set[str]:
    return set(load_inventory()["html_scope"]["excluded_directories"])


def _excluded_files() -> set[str]:
    return set(load_inventory()["html_scope"]["excluded_files"])


def is_scoped_html(path: Path, root: Path = ROOT) -> bool:
    """Whether an HTML file is inside the validator's public HTML boundary."""
    try:
        rel = path.relative_to(root)
    except ValueError:
        return False
    for excluded in _excluded_parts():
        excluded_parts = Path(excluded).parts
        if rel.parts[:len(excluded_parts)] == excluded_parts:
            return False
    return path.suffix.lower() == ".html"


def collect_html_files(root: Path = ROOT) -> list[Path]:
    """Return all validator-scoped HTML files, including utility fallbacks."""
    return sorted(
        path for path in root.rglob("*.html")
        if is_scoped_html(path, root)
    )


def is_indexable_path(path: Path, root: Path = ROOT) -> bool:
    return is_scoped_html(path, root) and path.name not in _excluded_files()


def collect_indexable_html_files(root: Path = ROOT) -> list[Path]:
    return sorted(
        path for path in collect_html_files(root)
        if is_indexable_path(path, root)
    )


def derive_url(path: Path, root: Path = ROOT) -> str:
    rel = path.relative_to(root).as_posix()
    if rel == "index.html":
        return "/"
    if rel.endswith("/index.html"):
        return "/" + rel[: -len("index.html")]
    return "/" + rel


def _pattern(name: str) -> re.Pattern[str]:
    return re.compile(load_inventory()["catalog"][name])


def page_type(url: str) -> str:
    if url == "/":
        return "home"
    if _pattern("toolbox_hub").match(url):
        return "toolbox_hub"
    if _pattern("tool_ette").match(url):
        return "tool-ette"
    if _pattern("branch").match(url):
        return "branch"
    return "supporting"


def is_discoverable(url: str, output: str) -> bool:
    """Return whether a URL belongs in sitemap/search/feed output."""
    config = load_inventory()["discovery"]
    kind = page_type(url)
    if output == "feed":
        return kind in config["feed_types"]
    if output in ("sitemap", "search"):
        return bool(config[output])
    raise ValueError(f"unknown inventory output: {output}")


def iter_indexable_urls(root: Path = ROOT) -> Iterable[str]:
    for path in collect_indexable_html_files(root):
        url = derive_url(path, root)
        if is_discoverable(url, "search"):
            yield url


def sitemap_settings(url: str) -> tuple[str, str, str]:
    config = load_inventory()["sitemap"]
    kind = page_type(url)
    changefreq = config["changefreq"].get(kind, config["changefreq"]["supporting"])
    priority = config["priority"].get(kind, config["priority"]["supporting"])
    return config["lastmod"], changefreq, priority


def is_counted_destination(url: str) -> bool:
    """Whether a Tool-ette destination is included in public catalog stats."""
    return url not in set(load_inventory()["catalog"]["destination_exclusions"])


def expected_public_top_level() -> set[str]:
    """Top-level files/directories allowed in a Pages artifact."""
    return {
        "404.html",
        "CNAME",
        "_headers",
        ".nojekyll",
        "about",
        "arcade",
        "assets",
        "contact",
        "docs",
        "ecosystem",
        "foundry",
        "favicon.ico",
        "feed.xml",
        "humans.txt",
        "index.html",
        "legal",
        "llms.txt",
        "next-chapter",
        "offline.html",
        "persona",
        "robots.txt",
        "search",
        "showcase",
        "site.webmanifest",
        "sitemap.xml",
        "sw.js",
        "toolbox",
        "universe",
        "under-construction.html",
        "release-provenance.json",
        ".well-known",
    }


def forbidden_artifact_parts() -> set[str]:
    """Names that must never cross the source-to-Pages publication boundary."""
    return {
        ".agents",
        ".cache",
        ".git",
        ".github",
        ".local",
        ".pythonlibs",
        ".vscode",
        "attached_assets",
        "attached-assets",
        "audit",
        "docs",
        "node_modules",
        "package-lock.json",
        "package.json",
        "replit.md",
        ".replit",
        "scripts",
        "templates",
        "downloads",
    }
