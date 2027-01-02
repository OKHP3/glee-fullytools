# Static site folder reference

This page holds the folder reference from Section 2 of
[`AGENTS.md`](../AGENTS.md): the shared folder tree, what each folder is for, and
what this repo's folders hold now. `AGENTS.md`, which every agent session loads,
keeps the short placement rules. Read this page before you add a folder or a new
kind of file, add or remove a script, or adapt a script for a sibling site.

Any other section number on this page refers to `AGENTS.md`. OverKill Hill's copy
is in [its own `docs/site-repo-standard.md`](https://github.com/OKHP3/OverKill-Hill/blob/main/docs/site-repo-standard.md).
`scripts/validate-site.py` checks the two script counts in Section 2.2.1 below.

## 2. Shared folder tree

Every OverKill Hill P3 static site repo shares this top-level structure.
Existing siblings converge toward it; deviations are permitted only when
site-specific content genuinely requires a different layout.

```
<repo-root>/
|-- .agents/               Replit Agent working memory (committed; canonical)
|   |-- agent-skills.md    site-specific agent governance and QA rules
|   +-- skills/            agent skills consumed by this app
|-- .github/               GitHub Actions, issue templates
|   |-- CODEOWNERS         ownership review coverage for release surfaces
|   +-- dependabot.yml     monthly dependency-update cadence
|-- .gitignore
|-- .replit
|-- AGENTS.md              governance for AI agents working in this repo
|-- CHANGELOG.md
|-- CNAME                  GitHub Pages custom domain
|-- CODE_OF_CONDUCT.md
|-- CONTRIBUTING.md
|-- LICENSE
|-- README.md
|-- SECURITY.md
|-- about/                 /about/ page directory
|-- assets/
|   |-- audit/             machine-generated QA and test-run output (JSON, etc.)
|   |-- css/               stylesheets (theme.css is the canonical shared sheet)
|   |-- data/              JSON data files (search-index.json, etc.)
|   |-- docs/              human-authored documentation and audit artifacts
|   |-- downloads/         files offered for direct visitor download
|   |-- img/               brand assets and images (kebab-case filenames)
|   |   |-- favicons/      full favicon set
|   |   |-- library/       extended brand image library (variants, source assets)
|   |   +-- webp/          WebP conversions of PNG/JPG assets
|   |-- js/                JavaScript (app.js, mermaid-init.js, etc.)
|   +-- templates/         reusable HTML page-shell fragments (template-- prefix)
|-- docs/                  top-level GitHub-rendered project documentation
|   |-- roadmap.md         project roadmap and planning direction
|   |-- threat-model.md    repository security model
|   +-- archive/           archived and superseded documentation
|-- contact/               /contact/ page directory
|-- favicon.ico
|-- humans.txt
|-- index.html             site homepage
|-- legal/                 /legal/ page directory
|-- llms.txt               LLM crawler guidance
|-- replit.md              Replit-specific project notes (not for GitHub display)
|-- robots.txt
|-- scripts/               Python build, audit, maintenance, and local-server scripts
|-- search/                /search/ page directory
|-- site.webmanifest
|-- sitemap.xml
|-- skills-lock.json
|-- under-construction.html
|-- offline.html           offline fallback page
+-- universe/              /universe/ page directory
```
Each site also has its own unique content directories (e.g. `toolbox/`,
`showcase/`, `ecosystem/`, `persona/` for Glee-fully Tools) that are not part
of the shared standard. Do not remove content directories that are unique to a site.

## 2.2 Directory purposes and expected contents

The definitions below describe the purpose and expected contents of every
required shared folder. Use this as the placement guide when creating a new
file -- put it in the most specific folder that matches its type. Do not store
working artifacts here (see Section 3). Folders that are currently empty hold
a `.gitkeep` placeholder; remove it when the first real file is added.

---

**`assets/`**
Top-level container for all compiled, generated, and static front-end assets.
No files live directly in `assets/` itself. HTML pages live at the repo root
or in named content subdirectories. Tooling scripts belong in `scripts/`.

---

**`assets/audit/`**
Machine-generated QA and test-run JSON output worth keeping as a dated record.
Written automatically by the validator and QA scripts -- never hand-edited.

Expected file types and naming patterns:
- `validation-report-YYYY-MM-DD.json` -- `scripts/validate-site.py` output
- `links-report-YYYY-MM-DD.json` -- `scripts/check-links.py` output
- `asset-inventory-YYYY-MM-DD.json` -- `scripts/audit-assets.py` output
- `responsive-audit-YYYY-MM-DD.json` -- `scripts/archive/responsive-audit.py` output
- `viewport-qa-YYYY-MM-DD.json` / `viewport-qa-full-YYYY-MM-DD.json` --
  `scripts/archive/viewport-qa.py` / `scripts/run-viewport-qa.py` output
- `lighthouse-YYYY-MM-DD.json` -- Lighthouse CI output (if run)
- `accent-contrast-report.json` -- `scripts/check-accent-contrast.py` output
- `screenshots/` subdirectory -- Playwright failure captures (gitignored at root)

Human-authored audit reports belong in `assets/docs/`, not here.

---

**`assets/css/`**
Stylesheets only. One canonical file: `theme.css`. It is the shared stylesheet
that drives all three brand tiers (GLOBAL, OVERKILL, GLEE, ASKJAMIE) via
scoped selectors. The CSS Scope Map in `replit.md` documents which line ranges
belong to which scope.

- `theme.css` -- the only file that should normally live here
- `theme.css.bak-*` -- pre-reorg safety backups; delete after verifying the
  reorg succeeded (or gitignore them)

No JavaScript, no data files, no images. All filenames must be kebab-case.
Do not add component-level or page-specific CSS files -- extend `theme.css`.

---

**`assets/data/`**
Structured JSON (or YAML) data files consumed at runtime by front-end scripts
or at build time by maintenance scripts. All files here are auto-generated or
machine-maintained -- do not hand-edit files generated by a script.

Expected files:
- `search-index.json` -- rebuilt by `scripts/build-search-index.py`; powers
  the client-side search engine. Regenerate after any content change.
- `sparkle.json` -- single-source data for the "Today's Sparkle" banner;
  managed via `assets/data/sparkle.json`; loaded automatically by `assets/js/app.js` (present on sites that use
  the Sparkle feature).
- `icon-map.json` -- mapping of page/tool slugs to image paths; rebuilt by
  `scripts/audit-assets.py` (present on sites with a tool/GPT icon set).

Audit output and documentation do not belong here.

---

**`assets/downloads/`**
Files offered for direct download by site visitors -- PDFs, ZIPs, exportable
templates, printable guides, prompt protocols. Keep this minimal and intentional.

Expected file types: `.pdf`, `.zip`, `.md` (printable reference docs), `.csv`.
Naming convention: kebab-case with a version slug or date where relevant, e.g.
`okh-prompt-protocol-v1.md`, `brand-guide-2026.pdf`.

Use `.gitkeep` when empty. Remove it when the first real file is added.
Internal tooling assets, scripts, and site images do not belong here.

---

**`assets/docs/`**
Human-authored project documentation: audit reports, design records, planning
artifacts, cross-site sync guides, and theme/style reference documents. All
files here are Markdown (`.md`). Not crawled -- excluded from the search
indexer, validators, and `sitemap.xml` by every HTML-walking script.

Expected naming patterns:
- `audit-topic-YYYY-MM-DD.md` or `AUDIT-TOPIC-YYYY-MM-DD.md` (historical)
- `LIVE_SITE_EVALUATION_YYYY-MM-DD.md` -- full evaluation reports
- `OPEN_TODOS_YYYY-MM-DD.md` -- deferred work and known placeholders
- `og-image-requirements.md`, `image-usage-report.md` -- standing reference docs
- `sister-site-sync.md` -- cross-site sync constant map and checklist
- Theme guides: `gleefully-replit-theme-guide.md`, etc.

May contain sub-folders for organizing related documents (e.g., `sister-site-sync/`
for cross-site coordination files). Machine-generated JSON output belongs in
`assets/audit/`, not here. Superseded docs move to `docs/archive/`.

---

**`assets/img/`**
All site images served directly to browsers via HTML or CSS. Filenames must be
kebab-case with descriptive slugs and dimension/variant suffixes, e.g.
`brand-hero-wide-1536.png`, `sentinel-waiting-square-1024.png`.

Expected file types: PNG (source), WebP (if not yet moved to `assets/img/webp/`).
For hero images, encode orientation and width in the name:
`<brand>-<subject>-<orientation>-<width>.<ext>`

Sub-folders permitted directly under `assets/img/`:
- `favicons/` -- the complete favicon set (see below)
- `library/` -- reusable brand library and source variants (see below)
- `webp/` -- WebP pipeline output (see below)
- `og/` -- Open Graph card images (AskJamie convention; add to siblings as needed)
- `brandguard/` -- AI/design reference brand assets (AskJamie convention)
- `tool-ettes/` -- per-tool-ette hero images (Glee-fully only)
- `toolbox/` -- toolbox hub images (Glee-fully only)

Do not place favicon files, WebP output, or library variants directly in
`assets/img/` -- use the appropriate sub-folder.

---

**`assets/img/favicons/`**
The complete favicon set for the site. Generated once; rarely changed.
Referenced via `<link rel="icon">` tags in every page `<head>`.

Required minimum set:
- `favicon-16x16.png`, `favicon-32x32.png`, `favicon-48x48.png`
- `android-chrome-192x192.png`, `android-chrome-512x512.png`
- `apple-touch-icon.png`
- `favicon.png` (full-resolution source master)
- `favicon.svg` (vector master, if available)
- `favicon.ico` (legacy; may live at repo root instead)

Do not store nav-bar logos or hero images here.

---

**`assets/img/library/`**
Reusable brand image library: unused variants, alternate crops, source assets,
and color-variant images kept for reference or future use. Files here are not
necessarily referenced by any live page -- this is the on-disk brand archive
so assets are not permanently lost.

Expected file types: PNG source files and WebP counterparts, named in kebab-case
by subject and variant. Do not store WebP pipeline output here -- that belongs
in `assets/img/webp/`. Use `.gitkeep` when the library is empty.

---

**`assets/img/webp/`**
WebP-format output of the image conversion pipeline. Generated by
`scripts/archive/convert-hero-webp.py`, `scripts/archive/convert-gpt-icons-webp.py`,
`scripts/archive/png-to-webp.py`, or `scripts/archive/picture-upgrade.py`. Never hand-placed.

Expected file types: `.webp` only. Filenames mirror the source PNG with a
width or size suffix, e.g. `brand-hero-wide-768.webp`,
`gpt-icon-01-careers-retro-stripe-512.webp`. PNG source files stay in
`assets/img/`. Use `.gitkeep` when the pipeline has not yet been run.

---

**`assets/js/`**
JavaScript files served directly to browsers. No build step; files are served
as-is. No TypeScript, no bundled output. Node.js tooling belongs in `scripts/`.

Expected files:
- `app.js` -- the primary shared script: site search, nav toggle, GA4 analytics
  bootstrap, theme toggle, reading progress bar, scroll reveal, sticky TOC.
- `mermaid-init.js` -- Mermaid v13.0.0 ESM initializer; loaded only on pages that
  contain diagrams (`ecosystem/`, `universe/`).
- ~~`sparkle-loader.js`~~ -- **removed 2026-05-28**; logic merged into `app.js`.
  Banner content is now driven by `assets/data/sparkle.json` loaded at runtime by `app.js`.

Do not add vendor libraries here. A pinned, self-hosted library goes in
`assets/vendor/<name>/`, as Mermaid does.

---

**`assets/templates/`**
Structural HTML shell templates for scaffolding new pages. Development
artifacts only -- excluded from the search indexer, validators, and
`sitemap.xml` by every HTML-walking script.

Expected contents:
- `template--<page-type>.html` files, one per page type, using double-dash
  separator. Each carries a comment block listing every `[[TOKEN]]` before
  `<!DOCTYPE html>`.
- `INDEX.md` or `index.md` / `template-index.md` -- documents every template,
  its token list, and the workflow for creating new pages from it.
- `template-system-prompt.md` -- optional AI prompt document for using
  templates (AskJamie convention; adopt on siblings as needed).

Page types currently templated across the family:
homepage, hub, interior-single, tool/lens detail, error, holding/utility,
article, case study, mermaid-diagram, interior-form, project detail.

Finished published pages do not belong here. Images do not belong here.

---

**`docs/`**
Top-level cross-functional documentation directory rendered by GitHub as the
repo's documentation root. Intended for project-level documents that apply
across planning sessions or across multiple repos -- distinct from
`assets/docs/`, which holds per-site audit and evaluation reports.

Expected contents:
- Cross-site coordination docs: sync plans, dispatch notes, search design specs
- Sprint planning summaries and design decision records
- Integration research and tool evaluation documents
- `.gitkeep` placeholder when empty

Keep `docs/` for planning-level content. If a document is purely a site audit
report, it belongs in `assets/docs/` instead.

---

**`docs/archive/`**
Superseded documentation removed from active use but preserved for historical
context. Triage before adding -- if a document has no future reference value,
delete it rather than archiving it.

Expected contents:
- Completed sprint plans and summaries, prefixed `YYYY-MM-DD-`
- Superseded audit reports replaced by newer versions
- Design decision records for concluded decisions
- `.gitkeep` placeholder when empty

---

**`scripts/`**
Python (`.py`) and shell (`.sh`) maintenance, build, audit, and migration
scripts. Node.js QA runners (`.mjs`) also live here. All filenames must be
kebab-case. Scripts are run manually from the command line or invoked from
`post-merge.sh`; they are never served to browsers.

Script categories (last updated 2026-08-23; describes what each script does, by side-effect type). As of 2026-08-30, most of the scripts named below have moved to `scripts/archive/`; see `scripts/README.md` for which ones are still active in `scripts/` itself:

- **Validators / read-only** (exit non-zero on regressions; safe for CI):
  `validate-site.py`, `check-links.py`, `audit-assets.py`,
  `audit-site.py`, `audit-meta-versions.py`, `check-accent-contrast.py`,
  `check-glee-dark-coverage.py`, `check-mtb-version.py`,
  `responsive-audit.py`, `run-viewport-qa.py`,
  `viewport-qa.py`, `site-audit.py`, `sparkle-qa.py`,
  `check-public-headers.py`, `check-workflow-actions.py`, `check-csp.py`,
  `check-search-coverage.py`;
  `responsive-qa.mjs` (Node/Playwright read-only QA runner);
  `post-merge.sh` (integrity check and cache-version synchronization after merges; may update generated cache tokens)
- **Index / feed / report builders** (regenerate data or output files):
  `build-search-index.py`, `generate-sitemap.py`, and `generate-feed.py` are
  active deterministic release-artifact generators;
  `generate-illustrations.py`, `generate-templates.py`, `extract-templates.py`
  are archived reference tools.
- **Idempotent mutators** (safe to re-run; AUTOGEN-marker or presence-check-driven):
  `normalize-head.py`, `inject-jsonld.py`, `inject-breadcrumb.py`,
  `inject-color-scheme-init.py`, `inject-gpt-icon-picture.py`,
  `inject-hero-picture.py`, `inject-keep-exploring.py`,
  `inject-nav-logo-webp.py`, `inject-showcase-footer.py`,
  `inject-showcase-subnav.py`, `inject-toolette-hub.py`,
  `remove-deprecated-meta.py`, `enhance-pages.py`, `modernize-pages.py`,
  `apply-modern-baseline.py`, `reclassify-construction-banners.py`,
  `activate-icons.py`, `add-toolbox-to-footer.py`, `fix-image-performance.py`,
   `add-noreferrer.py`,
  `fix-audit-2026-05-12.py`, `fix-footer-nav-2026-07-20.py`,
  `fix-placeholder-gpt-links.py`, `reorg-theme-css.py`,
  `wire-illustrations.py`, `update-card-srcsets.py`,
  `update-placeholder-dimensions.py`, `picture-upgrade.py`,
  `rename-img-kebab.py`, `cache-bust.py`, `move-orphans-to-library.py`
- **Sync scripts** (read SVG/data sources and patch HTML; safe to re-run):
  `sync-css-version.py`, `sync-theme-css.py`, `sync-image-alt.py`, `sync-portfolio-stats.py`,
  `sync-sparkle-fallback.py`, `sync-social-card.py`
- **Image pipeline** (WebP conversion; skips existing output files):
  `png-to-webp.py`, `convert-hero-webp.py`, `convert-gpt-icons-webp.py`
- **Governance and generation**:
  `push-to-github.py`, `cross-site-sync.py`, `release-mtb.py`,
  `csp.py`, `generate-csp.py`
- **Local development**:
  `serve-site.py` - no-cache local static-site server for Replit and browser QA
- **Retired - exit 1; do not re-run** (one-shot mutators whose
  preconditions no longer hold; re-running would corrupt or double-inject):
  `inject-sparkle-loader.py` (sparkle-loader.js merged into app.js, 2026-05-28)

When adapting a script for a sibling repo, update these per-site constants:
`SITE` / `SITE_ORIGIN`, `GA4_ID`, `EXPECTED_THEME_COLOR`, any hardcoded
localStorage key, and any brand-specific image filename lists.
See `assets/docs/sister-site-sync.md` (AskJamie) for the full constant map.

Scripts that mutate HTML must carry an `<!-- AUTOGEN:<MARKER> -->` comment for
idempotency so re-runs are no-ops on already-processed pages.

Do not place application source code, HTML templates (those go in
`assets/templates/`), or test fixtures here.

## 2.2.1 Per-site directory inventory (Glee-fully Tools)

Current state of shared directories as surveyed 2026-05-29. Use this as the
baseline -- update it here when the inventory changes materially.

| Directory | Current state | Notes |
|---|---|---|
| `assets/audit/` | 21 JSON result files + `screenshots/` subfolder | Most complete audit record; includes viewport QA batch runs |
| `assets/css/` | `theme.css` (142 KB) | Largest of the three; includes GLEE scope |
| `assets/data/` | `search-index.json`, `sparkle.json`, `icon-map.json` | All three data files present |
| `assets/downloads/` | `.gitkeep` only | Add user-facing downloads when available |
| `assets/docs/` | 12 Markdown docs | Includes `gleefully-replit-theme-guide.md`, multiple audit and evaluation reports |
| `assets/img/` | 198+ brand and GPT-icon PNG files + 5 subdirs | Largest image set; includes all tool-ette GPT icon variants |
| `assets/img/favicons/` | 8 files | Full PNG set plus the SVG master |
| `assets/img/library/` | `.gitkeep` only | Populate with reusable brand variants |
| `assets/img/webp/` | 270 WebP files | Fully populated; hero images and all GPT icon variants at 150/300/512/600/1024w |
| `assets/js/` | `app.js` (40 KB), `mermaid-init.js` | `sparkle-loader.js` removed 2026-05-28; logic merged into `app.js` |
| `assets/templates/` | 10 templates + `INDEX.md` | Toolbox-specific types: `template--hub-branch.html`, `template--hub-toolbox.html`, `template--tool-detail.html` |
| `docs/` | `adr/` subfolder with 8 ADRs + `README.md` + `template.md`, `roadmap.md`, and `threat-model.md`; `.gitkeep` | ADR-0008 adds recurring technology-version review on 2026-09-18; planning and security documents live here |
| `docs/archive/` | `.gitkeep` only | Add archived sprint docs here |
| `scripts/` | <!-- STAT:SCRIPTS-PY -->41<!-- /STAT:SCRIPTS-PY --> active Python scripts + <!-- STAT:SCRIPTS-OTHER -->2<!-- /STAT:SCRIPTS-OTHER --> non-Python runners (`responsive-qa.mjs`, `post-merge.sh`); 47 reference-only/retired Python scripts moved to `scripts/archive/` | Updated 2026-10-29; `public_paths.py` shares reverse discovery/link lookup; `theme_failure_contract.py` shares theme failure route and reason constants; `check-pages-validation-retention.py` checks release-evidence retention; `check-foundry-accessibility-report.py` validates the FoundRy evidence contract; `technology-versions.py` inventories versions and checks publisher releases; `sync-universe-map.py` generates the public map after indexing; `sync-theme-css.py` copies the shared stylesheet from OverKill Hill. See `scripts/README.md` for active/archive classification. |

**Glee-fully-specific sub-folders under `assets/img/`:**
- `assets/img/tool-ettes/` -- per-tool-ette hero images (one image per tool-ette
  page, used by `scripts/archive/activate-icons.py`).
- `assets/img/toolbox/` -- toolbox hub section images.

**Glee-fully-specific data files:**
- `assets/data/sparkle.json` -- single-source "Today's Sparkle" banner data
- `assets/data/icon-map.json` -- slug-to-icon-path registry for GPT tool icons

**Glee-fully-specific scripts not on siblings:**
Active: `check-accent-contrast.py`, `check-glee-dark-coverage.py`,
`check-public-headers.py`, `check-workflow-actions.py`, `run-viewport-qa.py`,
`inclusive-accessibility-qa.py`, `public-artifact.py`, `serve-site.py`, `sparkle-qa.py`,
`sync-css-version.py`, `sync-image-alt.py`,
`sync-foundation-files.py`, `sync-portfolio-stats.py`, `sync-social-card.py`,
`sync-sparkle-fallback.py`, `technology-versions.py`.
`activate-icons.py`, `add-toolbox-to-footer.py`, `add-noreferrer.py`,
`convert-gpt-icons-webp.py`, `fix-audit-2026-05-12.py`,
`fix-footer-nav-2026-07-20.py`, `fix-placeholder-gpt-links.py`,
`generate-illustrations.py`, `inject-gpt-icon-picture.py`,
`inject-keep-exploring.py`, `inject-showcase-footer.py`,
`inject-showcase-subnav.py`, `inject-toolette-hub.py`,
`reclassify-construction-banners.py`, `update-card-srcsets.py`, `viewport-qa.py`,
and `wire-illustrations.py` were also Glee-fully-specific but are
reference-only or retired as of 2026-08-30 -- see `scripts/README.md`,
they now live in `scripts/archive/` and are no longer part of the active
toolchain.

**Using `scripts/`:** `scripts/README.md` classifies every script as active,
reference-only, or retired -- only active scripts remain at the top level of
`scripts/`; everything else lives in `scripts/archive/` with the
classification and rationale recorded there. Use `scripts/audit-site.py`
for the canonical site audit, `scripts/validate-site.py` for structural
validation, and `scripts/check-links.py`/`scripts/responsive-qa.mjs` for
link and responsive QA. Do not run an archived script without reading its
header and confirming its target paths still apply -- several were written
for an earlier repo layout or reference sibling-site constants. This
convention was ported from `askjamie/scripts/README.md`; see
`overkill-hill/docs/sxs-infrastructure-audit-2026-08-29.md` for the full
classification evidence.
