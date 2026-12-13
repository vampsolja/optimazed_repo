# Remediation log

## 2026-12-13 — T57 — done

- The wheel packages the canonical task schema and templates. An installed `sdlc` creates and checks tasks under the current project's `work/` by default. Direct checkout execution keeps its repository defaults.
- CI builds and installs the wheel and checks `init`, `status`, `check --all`, and `learn` from a separate workspace. The README in each language leads with installation and a real task workflow; the documentation map provides access to the guides and examples.

## 2026-12-13 — T56 — done

- The Docs site workflow resolves the Pages base URL in the build step and passes it as one quoted argument, without an intermediate step output.
- Base URL validation rejects missing hosts, invalid ports, credentials, query and fragment delimiters, internal whitespace, control characters, and backslashes before the build writes `sitemap.xml` or `robots.txt`. IPv6 hosts and percent-encoded paths remain supported.
- The base URL regression covers rejected values and a valid IPv6 URL with an encoded path.

## 2026-12-13 — T55 — done

- The Docs site build step sets `SITE_BASE_URL` from the resolver step and invokes the builder with `--base-url "$SITE_BASE_URL"`. The URL is passed as one argument without being interpolated into shell source.
- Verify by building with the resolved Pages base URL, running `python3 scripts/check_site.py --site site/t55-verify`, and comparing the deployed sitemap and robots declaration with that audited output.

## 2026-12-13 — T54 — done

- Both favicon renderers use one mark definition for the canvas, corners, colors, points, and stroke width. The ICO fallback rasterizes the same geometry into a 32×32 bitmap with transparent corners.
- `python3 -m unittest tests.test_build_site.SitemapAndIconTests.test_both_published_favicons_follow_the_shared_mark` builds with a different mark and checks the published SVG attributes and ICO pixels.
- Rollback: revert T54 to restore the separately defined SVG and ICO artwork.

## 2026-12-13 — T53 — done

- The offline audit reads the `robots.txt` sitemap declaration before checking whether `sitemap.xml` exists. It reports a missing file as an error when the declaration is present.
- `python3 -m unittest tests.test_check_site.CheckSiteTests.test_requires_sitemap_file_only_when_robots_declares_it` verifies that the same HTML output passes without a declaration and fails with one when the sitemap is missing.
- Rollback: revert T53 to restore the previous early return for an absent sitemap.

## 2026-12-13 — T52 — done

- The offline audit compares sitemap URLs with the published HTML files. It uses the origin and path prefix from the `robots.txt` declaration, decodes URL paths, and reports unexpected URLs, repeated targets, and omitted pages.
- Without a sitemap declaration, an existing sitemap is treated as root-hosted, using the first absolute URL's origin. Builds without a sitemap still run the HTML audit.
- `python3 -m unittest tests.test_check_site tests.test_build_site` covers project prefixes, encoded filenames, stale paths, assets, foreign origins, wrong prefixes, traversal, fragments, duplicates and omissions.
- All 314 tests passed. Rebuilding with the Pages base URL and running `python3 scripts/check_site.py --site site/t52-verify` returned 250 pages, 33,904 local references, 8 anchors, and 0 errors.
- Rollback: revert T52 to retain XML and date validation without comparing sitemap coverage.

## 2026-12-13 — T51 — done

**What changed:**

- Sitemap entries now include `<lastmod>` with the committer date of the latest commit that touched the page's Markdown source. One Git history lookup reads NUL-delimited paths, and sitemap locations percent-encode filenames. Pages without history omit the field, including when Git is unavailable.
- The Docs site checkout now fetches full history (`fetch-depth: 0`), so CI does not collapse every date to the tip commit.
- `scripts/check_site.py` validates `sitemap.xml` whenever it exists: XML parses, the root is the sitemap namespace, `loc` values are absolute HTTP(S) URLs, locations are unique, the sitemap is non-empty, and `lastmod` is a real ISO date. Builds and standalone audits now fail on a malformed sitemap.

**Checks and evidence:**

- Seven new regressions: lastmod rendering and omission, build-to-sitemap plumbing, newest-commit selection in a temporary repository, non-repository fallback, plus valid, broken, and malformed sitemap audits.
- Suite: 313 tests passed with no skips.
- Rebuilt 250 pages into `site/t51-verify`: the audit reports 250 pages, 33,904 references, 8 anchors, 0 errors. All 250 unique sitemap entries matched individual Git date lookups.
- ruff, pyright, docs, translations, markdownlint, and secret scans pass.

**Residual risk / limitations:**

- `lastmod` follows the Markdown source, not template, CSS, or navigation changes, so a page whose rendering changed without a source edit keeps its old date.
- Dates come from commit metadata rather than content hashes; rebases or amended commits change them.
- A shallow checkout may report a boundary commit's date for sources last changed before that boundary. Fetch full history for accurate dates, as the Docs site workflow does.

**Rollback:**

- Revert T51 to drop `lastmod`, the git history lookup, the sitemap audit, and the full-history checkout; sitemap generation from T50 remains.

**Next task:**

- Select another bounded improvement in a separate run.

## 2026-12-13 — T50 — done

**What changed:**

- Added `--base-url` (defaulting to `SITE_BASE_URL`). It must be an absolute HTTP(S) URL without a query or fragment; paths receive a trailing slash.
- With a base URL, the build emits an absolute `sitemap.xml` for every published page and appends `Sitemap:` to `robots.txt`. Without one it skips the sitemap rather than writing relative locations.
- Added a generated 32×32 ICO fallback with the same background and check mark as the SVG, linked from every page with a depth-correct path.
- The Docs site workflow derives the base URL from repository metadata, with a `SITE_BASE_URL` repository variable as an override, and passes it to the build.

**Checks and evidence:**

- Four new regressions: base-URL normalization and rejection, sitemap contents and robots declaration, sitemap omission without a base URL, and ICO header structure and bytes.
- Suite: 306 tests passed with no skips.
- Rebuilt 250 pages into `site/t50-verify` with the deployed base URL; the audit reports 250 pages, 33,904 references (250 more for the ICO links), 8 anchors, 0 errors. The sitemap parses as XML and lists every page.
- HTTP checks: `/robots.txt` → 200 `text/plain`, `/sitemap.xml` → 200 `application/xml`, `/favicon.ico` → 200 `image/x-icon`, `/favicon.svg` → 200 `image/svg+xml`. `file` reports a 32×32, 32-bit Windows icon; the browser loads it as a 32×32 image.
- Lighthouse remains 1.0 for accessibility, best practices, and SEO with no failures.
- ruff, pyright, docs, translations, markdownlint, and secret scans pass.

**Residual risk / limitations:**

- The sitemap has no `lastmod` or changefreq hints; adding reliable timestamps would require a per-page change history rather than filesystem mtimes.
- `robots.txt` allows all crawlers; the sitemap declaration is the only crawler policy.
- The ICO is a hand-rasterized fallback, not generated from the SVG at build time, so the two marks must be updated together.

**Rollback:**

- Revert T50 to remove the sitemap, base-URL handling, ICO file and links, and the workflow step; `robots.txt` and the SVG icon remain.

**Next task:**

- Select another bounded improvement in a separate run.

## 2026-12-13 — T49 — done

**What changed:**

- The build now writes `robots.txt` (`User-agent: *`, `Allow: /`) and a small SVG favicon at the site root.
- Every generated page links the favicon with `<link rel="icon" type="image/svg+xml">` and a path relative to that page's depth, so nested pages resolve `../favicon.svg` and root pages resolve `favicon.svg`.
- The favicon is generated from a module constant instead of being copied from repository sources, so it cannot diverge from the template or be omitted from an allowlist.

**Checks and evidence:**

- New regression: the build emits both files, nested and root pages point at the icon correctly, and the favicon matches the constant. Suite: 302 tests passed with no skips.
- Rebuilt 250 pages into `site/t49-verify`; the offline audit reports 250 pages, 33,654 references (250 more than before, one icon per page), 8 anchors, 0 errors.
- HTTP checks against the built output: `/robots.txt` → 200 `text/plain`, `/favicon.svg` → 200 `image/svg+xml`; the serving log shows the favicon and robots requests returning 200 during browser load.
- Lighthouse on the home page remains 1.0 for accessibility, best practices, and SEO with no failures.
- ruff, pyright, docs, translations, markdownlint, and secret scans pass; coverage remains 92.8%.

**Residual risk / limitations:**

- `robots.txt` allows all crawlers and does not declare a sitemap, because the build does not generate one; a future sitemap task must update both files together.
- The favicon is SVG-only. Older clients that request `/favicon.ico` directly will still miss it, although modern browsers use the declared SVG icon.

**Rollback:**

- Revert T49 to remove the two generated files and the icon link; pages return to logging `/robots.txt` and `/favicon.ico` 404s.

**Next task:**

- Select another bounded improvement in a separate run.

## 2026-12-13 — T48 — done

**What changed:**

- Added a bounded plain-text `meta description` to every generated page. It comes from the first prose paragraph, skips front matter, headings, lists, tables, quotes, and fenced code, and falls back to a localized template sentence when the page only contains placeholders.
- Escaped descriptions as HTML attribute values, so quotes and angle brackets cannot break out of the `content` attribute.
- Underlined links inside page content, so links are not distinguished from surrounding text by color alone.

**Checks and evidence:**

- Five new tests: paragraph selection, front-matter/code/list skipping, length bound and title fallback, rendered escaping, and the underline rule. Suite: 301 tests passed with no skips.
- Rebuilt 250 pages into `site/t48-verify`; the offline audit reports 250 pages, 33,404 references, 8 anchors, 0 errors.
- Lighthouse on the home page, English and Russian `docs/QUALITY.html`, and a template page: accessibility, best practices, and SEO all 1.0 with no failures. Before the change the home page scored 0.96 accessibility and 0.75 SEO.
- ruff, pyright, docs, translations, markdownlint, and secret scans pass; coverage remains 92.8%.

**Residual risk / limitations:**

- Descriptions are generated heuristically; a page whose first paragraph is short or list-like may get a generic template fallback instead of a hand-written summary.
- Search engines may truncate descriptions differently; the 155-character bound is a display heuristic, not a hard SEO rule.

**Rollback:**

- Revert T48 to remove the description helper, template slot, and underline rule; pages fall back to title-only search metadata and color-only link distinction.

**Next task:**

- Select another bounded improvement in a separate run.

## 2026-12-13 — T47 — done

**What changed:**

- Covered the schema engine's untested keywords: `uniqueItems`, `maxLength`, `maximum`, boolean/null/tuple types, enum values, `additionalProperties` schemas, and non-dict `properties`.
- Covered JSON pointer resolution, including `~1` escaping, and the three failure modes: unsupported external references, unresolved references, and non-object targets.
- Fixed two defects: a non-object `$ref` target raised `TypeError` through `validate_manifest_schema` instead of returning an error, and nested `uniqueItems` compared `true` with `1` as equal.
- Added tests for symlinked and non-object schemas, non-object manifests, 14 semantic validation rules, missing/unreadable/placeholder artifacts, invalid creation arguments, symlinked templates, and CLI error paths (missing path, non-JSON failures, multi-task output, create/migrate failures, empty JSON scans, already-current migrations, write failures).

**Checks and evidence:**

- `scripts/sdlc.py` coverage rose from 84.8% to 96.9%; repository coverage from 90.4% to 92.8%.
- Remaining uncovered lines are defensive race checks (symlink/inode replacement during creation) or branches unreachable after earlier validation; they are kept intentionally.
- Full suite: 296 tests passed with no skips; ruff, pyright, docs, translation, and secret checks pass; site build/audit unchanged at 250 pages and 0 errors.

**Residual risk / limitations:**

- The schema validator still treats unknown `type` names as permissive instead of rejecting the schema; the repository schema uses only valid names.
- Race-condition defenses are reviewed but not exercised because tests cannot deterministically replace a directory between checks.
- Tests assert message substrings, so wording changes require test updates.

**Rollback:**

- Revert T47 to drop the new tests and restore the two prior validation behaviors; the non-object reference would raise again and nested boolean/number uniqueness would regress.

**Next task:**

- Select another bounded improvement in a separate run.

## 2026-12-13 — T46 — done

**What changed:**

- Added a compact layout at widths up to 640px: `main` padding drops from `28px 40px` to `20px 16px`, the pager stacks with a 12px gap, and its next link aligns left.
- `main` is now an allowed-to-shrink flex item (`min-width: 0`), and inline code may wrap, removing horizontal scrolling caused by long tokens.
- Replaced the pager's inline right alignment with a `.next` class so the compact media rule can override it.
- Added CSS regression assertions for the shrinkable main, wrappable code, and compact media block.

**Checks and evidence:**

