---
name: opendash-theme-release
description: Verify readiness, hand off a portable OpenDash theme ZIP or coordinate authorized site deployment, activation, publication, smoke checks and rollback. Use for release decisions after theme QA.
---

# Release an OpenDash theme or website

Use the [Core-first editing map](../opendash-theme-design/references/core-first.md) for each section. Deliver new themes with zero Theme Options. Preserve existing settings during maintenance unless migrating them is in scope. Verify replacements and document any explicitly requested exception.

Start read-only. Identify the requested output and exact action. A distributed theme and a populated site require separate reports even if based on one design. Use the [handoff records](references/handoff.md).

## Decide whether to proceed

1. Refresh site capabilities, target, active theme, overrides and revision using [remote operations](../opendash-theme-authoring/references/remote-operations.md). Resolve any drift before accepting earlier work. For package-only work identify the installation test target and the actual archive.
2. Recompute the [verification matrix](../opendash-theme-qa/references/verification-matrix.md) against independently confirmed inputs. Inspect evidence including design acceptance. Any required check missing, stale or unverified means HOLD. Browser output alone is insufficient.
3. Confirm explicit owner authority matching **destination, artifact, revision and action**. Distinguish installing, activating, deploying site data and publishing a public package. Never infer permission from QA, a prior version or a Home approval. Honor matching approval already given. Without it, provide the proposed action and stop. Require authorization before publicly effective saves including overrides, immediate types, settings and published entries.
4. Recheck permissions and revision immediately before acting. Stop on changed inputs. Record outcome and smoke evidence separately from readiness.

Keep a portable starter Blueprint outside the ZIP. Treat [starter preview and apply](../opendash-theme-authoring/references/remote-operations.md#portable-content-and-static-audit) as a separate approval. Refresh the static audit after any change. Never infer successful installation or reinstallation from that report.

## Portable theme

Verify zero Theme Options on the deliverable and starter using the editing map. Record any authorized exceptions separately. Build from reviewed theme sources only. Inspect the manifest, templates, parts, patterns, assets, translations and optional code. Exclude real content, backups, databases, runtime state, credentials, local configuration, private references and unlicensed assets. Inspect nested files and reject symlinks or unsafe paths. Include redistribution rights, required CMS version, dependencies, licenses and setup instructions.

Where authorized local tools exist use `opendash check theme <dir>` and `opendash pack theme <dir> --out <archive.zip>`. Remote file reads alone do not create an archive. If packaging or clean installation is unavailable, hand off a source inventory with BLOCKED status. No invented export API.

Hash the final ZIP with SHA-256. Install that exact ZIP on a clean, isolated authorized site. Confirm dependency behavior, missing data, assets, editing and persistence. Recheck the digest before delivery. Retain the prior artifact. Withdraw a defective release only with authority. Replacing an archive cannot restore a customer's site.

## Populated site

Confirm target identity, content, media, menus, forms, redirects, Commerce data, overrides and secrets ownership. Record the current theme, destination backup, tested restore procedure and rollback owner. Preview first. Never apply demo seeds on production. Use only the host's supported and authorized deployment mechanism. If activation alone is approved, use activate_theme or POST /api/v1/themes/{slug}/activate with design:write on that target only.

Smoke-check the active theme, primary routes, assets, navigation, access and relevant purchase flow without a real order. Record PASS, FAIL or BLOCKED with evidence. On failure stop writes, preserve diagnostics and compare current revisions. If explicitly authorized and safe, reselect the prior theme and recheck. Never auto-restore data over intervening customer edits. Permission loss or an ambiguous response requires readback and escalation to the rollback owner.
