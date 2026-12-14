"""Transport fixtures exercise the installed recipe without a site or credentials."""
import json
from pathlib import Path
import re
import runpy
import unittest
from unittest.mock import Mock
from urllib.error import HTTPError

AUTHOR = Path(__file__).resolve().parents[1] / "skills/opendash-theme-authoring"
client = runpy.run_path(str(AUTHOR / "examples/remote_theme_client.py"))
BP = {"blueprint_version": 1, "entries": [{"content_type": "page", "slug": "about",
                                           "title": "About", "status": "draft"}]}
PREVIEW = {"creates": ["entries[0]"], "conflicts": [], "preview_token": "temporary",
           "expires_in_seconds": 600, "applied": False}


def routes(*actions):
    return {"paths": {"/api/v1/themes/{slug}/" + action: {"post": {}} for action in actions}}


def tools():
    rows = []
    for action in ("audit", "starter"):
        fields = {"slug": {"type": "string"}, "blueprint": {"type": "object"}}
        required = ["slug"]
        if action == "audit":
            fields.update(revision_id={"type": "string"})
        else:
            required.append("blueprint")
            fields.update(apply={"type": "boolean", "default": False},
                          preview_token={"type": "string"})
        rows.append({"name": "theme_" + action, "inputSchema": {
            "type": "object", "properties": fields, "required": required, "additionalProperties": False}})
    return {"result": {"tools": rows}}


def reply(data):
    return {"result": {"isError": False, "content": [{"type": "text", "text": json.dumps(data)}]}}


def audit():
    return {"schema_version": 1, "theme": {"theme_id": "shop", "revision_id": "r1", "digest": "a"*64},
            "status": "pass", "counts": {"errors": 0, "warnings": 0}, "truncated": False,
            "diagnostics": [], "checks": {k: {"status": "not_run"} for k in ("install", "reinstall", "browser")}}


class Portability(unittest.TestCase):
    def test_older_hosts_never_write(self):
        for transport, response in [("rest", routes("audit")), ("mcp", {"result": {"tools": []}})]:
            send = Mock(return_value=response)
            with self.assertRaises(ValueError):
                client["portability"](send, transport, "starter", "shop", blueprint=BP,
                                      apply=True, preview_token="temporary")
            self.assertEqual(send.call_count, 1)
            self.assertNotIn("blueprint", str(send.call_args))

    def test_incompatible_schema_is_not_support(self):
        data = tools()
        data["result"]["tools"][1]["inputSchema"]["properties"]["apply"]["default"] = True
        self.assertEqual(client["discover"](Mock(return_value=data), "mcp"),
                         {"audit": True, "starter": False})

    def test_preview_and_authorized_apply(self):
        for transport in ("rest", "mcp"):
            for apply in (False, True):
                data = dict(creates=["entries[0]"], conflicts=[], applied=True) if apply else PREVIEW
                send = Mock(side_effect=[routes("starter"), data] if transport == "rest"
                            else [tools(), reply(data)])
                flags = dict(apply=True, preview_token="temporary") if apply else {}
                self.assertEqual(client["portability"](send, transport, "starter", "shop",
                                                        blueprint=BP, **flags), data)
                expected = dict(blueprint=BP, **flags)
                if transport == "rest":
                    self.assertEqual(send.call_args.args, ("/api/v1/themes/shop/starter", expected))
                else:
                    self.assertEqual(send.call_args.args[1]["params"],
                                     {"name": "theme_starter", "arguments": dict(expected, slug="shop")})

    def test_reject_before_discovery(self):
        send = Mock()
        for flags in (dict(apply=True), dict(preview_token="unused"), dict(apply=True, preview_token=""),
                      dict(revision="other"), dict(apply="true", preview_token="temporary")):
            with self.assertRaises(ValueError):
                client["portability"](send, "rest", "starter", "shop", blueprint=BP, **flags)
        with self.assertRaises(ValueError):
            client["portability"](send, "rest", "audit", "../other")
        send.assert_not_called()

    def test_error_or_conflict_never_retries(self):
        for transport, responses in [("mcp", [tools(), {"result": {"isError": True}}]),
                                     ("mcp", [tools(), {"error": {"code": -1}}]),
                                     ("rest", [routes("starter"), HTTPError("", 409, "", {}, None)]),
                                     ("rest", [routes("starter"), dict(PREVIEW, conflicts=["collision"])])]:
            send = Mock(side_effect=responses)
            with self.assertRaises((HTTPError, ValueError)):
                client["portability"](send, transport, "starter", "shop", blueprint=BP)
            self.assertEqual(send.call_count, 2)

    def test_audit_is_pinned_and_incomplete_is_not_success(self):
        for status in ("pass", "review", "fail"):
            data = dict(audit(), status=status)
            send = Mock(side_effect=[tools(), reply(data)])
            report = client["portability"](send, "mcp", "audit", "shop", revision="r1", blueprint=BP)
            self.assertEqual(report["status"], status)
            self.assertEqual(send.call_args.args[1]["params"]["arguments"],
                             dict(slug="shop", revision_id="r1", blueprint=BP))
        for data in (dict(audit(), truncated=True), dict(audit(), schema_version=2),
                     dict(audit(), theme=dict(audit()["theme"], revision_id="r2"))):
            with self.assertRaises(ValueError):
                client["portability"](Mock(side_effect=[routes("audit"), data]), "rest",
                                      "audit", "shop", revision="r1")

    def test_documented_preview_matches_wire_format(self):
        text = (AUTHOR / "references/remote-operations.md").read_text(encoding="utf-8")
        samples = [json.loads(s) for s in re.findall(r"^```json\n(.*?)^```", text, re.M | re.S)]
        send = Mock(side_effect=[tools(), reply(PREVIEW)])
        client["portability"](send, "mcp", "starter", "sample-store", blueprint=BP)
        self.assertIn(send.call_args.args[1]["params"], samples)