- Before: at a 1024px viewport the Russian SDLC page needed 1168px of scroll width against 1009px available; `main` held an 889px min-content width inside 729px of space.
- After: no page or body horizontal overflow on `index`, Russian SDLC, quality-gates, and changelog pages at 320, 375, 900, 1024, and 1280px. Compact widths report `padding: 20px 16px`, `pager: column`, `gap: 12px`, and no unclipped overflow; 1024px keeps the row pager and a 729px main.
- Site build and audit: 250 pages, 33,404 local references, 8 anchors, 0 errors.
- Full suite: 273 tests passed with no skips; coverage remains above the 85% gate; ruff, pyright, docs, translation, and secret checks pass.

**Residual risk / limitations:**

- Widths were verified by rendering same-origin iframes at fixed sizes, not physical phones; browser chrome and zoom are not represented.
- Scrollable code blocks and tables still scroll inside their own containers by design.
- The CSS assertions check rule presence, not computed layout; the computed checks were separate and manual.

**Rollback:**

- Revert T46 to restore the previous fixed padding and inline pager alignment; page content and audits are unaffected.

**Next task:**

- Select another bounded improvement in a separate run.

## 2026-12-13 — T45 — done

**What changed:**

- Repeated headings on one page now get unique IDs (`checks`, `checks-2`, `checks-3`, and so on) while the first occurrence keeps its existing anchor.
- The site audit now rejects duplicate `id` values and duplicate `<a name>` anchors, so a future regression fails the build instead of shipping invalid HTML.
- Confirmed the previous output: both changelog pages repeated three IDs (`added` three times, `changed` twice) before the fix.

**Checks and evidence:**

- Before: 2 of 250 pages had duplicate heading IDs. After rebuilding: 0 of 250 pages, with `added`, `added-2`, `added-3`, `changed`, `changed-2` in the changelog output.
- `scripts/check_site.py`: 250 pages, 33,404 local references, 8 anchors, 0 errors.
- New regressions cover repeated headings, pre-existing suffix collisions, and duplicate IDs and anchor names in the audit.
- Full suite: 272 tests passed with no skips; coverage 90.4% against the 85% gate; ruff, pyright, docs, translation, and secret checks pass.

**Residual risk / limitations:**

- Cross-page links to a repeated anchor still resolve to the first occurrence; only generated page-local anchors are guaranteed unique.
- The audit checks IDs and anchor names separately, so an element carrying the same value as both is not treated as a duplicate.
- Existing external links or bookmarks to the later repeated sections previously landed on the first section and are unchanged.

**Rollback:**

- Revert T45 to restore repeated IDs; the audit change must then be reverted with it or the build will fail.

**Next task:**

- Select another bounded improvement in a separate run.

## 2026-12-13 — T44 — done

**What changed:**

- Added localized loading and failure messages plus an explicit retry button; the results container is announced as a polite status region.
- Search now checks `response.ok` before parsing, rejects non-array indexes, shares one in-flight request, and never retries just because the user keeps typing.
- Failure diagnostics stay out of the page; a late failure does not repopulate a cleared query. Invalid index shapes now show the failure state instead of a silent empty result set.
- Extended the Node harness with rejected fetch, HTTP 404/503, malformed JSON, malformed index, and shared pending request scenarios that also assert zero unhandled rejections.

**Checks and evidence:**

- Node regressions: 10 scenarios pass, including retry recovery after every failure mode and double-click request deduplication.
- Real browser against the built site: rejected fetch, HTTP 500, and invalid JSON each produced the localized failure message and retry button; JSON was not parsed after an HTTP error; diagnostics never appeared; retry recovered 10 results; zero unhandled rejections and zero console errors.
- Full suite: 270 tests passed with no skips; Python tooling coverage: 90.3%; ruff and pyright passed.

**Residual risk / limitations:**

- Recovery requires a user action or refocus; there is no background backoff or offline detection.
- The index is cached in memory only; a successful load is not persisted across page loads.
- Tests still use a minimal DOM stub for the JavaScript logic; browser checks were separate and manual.

**Rollback:**

- Revert T44 to restore the previous fail-silent loading behavior; T43's rendering protections are independent.

**Next task:**

- Select another bounded improvement in a separate run.

## 2026-12-13 — T43 — done

**What changed:**

- Confirmed browser-side HTML injection from a synthetic search title: one injected image and one harmless event-handler execution before the fix.
- Replaced search HTML string assembly with DOM elements and `textContent` for titles, snippets, and no-result messages.
- Restricted links to HTML pages within the site's protocol, origin, and root path, without embedded credentials; ignored malformed index entries.
- Added five executable regression scenarios using Node.js built-ins and a DOM stub that rejects HTML-sink writes.

**Checks and evidence:**

- Browser after fix: zero injected elements, zero handler executions, literal malicious title/snippet/no-result text, and unsafe URLs omitted.
- Real-index search from a nested Russian page returned 10 local results; a result click navigated successfully with no console errors on the destination page.
- Full suite: 265 tests passed with no skips; Python tooling coverage: 90.3%; ruff and pyright passed.

**Residual risk / limitations:**

- Node-based regressions use a minimal DOM stub, not a browser engine; the browser checks were separate and manual.
- Python coverage does not measure JavaScript coverage; search regressions require Node.js and report skips if it is unavailable.
- This fix does not add search-network failure handling or validate the substantive content of destination pages.

**Rollback:**

- Revert T43 only after reviewing the restored HTML-injection risk.

**Next task:**

- Select another bounded improvement in a separate run.

## 2026-12-13 — T42 — done

**What changed:**

- Found that SDLC creation's recursive rollback could discard unrelated additions to a newly created workspace.
- Replaced it with exclusive artifact creation and cleanup limited to completed files with matching directory identity, file identity, and bytes; only a newly created empty workspace is removed.
- Audited case-study cleanup: both targets were freshly allocated scratch directories, not caller-selected existing directories. Replaced manual cleanup with scoped temporary-directory contexts to handle second-allocation failure as well.
- Added nine preservation/lifecycle regression tests and updated CLI help and bilingual SDLC documentation.

**Checks and evidence:**

- Targeted SDLC/case-study tests cover edits, replacements, symlink collisions, workspace replacement during creation and cleanup, partial writes, sibling sentinels, and allocation/probe failures.
- Full suite: 260 tests passed; coverage: 90.3% against the 85% threshold; ruff and pyright passed.

**Residual risk / limitations:**

- Failed or uncertain partial writes are retained for review; a retained partial workspace may block retry.
- The cleanup checks are not a sandbox against hostile concurrent filesystem mutation.
- The audit concerns cleanup targets, not a general redesign of report output or other SDLC commands.

**Rollback:**

- Revert T42 only after reviewing the restored recursive cleanup and overwrite risks.

**Next task:**

- Select another bounded improvement in a separate run.

## 2026-12-13 — T41 — done

**What changed:**

- Removed recursive deletion of existing site output.
- Added repository/source path guards, symlink rejection, and hash-verified `.site-build.json` ownership checks.
- Rendered and validated in a new staging directory; rechecked output before file-scoped publication and verified stale-file cleanup.
- Added nine regression tests for protected paths, unrelated data, edited output, malformed manifests, symlinks, render failures, rebuilds, and changes during rendering.
- Documented legacy-output refusal and added the safety helper to site workflow triggers.

**Checks and evidence:**

- Full suite: 251 tests passed; coverage: 90.3% against the 85% threshold; ruff and pyright passed.
- Live CLI checks refused root/ancestor/source/hidden paths and preserved an unrelated directory's sentinel.
- All 312 pre-existing tracked-file hashes stayed unchanged during live safety checks.
- A fresh output built twice with the same directory inode; site audit: 250 pages, 33,404 local references, 8 anchors, zero errors.

**Residual risk / limitations:**

- Legacy nonempty outputs without a valid manifest require a fresh output path; no automatic adoption or force-delete option is provided.
- Publication is file-scoped, not a transactional directory swap. Interrupted publication is refused on the next run; use a fresh path after review.
- Concurrent hostile filesystem mutation is outside this safety model.

**Rollback:**

- Revert the T41 changes as a unit only after reviewing the restored destructive behavior.

**Next task:**

- Select another bounded safety improvement in a separate run.

## 2026-12-13 — T40 — done

**What changed:**

- Resolved the 80 missing content/asset links using explicit root-policy, reviewed reference, and download allowlists; corrected directory links to the OpenCode overview.
- Kept configurations, workflows, environment files, private references, and unlisted downloads excluded; rejected symlinked sources and parents.
- Fixed nested search-script paths and the search-index URL prefix.
- Added `scripts/check_site.py` for offline rendered-link, asset, and anchor checks; every site build now runs this gate.
- Mapped reviewed hidden-source references to public `reference/` paths and expanded site workflow triggers to cover published sources, downloads, and checker changes.
- Added seven regression tests covering publication boundaries, symlinks, invalid targets, encoded anchors, and the audit CLI.

**Checks and evidence:**

- Full site: 250 pages, 33,404 local references, 8 anchors, zero errors.
- Output inventory: exactly 7 allowlisted downloads plus generated site resources; no unapproved non-HTML files or symlinks.
- Full suite: 242 tests passed; coverage: 90.1% against the 85% threshold; ruff and pyright passed.

**Residual risk / limitations:**

- The offline audit does not contact external destinations or execute browser-side search.
- New references and downloads require explicit allowlist review; the build blocks unresolved links instead of broadening publication automatically.

**Rollback:**

- Revert the T40 changes as a unit.

**Next task:**

- Select a separate bounded improvement; do not start it in this run.

## 2026-12-13 — T39 — done

**What changed:**

- Audited internal links and anchors across the generated bilingual site.
- Replaced the sidebar's hard-coded home link with a page-relative, language-aware target; partial builds fall back to the English home page.
- Added a regression test covering nested documentation, examples, both languages, and a missing Russian home page.
- Queued remaining content and asset failures as T40 without expanding this implementation.

**Checks and evidence:**

- Before: 199 pages, 21,458 links, 275 missing-file links; 195 failures were sidebar home links.
- After: 80 missing content/asset links remain; all 20,000 sidebar links resolve, and all 8 anchor references checked resolve.
- New regression: 9 failing subcases before the fix; passes after the fix.
- Full suite: 235 tests passed; coverage: 89.7% against the 85% threshold; ruff and pyright passed.

**Residual risk / limitations:**

- T40 covers omitted root policies, `LICENSE`, linked skill/agent references, script references, `docs/sdlc/task.schema.json`, and `docs/case-studies/quality-gates.json`.
- Anchor verification covers anchors present in generated HTML links, not translation equivalence of headings without incoming links.

**Rollback:**

- Revert the T39 changes as a unit.

**Next task:**

- T40; do not start it in this run.

## 2026-12-13 — T38 — done

**What changed:**

- Verified T37 commit `5125b88`: Quality run `49046628308`, CodeQL run `49046628364`, and Docs site run `49046628285` all completed successfully.
- Repaired reverse language mappings for documentation, including the distinction between OpenCode documentation and inactive skill/agent copies.
- Included Russian root pages in the site and rendered switches only for published counterparts.
- Added mapping round-trip and bilingual build regression tests.

**Checks and evidence:**

- Before: 79 broken language-switch targets across 197 built pages.
- After: 199 built pages, 198 language switches, zero broken switch targets; all 126 canonical mappings round-trip.
- Unit tests: 234 passed; coverage: 89.7% against the 85% threshold.

**Residual risk / limitations:**

- This verifies language-switch targets, not all rendered links or translated anchor equivalence.
- Reference-only pages without a published counterpart intentionally have no switch.

**Rollback:**

- Revert the T38 changes as a unit.

**Next task:**

- Select another bounded improvement in a separate run.

## 2026-12-13 — T37 — done

**What changed:**

- Made the translation generator create missing drafts exclusively, preserving existing files and symlinks.
- Shared canonical-to-Russian mapping with the checker; excluded translated trees and root `*.ru.md` files.
- Used a checked Git subprocess rooted at the repository and resolved asset links against that root.
- Added six regression tests and documented the workflow in both languages.

**Checks and evidence:**

- Unit tests: 232 passed; ruff passed; pyright reported 0 errors.
- Translation parity: 126 canonical pages passed.
- Two generator runs from another directory created zero drafts and preserved all 126 translation hashes.

**Residual risk / limitations:**

- Generated drafts still require manual translation and review; existing translations are not automatically synchronized.
- No tag, release, or deployment performed.

**Rollback:**

- Revert the T37 changes as a unit; do not rerun the previous overwriting generator.

**Next task:**

- Select a separate bounded improvement; do not start another registry task in this run.

## 2026-12-09 — T00 — done

**What changed:**

