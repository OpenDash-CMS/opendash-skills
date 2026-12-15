"""Executable recipes for disposable local hosts. No repo, site files or CLI needed."""
from copy import deepcopy
from html.parser import HTMLParser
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


class ProductLinks(HTMLParser):
    """Collect Storefront title links before installing the sample menu."""

    def __init__(self, product):
        super().__init__()
        self.product = product
        self.paths = set()
        self.href = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.text = []

    def handle_data(self, data):
        if self.href:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag == "a":
            if (self.href and "".join(self.text).strip() == self.product["title"]
                    and self.href.endswith("/" + self.product["slug"])
                    and re.fullmatch(r"/[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*", self.href)):
                self.paths.add(self.href)
            self.href = None


def seed_and_preview(recipe, apply, preview):
    bp = deepcopy(recipe["blueprint"])
    detail = bp["menus"][0]["items"][1]
    if "commerce" in bp:
        # This disposable Storefront fixture has one visible product. The raw
        # JSON menu path is for clean default installs only.
        product, = bp["commerce"]["products"]
        menus = bp.pop("menus")
        apply(bp)
        links = ProductLinks(product)
        links.feed(preview("/"))
        links.close()
        if len(links.paths) != 1:
            raise ValueError("Expected one local Storefront product route before menu import")
        detail["url"], = links.paths
        if product["title"] not in preview(detail["url"]):
            raise ValueError("Unexpected product detail preview")
        apply({"blueprint_version": bp["blueprint_version"], "menus": menus})
    else:
        apply(bp)
    for route, expected in [("/", recipe["heading"]), ("/inquiry", "Send inquiry"),
                            (detail["url"], detail["label"])]:
        html = preview(route)
        assert expected in html, (route, expected)
        if route == "/":
            assert "By appointment" in html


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

    def apply(bp):
        for dry in (True, False):
            call("blueprint_apply", {"blueprint": bp, "mode": "upsert", "dry_run": dry},
                 "blueprint/apply?mode=upsert&dry_run=" + str(dry).lower(), bp)

    def preview(route):
        result = call("preview_theme_route", dict(args, route=route), prefix + "/preview", {"route": route})
        if result["status"] != 200:
            raise ValueError(f"Preview failed for {route} ({result['status']})")
        return result["html"]

    seed_and_preview(recipe, apply, preview)
    assert before == call("list_themes", {}, "themes")["selection"]
    print("PASS", transport, slug, "validated, seeded and previewed without activation", flush=True)


def discover(send, transport, paging=None):
    """Read the selected transport. Discovery alone never proves permission."""
    if transport == "rest":
        paths = send("/api/v1/openapi.json")["paths"]
        if paging is not None:
            operation = paths.get("/api/v1/themes/{slug}/audit", {}).get("post") or {}
            marker = operation.get("x-inventory-page-version")
            _require(marker is None or marker == 2)
            paging[transport] = marker == 2
        return {op: isinstance(paths.get("/api/v1/themes/{slug}/" + op, {}).get("post"), dict)
                for op in ("audit", "starter")}
    if transport != "mcp":
        raise ValueError("Choose rest or mcp")
    reply = send("/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    if "error" in reply:
        raise ValueError("MCP discovery failed")
    tools = reply["result"]["tools"]
    if paging is not None:
        options = [t["inputSchema"]["properties"].get("inventory_page")
                   for t in tools if t.get("name") == "theme_audit"]
        field = options[0] if len(options) == 1 else None
        _require(field is None or field.get("type") == "object")
        paging[transport] = field is not None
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
                apply=False, preview_token=None, continue_audit=None):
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
    paging = {}
    if not discover(send, transport, paging if op == "audit" else None)[op]:
        raise ValueError("Operation unavailable on this transport. No fallback.")
    def fetch(page=None):
        args = payload if page is None else dict(payload, inventory_page=page)
        if transport == "rest":
            return send("/api/v1/themes/" + slug + "/" + op, args)
        reply = send("/mcp", {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                              "params": {"name": "theme_" + op,
                                         "arguments": dict(args, slug=slug)}})
        if "error" in reply or reply["result"].get("isError") is not False:
            raise ValueError("MCP operation failed. Inspect the site before retrying.")
        return json.loads(reply["result"]["content"][0]["text"])

    result = collect_inventory(fetch, continue_audit) if paging.get(transport) else fetch()
    if op == "audit":
        if not paging.get(transport) and "editability" in result:
            _require(result["editability"].get("version") != 2)
            summarize_editability(result)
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


def _require(valid):
    if not valid:
        raise ValueError("Inconsistent theme evidence. Repeat discovery.")


