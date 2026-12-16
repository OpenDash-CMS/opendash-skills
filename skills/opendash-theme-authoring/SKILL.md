---
name: opendash-theme-authoring
description: Guides authoring, customizing, and validating OpenDash CMS Theme Format V1 packages, Studio blocks, patterns, templates, functions.js, localization, and demo blueprints.
---

# OpenDash Theme Authoring (`opendash-theme-authoring`)

Use the [Core-first editing map](../opendash-theme-design/references/core-first.md) for each section. Deliver new themes with zero Theme Options. Preserve existing settings during maintenance unless migrating them is in scope. Verify replacements and document any explicitly requested exception.

Use for implementation inside the [theme workflow](../opendash-theme/SKILL.md) or for a scoped technical request. Use the configured MCP or REST connection first for a remote target. Local steps apply only to explicitly local work.

## Remote authoring

1. Read [operation matrix, examples and recovery](references/remote-operations.md). Discover the actual target, transport, tools, scopes, active blocks, field variants and icons. Live schemas win over bundled hints. If the host contradicts a required contract, stop that change and report the mismatch.
2. Preserve a baseline, existing Studio overrides and edits. For new work create or fork an inactive theme. Never modify a built-in package. For narrow tasks edit only authorized resources.
3. Use the references below to implement tokens, templates, parts and editable Builder sections. Validate fields against context. Avoid extra dependencies. Keep content, menus and assets separate from presentation.
4. Validate, read back, preview and run [QA](../opendash-theme-qa/SKILL.md). Stop before public changes without explicit approval. Return changes, evidence, unavailable operations and recovery instructions.