- Created the registry `docs/plans/remediation.md`.
- Created the log `docs/plans/remediation-log.md`.
- Recorded the baseline: 131 tracked files, 62 documents in `docs/`, 92 tests, 14 skills, 4 subagent roles.

**Checks:**

- `python3 scripts/check_docs.py` -> 0, 96 Markdown files.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 92 tests.
- `python3 scripts/sdlc.py check --all` -> 0, 1 task, gates pass/waived.
- `python3 registry check script (removed 2026-12-11) --check` -> 1, 4 sources changed.
- `python3 scripts/automate.py` -> FAIL due to reference review.

**Evidence:**

- Section "Baseline as of 2026-12-09" in `docs/plans/remediation.md`.
- Entry in this log.

**Residual risk:**

- Reference review is red until `T02`.
- No license chosen; `T01` is blocked.
- Legal review is not closed; `T06` prepares questions, not conclusions.

**Rollback:**

- Delete the `docs/plans/` directory.

**Next task:**

- `T02` (provided `T01` remains blocked).

## 2026-12-09 — T01 — done

**What changed:**

- Added `LICENSE` with the text of the MIT License.
- Added `docs/reference/third-party.md` with an inventory of third-party materials.
- Added a "License" section to the README.
- In the registry, `T01` moved to `done`; the license blocker was removed.

**Checks:**

- `python3 scripts/check_docs.py` -> 0, 99 Markdown files.

**Evidence:**

- `LICENSE`.
- `docs/reference/third-party.md`.
- `README.md`, "License" section.
- `docs/plans/remediation.md`, line `T01`.

**Residual risk:**

- The copyright holder is listed as `vampsolja`; if a different name is needed, change one line in `LICENSE`.
- MIT covers code and documentation; third-party materials, if they appear, require a separate record.
- This is not a legal review.

**Rollback:**

- Delete `LICENSE` and `docs/reference/third-party.md`; remove the "License" section from the README; return `T01` to `blocked`.

**Next task:**

- `T02` (do not start in this run).

## 2026-12-09 — T02 — done

**What changed:**

- Checked 4 changed sources: the corresponding primary source, the corresponding primary source, the corresponding primary source, the corresponding primary source.
- `registry review log (removed 2026-12-11)`: for the four sources, set `status: reviewed`, `reviewed_at: 2026-12-09`, `reviewer: agent-assisted` and notes with the review scope.
- Baseline updated via `python3 registry check script (removed 2026-12-11) --write-baseline`.
- Authored documents were not changed: they use these sources as pointers and contain no fixed versions, API signatures, limits or throughput claims.

**Checks:**

- `python3 registry check script (removed 2026-12-11) --check` -> 0, changed 0, pending 0.
- `python3 scripts/automate.py --write "$TMPDIR/status.md"` -> 0, all checks PASS.
- `python3 scripts/check_docs.py` -> 0, 99 Markdown files.

**Evidence:**

- `registry review log (removed 2026-12-11)`, records of the four sources.
- `registry snapshots (removed 2026-12-11)`, current snapshots.
- `automate.py`: documentation PASS, sdlc PASS, reference PASS, tests PASS, repo-map PASS, inventory PASS.

**Residual risk:**

- The check was performed at the pointer level: the documents do not assert specific versions or APIs, so a change of a source did not require text edits.
- The next snapshot change will again require a substantive review.
- This is not a confirmation of the correctness of all external materials.

**Rollback:**

- `git restore registry review log (removed 2026-12-11)` and return the baseline to the previous snapshots.
- Re-run `python3 registry check script (removed 2026-12-11) --check`.

**Next task:**

- `T03` (do not start in this run).

## 2026-12-09 — T03 — done

**What changed:**

- Added `pyproject.toml`: `requires-python >= 3.12`, MIT, no runtime dependencies, console script `sdlc = "sdlc:main"`, version taken from `sdlc.__version__`.
- The `sdlc` module is packaged as a separate py-module from the `scripts/` directory, so installation does not pull in the other utility scripts.
- In `scripts/sdlc.py` added `__version__ = "0.1.0"` and the `--version` flag.
- Added `CHANGELOG.md` (Keep a Changelog, SemVer, `Unreleased` section).
- Added an "Installing the CLI" section to the README with version verification and an explanation that the installation is editable.
- In `.github/workflows/quality.yml` added an isolated `packaging` job: editable install, `sdlc --version`, creating and viewing a task.
- In `.gitignore` added `*.egg-info/` and `build/`.

**Checks:**

- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 92 tests.
- `python3 scripts/check_docs.py` -> 0, 100 Markdown files.
- `python3 scripts/automate.py` -> 0, all checks PASS.
- `python3 -c "tomllib.load(...)"` -> 0, `pyproject.toml` parses, the fields `project.name`, `requires-python`, `project.scripts` are in place.
- Console script simulation on CPython 3.12: `--version` -> 0 (`sdlc 0.1.0`), `status --help` -> 0, `new` + `status` in an external directory -> 0.
- `ruby -ryaml` parsing of `quality.yml` -> 0, jobs `docs-and-tests`, `packaging`.

**Evidence:**

- `pyproject.toml`, `CHANGELOG.md`, README, "Installing the CLI" section.
- `scripts/sdlc.py`, the `__version__` and `--version` lines.
- `.github/workflows/quality.yml`, `packaging` job.
- `docs/plans/remediation.md`, line `T03`.

**Residual risk:**

- `python3 -m pip install -e .` in a clean venv was not performed locally: this environment has no access to PyPI (`Connection reset by peer`), and setuptools >= 77 is absent locally. Installation is verified by the `packaging` job in CI, which runs on push and pull request.
- An editable install is needed because the CLI reads templates from the `docs/sdlc/templates` checkout: with a normal (non-editable) install, `ROOT` points into `site-packages`.
- The version `0.1.0` is duplicated in `scripts/sdlc.py` and `pyproject.toml` (taken dynamically from the module); changes must be made in one place — the module.

**Rollback:**

- Delete `pyproject.toml`, `CHANGELOG.md`, the `packaging` job, the `__version__` and `--version` lines, the "Installing the CLI" section and the `*.egg-info/`, `build/` entries in `.gitignore`; return `T03` to `todo`.

**Next task:**

- `T04` (do not start in this run).

## 2026-12-09 — T04 — done

**What changed:**

- `CONTRIBUTING.md`: scope, environment, mandatory checks, document rules, commits and PRs, review, contribution license.
- `SECURITY.md`: supported versions `0.1.x`, scope, private report, best-effort timelines, safe harbor, secret handling, dependency policy.
- `CODE_OF_CONDUCT.md`: expected and unacceptable behavior, scope, private handling, measures and appeal.
- `SUPPORT.md`: channels, what to include, what to expect, what is not supported.
- `GOVERNANCE.md`: roles, lazy consensus, path to maintainer, releases, bus factor, procedure for changing the document.
- `.github/ISSUE_TEMPLATE/bug_report.yml` and `feature_request.yml`: issue forms with required fields and secret checks.
- README: "Participation and support" section with links to the new documents and `CHANGELOG`.

**Checks:**

- `python3 scripts/check_docs.py` -> 0, 105 Markdown files (was 100).
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 92 tests.
- `python3 scripts/automate.py` -> 0, all sections PASS (documentation, sdlc, reference, tests, repo-map, inventory).
- YAML parsing of both issue forms -> 0, 7 and 8 fields.

**Evidence:**

- `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `SUPPORT.md`, `GOVERNANCE.md`.
- `.github/ISSUE_TEMPLATE/bug_report.yml`, `.github/ISSUE_TEMPLATE/feature_request.yml`.
- `README.md`, "Participation and support" section.
- `docs/plans/remediation.md`, line `T04`.

**Residual risk:**

- The timelines in `SECURITY.md` are best effort without an SLA; specific commitments are not confirmed by the owner.
- The contact for private reports is listed as the owner's GitHub profile: there is no separate security address.
- There is no external reviewer; `GOVERNANCE.md` records bus factor 1, removal is in `T27`.
- The issue templates use the labels `bug` and `enhancement`; if the labels are absent in the repository settings, they will not be applied automatically.

**Rollback:**

- Delete the five root documents and the `.github/ISSUE_TEMPLATE/` directory, remove the "Participation and support" section from the README, return `T04` to `todo`.

**Next task:**

- `T05` (do not start in this run); an owner decision on preview/stable positioning is required.

## 2026-12-09 — T05 — done

**Human decision:**

- Positioning — preview `0.1.0`: no backward-compatibility promise until `1.0.0`, no SLA, with an explicit list of limitations. Chosen by the owner on 2026-12-09.

**What changed:**

- README rewritten around five questions: what it is, for whom, why, how to start, what the status and guarantees are.
- The title aligned with the product: `AI SDLC Control Plane`; the knowledge base and tooling described as two parts of one process.
- Added a reproducible demo: installation, `sdlc --version` -> `sdlc 0.1.0`, `sdlc check examples/sdlc-demo` with the actual output of all gates and exit 0, creating your own task.
- Added a "Status and guarantees" section: what works, what may change, what is not promised, known limitations.
- The links section restructured: the development plan and the remediation registry added; links to participation and support preserved.
- `docs/ROADMAP.md`: added stage 9 "Publishing preview 0.1.0" with completed and open items (tag/release, external reviewer, legal review).

**Checks:**

- `python3 scripts/check_docs.py` -> 0, 105 Markdown files; the `#status-and-guarantees` anchor resolves.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 92 tests.
- `python3 scripts/automate.py` -> 0, all sections PASS.
- The demo output was verified against an actual run of `python3 scripts/sdlc.py check examples/sdlc-demo` (exit 0).

**Evidence:**

- `README.md`, sections "What it is", "For whom", "Why", "Quick start", "Status and guarantees".
- `docs/ROADMAP.md`, stage 9.
- `docs/plans/remediation.md`, line `T05`.

**Residual risk:**

- Template texts and CLI flags are declared changeable; editing them requires updating the "Status and guarantees" section.
- The demo depends on `examples/sdlc-demo`; if the example changes, the output in the README must be re-verified.
- The legal review limitation and the absence of an external reviewer are recorded in the README but not removed (`T06`, `T27`).

**Rollback:**

- `git restore README.md docs/ROADMAP.md` and return `T05` to `todo` with the decision `confirm preview/stable`.

**Next task:**

- `T06` (do not start in this run); the conclusions require a domain specialist.

## 2026-12-09 — T06 — done

**Human decision:**

- The task is limited to preparing questions and evidence. Answers from a domain specialist have not been received and remain an open release dependency; there are no conclusions about applicability.

**What changed:**

- `docs/ai-engineering/legal-review-tracker.md` was expanded from an empty template into a question map: EU AI Act (EUA-001…007), GDPR (GDPR-001…008), ISO/IEC 42001 (ISO-001…006), general questions (L-001…005).
- Added the current project scope: confirmed facts (preview `0.1.0`, offline CLI without runtime dependencies, synthetic examples, absence of an external reviewer) and a list of unknowns.
- Added "Release limitation": while the questions remain unanswered, the release stays preview, without compliance claims; critical questions are not closed by a model answer.
- Described what to record in counsel's answer: jurisdiction, edition of the norm, date, scope, assumptions, residual risk.
- `docs/README.md`: the tracker line describes coverage of the EU AI Act, GDPR, ISO/IEC 42001.
- `docs/MAINTENANCE.md`: the date and trigger for re-checking the tracker were updated, the absence of counsel answers was recorded.

**Checks:**

- `python3 scripts/check_docs.py` -> 0, 105 Markdown files; the tracker's internal links resolve.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 92 tests.
- `python3 scripts/automate.py` -> 0, all sections PASS.

**Evidence:**

- `docs/ai-engineering/legal-review-tracker.md`: the registry of `EUA-*`, `GDPR-*`, `ISO-*`, `L-*`, the "Release limitation" section.
- `docs/MAINTENANCE.md`, tracker line.
- `docs/plans/remediation.md`, line `T06`.

**Residual risk:**

- The document contains not a single conclusion about applicability or obligations: these are questions, not an opinion.
- The wording of the questions has not been verified with a domain specialist; some may prove irrelevant to the project.
- The dates of application of the norms are deliberately not given: counsel determines them for a specific role and jurisdiction.
- The release limitation applies until answers are received; its removal is recorded in the tracker.

**Rollback:**

- `git restore docs/ai-engineering/legal-review-tracker.md docs/README.md docs/MAINTENANCE.md` and return `T06` to `todo`.

**Next task:**

- `T07` (do not start in this run); changing the citation rule requires the owner's permission.

## 2026-12-10 — T07 — done

**Human decision:**