def _icon_rpc(send, method, **params):
    reply = send(
        "/mcp", {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    )
    _require("error" not in reply and isinstance(reply.get("result"), dict))
    result = reply["result"]
    if method == "tools/list":
        return result["tools"]
    _require(result.get("isError") is False)
    return json.loads(result["content"][0]["text"])


def discover_icons(send, transport):
    if transport == "rest":
        op = (
            send("/api/v1/openapi.json")["paths"]
            .get("/api/v1/themes/{slug}/icons", {})
            .get("get")
        )
        return isinstance(op, dict) and op.get("x-scope") == "site:read"
    _require(transport == "mcp")
    tools = [
        t for t in _icon_rpc(send, "tools/list") if t.get("name") == "list_theme_icons"
    ]
    schema = tools[0].get("inputSchema", {}) if len(tools) == 1 else {}
    types = {
        "slug": "string",
        "name": "string",
        "revision": "string",
        "cursor": "integer",
        "limit": "integer",
    }
    return (
        schema.get("type") == "object"
        and schema.get("required") == ["slug"]
        and all(
            schema.get("properties", {}).get(k, {}).get("type") == v
            for k, v in types.items()
        )
    )


def _valid_slug(slug):
    return (
        isinstance(slug, str)
        and re.fullmatch("[a-z][a-z0-9-]{1,62}[a-z0-9]", slug)
        and slug not in ("core", "legacy", "revisions", "archives")
    )


def _coverage(coverage):
    return dict(
        coverage=coverage,
        scope="folder_preview",
        revision=None,
        counts_by_source=None,
        provider_ids=None,
    )


def _read_icons(send, transport, slug):
    from hashlib import sha256
    from urllib.parse import urlencode

    _require(_valid_slug(slug))

    def fetch(**query):
        if transport == "rest":
            return send(f"/api/v1/themes/{slug}/icons?" + urlencode(query))
        return _icon_rpc(
            send,
            "tools/call",
            name="list_theme_icons",
            arguments=dict(query, slug=slug),
        )

    query = {"limit": 50}
    counts = dict(core=0, theme=0, plugin=0)
    owners = set()
    last = ""
    for index in range(64):
        page = fetch(**query)
        version = page.get("plugin_icons_version")
        if index == 0 and (version is None or type(version) is int and version != 1):
            return _coverage("unsupported")
        _require(type(version) is int and version == 1)
        if index == 0:
            first = page
            revision = page["revision"]
            partial = page["plugin_icons_partial"]
            _require(
                isinstance(revision, str)
                and 0 < len(revision) <= 256
                and re.fullmatch("[a-zA-Z0-9_:.-]+", revision)
                and type(partial) is bool
            )
        _require(
            page["revision"] == revision and page["plugin_icons_partial"] is partial
        )
        items = page["items"]
        _require(isinstance(items, list) and len(items) <= 50)
        for item in items:
            name, src = item["name"], item["source"]
            _require(
                src in counts
                and isinstance(name, str)
                and name > last
                and re.fullmatch("[a-z0-9-]{1,64}", name)
            )
            last = name
            counts[src] += 1
            if src == "plugin":
                owner, local = item["owner_id"], item["local_name"]
                _require(
                    isinstance(owner, str)
                    and re.fullmatch("[a-z0-9][a-z0-9-]{1,62}[a-z0-9]", owner)
                    and owner not in ("core", "legacy")
                    and isinstance(local, str)
                    and re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", local)
                    and len(local) <= 37
                    and name
                    == "p-" + sha256(owner.encode()).hexdigest()[:24] + "-" + local
                )
                owners.add(owner)
            else:
                _require("owner_id" not in item and "local_name" not in item)
        cursor = page["next_cursor"]
        if cursor is None:
            _require(fetch(limit=50, revision=revision) == first)
            return dict(
                coverage="partial" if partial else "complete",
                scope="folder_preview",
                revision=revision,
                counts_by_source=counts,
                provider_ids=sorted(owners),
            )
        _require(type(cursor) is int and items and cursor == sum(counts.values()))
        query.update(revision=revision, cursor=cursor)
    return _coverage("incomplete")


def icon_summary(send, transport, folder_slug):
    if not discover_icons(send, transport):
        return _coverage("unsupported")
    return _read_icons(send, transport, folder_slug)



def collect_inventory(fetch, more=None):
    """One explicit batch at a time. A partial result never counts as a pass."""
    lists = dict(targets=[], blocks=[], references=[])
    seen = set()
    position = size = pages = 0
    cursor = signature = target = block = None
    left = 0
    while True:
        report = fetch({"cursor": cursor} if cursor else {})
        inventory = report["editability"]
        snapshot = inventory["snapshot"]
        _require(type(snapshot) is str and re.fullmatch("[a-f0-9]{64}", snapshot))
        counts = inventory["scanned"]
        _require(set(counts) == set(lists) and all(type(n) is int and n >= 0 for n in counts.values()))
        _require(inventory["version"] == 2 and type(inventory["start"]) is int
                 and inventory["start"] == position and type(inventory["scan_interrupted"]) is bool)
        base = {k: v for k, v in report.items() if k != "editability"}
        current = (base, snapshot, counts, inventory["scan_interrupted"])
        _require(signature is None or current == signature)
        signature = current
        length = len(json.dumps(report, ensure_ascii=False, separators=(",", ":")).encode())
        _require(length <= 512 * 1024)
        size += length
        rows = inventory["rows"]
        _require(type(rows) is list and len(rows) <= 1200)
        batch = dict(targets=0, blocks=0, references=0)
        for item in rows:
            row, kind = item["data"], item["row_type"]
            _require(kind in ("target", "block", "reference"))
            key = row["check"], row["target"]
            if kind == "target":
                _require(left == 0 and type(row["block_count"]) is int and row["block_count"] >= 0)
                left, target, block = row["block_count"], key, None
            elif kind == "block":
                _require(key == target and left > 0)
                left -= 1
                block = row["path"]
            else:
                _require(key == target and block is not None and row["block_path"] == block)
            batch[kind + "s"] += 1
            lists[kind + "s"].append(row)
        _require(batch["targets"] <= 200 and max(batch.values()) <= 500)
        position += len(rows)
        cursor = inventory["next_cursor"]
        _require(all(len(lists[k]) <= counts[k] for k in lists))
        if cursor is None:
            _require(position == sum(counts.values()) and not left)
            break
        _require(rows and type(cursor) is str and 0 < len(cursor) < 256 and cursor not in seen
                 and position < sum(counts.values()))
        seen.add(cursor)
        pages += 1
        if pages >= 8 or size >= 4 * 1024 * 1024:
            if more is None or not more(position):
                break
            size = pages = 0
    interrupted = inventory["scan_interrupted"]
    _require(not interrupted or base["truncated"] is True)
    partial = interrupted or cursor is not None
    if partial:
        base["truncated"] = True
        if base["status"] == "pass":
            base["status"] = "review"
    base["editability"] = dict(lists, version=2, snapshot=snapshot, scanned=counts,
                               truncated=partial, next_cursor=cursor,
                               omitted={k: counts[k] - len(lists[k]) for k in lists})
    summarize_editability(base)
    return base


def summarize_editability(audit):
    """Only aggregate validated, retained observations. Never disclose labels or raw IDs."""
    if "editability" not in audit or (
        isinstance(audit["editability"], dict)
        and type(audit["editability"].get("version")) is int
        and audit["editability"]["version"] != 1
        and not (audit["editability"]["version"] == 2 and "omitted" in audit["editability"])
    ):
        return dict(
            coverage="unsupported",
            named=None,
            protected=None,
            opaque=None,
            references_by_kind=None,
        )
    data = audit["editability"]
    _require(
        isinstance(data, dict)
        and type(data.get("version")) is int
        and data["version"] in (1, 2)
    )
    cut = data["truncated"]
    _require(type(cut) is bool and (not cut or audit.get("truncated") is True))
    for key, limit in (("targets", 200), ("blocks", 500), ("references", 500)):
        total, missing = data["scanned"][key], data["omitted"][key]
        _require(
            type(total) is int
            and type(missing) is int
            and 0 <= missing <= total
            and (not missing or cut)
            and isinstance(data[key], list)
            and total - missing == len(data[key])
            and (data["version"] == 2 or len(data[key]) <= limit)
        )

    def target(row):
        _require(
            row["check"] in ("source", "overrides", "documents")
            and isinstance(row["target"], str)
            and row["target"]
        )
        return row["check"], row["target"]

    remaining = {}
    for row in data["targets"]:
        k = target(row)
        _require(
            k not in remaining
            and type(row["block_count"]) is int
            and row["block_count"] >= 0
            and type(row["opaque"]) is bool
            and row["kind"]
            in ("layout", "block_part", "html", "override", "entry", "invalid")
            and all(
                row[field] is None or isinstance(row[field], str)
                for field in ("canonical_target_key", "region_key")
            )
            and (row["outside_region"] is None or type(row["outside_region"]) is bool)
        )
        remaining[k] = row["block_count"]
    blocks = {}
    named = protected = opaque = 0
    policies = ["none", "structure", "locked"]
    for row in data["blocks"]:
        k = target(row)
        path = row["path"]
        _require(
            isinstance(path, str)
            and re.fullmatch(r"blocks\[\d+\](?:\.children\[\d+\])*", path)
            and (k, path) not in blocks
            and remaining.get(k, 0) > 0
            and all(
                type(row[f]) is bool
                for f in ("named", "opaque", "protected_descendant")
            )
            and (row["block_type"] is None or isinstance(row["block_type"], str))
        )
        parent = path.rpartition(".children")[0]
        inherited = blocks.get((k, parent)) if parent else "none"
        _require(
            inherited in policies
            and inherited == row["inherited_policy"]
            and row["local_policy"] in policies
        )
        policy = max(inherited, row["local_policy"], key=policies.index)
        _require(policy == row["effective_policy"])
        blocks[k, path] = policy
        remaining[k] -= 1
        named += row["named"]
        opaque += row["opaque"]
        protected += policy != "none"
    _require(data["omitted"]["blocks"] or not any(remaining.values()))
    refs = dict.fromkeys(
        ("entry", "term", "media", "menu_key", "pattern", "contact_form"), 0
    )
    for row in data["references"]:
        path = row["block_path"]
        _require(
            (target(row), path) in blocks
            and row["kind"] in refs
            and isinstance(row["path"], str)
            and row["path"].startswith(path + ".props.")
        )
        refs[row["kind"]] += 1
    return dict(
        coverage="partial" if cut else "complete",
        named=named,
        protected=protected,
        opaque=opaque,
        references_by_kind=refs,
    )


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
