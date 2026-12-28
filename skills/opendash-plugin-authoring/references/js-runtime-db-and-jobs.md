# OpenDash JS Runtime, Isolated SQLite (`od.db`), Bus & Jobs

## 1. Execution Model & Strict Boa Rules (`--plugin-worker --persistent`)

- OpenDash executes `plugin.js` inside process-isolated workers (`PLUGIN_WORKER_MEMORY_LIMIT_BYTES = 256 MiB`, framed over `\x00ODIPC3\x00` persistent pool or `\x00ODIPC2\x00`), constructing a **fresh `boa_engine::Context` per call** so module globals never leak across requests.
- **No ES Modules:** Never use `export` or `import` syntax. Code runs in Boa script mode with `globalThis.od` pre-installed.
- **Top-Level Registration Only:** At top level, only call registration helpers (`od.on`, `od.addFilter`, `od.addAction`, `od.addRoute`, `od.onCron`, `od.onJob`) or pure utility functions (`od.escapeHtml`, `od.escapeAttr`). Calling any Host Op (`od.kv.*`, `od.db.*`, `od.content.*`, etc.) at top level aborts with **`top_level_host_call_forbidden`**.
- **Synchronous Host Calls:** Every `od.*` Host Op crosses the IPC host bridge synchronously. Do **not** wrap `od.kv.get(...)` or `od.db.query(...)` in `await` (handlers themselves may be normal functions or async; host calls return immediately).
- **Multi-Write Allowed:** `ERR_MIXED_WRITE_SCOPE` was removed in Package 2 — a single invocation can combine `od.kv.set`, `od.db.*`, up to `16` combined staged content commands, and logs.

### Exact Handler Callback Signatures (`bootstrap_js.rs`)
Match the exact arguments passed by each dispatcher:
- **Hooks (`od.on`), Actions (`od.addAction`), Routes (`od.addRoute`), Cron (`od.onCron`) & Built-in Core Filters (`_CORE_FILTERS`):** `(env)` (`OdEnvelope`: `{ envelope_version: 2, kind, event, occurred_at_ms, correlation_id, locale, principal, dispatch_depth, payload }`).
- **Custom Filters (`od.addFilter("filter:<ns>/<event>", fn, priority?)` via `od.applyFilters`):** **3 arguments `(value, context, env)`**, returning the updated value *(note: `cms/sdk/js/opendash.d.ts` currently types a 1-arg signature; runtime dispatches `(out, context, env)` for non-core filters)*.
- **Background Jobs (`od.onJob(jobName, fn)`):** **2 arguments `(payload, env)`**.

```javascript
od.on("commerce/order_paid", (env) => {
  const order = (env && env.payload) || {};
  od.db.exec("UPDATE plugin_invoices SET status = ? WHERE order_id = ?", ["paid", order.id]);
});

od.addFilter("filter:acme_shop/price_badge", (value, context, env) => {
  return context && context.on_sale ? "SALE" : value;
}, 5);

od.onJob("send_invoice_email", (payload, env) => {
  od.mail.send({ to: payload.email, subject: "Invoice", text: payload.body });
});
```

---

## 2. Isolated Per-Plugin SQLite (`od.db.*`) & Key-Value (`od.kv.*`)

- **Database Location & Limits:** Each plugin declaring `"db_read"`, `"db_write"`, `"db_migrate"`, or `"db"` in `permissions.sqlite` receives its own isolated SQLite database at `database/plugins/<plugin_id>.db` (`WAL`, `foreign_keys = ON`, `trusted_schema = OFF`, `max_page_count = 65536` `256 MiB`, backed up automatically as `BackupFileKind::PluginDb`; kept intact on disable/upgrade and purged only on uninstall with `purge_data`).
- **SQL Guard (`sql_guard.rs`):**
  - `od.db.query(sql, params?)` and `od.db.queryOne(sql, params?)` run on `query_only = ON` connections (safe on `GET` routes and render filters).
  - `od.db.exec(sql, params?)` (`rows_affected`, `last_insert_rowid`) requires `db_write` (DML) or `db_migrate` (DDL such as `CREATE TABLE IF NOT EXISTS ...`). `od.db.batch(statements)` executes an atomic transaction.
  - Strictly rejects `ATTACH`, `DETACH`, `PRAGMA`, multi-statement `;` injection, and oversized `randomblob()`. Always use bound parameters (`?`), never string interpolation!
- **Key-Value Store (`od.kv.{get,set,delete,list}`):** Light plugin-scoped JSON key-value persistence under `kv_read` / `kv_write` + route/action capabilities `"kv_read"` / `"kv_write"` / `"kv_delete"` / `"kv_list"`.

---

## 3. Content, Taxonomy, Media & Customer Host APIs

