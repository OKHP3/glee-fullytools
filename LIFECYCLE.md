# Lifecycle — Glee-fully Tools

**Current state:** Active  
**Last reviewed:** 2026-09-07

---

## State definition

| State | Meaning |
|---|---|
| **Draft** | Work in progress; not published or publicly linked |
| **Active** | Deployed and maintained; receives regular updates |
| **Maintenance** | Deployed; receives security and critical fixes only |
| **Archived** | No longer maintained; preserved for reference |
| **Migrating** | Content or structure moving to a new home |

---

## Current state: Active

The Glee-fully Tools site is publicly deployed at `https://glee-fully.tools` and
actively maintained. The current phase is **active growth and refinement**.
The original Custom GPTs are retired, their concepts are being replatformed as
Agent Skills and plugins, and the toolbox structure is stable. The public site is
a catalog and routing hub; the first replacement it links is the
early Glee-fully Toolbox plugin on `/next-chapter/`.

The complete promise, inventory vocabulary, publication states, and completion
criteria are maintained in [`docs/suite-promise.md`](docs/suite-promise.md).

### Evidence

- 65 production HTML files, including fallback pages
- 62 indexable public pages (the sitemap and search index)
- 1 Toolbox hub, 7 branch hubs, and 42 Tool-ettes
- Tool-ette states: 0 live, 0 beta, 42 unavailable
  (the original GPTs are retired)
- Tool-ette behavior verification, September 4, 2026: 25 partial, 2 blocked by missing owner
  evidence, 0 verified (see `docs/audit/tool-ette-verification-2026-09-04.md`)
- 49 Atom entries (7 branches + 42 Tool-ettes; not a full-site page count)
- GitHub Actions CI validates HTML, links, and sitemap on every push
- `scripts/validate-site.py` and `scripts/check-links.py` pass with 0 issues
- `assets/data/search-index.json` indexes all 62 indexable pages

---

## External verification pending

- Google Search Console ownership verification for `glee-fully.tools` is not
  owner-confirmed.
- Bing Webmaster Tools ownership verification for `glee-fully.tools` is not
  owner-confirmed.
- Submission of `https://glee-fully.tools/sitemap.xml` in both consoles is not
  owner-confirmed.

Keep these items open until the owner supplies the non-secret dates, result
labels, and reviewer confirmation described in
[`docs/discovery-evidence.md`](docs/discovery-evidence.md). Repository validation
proves crawl readiness only; it does not prove console verification, submission,
acceptance, or indexing.

---

## Transition rules

### Active → Maintenance
Trigger when no new tools or content pages are expected for 90+ days.
Actions: Set state here, update `README.md` status badge, reduce CI to weekly.

### Active → Migrating
Trigger when the site URL, repo location, or static host is changing.
Actions: Create `MIGRATION.md`, add canonical redirects, notify AGENTS.md sync circuit.

### Any state → Archived
Requires explicit owner decision.
Actions: Set state here, add `noindex` meta to all pages, update `robots.txt`,
remove from the OKHP3 universe page, preserve the repo read-only.

---

## Owner decisions pending

- **B1** — Decide whether branch hubs should gain stronger icon-and-tagline visual indices.
- **B3** — Decide whether the README's portfolio positioning copy should be reconciled onto `/about/` or the homepage.
- **C2** — Decide where visible per-page “Last updated” timestamps belong.
- **C3** — Decide whether to author one FAQ JSON-LD entry for each tool-ette.
- **PurgeCSS / CSS minification**  -  Decide whether the measured performance benefit justifies a build-step exception to the no-build philosophy. WebP delivery is already shipped.
- **Orphaned butterfly art** — Decide whether to retain or remove the approximately 22 MB of unused source artwork.

These are documented owner decisions, not release blockers. B2 (Keep exploring
trays) and B5 (complete-branch construction overlays) are resolved as recorded
in `docs/suite-promise.md` and remain in the historical TODO register for
traceability.

---

## History

| Date | State | Notes |
|---|---|---|
| 2025 (launch) | Active | Site launched with initial toolbox structure |
| 2026-07-20 | Active | Footer nav, search index, and CSP enforcement updated (site-wide audit) |
| 2026-08-03 | Active | LIFECYCLE.md created; 14 skills compliance pass completed |
| 2026-08-23 | Active | Operational documentation reconciled; remaining owner decisions made explicit |
| 2026-09-04 | Active | Suite promise, inventory vocabulary, Tool-ette states, and completion criteria made authoritative |