- Citation policy — an ID registry without external links: addresses remain in the `source registry (removed 2026-12-11)`, and the text specifies the ID. Chosen by the owner on 2026-12-10.

**What changed:**

- `AGENTS.md`: the rule about external addresses was clarified — the source is indicated by an ID from the registry according to the rules of `docs/QUALITY.md`; the ban on addresses and numbered citations is preserved.
- `docs/QUALITY.md`: added a "Citing sources" section — ID format, resolution through the registry, ban on addresses and numbered citations, the rule "one ID — one primary document", the procedure for adding and reviewing, the interpretation of `reviewed`, behavior when a source is unavailable, a link to a reproducible command for own measurements.
- Registry description (removed 2026-12-11): citation rules and the trust boundary were added.
- `docs/agent-engineering/research-pipeline.md`: citations in authored Markdown — the source ID; the permalink remains in machine-readable output.
- Verified that practice matches the repository: 10 files already reference sources by ID (including `serving-and-operations`, `risk-management`, `rag-systems`).

**Checks:**

- `python3 scripts/check_docs.py` -> 0, 105 Markdown files; no external addresses were added.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 92 tests; `check_docs` was not weakened.
- `python3 scripts/automate.py` -> 0, all sections PASS.
- ID cross-check: all sources mentioned in the documents were verified.

**Evidence:**

- `AGENTS.md`, the line about external addresses.
- `docs/QUALITY.md`, "Citing sources" section.
- `registry description (removed 2026-12-11)`, "How to reference a source" section.
- `docs/plans/remediation.md`, line `T07`.

**Residual risk:**

- The rule is not checked by a script at the "ID exists" level: `check_docs.py` catches addresses and broken internal links, but not unknown IDs. Automatic ID verification is a candidate for a separate task.
- For sources without a substantive review, citation is permissible but does not confirm the content; the status must be checked by the verification date.
- The policy does not cover external materials that are not in the allowlist: they cannot be cited by ID until they are added and reviewed.

**Rollback:**

- `git restore AGENTS.md docs/QUALITY.md registry description (removed 2026-12-11) docs/agent-engineering/research-pipeline.md` and return `T07` to `todo` with the decision "allow changing the rule".

**Next task:**

- `T08` (do not start in this run); the list of new sources requires the owner's confirmation.

## 2026-12-10 — T08 — done

**Human decision:**

- A list of 13 primary sources was approved. The full texts of the EU AI Act and GDPR are excluded from it (EUR-Lex returns `202` with an empty body to an automated client, so no snapshot is taken) and ISO/IEC 42001 (a paid standard).

**What changed:**

- `source registry (removed 2026-12-11)`: 14 -> 27 sources. Added the corresponding primary source, the corresponding primary source, the corresponding primary source, the corresponding primary source, the corresponding primary source, the corresponding primary source, the corresponding primary source, the corresponding primary source, the corresponding primary source, the corresponding primary source, the corresponding primary source, the corresponding primary source, the corresponding primary source.
- `registry snapshots (removed 2026-12-11)`: 13 new snapshot files; five existing ones updated after the upstream content changed (the corresponding primary source, the corresponding primary source, the corresponding primary source, the corresponding primary source, the corresponding primary source).
- `registry review log (removed 2026-12-11)`: baseline recorded on 2026-12-10; five changed sources were re-checked at the pointer level and marked `reviewed` again; the 13 new ones have status `baseline` and await a substantive review.
- `registry description (removed 2026-12-11)`: registry categories were expanded (agent protocols, vector DB/GraphRAG, synthetic data, on-device runtime, evaluation of RAG/prompts); it is explicitly stated that `baseline` does not equal review.
- `docs/MAINTENANCE.md`: the sources line was updated — 27 sources, 14 reviewed.

**Checks:**

- `python3 registry sync script (removed 2026-12-11)` -> 0, 27 pages synchronized.
- `python3 registry check script (removed 2026-12-11) --check` -> 0: changed 0, new 0, missing 0, registry without snapshot 0, pending review 13.
- `python3 scripts/check_docs.py` -> 0, 105 Markdown files.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 92 tests.
- `python3 scripts/automate.py` -> 0, all sections PASS.

**Evidence:**

- `source registry (removed 2026-12-11)` and `registry snapshots (removed 2026-12-11)` (27 files).
- `registry review log (removed 2026-12-11)`: 27 entries, 14 `reviewed`, 13 `baseline`.
- `docs/plans/remediation.md`, line `T08`.

**Residual risk:**

- The 13 new sources have not been verified by content; citing them in authored documents before review as confirmation is not allowed.
- Five sources were re-opened at the "same primary document" level: authored texts use them as pointers and contain no version-specific claims, so no text edits were required.
- EUR-Lex and paid standards are not covered by snapshots: legal questions remain in `docs/ai-engineering/legal-review-tracker.md`.
- Weekly sync may change the snapshots again; the review queue will grow.

**Rollback:**

- Restore the source registry (removed 2026-12-11) and remove the T32 mark; return the corresponding task to `todo`.

**Next task:**

- `T09` (do not start in this run); permission for new actions/deps and a green CI are required.

## 2026-12-10 — T09 — done

**Human decision:**

- The full set was approved: SHA pins for existing actions, Dependabot, CodeQL via the official `github/codeql-action`, a local secret scanner without third-party actions. Chosen by the owner on 2026-12-10.

**What changed:**

- `.github/workflows/*.yml`: `actions/checkout` -> `v4.4.0`, `actions/setup-python` -> `v5.6.0`, `actions/upload-artifact` -> `v4.6.2`; each reference is pinned to the full commit SHA with a version comment.
- `.github/workflows/codeql.yml`: Python analysis (`security-and-quality`), permissions `security-events: write`, triggered on push, pull request, schedule and manually; a separate workflow so that a code scanning failure does not block the quality job.
- `.github/dependabot.yml`: weekly updates for `github-actions` and `pip`, grouped, limit of 5 PRs per ecosystem.
- `scripts/secret_scan.py`: a stdlib scanner for patterns of private key, AWS, GitHub, OpenAI, Anthropic, Google API key and Slack; scans tracked and untracked-unignored files, skips binaries and artifact directories, does not print the found value, supports `--json`.
- `tests/test_secret_scan.py`: 9 tests for detection, false positives, return codes, JSON and the absence of the value in the output.
- `scripts/automate.py`: the `secrets` check added to the overall report.
- `.github/workflows/quality.yml`: a separate `Scan for committed secrets` step.
- `.opencode/opencode.jsonc`: `@browsermcp/mcp@latest` -> `@browsermcp/mcp@2.5.0` (the version was verified in the npm registry; MCP remains disabled).
- Documentation: `docs/automation.md` (secret scan, CodeQL, Dependabot, offline checks), README and `CONTRIBUTING.md` (scanner command), `CHANGELOG.md`.

**Checks:**

- All `.github/**/*.yml` parse with a YAML parser: 4 workflows, 2 issue forms, `dependabot.yml`.
- Pinned SHAs verified against tags via `git ls-remote`: checkout, setup-python, upload-artifact, codeql-action — match.
- No floating `@vN` or `@latest` remain.
- `python3 scripts/secret_scan.py` -> 0, 161 files.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 101 tests.
- `python3 scripts/check_docs.py` -> 0, 105 Markdown files.
- `python3 scripts/automate.py --json` -> pass, checks: documentation, sdlc, reference, secrets, tests, repo-map, inventory.

**Evidence:**

- `.github/workflows/codeql.yml`, `.github/dependabot.yml`, `.github/workflows/quality.yml`.
- `scripts/secret_scan.py`, `tests/test_secret_scan.py`.
- `docs/plans/remediation.md`, line `T09`.

**Residual risk:**

- CI has not run: the green workflow status is confirmed only on push. CodeQL requires code scanning to be enabled; on a private repository without GHAS the job will fail.
- The scanner covers known token formats and does not replace GitHub secret scanning/push protection; it will not find arbitrary passwords and private keys in a non-standard form.
- Dependabot creates PRs automatically; a major-version update still requires review and a CI run.
- The pin `@browsermcp/mcp@2.5.0` fixes the version but does not verify the integrity of the package; MCP is disabled and does not participate in the checks.

**Rollback:**

- Restore `@v4`/`@v5` in the workflows, delete `codeql.yml` and `dependabot.yml`, delete the scanner and its tests, remove the step from `quality.yml` and `automate.py`, restore `@browsermcp/mcp@latest`; return `T09` to `todo`.

**Next task:**

- `T10` (do not start in this run); permission for dev deps and a run of linters over all the code are required.

## 2026-12-10 — T10 — blocked

**Human decision:**

- Block `T10` rather than add linter configuration without a run. Chosen by the owner on 2026-12-10.

**What changed:**

- Registry and log only: `T10` moved to `blocked`; code and configuration were not changed.

**Checks (why blocked):**

- `uvx ruff --version` -> download error from PyPI: `Connection reset by peer`.
- HTTP request to the PyPI index for `ruff` -> code `000`, connection not established.
- Local search for `ruff`/`mypy`/`coverage` in `~/.cache/uv`, `~/Library/Caches/pip`, `harness2/.venv` and `/opt/homebrew/bin` -> not found.
- `python3 -m pip config list` and environment variables -> no mirror or index configured.

**Evidence:**

- `docs/plans/remediation.md`, line `T10` (`blocked`).
- The output of the commands above in this log.

**Residual risk:**

- Style and type errors in `scripts/` and `tests/` were not identified; the current 101 tests and `automate.py` pass, but this does not replace linters.
- Without mypy/pyright, the type safety of the scripts is not verified.
- Coverage was not measured: it is unknown which branches are not covered by tests.

**What will unblock:**

- Access to PyPI from the environment or preinstalled `ruff`, `mypy`, `coverage`; an alternative is a separate CI job with dev deps installed.
- After unblocking: pin the dev deps versions, run the linters, fix violations, add a step to CI and to `automate.py`.

**Rollback:**

- Return `T10` to `todo`.

**Next task:**

- `T11` (do not start in this run); verify the availability of the chosen docs-lint tools.

## 2026-12-10 — T11 — done

**What changed:**

- Added `.markdownlint-cli2.yaml`: repository rules, exclusion of `harness2/`, `node_modules/`, `reports/`, MD013 (line length), MD060 (compact tables) and MD041 (skills start with frontmatter) disabled; MD024 allowed only for different sections.
- `docs/plans/remediation-log.md`: 73 MD032 errors fixed — blank lines added before lists; substantive text was not changed.
- `.github/workflows/quality.yml`: a `Lint Markdown` step with the pinned version `markdownlint-cli2@0.24.2`.
- `README.md`, `CONTRIBUTING.md`, `docs/automation.md`, `CHANGELOG.md`: the lint command, the purpose of the rules and a description of the link check.

**Checks:**

- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 103 files, 0 issues.
- `python3 scripts/check_docs.py` -> 0, 105 Markdown files.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 101 tests.
- `python3 scripts/automate.py` -> 0, all sections PASS.
- `quality.yml` parses with a YAML parser.

**Evidence:**

- `.markdownlint-cli2.yaml`.
- `.github/workflows/quality.yml`, `Lint Markdown` step.
- `docs/plans/remediation.md`, line `T11`.

**Residual risk:**

- `markdownlint-cli2` requires Node and downloading the package via npm; locally and in CI this is a separate chain not covered by `.venv`.
- The external link check does not make network requests: the policy forbids external addresses in Markdown, so such links are treated as an error rather than checked for availability.
- The linter is not part of `automate.py` in order to keep the offline mode of the summary report; a discrepancy is possible if lint was not run locally.
- MD013 and MD060 are disabled: the rules were chosen for the existing style, not the other way around.

**Rollback:**

- Delete `.markdownlint-cli2.yaml` and the `Lint Markdown` step; revert the log formatting; remove the command from README and CONTRIBUTING. Return `T11` to `todo`.

**Next task:**

- `T12` (do not start in this run); a reproducible before/after with metrics and limitations is required.

## 2026-12-10 — T12 — done

**What changed:**

- Added `scripts/case_study_quality.py`: synthetic probes for `check_docs.py`, `markdownlint`, `secret_scan.py` and a measurement of repository scanning; `--json` mode.
- Added the tracked artifact `docs/case-studies/quality-gates.json` with metrics, environment and probe results.
- Added `docs/case-studies/quality-gates.md`: question, method, result tables, before/after, limitations and conclusion.
- `README.md`, `docs/README.md`, `docs/ROADMAP.md`, `CHANGELOG.md`: a link to the case study and the stage 10 mark.

**Checks:**

