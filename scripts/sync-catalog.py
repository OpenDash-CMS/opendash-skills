"""Read-only parity and transactional refresh from a trusted detached CMS checkout."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
KIT = Path("packages/opendash-theme-kit")
sys.path.insert(0, str(ROOT/KIT))
import check_contract as checks
from distribution import check_path, require, atomic, locked

CAT = Path("skills/opendash-theme-authoring/references/core-catalog.json")
PIN = Path("cms-source.json")
PATHS = (CAT, PIN)
EXPORTS = (Path(".agents")/CAT, Path("cms/contracts/core-catalog.json"))
SOURCE = "OpenDash-CMS/opendash-cms"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(root, *args):
    return subprocess.check_output(["git", "-C", root, *args], text=True).strip()


def clean(root, commit):
    require(re.fullmatch("[a-f0-9]{40}", commit) and git(root, "rev-parse", "HEAD") == commit,
            "checkout does not match the exact commit")
    require(not git(root, "status", "--porcelain"), "dirty checkout")


def check_source(cms, commit):
    clean(cms, commit)
    require(git(cms, "rev-parse", "--abbrev-ref", "HEAD") == "HEAD", "detach the CMS checkout")
    origin = git(cms, "remote", "get-url", "origin").removesuffix(".git")
    require(origin in ("https://github.com/"+SOURCE, "git@github.com:"+SOURCE,
                       "ssh://git@github.com/"+SOURCE), "unexpected CMS origin")
    paths = [p for p in EXPORTS if check_path(cms/p).exists()]
    require(len(paths) == 1 and (cms/paths[0]).is_file(), "expected one regular CMS catalog")
    rel = paths[0].as_posix()
    require(git(cms, "ls-tree", "HEAD", "--", rel).startswith("100644 blob "), "untracked catalog")
    content = subprocess.check_output(["git", "-C", cms, "show", "HEAD:"+rel])
    require(content == (cms/rel).read_bytes(), "checkout must preserve catalog bytes")
    return content


def validate_cms(cms, commit):
    content = check_source(cms, commit)
    subprocess.run(["cargo", "run", "--locked", "--manifest-path", "cms/Cargo.toml", "-p",
                    "opendash-core", "--example", "theme_catalog", "--", "--check"], cwd=cms, check=True)
    subprocess.run([sys.executable, "cms/scripts/generate-icons.py", "--check"], cwd=cms, check=True)
    subprocess.run([sys.executable, ROOT/CAT.parents[1]/"scripts/sync_contract_check.py",
                    "--repo-root", cms], check=True)
    manifests = [json.loads(p.read_bytes()) for p in
                 (cms/"cms/crates/opendash-server/src/builtin_blocks").glob("*/block.json")]
    blocks = checks.strict_json(content.decode())["blocks"]
    require(len(blocks) == len(manifests) and {m["id"]: m for m in manifests} ==
            {k: v["manifest"] for k, v in blocks.items()}, "manifest drift")
    require(check_source(cms, commit) == content, "CMS source changed during validation")
    return content


def read_pair(root):
    return [check_path(root/p).read_bytes() for p in PATHS]


def parse_pair(pair):
    pin = checks.strict_json(pair[1].decode())
    checks.check_pin(pin, pair[0])
    return pin


def candidate(before, data, commit):
    old = parse_pair(before)
    if data == before[0]:
        return before
    pin = dict(old, commit=commit, catalog_sha256=sha(data))
    checks.check_pin(pin, data)
    return [data, (json.dumps(pin, indent=2)+"\n").encode()]


def replace(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temp.write(data)
        temp.flush()
        os.fsync(temp.fileno())
    try:
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def recover(root, state):
    journal = check_path(state/"journal.json")
    if not journal.exists():
        return
    plan = json.loads(journal.read_bytes())
    original = [check_path(state/p.name).read_bytes() for p in PATHS]
    parse_pair(original)
    current = read_pair(root)
    require(plan["before"] == list(map(sha, original)) and len(plan["after"]) == 2
            and all(sha(current[i]) in (plan["before"][i], plan["after"][i]) for i in range(2)),
            "ambiguous sync state, preserve local files and inspect the journal")
    for path, data in zip(PATHS, original):
        replace(root/path, data)
    journal.unlink()


def apply(root, state, before, after):
    require(read_pair(root) == before, "concurrent edits to catalog or pin")
    for p, value in zip(PATHS, before):
        check_path(state/p.name)
        replace(state/p.name, value)
    journal = state/"journal.json"
    atomic(journal, dict(before=list(map(sha, before)), after=list(map(sha, after))))
    try:
        for i, path in enumerate(PATHS):
            require(read_pair(root) == after[:i]+before[i:], "concurrent changes")
            replace(root/path, after[i])
        require(read_pair(root) == after, "unexpected sync output")
        journal.unlink()
    except BaseException:
        recover(root, state)
        raise


@contextmanager
def transaction(write):
    state = check_path(ROOT/".catalog-sync")
    if not write:
        require(not (state/"journal.json").exists(), "retry --update to recover interrupted sync")
        yield None
        return
    state.mkdir(exist_ok=True)
    check_path(state/"lock")
    with locked(state):
        recover(ROOT, state)
        yield state


def stage(root, after, dest):
    # Copy tracked blobs only. Do not import untracked files or private working data.
    for item in git(root, "ls-files", "-z").split("\0"):
        if not item:
            continue
        target = dest/item
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(check_path(root/item), target)
    for path, content in zip(PATHS, after):
        (dest/path).write_bytes(content)
    subprocess.run([sys.executable, dest/KIT/"check_contract.py", "--check"], cwd=dest, check=True)


def sync(args):
    cms = args.cms_root.resolve()
    with transaction(bool(args.update)) as state:
        base = git(ROOT, "rev-parse", "HEAD")
        clean(ROOT, base)
        before = read_pair(ROOT)
        pin = parse_pair(before)
        commit = args.compare or args.update or pin["commit"]
        data = validate_cms(cms, commit)
        after = candidate(before, data, commit)
        changed = before != after
        require(not (args.check and changed), "catalog differs from pinned exporter")
        if changed:
            with tempfile.TemporaryDirectory() as tmp:
                stage(ROOT, after, Path(tmp))
        else:
            checks.examples()
        clean(ROOT, base)
        require(read_pair(ROOT) == before and check_source(cms, commit) == data, "stale candidate")
        if changed and args.update:
            apply(ROOT, state, before, after)
        return dict(commit=commit, catalog_sha256=sha(data), changed=changed, base=base)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--cms-root", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--compare", metavar="SHA")
    mode.add_argument("--update", metavar="SHA")
    args = parser.parse_args()
    require(args.check or args.compare or args.update, "supply full commit")
    result = sync(args)
    print(json.dumps(result))
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            for k, v in result.items():
                print(k, str(v).lower(), sep="=", file=out)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Sync blocked. Review contracts and source pin before retrying: {exc}")
