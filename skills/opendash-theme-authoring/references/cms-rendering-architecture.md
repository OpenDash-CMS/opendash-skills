# CMS Frontend Rendering, Routing, CSS Cascade & Block DOM Architecture

This reference explains how the OpenDash CMS server (`opendash-engine` / `opendash-server`) resolves routes, wraps fragments, orders `<head>`/`<body>` assets, renders Core block DOM, and enforces lifecycle boundaries at runtime. Always consult this alongside live schema discovery (`list_blocks`, `get_block_schema`, `GET /api/v1/schemas/*`).

---

## Route Resolution and Commerce Wrapping

Public requests do not map 1:1 to a single flat template file. Some routes render full HTML5 root templates directly, while others render a MiniJinja fragment and wrap it inside `page.html`'s `core/entry-content` outlet.

| Public Route | Primary Resolution Path | Wrapped Inside `page.html`? | Context & Asset `conditions` |
| --- | --- | --- | --- |
| `/` (assigned `reading.home_page_slug`) | Published Page body (`page_layout_key` → `page-layouts/<key>.html`, fallback `page.html`), `index.html` when unassigned | Via selected `page_layout_key` / `page.html` | Active `entry`; `EnqueueCondition::Page` / `Index` |
| Posts archive (assigned `reading.posts_page_slug`) | `archive-post.html` → `archive.html` (Page owns URL; stored Page body preserved) | No (full root template) | `entries`, `pagination`; `EnqueueCondition::Archive` |
| Static page `/<slug>` | `page-<slug>.html` → `page-layouts/<page_layout_key>.html` → `page.html` → `singular.html` → `index.html` | Yes (via layout / `page.html`) | Active `entry`; `EnqueueCondition::Page` |
| Single post / CPT `/<cpt>/<slug>` | `single-<cpt>--<slug>.html` → `single-<cpt>.html` → `single.html` → `singular.html` → `index.html` | No (full root template) | Active `entry`, `related_entries`, `breadcrumbs` |
| Non-commerce taxonomy archive | `taxonomy-<tax>--<slug>.html` → `taxonomy-<tax>.html` → `taxonomy.html` → `archive.html` | No (full root template) | `term`, `entries`, `pagination` |
| Search `/?s=...` | `search.html` → `archive.html` → `index.html` | No (full root template) | `search_query`, `entries`, `pagination` |
| Missing route (HTTP `404`) | `404.html` → `index.html` | No (full root template) | HTTP `404` status |
| `/shop` (`commerce_enabled = true`) | `archive-product.html` Builder tree (if present); otherwise wraps `templates/commerce/shop.html` or embedded `commerce/shop.html` | Only when `archive-product.html` is absent | `archive-product.html` uses `EnqueueCondition::Archive`; wrapped fragment uses `entry = None` |
| `/product/<slug>` (`commerce_enabled = true`) | `single-product.html` → `single.html` | No (full root template) | Active product `entry` + `product_context` |
| `/product-category/<slug>`, `/product-tag/<slug>`, `/product-brand/<slug>`, `/product-collection/<slug>` | Builder `taxonomy-product_cat.html` / `taxonomy-product_tag.html` (when present) with `MainCatalogRuntimeContext`; otherwise `templates/commerce/taxonomy-product.html` or embedded fragment + `commerce/_catalog-body.html` | Builder template is full root; fallback fragment wraps in `page.html` (`index.html` fallback) | Builder uses `EnqueueCondition::Archive`; wrapped fragment has `entry = None`, `EnqueueCondition::Taxonomy`, `commerce.*` |
| 7 Transaction & Account routes (`/cart`, `/checkout`, `/order-received`, `/orders/lookup`, `/account`, `/account/orders`, `/downloads/claim`) | `templates/commerce/<slug>.html` (or `commerce/<slug>.html` or embedded Core view) | **Yes (`page.html` fallback `index.html`)** unless fragment starts with `<!doctype html>` | **`entry = None`**, `EnqueueCondition::Taxonomy`, `commerce.*` context |

### Four Mandatory `page.html` Guardrails

Because Commerce taxonomy routes (`/product-category/...`, `/product-tag/...`) and all 7 transaction/account views inject their HTML inside `core/entry-content` of `page.html`, design `page.html` for both editorial pages and Commerce wrappers:

