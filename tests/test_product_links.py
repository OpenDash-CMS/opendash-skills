"""Use logical menu targets and follow product links rendered by the host."""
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
                self.assertEqual(len(writes), 1)
                self.assertEqual(writes[0]["menus"][0]["items"][1], {
                    "label": raw["label"], "content_type": "product", "entry_slug": "canvas-bag"})
                self.assertEqual(visited[-1], path)
                self.assertEqual(shop, recipe("shop"))

    def test_reject_missing_unsafe_ambiguous_or_wrong_product(self):
        link = '<a href="/bags/canvas-bag">Canvas carry bag</a>'
        for html in ("", link.replace("carry", "other"), link.replace("canvas-bag", "other"),
                     link.replace("/bags", "//external"), link.replace("/bags", "https://external"),
                     link.replace("/bags", "/../bags"), link + link.replace("/bags", "/other"), link):
            with self.subTest(html=html):
                shop = recipe("shop")
                pages = {"/": shop["heading"] + " By appointment " + html,
                         "/inquiry": "Send inquiry", "/bags/canvas-bag": "Wrong product"}
                with self.assertRaises(ValueError):
                    seed(shop, lambda bp: None, pages.__getitem__)

    def test_service_keeps_single_import(self):
        service = recipe("service")
        writes = []
        pages = {"/": service["heading"] + " By appointment", "/inquiry": "Send inquiry",
                 "/project/kitchen": "Kitchen renovation"}
        seed(service, writes.append, pages.__getitem__)
        self.assertEqual(writes, [service["blueprint"]])
