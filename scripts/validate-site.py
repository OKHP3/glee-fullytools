#!/usr/bin/env python3
"""
validate-site.py — Whole-site metadata + structural validator
==============================================================
Walks every HTML page (excluding curated skips) and checks:

  * DOCTYPE present
  * <html lang="…">
  * Non-empty <title>
  * Non-empty meta description
  * Canonical link (and not pointing to homepage unless intentional)
  * og:url matches canonical
  * robots meta present
  * theme-color = brand rust
  * Manifest link present
  * Favicon SVG link present
  * app.js wired in (search.js merged into app.js 2026-05-04)
  * Skip-to-content link present
  * <main id="main"> landmark present
  * JSON-LD blocks parse as valid JSON
  * Exactly one <h1>

Global invariant checks (outside per-page loop):
  * CSS-lines drift: <!-- STAT:CSS-LINES --> in showcase/index.html must be
    within ±50 lines of the actual assets/css/theme.css line count.
    Run scripts/sync-portfolio-stats.py to fix a drift failure.
  * Offline shell: sw.js must register a versioned same-origin cache containing
    offline.html, and app.js must register the root-scoped worker.

Writes:
  assets/audit/validation-report-YYYY-MM-DD.json   (machine-readable detail)

The dated report is tracked evidence, not a per-run log.  When the current
report's validation payload is unchanged, the existing file (including its
generated_at timestamp) is preserved byte-for-byte.  A changed payload gets a
fresh UTC generated_at timestamp.
The filename and run_date share one local calendar date captured when report
writing begins.  The UTC generated_at may fall on a different calendar date.

Exit code:
  0 if no critical defects, 1 otherwise.

Usage:
    python3 scripts/validate-site.py
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from csp import all_pages, build_policies, page_class
from public_inventory import collect_html_files, derive_url, site_origin

SKIP_DIRS = {"node_modules", ".local", ".git", "attached_assets", "assets", ".pythonlibs", ".cache", ".agents"}
SITE = site_origin()
MERMAID_VENDOR_ROOT = ROOT / "assets/vendor/mermaid"
MERMAID_VENDOR_ENTRY = MERMAID_VENDOR_ROOT / "mermaid.esm.min.mjs"
MERMAID_VENDOR_BUNDLE = MERMAID_VENDOR_ROOT / "mermaid-max.esm.min.mjs"
MERMAID_VERSION_FILE = MERMAID_VENDOR_ROOT / "VERSION"

# Pages that intentionally point canonical to the homepage / are noindex.
HOMEPAGE_CANONICAL_OK = {"index.html", "404.html", "under-construction.html"}

# Pages that intentionally omit the sparkle banner element.
# These are utility/error pages that have no site-specials section.
SPARKLE_EXEMPT = {"404.html", "under-construction.html"}

# Pages that intentionally omit the anti-FOSC color-scheme init script.
# The 404 and under-construction pages are standalone utility pages that
# have no color-scheme toggle, so the init script is not needed there.
COLOR_SCHEME_INIT_EXEMPT = {"404.html", "under-construction.html"}

# The idempotency marker written by scripts/inject-color-scheme-init.py.
# Its presence confirms the blocking inline script is in <head>.
COLOR_SCHEME_INIT_MARKER = "<!-- AUTOGEN:COLOR-SCHEME-INIT -->"


def _write_validation_report(out: Path, report: dict) -> bool:
    """Write report evidence only when its validation payload has changed."""
    serialized = json.dumps(report, indent=2, ensure_ascii=False)
    try:
        existing = json.loads(out.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, UnicodeDecodeError, json.JSONDecodeError):
        existing = None

    timestamp = existing.get("generated_at") if isinstance(existing, dict) else None
    usable_timestamp = False
    if isinstance(timestamp, str) and timestamp.endswith("Z"):
        try:
            parsed_timestamp = datetime.fromisoformat(timestamp[:-1] + "+00:00")
            usable_timestamp = parsed_timestamp.utcoffset() == timezone.utc.utcoffset(None)
        except ValueError:
            pass

    if usable_timestamp:
        existing_payload = {
            key: value for key, value in existing.items() if key != "generated_at"
        }
        report_payload = {
            key: value for key, value in report.items() if key != "generated_at"
        }
        if existing_payload == report_payload:
            return False

    temporary_path = None
    save_error = None
    try:
        # Close (and flush) the staged file before committing it on the same filesystem.
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=out.parent,
            prefix=f".{out.name}.", suffix=".tmp", delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(serialized)
        temporary_path.replace(out)
    except OSError as error:
        save_error = error
        raise
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError as cleanup_error:
                if save_error is not None:
                    # Keep the save failure primary, but expose failed cleanup too.
                    raise save_error from cleanup_error
                raise
    return True


def expected_canonical(rel: Path) -> str:
    return SITE + derive_url(ROOT / rel, ROOT)


def check_page(rel: Path, html: str) -> dict:
    issues = []
    warnings = []

    if "<!DOCTYPE html>" not in html and "<!doctype html>" not in html.lower():
        issues.append("missing DOCTYPE")
    if not re.search(r'<html[^>]*\slang="[^"]+"', html):
        issues.append("missing <html lang>")

    title = re.search(r"<title>([^<]+)</title>", html)
    if not title or not title.group(1).strip():
        issues.append("missing/empty <title>")

    desc = re.search(r'<meta\s+name="description"\s+content="([^"]+)"', html)
    if not desc or not desc.group(1).strip():
        issues.append("missing meta description")

    canon_m = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', html)
    if not canon_m:
        issues.append("missing canonical")
    else:
        canon = canon_m.group(1)
        if rel.as_posix() not in HOMEPAGE_CANONICAL_OK and canon == f"{SITE}/":
            issues.append(f"canonical points to homepage but file isn't homepage")
        expected = expected_canonical(rel)
        if rel.as_posix() not in HOMEPAGE_CANONICAL_OK and canon != expected:
            warnings.append(f"canonical {canon!r} != expected {expected!r}")

    og_url = re.search(r'<meta\s+property="og:url"\s+content="([^"]+)"', html)
    if og_url and canon_m and og_url.group(1) != canon_m.group(1):
        issues.append("og:url != canonical")

    if not re.search(r'<meta\s+name="robots"\s+content="', html):
        warnings.append("missing robots meta")

    theme = re.search(r'<meta\s+name="theme-color"\s+content="([^"]+)"', html)
    if not theme:
        issues.append("missing theme-color")
    elif theme.group(1).lower() != "#d35b2d":
        issues.append(f"theme-color {theme.group(1)!r} != brand #d35b2d")

    if "favicon.svg" not in html:
        issues.append("missing SVG favicon link")
    if "site.webmanifest" not in html:
        issues.append("missing manifest link")

    if "app.js" not in html:
        warnings.append("app.js not wired in")  # search.js merged into app.js 2026-05-04

    if 'class="skip-to-content"' not in html and 'skip-to-content' not in html:
        warnings.append("missing skip-to-content link")
    if not re.search(r'<main[^>]*\bid="main"', html):
        warnings.append("missing <main id=\"main\">")

    h1s = re.findall(r"<h1[^>]*>(.*?)</h1>", html, re.DOTALL)
    if len(h1s) == 0:
        issues.append("no <h1>")
    elif len(h1s) > 1:
        warnings.append(f"{len(h1s)} <h1> elements (expect 1)")

    # JSON-LD parseability + @graph structure
    for i, m in enumerate(re.finditer(
            r'<script\s+type="application/ld\+json">\s*(.*?)\s*</script>',
            html, re.DOTALL)):
        try:
            data = json.loads(m.group(1))
        except json.JSONDecodeError as e:
            issues.append(f"JSON-LD block #{i + 1} not parseable: {e.msg}")
            continue
        g_issues, g_warnings = validate_jsonld_graph(data, block=i + 1)
        issues.extend(g_issues)
        warnings.extend(g_warnings)

    # Sparkle banner presence: every published page must carry the
    # <a data-sparkle-link> element so the no-JS fallback is always present.
    # Run scripts/sync-sparkle-fallback.py to add the element to new pages.
    if "data-sparkle-link" not in html and rel.name not in SPARKLE_EXEMPT:
        issues.append("missing data-sparkle-link element (run sync-sparkle-fallback.py)")

    # Anti-FOSC color-scheme init script: every Glee page must have the
    # blocking inline script injected by inject-color-scheme-init.py so users
    # who have pinned dark mode don't see a flash of the wrong theme on load.
    # Run scripts/inject-color-scheme-init.py to add it to new pages.
    if COLOR_SCHEME_INIT_MARKER not in html and rel.name not in COLOR_SCHEME_INIT_EXEMPT:
        issues.append(
            "missing AUTOGEN:COLOR-SCHEME-INIT marker "
            "(run scripts/inject-color-scheme-init.py)"
        )

    # Mermaid referral invariant: any page that embeds a Mermaid diagram
    # MUST surface the paid-referral credit exactly once.
    has_mermaid = bool(re.search(r'class="mermaid"', html))
    referral_count = len(re.findall(r'class="mermaid-referral"', html))
    if has_mermaid and referral_count == 0:
        issues.append("page embeds a Mermaid diagram but has no .mermaid-referral credit")
    elif has_mermaid and referral_count > 1:
        warnings.append(f"page has {referral_count} .mermaid-referral blocks (expect 1)")
    elif not has_mermaid and referral_count > 0:
        warnings.append(".mermaid-referral present on a page with no Mermaid diagram")

    return {"issues": issues, "warnings": warnings}

def validate_jsonld_graph(data: dict, block: int = 1) -> tuple[list, list]:
    """Validate the internal @graph structure of a parsed JSON-LD block.

    Checks:
      1. All @id cross-references within the graph resolve to an actual node.
      2. SoftwareApplication nodes have name, operatingSystem, applicationCategory,
         and at least one of offers / aggregateRating.
      3. BreadcrumbList is a top-level graph node (not nested inside another node)
         and has at least 2 itemListElement entries.

    Returns (issues, warnings) lists.
    """
    issues: list = []
    warnings: list = []

    graph = data.get("@graph")
    if not isinstance(graph, list):
        return issues, warnings  # no @graph -- nothing to validate here

    prefix = f"JSON-LD block #{block} @graph"

    # Build a set of @id values that exist as top-level graph nodes
    top_level_ids: set = set()
    for node in graph:
        if isinstance(node, dict) and "@id" in node:
            top_level_ids.add(node["@id"])

    # Helper: recursively collect all {"@id": ...} reference objects
    # (objects whose ONLY key is @id -- i.e. they are references, not nodes)
    def collect_id_refs(obj, inside_node_id=None):
        refs = []
        if isinstance(obj, dict):
            keys = set(obj.keys())
            if keys == {"@id"} and inside_node_id is not None:
                refs.append(obj["@id"])
            else:
                node_id = obj.get("@id", inside_node_id)
                for v in obj.values():
                    refs.extend(collect_id_refs(v, node_id))
        elif isinstance(obj, list):
            for item in obj:
                refs.extend(collect_id_refs(item, inside_node_id))
        return refs

    # Check 1: @id cross-references resolve
    for node in graph:
        for ref_id in collect_id_refs(node):
            if ref_id not in top_level_ids:
                issues.append(
                    f"{prefix}: @id reference {ref_id!r} does not resolve "
                    f"to any top-level graph node"
                )

    # Check 2: SoftwareApplication required fields
    SA_REQUIRED = ("name", "operatingSystem", "applicationCategory")
    for node in graph:
        if not isinstance(node, dict):
            continue
        node_type = node.get("@type", "")
        if node_type != "SoftwareApplication":
            continue
        node_id = node.get("@id", "(no @id)")
        for field in SA_REQUIRED:
            if not node.get(field):
                issues.append(
                    f"{prefix}: SoftwareApplication {node_id!r} missing required field {field!r}"
                )
        if not node.get("offers") and not node.get("aggregateRating"):
            issues.append(
                f"{prefix}: SoftwareApplication {node_id!r} must have "
                f"at least one of 'offers' or 'aggregateRating'"
            )

    # Check 3: BreadcrumbList is a top-level node and has >= 2 items
    def find_nested_breadcrumbs(obj, depth=0):
        """Recursively find BreadcrumbList nodes that are NOT top-level."""
        nested = []
        if isinstance(obj, dict):
            if depth > 0 and obj.get("@type") == "BreadcrumbList":
                nested.append(obj)
            for v in obj.values():
                nested.extend(find_nested_breadcrumbs(v, depth + 1))
        elif isinstance(obj, list):
            for item in obj:
                nested.extend(find_nested_breadcrumbs(item, depth))
        return nested

    for node in graph:
        if not isinstance(node, dict):
            continue
        # Check for nested BreadcrumbList inside this top-level node
        nested = find_nested_breadcrumbs(node, depth=0)
        for nb in nested:
            nb_id = nb.get("@id", "(no @id)")
            issues.append(
                f"{prefix}: BreadcrumbList {nb_id!r} is nested inside a node "
                f"instead of being a top-level graph entry"
            )
        # Validate top-level BreadcrumbList item count
        if node.get("@type") == "BreadcrumbList":
            node_id = node.get("@id", "(no @id)")
            items = node.get("itemListElement")
            if not isinstance(items, list) or len(items) < 2:
                count = len(items) if isinstance(items, list) else 0
                issues.append(
                    f"{prefix}: BreadcrumbList {node_id!r} has {count} itemListElement "
                    f"(need at least 2)"
                )

    return issues, warnings
def _validated_commit(value: str | None) -> str | None:
    """Normalize a full Git SHA or reject ambiguous provenance."""
    if value is None:
        return None
    commit = value.strip().lower()
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise argparse.ArgumentTypeError(
            "commit must be the full 40-character hexadecimal Git SHA"
        )
    return commit


def main(validated_commit: str | None = None) -> int:
    pages = []
    global_issues = []
    global_warnings = []
    total_issues = 0
    total_warnings = 0

    def record_global(detail: str, *, warning: bool = False) -> None:
        """Keep each site-wide detail and its total together."""
        nonlocal total_issues, total_warnings
        if warning:
            global_warnings.append(detail)
            total_warnings += 1
        else:
            global_issues.append(detail)
            total_issues += 1

    for path in collect_html_files(ROOT):
        rel = path.relative_to(ROOT)
        result = check_page(rel, path.read_text(encoding="utf-8", errors="replace"))
        result["path"] = rel.as_posix()
        pages.append(result)
        total_issues += len(result["issues"])
        total_warnings += len(result["warnings"])

    # ── Global invariant: approved Organization identities ───────────────────
    # The homepage's structured-data sameAs list is an owner-approved claim.
    # Keep it synchronized with the human-readable approval record so a future
    # identity edit cannot ship without updating its evidence.
    last_owner_approved_snapshot, approval_history_issue = (
        _last_owner_confirmed_identity_snapshot(validated_commit)
    )
    organization_identity_issues = _check_organization_identity_approval(
        last_approved_snapshot=last_owner_approved_snapshot,
        history_issue=approval_history_issue,
    )
    for msg in organization_identity_issues:
        print(f"\nOrganization identity approval: {msg}")
        record_global(f"Organization identity approval: {msg}")

    if total_issues:
        print("\nPages with issues:")
        for p in pages:
            if p["issues"]:
                print(f"  - {p['path']}")
                for i in p["issues"]:
                    print(f"      ! {i}")

    # ── Global invariant: CSS-lines drift ────────────────────────────────────
    # The showcase page displays the theme.css line count via a STAT marker.
    # Catch drift >±50 lines so stale numbers don't reach production.
    # To fix: run  python3 scripts/sync-portfolio-stats.py
    CSS_DRIFT_TOLERANCE = 50
    css_drift_issue = _check_css_lines_drift(CSS_DRIFT_TOLERANCE)
    if css_drift_issue:
        print(f"\nCSS-lines drift: {css_drift_issue}")
        print("  Fix: python3 scripts/sync-portfolio-stats.py")
        record_global(f"CSS-lines drift: {css_drift_issue}")

    # ── Global invariant: showcase STAT markers (pages / tool-ettes / etc.) ─
    # showcase/index.html embeds live counts via <!-- STAT:X --> markers.
    # Catch drift > ±2 so a new page added without re-running sync is caught
    # before the showcase shows a stale number.
    # To fix: run  python3 scripts/sync-portfolio-stats.py
    stat_drift_issues = _check_stat_markers_drift(tolerance=2)
    for msg in stat_drift_issues:
        print(f"\nSTAT marker drift: {msg}")
        record_global(f"STAT marker drift: {msg}")
    if stat_drift_issues:
        print("  Fix: python3 scripts/sync-portfolio-stats.py")

    # ── Global invariant: docs/adr/ index sync ────────────────────────────
    # Every *.md file in docs/adr/ (except README.md and template.md) must be
    # linked in the README index table. Catch a newly added ADR file that was
    # never registered, or a stale index row pointing to a deleted file.
    adr_drift_issue = _check_adr_index_sync()
    if adr_drift_issue:
        print(f"\nADR index drift: {adr_drift_issue}")
        print("  Fix: update docs/adr/README.md index table and docs/site-repo-standard.md section 2.2.1")
        record_global(f"ADR index drift: {adr_drift_issue}", warning=True)

    # ── Global invariant: scripts/*.py count vs docs/site-repo-standard.md classification table
    # When a new .py script is added to scripts/ it must be classified in the
    # docs/site-repo-standard.md script-categories table.  This check catches the drift so the
    # table stays accurate without a manual audit.
    # To fix: classify the script in docs/site-repo-standard.md and bump <!-- STAT:SCRIPTS-PY -->.
    scripts_drift = _check_scripts_py_drift()
    if scripts_drift:
        print(f"\nscripts/ count drift: {scripts_drift}")
        print("  Fix: classify the script in docs/site-repo-standard.md and bump <!-- STAT:SCRIPTS-PY -->")
        record_global(f"scripts/ count drift: {scripts_drift}")

    # ── Global invariant: scripts/*.mjs + *.sh count vs docs/site-repo-standard.md ────────────
    # When a new non-Python runner is added to scripts/ it must be classified
    # in the docs/site-repo-standard.md script-categories table.  This check catches the drift.
    # To fix: classify the script in docs/site-repo-standard.md and bump <!-- STAT:SCRIPTS-OTHER -->.
    scripts_non_py_drift = _check_scripts_non_py_drift()
    if scripts_non_py_drift:
        print(f"\nscripts/ non-Python count drift: {scripts_non_py_drift}")
        print("  Fix: classify the script in docs/site-repo-standard.md and bump <!-- STAT:SCRIPTS-OTHER -->")
        record_global(f"scripts/ non-Python count drift: {scripts_non_py_drift}")

    # ── Global invariant: og:image:alt / twitter:image:alt vs SVG aria-label ─
    # For every tool page whose og:image is a local .svg, the alt text must be
    # "Glee-fully {tool_name} — {svg[aria-label]}".  If an SVG's aria-label
    # changes the HTML meta tags won't update automatically — catch it here.
    # To fix: run  python3 scripts/sync-image-alt.py
    import html as _html_mod
    alt_mismatches = _check_og_image_alt_drift(_html_mod)
    for msg in alt_mismatches:
        print(f"\nog:image:alt drift: {msg}")
        record_global(f"og:image:alt drift: {msg}")
    if alt_mismatches:
        print("  Fix: python3 scripts/sync-image-alt.py")

    # ── Global invariant: sparkle fallback sync ───────────────────────────────
    # Every HTML page carries a static <a data-sparkle-link> fallback built from
    # assets/data/sparkle.json.  If sparkle.json is edited without running
    # scripts/sync-sparkle-fallback.py the static markup silently goes stale.
    # To fix: run  python3 scripts/sync-sparkle-fallback.py
    sparkle_mismatches = _check_sparkle_drift()
    for msg in sparkle_mismatches:
        print(f"\nSparkle drift: {msg}")
        record_global(f"Sparkle drift: {msg}")
    if sparkle_mismatches:
        print("  Fix: python3 scripts/sync-sparkle-fallback.py")

    # ── Global invariant: branded dark-mode coverage ──────────────────────────
    # Every hardcoded light-hex surface in the GLEE and ASKJAMIE sections of
    # theme.css must have a matching dark-mode override.  New rules added
    # without a dark pair silently break dark mode.
    # To fix: add a dark-mode override in a html[data-color-scheme="dark"] or
    #         @media (prefers-color-scheme: dark) block in the GLEE section.
    glee_dark_issues = _check_glee_dark_coverage()
    for msg in glee_dark_issues:
        print(f"\nGlee dark-mode coverage: {msg}")
        record_global(f"Glee dark-mode coverage: {msg}")
    if glee_dark_issues:
        print(
            '  Fix: add html[data-color-scheme="dark"] or '
            "@media (prefers-color-scheme: dark) override in the branded section"
        )

    # ── Global invariant: CSS cache-buster token drift ────────────────────────
    # Every HTML page must reference theme.css with the current SHA-256 token so
    # browsers never serve a stale stylesheet after theme.css is updated.
    # To fix: run  python3 scripts/sync-css-version.py
    import hashlib as _hashlib
    css_token_issues = _check_css_token_drift(_hashlib)
    for msg in css_token_issues:
        print(f"\nCSS token drift: {msg}")
        record_global(f"CSS token drift: {msg}")
    if css_token_issues:
        print(
            "  Fix: run python3 scripts/sync-css-version.py, then commit the "
            "generated HTML token refresh before release."
        )

    # ── Global invariant: template image metadata pairs ─────────────────────
    # Templates live under assets/ and are intentionally excluded from the
    # published-page scan above. Keep their social image metadata complete so
    # generated pages do not inherit a missing alt tag.
    template_metadata_issues = _check_template_metadata()
    for msg in template_metadata_issues:
        print(f"\nTemplate metadata: {msg}")
        record_global(f"Template metadata: {msg}")

    # ── Global invariant: offline shell integrity ────────────────────────────
    # Keep the installable shell intentional and same-origin. Third-party
    # resources must never become part of the service-worker cache boundary.
    pwa_issues = _check_offline_shell()
    for msg in pwa_issues:
        print(f"\nOffline shell: {msg}")
        record_global(f"Offline shell: {msg}")

    # ── Global invariant: Mermaid VERSION pin consistency ───────────────────
    # assets/vendor/mermaid/VERSION must exist, be a plain semver string, and
    # match the release actually vendored into mermaid.esm.min.mjs. Does not
    # check npm for a newer release -- that's the scheduled "Mermaid Version
    # Watch" GitHub Action, which needs network access this local validator
    # does not assume. This only catches a partial or forgotten re-vendor.
    mermaid_version_issues = _check_mermaid_version_pin()
    for msg in mermaid_version_issues:
        print(f"\nMermaid VERSION pin: {msg}")
        record_global(f"Mermaid VERSION pin: {msg}")

    # ── Global invariant: Mermaid / CSP class alignment ──────────────────────
    # Mermaid renders inline style="..." attributes and <style> blocks at
    # runtime, per diagram, per page load -- a build-time hash allowlist can
    # never cover that. scripts/csp.py's "diagram" / "embed-diagram" classes
    # are designed to grant a scoped 'unsafe-inline' to every page that needs
    # it; this is a consistency safety net that should always come back
    # clean, catching a future page that picks up a live diagram without
    # being correctly classified.
    mermaid_csp_warnings = _check_mermaid_csp_alignment()
    for msg in mermaid_csp_warnings:
        print(f"\nMermaid/CSP alignment: {msg}")
        record_global(f"Mermaid/CSP alignment: {msg}", warning=True)

    audit_dir = ROOT / "assets" / "audit"
    audit_dir.mkdir(exist_ok=True)
    run_date = date.today().isoformat()
    out = audit_dir / f"validation-report-{run_date}.json"
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "run_date": run_date,
        "report_type": "site-validation",
        "provenance": {"validated_commit": validated_commit},
        "scanned": len(pages),
        "total_issues": total_issues,
        "total_warnings": total_warnings,
        "pages": pages,
        "global_issues": global_issues,
        "global_warnings": global_warnings,
        "organization_identity_issues": organization_identity_issues,
    }
    _write_validation_report(out, report)

    # Human-readable summary
    print(f"\nScanned {len(pages)} pages")
    print(f"  issues:   {total_issues}")
    print(f"  warnings: {total_warnings}")
    print(f"  detail:   {out.relative_to(ROOT)}")

    return 1 if total_issues else 0


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--commit",
        type=_validated_commit,
        help=(
            "full Git SHA for the checkout being validated; release workflows "
            "must provide this so uploaded evidence is independently traceable"
        ),
    )
    return parser.parse_args()


def _check_mermaid_version_pin() -> list:
    """Return Mermaid VERSION-pin / vendored-bundle drift issues."""
    issues: list = []
    vendor_root = ROOT / "assets/vendor/mermaid"
    version_file = vendor_root / "VERSION"
    vendor_entry = vendor_root / "mermaid.esm.min.mjs"
    # The entry is a small site file. The publisher bundle holds the version.
    vendor_bundle = vendor_root / "mermaid-max.esm.min.mjs"
    rel_version_file = version_file.relative_to(ROOT).as_posix()

    if not version_file.is_file():
        if _fixture_only_root():
            return []
        return [f"{rel_version_file} is missing; create it with the vendored release number"]

    pinned = version_file.read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", pinned):
        return [f"{rel_version_file} pin {pinned!r} is not a plain semver string (X.Y.Z)"]

    if not vendor_entry.is_file():
        return [f"{vendor_entry.relative_to(ROOT).as_posix()} is missing (vendored Mermaid entry module)"]
    if not vendor_bundle.is_file():
        return [f"{vendor_bundle.relative_to(ROOT).as_posix()} is missing (vendored Mermaid publisher bundle)"]

    bundle_text = vendor_bundle.read_text(encoding="utf-8", errors="replace")
    if pinned not in bundle_text:
        issues.append(
            f"{rel_version_file} pin ({pinned}) was not found inside "
            f"{vendor_bundle.relative_to(ROOT).as_posix()}; the pin file "
            "and the vendored runtime have drifted out of sync"
        )
    return issues


def _page_renders_mermaid(raw: str) -> bool:
    return bool(re.search(r"""class=["\'][^"\']*\bmermaid\b""", raw, re.IGNORECASE))


def _fixture_only_root() -> bool:
    """Return True when tests point ROOT at isolated template fixtures."""
    html_files = [path.relative_to(ROOT) for path in ROOT.rglob("*.html")]
    return bool(html_files) and all(
        rel.parts[:2] == ("assets", "templates") for rel in html_files
    )


def _check_mermaid_csp_alignment() -> list:
    """Return pages that render live Mermaid but whose CSP class can't style it."""
    warnings: list = []
    if _fixture_only_root():
        return warnings

    policies = build_policies()
    for path in all_pages():
        raw = path.read_text(encoding="utf-8", errors="replace")
        if not _page_renders_mermaid(raw):
            continue
        rel = path.relative_to(ROOT).as_posix()
        kind = page_class(path)
        policy = policies.get(kind, "")
        directives = [part.strip() for part in policy.split(";")]
        style_directive = next(
            (part for part in directives if part.startswith("style-src ")),
            "",
        )
        style_attr_directive = next(
            (part for part in directives if part.startswith("style-src-attr ")),
            "",
        )
        if (
            "unsafe-inline" not in style_directive
            or "unsafe-inline" not in style_attr_directive
        ):
            warnings.append(
                f"{rel} renders live Mermaid diagrams under the {kind!r} CSP "
                "class, but style-src and style-src-attr must both allow "
                "Mermaid's runtime-generated style blocks and inline styles"
            )
    return warnings


def _check_offline_shell() -> list:
    """Return service-worker/offline-shell integrity violations."""
    worker = ROOT / "sw.js"
    offline = ROOT / "offline.html"
    app = ROOT / "assets" / "js" / "app.js"
    issues = []

    if not worker.is_file():
        # Isolated validator fixtures may contain only the asset under test.
        # A real site checkout always has index.html and must provide the worker.
        return ["sw.js is missing"] if (ROOT / "index.html").exists() else []
    if not offline.is_file():
        issues.append("offline.html is missing")
    app_text = app.read_text(encoding="utf-8", errors="replace") if app.is_file() else ""
    brand_module = ROOT / "assets" / "js" / "glee-site-enhancements.js"
    registration_text = app_text + "\n" + (
        brand_module.read_text(encoding="utf-8", errors="replace")
        if brand_module.is_file() else ""
    )
    if 'serviceWorker.register("/sw.js"' not in registration_text:
        issues.append("client runtime does not register /sw.js")

    sw = worker.read_text(encoding="utf-8", errors="replace")
    if not re.search(r'CACHE_NAME\s*=\s*["\']glee-fully-shell-v\d+["\']', sw):
        issues.append("sw.js cache name is not versioned")
    # Accept the tested cache-scoped helper as well as the legacy direct call.
    # This is a source-presence gate; worker regressions prove fallback behavior.
    direct_fallback = re.search(r'''\bcaches\.match\(\s*["']/offline\.html["']\s*\)''', sw)
    scoped_fallback = (
        re.search(r'''\bcachedResponse\(\s*["']/offline\.html["']\s*\)''', sw)
        and re.search(r'\basync\s+function\s+cachedResponse\s*\(', sw)
    )
    if not (direct_fallback or scoped_fallback):
        issues.append("sw.js has no /offline.html navigation fallback")
    if not re.search(r'register\("/sw\.js",\s*\{\s*scope:\s*"/"\s*\}\)', registration_text):
        issues.append("client runtime registration is not root-scoped")

    precache = re.search(
        r"const\s+PRECACHE_URLS\s*=\s*\[(.*?)\];", sw, re.DOTALL
    )
    if not precache:
        issues.append("sw.js has no PRECACHE_URLS list")
    else:
        entries = re.findall(r'["\']([^"\']+)["\']', precache.group(1))
        if "/offline.html" not in entries:
            issues.append("PRECACHE_URLS does not include /offline.html")
        if any(url.startswith(("http://", "https://", "//")) for url in entries):
            issues.append("PRECACHE_URLS contains a third-party URL")

    return issues


def _check_template_metadata() -> list:
    """Return metadata-pair violations found in assets/templates/*.html."""
    templates_dir = ROOT / "assets" / "templates"
    if not templates_dir.exists():
        return []

    meta_tags = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
    pairs = (
        ("name", "twitter:image", "name", "twitter:image:alt"),
        ("property", "og:image", "property", "og:image:alt"),
    )
    issues = []

    def has_attribute(tag: str, name: str, value: str) -> bool:
        pattern = rf"\b{re.escape(name)}\s*=\s*([\"']){re.escape(value)}\1"
        return re.search(pattern, tag, re.IGNORECASE) is not None

    for path in sorted(templates_dir.glob("*.html")):
        html = path.read_text(encoding="utf-8", errors="replace")
        tags = meta_tags.findall(html)
        for source_attr, source_value, alt_attr, alt_value in pairs:
            if any(has_attribute(tag, source_attr, source_value) for tag in tags):
                if not any(has_attribute(tag, alt_attr, alt_value) for tag in tags):
                    issues.append(
                        f"{path.relative_to(ROOT).as_posix()} has "
                        f'<meta {source_attr}="{source_value}"> but is missing '
                        f'<meta {alt_attr}="{alt_value}">'
                    )

    return issues


def _check_stat_markers_drift(tolerance: int = 2) -> list:
    """Return a list of drift descriptions for STAT:PAGES, STAT:TOOL-ETTES,
    and STAT:BRANCHES in showcase/index.html and about/index.html
    vs live counts derived from assets/data/search-index.json.

    Both files are patched by scripts/sync-portfolio-stats.py; both are checked
    here so drift is caught regardless of which page was manually edited.
    showcase/index.html is expected to carry all three markers — a missing marker
    there is reported as an error.  about/index.html may only contain a subset
    of markers (PAGES today); absent markers are skipped silently and
    only present-but-drifted markers are reported.

    Uses the same counting logic as scripts/sync-portfolio-stats.py so the
    validator and the sync script stay in lockstep.

    Returns an empty list when all present markers are within *tolerance*."""
    index_json = ROOT / "assets" / "data" / "search-index.json"
    if not index_json.exists():
        return []

    # ── Compute live stats (mirrors sync-portfolio-stats.compute_stats()) ──
    idx = json.loads(index_json.read_text(encoding="utf-8"))
    pages_list = idx.get("pages", [])

    real = [
        p for p in pages_list
        if "/assets/" not in p["url"]
        and p["url"] not in ("/404/", "/under-construction/")
    ]

    tool_ette_pat = re.compile(r"^.*/toolbox/\d+-[^/]+/\d+[a-z]-[^/]+/$")
    branch_pat    = re.compile(r"^.*/toolbox/\d+-[^/]+/$")

    tool_ettes = [p for p in real if tool_ette_pat.match(p["url"])]
    branches   = [p for p in real if branch_pat.match(p["url"])]

    live = {
        "PAGES":      len(real),
        "TOOL-ETTES": len(tool_ettes),
        "BRANCHES":   len(branches),
    }

    mismatches: list = []

    # Pages to check: (path, report_if_marker_absent)
    # showcase must carry all three markers; about may omit some by design.
    pages_to_check = [
        (ROOT / "showcase" / "index.html", True),
        (ROOT / "about"    / "index.html", False),
    ]

    for page_path, require_all_markers in pages_to_check:
        if not page_path.exists():
            continue
        page_label = page_path.relative_to(ROOT).as_posix()
        html = page_path.read_text(encoding="utf-8", errors="replace")

        for key, live_val in live.items():
            pattern = re.compile(
                r"<!-- STAT:" + re.escape(key) + r" -->([\d,]+)<!-- /STAT:" + re.escape(key) + r" -->"
            )
            # Use first occurrence (marker may appear multiple times; all should agree)
            m = pattern.search(html)
            if not m:
                if require_all_markers:
                    mismatches.append(f"STAT:{key} marker not found in {page_label}")
                continue  # absent marker in about is expected — skip silently
            recorded = int(m.group(1).replace(",", ""))
            drift = abs(live_val - recorded)
            if drift > tolerance:
                mismatches.append(
                    f"STAT:{key}: {page_label} shows {recorded} but live count is {live_val} "
                    f"(drift {live_val - recorded:+d}, tolerance ±{tolerance})"
                )

    return mismatches


def _check_og_image_alt_drift(html_mod) -> list:
    """Return a list of mismatch descriptions for pages with missing or mismatched
    og:image:alt / twitter:image:alt tags.

    Two tiers of checks:

    SVG og:image (tool pages):
      The alt text must match the formula 'Glee-fully {tool} — {svg[aria-label]}'.
      Both presence AND value are verified.

    Non-SVG og:image (homepage, about, contact, legal, etc.):
      Presence-only check — both og:image:alt and twitter:image:alt must exist.
      The actual text is not constrained (it is page-specific prose, not formula-derived).

    Returns an empty list when everything is in sync."""
    import html as _html_mod  # noqa: F811 — already imported by caller; harmless re-import
    mismatches: list = []
    site_prefix = "https://glee-fully.tools/"

    _ALT_CHECKS = (
        ("og:image:alt",      r'<meta\s+property="og:image:alt"\s+content="([^"]+)"'),
        ("twitter:image:alt", r'<meta\s+name="twitter:image:alt"\s+content="([^"]+)"'),
    )

    for path in sorted(ROOT.rglob("*.html")):
        rel = path.relative_to(ROOT)
        if any(s in rel.parts for s in SKIP_DIRS):
            continue
        html_text = path.read_text(encoding="utf-8", errors="replace")

        # Require an og:image pointing to this site (any format)
        img_m = re.search(r'<meta\s+property="og:image"\s+content="([^"]+)"', html_text)
        if not img_m:
            continue
        img_url = img_m.group(1)
        if not img_url.startswith(site_prefix):
            continue

        is_svg = img_url.lower().endswith(".svg")

        if is_svg:
            # ── SVG pages: presence + value check ──────────────────────────
            svg_rel = img_url[len(site_prefix):]
            svg_path = ROOT / svg_rel
            if not svg_path.exists():
                mismatches.append(f"{rel}: SVG not found at {svg_rel}")
                continue

            svg_text = svg_path.read_text(encoding="utf-8", errors="replace")
            aria_m = re.search(r'<svg\b[^>]*\baria-label="([^"]+)"', svg_text)
            if not aria_m:
                mismatches.append(f"{rel}: SVG {svg_rel} has no aria-label")
                continue
            aria_label = aria_m.group(1)

            title_m = re.search(r'<meta\s+property="og:title"\s+content="([^"]+)"', html_text)
            if not title_m:
                mismatches.append(f"{rel}: no og:title to derive tool name")
                continue
            raw_title = _html_mod.unescape(title_m.group(1))
            for sep in (" \u2014 ", " - "):
                idx = raw_title.find(sep)
                if idx != -1:
                    tool_name = raw_title[:idx].strip()
                    break
            else:
                tool_name = raw_title.strip()

            expected = f"Glee-fully {tool_name} \u2014 {aria_label}"

            for prop, pattern in _ALT_CHECKS:
                alt_m = re.search(pattern, html_text)
                if not alt_m:
                    mismatches.append(
                        f"{rel}: missing {prop} (page has a .svg og:image but no alt tag)\n"
                        f"    expected: {expected!r}"
                    )
                    continue
                actual = _html_mod.unescape(alt_m.group(1))
                if actual != expected:
                    mismatches.append(
                        f"{rel} [{prop}]\n"
                        f"    expected: {expected!r}\n"
                        f"    actual:   {actual!r}"
                    )

        else:
            # ── Non-SVG pages: presence-only check ─────────────────────────
            # Text is page-specific prose; only absence is flagged.
            for prop, pattern in _ALT_CHECKS:
                if not re.search(pattern, html_text):
                    mismatches.append(
                        f"{rel}: missing {prop} "
                        f"(page has a non-SVG og:image but no alt tag)"
                    )

    return mismatches


def _check_adr_index_sync() -> str:
    """Return an error string when docs/adr/ files and the README index diverge.
    Returns empty string when in sync or the directory does not exist."""
    adr_dir = ROOT / "docs" / "adr"
    readme = adr_dir / "README.md"
    if not adr_dir.is_dir() or not readme.exists():
        return ""

    # ADR files are numbered *.md files -- exclude README.md and template.md
    adr_files = {
        p.name for p in adr_dir.glob("*.md")
        if p.name not in ("README.md", "template.md")
    }

    # Links in the index table look like: [NNNN](NNNN-title.md)
    readme_text = readme.read_text(encoding="utf-8", errors="replace")
    linked = set(re.findall(r'\]\((\d{4}-[^)]+\.md)\)', readme_text))

    unlinked = adr_files - linked
    dangling = linked - adr_files

    parts = []
    if unlinked:
        parts.append(f"files not in index: {', '.join(sorted(unlinked))}")
    if dangling:
        parts.append(f"index rows with no file: {', '.join(sorted(dangling))}")
    return "; ".join(parts)


def _check_scripts_py_drift() -> str:
    """Return an error string when the scripts/*.py count on disk does not match
    the <!-- STAT:SCRIPTS-PY --> marker in docs/site-repo-standard.md.

    A mismatch means a new script was added (or removed) without updating the
    classification table, prompting the maintainer to classify it.
    Returns empty string when counts agree."""
    standard_md = ROOT / "docs" / "site-repo-standard.md"
    scripts_dir = ROOT / "scripts"
    if not scripts_dir.is_dir():
        return ""
    if not standard_md.exists():
        return "docs/site-repo-standard.md not found"

    live_count = len(list(scripts_dir.glob("*.py")))
    standard_text = standard_md.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"<!-- STAT:SCRIPTS-PY -->(\d+)<!-- /STAT:SCRIPTS-PY -->", standard_text)
    if not m:
        return "STAT:SCRIPTS-PY marker not found in docs/site-repo-standard.md"
    recorded = int(m.group(1))
    if live_count != recorded:
        return (
            f"scripts/*.py count is {live_count} but docs/site-repo-standard.md documents {recorded} "
            f"(drift {live_count - recorded:+d}). "
            f"Classify the new/removed script in docs/site-repo-standard.md and bump the STAT:SCRIPTS-PY marker."
        )
    return ""