For portable themes use [typed references and separate optional starter data](references/blueprint-and-seed.md#optional-starter-content-and-portable-keys). Discover [theme_audit and theme_starter](references/remote-operations.md#portable-content-and-static-audit) before relying on either. Keep general-purpose Blueprint writes separate.

## Modular Reference Map (Load Only What You Need)

- Offline lookup by ID for blocks, expanded fields, types and sets [core-catalog.json](references/core-catalog.json). Load only relevant records. Always recheck active schemas before writing.

- Package layout, `theme.json` fields, auto-discovery, `templates/plugins/` & asset paths: [theme-contract.md](./references/theme-contract.md)
- CMS route-to-template wrapping (`page.html` + Commerce), `<head>` CSS cascade, Core block DOM/JS output, lifecycle traps (`assets[]`, media limits), and Capability Matrix: [cms-rendering-architecture.md](./references/cms-rendering-architecture.md)
- Core blocks, `ThemePattern` restrictions & custom `block.json`: [studio-blocks-catalog.md](./references/studio-blocks-catalog.md)
- Full HTML5 templates, flexible `<!-- od:layout {"key":"main"} -->`, `template-part/`, optional `templates/{plugins,commerce}/` overrides & MiniJinja helpers (`od_query`, `od_query_page`, `od_customer`, `od_products`, `od_product`, `od_product_reviews`, `od_cart`, `od_money`): [templates-and-helpers.md](./references/templates-and-helpers.md)
- `design_tokens` (`--od-{color,font,radius,spacing,shadow}-*` + `--od-token-*`), `"tailwind": "runtime"`, self-hosted fonts/CSS/JS, `functions.js` & auto `.po` → `.mo`: [assets-js-and-functions.md](./references/assets-js-and-functions.md)
- Separating sample content, menus, media & forms into `blueprint.json` / `opendash seed` / `/api/v1/blueprint/apply`: [blueprint-and-seed.md](./references/blueprint-and-seed.md)
- End-to-end remote live website assembly (`/mcp` + `/api/v1/*`): [remote-site-assembly.md](./references/remote-site-assembly.md)
- Commerce schema, bindings, icons, diagnostics and transport coverage [commerce-remote.md](./references/commerce-remote.md)

---

## Standard Authoring Procedure

For populated sites, follow [Homepage and Posts page](references/remote-operations.md#homepage-and-posts-page) before approving Home. Preserve the current site settings during theme-only work.

### Optional local filesystem / CLI workflow
1. Scaffold or create `themes/<slug>/` (`opendash new theme <slug>` when binary is built). Keep `<slug>` `<= 64` lowercase `kebab-case` characters (`[a-z0-9-]`) whenever shipping custom `blocks/`.
2. Omit `options`. Define `design_tokens`, `menus`, `part_formats`, `part_editor`, `page_layouts`, `patterns`, `styles`, `scripts`, and optional `declarations` (CPTs, taxonomies, field groups) in `theme.json`.
3. Compose `template-part/header.html` and `template-part/footer.html` (prefer `"blocks"` format for Studio Mode 1 editability; **never** place `<!doctype>` or `<html>` in `template-part/*.html`).
4. Author root templates (`index.html`, `page.html`, `single.html`, `archive.html`, `taxonomy.html`, `search.html`, `404.html`, plus CPT/taxonomy variants), optional `templates/plugins/<plugin_id>/*.html` or optional [Commerce HTML overrides](references/commerce-remote.md) (when customizing beyond built-in Core Commerce views + global `/assets/opendash-commerce.{css,js}` shell; see built-in `cms/crates/opendash-server/src/builtin_themes/opendash-storefront/`), and `page-layouts/*.html` (either pure MiniJinja with `{{ od_content() }}` / `{% extends %}` / `od_customer()` or with `<!-- od:layout {"key":"main"} -->` for Studio Mode 2 editing). Trusted templates can execute code. Never import unreviewed scripts, handlers or frames from a reference.
5. Reuse the **`core/*` blocks** first (including `core/icon`, Bento 2D/Glass/Gradient/Video surfaces, editorial/mono typography, off-canvas drawer `core/menu`, marquee `core/logo-strip`, `1..6` slides `core/slider`, `core/{badge,stats,testimonial,feature-list,pricing-card,spec-list,toc,embed,countdown}`, `core/{product-list,product-categories,product-search,product-gallery,product-buy-box,cart-badge,mini-cart,related-products,product-reviews}`, `core/list` `query_mode: "manual"`, `core/html`, and `core/template-part`); create `blocks/<kebab-slug>/{block.json,render.html}` (up to `256` theme blocks, optional `blocks/<kebab-slug>/_helper.html` partials for `{% include %}`) only for bespoke visual sections. Keep the 25 context-bound core blocks out of `patterns/*.json`.
   Check [Accordion category binding](references/studio-blocks-catalog.md#accordion-with-category-data) before adding category-specific parts and [Commerce query modes](references/commerce-remote.md#product-lists) before composing Shop.
   Apply the [list pagination rules](../opendash-theme-design/references/core-first.md#list-pagination) per block. Set `pagination_mode: "none"` for supporting `core/list` blocks where supported. Preserve navigation for the main results.

6. Package self-hosted `.woff2` fonts (`FONT-LICENSES.txt`), `assets/style.css`, progressive-enhancement `.mjs` modules, and optional audio/3D/PDF (`mp3`, `wav`, `ogg`, `glb`, `gltf`, `pdf`) under `assets/` with **zero external CDN loads**. If adding `functions.js` (Boa script mode — **no** `export`/`import` syntax), declare `"functions": {}` in `theme.json`.
7. Extract & compile translations (`--l10n-extract` / `--l10n-compile`) if localizing strings.
8. From the installed opendash-theme-authoring skill directory validate the theme folder or ZIP before previewing.
   ```bash
   python3 scripts/check_theme_quality.py THEME_DIR_OR_ZIP --zero-theme-options
   ```
   Replace `THEME_DIR_OR_ZIP` with the path. Add `--opendash-bin` with the binary path when available. For an existing theme with retained settings, run the compatibility check without `--zero-theme-options` and record the remaining fields.

Before choosing plugin artwork, check [live folder icons and editability](references/remote-operations.md#folder-icons-and-editability). Check [responsive grids and transaction styles](references/commerce-remote.md#responsive-grids-and-transaction-styles) against the actual site. A catalog pin alone cannot establish these capabilities.

For a large audit, discover `x-inventory-page-version: 2` on the REST operation or `inventory_page` on the MCP tool. Request an empty inventory_page object first, then pass the exact next_cursor as its cursor on the same transport with unchanged inputs. The example checks every page against the snapshot, row order, block policies and reference totals. The default batch stops after eight pages or 4 MiB. For longer scans supply a continue_audit callback that confirms each new batch. Report partial coverage until the last page. Restart discovery on a stale snapshot. A static check cannot prove installation or browser behavior.
