# OpenDash Theme Visual, Responsive & Studio QA Checklist

## 1. 4-Viewport Responsive & Layout Gate

| Viewport | Dimensions | Required Checks |
| --- | --- | --- |
| **Desktop** | `1440 × 900` | Container alignment (`1140px`–`1280px`), multi-column hero/bento/archive grids balanced, sticky header & sticky sidebar/TOC behave cleanly on scroll. |
| **Tablet** | `1024 × 768` | 3/4-column grids step down to 2 columns without crushed cards; right TOC collapses into inline `<details>` where needed; navbar links neither wrap awkwardly nor clip. |
| **Mobile** | `390 × 844` | Clean single-column rhythm (`16px`–`20px` side padding), scaled display headings, working mobile drawer (`aria-expanded`, `Escape`, backdrop click, focus restoration), tap targets `>= 44 × 44px`. |
| **Narrow Reflow** | `320 × 568` | `document.documentElement.scrollWidth <= clientWidth` (`0px` overflow); wide `<table>` and `<pre><code>` blocks scroll inside bounded `overflow-x: auto` wrappers with visible scrollbars. |

- **Wide-Screen Cap Check (`> 1440px`, e.g., `1680–1920px`):** When converting a reference with boxed containers or mixed full-bleed/boxed bands, spot-check at a width wider than `1440px` to verify `max-width` container caps hold without unintended grid stretching.

## 2. Asset, Security & Content Integrity Gate

- **Zero External Leaks:** `performance.getEntriesByType("resource")` shows only same-origin (`location.origin`) or `data:` URLs — zero `cdn.tailwindcss.com`, `fonts.googleapis.com`, `fonts.gstatic.com`, or hotlinked Stitch image URLs. Any packaged audio (`mp3`/`wav`/`ogg`), 3D (`glb`/`gltf`), or `pdf` assets return `200`, `X-Content-Type-Options: nosniff`, and render without `sandbox` blocking on PDFs.
- **Real Asset Format, Font Weight & Standalone SVG Integrity:** Downloaded images match their actual MIME/byte signature (no mislabeled AVIF/WebP bytes or HTML error pages under `.png`/`.jpg` extensions), `@font-face` declarations match each `.woff2` file's real weight/style metrics, and exported standalone SVGs render cleanly via `<img>` URLs with intact `xmlns`, `viewBox`, and `<defs>`.
- **Customer Session & Plugin Template Isolation:** When using `od_customer()` or `templates/plugins/<plugin_id>/*.html`, verify guest requests do not see signed-in customer data (`Vary: Cookie`, no stale cached HTML across users), and `od_customer_session` never authenticates against `/admin`.
- **Design Token Wiring:** Verified rendered `:root` contains singular `--od-{color,font,radius,spacing,shadow}-*` variables matching `theme.json` (and bridged `--od-token-*` classes apply expected contrast/colors).
- **Non-Active Preview Integrity (`--preview-theme`):** When verifying a newly forked or authored theme prior to owner-approved activation, Playwright keeps real origin + HTTP status (incl. `404` checks) + exact server CSP headers via `POST /api/v1/themes/{slug}/preview` and fetches unhashed assets via `GET /api/v1/themes/{slug}/assets/{*path}` with `0` asset `404`s and `0` Bearer headers exposed on subresources.
- **Draft Isolation:** Unpublished `draft` posts/pages (`draft_publish` types) never appear on public archives, sitemaps, or related-entry strips.
- **Empty-Site Resilience:** Fresh site without seeded menus, featured post refs, or static homepage still renders HTTP `200` on `/` and `/?s=test`, and HTTP `404` on `/nonexistent-404` without template runtime errors.
- **Honest Interactive Controls:** Search submits to real `?s=...` (or FTS5 endpoint), `core/contact-form` persists real submissions with accessible status feedback, and code-copy buttons copy actual `pre > code` text.
- **Commerce Storefront & Reviews (when Commerce active):** Variable product selector + `[data-od-add-to-cart]`, `/cart` coupon & quantity updates, `/checkout` VietQR / COD, `[data-od-review-form]` + merchant reply display (`0px` overflow at `390×844`/`320×568`), and `<script type="application/ld+json">` `Product` with valid `AggregateRating` (`<= 12 KiB`, zero `author_email`/`customer_id`).

## 3. OpenDash Studio Compatibility Gate

- **Mode 1 (`#/studio`):**
  - `Header` and `Footer` (when `part_formats: "blocks"`) render inside the Studio preview iframe with `0` console errors and `0` font CORS errors.
  - Verify zero declared Theme Options for new themes and the expected hidden or empty Studio menu. For retained settings, verify labels, defaults and preview behavior.
  - `design_tokens` overrides update `--od-*` variables live on the page.
- **Mode 2 (Page / Template Visual Builder):**
  - Theme `patterns/*.json` appear in the Pattern Library with accurate titles/categories and insert cleanly.
  - Custom `blocks/<slug>/` appear in the Block Inserter, render default props immediately on insert, and persist edits across Save + reload.

## Core transaction pages

Verify built-in pages, HTML and CSS overrides and the read-only precedence of existing localized and shared JSON. Confirm no new transaction configuration is required.

Check /cart, /checkout, /order-received, /orders/lookup, /account, /account/orders and /downloads/claim. Verify the correct final route and components at all four widths. Test two independent product pickers, stock and discount transitions, keyboard navigation, private cache headers and anonymous versus authenticated visibility. Keep receipt and download credentials out of screenshots and logs.

Only on a disposable shop, complete COD, QR, mixed and digital orders and test a second customer against the first customer's resources. Reopen each saved document, try an invalid checkout and confirm the previous version remains. Verify the exported files on a fresh destination. Empty and anonymous states alone do not establish successful checkout or authorization.

## 4. Motion, Stateful Comparison & Visual Repair Triage

Follow [source inspection & motion taxonomy](../../opendash-theme-design/references/source-inspection-and-motion.md) when comparing animated or stateful references:

- **Real-Input Verification:** Drive scroll reveals, sticky/pinned scenes, tabs, drawers, carousels, and hover states with real visitor inputs (wheel, touch, keyboard, pointer — not only scripted `scrollTo`) at matched viewports and scroll offsets.
- **Three-Phase Motion & Recovery Checks:** Compare animated regions in **initial, active, and settled** states, including reverse scroll and navigate-away/back recovery. Confirm `0px` horizontal overflow, zero permanently hidden (`opacity: 0`) content, and clean `prefers-reduced-motion: reduce` fallback; disclose unimplemented shader/canvas effects explicitly.
- **Visual Repair Triage Order:** Repair defects in strict order: (1) geometry, structure & missing sections/layers → (2) real loaded font/weight & wrapping → (3) asset crop, format & standalone SVG rendering → (4) spacing & surface contrast → (5) motion timing & transitions.
