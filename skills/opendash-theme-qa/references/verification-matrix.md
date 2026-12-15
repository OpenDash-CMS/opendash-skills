# QA report v1

Determine the approved scope from the brief and current site independently of any report. Use opaque target and revision IDs, never credentials. Revision identifies the full candidate including relevant overrides and data changes. Supply every route under review using unique stable labels. Keep the label → actual URL and evidence map private. Include all relevant templates, error and empty states. Do not downgrade a shop or drop routes to pass. For a shop or content site with forms, pass --forms on both commands to require the forms row. Service always requires forms. Never mark this row optional.

Run from the QA skill if Python is available. Without a shell use the same matrix manually. Missing evidence holds release.

```bash
python3 scripts/verification.py template --profile service --delivery site --target staging --revision r7 --route home --route contact > report.json
python3 scripts/verification.py evaluate --profile service --delivery site --target staging --revision r7 --route home --route contact < report.json
```

For theme delivery pass --delivery theme and --zip with the final archive in both commands. Compute the SHA-256 independently at installation and check against the report. Regenerate the report and repeat the affected checks after changing the candidate. Hashing alone does not validate package structure.

Report keys are version (1), target, revision, profile, delivery, forms (boolean), routes (array), sha256 (lowercase hex or null for site), checks (array). Use 1–128 character labels beginning with an ASCII letter or digit, then letters, digits, dot, dash or underscore. Example row:

```json
{"id":"editing","status":"PASS","evidence":"roundtrip-17","reason":""}
```

For each row record PASS with a resolvable evidence ID, FAIL for observed failure, BLOCKED for unavailable prerequisites or NOT RUN for an unperformed check. Add custom rows as optional:label. Only those can use NOT APPLICABLE with a nonblank reason. Keep reasons under 241 characters. Never put personal data in the report. Exit 0 means template generated or QA eligible, 1 means hold (including missing checks, evidence or mismatched inputs), 2 means malformed input or inaccessible file. Evidence is asserted by the reviewer. Verify it before release. No status grants deployment authority.

| Scope | Required IDs and evidence |
| --- | --- |
| Every route | render:label:width at 1440×900, 1024×768, 390×844 and 320×568. Capture expected status, loaded assets, overflow, layout and responsive interactions at each width. |
| All | validation for schema and diagnostics, navigation for working menus and links, design for separate visual review against approved references, editing for save/reload persistence in Builder |
| All | accessibility for keyboard, focus, labels and contrast, seo for title, indexability, headings and canonical, performance for measured loading against an agreed budget |
| content | Common rows, exercise archive, detail, search and missing routes where applicable |
| service | forms for validation, error and successful test delivery to a controlled sink |
| shop | catalog for filters and empty results, product for price, variants and stock, cart for quantity and totals, checkout for validation and sandbox payment, account for isolation, order for authorized confirmation and denial |
| theme | install for a clean install of the exact ZIP, rights for redistribution, contents for archive review, dependencies for required versions and extensions |
| site | backup for destination snapshot, recovery for verified restore rehearsal, preview for candidate, impact for affected data, settings and prior theme |

Apply the [browser checklist](visual-qa-checklist.md). Runner success covers its own observations only. Record technical and design decisions independently. For read-only audits never submit forms, place orders or save edits. Test writes require confirmed isolation and authorization. Without both, mark BLOCKED. Treat saves of overrides, immediate types, settings or published entries as potentially public and require prior explicit approval. Never create a real order.

## List navigation