def _check_scripts_non_py_drift() -> str:
    """Return an error string when the scripts/*.mjs + scripts/*.sh count on disk
    does not match the <!-- STAT:SCRIPTS-OTHER --> marker in docs/site-repo-standard.md.

    A mismatch means a new non-Python runner was added (or removed) without
    updating the classification table, prompting the maintainer to classify it.
    Returns empty string when counts agree."""
    standard_md = ROOT / "docs" / "site-repo-standard.md"
    scripts_dir = ROOT / "scripts"
    if not scripts_dir.is_dir():
        return ""
    if not standard_md.exists():
        return "docs/site-repo-standard.md not found"

    live_count = (
        len(list(scripts_dir.glob("*.mjs")))
        + len(list(scripts_dir.glob("*.sh")))
    )
    standard_text = standard_md.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"<!-- STAT:SCRIPTS-OTHER -->(\d+)<!-- /STAT:SCRIPTS-OTHER -->", standard_text)
    if not m:
        return "STAT:SCRIPTS-OTHER marker not found in docs/site-repo-standard.md"
    recorded = int(m.group(1))
    if live_count != recorded:
        return (
            f"scripts/*.mjs + scripts/*.sh count is {live_count} but docs/site-repo-standard.md "
            f"documents {recorded} "
            f"(drift {live_count - recorded:+d}). "
            f"Classify the new/removed script in docs/site-repo-standard.md and bump the "
            f"STAT:SCRIPTS-OTHER marker."
        )
    return ""