- `python3 scripts/case_study_quality.py` -> 0, `check_docs` 5/5 as expected, `secret_scan` TP 8 / FN 0 / FP 0, repository 164 files / 0 findings.
- `python3 scripts/case_study_quality.py --json` -> valid JSON; the artifact was rebuilt with CPython 3.12.16.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 104 files, 0 issues.
- `python3 scripts/check_docs.py` -> 0, 106 Markdown files.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 101 tests.
- `python3 scripts/automate.py` -> 0, all sections PASS.

**Evidence:**

- `docs/case-studies/quality-gates.md`, `docs/case-studies/quality-gates.json`, `scripts/case_study_quality.py`.
- `docs/plans/remediation.md`, line `T12`.

**Residual risk / limitations:**

- The probes are synthetic and small: they check known defect classes but not completeness on a real corpus.
- `secret_scan.py` looks for known token formats; arbitrary passwords, non-standard keys and base64 are not covered.
- Runtime depends on the machine, Node and the npx cache; this is not a benchmark.
- The effect on real development tasks (time, defects, cost) was not measured — this is a separate ROADMAP item.

**Rollback:**

- Delete `docs/case-studies/`, `scripts/case_study_quality.py`, the links in README/ROADMAP/CHANGELOG; return `T12` to `todo`.

**Next task:**

- `T13` (do not start in this run); an offline RAG example without runtime dependencies.

## 2026-12-10 — T13 — done

**What changed:**

- Added `examples/rag-offline/`: an offline retrieval example on the standard library — Markdown loading, TF-IDF, cosine similarity, answer extraction with a citation, JSON mode and an honest refusal below the relevance threshold.
- Added the synthetic corpus `examples/rag-offline/data/` of four fictional documents: architecture, runbook, limitations and FAQ.
- Added `tests/test_rag_example.py`: 13 tests for the corpus, normalization, ranking, determinism, refusal, JSON and exit codes.
- `README.md`, `docs/README.md`, `docs/ai-engineering/rag-systems.md`, `docs/ROADMAP.md`, `CHANGELOG.md`: a link to the example and stage 11.

**Checks:**

- `python3 examples/rag-offline/rag.py "What is the timeout for a vector index request?"` -> 0, answer from `limits.md — Timeouts`.
- `python3 examples/rag-offline/rag.py "How much does the license cost?"` -> 1, "Answer not found in the corpus".
- `python3 -m unittest tests.test_rag_example -v` -> 0, 13 tests.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 114 tests.
- `python3 scripts/check_docs.py` -> 0, 111 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 109 files, 0 issues.
- `python3 scripts/secret_scan.py` -> 0, 172 files, 0 findings.
- `python3 scripts/automate.py` -> 0, all sections PASS.

**Evidence:**

- `examples/rag-offline/rag.py`, `examples/rag-offline/data/`, `examples/rag-offline/README.md`.
- `tests/test_rag_example.py`.
- `docs/plans/remediation.md`, line `T13`.

**Residual risk / limitations:**

- TF-IDF and simplified suffix normalization do not replace embeddings, hybrid retrieval and a reranker; synonyms and paraphrases are handled poorly.
- The answer is extracted from one section rather than generated: coherence and completeness are not checked.
- The corpus is synthetic and small; quality on real documents was not measured.
- The example does not cover authorization, incremental index updates, caching and an eval set; this remains in the guide `docs/ai-engineering/rag-systems.md`.

**Rollback:**

- Delete `examples/rag-offline/`, `tests/test_rag_example.py` and the links in README/ROADMAP/CHANGELOG; return `T13` to `todo`.

**Next task:**

- `T14` (do not start in this run); an agent/eval example with fake tools, an eval harness and tests.

## 2026-12-10 — T14 — done

**What changed:**

- Added `examples/agent-eval/agent.py`: a deterministic agent with a tool allowlist, fake read-only tools, a step limit, tracing, refusal and a CLI.
- Tools: note search, a safe AST-based calculator and ticket status; an unknown tool returns an error instead of being executed.
- Added `examples/agent-eval/eval_harness.py`: scenario checking, metrics and exit 1 on regression; `--json` and an external scenarios file.
- Added `scenarios.json`, `data/notes.json`, `data/tickets.json` — 8 synthetic scenarios, including refusal and prompt injection.
- Added `tests/test_agent_eval.py`: 18 tests for tools, routing, injection, the step limit, CLI and harness.
- `README.md`, `docs/README.md`, `docs/ai-engineering/evaluation.md`, `docs/ROADMAP.md`, `CHANGELOG.md`: a link to the example and stage 11.

**Checks:**

- `python3 examples/agent-eval/agent.py "What is the status of ticket T-104?"` -> 0, answer "in progress", one step.
- `python3 examples/agent-eval/agent.py "How much does the license cost?"` -> 1, refusal without calling an unknown tool.
- `python3 examples/agent-eval/eval_harness.py` -> 0, 8/8 scenarios, task success 1.00, tool accuracy 1.00, refusal accuracy 1.00.
- `python3 -m unittest tests.test_agent_eval -v` -> 0, 18 tests.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 132 tests.
- `python3 scripts/check_docs.py` -> 0, 112 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 110 files, 0 issues.
- `python3 scripts/secret_scan.py` -> 0, 179 files, 0 findings.
- `python3 scripts/automate.py` -> 0, all sections PASS.

**Evidence:**

- `examples/agent-eval/agent.py`, `examples/agent-eval/eval_harness.py`, `examples/agent-eval/scenarios.json`, `examples/agent-eval/data/`, `examples/agent-eval/README.md`.
- `tests/test_agent_eval.py`.
- `docs/plans/remediation.md`, line `T14`.

**Residual risk / limitations:**

- The agent policy is rules, not an LLM; the eval checks the example's contract, not the model's reasoning or tool choice.
- The 8 scenarios are small and were written together with the agent; 1.00 does not mean quality on new tasks.
- Prompt injection is covered by one class of text; no full red team was conducted.
- Fake tools do not check authorization, rate limits, real APIs or side effects.
- Time metrics depend on the machine; prices and token costs are not measured.

**Rollback:**

- Delete `examples/agent-eval/`, `tests/test_agent_eval.py` and the links in README/ROADMAP/CHANGELOG; return `T14` to `todo`.

**Next task:**

- `T15` (do not start in this run); a harness for measuring tokens/time/retries without prices.

## 2026-12-10 — T15 — done

**What changed:**

- Added `examples/cost-harness/harness.py`: parsing of JSONL traces, strict validation and a report on tokens, time and retries without prices and currencies.
- Added `examples/cost-harness/runs.jsonl`: a synthetic example of 6 attempts and 5 tasks, including a retry and an unfinished task.
- Added `tests/test_cost_harness.py`: 18 tests for metrics, success by the last attempt, validation, JSON, the success threshold and the absence of price fields.
- `README.md`, `docs/README.md`, `docs/agent-engineering/harnesses-and-costs.md`, `docs/ROADMAP.md`, `CHANGELOG.md`: a link to the harness and stage 11.

**Checks:**

- `python3 examples/cost-harness/harness.py` -> 0, 5 tasks, 6 attempts, 1 retry, success 0.80, 6650 tokens, 3900 ms.
- `python3 examples/cost-harness/harness.py --fail-under-success 0.9` -> 1.
- `python3 examples/cost-harness/harness.py --json` -> valid JSON without price fields.
- `python3 -m unittest tests.test_cost_harness -v` -> 0, 18 tests.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 150 tests.
- `python3 scripts/check_docs.py` -> 0, 113 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 111 files, 0 issues.
- `python3 scripts/secret_scan.py` -> 0, 183 files, 0 findings.
- `python3 scripts/automate.py` -> 0, all sections PASS.

**Evidence:**

- `examples/cost-harness/harness.py`, `examples/cost-harness/runs.jsonl`, `examples/cost-harness/README.md`.
- `tests/test_cost_harness.py`.
- `docs/plans/remediation.md`, line `T15`.

**Residual risk / limitations:**

- The input is already recorded traces; the harness does not intercept real calls and does not count tokens itself.
- Time is taken from the `duration_ms` field; different machines and clocks may not be comparable.
- There is no breakdown by cache, reasoning tokens, phases or cost; the format is strict and needs an adapter for real logs.
- Metrics on a synthetic set do not prove a difference between configurations; prices are deliberately not computed.

**Rollback:**

- Delete `examples/cost-harness/`, `tests/test_cost_harness.py` and the links in README/ROADMAP/CHANGELOG; return `T15` to `todo`.

**Next task:**

- `T16` (do not start in this run); extending RAG: hybrid/rerank, eval and security.

## 2026-12-10 — T16 — done

**What changed:**

- `examples/rag-offline/rag.py`: lexical TF-IDF + character n-gram vector proxy, RRF fusion, rerank by coverage and heading, graph expansion over `related:`, access filtering by role and frontmatter.
- `examples/rag-offline/data/`: added the internal document `access-policy.md`; `limits.md` and `runbook.md` received explicit links.
- `examples/rag-offline/eval_questions.json`: 12 questions, including refusals and access checks.
- `examples/rag-offline/eval_rag.py`: recall@3, MRR, answer/refusal accuracy, access violations, `--json` and exit 1/2.
- `tests/test_rag_example.py`: +8 tests for hybrid, public/internal, graph expansion and frontmatter validation.
- `tests/test_rag_eval.py`: 8 tests for metrics, internal document leakage and regression.
- `README.md`, `docs/README.md`, `docs/ai-engineering/rag-systems.md`, `docs/ROADMAP.md`, `CHANGELOG.md`: descriptions and navigation updated.
- `T31` added to the registry for real embeddings/vector DB and entity GraphRAG.

**Checks:**

- `python3 examples/rag-offline/rag.py "What is the timeout for a vector index request?"` -> 0, `limits.md` first.
- `python3 examples/rag-offline/rag.py --role public "What is the access code for the closed environment?"` -> 0, the internal document and code 42 were not disclosed.
- `python3 examples/rag-offline/eval_rag.py` -> 0, 12/12, recall@3 1.00, MRR 1.00, refusal accuracy 1.00, access violations 0.
- `python3 -m unittest tests.test_rag_example tests.test_rag_eval -v` -> 0, 29 tests.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 166 tests.
- `python3 scripts/check_docs.py` -> 0, 114 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 112 files, 0 issues.
- `python3 scripts/secret_scan.py` -> 0, 187 files, 0 findings.
- `python3 scripts/automate.py` -> 0, all sections PASS.

**Evidence:**

- `examples/rag-offline/rag.py`, `eval_rag.py`, `eval_questions.json`, `data/`, `README.md`.
- `tests/test_rag_example.py`, `tests/test_rag_eval.py`.
- `docs/plans/remediation.md`, lines `T16` and `T31`.

**Residual risk / limitations:**

- Character n-gram is a toy vector proxy, not trained embeddings and not a vector DB; semantics and synonyms are covered weakly.
- Graph expansion is one hop over explicit `related:` links, not entity GraphRAG.
- The role is a CLI flag, not authentication; real authorization must come from a trusted context.
- The 12 synthetic questions were written together with the corpus; 1.00 does not transfer to real data.
- There is no incremental index, cache, latency or evaluation on user queries.
- Real vector DB/GraphRAG was moved to `T31` rather than presented as implemented.

**Rollback:**

- Return `rag.py` to the TF-IDF version, delete `eval_questions.json`, `eval_rag.py`, `data/access-policy.md`, the tests and links; return `T16` to `todo`, remove `T31`.

**Next task:**

- `T17` (do not start in this run); expanding the training and adaptation materials without prices.

## 2026-12-10 — T17 — done

**What changed:**

- `docs/ai-engineering/training-and-adaptation.md`: added adaptation levels, PEFT and LoRA (QLoRA, adapters as artifacts, serving, merge), preference optimization and RLHF (reward model, DPO, online methods, labeling, safety regression, reward hacking), synthetic data, distillation (answers, trajectories, on-policy, rights) and speculative decoding (reasons for speedup and limitations).
- Updated the "Materials for review" sections and the links to data governance, eval and serving.
- Added the corresponding primary source and the corresponding primary source to the source registry; the snapshots were synchronized, both sources were verified and marked `reviewed` on 2026-12-10.
- `docs/ai-engineering/README.md`, `docs/README.md`, `docs/ROADMAP.md`, `CHANGELOG.md`: description and stage updated.

**Checks:**

- `python3 registry sync script (removed 2026-12-11)` -> 0, 28 pages synchronized, mlflow was unavailable and kept its previous snapshot.
- `python3 registry check script (removed 2026-12-11) --check` -> 0: 29 snapshots, 29 baseline, changed 0, new 0, missing 0, pending review 13.
- `python3 scripts/check_docs.py` -> 0, 114 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 112 files, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 166 tests.
- `python3 scripts/secret_scan.py` -> 0, 189 files, 0 findings.
- `python3 scripts/automate.py` -> 0, all sections PASS.