1. **Wide/boxed container & disabled `.prose` constraints:** Place `core/entry-content` inside a `boxed` or `wide` `core/section` (`>= 76rem` / `1200px`, never `narrow`), and set `"prose_style": "none"` on `core/entry-content`. Applying `.prose` or narrow prose column widths squeezes product grids, facet bars, cart tables, and checkout summaries.
2. **Global asset enqueue conditions:** In `theme.json`, give your primary theme stylesheet and script `"conditions": ["all"]` (never restrict theme styling solely to `["page", "home"]`, because wrapped Commerce pages resolve with `EnqueueCondition::Taxonomy`).
3. **Avoid duplicate `<h1>` headings (`visible_h1 == 1`):** Use `core/entry-title` (`tag: "h1"`) in `page.html` rather than a hardcoded fallback `<h1>`. When `entry` is `None` (wrapped Commerce routes), `core/entry-title` renders nothing while the Commerce fragment emits its own `<h1>`, breadcrumb, and `[data-od-commerce-subnav]`.
4. **Preserve Commerce & QA hooks:** Keep `[data-od-shop-page]`, `.od-commerce-taxonomy-archive`, `[data-od-commerce-subnav]`, `[data-od-active-filters]`, `[data-od-facets]`, `[data-od-cart-empty]`, `[data-od-cart-row]`, `[data-od-cart-total]`, `[data-od-cart-row-qty]`, `[data-od-cart-action]`, `[data-od-checkout-form]`, `[data-od-checkout-summary]`, `[data-od-summary-total]`, `[data-od-customer-login]`, `[data-od-customer-register]`, `[data-od-auth-tab]`, `[data-od-lookup-form]`, and `[hidden]` intact across custom CSS and optional overrides.

---

## CSS Cascade and Scoped Tokens

`opendash-engine` composes `<head>` and `<body>` in a fixed deterministic order (`document_compose.rs`):

```text
<head>
  1. SEO meta, canonical, OG, JSON-LD
  2. <style id="od-theme-tokens">:root { --od-color-*, --od-font-*, --od-radius-*, --od-spacing-*, --od-shadow-* }</style>
  3. /assets/opendash-tailwind.css         (@layer theme, base, components, utilities; bridges --od-token-*)
  4. Theme stylesheets (`theme.json` -> `styles[]`, e.g. assets/style.css)
  5. Render hooks (`filter:render/head`) + per-document <style data-builder-responsive> & [data-od-node-scope]
  6. /assets/opendash-tailwind-runtime.js  (injected when `tailwind: "runtime"` or `<style type="text/tailwindcss">`)
  7. /assets/opendash-commerce.css         (injected right before `</head>` AFTER theme CSS when Commerce is active!)
</head>
<body>
  ...
  8. Theme footer scripts (`theme.json` -> `scripts[]`)
  9. /assets/opendash-blocks.js            (injected conditionally when interactive blocks set `needs_blocks_js`)
 10. <script id="od-commerce-config"> + /assets/opendash-commerce.js  (when Commerce is active)
 11. 0-JS Public Admin Bar                 (only for authenticated editors/admins)
</body>
```

### Critical Cascade Consequences & Scoped Token Rebinding

- **`opendash-commerce.css` loads AFTER `assets/style.css`:** It re-binds `--od-token-*` and sets base styling for `.od-product-card`, `.od-cols-grid`, `.od-cart-step-btn`, and badges. Never rely on unlayered tag selectors or source order alone to beat `.od-*` utilities; target specific `.od-*` classes or rebind `--od-*` variables on themed parent containers.
- **Why `color: #fff` on a dark `core/section` fails:** Core leaf blocks apply `.text-od-text` and `.text-od-muted` (resolved via `--od-token-color-text` and `--od-token-color-muted`). Setting CSS `color` on a dark band leaves nested Core headings, feature lists, and muted captions dark unless you rebind the custom properties on the band and reset them on nested light cards/dialogs:

```css
.theme-band-contrast {
  background: var(--od-token-color-contrast);
  color: var(--od-token-color-contrast-text);
  --od-color-text: #fff8f0;
  --od-color-muted: #fce8d2;
  --od-color-border: rgba(255, 240, 210, 0.32);
  --od-token-color-text: var(--od-color-text);
  --od-token-color-muted: var(--od-color-muted);
  --od-token-color-border: var(--od-color-border);
}

/* Reset light card surfaces nested inside a dark/brand section */
.theme-band-contrast :is(.od-product-card, .od-block-card, dialog) {
  --od-color-text: #1e293b;
  --od-color-muted: #475569;
  --od-color-border: #e2e8f0;
  --od-token-color-text: var(--od-color-text);
  --od-token-color-muted: var(--od-color-muted);
  --od-token-color-border: var(--od-color-border);
  color: var(--od-token-color-text);
}
```

