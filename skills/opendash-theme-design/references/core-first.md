# Core-first editing map

Start new themes with zero declared options and zero custom blocks. Keep existing data until a replacement has been verified. Count neither blocks nor options as a design objective. Keep the map with private project evidence, outside the theme and any public kit.

## Plan each section before authoring

| Section and owner | Editing surface and scope | Candidate block IDs, parent and binding | Alternatives tested, actual limitation and evidence | Decision, fallback and verification |
| --- | --- | --- | --- | --- |
| Shop cover, editor | Shop part in Builder, shop only | core/banner with core/heading and core/text if supported | Check the live context, crop and heading hierarchy | Keep the route wrapper, test both widths and a missing image |
| Product links, catalog manager | Product categories or a curated part | core/product-categories, taxonomy context | Compare order, destination, images and active filters | Retain editorial exceptions until equivalent |
| Storewide identity, site owner | Site settings and shared header | core/site-brand | Check the host registry and site branding | Verify the same name and link across routes |

1. Use live REST or MCP discovery to check allowed contexts, children, fields and bindings. Offline catalog membership alone cannot authorize placement. Record unsupported, inaccessible and untested separately. Do not infer a capability from its name.
2. Try a single Core block, then composition with layout blocks. Use a pattern for reusable starting layouts and a template part for shared content edited in one place. Keep route logic in templates, preserve the editable region and use scoped CSS and design tokens for presentation.
3. Put copy, images, links and reorderable sections in Builder. Use CMS records for menus, forms, products, editorial entries and taxonomies. Object-specific metadata belongs to fields on that object. Keep semantic labels and accessibility descriptions with their controls. Use JavaScript for interactions with accessible fallbacks. Avoid injecting duplicate content or building sections in scripts.
4. Allow a theme option only for a site-wide presentation preference with named consumers, a useful default and no existing setting, token, field, part or block that serves it. Record why each alternative failed. Never create a tab per section or duplicate records in a repeater. A low field count does not waive review.
5. Use a custom block only after documenting an actual capability gap, failed Core composition, editor behavior, portable defaults, fallback and reproduction. A plugin needs its own authorization. Report reusable CMS gaps separately.

## Before changing an existing theme

Compare active theme, effective roots, parts, overrides, language, live versions and existing edits with source. Inventory every option including nested rows and consumers in templates, block renders and scripts. Preserve IDs, translations, URLs, media, order, filters, submitted fields and fallback behavior. A missing static match is a review item. Never drop values or reset an override automatically. Require a verified backup and a conditional inverse for each write. Defer unsafe changes.

## Handoff

Update the same map with the implemented editing location, supported context, retained exceptions, readback and preview evidence. Test a real editor change on an authorized disposable fixture, save, reopen and restore. Compare mobile and desktop, empty states and keyboard interaction. Keep skipped checks explicit. Unexplained exceptions, stale sources, missing required checks and unresolved data loss risks block handoff. A valid package alone does not imply a verified site.
