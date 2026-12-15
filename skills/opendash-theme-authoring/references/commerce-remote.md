# Commerce authoring over REST and MCP

Check each host with GET /api/v1/blocks for REST or JSON-RPC tools/list and list_blocks on /mcp for HTTP MCP before authoring. Use a Bearer token over HTTPS. Read operations below require site:read, HTTP MCP also requires mcp:access. Stdio uses its own local tool catalog. Check inputSchema on the selected transport. A missing or forbidden operation must remain unavailable.

| Task | REST under /api/v1 | HTTP MCP | Local stdio |
|---|---|---|---|
| Schema | GET /blocks → items[].block_id and schema | list_blocks, get_block_schema (1–20 IDs) | list_blocks, get_block_schema |
| Icons | GET /themes/{slug}/icons | list_theme_icons | list_theme_icons |
| Patterns | GET /patterns | list_patterns | Check local theme sources |
| Binding | Inspect block schema and target context | get_block_schema and preview_theme_route | get_block_schema |
| Validate | POST /themes/{slug}/validate | validate_theme | theme_check |
| Preview | POST /themes/{slug}/preview | preview_theme_route | Use HTTP |
| Export source | GET /themes/{slug}/files then GET /themes/{slug}/files/{path} | list_theme_files then read_theme_file | Read local package |
| Fixtures | POST /blueprint/apply?mode=create_only&dry_run=true | blueprint_apply | blueprint_apply |

For icon pagination preserve revision and use the returned cursor. Restart on revision conflict. File reads do not package a site or export runtime state. Preserve binary encodings and check Studio overrides before preparing a clean theme package. No dedicated binding or ZIP export tool is assumed.

## Product links

Use the product URL rendered by the CMS for the target locale. In a theme, bind the Core product link or use the catalog item's `url`. For Blueprint menus, use `content_type` set to `product` and `entry_slug` set to the product slug. Omit `url` so the CMS can resolve the link again when permalinks change. For static links, preview the target storefront over REST or MCP and follow the matching product card. Confirm the product identity and a successful detail response before saving. Do not construct a path from a guessed base and slug. If the product is missing or ambiguous, stop and check publication, locale and filters. Repeat discovery after changing permalinks or moving to another site.

## HTTP MCP examples

The shop route below illustrates a default installation. Use the target site's shop link.

Send each object as params of a JSON-RPC tools/call. Replace the folder slug and route with values from the target host.

```json
{"name":"get_block_schema","arguments":{"block_ids":["core/product-card","core/product-price"]}}
```

```json
{"name":"list_theme_icons","arguments":{"slug":"sample-store","limit":20}}
```

```json
{"name":"validate_theme","arguments":{"slug":"sample-store"}}
```

```json
{"name":"preview_theme_route","arguments":{"slug":"sample-store","route":"/shop"}}
```

Check result.isError as well as JSON-RPC error and HTTP status. Compare product price and stock against two distinct products in the rendered context. A catalog match alone cannot establish correct binding. Check the product detail route separately.

## Diagnose before writing

For BuilderDocument V1 walk blocks recursively, keeping node IDs unique. For example this invalid nested document duplicates card.
```json
{"schema_version":1,"blocks":[{"id":"card","block_id":"core/product-card","children":[{"id":"card","block_id":"core/product-price"}]}]}
```
A local diagnostic can report `{"path":"blocks[0].children[0].id","id":"card","code":"duplicate_id"}`. Keep server error.details.field_errors unchanged and preserve theme file, line and column diagnostics separately. Structural lint cannot validate all props or context.

Use an Admin PAT with design:write and applicable content:write and content:publish for published products. Enable Commerce separately. Send the raw SiteBlueprintV1 as REST body, or wrap it as blueprint with mode=create_only and dry_run=true in MCP. Verify the dry_run flag. Confirm site identity and permission before repeating with dry_run=false. Stop on conflict, including a slug match with a different SKU. Never switch automatically to upsert. Keep store settings, discounts, shipping configuration and real customer records out of fixtures.

## Product data and visibility

Probe for core/product-field and core/commerce-condition. Put a field inside core/product-card, including cards in a list or a product detail context. Choose title, image, url, price, stock or attribute. For attributes supply a public filterable code. Fallback is plain text. The picker and quantity controls must remain outside conditions. Example card children follow.

```json
[
  {"id":"material","block_id":"core/product-field","props":{"source":"attribute","attribute":"material","fallback":"—"}},
  {"id":"sale","block_id":"core/commerce-condition","props":{"predicate":"on_sale"},"children":[{"id":"price","block_id":"core/product-field","props":{"source":"price"}}]}
]
```

Use in_stock and on_sale only inside a card. Public conditional markup may remain hidden in the browser as variants change. Use logged_in outside cards, with optional boolean negate. Visibility grants no access to an order or download.

## Transaction pages

Use the seven built-in transaction views. Keep checkout, cart, customer accounts, order history, receipt, lookup and download handling in Core. Inherit design tokens, scoped CSS and site overrides. Keep canonical text and primary-text token precedence over ink and primary_text. Test existing values and contrast without introducing a separate settings form.

Only override HTML for a demonstrated need. The lookup order on current hosts is localized legacy JSON, shared legacy JSON, templates/commerce/<slug>.html, commerce/<slug>.html, then embedded Core. The old JSON files are read-only. Do not create, overwrite or delete them or send the retired creation header. Inspect old files before expecting HTML to take effect. Keep existing integrations, form methods, data-od-* hooks and server totals. Check [the theme contract](theme-contract.md) and the rendered route. Use a disposable shop for transaction tests.

Identify an installed legacy document by this shape. This example is for recognition only. Never generate or edit a transaction JSON file.

```json
{"schema_version":1,"blocks":[{"id":"checkout","block_id":"core/checkout-form","children":[
  {"id":"contact","block_id":"core/checkout-contact"},
  {"id":"address","block_id":"core/checkout-address"},
  {"id":"shipping","block_id":"core/shipping-methods"},
  {"id":"payment","block_id":"core/payment-methods"},
  {"id":"summary","block_id":"core/checkout-summary"},
  {"id":"submit","block_id":"core/checkout-submit"}
]}]}
```

## Responsive grids

At 320, 390, 768 and 1440 CSS pixels check archive and product grids, column changes, gaps, long names, empty states and horizontal overflow. Read the host block schema before choosing responsive props. Check saved and reloaded results in Studio and on the public route.
