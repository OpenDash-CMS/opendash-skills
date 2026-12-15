"""Offline contract and documentation tests for V2 demo taxonomy guidance."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages/opendash-theme-kit"))
import check_contract as check


def supports_demo_v2(returncode, stdout):
    if returncode != 0:
        return False
    try:
        data = check.strict_json(stdout)
    except (ValueError, TypeError):
        return False
    versions = data.get("demo_versions")
    return (
        isinstance(data, dict)
        and data.get("ok") is True
        and isinstance(versions, list)
        and any(type(v) is int and v == 2 for v in versions)
        and data.get("term_descriptions") is True
        and data.get("term_groups") is True
    )


def validate_v2_manifest_and_sidecar(manifest_text, sidecar_text):
    manifest = check.strict_json(manifest_text)
    sidecar = check.strict_json(sidecar_text)
    check.require(manifest.get("demo_version") == 2, "expected demo_version 2")
    check.require(sidecar.get("version") == 1, "expected sidecar version 1")
    descriptions = sidecar.get("descriptions", [])
    groups = sidecar.get("groups", [])
    check.require(bool(descriptions or groups), "empty term selection")
    allowed_types = {
        "text", "textarea", "number", "range", "boolean", "url", "link",
        "select", "checkbox", "radio_buttons", "group", "repeater", "media", "gallery",
    }
    for grp in groups:
        for spec in grp.get("fields", []):
            check.require(spec.get("type") in allowed_types, "unsupported field type")
    return manifest, sidecar


class DemoTaxonomyContractTests(unittest.TestCase):
    def test_docs_cover_v2_workflow_and_rules(self):
        authoring = (ROOT / "skills/opendash-theme-authoring/references/blueprint-and-seed.md").read_text(encoding="utf-8")
        qa = (ROOT / "skills/opendash-theme-qa/references/verification-matrix.md").read_text(encoding="utf-8")
        handoff = (ROOT / "skills/opendash-theme-release/references/handoff.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "theme demo capabilities --json",
            "--term-description",
            "--term-group",
            "terms.json",
            "15 KiB",
            "511 KiB",
            "create_only",
        ):
            self.assertIn(needle, authoring)
        self.assertIn("theme demo capabilities --json", qa)
        self.assertIn("PRAGMA integrity_check", qa)
        self.assertIn("PRAGMA foreign_key_check", qa)
        self.assertIn("SHA256SUMS", handoff)
        self.assertIn("Offline demo V2", readme)

    def test_capability_probe_rejects_old_partial_and_malformed_outputs(self):
        valid = json.dumps({
            "ok": True,
            "demo_versions": [1, 2],
            "term_descriptions": True,
            "term_groups": True,
        })
        self.assertTrue(supports_demo_v2(0, valid))
        for rc, out in (
            (1, valid),
            (0, "OpenDash CMS Usage:\n  opendash theme demo <action>"),
            (0, '{"ok": true, "demo_versions": [1], "term_descriptions": false, "term_groups": false}'),
            (0, '{"ok": true, "demo_versions": [1, 2], "term_descriptions": true, "term_groups": false}'),
            (0, '{"ok": true, "demo_versions": ["2"], "term_descriptions": true, "term_groups": true}'),
            (0, '{"ok": true, "ok": true, "demo_versions": [1, 2], "term_descriptions": true, "term_groups": true}'),
            (0, "not-json"),
        ):
            self.assertFalse(supports_demo_v2(rc, out), f"unexpected pass for rc={rc} out={out}")

    def test_synthetic_v2_manifest_and_sidecar_validation(self):
        manifest = json.dumps({
            "demo_version": 2,
            "theme_id": "sample-theme",
            "theme_version": "0.1.0",
            "theme_digest": "a" * 64,
            "default_locale": "en",
            "requires_commerce": True,
        })
        sidecar = json.dumps({
            "version": 1,
            "descriptions": ["category"],
            "groups": [{
                "taxonomy": "product_cat",
                "local_key": "faqs",
                "title": "FAQ",
                "fields": [{"type": "repeater", "key": "items", "label": "Items", "fields": []}],
            }],
            "terms": [
                {"taxonomy": "category", "locale": "en", "slug": "news", "description": "News"},
                {"taxonomy": "product_cat", "locale": "en", "slug": "cups", "values": {"items": []}},
            ],
        })
        m, s = validate_v2_manifest_and_sidecar(manifest, sidecar)
        self.assertEqual(m["demo_version"], 2)
        self.assertEqual(len(s["terms"]), 2)
        with self.assertRaises(ValueError):
            validate_v2_manifest_and_sidecar(manifest, '{"version":1,"version":1}')


if __name__ == "__main__":
    unittest.main()