def _sparkle_build_text(data: dict) -> str:
    """Build the sparkle display text — mirrors build_text() in sync-sparkle-fallback.py."""
    parts = []
    if data.get("emoji"):
        parts.append(data["emoji"] + " ")
    if data.get("label"):
        parts.append(data["label"])
    if data.get("description"):
        parts.append(" \u2014 " + data["description"])
    if data.get("suffix"):
        parts.append(" " + data["suffix"])
    return "".join(parts)


def _check_sparkle_drift() -> list:
    """Return a list of mismatch descriptions when any HTML file's
    [data-sparkle-link] element has drifted from assets/data/sparkle.json.

    Checks both href and text content using the same formula as
    scripts/sync-sparkle-fallback.py (which is the single source of truth).
    Returns an empty list when all files are in sync or sparkle.json is absent."""
    sparkle_json = ROOT / "assets" / "data" / "sparkle.json"
    if not sparkle_json.exists():
        return []

    try:
        data = json.loads(sparkle_json.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"sparkle.json is not valid JSON: {exc}"]

    expected_href = data.get("url", "")
    expected_text = _sparkle_build_text(data)
    if not expected_href:
        return ["sparkle.json missing 'url' field"]
    if not expected_text:
        return ["sparkle.json produced empty text — check emoji/label/description fields"]

    # Regex mirrors sync-sparkle-fallback.py SPARKLE_BLOCK_RE / HREF_RE
    _block_re = re.compile(
        r'<a\b([^>]*\bdata-sparkle-link\b[^>]*)>(.*?)</a>',
        re.DOTALL,
    )
    _href_re = re.compile(r'\bhref="([^"]*)"')

    mismatches: list = []

    for path in sorted(ROOT.rglob("*.html")):
        rel = path.relative_to(ROOT)
        if any(s in rel.parts for s in SKIP_DIRS):
            continue
        html_text = path.read_text(encoding="utf-8", errors="replace")
        if "data-sparkle-link" not in html_text:
            continue

        for m in _block_re.finditer(html_text):
            attrs        = m.group(1)
            text_content = m.group(2).strip()  # strip indentation whitespace

            href_m      = _href_re.search(attrs)
            actual_href = href_m.group(1) if href_m else ""

            if actual_href != expected_href:
                mismatches.append(
                    f"{rel}: [data-sparkle-link] href={actual_href!r} "
                    f"but sparkle.json says {expected_href!r}"
                )
            if text_content != expected_text:
                mismatches.append(
                    f"{rel}: [data-sparkle-link] text mismatch\n"
                    f"    expected: {expected_text!r}\n"
                    f"    actual:   {text_content!r}"
                )

    return mismatches