- **`od.content.*`:**
  - `get(typeKey, entryId, locale?)` and `list(paramsOrTypeKey, opts?)` (supports Package 4 filters: `taxonomy_key`, `term_slug`, `search`, `sort`: `"newest"|"oldest"|"title_asc"|"title_desc"|"menu_order"|"updated_desc"`, `field_filters`, `published_only`, `limit`, `offset`).
  - `save(...)`, `delete(...)`, `trashGet(...)`, `trashList(...)`, `restore(...)`, `purge(...)`. Combined `save`/`delete`/`restore`/`purge` commands are capped at **`16` (`MAX_STAGED_CONTENT_COMMANDS`)** per invocation.
- **`od.taxonomy.*`:** `list(kind, locale?, limit?)`, plus Package 4 `create`, `update`, `delete` (requires `permissions.taxonomy_write` + explicit capability `"taxonomy_write"`; **forbidden** on `Public` routes).
- **`od.media.*`:** `get(mediaId)`, plus Package 4 `upload({ upload_token | data_base64, filename, content_type, title?, alt_text? })` returning `OdMediaAsset` (`upload_token` is supplied by `accepts_multipart: true` routes!) and `delete({ media_id, expected_generation, expected_version })` (requires `permissions.media_write` + explicit `"media_write"` capability; `delete` forbidden on `Public` routes).
- **`od.customer.*` (Package 3 Isolated Customers, `0076`):**
  - Read (`permissions.customer_read`): `get(idOrEmailOpts)`, `getByEmail(email)`, `list({ search?, status?, limit?, offset? })`, `verifyPassword(email, password)`.
  - Write (`permissions.customer_write`, writable only from `Standard` / `AsyncPostCommit` / `RoutePost`): `create(...)`, `update(id, patch)`, `updateMeta(id, metaPatch, merge?)`.

---

## 4. Custom Bus, Jobs, Cron, Crypto, Mail & Outbound HTTP

- **Canonical Hooks & Filters (`62` total across Core Lifecycle, Wave 1–2, and Commerce Custom Bus):**
  - **Core Lifecycle (`18`, any Schema 4 host):**
    - `11` hooks: `page/after_save`, `content/before_save`, `content/after_save`, `content/after_delete`, `content/after_publish`, `content/after_unpublish`, `contact/after_submit`, `plugin/after_enable`, `plugin/after_disable`, `settings/after_save`, `theme/after_activate`.
    - `7` filters: `filter:content/prepare_save`, `filter:contact/before_submit`, `filter:seo/head`, `filter:entry/view`, `filter:render/head`, `filter:render/footer`, `filter:render/slot`.
  - **Wave 1 — Admin/Login UI, Auth, Users, Storefront Customers & Mail (`19`, requires `min_host_version >= "0.7.1"`):**
    - `12` hooks: `auth/after_login`, `auth/login_failed`, `auth/after_logout`, `user/after_create`, `user/after_update`, `user/after_delete`, `customer/after_register`, `customer/after_login`, `customer/after_update`, `customer/after_delete`, `mail/after_send`, `mail/send_failed`.
    - `7` filters: `filter:admin/login_slot`, `filter:admin/notices`, `filter:admin/shell_slot`, `filter:admin/row_actions`, `filter:auth/before_login`, `filter:customer/before_register`, `filter:mail/before_send`.
  - **Wave 2 — Content, Navigation, Media, Taxonomy & SEO/Public Edge (`13`, requires `min_host_version >= "0.7.1"`):**
    - `6` hooks: `content/after_trash`, `content/after_restore`, `media/after_upload`, `media/after_delete`, `taxonomy/after_save`, `taxonomy/after_delete`.
    - `7` filters: `filter:content/render_html`, `filter:nav/menu_items`, `filter:media/before_upload`, `filter:taxonomy/prepare_save`, `filter:seo/robots_txt`, `filter:seo/sitemap_entries`, `filter:public/not_found`.
  - **Commerce Custom Bus (`12`, plugins subscribe only — never emit):**
    - Pre-Wave-3 (`7`): `commerce/order_created`, `commerce/order_paid`, `commerce/order_fulfilled`, `commerce/order_cancelled`, `filter:commerce/shipping_rates`, `filter:commerce/payment_methods`, `filter:commerce/checkout_redirect` *(requires `min_host_version >= "0.2.0"` for Commerce ABI)*.
    - Wave 3 (`5`, requires `min_host_version >= "0.7.1"`): `filter:commerce/cart_validation`, `commerce/order_refunded`, `commerce/low_stock` (`LOW_STOCK_THRESHOLD = 5`), `commerce/review_submitted`, `commerce/review_approved`.
  - **`filter:commerce/cart_validation` Contract (`v0.7.1+`):** Synchronous read-only filter on cart add/update (`qty >= 1`; skipped on `PATCH qty == 0`). JS subscriber receives **3 arguments `(decision, context, env)`**. Returning `{ valid: false, code?, message? }` or `{ decision: "reject", code?, message? }` rejects with HTTP `422`. Timeouts (`<= 800ms`/call, `1500ms` total) and runtime errors fail open (no `plugin_logs` writes). Allowed reads: `kv_get`, `kv_list`, `l10n_translate*`, `customer_get`, `customer_list`, `commerce_get_order`; forbids HTTP, Argon2, `plugin_secret_get`, `customer_verify_password`, and all writes.
  - **Custom Bus & Reserved Emit Namespaces (`manifest_schema: 4`):** Custom identifiers match `<namespace>/<event>` or `filter:<namespace>/<event>` (segments `2..=48` `[a-z0-9_]` starting with lowercase ASCII). Emit via `od.emit(event, payload)` and filter via `od.applyFilters(filterName, value, context?)` (requires `permissions.custom_hooks_emit` + capability `"custom_hooks"`, max depth `4`, max `16` nested calls / `256 KiB` payload; forbidden inside `ContentBeforeSave` / `FilterRender` / `FilterProjection`). Plugins may **never** emit into reserved namespaces `core/`, `action/`, `route/`, `cron/`, `job/`, or `commerce/` (including `filter:commerce/*`), and `permissions.custom_hooks_emit` rejects those patterns (even `"*"` never authorizes emitting reserved namespaces). `plugin/manual_run` is also forbidden in `hooks`/`filters`.
