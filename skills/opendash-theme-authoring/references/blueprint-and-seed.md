# Separating Demo Content with `blueprint.json` & `opendash seed`

## 1. Core Invariant: Never Hardcode Demo Content Into Theme Templates

OpenDash preserves user content across theme switches. A theme package (`themes/<slug>/`) must:
- Render real CMS database content (`entry`, `entries`, `menus`, `term`).
- Degrade cleanly on a fresh/empty database (no broken image tags, no crashes when an optional menu or selected entry is unset).
- Ship Stitch demo content, sample media, navigation menus, and contact forms in a **separate** `blueprint.json` (`SiteBlueprintV1`).

Inspect the live blueprint JSON Schema on any host via `opendash schema blueprint`, MCP `schema_get` (`kind: "blueprint"`), or MCP resource `opendash://schemas/blueprint`.

---

## Optional starter content and portable keys

**Theme only.** Install a reviewed theme ZIP using the existing lifecycle. Activate only when authorized. Stop here for an existing site that needs presentation alone. Keep starter JSON separate from theme files. The larger general-purpose example below can change settings and is unsuitable for starter import.

**Portable content.** Use whole values only in matching schema fields, including nested groups, repeaters, Builder props, product and entry fields, and previously declared theme options when maintaining an existing site. Omit `theme.options` for new themes. Read the live schema first.

| Value | Destination | Stored value |
| --- | --- | --- |
| `$entry:page:about` | entry_ref permitting page | Local entry ID |
| `$product:vase` | entry_ref permitting product | Local product entry ID |
| `$term:product_cat:ceramics` | term_ref for product_cat | Local term ID |
| `$menu:primary` | select backed by menus | Menu key |

Lookups use the document locale or the effective default for global fields. Declare each target once. A target can appear later in the same Blueprint. Multiple products may share a category or tag. Avoid cycles, wrong kinds, inactive targets, duplicate resolved list items and cross-locale assumptions. Existing numeric IDs are site-specific. Keep text, HTML, URLs and raw templates literal. Continue using the documented media and form placeholders. Additional content:read permission is needed for reference lookup.

This optional `starter.json` creates a draft page for a site with two existing products in the target locale. The manual list preserves their order. Review the exact slugs and permissions before use.

```json
{
  "blueprint_version": 1,
  "entries": [{
    "content_type": "page", "slug": "collection", "title": "Collection", "status": "draft",
    "builder_blocks": [{
      "block_id": "core/list", "id": "featured",
      "props": {"query_mode": "manual", "pagination_mode": "none", "include_ids": ["$product:vase", "$product:bowl"]}
    }]
  }]
}
```