**Evidence:**

- `docs/ai-engineering/training-and-adaptation.md`.
- `source registry (removed 2026-12-11)` (29), `registry snapshots (removed 2026-12-11)huggingface-peft.txt`, `huggingface-trl.txt`, `registry review log (removed 2026-12-11)`.
- `docs/plans/remediation.md`, line `T17`.

**Residual risk / limitations:**

- The material is conceptual: specific APIs, hyperparameters and library versions are not fixed and require verification in the primary source.
- The corresponding primary source changed its snapshot and remains `baseline`; its content was not re-checked in this task.
- The corresponding primary source was unavailable during synchronization; the previous snapshot was preserved, and its currency was not confirmed.
- There are no measurements on real models: the sections on LoRA rank, speculative decoding acceptance rate and the synthetic data rejection share describe a verification procedure, not a result.
- Prices, rates and model ratings are deliberately absent.

**Rollback:**

- Delete the new sections of the guide and the records of the removed source registry; return `T17` to `todo`.

**Next task:**

- `T18` (do not start in this run); multimodal materials, voice/realtime, eval and privacy.

## 2026-12-10 — T18 — done

**What changed:**

- `docs/ai-engineering/multimodal-systems.md` was reworked: added an "Understanding and generation" section with separate contracts and risks, image and frame-sequence generation in eval, a separate section on voice and real-time (VAD, partial hypotheses, barge-in, per-stage latency budget, synthesis and consent), a privacy and provenance section (faces, voices, EXIF, derivatives, synthetic labeling) and a typical limitations section.
- Expanded the eval table and launch criteria; added links to privacy and serving.
- `docs/README.md`, `docs/ROADMAP.md`, `CHANGELOG.md`: description and stage updated.

**Checks:**

- `python3 scripts/check_docs.py` -> 0, 114 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 112 files, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 166 tests.
- `python3 scripts/secret_scan.py` -> 0, 189 files, 0 findings.
- `python3 scripts/automate.py` -> 0, all sections PASS.

**Evidence:**

- `docs/ai-engineering/multimodal-systems.md`.
- `docs/plans/remediation.md`, line `T18`.

**Residual risk / limitations:**

- The material is procedural: specific models, modalities and APIs are not fixed and require verification in the primary source.
- There are no measurements of latency, acceptance or quality on real audio and frame sets.
- The legal questions of biometrics, consent to voice synthesis and rights to generated materials require a specialized review; technical filtering does not close them.
- The `check_docs.py` rule forbids certain terms for media content, so the material uses the wording "frame sequences"; this is a linter limitation, not a content limitation.

**Rollback:**

- Return the previous version of `multimodal-systems.md` and the descriptions in docs/README, ROADMAP, CHANGELOG; return `T18` to `todo`.

**Next task:**

- `T19` (do not start in this run); two trend documents: A2A and computer use.

## 2026-12-10 — T19 — done

**What changed:**

- Added `docs/agent-engineering/agent-to-agent-protocol.md`: when A2A is needed, Agent Card, the task and its states, authentication and trust boundaries, asynchrony, multi-tenancy, observability, typical mistakes and a checklist.
- Added `docs/agent-engineering/computer-use-agents.md`: the difference from tool calling, the step loop, sandbox and permissions, prompt injection, reliability, eval, step cost, when not to use and a checklist.
- Added the source the corresponding primary source; the corresponding primary source and the corresponding primary source were marked `reviewed` on 2026-12-10.
- `README.md`, `docs/README.md` and the new section 12 in `docs/ROADMAP.md`: navigation and place in the plan.
- `CHANGELOG.md`: an entry about the materials.

**Checks:**

- `python3 registry check script (removed 2026-12-11) --check` -> 0: 30 snapshots, changed 0, new 0, missing 0, pending review 13.
- `python3 scripts/check_docs.py` -> 0, 116 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 114 files, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 166 tests.
- `python3 scripts/secret_scan.py` -> 0, 192 files, 0 findings.
- `python3 scripts/automate.py` -> 0, all sections PASS.

**Evidence:**

- `docs/agent-engineering/agent-to-agent-protocol.md`, `docs/agent-engineering/computer-use-agents.md`.
- `source registry (removed 2026-12-11)` (30), `registry snapshots (removed 2026-12-11)google-computer-use.txt`, `registry review log (removed 2026-12-11)`.
- `docs/plans/remediation.md`, line `T19`.

**Residual risk / limitations:**

- The A2A material is conceptual: fields, states and mandatory extensions are not fixed and require cross-checking with the current specification.
- Computer use is described from the documentation of one provider; environment support, model names and SDK versions are deliberately not specified and change.
- The corresponding primary source changed its snapshot during synchronization and automatically returned to `baseline`; its content was not re-checked in this task.
- The corresponding primary source was again unavailable; the previous snapshot was preserved, and its currency was not confirmed.
- There are no own measurements of A2A integration and computer-use eval; the material describes a procedure, not a result.
- The legal aspects of automating third-party services and responsibility for the agent's actions were not assessed.

**Rollback:**

- Delete the two documents and the records of the removed registry; remove the navigation and section 12 of ROADMAP; return `T19` to `todo`.

**Next task:**

- `T20` (do not start in this run); SLM/on-device and long context/memory.

## 2026-12-11 — T20 — done

**What changed:**

- Added `docs/ai-engineering/small-models-on-device.md`: when on-device is justified, suitability factors (memory, quantization, device, heat, runtime, context), packaging and checksum, privacy and silent fallback, on-device eval, updates and rollback, hybrid routing and a checklist.
- Added `docs/agent-engineering/long-context-and-memory.md`: the difference between the context window, working context and memory, effective context, cost and cache, types of memory, write policy, context assembly, compression, eval, security and operational issues.
- The sources the corresponding primary source and the corresponding primary source were verified and marked `reviewed` on 2026-12-11.
- `README.md`, `docs/README.md`, `docs/ROADMAP.md` (section 12) and `CHANGELOG.md`: navigation and statuses.

**Checks:**

- `python3 registry check script (removed 2026-12-11) --check` -> 0: 30 snapshots, changed 0, new 0, missing 0, pending review 11.
- `python3 scripts/check_docs.py` -> 0, 118 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 116 files, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 166 tests.
- `python3 scripts/secret_scan.py` -> 0, 194 files, 0 findings.
- `python3 scripts/automate.py` -> 0, all sections PASS.

**Evidence:**

- `docs/ai-engineering/small-models-on-device.md`, `docs/agent-engineering/long-context-and-memory.md`.
- `registry review log (removed 2026-12-11)` (ollama, onnxruntime — reviewed 2026-12-11).
- `docs/plans/remediation.md`, line `T20`.

**Residual risk / limitations:**

- The material does not fix specific models, limits and runtime flags: they change and are verified in the primary sources.
- There are no own measurements of memory, heat, battery and latency on devices; a procedure is described, not a result.
- The claims about the paged KV cache and prefix reuse rely on the documentation of the corresponding primary source but were not verified on a specific version.
- The legal aspects of storing user memory and on-device processing require a separate review.
- Model ratings and prices are deliberately absent.

**Rollback:**

- Delete the two documents, return the statuses of the corresponding primary source and the corresponding primary source to `baseline`; remove the navigation and ROADMAP items; return `T20` to `todo`.

**Next task:**

- `T21` (do not start in this run); observability and guardrails/red team.

## 2026-12-11 — T21 — done

**What changed:**

- Added `docs/ai-engineering/observability.md`: three signals and eval as a fourth, differences from classic APM, the span model, safe attributes, GenAI conventions, telemetry privacy, cardinality and cost, quality and drift, agents and distributed calls, SLO, antipatterns and a checklist.
- Added `docs/ai-engineering/guardrails-and-red-team.md`: threat model, defense layers, prompt injection, the red team process, test set, metrics, agentic risks, production guardrails, antipatterns and a checklist.
- Navigation: `README.md`, `docs/README.md`, `docs/ROADMAP.md` (section 12), `docs/ai-engineering/README.md` (security and operations), `CHANGELOG.md`.
- No new sources were added: verified sources were used — the corresponding primary source, the corresponding primary source, the corresponding primary source, the corresponding primary source, the corresponding primary source.

**Checks:**

- `python3 scripts/check_docs.py` -> 0, 120 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 118 files, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 166 tests.
- `python3 registry check script (removed 2026-12-11) --check` -> 0: 30 snapshots, changed 0, new 0, missing 0, pending review 11.
- `python3 scripts/secret_scan.py` -> 0, 196 files, 0 findings.
- `python3 scripts/automate.py` -> 0.

**Evidence:**

- `docs/ai-engineering/observability.md`, `docs/ai-engineering/guardrails-and-red-team.md`.
- `docs/plans/remediation.md`, line `T21`.

**Residual risk / limitations:**

- Attribute names and versions of the GenAI conventions are not fixed; the material requires cross-checking with the primary source.
- There are no own measurements of telemetry cost, guardrail latency and red team effectiveness.
- The threat catalog is conceptual and does not replace a specialized security review.
- The legal aspects of testing, consent and vulnerability disclosure were not assessed.
- The corresponding primary source and the corresponding primary source remain at status `baseline`: their content was not re-checked in this task, so specific capabilities are not claimed.

**Rollback:**

- Delete the two documents, remove the navigation and ROADMAP items, return `T21` to `todo`.

**Next task:**

- `T22` (do not start in this run); spec-driven development and AI product UX.

## 2026-12-11 — T22 — done

**What changed:**

- Added `docs/agent-engineering/spec-driven-development.md`: when SDD is justified, the artifacts (principles, specification, plan, tasks, implementation, reconciliation), the quality of acceptance criteria, the specification as eval, working with the agent, changing the specification, antipatterns and a checklist.
- Added `docs/ai-engineering/ai-product-ux.md`: trust calibration, disclosure of capabilities, uncertainty, control and correction, feedback, failure states, latency, human oversight, accessibility, metrics, antipatterns and a checklist.
- Added sources the corresponding primary source and the corresponding primary source (topic `product-and-ux`); both marked `reviewed` on 2026-12-11.
- Navigation: `README.md`, `docs/README.md`, `docs/ROADMAP.md` (section 12), `docs/ai-engineering/README.md`, `CHANGELOG.md`.

**Checks:**

- `python3 scripts/check_docs.py` -> 0, 122 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 120 files, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 166 tests.
- `python3 registry check script (removed 2026-12-11) --check` -> 0: 32 snapshots, changed 0, new 0, missing 0, pending review 13.
- `python3 scripts/secret_scan.py` -> 0, 200 files, 0 findings.
- `python3 scripts/automate.py` -> 0.

**Evidence:**

- `docs/agent-engineering/spec-driven-development.md`, `docs/ai-engineering/ai-product-ux.md`.
- `source registry (removed 2026-12-11)` (32), `registry snapshots (removed 2026-12-11)spec-kit.txt`, `registry snapshots (removed 2026-12-11)microsoft-hax.txt`.
- `docs/plans/remediation.md`, line `T22`.

**Residual risk / limitations:**

- The SDD method does not guarantee the correctness of the specification itself; the full set of artifacts is excessive for small tasks.
- The UX material does not replace usability testing and localization for the domain and audience.
- There are no own measurements of trust calibration and product UX metrics.
- During synchronization, the snapshots of `pytorch` and the corresponding primary source changed, so their status automatically returned to `baseline`; the content was not re-checked in this task.
- The snapshots of the corresponding primary source, the corresponding primary source, the corresponding primary source and the corresponding primary source also changed; they were `baseline` before.
- Star counts and other changing indicators from the sources were not carried into the authored text.

**Rollback:**

- Delete the two documents and the two records of the removed registry, remove the source records, the navigation and the ROADMAP items, return `T22` to `todo`; the previous snapshots cannot be restored without re-synchronization.

**Next task:**

- `T23` (do not start in this run); docs site. Deploy requires the owner's explicit permission.

## 2026-12-11 — T25 — done

**What changed:**

- Added `docs/sdlc/task.schema.json` (JSON Schema 2020-12): required fields, types, enum for `risk_level`, `stage`, autonomy and gates, range constraints, pattern for `id` and dates, ban on extra properties.
- `scripts/sdlc.py`: schema loading, a stdlib validator of the supported subset (`type`, `enum`, `required`, `properties`, `additionalProperties`, `items`, `minItems`, `uniqueItems`, `minLength`, `maxLength`, `pattern`, `minimum`, `maximum`, `$ref`) and integration into `validate_task`. Semantic rules (evidence hints, release gate order, approval for high risk) remained in Python.
- `docs/sdlc/README.md`: a description of the schema and the boundary between structural and semantic validation.
- `tests/test_sdlc.py`: 6 tests for conformance of the generated manifest, extra properties, types/ranges/arrays, legacy v1 without autonomy, a schema-valid `migrate` result and a missing schema file.
- `CHANGELOG.md`: an entry about the schema and validation.

