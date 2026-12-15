"""Check the offline authoring gates against V1, without needing a running site."""
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest

SKILLS = Path(__file__).resolve().parents[1] / "skills"
THEME = runpy.run_path(str(SKILLS / "opendash-theme-authoring/scripts/check_theme_quality.py"))
PLUGIN = runpy.run_path(str(SKILLS / "opendash-plugin-authoring/scripts/check_plugin_quality.py"))


class V1Contracts(unittest.TestCase):
    def test_retired_product_grid_in_markup_and_pattern(self):
        for name, accepted in (("core/product-grid", False), ("core/product-list", True)):
            with self.subTest(block=name):
                markup, pattern = [], []
                THEME["_check_html_layout_and_cdns"]("index.html", f"<!-- od:{name} {{}} /-->", markup)
                THEME["_walk_pattern_blocks"]("patterns/cards.json", [{"block_id": name}], pattern)
                for errors in (markup, pattern):
                    if accepted:
                        self.assertEqual(errors, [])
                    else:
                        self.assertIn("unknown core block 'core/product-grid'", " ".join(errors))

    def test_plugin_schema_and_permissions(self):
        manifest = dict(id="fixture-hooks", version="1.0.0", api_version=1, manifest_schema=4,
                        min_host_version="0.1.0", name="Hooks", entrypoint="plugin.js")
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "plugin.js").write_text("// fixture", encoding="utf-8")
            for override, message in [
                ({}, None),
                ({"manifest_schema": 3}, "must be 4"),
                ({"min_host_version": None}, "requires min_host_version"),
                ({"permissions": {"render_trusted_html": False}}, "render_trusted_html"),
            ]:
                with self.subTest(override=override):
                    (root / "manifest.json").write_text(json.dumps(manifest | override), encoding="utf-8")
                    result = PLUGIN["check_plugin_dir"](root)
                    self.assertEqual(result["ok"], message is None, result["errors"])
                    if message:
                        self.assertIn(message, " ".join(result["errors"]))