- **Respect `[hidden]` everywhere:** `opendash-tailwind.css` enforces `[hidden]:where(:not([hidden=until-found])){display:none!important}`. Never write unguarded `display: flex` or `display: grid` rules that override `[hidden]` on `[data-od-customer-login]`, `[data-od-customer-register]`, `[role="tabpanel"]`, or `[data-od-cart-empty]`.

---

## Core Block DOM Cheat-Sheet

Know what HTML and JS behavior Core blocks actually emit before composing sections or writing CSS:

- **`core/section` & `core/row`:**
  - `core/section` emits `<{tag} class="od-section od-section-{width} ..."><div class="od-section-inner">...</div></{tag}>`. Viewport gutter lives on `.od-section` (`padding-inline: var(--od-token-container-gutter)`), while max-width (`narrow`/`boxed`/`wide`) lives on `> .od-section-inner`. Never nest a `boxed` section inside `.od-container`.
  - Any header section/row/column containing a dropdown menu must preserve `overflow: visible` so `.od-menu-sub > ul` is never clipped.
- **`core/menu` (`blocks_chrome_menu.rs`):**
  - Desktop submenus render as `<li class="relative"><details class="od-menu-sub"><summary ...><a ...>Label</a></summary><ul class="md:absolute md:left-0 md:z-30 ...">...</ul></details></li>`.
  - Mobile drawer renders as `<dialog data-od-menu-drawer="1"><div class="od-popup-surface">...</div></dialog>` **inside the header block subtree**. If your header navbar has a dark/brand background with white link colors, scope navbar text rules strictly to top-level links (e.g., `.site-nav .od-menu > ul > li > a`) and explicitly restore dark text + `position: static` submenu lists inside `dialog[data-od-menu-drawer="1"]`.
  - Active links receive `.text-od-primary`. If the navbar background uses `--od-color-primary`, override the active-link color on that navbar so the current item stays legible.
  - Built-in `/assets/opendash-blocks.js` closes open `details.od-menu-sub[open]` on outside click and handles capture-phase `Escape` (closing open `<details class="od-menu-sub[open]">` inside an open `<dialog>` before dismissing the mobile drawer). Only add extra `assets/site.mjs` handlers for custom theme navigation components beyond Core `core/menu`.

- **`core/product-categories`:** Natively renders term thumbnails (`show_thumbnail`), descriptions, and product counts across `grid`, `row`, `slider` (with carousel controls), `pills`, or legacy `cards`, and supports switching `"taxonomy"` between `"product_cat"`, `"product_brand"`, and `"product_collection"`. Use it directly before building custom category/brand grids.
- **`core/product-list` & `core/related-products`:** Emits `.od-cols-grid.od-product-list-grid` driven by `--od-cols-d`, `--od-cols-t`, `--od-cols-m`, and `--od-grid-gap-{d,t,m}` in `opendash-commerce.css` (`repeat(auto-fill, minmax(min(100%, max(120px, var(--od-card-track))), 1fr))`), rather than static `.grid-cols-*` classes. Responsive `columns: {"desktop": 5, "tablet": 3, "mobile": 2}` maps directly to those CSS variables.
- **`core/gallery` (`lightbox: true`):** Renders `<dialog class="od-lightbox-dialog">` containing `<img data-od-lb-img loading="lazy">` hidden until clicked. Headless DOM checks inspecting `img.naturalWidth === 0` after page scroll can flag that hidden dialog image unless `assets/site.mjs` eager-loads `img[data-od-lb-img][loading="lazy"]` or QA excludes closed dialogs.
- **`core/loop-item` (`layout: "horizontal"`):** Renders `.od-loop-item-horizontal` with a full-card `.od-loop-stretched-link` anchor plus direct children (`.od-entry-featured-image`, `.od-entry-title`, `.od-entry-meta`). When compacting horizontal post rows in CSS, keep `.od-loop-stretched-link` out of CSS Grid track shifts (e.g., absolute or zero-sized flow item) so image/title alignment stays intact.
- **`core/tabs` & `core/slider`:** `opendash-blocks.js` toggles `aria-selected` and `hidden="until-found"` on `[role="tabpanel"][data-od-panel-index]` inside `[data-od-tabs-root]`, and tracks `.od-slider-track` slides inside `[data-od-slider-root]`. Never strip `data-od-*` attributes or hide panels via custom inline styles that conflict with `hidden`.