**Optional import.** Verify the active theme, then use the [dedicated starter operation](remote-operations.md#portable-content-and-static-audit). Only create entries, terms, forms, menus, media or products on an already enabled shop. Set only vacant home and slot assignments. Existing active media can be referenced by `media_id` without changing metadata. Duplicate inline images are conflicts. Site configuration, activation, theme options, schemas and Commerce setup stay separate. After import read back the actual IDs, open and save on a disposable Builder document, preview and check the public route if publishing was approved.

## 2. Canonical `SiteBlueprintV1` Structure (`blueprint.json`)

Every field below matches Rust `opendash-core::blueprint::SiteBlueprintV1` and `opendash-core::contact::FormSchema`:

```json
{
  "blueprint_version": 1,
  "site": {
    "title": "Acme Studio",
    "tagline": "Precision Digital Craft",
    "timezone": "UTC",
    "content_language": "en",
    "cms_locale": "en"
  },
  "theme": {
    "activate": "folder:acme-theme",
    "design_tokens_override": {
      "colors": {
        "primary": "#0f766e"
      }
    }
  },
  "media": [
    {
      "key": "hero_cover",
      "file": "media/hero-cover.webp",
      "title": "Workspace Hero",
      "alt": "Architectural studio workspace"
    }
  ],
  "contact_forms": [
    {
      "slug": "project-inquiry",
      "title": "Project Inquiry",
      "status": "active",
      "schema": {
        "version": 1,
        "reply_to_field": "email",
        "fields": [
          { "key": "name", "label": "Full Name", "kind": "text", "required": true, "col_span": 6 },
          { "key": "email", "label": "Work Email", "kind": "email", "required": true, "col_span": 6 },
          { "key": "message", "label": "Project Brief", "kind": "textarea", "required": true, "col_span": 12 }
        ]
      }
    }
  ],
  "content_types": [],
  "field_groups": [],
  "taxonomies": [],
  "terms": [
    { "taxonomy": "category", "slug": "engineering", "name": "Engineering", "locale": "en" }
  ],
  "entries": [
    {
      "content_type": "page",
      "slug": "home",
      "title": "Home",
      "status": "published",
      "page_layout_key": "landing",
      "builder_blocks": [
        {
          "id": "home-sec-1",
          "block_id": "core/section",
          "props": { "tag": "section", "content_width": "full" },
          "children": [
            {
              "id": "home-cta-form",
              "block_id": "core/contact-form",
              "props": { "form_id": "$form:project-inquiry" }
            }
          ]
        }
      ]
    },
    {
      "content_type": "page",
      "slug": "blog",
      "title": "Blog",
      "status": "published"
    },
    {
      "content_type": "post",
      "slug": "design-systems-at-scale",
      "title": "Design Systems at Scale",
      "status": "published",
      "excerpt": "How deterministic tokens keep multi-surface products coherent.",
      "terms": [
        { "taxonomy": "category", "slug": "engineering" }
      ],
      "fields": {
        "featured_image": "$media:hero_cover",
        "body": "<p>Article body prose...</p>"
      }
    }
  ],
  "menus": [
    {
      "key": "primary",
      "title": "Primary Navigation",
      "slot": "primary",
      "items": [
        { "label": "Home", "url": "/" },
        { "label": "Blog", "url": "/blog" },
        { "label": "Engineering", "taxonomy": "category", "term_slug": "engineering", "children": [{ "label": "Deep Dive", "entry_slug": "design-systems-at-scale", "content_type": "post" }] }
      ]
    },
    {
      "key": "footer",
      "title": "Footer Navigation",
      "slot": "footer",
      "items": [
        { "label": "Search Notes", "url": "/?s=tokens" }
      ]
    }
  ],
  "reading": {
    "home_page_slug": "home",
    "posts_page_slug": "blog"
  }
}
```

### Strict Rust Validation Rules & Placeholder Syntax
- **`entries[]`:** Always use `"content_type"` (never `type_key`). Pass `"terms"` as a **JSON array** of `{ "taxonomy": "<snake_key>", "slug": "<term_slug>" }` objects (never a dictionary map). Put custom/body/media values inside `"fields"` (note `excerpt` also injects into `fields` and accepts `<= 2000` chars). `page_layout_key` is only allowed when `"content_type": "page"`.
- **Recursive `$media:` & `$form:` Placeholders:** Any string value equal to `"$media:<media_key>"` or `"$form:<form_slug>"` inside `entries[].fields` or `entries[].builder_blocks` resolves automatically to the ingested media ID or contact form ID string during `seed` / `blueprint apply`.
- **`media[]`:** Max `64` items; unique `key` (`[a-z0-9][a-z0-9_-]*`, `<= 64` chars). Provide **exactly one** source per item: `"file"` (`1..=512` chars relative to `--assets-dir`, **offline CLI only**), `"media_id"` (existing positive media ID from `upload_media`), or `"data_base64"` + `"content_type"` (`"image/png" | "image/jpeg" | "image/webp"`, `<= 8 MiB` decoded). Use **`"alt"`** (not `alt_text`), `<= 240` chars without control characters.
- **`contact_forms[]`:** Strictly uses nested `"schema": { "version": 1, "reply_to_field"?, "fields": [...] }` (`#[serde(deny_unknown_fields)]`). Each `FormField` takes `key` (`snake_key <= 32` bytes; cannot be `"form_version"`, `"nonce"`, `"honeypot"`), `label`, and `kind` (`"text" | "email" | "textarea" | "select" | "checkbox"`), plus optional `required`, `options`, `placeholder`, `default_value`, `col_span`. Optional form `status` is `"active" | "disabled"`.
- **`menus[]`:** Both `"key"` (`[a-z0-9_-]{1,64}`, hyphens allowed) and `"title"` are required on every menu object; optional `"slot"` assigns it to the active theme's slot. Multiple menus (`>= 2`) under `origin_provenance = "blueprint"` are supported. Each item uses `label`, optional `locale`, optional nested `children` (depth `1..=8`, `<= 200` items/menu), and **exactly one** target: `url` (portable single-slash root-relative `/path`, `/loc#form`, `/?s=q` rendered without `target="_blank"`, or `http(s)://...`), `entry_slug` (+ optional `content_type`), or `taxonomy` + `term_slug`.
- **Automatic Sync & Single-Locale Switch:** `site.content_language` updates single-locale sites (rejected with `409 Conflict` if `multilingual_enabled = 1`), syncs `site_general_settings_locales`, aligns installed `cms_locale`, and `blueprint apply` automatically syncs `permalink_route_claims` + rebuilds `entry_search_fts` at commit without separate Admin API post-sync scripts. Built-in `post` includes `ContentSupport::Excerpt` (`<= 2000` chars) and renders explicit `excerpt` untruncated.

---

## 3. Applying Blueprints, Remote Media & Day-2 Contact Forms CRUD

1. **Offline CLI Seed (for isolated temporary QA sites — supports `media[].file`):**
   ```bash
   opendash seed path/to/fixture-dir --dry-run --json
   opendash seed path/to/fixture-dir --mode upsert --json
   ```
   Or apply a `blueprint.json` with an explicit media assets folder:
   ```bash
   opendash blueprint apply blueprint.json --assets-dir ./seed-assets --dry-run
   opendash blueprint apply blueprint.json --assets-dir ./seed-assets --mode upsert
   ```
   Note: `opendash seed` is strictly offline-only (rejects `--url` / `--token`).

2. **Live Remote HTTP & MCP (`POST /api/v1/blueprint/apply` & `blueprint_apply`):**
   - Use Scoped Token (`full_stack_developer`) against **`POST /api/v1/blueprint/apply?dry_run=true&mode=upsert`**, `opendash blueprint apply blueprint.json --url <url> --token "$OPENDASH_TOKEN"`, or MCP tool **`blueprint_apply`** (`/api/admin/blueprint/apply` rejects Scoped Tokens and is reserved for Admin Cookie / legacy Admin tokens).
   - Remote mode forbids `--assets-dir` and `media[].file`; provide `"media_id"` or `"data_base64"` + `"content_type"` (`image/png | image/jpeg | image/webp`) instead. `BlueprintApplyReport` returns mapped `media_ids` and `form_ids`.
   - Always preview with `dry_run: true` first before mutating a live database, and keep newly seeded pages on existing production sites as `"status": "draft"` unless the owner explicitly requests publishing demo pages.
   - Manage contact forms after initial seeding via MCP (`list_contact_forms`, `create_contact_form`, `update_contact_form`, `delete_contact_form`) or `/api/v1/contact/forms*` (`ETag: "vN"` / `If-Match`; explicit `id > 0` & `version >= 1` required; Bearer deletion of Google Sheets-backed forms returns `403`).

## Reading assignments after import

Before using the two assignments above, check `properties.reading.properties.posts_page_slug` in the target Blueprint schema via `opendash schema blueprint`, REST `GET /api/v1/schemas/blueprint` or the MCP resource `opendash://schemas/blueprint`. Older hosts can silently ignore this key. On those hosts omit it, import the Pages and follow [Homepage and Posts page](remote-operations.md#homepage-and-posts-page) to assign the blog with the destination IDs and current version.

Use `reading.home_page_slug` and `reading.posts_page_slug` for distinct published Pages in the default locale. Set the landing `page_layout_key` on Home and keep editable sections in `builder_blocks` with portable references. The blog Page supplies the archive URL. Leave a slug absent or null to preserve its current assignment. Starter fills only unassigned roles. Preview before applying and confirm both Reading selections and public URLs afterward. Never ship source-site IDs.

## Offline Theme Demo Packages (V1 and V2 Taxonomy Data)

Keep the theme ZIP (`themes/<slug>/`), offline demo package (`blueprint.json`, `assets/`, optional `layouts.json`, optional V2 `terms.json`, `demo.json`), SHA-256 checksums, and Reading Blueprint (`reading.json`) separate. Before any V2 export or clean-site apply, probe the actual binary on each side and reject help text (even with exit 0), partial capabilities, missing integer version `2`, or malformed JSON before creating outputs or touching the destination. Never silently drop taxonomy selectors or downgrade V2 to V1; keep explicit V1 workflows without taxonomy selectors on V1 hosts.

```sh
opendash theme demo capabilities --json
opendash --site "$AUTHOR" theme demo export "$DEMO" --target index --term-description category --term-group product_cat:faqs --json
opendash --site "$DESTINATION" theme demo preview "$DEMO" --json
opendash --site "$DESTINATION" theme demo apply "$DEMO" --expect "$DIGEST" --json
opendash --site "$DESTINATION" blueprint apply reading.json --mode create_only --dry-run --json
opendash --site "$DESTINATION" blueprint apply reading.json --mode create_only --json
```

- **Discovery contract:** `theme demo capabilities --json` runs without a site or database and must return `ok == true`, `demo_versions` containing integer `2`, `term_descriptions == true`, and `term_groups == true`.
- **Selection and coverage (`--term-description`, `--term-group`):** Repeatable up to `32` selectors each (`TAXONOMY` and `TAXONOMY:LOCAL_KEY`, independent of `--target` up to `64`). Reject export-only flags on `preview` and `apply`. Each selected taxonomy must be active, declared, public, and have at least one explicit `blueprint.json` term in the default locale (`terms.json` covers every selected `(taxonomy, locale, slug)` tuple exactly once; implicit product terms never acquire exported rows).
- **Portable term schema and values:** Selected groups must be active user-owned groups with one `taxonomy_term eq TAXONOMY` rule and matching target, using only the 14 portable Term types (`text`, `textarea`, `number`, `range`, `boolean`, `url`, `link`, static `select`, `checkbox`, `radio_buttons`, `group`, `repeater`, image `media`, image `gallery`), recursive `Editor/Editor/Public` ACLs (omitted ACL defaults accepted), no `conditions` or `options_source`, primitive-only defaults, strict URL validation on defaults and nested `url`/`link` CTAs, recursive `$media:<key>` (smallest lexicographical alias key; no duplicate resolved gallery identities), trimmed `<= 500` char descriptions (LF only control char), no explicit `null` anywhere in `terms.json`, and recursive duplicate-key rejection on raw manifest and sidecar bytes.
- **Editability and create-only transaction:** Enforce `<= 512` sidecar terms, `<= 2 MiB` `terms.json` within the `8 MiB` aggregate JSON budget, and Admin headroom limits of **15 KiB per term PATCH** and **511 KiB per normalized group PUT** after media resolution. V2 `preview` rehearses group creation, media staging, content/terms/implicit-term required-field enforcement, and layouts in one rolled-back savepoint and binds destination state to `digest`; `apply --expect "$DIGEST"` commits in one create-only transaction (never retry with upsert). Inspect `counts.term_groups`, `counts.term_descriptions`, `counts.term_values` (non-empty maps only), and `term_selection`. Review literal prose, URLs, and asset rights before handoff, and run `reading.json` dry-run before create-only apply.
