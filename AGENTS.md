# Agent Guidelines: Glee-fully Tools

This file is the operating constitution for any AI agent working in this repo.
Read it before touching any file. It applies equally to Replit Agent, Copilot,
Claude, and any other AI assistant.

Cross-reference `replit.md` for site-specific architecture, script inventory,
and current audit state. Cross-reference `.agents/agent-skills.md` for site-specific
governance (CSS scope map, script run-order, taxonomy rules, Mermaid referral
invariant).

- Work in small steps. Ask before large refactors.
- Prefer adding tests before changing logic if risk is medium/high.
- Keep changes localized. Avoid touching unrelated files.
- If you need config/secrets, stop and ask. Never invent credentials.
- Summarize what you changed and why at the end.

---

## Project Identity

| Field | Value |
|---|---|
| Suite | Glee-fully |
| Type | Website / Suite Root |
| Status | Active |
| GitHub | https://github.com/OKHP3/Glee-fullyTools |
| Catalog and transition record | [docs/suite-promise.md](docs/suite-promise.md) and [docs/tool-catalog.md](docs/tool-catalog.md), kept here so this repository does not depend on Notion |

**Purpose:** Root website for the Glee-fully personalizable GPT tools suite. Serves as the public hub and entry point for all Glee-fully tool branches.

**Local dev paths:**
- Windows: `C:\Users\jamie\OKH-Local\04_GitHub_Mirrors\glee-fullytools`
- Mac: `/Volumes/OKH-Local/04_GitHub_Mirrors/Glee-fullyTools`