---

## Dual Source and Lifecycle Traps

1. **Two Sources of Truth (Disk Files vs SQLite Runtime):**
   - **Templates & Parts:** Runtime resolves **Studio overrides (`theme_template_overrides` in SQLite)** before disk files under `themes/<slug>/`. Any edit saved in Studio Mode 1/2 shadows disk files (`shadowed_by_studio_override`). During development, check overrides (`get_template_document` / `list_theme_files`) so theme source files and active site templates never drift silently.
   - **Page Content (`entries.builder_blocks`):** A Home or landing Page edited in Studio Mode 2 lives in SQLite `entries`, **not** inside `themes/<slug>/`. Export or mirror finalized Page documents and media mappings back into the separate `blueprint.json` before packaging or migrating sites.
2. **Unified `assets/` Auto-Discovery:**
   - Both `opendash check theme` / `/validate` and `activate_folder_theme` resolve files through `resolve_effective_manifest` to auto-discover `.css` and `.js` assets under `assets/`. Explicit `"assets": [...]` declarations in `theme.json` remain good practice for clear packaging manifests.
3. **Remote Media Upload Body Limit (`POST /api/v1/media`):**
   - `POST /api/v1/media` (and `/mcp` media uploads) use a `12 MiB` JSON limit (`MAX_API_V1_MEDIA_JSON_BYTES`, roughly `8.7 MiB` decoded binary), while `POST /api/v1/blueprint/apply` allows up to `16 MiB` (`DefaultBodyLimit`) and standard `/mcp` calls allow `4 MiB`. For large raw uploads or local Studio sessions, multipart `/api/admin/media` remains recommended.
4. **Localization Policy (`default_locale` vs Project Language):**
   - For **portable / multi-locale themes** (`opendash-themes` distribution), keep English `msgid` (`"default_locale": "en"`) in templates, `theme.json`, and `block.json` labels, and translate via `languages/<domain>-<locale>.po` (server auto-compiles `.po` → `.mo`).
   - When building a **single-locale project theme** (e.g., `"default_locale": "vi"` with direct Vietnamese UI labels in `block.json`), record that choice explicitly in the design brief and extract/translate `languages/` catalogs before public multi-locale release.

---

## Capability and Non-Goals Matrix

Do **not** invent fake client-side JS mocks, dummy counters, or non-functional buttons for capabilities OpenDash Core does not provide. Check this table during Design & Brief planning:

| Reference Feature | Core Status | Required Action |
| --- | --- | --- |
| Wishlist / Favorites counter & heart toggles | Supported in Commerce Core | Use `core/wishlist-badge` (slide-over drawer) and `show_wishlist` on product cards/buy-box; backed by `localStorage` + SQLite account merge (`data-od-wishlist-*`). Do not fabricate unbacked counters. |
| Product Quick View modal | Supported in Commerce Core | Use native `show_quick_view` on product cards/grid (`<dialog>` quick view modal via `opendash-commerce.js`). |
| Product Compare table | Supported in Commerce Core | Use native `show_compare` on cards/buy-box (client-side up to 4 products via `od_compare_v1` drawer/tray). |
| Live-stream player, viewer counters, floating chat | Unsupported in Core | Replace with honest lookbook/collection cards (`core/card` / `core/video`), product recommendations (`core/product-list`), and real contact/showroom schedule (`core/spec-list`). Never simulate viewer counts or chat messages in JS. |
| Multi-column image mega-menus in `core/menu` | `core/menu` supports nested `<ul>` dropdowns (`max_depth`) without banner images | Style multi-column text/sub-link dropdowns cleanly via CSS on `.od-menu-sub > ul`, or use a custom header block only with documented justification. |
| Drag price-range slider / AJAX instant facets | Built-in `core/product-filters` renders min/max inputs, `#RRGGBB`/image swatches, star radio pills, `<dialog>` mobile drawer, `auto_submit`, and `GET` submission (no dual-thumb range slider) | Style `[data-od-facets]`, `.od-swatch-chip`, `.od-star-pill`, and `[data-od-active-filters]` cleanly; do not re-render duplicate active-filter chips in custom JS. |
| Visual category / brand / collection directory | Supported in `core/product-categories` (`taxonomy`, `show_thumbnail`, `grid` / `row` / `slider` / `pills`) | Use `core/product-categories` with term `featured_image` and `layout` (`grid`/`row`/`slider`) before writing custom category cards. |
