import hashlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"packages/opendash-theme-kit"))
import check_contract as check


class Offline(unittest.TestCase):
    def test_pin(self):
        pin = dict(format=1, repository="OpenDash-CMS/opendash-cms", commit="a"*40,
                   catalog_sha256=hashlib.sha256(b"ok").hexdigest())
        check.check_pin(pin, b"ok")
        with self.assertRaises(ValueError):
            check.check_pin(pin, b"changed")
        for change in (dict(format=True), dict(repository="other"), dict(commit="main"), dict(extra=1)):
            with self.assertRaises(ValueError):
                check.check_pin(pin | change, b"ok")

    def test_core_first_workflow(self):
        skills = Path(__file__).resolve().parents[1] / "skills"
        for name in ("theme", "theme-design", "theme-authoring", "theme-qa", "theme-release", "stitch-to-theme"):
            skill = skills / ("opendash-" + name)
            body = (skill / "SKILL.md").read_text()
            link = next(line for line in body.splitlines() if "core-first.md" in line)
            self.assertTrue((skill / link.split("core-first.md")[0].split("(")[-1] / "core-first.md").is_file())
        remote = (skills / "opendash-theme-authoring/references/commerce-remote.md").read_text()
        self.assertIn("Transaction JSON layouts and their creation header are retired", remote)
        self.assertIn("templates/commerce/<slug>.html", remote)
        self.assertNotIn("localized legacy JSON", remote)
        for retired in ("Commerce layouts", "Store styles", "Export the JSON sources"):
            self.assertNotIn(retired, remote)

    def test_catalog_parity(self):
        import json
        import tempfile
        from unittest.mock import patch
        root = Path(__file__).resolve().parents[1] / "skills/opendash-theme-authoring"
        sys.path.insert(0, str(root / "scripts"))
        import check_theme_quality as quality
        blocks = json.loads((root / "references/core-catalog.json").read_text())["blocks"]
        self.assertEqual(quality.BUILTIN_CORE_BLOCKS, set(blocks))
        self.assertIn("core/term-list", quality.BUILTIN_CORE_BLOCKS)
        self.assertNotIn("core/product-grid", blocks)
        self.assertIn("core/product-list", blocks)
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "catalog.json"
            for invalid in ("{}", "[]", '{"blocks":{},"blocks":{}}',
                            json.dumps({"blocks": {"core/missing": blocks["core/term-list"]}})):
                file.write_text(invalid)
                with self.assertRaises(ValueError):
                    quality.catalog_ids(file)
            with patch.object(quality, "BUILTIN_CORE_BLOCKS", frozenset()):
                result = quality.check_theme_dir(Path(directory))
                self.assertFalse(result["ok"])
                self.assertIn("catalog", result["errors"][0])