icon_summary = client["icon_summary"]
summarize_editability = client["summarize_editability"]


class IconEvidence(unittest.TestCase):
    def setUp(self):
        from hashlib import sha256

        self.listing = dict(
            selection=dict(theme_id="shop", revision_id="r1", version=1),
            revisions=[
                dict(theme_id="shop", revision_id="r1", folder_slug="sample-folder")
            ],
        )
        self.available = True
        self.page = dict(
            plugin_icons_version=1,
            plugin_icons_partial=False,
            revision="sample-folder:abcd",
            items=[
                dict(
                    name="p-" + sha256(b"store").hexdigest()[:24] + "-box",
                    source="plugin",
                    owner_id="store",
                    local_name="box",
                    labels={"en": "private label"},
                )
            ],
            next_cursor=None,
        )
        self.calls = 0

    def send(self, path, body=None):
        from urllib.parse import parse_qs, urlsplit

        if path == "/api/v1/openapi.json":
            return {
                "paths": {
                    "/api/v1/themes/{slug}/icons": {"get": {"x-scope": "site:read"}}
                }
                if self.available
                else {}
            }
        if path == "/api/v1/themes":
            return self.listing
        if path == "/mcp":
            if body["method"] == "tools/list":
                props = {
                    k: {"type": "integer" if k in ("limit", "cursor") else "string"}
                    for k in ("slug", "name", "limit", "cursor", "revision")
                }
                return {
                    "result": {
                        "tools": [
                            dict(
                                name="list_theme_icons",
                                inputSchema=dict(
                                    type="object", properties=props, required=["slug"]
                                ),
                            )
                        ]
                        if self.available
                        else []
                    }
                }
            name = body["params"]["name"]
            if name == "list_themes":
                data = self.listing
            else:
                self.assertEqual(name, "list_theme_icons")
                args = body["params"]["arguments"]
                self.assertEqual(args["slug"], "sample-folder")
                data = self.fetch(args)
            return {
                "result": {"isError": False, "content": [{"text": json.dumps(data)}]}
            }
        self.assertTrue(path.startswith("/api/v1/themes/sample-folder/icons?"))
        self.assertIsNone(body)
        return self.fetch({k: v[0] for k, v in parse_qs(urlsplit(path).query).items()})

    def fetch(self, args):
        self.calls += 1
        if self.calls % 2 == 0:
            self.assertEqual(args["revision"], self.page["revision"])
        return self.page.copy()

    def test_icons(self):
        for transport in ("rest", "mcp"):
            for partial in (False, True):
                self.page["plugin_icons_partial"] = partial
                result = icon_summary(self.send, transport, "sample-folder")
                self.assertEqual(
                    result["coverage"], "partial" if partial else "complete"
                )
                self.assertEqual(result["provider_ids"], ["store"])
                self.assertNotIn("private label", json.dumps(result))
            self.available = False
            self.assertEqual(
                icon_summary(self.send, transport, "sample-folder")["coverage"],
                "unsupported",
            )
            self.available = True
            self.page["plugin_icons_version"] = 2
            self.assertEqual(
                icon_summary(self.send, transport, "sample-folder")["coverage"],
                "unsupported",
            )
            self.page["plugin_icons_version"] = 1
            self.calls = 0
            self.page["next_cursor"] = 1
            with self.assertRaises(ValueError):
                icon_summary(self.send, transport, "sample-folder")
            self.page["next_cursor"] = None
            self.calls = 0
            self.page["items"][0]["owner_id"] = "other"
            with self.assertRaises(ValueError):
                icon_summary(self.send, transport, "sample-folder")
            self.page["items"][0]["owner_id"] = "store"
            self.calls = 0

    def test_counts(self):
        self.assertIsNone(summarize_editability({})["protected"])
        self.assertIsNone(
            summarize_editability({"editability": {"version": 2}})["named"]
        )
        target = dict(check="source", target="demo")
        parent = dict(
            **target,
            path="blocks[0]",
            block_type="core/section",
            named=False,
            opaque=False,
            inherited_policy="none",
            local_policy="none",
            effective_policy="none",
            protected_descendant=True,
        )
        child = dict(
            parent,
            path="blocks[0].children[0]",
            local_policy="structure",
            effective_policy="structure",
            named=True,
        )
        leaf = dict(
            child,
            path=child["path"] + ".children[0]",
            inherited_policy="structure",
            local_policy="none",
            protected_descendant=False,
            opaque=True,
        )
        ref = dict(
            **target,
            block_path=leaf["path"],
            path=leaf["path"] + ".props.entry",
            kind="entry",
        )
        inv = dict(
            version=1,
            truncated=False,
            targets=[
                dict(
                    **target,
                    kind="layout",
                    block_count=3,
                    canonical_target_key=None,
                    region_key="main",
                    outside_region=False,
                    opaque=False,
                )
            ],
            blocks=[parent, child, leaf],
            references=[ref, dict(ref, path=ref["path"] + "2")],
            scanned=dict(targets=1, blocks=3, references=2),
            omitted=dict(targets=0, blocks=0, references=0),
        )
        report = dict(editability=inv, truncated=False)
        result = summarize_editability(report)
        self.assertEqual(
            (
                result["named"],
                result["protected"],
                result["opaque"],
                result["references_by_kind"]["entry"],
            ),
            (2, 2, 1, 2),
        )
        inv["omitted"]["blocks"] = 1
        with self.assertRaises(ValueError):
            summarize_editability(report)
        inv["scanned"]["blocks"] = 4
        inv["targets"][0]["block_count"] = 4
        inv["truncated"] = report["truncated"] = True
        self.assertEqual(summarize_editability(report)["coverage"], "partial")
        ref["block_path"] = "missing"
        with self.assertRaises(ValueError):
            summarize_editability(report)

    def test_page_budget_and_invalid_cursor(self):
        def send(path, body=None):
            if path == "/api/v1/openapi.json":
                return self.send(path)
            self.calls += 1
            return dict(
                self.page,
                items=[dict(name=f"key-{self.calls:03}", source="theme")],
                next_cursor=self.calls,
            )

        result = icon_summary(send, "rest", "sample-folder")
        self.assertEqual(
            (self.calls, result["coverage"], result["counts_by_source"]),
            (64, "incomplete", None),
        )
        self.calls = 0
        self.page["next_cursor"] = True
        with self.assertRaises(ValueError):
            icon_summary(self.send, "rest", "sample-folder")
        self.calls = 0
        self.page["next_cursor"] = None
        self.page["plugin_icons_partial"] = 0
        with self.assertRaises(ValueError):
            icon_summary(self.send, "mcp", "sample-folder")