- **Persistent Job Queue (`od.jobs.*` + `od.onJob`, `0077`):**
  - `od.jobs.enqueue(jobName, payload?, { idempotency_key?, delay_secs?, max_attempts? })` (`max_attempts` `1..=10`, default `5`, backoff `30s * 2^(attempts-1)`, requires `permissions.jobs_enqueue` + explicit `"jobs"` capability) and `od.jobs.status(jobId)`.
- **Scheduled Cron (`manifest.json` `cron[]` + `od.onCron`):**
  - Declare up to `8` entries (`@hourly`, `@daily`, `@every <1..1440>m`, or 5-field cron) and bind `od.onCron(jobId, (env) => ...)`.
- **Native Crypto (`od.crypto.*`), Mail (`od.mail.send`) & Egress HTTP (`od.http.request`):**
  - Zero-dep `sha256`, `hmacSha256`, `randomBytes`, `timingSafeEqual`, `hashPassword`, `verifyPassword`.
  - `od.mail.send({ to, subject, text, html?, reply_to? })` routes through OpenDash's active `SmtpService` (blocked in Recovery Safe Mode).
  - `od.http.request(...)` enforces DNS pinning, zero redirects, private-IP SSRF blocking (including IPv4-compat/6to4/Teredo and internal `/api/v1`/`/mcp`/`/oauth`/`/auth`/`/api/customer`/`/api/public` paths), uses `permissions.network` for explicit hosts/ports, and allows wildcard `permissions.http: ["*"]` or `["https://*"]` strictly on ports `80`/`443` (`manifest_schema: 4`).
- **Site, Settings, Secrets, i18n & Escaping:** `od.site.options(locale?)`, `od.settings.get()`, `od.secret.get(key)?.value` (returns `{ value: string | null }`, plaintext decrypted only in `Standard`, `AsyncPostCommit`, `FilterContactBeforeSubmit`, `RoutePost`), `PluginEnvelopeV2` (`{ envelope_version: 2, kind, event, correlation_id, locale, principal, dispatch_depth, payload }`), `od.i18n.{__,_x,_n,_nx,batch}`, `od.log.{info,warn,error}`, `od.escapeHtml(text)`, `od.escapeAttr(text)`.
- **Commerce Gateway Host ABI (`od.commerce.*` & `filter:commerce/checkout_redirect`, Schema `4` + `min_host_version >= "0.2.0"`):**
  - Read (`permissions.commerce_read` or `commerce_write`, capability `"commerce_read"` or `"commerce_write"`): `od.commerce.getOrder(idOrOrderNumberOrOpts)`.
  - Mutate (`permissions.commerce_write`, capability `"commerce_write"`, allowed ONLY in `Standard`, `AsyncPostCommit`, `RoutePost`, blocked in read-only hooks/GET routes/Safe Mode): `od.commerce.markOrderPaid({ id?, orderNumber?, expectedAmountMinor?, currencyCode?, gatewayId, transactionRef, note? })`, `od.commerce.updateFulfillment({ id?, orderNumber?, status, trackingNumber?, trackingUrl? })`, `od.commerce.addOrderNote({ id?, orderNumber?, message })`. Notice `markOrderPaid` verifies amount/currency and idempotently reconciles gateway receipts (reference plugin: `cms/examples/plugins/vietqr-webhook-plugin/`).
  - External Checkout Redirect (`filter:commerce/checkout_redirect`): receives `(defaultRedirectUrl, context, env)` with `{ order_id, order_number, total_minor, payment_method, currency_code }`; returned redirect URLs are validated strictly (site-relative `/` without `//` or clean `https://` without credentials/whitespace/control chars), falling back to the default `/order-received` URL on invalid returns.
