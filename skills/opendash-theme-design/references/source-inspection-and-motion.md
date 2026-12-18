# Source Inspection, Asset Hygiene & Motion Taxonomy

Use alongside the [Core-first editing map](core-first.md) when analyzing live websites, Framer exports, or animated references before designing an OpenDash theme.

## 1. Observe Rules, Not Single Screenshots

- **Read rules, not one rendering:** Treat every DOM/style measurement as one sample of a layout or motion rule. Read declared values (`getComputedStyle()`, CSS custom properties, grid/flex tracks) rather than guessing breakpoints or spacing from a single screenshot.
- **Sweep widths beyond the desktop design:** Inspect `320px` through `1440px` **and wider than desktop** (e.g., `1680px–1920px`) plus varied viewport heights, narrowing around each breakpoint transition. Container `max-width` caps versus true full-bleed bands only reveal themselves on wider screens; a scaled desktop screenshot is never a mobile reference.
- **Drive with real visitor input:** Scripted `scrollTo({ behavior: 'instant' })` loads lazy media but bypasses listeners attached to wheel, touch, keyboard, and pointer events (smooth scroll, scroll snap, pinned scenes). Drive pages with real wheel/touch/keyboard/pointer input, and scroll top-to-bottom *before* clicking controls so scroll-pinned scenes are not mistaken for click tabs.
- **Filter duplicate builder DOM:** Publishing tools such as Framer often render duplicate desktop and mobile subtrees hidden via breakpoint classes and expose section names (e.g., `data-framer-name`) rather than clean component boundaries. Read computed styles from **visible** nodes at each viewport only, and rebuild one responsive OpenDash Core or custom block instead of duplicating hidden markup.
- **Detect page-wide scripts and snapshot limits:** Inspect root classes, globals, and loaded scripts for page-wide behaviors (e.g., Lenis smooth scroll via `html.lenis` or `window.lenis`, scroll snap, sticky headers, reveal observers). Read-only DOM evaluation environments may omit APIs such as `document.fonts`; verify missing measurements via actual asset metadata or real browser DevTools rather than inferring values.

## 2. Asset, Font & SVG Extraction Hygiene

- **Verify real image `currentSrc`, bytes, and format:** Record `currentSrc` (at sufficient resolution for the largest rendered box), `srcset`, natural vs rendered dimensions, `object-fit`, `object-position` crop, and layered backgrounds/masks (`::before`/`::after`). After downloading, verify HTTP status, `Content-Type`, and actual file bytes/signature: HTTP `200` can return an HTML error page, and CDNs (such as Framer or Cloudflare) frequently serve AVIF or WebP bytes under `.png` or `.jpg` URLs. Normalize local extensions to the real format and keep source URL → local path maps in private project notes outside the theme package.
- **Verify real font weights/styles before fixing wrapping:** Inspect each self-hosted `.woff2` file's actual weight and style before declaring `@font-face` (a static Medium `500` file declared as Regular `400` or as a variable range makes body text too heavy). Match actual loaded font metrics *before* tuning container widths or letter spacing to repair line wrapping.
- **Standalone SVG and animated SVG hygiene:** Inline SVGs exported as standalone `icons/*.svg` or `assets/*.svg` files must keep `xmlns="http://www.w3.org/2000/svg"`, `viewBox`, and all referenced `<defs>` (`linearGradient`, `mask`, `clipPath`, `symbol`, `filter`). Confirm they render cleanly via standalone `<img>` URLs as well as inline under OpenDash CSP. For animated SVGs, preserve ancestor selectors, shared symbols, and stylesheet keyframes, and observe a full cycle rather than replacing a repeating sequence with generic pulsing.
- **Layered media and rights:** Inspect stacked images, gradients, and `<video>` (`poster`, autoplay/loop/mute, aspect ratio, controls) before rebuilding a visual as HTML/CSS. Verify usage rights and include `FONT-LICENSES.txt` for self-hosted fonts.

## 3. Motion Driver Taxonomy (OpenDash-Native Mapping)

Capture trigger → visible behavior for every animated or stateful region, and map each driver to OpenDash's zero-CDN stack:

| Driver | Evidence to Capture | OpenDash-Native Implementation | Guardrails |
| --- | --- | --- | --- |
| **Time** | Cycle length, pause/hover behavior, direction, looping media | CSS `@keyframes`, `core/logo-strip`, or self-hosted `<video>` | Honor `prefers-reduced-motion: reduce`; observe a full sequence instead of generic pulsing |
| **Scroll reveal** | Entry boundary, start/end offset, reverse replay | Progressive-enhancement `IntersectionObserver` in `assets/*.mjs` + CSS transitions | Content must remain readable without JS (never leave sections stuck at `opacity: 0`); honor `prefers-reduced-motion: reduce` |
| **Continuous scroll** | Progress range, pin distance, release point, layer speeds | CSS sticky wrapper + lightweight scroll-progress `assets/*.mjs` updating CSS vars | Pinned scenes require explicit scroll distance and release behavior, not bare `position: sticky`; never fake a scroll-driven scene with click tabs |
| **Click / hover / focus** | Trigger, alternate content, dismissal (`Escape`/backdrop), transition | `core/menu`, `core/accordion`, `core/slider`, `<details>`, or `assets/*.mjs` + CSS | Test keyboard focus and mobile touch; preserve `data-od-*` hooks and Studio Mode 1/2 editability |
| **Pointer / canvas / WebGL** | Pointer delta, renderer identity, fallback behavior | Self-hosted `assets/*.mjs` (no external CDNs) or disclosed static/video approximation | Clean up listeners and `requestAnimationFrame` on teardown; never present a static screenshot as proof of live shader/canvas parity |

- **Complete shared component states before scaling:** Establish design tokens, fonts, container width, and shared parts/blocks with every observed state (`default`, `hover`, `focus-visible`, `active`, breakpoints) before duplicating or delegating independent sections and routes.

## 4. Visual Comparison & Repair Triage Order

Compare source and rendered OpenDash pages at the **same viewport, scroll position, and interaction state** after fonts, lazy media, and entrance animations settle (plus one viewport wider than desktop when verifying container `max-width` caps).

Fix the largest visible differences first in strict order:
1. **Geometry & missing structure** — missing sections/layers, grid/flex track counts, container width, header/footer tiers.
2. **Real loaded typography & wrapping** — actual font family, weight, size, line-height, and line breaks.
3. **Asset crop, format & standalone SVGs** — resolution, `object-fit`/`object-position`, verified image format, and `<img>`-rendered SVG `<defs>`.
4. **Spacing & surface treatment** — vertical rhythm, padding/gap, card borders/shadows, and contrast.
5. **Motion & stateful transitions** — easing, duration, active/hover/focus states, and scroll progress.

Verify animated regions in **initial, active, and settled** states, including **reverse scroll** and navigate-away/back recovery. Confirm `0px` horizontal document overflow and state any remaining visual or behavioral gaps explicitly instead of calling an unchecked result pixel-perfect.
