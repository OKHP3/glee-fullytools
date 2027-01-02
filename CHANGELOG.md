# Changelog — Glee-fully Tools

All notable changes to this project are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [Unreleased]

- Repaired the page markup on 44 Toolbox pages. On Career Seeker, Present Hoarder, Menu Conductor and Pantry Shopper,
  the whole page had slipped into the tilted hero card and ran off its edge. Illustrations also sit beside the hero
  text again where they had dropped below it.
- Seven links on Spirited Journal and Menu Conductor that went nowhere now open the Tool-ettes they describe, under
  their current names. `scripts/tests/test-page-markup.py` checks for both problems.
- Made dark mode readable on every page. Text was dark on a dark background, or pale on
  a pale panel. The fix is in the shared `theme.css` (OverKill Hill pull request 441).
- Introduced the early Glee-fully Toolbox plugin on `/next-chapter/`, with links from
  the homepage and the Toolbox, and its limits stated beside the install commands.
- Updated the legal page for the retired GPTs and the new plugins and skills.

- Fixed the publish run, which stopped on a font script that only AskJamie pages
  load. Pull requests now stage the public files too, so this shows up before a merge.
- Added the OverKill Hill P³ Discord invite to the Connect list in every footer,
  after YouTube. Glee-fully has its own section in that server.
- Diagrams on the Ecosystem and Universe pages run on Mermaid 13.0.0 and use the
  site's own colors in light and dark. Labels in dark mode are readable again.
- `app.js` and `mermaid-init.js` are now the same files as on OverKill Hill. The weekly sync brings in changes to
  them too, and a test fails when one is edited here.
- `theme.css` is now the same file as on OverKill Hill. The site looks the same, except that a menu taller than the
  window can be scrolled, and at exactly 768 px the mobile menu lists its sub-items. Edit the file in OverKill Hill;
  `scripts/sync-theme-css.py` and a weekly workflow bring changes here.
- Removed every launch link to the retired Custom GPTs and corrected the copy that
  still presented them as available. All 42 Tool-ettes are now Unavailable, each
  page links to `/next-chapter/`, and sibling links point to catalog pages.

- Make LF the default line ending in `.gitattributes`, so a Windows checkout read from Linux no longer shows
  unchanged files as modified. `scripts/tests/test-line-endings.py` checks it. No stored file changes its bytes.
- Added `docs/suite-promise.md` as the authoritative contract for the current
  vision, public-vs-external boundary, inventory vocabulary, Tool-ette
  publication states, owner decisions, and phase completion criteria.
- Reconciled public and maintainer language around active growth and refinement:
  64 production HTML files, 61 indexable pages, 7 branches, 42 Tool-ettes, and
  49 branch/Tool-ette feed entries are now distinct terms.
- Added `docs/adr/0007-canonical-okhp3-site-stack.md` and
  `scripts/check-stack-conformance.py`, enforcing this repository's existing
  stack baseline in CI while preserving optional tooling, operating guidance,
  archives, and audit records. Checker failures cannot report success;
  automatic repairs preserve the Git index. Cross-site migration remains proposed.
- Moved the folder tree, folder descriptions, and folder inventory out of `AGENTS.md`
  into `docs/site-repo-standard.md`, and left a short "where files go" table. The site
  validator reads its script counts from the new page. No rule or page changed.
- Brought `theme.css` level with OverKill Hill (pull requests 453 and 457 there). The
  "Keep exploring" links at the end of each Tool-ette page now show as cards, and pages
  in light mode show this site's own cream background instead of a cool blue-gray.
- Brought `theme.css` and `mermaid-init.js` level with OverKill Hill (pull requests 450,
  461 and 462 there). Nothing changes on this site's pages.

---

## [1.0.0] — 2026-05-29

### Added
- Initial public release of Glee-fully Tools.
- Full static site: homepage, about, contact, legal, search, universe pages.
- Toolbox, showcase, ecosystem, and persona content sections.
- Shared design system via `theme.css` (scope `.glee-main`) synced from
  OverKill Hill P³ canonical stylesheet.
- Client-side search with static JSON index (`assets/data/search-index.json`).
- `scripts/audit-site.py` quality gate.
- `scripts/build-search-index.py` for index regeneration.
- Repository governance files: `AGENTS.md`, `CONTRIBUTING.md`,
  `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`, `ROADMAP.md`.
- `llms.txt` for LLM crawler guidance.
- `humans.txt` for team attribution.
- `robots.txt`, `sitemap.xml`, `site.webmanifest`.
- Full favicon set and Open Graph image set.
- Mermaid.js v11 ESM diagrams with affiliate referral convention.
- GA4 analytics with custom events.