**Related repos:**
- [Glee-fullyTools-FoundRy](https://github.com/OKHP3/Glee-fullyTools-FoundRy): the local workbench where Tools and Tool-ettes start. It also holds the source of the 50 former `glee-fully-gpt*` repositories, which were deleted in November 2026.
- [glee-fully-chai-chasers](https://github.com/OKHP3/glee-fully-chai-chasers): the game shown at `arcade/`. Change the game there, not here.

## Verified repository context (2026-09-04)

This section records the current project understanding from repository evidence.
Update it when the structure, runtime, deployment model, or validation baseline
changes. Historical audit notes elsewhere in the repository retain their original
dates and counts.

### Target and scope

- The target is one Git repository at `/Volumes/OKH-Local/04_GitHub_Mirrors/Glee-fullyTools`.
- No nested Git repositories or separate application roots were found.
- This guide is canonical for agent behavior. `CLAUDE.md` points here. `replit.md`
  and `.agents/agent-skills.md` provide site-specific implementation notes and skills.

### Understanding

- **Confirmed purpose:** This is the public hub for a suite of personalizable
  Custom GPT tools. Visitors browse a seven-branch Toolbox, read tool-ette descriptions, and learn what is replacing the retired GPTs. No page
  links to a GPT.
- **Confirmed user value:** The homepage, README, and Showcase position the suite
  as a warm, approachable way to use domain-specific AI for everyday life, work,
  planning, and personal organization.
- **Current vision and boundary:** Grow a warm, structured public catalog and
  routing hub while preserving one shared design language, the
  trunk-to-branch-to-tool-ette taxonomy, and a coherent visitor path. The public
  hub does not certify the behavior or availability of externally hosted GPTs.
- **Current status:** The site is implemented and deployable as a static website
  in the **active platform transition** phase. It has 62 indexable public
  pages, 7 branch hubs, and 42 Tool-ettes; publication states and the meaning of
  complete are authoritative in `docs/suite-promise.md`.

### Architecture and entry points

- Production content is 65 validator-scoped HTML files: the homepage,
  supporting pages, the Toolbox hub, seven branch pages, 42 tool-ette pages,
  and the site's utility/fallback pages. HTML under `assets/`
  and `.agents/` is development or agent content and is excluded by site tools.
- `assets/css/theme.css` is the shared stylesheet. `app.js` and `mermaid-init.js`
  in `assets/js/` are shared too. Edit all three in OverKill Hill only.
  `scripts/sync-theme-css.py` brings them here, and a test fails when a copy was
  changed locally. `mermaid-init.js` waits until both sites use the same Mermaid
  version. `app.js` names the hash of
  `glee-site-enhancements.js`, so editing that file also needs an `app.js` change
  in OverKill Hill. `assets/js/app.js` provides
  shared browser behavior, including navigation, search, theme handling, and
  reading progress. `mermaid-init.js` is loaded only for the two Mermaid pages.
- Python scripts under `scripts/` maintain pages, indexes, feeds, icons, and QA
  reports. Site content has no framework or application build step.
- `package.json` and `package-lock.json` exist for optional local Lighthouse and
  Puppeteer tooling. They do not define the website runtime or a bundling step.
- Local development uses `python3 scripts/serve-site.py`, which serves port 5000 with
  no-cache headers. `.replit` uses the same port and deploys the repository root
  as a static site. `CNAME` identifies `glee-fully.tools` as the site origin.
- GitHub Actions runs the Python validation workflow on pushes and pull requests
  to `main`. A separate workflow runs Playwright viewport QA on every push and pull
  request to `main`. It deliberately carries no path filter, because the check
  is required by branch protection and path filters would leave
  dependency-only pull requests permanently blocked.

The September 7, 2026 FoundRy feature-page addition brings the current tree to
64 production HTML files and 61 indexable pages. `/foundry/` introduces the
locally run builder with public source; it adds no public application runtime. Earlier dated
validation counts below remain historical.

The September 29, 2026 transition notice adds `/next-chapter/`, bringing the
current inventory to 65 public HTML files and 62 indexed pages. Run
`scripts/sync-transition-notices.py --check` after catalog changes. Its generated
blocks preserve publication states. On December 31, 2026 the remaining GPT
launch links were removed and all 42 Tool-ettes became Unavailable.

### Verified validation baseline

The repository's latest recorded validation passed on 2026-08-29, re-run after
scoping the CSP `img-src` allowlist (see `scripts/csp.py`) and fixing the
dark-mode `theme-color` value (see `scripts/archive/normalize-head.py`) -- both
confirmed clean at 63 production HTML pages, 0 issues, 0 warnings, 0 broken
links, 60 sitemap URLs. The current tree contains 65 production HTML files, 62
sitemap URLs, and 49 Atom feed entries. Re-run these commands after any content
or tooling change to establish a current baseline:

```bash
python3 scripts/validate-site.py
# Expected: 65 files; 0 issues; 0 warnings

python3 scripts/check-links.py
# Expected: 0 broken links and 0 sitemap mismatches; link totals vary by content
```

After HTML content changes, rebuild `assets/data/search-index.json` with
`python3 scripts/build-search-index.py`. Do not hand-edit generated JSON, feed,
or icon-map files. For responsive browser QA, use the workflow or the verified
Playwright runner documented in `replit.md`.

### Known gaps and open questions

- Several dated audit sections in `replit.md` describe earlier page counts and
  earlier CSS line counts. Treat those as historical records, not current state.
- The validator and link checker write reports with fixed 2026-05-03 filenames.
  This is an existing tooling convention and was not changed during this context
  pass.
- It is unknown whether the optional Lighthouse and Puppeteer package metadata is
  still actively maintained. Do not add or upgrade dependencies without owner
  approval.
- Do not infer Tool-ette availability from a passing HTML/link check. Use the
  publication register and state precedence in `docs/suite-promise.md`.

### Governance files added 2026-08-03

The following governance files were created during the 14-skill compliance pass:

- `LIFECYCLE.md` — repository lifecycle state (Active); update when state transitions
- `docs/adr/` — Architecture Decision Records for significant technical decisions;
  see `docs/adr/README.md` for the index. Add new ADRs here for framework, tooling,
  or security decisions.
- `brand-styles/` — Visual brand style registry (okhp3-brand-style-registry format);
  `brand-styles/profiles/glee-fully.yaml` is the active Glee-fully brand profile.
  Do not hand-edit the profile — use the brand-style-registry skill workflow instead.

> **AGENTS.md sync circuit:** [OverKill Hill's `AGENTS.md`](https://github.com/OKHP3/OverKill-Hill/blob/main/AGENTS.md)
> is the primary authority. When this file is silent or ambiguous on any
> governance matter, follow that one. It also lists the sibling repos and how each
> carries the shared rules.
>
> Sections 0, 1, 2.1, 3, 4, and 7 are universal. This file writes them out, but the
> guides do not have to match line for line. Change a universal rule there first,
> then here. Section 2.2.1 (per-site inventory), which is in
> [`docs/site-repo-standard.md`](docs/site-repo-standard.md), and Section 6 (brand
> contract) belong to this site.

---

## Repository Hygiene Standard
**Brand:** Glee-fully Tools (Coral / Cream)
**Body scope class:** `glee-main` (pages set `<body class="glee-main">`)
**Canonical stylesheet:** https://raw.githubusercontent.com/OKHP3/OverKill-Hill/main/assets/css/theme.css
**Version:** 2.5

This section governs how files and folders are named, what structure all sibling
repos share, what counts as detritus, and the brand contract this repo serves.
It exists because AI agents, left alone, will name files inconsistently across
sessions, scatter working artifacts into the repo root, and leave paste-buffer
transcripts in `attached_assets/`. A reader two months later cannot tell what is
real, what is stale, and what was junk from the start. The rules below stop that.

---

### 0. Language Standard: en-US

This project is authored, owned, and maintained by a United States-based creator.
All user-facing content must use United States English (`en-US`).

**Scope:** UI copy, documentation, README content, release notes, comments intended
for human readers, prompts, tooltips, button text, error messages, validation
messages, QA/QC reports, marketing language, and any new code identifiers
authored in this repo.

**Examples of required US-EN spellings:** color, behavior, organization, optimize,
customize, center, analyze, modeling, artifact, visualization, standardization,
initialize, finalize, prioritize, summarize, license (noun), program, catalog,
fulfill, gray, toward, among, while.

**Protected exceptions (do NOT change spelling in):**
- Direct quotations from external sources
- Proper nouns, brand names, product names
- Dependency, package, or library names
- URLs, file names, route names
- API fields, schema keys, existing code identifiers
- Generated lockfiles or external standards

**Identifier rule:** en-US applies to identifiers authored in *new* code.
Renaming *existing* identifiers (variables, functions, types, exported symbols)
is a breaking change and falls under the same renaming policy as files in
Section 1: update every importer in the same commit, run the build and tests
after, and set up a redirect if anything external depends on the old name. Do
not run a blanket find-and-replace across existing identifiers without explicit
instruction.

**Status:** US English compliance is a required QA/QC gate, not a stylistic
preference. Any output failing this standard is a defect.

---

### 1. Naming conventions

#### 1.1 Default: lowercase with hyphens (kebab-case)

Every file and folder name defaults to lowercase letters and digits, with words
separated by single hyphens. Use this for documentation, configuration, assets,
data files, CSS, plain scripts, and folder names.

Examples that are correct:
- `site-tokens.css`
- `design-system.md`
- `brand-conformance-checklist.md`
- `sync-skills.sh`
- `assets/img/brand-sigil.svg`
- `assets/docs/release-plan.md`
- `scripts/build-search-index.py`

Examples that are wrong and must be renamed when discovered:
- `SiteTokens.css` (PascalCase used for a stylesheet)
- `designSystem.md` (camelCase)
- `BrandConformanceChecklist.md` (PascalCase used for a doc)
- `My Document.md` (spaces)

The convention does not change with file extension. A markdown doc and a YAML
workflow and an SVG asset all follow the same rule.

#### 1.2 The full convention by file role

The rule is "kebab-case by default" with three structural exceptions, all
dictated by ecosystem convention rather than preference. The table below is the
complete decision; deviations from it require an explicit reason.

| File role | Convention | Examples |
|---|---|---|
| Documentation (`.md`) | kebab-case | `design-system.md`, `release-plan.md` |
| Stylesheets (`.css`) | kebab-case | `theme.css`, `site-tokens.css` |
| YAML, JSON, TOML data and config | kebab-case | `sync-tokens.yml`, `palette-defaults.json` |
| Plain scripts (`.sh`, `.py`) | kebab-case | `sync-skills.sh`, `build-tokens.py` |
| Assets (SVG, PNG, WebP, etc.) | kebab-case | `brand-sigil.svg`, `og-cover.webp` |
| Folder names | kebab-case | `assets/img/`, `assets/docs/`, `scripts/` |
| Plain TypeScript modules (`.ts` not exporting a hook or component) | kebab-case | `theme-mode.ts`, `chat-store.ts` |
| React hooks (`.ts` exporting `useFoo`) | camelCase matching the hook | `useTheme.ts`, `useDebounce.ts` |
| React components (`.tsx`/`.jsx`) | PascalCase matching the component | `ChatPane.tsx`, `MessageList.tsx` |
| Root governance files | ALL CAPS (ecosystem convention) | `README.md`, `LICENSE`, `CHANGELOG.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `AGENTS.md`, `SKILL.md` |
| Tool-required filenames | Whatever the tool requires | `package.json`, `tsconfig.json`, `vite.config.ts`, `.gitignore`, `.replit`, `.npmrc`, `.prettierrc`, `Makefile`, `CNAME` |
| Web-standard files | Whatever the spec dictates | `humans.txt`, `robots.txt`, `llms.txt`, `404.html`, `_headers`, `favicon.ico`, `site.webmanifest` |

#### 1.3 The "why" behind the three structural exceptions

The three non-kebab cases (PascalCase components, camelCase hooks, ALL CAPS
governance) are not aesthetic choices. They are ecosystem signals.

- PascalCase `.tsx` matches the React component it exports, so the filename and
  the JSX tag read the same: `import Button from './Button'; <Button />`.
  Renaming it to kebab-case breaks tooling assumptions.
- camelCase `useTheme.ts` matches the hook function name. The convention is
  universal in the React ecosystem.
- ALL CAPS root files (LICENSE, README, etc.) trigger special rendering on
  GitHub and are recognized by virtually every tool that scans repos.
  Renaming them costs visibility.

Everything else is kebab-case because it is the most readable choice in URLs,
shell history, and `ls` output, and the broadly accepted default across modern
web ecosystems.

#### 1.4 Code identifiers are separate from filenames

These rules govern filenames and folder names only. Identifiers inside code
follow their language conventions: TypeScript uses `camelCase` for variables
and `PascalCase` for types; CSS custom properties use `--kebab-case`; Python
uses `snake_case`. Do not change identifiers when renaming files.

#### 1.5 Decision tree (when in doubt)

1. Is it a root governance file with a universally expected name (`README`,
   `LICENSE`, `CHANGELOG`, etc.)? Keep the ALL CAPS conventional name.
2. Is it a tool-required filename (`package.json`, `tsconfig.json`, dotfile,
   etc.)? Use whatever the tool requires.
3. Is it a `.tsx`/`.jsx` exporting a React component? Use PascalCase matching
   the component.
4. Is it a `.ts` exporting a React hook (`useFoo`)? Use camelCase matching the
   hook.
5. Otherwise: kebab-case.

#### 1.6 Renaming policy

Renaming a file changes import paths and deployed URLs. When fixing a casing
violation:
- Update every importer in the same change.
- If the file is referenced by a deployed URL, add a redirect or keep a stub
  at the old path until traffic clears.
- Never rename without running the build and tests after.

---

### 2. Where files go

Every OverKill Hill P3 static site repo shares one top-level structure. The full
folder tree, the purpose of each folder, and what this repo's folders hold now
are in [`docs/site-repo-standard.md`](docs/site-repo-standard.md). Read it before
you add a folder or a new kind of file, add or remove a script, or adapt a script
for a sibling site. For everyday edits, this table is enough.

| What you are adding | Where it goes | Rule |
|---|---|---|
| Page | Its own folder, as `index.html` | Written directly as HTML. Rebuild the search index after a content change |
| CSS | `assets/css/theme.css` | The only stylesheet. Do not add page or component files. Edit it in OverKill Hill; `scripts/sync-theme-css.py` brings it here |
| Browser JavaScript | `assets/js/` | Served as is, with no build step. `app.js` and `mermaid-init.js` are edited in OverKill Hill. Node tools go in `scripts/` |
| Third-party library | `assets/vendor/<name>/` | Pinned and self-hosted |
| Site data | `assets/data/` | Do not hand-edit a generated file, such as the search index. Run its script. `sparkle.json` is edited by hand; then run `scripts/sync-sparkle-fallback.py` |
| Image | `assets/img/` | Favicons, `library/`, `tool-ettes/`, `toolbox/`, and `webp/` have their own subfolders. `webp/` holds script output only |
| Visitor download | `assets/downloads/` | Finished files only |
| Page template | `assets/templates/` | `template--<page-type>.html`, never a published page |
| Audit or evaluation report | `assets/docs/` | Markdown written by a person or agent |
| Machine-written QA output | `assets/audit/` | Dated records. Never edited by hand |
| Planning or policy document | `docs/` | Superseded documents move to `docs/archive/` |
| Maintenance script | `scripts/` | Classify it in `scripts/README.md` and `docs/site-repo-standard.md`, and update the count there. Do not run an archived script without reading its header |

Scripts that change HTML must carry an `<!-- AUTOGEN:<MARKER> -->` comment so a
second run changes nothing. Do not remove content folders that are unique to a
site, such as `toolbox/`, `showcase/`, `ecosystem/`, and `persona/` here.

#### 2.1 Folders that must not exist at the repo root

These names are reserved for detritus (see Section 3) and must not be used
as legitimate folders: `_unused/`, `attached_assets/`, `attached-assets/`,
`_drafts/`, `_scratch/`, `_old/`, `tmp/`, `temp/`, `unused/`.

---

### 3. Detritus (what does not belong in version control)

Replit Agent generates working artifacts during a build. Some are useful in
the moment and become noise the next week. The categories below are detritus
by default and must be gitignored, moved to a proper home, or deleted.

#### 3.1 Replit working-buffer artifacts

- **`attached_assets/`**: paste-buffer transcripts and screenshots from Replit
  Agent prompts. Filenames look like `Pasted--<title>-<timestamp>.txt` or
  `image_<timestamp>.png`. Never useful after the session. Always gitignore.
  Delete from history if accidentally committed.
- **`_unused/`**: code Replit moved out of the way during a refactor. Read it
  once to confirm nothing important is stranded, then delete the folder.
- **`attached-assets/`** (hyphen variant) and **`unused/`**: same rules.

#### 3.2 Test and build output

- **`test-results/`**: Playwright run output. Always gitignored. Delete if
  committed.
- **`playwright-report/`**: same.
- **`coverage/`**: same.
- **`build/`**, **`.next/`**, **`.vite/`**: build output. Gitignore.
- **`dist/`**: build output. Gitignore.
- **`node_modules/`**: already gitignored by default; verify.

#### 3.3 IDE and OS junk

- **`.DS_Store`**, **`Thumbs.db`**, **`.idea/`**, **`.vscode/`** (with
  team-specific settings): gitignore unless the project deliberately ships a
  workspace config.

#### 3.4 Stale planning artifacts

- **`_replit/`**: old Replit working notes that may contain genuinely useful
  audits or sprint plans. Triage before deleting: move anything worth keeping
  into `assets/docs/` or `assets/docs/archive/`, delete the rest.

#### 3.5 Duplicated content from sibling repos

When an agent copies a skill or asset from another repo, it sometimes lands in
the wrong repo. If the skill or folder is not actually owned by this app,
remove it.

#### 3.6 Pre-deploy preview directories

Pre-deploy previews of sibling apps copied into this repo are dead weight once
the live URL is deployed. Delete them.

---

### 4. Required `.gitignore` entries

Every OKHP3 repo must include at least the following. Add these where absent.

```
# Replit working-buffer artifacts
attached_assets/
attached-assets/
_unused/
unused/

# Test and build output
test-results/
playwright-report/
coverage/
dist/
build/
.next/
.vite/

# IDE / OS
.DS_Store
Thumbs.db
.idea/

# Node
node_modules/
*.log
```

If a folder in this list is currently tracked, remove it from the index before
committing the `.gitignore` change so it disappears from tracking.

---

### 5. Decrapify command (reusable instruction)

When the repo accumulates working artifacts, paste this message to Replit Agent:

> **Decrapify this repo per the Repository Hygiene Standard in `AGENTS.md`
> Section 5.** Triage, do not just delete. Produce a plan first, then execute
> on confirmation. Cover: `attached_assets/` and any hyphen variant, `_unused/`,
> `test-results/`, `playwright-report/`, `coverage/`, `dist/`, `build/`,
> `_replit/` (triage into `assets/docs/` or `assets/docs/archive/` before
> deleting), any duplicated sibling-repo content, any file or folder violating
> Section 1, and any forbidden folder name from Section 3. Output a plan with
> four sections: A. DELETE / B. GITIGNORE-AND-UNTRACK / C. TRIAGE-THEN-DELETE /
> D. RENAME. Wait for "go" before executing.

---

---

### 6. Brand contract (Glee-fully Tools)

This repo serves the Glee-fully Tools brand.
Canonical reference: https://raw.githubusercontent.com/OKHP3/OverKill-Hill/main/assets/css/theme.css
(scope `.glee-main`)

Glee-fully motif declared values:

| Aspect | Value |
|---|---|
| Body scope class | `glee-main` (pages MUST set `<body class="glee-main">`) |
| Heading font | Fredoka, with Poppins fallback |
| Body font | Open Sans |
| Mono font | JetBrains Mono |
| Page background | cream `#f6f2ee` |
| Card surface | `#fffdfa` |
| Text / ink | charcoal `#2e2b29` |
| Primary accent | coral `#d94f63` |
| Secondary accent | teal `#2d6f7e` |
| Primary button | gradient `linear-gradient(135deg, #d94f63, #d35b2d)` |
| Mermaid line/border | coral `#d94f63` |
| Tone | bright, playful, warm |

**Forbidden in this brand's apps:**
- Rust-orange `#c46a2c` (that is OverKill Hill P3)
- Forge espresso/teal dark palette (that is OverKill Hill P3)
- Alfa Slab One headings (that is OverKill Hill P3)
- Industrial / forge aesthetic, blueprint grids, slab serifs
- Employer or client references, color systems, or examples of any kind

---

### 7. Universal guardrails

These apply in every session, regardless of task:

- No em dashes anywhere (code, comments, copy, commit messages). Use periods
  or restructure the sentence.
- No AI filler in copy or comments: not "seamlessly," "robust," "powerful,"
  "effortlessly," "elevate," "unleash."
- Tailwind v4 only if Tailwind is in use: no `tailwind.config.js` (tokens live
  in CSS via `@theme inline`).
- No new dependencies unless explicitly requested.
- All user-facing content must use US English per the Language Standard in
  Section 0. UK and Commonwealth spellings are defects, not stylistic variants.
- **ROY principle:** ratio of understanding produced to explanation invested.
  Verbosity must earn its space. Prefer punchy standalone lines over prose
  consolidation. Do not pad responses.
- **AutoCAD version:** R10 (locked, not negotiable). Do not reference or suggest
  any other AutoCAD release in this project's documentation or tooling.

---

### 8. US English audit command (reusable instruction)

When the repo accumulates UK or Commonwealth spellings, paste this message to
Replit Agent:

> **Run the US English audit per the Language Standard in `AGENTS.md` Section
> 0.** Produce a QA summary first; execute corrections only after I say "go."
> Cover: UI copy, docs, README, release notes, human-readable comments,
> prompts, tooltips, error and validation messages, and QA/QC reports. Apply
> protected exceptions in Section 0. For existing code identifiers with UK
> spellings, list them as renaming candidates but do not auto-rename without
> confirmation. Output: (1) files scanned, (2) files to change, (3) UK spellings
> found with location, (4) US-EN replacements proposed, (5) protected exceptions
> intentionally left unchanged with reason, (6) identifier renaming candidates
> flagged for separate handling, (7) final confirmation the report itself
> contains no UK spellings. Wait for "go." No em dashes.

## Imported Claude Cowork project instructions
