"""Executable recipes for disposable local hosts. No repo, site files or CLI needed."""
import json
import os
from pathlib import Path
import re
import sys
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler
from urllib.error import HTTPError


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request(path, body=None):
    headers = {"Authorization": "Bearer " + os.environ["OPENDASH_TOKEN"],
               "Content-Type": "application/json"}
    data = None if body is None else json.dumps(body).encode()
    with build_opener(ProxyHandler({}), NoRedirect()).open(Request(base + path, data=data, headers=headers), timeout=45) as r:
        return json.load(r)


def call(tool, args, path, data=None, reject=False):
    if transport == "rest":
        try:
            result = request("/api/v1/" + path, data)
        except HTTPError as err:
            if reject and err.code in (400, 422):
                return
            raise RuntimeError((path, err.code)) from None
    else:
        reply = request("/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                 "params": {"name": tool, "arguments": args}})
        result = reply["result"]
        if result.get("isError"):
            if reject:
                return
            raise RuntimeError((tool, "tool failed"))
        result = json.loads(result["content"][0]["text"])
    if reject:
        raise AssertionError("Malformed declaration accepted")
    return result


def run(recipe):
    source, slug = recipe["source_slug"], recipe["new_slug"]
    prefix = "themes/" + slug
    args = {"slug": slug}
    before = call("list_themes", {}, "themes")["selection"]
    types = call("list_field_types", {}, "field-types")["items"]
    groups = call("list_field_sets", {}, "field-sets")["items"]
    assert any(row["id"] == "repeater" for row in types)
    assert any(row["id"] == "core/section_header" for row in groups)
    repeat = call("get_field_type_schema", {"type": "repeater"}, "field-types/repeater")
    assert "studio_block" in repeat["contexts"]
    group = call("get_field_set_schema", {"id": "core/section_header"}, "field-sets/core/section_header")
    assert "heading" in [field["key"] for field in group["fields"]]
    for kind in ("field", "field-set", "block", "theme", "builder"):
        assert "$defs" in call("schema_get", {"kind": kind}, "schemas/" + kind)

    call("fork_theme", {"source_slug": source, "new_slug": slug},
         "themes/" + source + "/fork", {"new_slug": slug})

    def read(path):
        return call("read_theme_file", dict(args, path=path), prefix + "/files/" + path)["content"]

    def batch(files, reject=False):
        return call("write_theme_files", dict(args, files=files), prefix + "/files/batch",
                    {"files": files}, reject)

    def file(path, content):
        return {"path": path, "content": content if isinstance(content, str) else json.dumps(content)}

    manifest = json.loads(read("theme.json"))
    assert manifest["theme_id"] == slug
    manifest.setdefault("options", []).append({"type": "text", "key": "banner_note",
                                               "label": "Banner note", "default": "Visit us", "public": True})
    block = {"schema_version": 1, "category": "content", "id": slug + "/highlights",
             "render": "render.html", "title": "Highlights", "fields": [
                 {"use_field_set": group["id"], "pick": ["heading"], "flatten": True},
                 {"key": "cards", "label": "Cards", "type": "repeater", "max_items": 4,
                  "fields": [{"type": "text", "key": "caption", "label": "Caption"}]}]}
    props = {"heading": recipe["heading"], "cards": [{"caption": "By appointment"}]}
    marker = "<!-- od:" + block["id"] + " " + json.dumps({"id": "highlights", "props": props}) + " /-->"
    home = read("index.html")
    anchor = "<!-- /od:core/column -->"
    assert anchor in home
    home = home.replace(anchor, marker + "\n" + anchor, 1)
    template = ('<aside class="remote-highlights"><h2>{{ heading }}</h2>'
                '{% for card in cards %}<p>{{ card.caption }}</p>{% endfor %}</aside>')
    block_path = "blocks/highlights/block.json"
    render = file("blocks/highlights/render.html", template)
    batch([file(block_path, dict(block, fields=[{"use_field_set": "core/unknown"}])), render], True)
    pattern = {"schema_version": 1, "title": "Welcome", "blocks": [
        {"id": "welcome", "block_id": "core/section", "children": [
            {"id": "welcome-title", "block_id": "core/heading", "props": {"text": recipe["heading"]}}]}]}
    batch([file("theme.json", manifest), file("index.html", home), file(block_path, block), render,
           file("patterns/welcome.json", pattern),
           {"path": "assets/swatch.png", "content_base64": recipe["blueprint"]["media"][0]["data_base64"]}])
    assert read("blocks/highlights/render.html") == template
    check = call("validate_theme", args, prefix + "/validate", {})
    assert check["valid"] and not check["diagnostics"], check
    bp = recipe["blueprint"]
    for dry in (True, False):
        call("blueprint_apply", {"blueprint": bp, "mode": "upsert", "dry_run": dry},
             "blueprint/apply?mode=upsert&dry_run=" + str(dry).lower(), bp)
    detail = bp["menus"][0]["items"][1]
    for route, expected in [("/", recipe["heading"]), ("/inquiry", "Send inquiry"),
                            (detail["url"], detail["label"])]:
        preview = call("preview_theme_route", dict(args, route=route), prefix + "/preview", {"route": route})
        assert preview["status"] == 200 and expected in preview["html"], (route, preview["status"], expected)
        if route == "/":
            assert "By appointment" in preview["html"]
    assert before == call("list_themes", {}, "themes")["selection"]
    print("PASS", transport, slug, "validated, seeded and previewed without activation", flush=True)


def discover(send, transport):
    """Read the selected transport. Discovery alone never proves permission."""
    if transport == "rest":
        paths = send("/api/v1/openapi.json")["paths"]
        return {op: isinstance(paths.get("/api/v1/themes/{slug}/" + op, {}).get("post"), dict)
                for op in ("audit", "starter")}
    if transport != "mcp":
        raise ValueError("Choose rest or mcp")
    reply = send("/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    if "error" in reply:
        raise ValueError("MCP discovery failed")
    tools = reply["result"]["tools"]
    available = {}
    for op in ("audit", "starter"):
        matches = [t for t in tools if t.get("name") == "theme_" + op]
        schema = matches[0].get("inputSchema", {}) if len(matches) == 1 else {}
        props = schema.get("properties", {})
        types = {"slug": "string", "blueprint": "object"}
        if op == "starter":
            types.update(apply="boolean", preview_token="string")
        else:
            types.update(revision_id="string")
        required = {"slug", "blueprint"} if op == "starter" else {"slug"}
        available[op] = (schema.get("type") == "object"
                         and set(schema.get("required", [])) == required
                         and all(props.get(k, {}).get("type") == v for k, v in types.items())
                         and (op != "starter" or props["apply"].get("default") is False))
    return available


def portability(send, transport, op, slug, *, blueprint=None, revision=None,
                apply=False, preview_token=None):
    """Use only the dedicated operations. Never retry a mutation or change transports."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", slug) or op not in ("starter", "audit"):
        raise ValueError("Invalid theme or operation")
    payload = {}
    if blueprint is not None:
        if not isinstance(blueprint, dict) or blueprint.get("blueprint_version") != 1:
            raise ValueError("Supply a V1 Blueprint object")
        payload["blueprint"] = blueprint
    if type(apply) is not bool or apply != (preview_token is not None):
        raise ValueError("Explicit apply and fresh preview token must be supplied together")
    if op == "starter":
        if blueprint is None or revision is not None:
            raise ValueError("Starter requires a Blueprint and the active selection")
        if apply:
            if not isinstance(preview_token, str) or not preview_token.strip():
                raise ValueError("Empty preview token")
            payload.update(apply=True, preview_token=preview_token)
    elif apply:
        raise ValueError("Audit is read only")
    elif revision is not None:
        payload["revision_id"] = revision
    if not discover(send, transport)[op]:
        raise ValueError("Operation unavailable on this transport. No fallback.")
    if transport == "rest":
        result = send("/api/v1/themes/" + slug + "/" + op, payload)
    else:
        reply = send("/mcp", {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                              "params": {"name": "theme_" + op,
                                         "arguments": dict(payload, slug=slug)}})
        if "error" in reply or reply["result"].get("isError") is not False:
            raise ValueError("MCP operation failed. Inspect the site before retrying.")
        result = json.loads(reply["result"]["content"][0]["text"])
    if op == "audit":
        theme = result["theme"]
        if (result["schema_version"] != 1 or theme["theme_id"] != slug or not theme["digest"]
                or (revision is not None and theme["revision_id"] != revision)
                or result["status"] not in ("pass", "review", "fail")
                or not isinstance(result["diagnostics"], list)
                or any(result["checks"][k]["status"] != "not_run" for k in ("install", "reinstall", "browser"))
                or (result["status"] == "pass" and
                    (result["truncated"] or result["counts"]["errors"] or result["counts"]["warnings"]))):
            raise ValueError("Inconsistent static audit")
    elif (result["applied"] is not apply or result["conflicts"] != [] or not result["creates"]
          or (not apply and (not isinstance(result["preview_token"], str)
                             or not result["preview_token"] or not 0 < result["expires_in_seconds"] <= 600))):
        raise ValueError("Unexpected starter response. Stop and inspect the site.")
    return result


def main(argv):
    import argparse
    global base, transport
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("url")
    parser.add_argument("transport", choices=("rest", "mcp"))
    parser.add_argument("operation", choices=("service", "shop", "discover", "audit", "starter"))
    parser.add_argument("slug", nargs="?")
    parser.add_argument("--revision")
    parser.add_argument("--blueprint", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    base, transport = args.url, args.transport
    if not re.fullmatch(r"http://127\.0\.0\.1:[0-9]+", base):
        parser.error("Use a disposable loopback host")
    if args.operation in ("service", "shop", "discover"):
        if args.slug or args.blueprint or args.apply or args.revision:
            parser.error("Unexpected arguments")
        if args.operation == "discover":
            print(json.dumps(discover(request, transport)))
        else:
            run(json.loads((Path(__file__).parent / args.operation / "recipe.json").read_text()))
        return 0
    if not args.slug:
        parser.error("Supply the theme ID")
    bp = json.loads(args.blueprint.read_text(encoding="utf-8")) if args.blueprint else None
    result = portability(request, transport, args.operation, args.slug, blueprint=bp,
                         revision=args.revision, apply=args.apply,
                         preview_token=os.environ.get("OPENDASH_PREVIEW_TOKEN") if args.apply else None)
    print(json.dumps(result))
    return {"pass": 0, "fail": 1, "review": 2}[result["status"]] if args.operation == "audit" else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except HTTPError as err:
        print(f"HTTP {err.code}. Stop and check the target before a fresh preview.", file=sys.stderr)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, IndexError, AttributeError):
        print("Operation unavailable or invalid response. Stop and verify the connection and inputs.", file=sys.stderr)
    sys.exit(3)
