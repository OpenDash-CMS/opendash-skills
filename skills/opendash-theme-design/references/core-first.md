# Core-first editing map

## Zero Theme Options

Deliver new themes with zero Theme Options and start with zero custom blocks. Omit `theme.json` → `options`, leave `theme.options` out of starter Blueprints and skip theme option writes over REST and MCP. Keep the map with private project evidence, outside the theme and public kit.

This rule covers theme preferences. Keep design tokens, site settings, menu slots, content fields, block props and their select choices intact. Avoid moving preferences into hardcoded page copy, scripts, new settings panels or a separate part for every field.

When the owner explicitly requests an exception, record the consumer, missing capability, fallback and test. If a requested behavior has no supported implementation, explain the gap and offer a simpler design. Preserve existing behavior until the owner agrees to change it.

## Plan each section before authoring

| Section and owner | Editing surface and scope | Candidate block IDs, parent and binding | Alternatives tested, actual limitation and evidence | Decision, fallback and verification |
| --- | --- | --- | --- | --- |
| Shop cover, editor | Shop part in Builder, shop only | core/banner with core/heading and core/text if supported | Check the live context, crop and heading hierarchy | Keep the route wrapper, test both widths and a missing image |
| Product links, catalog manager | Product categories or a curated part | core/product-categories, taxonomy context | Compare order, destination, images and active filters | Retain editorial exceptions until equivalent |
| Storewide identity, site owner | Site settings and shared header | core/site-brand | Check the host registry and site branding | Verify the same name and link across routes |

1. Use live REST or MCP discovery to check allowed contexts, children, fields and bindings. Offline catalog membership alone cannot authorize placement. Record unsupported, inaccessible and untested separately. Do not infer a capability from its name.
2. Try a single Core block, then composition with layout blocks. Use a pattern for reusable starting layouts and a template part for shared content edited in one place. Keep route logic in templates, preserve the editable region and use scoped CSS and design tokens for presentation.
3. Put copy, images, links and reorderable sections in Builder. Use CMS records for menus, forms, products, editorial entries and taxonomies. Object-specific metadata belongs to fields on that object. Keep semantic labels and accessibility descriptions with their controls. Use JavaScript for interactions with accessible fallbacks. Avoid injecting duplicate content or building sections in scripts.
4. When data varies by route, use native context and bindings first. A small template condition may select an editable composition for each distinct case. For example, use a curated List for related posts, Accordion items for shared questions, and the taxonomy description for archive copy. Preserve selection order, exclusions and empty states.
5. Use a custom block only after documenting an actual capability gap, failed Core composition, editor behavior, portable defaults, fallback and reproduction. A plugin needs its own authorization. Report reusable CMS gaps separately.

## List pagination

Record the purpose of each list in the section map. Decide per block, even when a route has both a catalog and featured products.

| Purpose | Navigation |
| --- | --- |
| Related articles, latest news, featured items and product recommendations | Show a bounded selection without page numbers or previous and next page links. Keep any intentional carousel controls. |
| Primary archive, category, search results or shop catalog | Preserve the route’s paging or approved way to reach additional results. Keep filters and search terms when changing pages. |

Check the live block schema. For a supporting `core/list`, set `pagination_mode` to `none` when supported. A limit alone only sets the page size for a paginated query. Manual selections can suppress paging automatically. Recheck when switching query modes. Use each block’s own controls and avoid CSS or JavaScript that hides navigation globally. When styling an existing pager, target that pager specifically. A nearby navigation element may belong to filters or breadcrumbs.

For Shop, use [the product list controls](../../opendash-theme-authoring/references/commerce-remote.md#product-lists) and verify `main_catalog` support before enabling `show_pagination`. Keep paging off on supporting product sections.

Inspect the effective Builder document alongside the source template, shared parts and portable starter data. Test the public route with more matching entries than the limit. Preview can omit pagination.

## Decide whether a template part earns its place

Keep a section in its parent when both share one editing surface and lifecycle. Extract a part for shared edits, an independent editor target, a distinct context or a necessary template boundary. A single caller can justify a part. A wrapper that only forwards to another part is a merge candidate when the parent can preserve its semantics, CSS hooks and accessibility.

For a review, trace `od_part` and `core/template-part` through both source and effective documents. Count unique part keys separately from page templates and inherited targets. Check conditional routes, localization, overrides, patterns and seed data before calling anything unused. Report missing evidence separately from confirmed dead code. Give the destination and constraints for each proposed merge.

## Before changing an existing theme

Compare active theme, effective roots, parts, overrides, language, live versions and existing edits with source. Inventory every option including nested rows and consumers in templates, block renders and scripts. Preserve IDs, translations, URLs, media, order, filters, submitted fields and fallback behavior. A missing static match is a review item. Never drop values or reset an override automatically. Require a verified backup and a conditional inverse for each write. Defer unsafe changes.

## Verify zero options

- For a local directory or archive run `python3 skills/opendash-theme-authoring/scripts/check_theme_quality.py THEME --zero-theme-options` from the Skills checkout. This checks the manifest only for the zero-options rule. The normal compatibility check remains available for existing packages.
- For remote work inspect the actual manifest and available option schema through discovered tools. Verify zero declared fields and groups. Check the Studio menu or empty state if accessible. Missing permissions or an empty values object alone cannot establish zero declarations.
- Inspect templates, effective Builder documents, block renders, scripts and starter data for stale `options.*`, `od_option`, option-bound links and writes. Distinguish site settings from theme options. Verify the replacement editing surface and public output. Report retained legacy fields or an approved exception explicitly.

## Handoff

Update the same map with the implemented editing location, supported context, retained exceptions, readback and preview evidence. Test a real editor change on an authorized disposable fixture, save, reopen and restore. Compare mobile and desktop, empty states and keyboard interaction. Keep skipped checks explicit. Unexplained exceptions, stale sources, missing required checks and unresolved data loss risks block handoff. A valid package alone does not imply a verified site.

## Page ownership

For populated storefronts and service sites, keep the home sections in a Page Builder body. Use a landing layout with a single content outlet and shared header and footer. Keep the unassigned root usable through `index.html`. For a blog, assign a second Page to own its archive URL. Use the archive template for the post query, filters, cards, pagination and empty state. Keep category and tag contexts dynamic. Record who edits each surface. Preserve existing assignments unless migration is authorized. See the [Reading workflow](../../opendash-theme-authoring/references/remote-operations.md#homepage-and-posts-page).

## Preserve Core block controls after handoff

Customers expect to add, rearrange, and customize Core blocks in Studio after handoff without writing CSS. Never allow theme styles to flatten or lock Core Layout block controls across unrelated sections or user-inserted blocks:

- Keep theme layout CSS scoped strictly to explicit theme-owned wrapper classes or template regions rather than broad structural selectors such as `.od-section`, `.od-row`, `.od-column`, or `.od-stack`.
- Preserve Core Row equal-column counts, 12-column grid spans (such as 3 equal columns or 7 / 5), Stack gap direction/values, and Section vertical rhythm and per-side spacing when customers insert new blocks anywhere in templates or entry content.
