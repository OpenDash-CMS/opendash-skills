# Choose operations on the connected site

Use an explicit supported token preset or a least-privilege scope list. V1 rejects the retired `admin` scope and requests without a preset or scopes. Check each operation on the connected host.

Use the authorized connection to the confirmed origin. Keep the Bearer credential in its secret store. Use HTTPS off loopback. A local CLI, direct site files and a specific PAT preset are optional. Never change transport to bypass a denied permission.

- HTTP MCP — use the client's initialized session on /mcp with mcp:access plus operation scopes. Read tools/list and each inputSchema. Use resources/list before relying on opendash://docs/ai or schema resources. Check JSON-RPC error and result.isError before parsing result.content text. A successful HTTP response alone proves nothing.
- REST — read GET /api/v1/openapi.json with site:read and confirm actual responses. Some hosts omit icons from OpenAPI. Probe the documented read route below. Never guess a write endpoint.
- Stdio — use its own advertised list. Do not assume HTTP tools or authentication. Use authorized REST for missing capabilities only when available. Otherwise report BLOCKED and give the exact missing operation.
- Record version when exposed, active slug, locale, enabled features, relevant permissions, schema IDs, overrides and revision evidence without secrets. A missing tool, unsupported schema and forbidden action are different findings.

## Operations

REST paths below follow /api/v1. T means /themes/{slug}, B means /entries/{type_key}/{id}/builder and E means /content-types/{type_key}/entries. R means site:read. Scopes are minimum operation requirements subject to role, configuration and additional resource checks. Theme code requires an authorized administrator.

| HTTP MCP | REST | Scope |
| --- | --- | --- |
| site_overview, list_themes | GET /site/overview, GET /themes | R |
| site_overview (reading), update_reading_settings | GET then PUT /settings/reading | R for read, design:write for update |
| list_blocks, list_patterns | GET /blocks, GET /patterns | R |
| get_block_schema | inspect items[].schema for matching block_id in GET /blocks | R |
| schema_get | GET /schemas/{kind} | R |
| list_field_types, get_field_type_schema | GET /field-types, GET /field-types/{type} | R |
| list_field_sets, get_field_set_schema | GET /field-sets, GET /field-sets/core/{key} | R |
| list_theme_icons | GET T/icons | R |
| create_theme, fork_theme | POST /themes, POST T/fork | theme_code:write |
| list_theme_files, read_theme_file | GET T/files, GET T/files/{path} | R |
| write_theme_file, write_theme_files | PUT T/files/{path}, POST T/files/batch | theme_code:write |
| validate_theme, preview_theme_route | POST T/validate, POST T/preview | R |
| no identical preview asset tool | GET T/assets/{path} | Admin + R |
| activate_theme | POST T/activate | design:write |
| get_template_document | POST /template-document | R |
| update_template_override | PUT /template-overrides | design:write |
| update_design_tokens, update_theme_options | GET then PUT /design-tokens or /theme-options | R for reads, design:write for writes |
| manage_menu | GET /menus, POST /menus, PUT /menus/{id}, PUT /menus/slots | R for reads, design:write for writes |
| list_entries, get_entry | GET E, GET E/{id} | content:read |
| create_entry, update_entry, publish_entry | POST E, PUT E/{id}, POST E/{id}/publish | content:write, separate content:publish for publish |
| get_page_outline, preview_page | GET B/outline, POST B/preview | content:read |
| compose_page_from_patterns, patch_page_blocks | POST B/compose, PATCH B/nodes | builder:write |
| list_media, upload_media, update_media_metadata | GET /media, POST /media, PATCH /media/{id} | content:read for reads, media:write for writes |
| theme_audit | POST T/audit | Admin + R + content:read |
| theme_starter | POST T/starter | Admin + design:write + content:read + payload scopes including content:write, content:publish or media:write as applicable |
| blueprint_apply | POST /blueprint/apply | design:write plus resource scopes |

## Portable content and static audit

Check the **selected transport** on every connection. REST needs the exact POST path in OpenAPI. For HTTP MCP or connected stdio inspect `tools/list` for each advertised tool's required arguments, property types and a default-false `apply` for starter. Local stdio discovery cannot prove remote support. Probe the connected site. On unavailable tools, 403, incompatible schemas, ambiguous results or connection loss, stop that operation. Never fall back to `blueprint_apply`, upsert, seed or another credential. Keep the existing theme-only flow independent.

Use these `tools/call` params. For REST send only the arguments object without `slug`, using the theme ID in the URL.

```json
{"name":"theme_audit","arguments":{"slug":"sample-store"}}
```

```json
{"name":"theme_starter","arguments":{"slug":"sample-store","blueprint":{"blueprint_version":1,"entries":[{"content_type":"page","slug":"about","title":"About","status":"draft"}]}}}
```