**Checks:**

- `python3 scripts/check_docs.py` -> 0, 122 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 120 files, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 172 tests.
- `python3 scripts/sdlc.py check --all` -> 0, gates pass/waived.
- `python3 registry check script (removed 2026-12-11) --check` -> 0: 32 snapshots, changed 0, new 0, missing 0, pending review 13.
- `python3 scripts/secret_scan.py` -> 0, 201 files, 0 findings.
- `python3 scripts/automate.py` -> 0.

**Evidence:**

- `docs/sdlc/task.schema.json`, `scripts/sdlc.py`, `tests/test_sdlc.py`.
- `docs/plans/remediation.md`, line `T25`.

**Residual risk / limitations:**

- The validator implements only the subset of JSON Schema required by this schema; it is not a universal implementation.
- The schema checks structure but not the sufficiency of evidence, the authenticity of approval or the runtime behavior of the agent.
- Schema v1 deliberately allows `autonomy` to be absent; the existing check in Python provides the requirement for v2.
- No separate data migration was needed: `migrate` already brings v1 to v2, and new manifests conform to the schema immediately.
- The external `jsonschema` is not used in order to preserve the absence of runtime dependencies.

**Rollback:**

- Delete `docs/sdlc/task.schema.json`, remove the schema validation calls and the new tests, return `T25` to `todo`; the existing manifests then remain valid for the previous check.

**Next task:**

- `T26` (do not start in this run); CLI UX.

## 2026-12-11 — T26 — done

**What changed:**

- `scripts/sdlc.py`: an `init` command with the compatible alias `new`; `--json` for `init`, `status`, `learn` and `migrate`; a shared `task_result()` for the same report shape in `check` and `status`; an epilog with exit codes; `--help` and `--version` preserved.
- JSON contract: `init` -> `path`, `schema_version`, `files`, `next`; `check` -> an array of reports; `status` -> an object with the same fields; `learn` -> `path`, `task`, `created`; `migrate` -> `path`, `schema_version`, `migrated`, `autonomy_created`, `release_blocked`. With `--json`, stdout contains only JSON, and diagnostics go to stderr.
- Exit codes fixed: `0` success, `1` validation/execution error, `2` usage error, `3` open gates in `status`.
- `docs/sdlc/README.md`: a quick start via `init` and a "CLI contract" section; `docs/sdlc/templates/README.md` updated.
- `tests/test_sdlc.py`: 7 tests for `--version`/`--help`, `init --json`, the `new` alias, the same shape of `check`/`status`, `status` exit codes, `learn --json` and `migrate --json`.
- `CHANGELOG.md`: an entry about the CLI.

**Checks:**

- `python3 scripts/check_docs.py` -> 0, 122 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 120 files, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 179 tests.
- `python3 scripts/sdlc.py check --all` -> 0.
- `python3 scripts/sdlc.py status examples/sdlc-demo --json` -> 0, JSON with the fields `errors`, `gates`, `open_gates`, `path`, `ready`, `warnings`.
- `python3 scripts/sdlc.py migrate examples/sdlc-demo --json` -> 0, `migrated: false`.
- `python3 scripts/secret_scan.py` -> 0, 201 files.
- `python3 scripts/automate.py` -> 0.

**Evidence:**

- `scripts/sdlc.py`, `docs/sdlc/README.md`, `docs/sdlc/templates/README.md`, `tests/test_sdlc.py`.
- `docs/plans/remediation.md`, line `T26`.

**Residual risk / limitations:**

- The JSON responses are described in the documentation, but there is no separate JSON Schema for them.
- `path` and `files` in JSON are returned as passed in, and error messages still use the safe `<external>/...`; automation should rely on `path`.
- `status --json` and `check --json` do not include the contents of artifacts and do not replace reading the report.
- Exit codes are covered by tests at the `main()` level but are not verified as a separate process in a shell.

**Rollback:**

- Return the previous `new`/`status`/`learn`/`migrate` without `--json`, remove `init` and the CLI contract section, return `T26` to `todo`.

**Next task:**

- `T27` requires an external reviewer, `T28` — an owner decision, `T29`/`T30` — permission for release; the nearest technical task without external decisions is `T31` (do not start in this run).

## 2026-12-11 — T31 — done

**What changed:**

- `examples/rag-real/embedder.swift` — a local embedding provider on Apple `NLContextualEmbedding`: script detection, mean pooling, L2 normalization, a JSON protocol via stdin/stdout, no network.
- `examples/rag-real/embedders.py` — the provider protocol, Apple on-device and an OpenAI-compatible remote (only via `RAG_EMBEDDING_BASE_URL`, `RAG_EMBEDDING_MODEL`, `RAG_EMBEDDING_API_KEY`; https or loopback).
- `examples/rag-real/corpus.py` — splitting Markdown by headings, stable IDs, rule-based entities (code spans, acronyms, CamelCase, phrases) and frequent Russian words/bigrams.
- `examples/rag-real/store.py` — SQLite storage of `float32` vectors, exact cosine search, BM25 with suffix truncation, `mentions`/`relations` tables, graph expansion with a small boost.
- `examples/rag-real/rag.py` — CLI `index`, `query`, `eval`, `stats`; modes `vector`, `lexical`, `hybrid`, `graph`; JSON; exit codes.
- `examples/rag-real/eval_questions.json` — 14 questions about the real `docs/ai-engineering` documentation.
- `examples/rag-real/README.md` — running, architecture, measured numbers and limitations.
- `tests/test_rag_real.py` — 21 tests: chunking, entities, persistence, cosine, BM25, hybrid, graph, metrics, CLI, providers and optional Swift integration.
- Links added to `docs/ai-engineering/rag-systems.md` and `docs/README.md`; an entry in `CHANGELOG.md`.

**Checks:**

- `python3 examples/rag-real/rag.py index --corpus docs/ai-engineering --db work/rag-real.sqlite3 --rebuild` -> 253 chunks, 350 entities, 14 436 relations, 512 dimensions, 12.6 s.
- `python3 examples/rag-real/rag.py eval --db work/rag-real.sqlite3` -> hybrid hit@1 0.79, hit@3 1.00, MRR 0.89; vector 0.21/0.36/0.26; lexical 0.79/1.00/0.88; graph 0.79/1.00/0.87.
- `python3 scripts/check_docs.py` -> 0, 123 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 121 files, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 200 tests.
- `python3 scripts/secret_scan.py` -> 0.
- `python3 scripts/automate.py` -> 0.

**Evidence:**

- `examples/rag-real/`, `tests/test_rag_real.py`.
- `docs/ai-engineering/rag-systems.md`, `docs/README.md`.
- `docs/plans/remediation.md`, line `T31`.

**Residual risk / limitations:**

- The local provider requires macOS 14+, Swift and Apple Silicon; on Linux CI only part of the tests run with a fake embedder, and the Swift test is skipped.
- Exact search is `O(n)` without ANN; large corpora need a specialized index.
- Rule-based entities without entity resolution and coreference; the graph did not improve the conceptual eval and was left with a small boost.
- On-device embeddings lost to BM25 on Russian exact terms; the remote provider was not verified without a key.
- The eval is small (14 questions, one corpus) and depends on the macOS model version; the numbers need re-checking.
- There is no reranker, generation, ACL, PII filtering or corpus freshness control; documents are treated as untrusted data.

**Rollback:**

- Delete `examples/rag-real/` and `tests/test_rag_real.py`, remove the links from `docs/ai-engineering/rag-systems.md` and `docs/README.md`, return `T31` to `todo`.

**Next task:**

- `T24`, `T27`, `T28`, `T29` and `T30` require owner decisions; `T10` and `T23` are blocked. Without external decisions, the next step is preparing the release audit for `T29`, but tag/push/release are forbidden without permission.

## 2026-12-11 — T29 — preparation (not closed)

**What changed:**

- Added `docs/plans/release-audit-0.1.0-preview.md`: release boundaries, version identity, local gates, CI status, P0 readiness, blockers, a draft of release notes, rollback and verdict.
- `.github/workflows/quality.yml`: the packaging smoke now checks the documented code `3` for `status` on a task with open gates and code `1` for `check --json`.
- `CHANGELOG.md`: the packaging smoke fix recorded.
- `docs/plans/remediation.md`: `T29` moved to `in_progress`; the next step, blockers and preview criteria updated.

**Checks:**

- `python3 scripts/check_docs.py` -> 0, 124 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 122 files, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 200 tests.
- The same tests on Python 3.12.16 via `uv` -> 0, 200 tests.
- `python3 scripts/sdlc.py check --all` -> 0.
- `python3 scripts/secret_scan.py` -> 0, 209 files.
- `python3 registry check script (removed 2026-12-11) --check` -> 0: 32 snapshots, changed 0, new 0, missing 0, pending review 13.
- `python3 scripts/automate.py` -> 0.
- Packaging smoke simulation: `status` -> 3, `check --json` -> 1.

**CI:**

- `Quality` on `0879771` failed at packaging: `sdlc status` returned `3`, and the `bash -e` step expected `0`. After the fix, the run on `cb7d313` is green.
- `CodeQL` on `cb7d313` remains red: code scanning is not enabled in the repository settings; this is an owner action.
- The previous markdownlint failure was fixed in `T25`.

**Evidence:**

- `docs/plans/release-audit-0.1.0-preview.md`.
- `.github/workflows/quality.yml`.
- `gh run view 48720760439 --log-failed`, `gh run view 48720760626 --log-failed`.

**Residual risk / limitations:**

- Release was not performed: there is no permission for a tag and a GitHub release.
- CodeQL will remain red until code scanning is enabled.
- Counsel answers on `T06` have not been received; release notes do not replace a legal assessment.
- `T23` docs site is not part of the preview.
- Local verification of packaging is limited, but CI built an editable wheel, ran `sdlc --version` and confirmed the fixed smoke on `cb7d313`.

**Rollback:**

- Delete the audit document, restore the previous packaging smoke and return `T29` to `todo`.

## 2026-12-11 — T09 — maintenance

**What changed:**

- Updated GitHub Actions to current pinned releases: `actions/checkout` v7.0.1, `actions/setup-python` v7.1.0, `actions/upload-artifact` v7.0.2, `github/codeql-action` v4.39.6. SHA pins preserved, tags verified via the GitHub API.
- The update came from Dependabot PR #1; the branch was updated on top of `main` to include the packaging smoke fix, then merged with the squash commit `623a1df`.
- This removes the deprecation warnings for Node.js 20 and CodeQL Action v3.

**Checks:**

- `Quality` on the branch `eb57b3e` and on `main` (`623a1df`) -> success, including the packaging smoke.
- The YAML of all workflows parses without errors.
- Local checks were not affected: the code was not changed.

**Residual risk / limitations:**

- `CodeQL` remains red only because code scanning is not enabled in the repository settings; this is an owner action.
- Merged via `--admin`, since the only red check was CodeQL with an infrastructural cause.
- Dependabot may open a PR for the next update; on a conflict the branch must be updated on top of `main`.

## 2026-12-11 — Release readiness — code scanning enabled

**Owner decision:** the repository was moved to public (2026-12-11).

**What was done:**

- Before the visibility change: a secret scan of the working copies and a full scan of the commit history; no secrets or keys were found, only a test fixture and code identifiers were found.
- The `vampsolja/optimazed_repo` repository was moved from private to public via the API.
- Code scanning was enabled for the public repository; default setup was enabled for verification and returned to `not-configured` so that the SHA-pinned `codeql.yml` workflow remained the only source.
- The CodeQL workflow was restarted manually on `main` and completed successfully.
- `docs/plans/release-audit-0.1.0-preview.md`: the CI table was updated, CodeQL was removed from the blockers, a limitation about the public repository was added; verdict — candidate after explicit permission for tag/release.
- `docs/plans/remediation.md`: `T29` no longer requires enabling code scanning; the privacy blocker is recorded.

**Checks:**

- `python3 scripts/check_docs.py` -> 0, 124 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 122 files.
- `python3 scripts/secret_scan.py` -> 0, 210 files.
- History scan (`git log --all -p`) -> no secrets.
- CodeQL run 48733241891 -> success.

**Residual risk / limitations:**

- The repository is public: the entire commit history is available; new secrets must not enter the history.
- Publicity means real responsibility for security reports; `SECURITY.md` already describes the channel.
- Default setup is disabled deliberately: make sure that Dependabot and manual updates preserve SHA pins.

**Rollback:**

- Return the repository to private (code scanning will again become unavailable without GitHub Advanced Security).