def _check_glee_dark_coverage() -> list:
    """Return a list of error strings for any GLEE-section light-hex background
    rule in assets/css/theme.css that has no matching dark-mode override.

    Delegates to scripts/check-glee-dark-coverage.py so the logic lives in
    one place.  Returns an empty list when all rules are covered or the script
    cannot run.
    """
    import subprocess
    script = ROOT / "scripts" / "check-glee-dark-coverage.py"
    if not script.exists():
        return []
    result = subprocess.run(
        [sys.executable, str(script), "--require-both", "--section", "all"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        # Parse the output for the individual selector lines
        issues = []
        for line in (result.stdout + result.stderr).splitlines():
            line = line.strip()
            if line.startswith("theme.css line"):
                issues.append(line)
        if not issues:
            issues.append(result.stdout.strip() or result.stderr.strip())
        return issues
    return []


def _check_css_lines_drift(tolerance: int = 50) -> str:
    """Return an error string if STAT:CSS-LINES in showcase/index.html
    differs from the actual theme.css line count by more than *tolerance*.
    Returns empty string when the check passes or cannot run."""
    theme_css = ROOT / "assets" / "css" / "theme.css"
    showcase = ROOT / "showcase" / "index.html"
    if not theme_css.exists() or not showcase.exists():
        return ""

    actual = sum(1 for _ in theme_css.open(encoding="utf-8", errors="replace"))

    html = showcase.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"<!--\s*STAT:CSS-LINES\s*-->([\d,]+)<!--\s*/STAT:CSS-LINES\s*-->", html)
    if not m:
        return "STAT:CSS-LINES marker not found in showcase/index.html"

    recorded = int(m.group(1).replace(",", ""))
    drift = abs(actual - recorded)
    if drift > tolerance:
        return (
            f"theme.css has {actual:,} lines but showcase shows {recorded:,} "
            f"(drift {drift:+d}, tolerance ±{tolerance})"
        )
    return ""


def _check_css_token_drift(hashlib_mod) -> list:
    """Return a list of paths whose theme.css?v=<token> does not match the
    current stable SHA-256 of assets/css/theme.css.

    Uses the same normalized first-8-hex-chars hash as
    scripts/sync-css-version.py.
    Returns an empty list when all files are in sync or theme.css is absent.
    """
    theme_css = ROOT / "assets" / "css" / "theme.css"
    if not theme_css.exists():
        return []

    normalized = theme_css.read_bytes().replace(b"\r\n", b"\n")
    expected = hashlib_mod.sha256(normalized).hexdigest()[:8]
    token_re = re.compile(r"theme\.css\?v=([^\"' >]+)")

    mismatches = []
    for path in sorted(ROOT.rglob("*.html")):
        rel = path.relative_to(ROOT)
        if any(s in rel.parts for s in SKIP_DIRS):
            continue
        html = path.read_text(encoding="utf-8", errors="replace")
        for m in token_re.finditer(html):
            if m.group(1) != expected:
                mismatches.append(
                    f"{rel.as_posix()}: token {m.group(1)!r} != expected {expected!r}"
                )
                break  # one report per file is enough
    return mismatches


def _identity_approval_snapshot_is_valid(record: object) -> bool:
    """Return whether a historical approval record is usable as a baseline."""
    if not isinstance(record, dict):
        return False

    approval_date = record.get("approval_date")
    if not isinstance(approval_date, str):
        return False
    try:
        date.fromisoformat(approval_date)
    except ValueError:
        return False

    confirmation = record.get("reviewer_confirmation")
    if (
        not isinstance(confirmation, dict)
        or confirmation.get("status") != "confirmed"
        or not isinstance(confirmation.get("statement"), str)
        or not confirmation["statement"].strip()
    ):
        return False

    approved_urls = record.get("approved_urls")
    return (
        isinstance(approved_urls, list)
        and bool(approved_urls)
        and all(
            isinstance(url, str) and re.fullmatch(r"https?://\S+", url)
            for url in approved_urls
        )
        and len(approved_urls) == len(set(approved_urls))
    )


def _last_owner_confirmed_identity_snapshot(
    validated_commit: str | None = None,
) -> tuple[dict | None, str | None]:
    """Find the latest committed identity set with renewed date and confirmation.

    A URL-set edit without both a later approval date and renewed reviewer
    confirmation must remain blocked on later commits too. The two fields may
    be refreshed in separate commits; both must be present before the baseline
    advances. Looking only at the target's parent would let an unrelated commit
    hide a stale edit.
    """
    shallow_result = subprocess.run(
        ["git", "rev-parse", "--is-shallow-repository"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if shallow_result.returncode != 0:
        return None, (
            "Git history is unavailable; cannot verify the last owner-approved "
            "identity set"
        )
    if shallow_result.stdout.strip() == "true":
        return None, (
            "Git history is shallow; cannot verify the last owner-approved "
            "identity set"
        )

    target = validated_commit or "HEAD"
    history = subprocess.run(
        [
            "git",
            "log",
            "--first-parent",
            "--reverse",
            "--format=%H",
            target,
            "--",
            "docs/organization-identity-approval.json",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if history.returncode != 0:
        return None, (
            "Git history could not be read for "
            "docs/organization-identity-approval.json"
        )

    last_confirmed: dict | None = None
    for revision in history.stdout.splitlines():
        shown = subprocess.run(
            [
                "git",
                "show",
                f"{revision}:docs/organization-identity-approval.json",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        if shown.returncode != 0:
            # A deletion is not a new approval event; retain the last valid one.
            continue
        try:
            record = json.loads(shown.stdout)
        except json.JSONDecodeError:
            continue
        if not _identity_approval_snapshot_is_valid(record):
            continue

        if last_confirmed is None:
            last_confirmed = record
        else:
            confirmation_changed = (
                record["reviewer_confirmation"]
                != last_confirmed["reviewer_confirmation"]
            )
            try:
                later_date = date.fromisoformat(
                    record["approval_date"]
                ) > date.fromisoformat(
                    last_confirmed["approval_date"]
                )
            except (KeyError, TypeError, ValueError):
                later_date = False
            if confirmation_changed and later_date:
                last_confirmed = record

    if last_confirmed is None:
        return None, (
            "No valid owner-confirmed identity record was found in Git history"
        )
    return last_confirmed, None


def _check_organization_identity_approval(
    *,
    last_approved_snapshot: dict | None = None,
    history_issue: str | None = None,
) -> list:
    """Return mismatches between homepage Organization sameAs and its approval record.

    The machine-readable approval record lives beside the human-readable
    discovery evidence so owner confirmation remains readable during review.
    The documentation must link to the same record that this check loads.
    """
    homepage = ROOT / "index.html"
    evidence = ROOT / "docs" / "discovery-evidence.md"
    approval_record = ROOT / "docs" / "organization-identity-approval.json"
    if not homepage.exists() and not evidence.exists() and not approval_record.exists():
        # Isolated validator fixtures can omit the repository-level contract.
        return []

    if not homepage.exists():
        return ["index.html is missing; cannot verify Organization sameAs"]
    if not evidence.exists():
        return ["docs/discovery-evidence.md is missing; cannot verify identity approval"]
    if not approval_record.exists():
        return [
            "docs/organization-identity-approval.json is missing; "
            "cannot verify identity approval"
        ]

    homepage_text = homepage.read_text(encoding="utf-8", errors="replace")
    jsonld_blocks = re.findall(
        r'<script\s+type="application/ld\+json">\s*(.*?)\s*</script>',
        homepage_text,
        re.DOTALL,
    )
    organization_nodes = []
    for block_number, block in enumerate(jsonld_blocks, start=1):
        try:
            data = json.loads(block)
        except json.JSONDecodeError as exc:
            # check_page reports malformed JSON-LD separately; avoid treating
            # an unreadable block as an empty identity list here.
            return [
                f"homepage JSON-LD block #{block_number} is not parseable: {exc.msg}"
            ]

        candidates = data.get("@graph", []) if isinstance(data, dict) else []
        if not isinstance(candidates, list):
            candidates = []
        if isinstance(data, dict) and data.get("@type") == "Organization":
            candidates.append(data)
        for node in candidates:
            if not isinstance(node, dict):
                continue
            node_type = node.get("@type", [])
            types = node_type if isinstance(node_type, list) else [node_type]
            if "Organization" in types:
                organization_nodes.append(node)

    if len(organization_nodes) != 1:
        return [
            f"homepage JSON-LD contains {len(organization_nodes)} Organization nodes; "
            "expected exactly one"
        ]

    issues: list[str] = []
    if history_issue:
        issues.append(history_issue)
    published = organization_nodes[0].get("sameAs")
    if not isinstance(published, list) or not all(
        isinstance(url, str) and re.fullmatch(r"https?://\S+", url)
        for url in published
    ):
        issues.append("homepage Organization sameAs must be a list of absolute HTTP(S) URLs")
        published_urls: list[str] = []
    else:
        published_urls = published

    try:
        approval = json.loads(
            approval_record.read_text(encoding="utf-8", errors="replace")
        )
    except json.JSONDecodeError as exc:
        return issues + [
            "docs/organization-identity-approval.json is not valid JSON: "
            f"{exc.msg}"
        ]

    schema_issues = []
    if not isinstance(approval, dict):
        schema_issues.append("approval record must contain a JSON object")
    else:
        expected_keys = {
            "schema",
            "record_type",
            "approval_date",
            "reviewer_confirmation",
            "approved_urls",
        }
        missing_keys = sorted(expected_keys - approval.keys())
        unexpected_keys = sorted(approval.keys() - expected_keys)
        if missing_keys:
            schema_issues.append(
                "approval record is missing required field(s): "
                + ", ".join(missing_keys)
            )
        if unexpected_keys:
            schema_issues.append(
                "approval record contains unknown field(s): "
                + ", ".join(unexpected_keys)
            )
        if type(approval.get("schema")) is not int or approval.get("schema") != 1:
            schema_issues.append("approval record schema must be the integer 1")
        if approval.get("record_type") != "organization-identity-approval":
            schema_issues.append(
                "approval record record_type must be "
                "'organization-identity-approval'"
            )

        approval_date = approval.get("approval_date")
        if not isinstance(approval_date, str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}", approval_date
        ):
            schema_issues.append(
                "approval record approval_date must be an ISO date (YYYY-MM-DD)"
            )
        else:
            try:
                date.fromisoformat(approval_date)
            except ValueError:
                schema_issues.append(
                    "approval record approval_date must be a valid calendar date"
                )

        confirmation = approval.get("reviewer_confirmation")
        if not isinstance(confirmation, dict):
            schema_issues.append(
                "approval record reviewer_confirmation must be an object"
            )
        else:
            confirmation_keys = {"status", "statement"}
            missing_confirmation_keys = sorted(
                confirmation_keys - confirmation.keys()
            )
            unexpected_confirmation_keys = sorted(
                confirmation.keys() - confirmation_keys
            )
            if missing_confirmation_keys:
                schema_issues.append(
                    "approval record reviewer_confirmation is missing required "
                    "field(s): "
                    + ", ".join(missing_confirmation_keys)
                )
            if unexpected_confirmation_keys:
                schema_issues.append(
                    "approval record reviewer_confirmation contains unknown "
                    "field(s): "
                    + ", ".join(unexpected_confirmation_keys)
                )
            if confirmation.get("status") != "confirmed":
                schema_issues.append(
                    "approval record reviewer_confirmation.status must be 'confirmed'"
                )
            if not isinstance(confirmation.get("statement"), str) or not (
                confirmation["statement"].strip()
            ):
                schema_issues.append(
                    "approval record reviewer_confirmation.statement must be non-empty"
                )

        approved_urls = approval.get("approved_urls")
        if not isinstance(approved_urls, list) or not approved_urls:
            schema_issues.append(
                "approval record approved_urls must be a non-empty list"
            )
            approved_urls = []
        invalid_approved = [
            url
            for url in approved_urls
            if not isinstance(url, str) or not re.fullmatch(r"https?://\S+", url)
        ]
        if invalid_approved:
            schema_issues.append(
                "approval record approved_urls must contain only absolute HTTP(S) URLs"
            )
        if not invalid_approved and len(approved_urls) != len(set(approved_urls)):
            schema_issues.append("approval record approved_urls contains duplicate URLs")

    if schema_issues:
        return issues + schema_issues

    evidence_text = evidence.read_text(encoding="utf-8", errors="replace")
    section_match = re.search(
        r"(?ms)^##\s+Organization identities\s*$"
        r"(.*?)(?=^##\s+|\Z)",
        evidence_text,
    )
    if not section_match:
        return issues + [
            "docs/discovery-evidence.md has no '## Organization identities' section"
        ]

    if not re.search(
        r"\[[^\]]+\]\(organization-identity-approval\.json\)",
        section_match.group(1),
    ):
        issues.append(
            "Organization identities documentation must link to "
            "organization-identity-approval.json"
        )

    approved_urls = approval["approved_urls"]
    if not approved_urls:
        issues.append("approval record contains no approved identity URLs")
    invalid_approved = [
        url for url in approved_urls if not re.fullmatch(r"https?://\S+", url)
    ]
    if invalid_approved:
        issues.append(
            "approval record contains non-absolute HTTP(S) identity URL(s): "
            + ", ".join(repr(url) for url in invalid_approved)
        )

    if len(published_urls) != len(set(published_urls)):
        issues.append("homepage Organization sameAs contains duplicate URLs")
    if len(approved_urls) != len(set(approved_urls)):
        issues.append("approval record contains duplicate identity URLs")

    published_set = set(published_urls)
    approved_set = set(approved_urls)
    if last_approved_snapshot is not None:
        last_approved_urls = set(last_approved_snapshot["approved_urls"])
        if approved_set != last_approved_urls:
            added = sorted(approved_set - last_approved_urls)
            removed = sorted(last_approved_urls - approved_set)
            issues.append(
                "approved identity URL set differs from the last owner-confirmed "
                "set (added: "
                + (", ".join(added) if added else "none")
                + "; removed: "
                + (", ".join(removed) if removed else "none")
                + "); refresh both approval_date and reviewer_confirmation "
                "in a fresh owner approval"
            )
    missing_approval = sorted(published_set - approved_set)
    unpublished_approval = sorted(approved_set - published_set)
    if missing_approval:
        issues.append(
            "homepage sameAs URL(s) missing from owner approval: "
            + ", ".join(missing_approval)
        )
    if unpublished_approval:
        issues.append(
            "owner-approved URL(s) missing from homepage sameAs: "
            + ", ".join(unpublished_approval)
        )

    return issues


if __name__ == "__main__":
    args = _parse_args()
    sys.exit(main(validated_commit=args.commit))