**Audit.** Optionally include `revision_id` and an inline `blueprint` object. Specify an exact revision when several inactive candidates exist. Match `schema_version: 1`, theme ID, revision and digest. Inspect counts, check states, truncation and diagnostics by code, target and path. Errors fail, warnings or incomplete coverage need review. Inactive themes skip live entry documents. Dynamic calls may require manual inspection. A successful HTTP response can contain a failed audit. Static checks never certify install, reinstall or browser results.

**Starter.** Confirm the target is active. Preview first, omitting both apply and token. Inspect `creates`, `conflicts` and `expires_in_seconds`. Stop if empty, conflicting or missing the token. Only after explicit owner approval repeat the exact request with `"apply":true` and `"preview_token":"<fresh value>"` beside `blueprint`. Use the same site, actor and credential. Tokens are single-use, expire within ten minutes and do not survive restart or restore. Treat previews as secrets. On 409 `starter_preview_stale` or `starter_conflict`, inspect changes, then request a new preview. Even unrelated edits can invalidate it. After uncertain outcomes check actual data before doing anything further. See [typed keys and allowed sections](blueprint-and-seed.md#optional-starter-content-and-portable-keys).

The connected CLI uses `OPENDASH_URL` and `OPENDASH_TOKEN`. Only the client reads local files.

```sh
opendash theme audit sample-store --blueprint starter.json --json
opendash theme starter sample-store starter.json --json
# Separately after approval
opendash theme starter sample-store starter.json --apply --preview-token "$PREVIEW_TOKEN" --json
```

The [Python example](../examples/remote_theme_client.py) also supports these commands on a disposable loopback site. Set the credential outside chat. Run one operation at a time and keep preview output out of logs. Use either `rest` or `mcp` consistently.

```sh
python3 remote_theme_client.py "$OPENDASH_URL" mcp discover
python3 remote_theme_client.py "$OPENDASH_URL" mcp audit sample-store --blueprint starter.json
python3 remote_theme_client.py "$OPENDASH_URL" mcp starter sample-store --blueprint starter.json
# Only after approval, inject OPENDASH_PREVIEW_TOKEN securely for this invocation
python3 remote_theme_client.py "$OPENDASH_URL" mcp starter sample-store --blueprint starter.json --apply
```

Audit exit codes are 0 for pass, 1 for fail, 2 for review and 3 for execution error. The separate `service` and `shop` recipes write general Blueprint fixtures to disposable targets. Never use those recipes as starter substitutes.

## Worked example — change one file on an inactive test theme

1. Check the target is inactive, the path belongs to the approved change and no Studio override shadows it. Use site_overview and list_themes. Check GET /blocks or send these MCP tools/call params one at a time.

```json
{"name":"list_blocks","arguments":{}}
```
```json
{"name":"get_block_schema","arguments":{"block_ids":["core/heading","core/image"]}}
```

2. Inspect list_theme_files and read_theme_file for slug sample-store, path assets/hero.css. For REST use GET /api/v1/themes/sample-store/files/assets/hero.css. Preserve the complete original and ETag privately. Verify the file is referenced by the target template and only contains the approved hero rule. Merge any unrelated declarations untouched. Confirm the requested color. This example assumes the owner chose the primary color and the target manifest and rendered CSS define --od-color-primary. If missing, resolve the choice before editing.
3. For an existing file PUT that same URL with If-Match set to the exact returned ETag and JSON body below. For an authorized new file after confirming absence use If-None-Match: *. Never treat a denied read as absence.

```json
{"content":".shop-hero { color: var(--od-color-primary) }"}
```

The alternative MCP write_theme_file arguments are slug, path and content. Its current schema has no conditional header. Re-read before writing. Use a controlled isolated copy with no competing writers or a conditional REST write. Otherwise stop. Atomic batch validation does not by itself prevent overwrites.

4. Read back the complete file. Run validate_theme with slug, then preview_theme_route with slug and route "/" or POST T/validate and POST T/preview with {"route":"/"}. Check rendered markup, loaded CSS and browser layout. Confirm the active slug has not changed. If MCP only returns HTML and assets cannot be rendered, mark visual verification BLOCKED. If recovery is authorized, restore the original only after matching the just-written revision, then validate and preview again. Stop on an intervening edit.

## State and recovery

- Keep manifest design_tokens separate from global overrides. Resolve menu slots from live configuration. Skip theme option writes for new themes. Read existing options before a migration. Preserve unrelated values and version. Read template source_token and preserve Studio edits. If a version or current values cannot be obtained, do not invent them.
- Use outline → preview → scoped patch → preview with current version, stable node IDs and supported ops. Builder saves and immediate content types may be public immediately. For draft_publish entries keep draft and publish separate. Use actual media IDs and alternative text. Keep demo data outside theme files.
- On 401 preserve the draft privately and renew the connection. On 403 stop that operation. On 409/412/428 re-read, compare and reconcile before any new write. Never remove preconditions to force success. On timeout inspect state first. On validation errors keep diagnostic paths and correct the smallest affected input.
- For icons page through revision and cursor, restart on stale revision and verify the final name. For fields match context, nesting and flags before selecting a variant. For Commerce require active IDs and a valid context. See [Commerce](commerce-remote.md) and [field examples](remote-site-assembly.md). Never apply demo blueprints to production.

## Folder icons and editability

Use the [executable client](../examples/remote_theme_client.py) with the selected read-only transport. Keep audit, starter and icon discovery independent.

```python
caps = discover(send, "rest")
icons = icon_summary(send, "rest", "demo-shop")
# With an authorized audit response
inventory = summarize_editability(audit)
```

Use `"mcp"` for MCP. Check `discover_icons(send, transport)` before direct calls. REST advertises GET with site:read. MCP requires list_theme_icons plus mcp:access. Read list_themes or GET /api/v1/themes before and after. Join selection to exactly one revisions row using both theme_id and revision_id. Audit by theme ID and revision. Use only the matched folder_slug for icons. No folder means no preview evidence. Discard results on selection or folder drift. An edited folder may differ from the audited revision.

Follow at most 64 pages of 50 items using the original revision, then recheck the first page. Discard on stale_revision (409), inconsistent responses or looping cursors. A 403 is a permission or scope failure. Do not switch transports automatically. Missing capabilities or unknown versions mean unsupported. Partial or incomplete coverage requires review. Store only scope, coverage, revision, source counts and provider IDs. Never retain tokens, SVGs or raw responses.

Both versions of the audit inventory are read-only. Join targets by (check, target) and blocks by their path. Count named and opaque independently. Count structure or locked effective_policy once per block, including inherited restrictions. A protected descendant alone does not lock an ancestor. Report each literal reference occurrence by kind. A fixed ID is an observation that needs mapping checks. Preserve the original status and not_run checks. Missing inventory gives unknown counts and truncated inventory gives observed counts only.

For large sites use the client's `portability(send, "rest", "audit", slug, revision=revision)` or select `"mcp"`. The client discovers support per transport. An older server returns V1 with up to 500 retained blocks. A V2 server accepts `{"inventory_page": {}}` alongside the revision and optional Blueprint. Use the same arguments and `{"inventory_page": {"cursor": "<next_cursor>"}}` until the cursor is null. A page has at most 200 targets, 500 blocks and 500 references within 512 KiB. Join rows in order across pages. Verify the snapshot and start ordinal before using them. Abort on a changed snapshot, missing rows or failed request. Retry from discovery only after resolving the cause.

The client stops after eight pages or 4 MiB. Pass `continue_audit` a callable that asks for confirmation after each batch and returns a boolean. Never infer complete coverage from a partial result. A scan interrupted by a site budget remains incomplete even after the last page. The standalone CMS CLI still uses V1 by default.

## Homepage and Posts page

Apply this to authorized site assembly, including migrations. A theme install alone leaves assignments and content untouched.

1. Discover permissions, locale, current Reading values and version. Record both IDs, public routes, layout keys, effective template documents with their overrides, menu versions and rollback copies. Reuse an appropriate existing Page. If a published assignment would change outside scope, retain it.
2. For Home, use an editable Page body and a declared landing or full-width `page_layout_key` with one `core/entry-content` outlet. Keep shared chrome in the layout and leave `index.html` usable before setup. Migrate the effective block tree with its order, properties and bindings. Preview, check validation and compare the saved tree. Preserve the old override during cutover.
3. For a blog, choose a different published Page in the same locale. The Posts page supplies the post archive URL. Its stored body is preserved but the archive template renders the listing. Keep the primary archive loop, pagination and taxonomy links. Use the real page URL in navigation.
4. Check publication authority before publishing either Page. For authorized Blueprint imports, check [Reading assignments](blueprint-and-seed.md#reading-assignments-after-import) first. When both slugs are supported and match after import, skip the extra settings write. For manual assignment or older hosts use the following steps. Resolve IDs on this site. Read `GET /api/v1/settings/reading` or `site_overview.reading` and confirm the intended locale. On hosts limited to the default locale, use a supported locale-aware interface for other locales. Send both `homepage_page_id` and `posts_page_id` together, preserving any unchanged assignment. For REST use `PUT /api/v1/settings/reading` with `If-Match: "vN"` for the current version N. For MCP call `update_reading_settings` with the two IDs and integer `version`. An omitted assignment can clear it. Stop on a conflict, read again and reconcile before retrying.
5. Read back both assignments and published states. Update affected menu items, CTAs, breadcrumbs, template parts, overrides and QA routes. Check old URLs and queries for a single redirect before proposing a manual rule. Run [Reading QA](../../opendash-theme-qa/references/verification-matrix.md#reading-routes). For rollback restore the previous pair using a fresh version while Pages still exist, then restore affected links and layouts with conflict checks. Never delete a user's Page or reset unrelated overrides.