class PagedEvidence(unittest.TestCase):
    def test_paginated_inventory(self):
        base = dict(check="source", target="index")
        rows = [dict(row_type="target", data=dict(
            base, kind="layout", canonical_target_key="index", region_key="main",
            outside_region=False, block_count=513, opaque=False))]
        for i in range(513):
            path = "blocks[499].children[0]" if i == 500 else f"blocks[{i}]"
            rows.append(dict(row_type="block", data=dict(
                base, path=path, named=True, protected_descendant=False, opaque=False,
                block_type="core/image", inherited_policy="none", local_policy="none",
                effective_policy="none")))
            if i >= 387:
                rows.append(dict(row_type="reference", data=dict(
                    base, block_path=path, path=path+".props.image", kind="media")))

        def fetch(page):
            i = 614 if page else 0
            return dict(status="pass", truncated=False, editability=dict(
                snapshot="a"*64, version=2, start=i, rows=rows[i:640 if i else 614],
                scanned=dict(targets=1, blocks=513, references=126),
                next_cursor=None if i else "second", scan_interrupted=False))

        data = client["collect_inventory"](fetch)
        summary = client["summarize_editability"](data)
        self.assertEqual(summary["coverage"], "complete")
        self.assertEqual(summary["named"], 513)
        self.assertEqual(summary["references_by_kind"]["media"], 126)
        for key, value in [("snapshot", "b"*64), ("start", 615), ("next_cursor", "second")]:
            def changed(page):
                result = fetch(page)
                if page:
                    result["editability"][key] = value
                return result
            with self.assertRaises(ValueError):
                client["collect_inventory"](changed)

    def test_batch_boundary(self):
        def fetch(page):
            start = int(page.get("cursor", 0))
            target = dict(check="source", target=f"page-{start}", kind="layout",
                          canonical_target_key=None, region_key=None, outside_region=False,
                          opaque=False, block_count=0)
            return dict(status="pass", truncated=False, editability=dict(
                snapshot="c" * 64, version=2, start=start,
                rows=[dict(row_type="target", data=target)],
                scanned=dict(targets=9, blocks=0, references=0),
                next_cursor=str(start+1) if start<8 else None, scan_interrupted=False))

        partial = client["collect_inventory"](fetch)
        self.assertEqual(partial["status"], "review")
        self.assertTrue(partial["truncated"])
        self.assertEqual(partial["editability"]["omitted"]["targets"], 1)
        complete = client["collect_inventory"](fetch, lambda position: position == 8)
        self.assertEqual(complete["status"], "pass")
        self.assertEqual(len(complete["editability"]["targets"]), 9)