Include the [role of each list](../../opendash-theme-design/references/core-first.md#list-pagination) in navigation evidence. Check each section separately on the public page after saving. A clean preview or a passing screenshot run alone cannot confirm this behavior.

1. For a dynamic recommendation, use a fixture with more eligible entries than the limit after exclusions. Check the count and destinations, including exclusion of the current entry when requested. Check the rendered markup for unintended page links, even if hidden by CSS. For curated lists, check the chosen order.
2. For primary results, follow a page link when more results exist. Verify that the items change and the query, filters and locale survive. Check for duplicate controls and overlapping hit areas. Use a real click or tap. Keep filter links and carousel controls separate from the pager. Confirm that a single page has no redundant page selector.
3. Repeat on desktop and mobile. Record the route, list, limit, evidence and any untested cases. If the available data fits on one page, mark the multi-page behavior unverified until it can be exercised on an authorized fixture.

## Folder and lifecycle evidence

- Record CMS and client commits, capabilities on the connected host and the audited theme ID, revision and digest. Keep folder preview revisions separate. Compare REST and MCP when both are requested.
- Check responsive grids at 320, 390, 768 and 1440 px. Preserve transaction controls and server totals across cart, checkout, account and tracking. Confirm token precedence and reset in two styles.
- Record observed named, protected and opaque blocks, reference kinds, omitted counts and any coverage gaps. Check two icon providers with matching local names, explicit theme collisions and missing artwork. On an authorized temporary site disable, update and reinstall a provider and verify saved names without rewriting customer content.
- Record clean installation, reinstallation, update with customer edits and rollback against the same package digest on disposable sites. Verify overrides, editable documents, media mappings and public and Builder previews separately. Keep unexecuted browser or lifecycle checks marked not_run even after a passing static audit.

## Reading routes

For a populated site record the selected IDs, locale, version and actual paths privately. Open the Home Page in Studio, verify its sections and ensure a single page heading. Compare the public root with the approved design and check for duplicate shell or stale template content. For a blog, follow the menu and a Home CTA to the assigned archive, visit a category and an article, then return via breadcrumbs. Check navigation to a second page when present, the empty state, old paths with query strings, and unintended redirects. Test desktop and mobile, including the drawer. For a package without site-write authority, verify the unassigned fallback separately and mark site assignments untested.

## Post-handoff Core block & CSS compatibility matrix

Verify both existing template layouts and newly inserted Core blocks with all theme stylesheets active on an isolated test fixture (capture `NOT RUN` for any item omitted):

- Insert a 3-column equal Row and a 7 / 5 `grid_12` Row inside both an entry page and a product template; verify computed column widths and track proportions at 1440, 820, and 390 px, and verify breakpoint thresholds at 767/768 px and 1023/1024 px.
- Verify Stack responsive gaps across desktop, tablet, and mobile and per-side mobile Padding edits without altering desktop vertical rhythm or unselected edges.
- Confirm single-step Undo restores inserted preset structures atomically and existing delivered pages render identically without horizontal overflow.

## Offline demo V2 taxonomy checks

- **Capability gate:** Run `opendash theme demo capabilities --json` on both the authoring and destination binaries before V2 packaging or clean-install verification. Require exit `0`, valid JSON without duplicate keys, `ok == true`, integer `2` in `demo_versions`, `term_descriptions == true`, and `term_groups == true`. Reject exit-0 help text or partial flags.
- **Artifact separation and clean install:** Keep the theme ZIP, offline demo directory (`demo.json`, `blueprint.json`, `assets/`, optional `layouts.json`, V2 `terms.json`), SHA-256 checksums, and Reading Blueprint separate. Verify theme-only ZIP installation leaves content and Reading unchanged. On a fresh isolated destination with the matching theme and Commerce configuration active, run `theme demo preview` (confirm V2 `counts.term_groups`, `counts.term_descriptions`, `counts.term_values`, and `term_selection`), apply with the destination-specific `--expect DIGEST`, and run Reading `dry-run` before create-only `apply`. Never retry a conflict with `upsert`.
- **Data integrity and Admin editability:** Reconcile terms by `(taxonomy, locale, slug)`, verify Repeater item order, nested CTA links, category descriptions, and `$media` reverse references after DB reopen, run SQLite `PRAGMA integrity_check` (`ok`) and `PRAGMA foreign_key_check` (empty), verify Reading assignments and public rendering, and edit, save, and reopen a near-limit Repeater term via Admin on an isolated test site. Keep actual URLs, credentials, and private data out of public QA records.
