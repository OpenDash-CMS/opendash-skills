"""The sample must discover the host's product link before writing any menu."""
import json
from pathlib import Path
import runpy
import unittest

EXAMPLES = Path(__file__).resolve().parents[1] / "skills/opendash-theme-authoring/examples"
seed = runpy.run_path(str(EXAMPLES / "remote_theme_client.py"))["seed_and_preview"]


def recipe(case):
    return json.loads((EXAMPLES / case / "recipe.json").read_text())


class RecipeLinks(unittest.TestCase):
    def test_clean_install_and_custom_product_bases(self):
        shop = recipe("shop")
        raw = shop["blueprint"]["menus"][0]["items"][1]
        self.assertEqual(raw["url"], "/product/canvas-bag")
        for path in (raw["url"], "/products/canvas-bag", "/en/bags/canvas-bag"):
            with self.subTest(path=path):
                writes = []
                visited = []
                link = f'<a href="{path}">Canvas <span>carry</span> bag</a>'

                def preview(route):
                    visited.append(route)
                    return {"/": shop["heading"] + " By appointment " + link * 2,
                            "/inquiry": "Send inquiry", path: raw["label"]}[route]

                seed(shop, writes.append, preview)
                self.assertEqual(len(writes), 2)
                self.assertNotIn("menus", writes[0])
                self.assertEqual(set(writes[1]), {"blueprint_version", "menus"})
                self.assertEqual(writes[1]["menus"][0]["items"][1]["url"], path)
                self.assertEqual(visited[-1], path)
                self.assertEqual(shop, recipe("shop"))

    def test_no_menu_on_missing_unsafe_ambiguous_or_wrong_product(self):
        link = '<a href="/bags/canvas-bag">Canvas carry bag</a>'
        for html in ("", link.replace("carry", "other"), link.replace("canvas-bag", "other"),
                     link.replace("/bags", "//external"), link.replace("/bags", "https://external"),
                     link.replace("/bags", "/../bags"), link + link.replace("/bags", "/other"), link):
            with self.subTest(html=html):
                writes = []
                with self.assertRaises(ValueError):
                    seed(recipe("shop"), writes.append, lambda route: html if route == "/" else "Wrong product")
                self.assertEqual(len(writes), 1)
                self.assertNotIn("menus", writes[0])

    def test_service_keeps_single_import(self):
        service = recipe("service")
        writes = []
        pages = {"/": service["heading"] + " By appointment", "/inquiry": "Send inquiry",
                 "/project/kitchen": "Kitchen renovation"}
        seed(service, writes.append, pages.__getitem__)
        self.assertEqual(writes, [service["blueprint"]])
