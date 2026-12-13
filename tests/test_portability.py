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