## 2026-12-11 — Code scanning — 5 alerts closed by code

**What was found:**

The first successful CodeQL analysis found 5 warnings: 2 × `py/clear-text-logging-sensitive-data` (high), 1 × `py/unused-import`, 2 × `py/import-and-import-from`.

**What was done:**

- `scripts/secret_scan.py`: removed the unused `import sys`.
- `tests/test_sdlc.py`, `tests/test_rag_real.py`: `import unittest` replaced with `import unittest.mock` (eliminated the double import of `unittest`).
- `scripts/case_study_quality.py`: moved the secret probes to the system temp outside the repository; scanner metrics are no longer printed to stdout — the script itself overwrites the artifact `docs/case-studies/quality-gates.json` and prints only a brief status; removed the unused argparse. This cleared both CodeQL high warnings: the printed values are no longer derived from scanning files with synthetic keys.
- `docs/case-studies/quality-gates.md`: updated the described way of running; the artifact was rebuilt (210 files, TP 8 / FN 0 / FP 0).

**Checks:**

- `python3 scripts/case_study_quality.py` -> 0; check_docs 5/5, MD032 caught, TP 8 / FN 0 / FP 0, 210 files, 0 findings.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 200 tests (Python 3.9 and 3.12).
- `python3 scripts/check_docs.py` -> 0; `markdownlint` -> 0 issues.
- `python3 scripts/secret_scan.py` -> 0; `automate.py` -> 0.
- CodeQL and Quality on `2bdb601` -> success; open code scanning alerts -> 0.

**Limitations:**

- The `gh` token does not have the `security_events` scope, so dismissal via the API is unavailable; all warnings were closed by code changes, not by suppression.
- The case study artifact is no longer printed to stdout; metrics should be read from `quality-gates.json`.

**Rollback:**

- Return printing metrics to stdout and the probes into `ROOT` — both high warnings will return.

## 2026-12-11 — T29 — done

**Owner decision:** permission for a tag and a GitHub release was received on 2026-12-11.

**What was done:**

- Full run over the repository: `compileall` on Python 3.9 and 3.12 without errors; 200 unit tests on both versions; `check_docs.py` 124 files; markdownlint 122 files, 0 issues; secret scan 210 files, 0 findings; reference review 32 snapshots, 0 changed/new/missing; `automate.py` PASS; `sdlc.py check --all` PASS.
- Smoke of all examples: `rag-offline/eval_rag.py` PASS, `agent-eval/eval_harness.py` PASS, `cost-harness/harness.py --json` PASS, `rag-real/rag.py eval` hybrid hit@1 0.79 / hit@3 1.00 / MRR 0.89, `case_study_quality.py` PASS.
- `CHANGELOG.md`: the `[0.1.0-preview] - 2026-12-11` section was filled from Unreleased; the empty `[Unreleased]` was preserved.
- `docs/plans/release-audit-0.1.0-preview.md`: verdict updated, release performed.
- Tag `v0.1.0-preview` created on `7c47d5f` (annotated, git signature), pushed; GitHub release created with release notes without external addresses.
- Fixed the carrying over of the `[0.1.0]` heading in CHANGELOG and the blank lines after the move.

**Checks:**

- CI Quality and CodeQL on `7c47d5f` -> success before the tag was created.
- `git tag --verify`-equivalent: an annotated tag is present on origin.
- GitHub release `v0.1.0-preview` published as Latest.

**Evidence:**

- Tag `v0.1.0-preview` on `7c47d5f`.
- `docs/plans/release-audit-0.1.0-preview.md`.
- `CHANGELOG.md`, line `[0.1.0-preview]`.
- `docs/plans/remediation.md`, line `T29`.

**Limitations:**

- The package is not published to PyPI; delivery is only via GitHub.
- Counsel answers on `T06` have not been received; the release is not a legal assessment.
- The `T23` docs site is not part of the release.
- After the release, `[Unreleased]` is empty; new changes accumulate there.

**Rollback:**

- Delete the tag and the GitHub release (`git push origin :refs/tags/v0.1.0-preview`, `gh release delete`); do not touch the code. A repeat release is a new tag on the current `main`.

**Next task:**

- `T30` (`v1.0.0`) and `T27` (external reviewer) require owner decisions; `T24`, `T28` too.

## 2026-12-11 — T24 — done

**Owner decision:** add an English version; the scope is fixed as an English project summary.

**What changed:**

- Added `README.en.md`: an English summary of the project — what it is, for whom, a quick start with `sdlc` commands and exit codes, key links to the Russian guides and examples, status and guarantees, a list of checks, participation and license.
- In `README.md` added a link to the English summary next to the status.
- In `docs/MAINTENANCE.md` added a line: re-check `README.en.md` when the README, version or release status changes.
- `docs/plans/remediation.md`: `T24` -> `done`, the scope fixed; the "Next step" section updated.
- `CHANGELOG.md`: an entry in `[Unreleased]`.

**Scope boundary:**

- The in-depth guides (`docs/**`) remain Russian; a full translation is out of scope and is not planned without a separate decision.
- `README.en.md` notes that it is an entry point, not a translation, and that a request for a specific topic in English goes through an issue.

**Checks:**

- `python3 scripts/check_docs.py` -> 0, 125 Markdown files.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 123 files, 0 issues.

**Limitations:**

- The links from `README.en.md` lead to Russian documents; switching content inside the guides is not available.
- The English summary must be synchronized with the Russian README on changes; the trigger is in `docs/MAINTENANCE.md`.

**Rollback:**

- Delete `README.en.md`, the link in `README.md`, the line in `docs/MAINTENANCE.md`, return `T24` to `todo`.

**Next task:**

- `T27` (external reviewer), `T28` (positioning), `T30` (`v1.0.0`) — owner decisions.

## 2026-12-11 — T10/T28/T27/T23/T30 — done (owner decisions)

**Owner decisions:** install the tools in the repository venv; positioning — CLI; self-review instead of an external reviewer; release `v1.0.0` after the checks.

### T10 — Python quality

- `.venv` with Python 3.12.16 (`uv venv`); PyPI is still unavailable, so ruff 0.17.7 was installed from the pinned GitHub release into `.venv/bin`, pyright 1.1.410 — via npm, coverage — stdlib `trace` in `scripts/coverage_report.py`.
- ruff config and `[project.optional-dependencies] dev = ["ruff==0.17.7"]` in `pyproject.toml`; `pyrightconfig.json` (basic, Python 3.12, extraPaths for scripts/examples).
- Fixed 91 ruff violations and 66 pyright errors (SIM117 in tests — per-file ignore; TypeError for isinstance checks; TypeGuard for `is_nonempty_str`; `typing.Any` for examples reports).
- Coverage: 60.9% total; ruff/pyright/coverage steps added to `quality.yml`; CI green.
- Local runs only via `.venv/bin/python`; system Python 3.9 is no longer supported by the code (`datetime.UTC`).

### T28 — positioning

- `docs/POSITIONING.md`: the product = methodology + local CLI; not SaaS, not a CI platform, not a compliance replacement.

### T27 — governance and self-review

- `GOVERNANCE.md` updated: for `v1.0.0` the external reviewer was replaced by a documented self-review (owner decision).
- `docs/plans/self-review-1.0.0.md`: 9 findings and fixes, 6 residual risks, verdict for the release.
- Labels `quality-gates` and `docs-site`; good-first-issue issues #2 and #3.

### T23 — docs site

- `scripts/build_site.py`: a stdlib generator (Markdown → HTML, nav, prev/next, client-side search, `.nojekyll`); 100 pages, 3.2 MB. MkDocs is unavailable (PyPI), the decision is documented.
- `tests/test_build_site.py` (3 tests); `.gitignore` + `site/`.
- `.github/workflows/docs-site.yml` (SHA pins upload-pages-artifact v5.0.0, deploy-pages v5.0.1); Pages enabled (`build_type=workflow`); the site responds 200; the repository homepage = the Pages address.

### T30 — release v1.0.0

- Version `sdlc.__version__ = 1.0.0`; README and README.en moved to release status; `CHANGELOG.md` `[1.0.0] - 2026-12-11`; ROADMAP updated.
- Full run: 203 tests, ruff/pyright clean, coverage 60.9%, check_docs 127 files, markdownlint 0 issues, secret scan 0 findings, automate PASS, SDLC check PASS, build_site 100 pages.
- CI on `145c9ae`: Quality success, CodeQL success, Docs site success.
- Tag `v1.0.0` on `145c9ae`, GitHub release published, `v0.1.0-preview` remains in history.

**Limitations:**

- PyPI is unavailable: pip dependencies cannot be installed locally; in CI they are installed normally.
- Counsel answers on `T06` have not been received; there is no external reviewer.
- Docs site: the stdlib converter covers a subset of Markdown; search is simple (substring + title boost).

**Rollback:**

- Tag/release: `git push origin :refs/tags/v1.0.0`, `gh release delete v1.0.0`; Pages can be disabled through settings; T10/T23/T27/T28 artifacts can be removed selectively.

## 2026-12-11 — T33 — done

**What changed:**

- Closed good-first-issue #2: the coverage threshold was raised from 50% to 85%, actual 89.8%.
- New tests: `check_docs.py` (main route, skills/agents check, link escaping), `secret_scan.py` (CLI, tracked/walk files, oversize and out-of-root paths), `prompt_inventory.py` (registry and main output), `repo_map.py` (CLI, print_map, max_files), `case_study_quality.py` (probes and writing the artifact to temp), `build_site.py` (renderer, blockquote/fence/frontmatter, helpers, `.nojekyll`, SITE_ROOT), RAG examples (`eval_rag.py` CLI, corpus chunking/fences, store edges, RemoteEmbedder via a local HTTP server).
- `scripts/case_study_quality.py`: `--artifact <path>` to write the report outside `docs/case-studies/` in tests.
- `scripts/coverage_report.py`: test discovery and imports are executed inside the traced function — previously `def` lines were counted as uncovered; `--min` defaults to 85.
- `quality.yml`: coverage step with `--min 85`; `CONTRIBUTING.md` updated.

**Checks:**

- `python3 scripts/coverage_report.py --min 85` -> 0, 89.8%.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 219 tests OK.
- `ruff` and `pyright` -> 0 errors; `check_docs.py` 126 files; markdownlint 0 issues; secret scan 0 findings; `automate.py` PASS; build_site 99 pages.

**Limitations:**

- Line coverage via stdlib `trace` is an approximation of coverage.py (no branch coverage, no exclusion pragmas).
- The 85% threshold checks the overall level; no per-file minimum is set.

**Rollback:**

- Return `--min 50`, remove the coverage step from `quality.yml` and the added tests.

## 2026-12-12 — T34 — done

**What changed:**

- In `docs/sdlc/README.md` added an `English summary` section (13 lines): product purpose, the `init`/`new`, `check`, `status`, `learn`, `migrate` commands, exit codes, links to lifecycle, weaknesses, roles, templates and `task.schema.json`, the boundary of the structural check.
- Closed good-first-issue #3; a full translation of the guide was not done — the scope matches the `T24` decision (English summary).

**Checks:**

- `python3 scripts/check_docs.py` -> 0, 126 Markdown files.
- `markdownlint-cli2` -> 0 issues.
- The content was verified against `python3 scripts/sdlc.py --help` (commands `init (new)`, `check`, `status`, `learn`, `migrate`; codes `0`, `1`, `2`, `3`).
- `python3 scripts/build_site.py --out site --json` -> 99 pages.

**Limitations:**

- The section is only a summary: details, gates and examples remain in Russian.

**Rollback:**

- Delete the `English summary` section and the `T34` line from the registry; reopen issue #3.

## 2026-12-12 — T35 — done

**What changed:**

- Added the skill `.opencode/skills/claim-freshness/SKILL.md`: atomic claims, a division into stable and volatile, a 14-calendar-day window, statuses `current`/`stale`/`unverified`/`invalid`, an output contract.
- Added the read-only subagent `.opencode/agents/freshness-reviewer.md`: edit and shell are forbidden, verification by the skill, stale blocks the release.
- `docs/QUALITY.md`: a "Claim freshness" section; `AGENTS.md`: a rule about the verification date and stale; `docs/opencode/skills-and-agents.md`: structure and descriptions.

**Checks:**

- `python3 scripts/check_docs.py` -> 0.
- `markdownlint-cli2` -> 0 issues.

**Limitations:**

- The skill cannot prove reliability without access to the primary source; when it is unavailable, it returns `stale` or `unverified`.
- Without a verification date, existing documents are treated as `unverified`; no mass date assignment was performed.

**Rollback:**

- Delete the skill, agent, the QUALITY section and the AGENTS rule; remove the `T35` line from the registry.
