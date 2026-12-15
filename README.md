# OpenDash Skills

Build and verify editable OpenDash themes through REST or HTTP MCP. Start with [opendash-theme](skills/opendash-theme/SKILL.md) and a site you are authorized to use. Configure authentication outside chat. Before writing, discover the actual site's capabilities and review the intended changes.

1.4.0 is unreleased. No download or publication is required for local development.
From a reviewed checkout, use the [kit guide](packages/opendash-theme-kit/README.md) for the seven entrypoints and installation safeguards.

## Zero Theme Options

Follow the [Core-first editing map](skills/opendash-theme-design/references/core-first.md) for new themes. Keep content in CMS records and editable Core blocks. Check the manifest of a theme directory or ZIP with `python3 skills/opendash-theme-authoring/scripts/check_theme_quality.py THEME --zero-theme-options`. Check starter data, consumers and the connected site separately. Preserve existing settings outside an authorized migration.

## Reading settings

For populated sites, use an editable Homepage and a separate Posts page for the blog archive. Follow the [assignment and migration procedure](skills/opendash-theme-authoring/references/remote-operations.md#homepage-and-posts-page) and [test both routes](skills/opendash-theme-qa/references/verification-matrix.md#reading-routes).

## List pagination

Follow the [section rules](skills/opendash-theme-design/references/core-first.md#list-pagination) and [public navigation checks](skills/opendash-theme-qa/references/verification-matrix.md#list-navigation). Keep recommendations bounded and preserve paging for primary results.

## Optional site operations

The [connected authoring guide](skills/opendash-theme-authoring/references/remote-operations.md#portable-content-and-static-audit) covers static audits and preview-bound starter imports. These contracts were introduced by [CMS #773](https://github.com/OpenDash-CMS/opendash-cms/pull/773) at `6692b9912239f408a2116229e3c4ca0e095d1cb3`. The catalog pin identifies block data only. Check each operation on the live host before use. Offline tests cover requests, tool discovery and unsupported hosts. Verify real write authority, installation, reinstallation and browser behavior separately in an authorized test environment.

## Offline demo V2 taxonomy data

For offline theme demo packaging carrying selected public term descriptions and user field groups (`demo_version: 2`, `terms.json`), follow the capability probe, selection, Admin headroom (`15 KiB` term / `511 KiB` group), create-only preview/apply, and separate Reading Blueprint procedure in [blueprint-and-seed](skills/opendash-theme-authoring/references/blueprint-and-seed.md#offline-theme-demo-packages-v1-and-v2-taxonomy-data), the QA checklist in [verification-matrix](skills/opendash-theme-qa/references/verification-matrix.md#offline-demo-v2-taxonomy-checks), and the artifact-separation rules in [handoff](skills/opendash-theme-release/references/handoff.md#offline-demo-v2-delivery-separation).

## Work offline

Use Python 3.11 and Git. Run these commands from a clean checkout. The last command requires CPython 3.11 on macOS or Linux and a new output directory outside the repository.

```sh
python3 packages/opendash-theme-kit/check_contract.py --check
python3 -m unittest discover -s tests
python3.11 packages/opendash-theme-kit/distribution.py build --out ../local-kit
```

This creates a local candidate. Inspect its SHA-256 pins before running the installer from the same trusted commit.
For example, set PIN to the metadata digest printed by your build and PROJECT to an existing project directory.

```sh
helper=packages/opendash-theme-kit/distribution.py
meta=../local-kit/opendash-theme-kit-1.4.0.json
python3 -I "$helper" verify --metadata "$meta" --sha256 "$PIN"
python3 -I "$helper" install --metadata "$meta" --sha256 "$PIN" --project "$PROJECT"
python3 -I "$helper" status --project "$PROJECT"
```

A valid local package does not establish compatibility with a particular CMS. Check the [pinned source](cms-source.json) and use live discovery.

## Maintain the CMS snapshot

Use a clean **detached** checkout of OpenDash-CMS/opendash-cms at the exact full SHA in cms-source.json. The comparison runs trusted CMS code including Cargo build scripts. Use a read-only job without credentials. Keep all seven skill sources in this repo. CMS owns live behavior and its Rust exporter.

```sh
git clone https://github.com/OpenDash-CMS/opendash-cms.git ../cms-contract
CMS_ROOT=../cms-contract
git -C "$CMS_ROOT" checkout --detach "$(python3 -c 'import json; print(json.load(open("cms-source.json"))["commit"])')"
python3 scripts/sync-catalog.py --cms-root "$CMS_ROOT" --check
```

The Linux integration gate checks the exact commit, exporter output, icon data, manifests and handwritten Markdown tables. Offline builds only verify local consistency. Require both gates on the reviewed revision.

### Manual recovery and updates

Fetch the official main branch and review its commit before executing the comparison.

```sh
git -C "$CMS_ROOT" fetch origin main
SHA=$(git -C "$CMS_ROOT" rev-parse FETCH_HEAD)
git -C "$CMS_ROOT" checkout --detach "$SHA"
python3 scripts/sync-catalog.py --cms-root "$CMS_ROOT" --compare "$SHA"
```

- If contracts and catalog bytes agree, keep the previous pin. No PR is needed.
- If a check fails, review diagnostics and fix stale guidance or examples by hand on a clean feature branch. Commit the reviewable changes before retrying. Never suppress a failed check by updating the digest alone.
- For a validated catalog change run `python3 scripts/sync-catalog.py --cms-root "$CMS_ROOT" --update "$SHA"`. Inspect the two-file diff, commit and run the pinned check again. After interruption retry the update for journal recovery. Preserve the journal and local changes if manual reconciliation is required.

The daily or manual comparison on main can propose a draft on automation/cms-catalog. The write job independently retrieves only the approved data blob. If permissions block PR creation, use the local steps above and open a manual PR. If the branch diverges, inspect its history with the maintainer before reconciling. Never rewrite manual changes. Do not rely on a bot push triggering CI. Dispatch Skills CI on the proposed branch and verify the exact head before merge. No automated publication.
