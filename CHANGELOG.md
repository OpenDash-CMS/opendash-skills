# Changes

## 1.4.0 (unreleased)

- Sync `core-catalog.json` and `cms-source.json` to OpenDash CMS `v0.8.0` (`1bf5bd915a762bc6e94cb7d4ecb817ea2627defb`). Update `opendash-plugin-authoring` and `opendash-theme-authoring` for the 62 hooks/filters across Core, Wave 1–2, and Commerce (enforcing `min_host_version >= 0.7.1` and reserved `commerce/*` emit rules in `check_plugin_quality.py`), 16 standard `od_hook` convention slots, declarative Admin/Login UI slots, and `v0.7.0`–`v0.8.0` CSP/guest-cache/media guidance.
- Set explicit pagination rules for supporting lists and verify primary navigation on the public site.

- Default new theme workflows to zero Theme Options. Check manifest declarations with `--zero-theme-options` and audit template parts before splitting or merging sections.

- Discover optional starter imports and static audits independently. Use typed Blueprint keys for portable content. The new operations require a capable connected host.
- Move the seven shared skills and portable installer from OpenDash CMS into this repository.
- Validate offline examples and package integrity independently from live CMS contract checks.
