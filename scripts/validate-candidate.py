"""Publish only re-fetched data, never run CMS code in this job."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

DEST = "OpenDash-CMS/opendash-skills"
SOURCE = "OpenDash-CMS/opendash-cms"
BRANCH = "automation/cms-catalog"
CAT = "skills/opendash-theme-authoring/references/core-catalog.json"
PIN = "cms-source.json"
ALLOWED = {CAT, PIN}
EXPORTS = {".agents/"+CAT, "cms/contracts/core-catalog.json"}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def api(repo, path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{repo}/{path}"]))


def main_head(repo):
    return api(repo, "git/ref/heads/main")["object"]["sha"]


def refetch(commit):
    tree = api(SOURCE, f"git/trees/{commit}?recursive=1")
    entries = [p for p in tree["tree"] if p["path"] in EXPORTS]
    require(not tree["truncated"] and len(entries) == 1 and entries[0]["mode"] == "100644"
            and entries[0]["type"] == "blob" and entries[0]["size"] <= 16*1024*1024,
            "invalid export tree")
    blob = api(SOURCE, "git/blobs/"+entries[0]["sha"])
    require(blob["encoding"] == "base64", "unexpected encoding")
    return base64.b64decode(blob["content"])


def validate(commit, base, digest, data):
    require(all(re.fullmatch("[0-9a-f]{40}", v) for v in (commit, base)), "invalid commit")
    require(hashlib.sha256(data).hexdigest() == digest, "candidate digest mismatch")
    catalog = json.loads(data)
    require(set(catalog) == {"blocks", "field_sets", "field_types"} and
            all(isinstance(group, dict) and group for group in catalog.values()), "invalid catalog")
    pin = dict(format=1, repository=SOURCE, commit=commit, catalog_sha256=digest)
    return {PIN: (json.dumps(pin, indent=2)+"\n").encode(), CAT: data}


def prepare_branch(base):
    ref = "refs/heads/"+BRANCH
    remote = git("ls-remote", "--heads", "origin", ref)
    if not remote:
        return None
    head = remote.split()[0]
    git("fetch", "origin", ref)
    require(git("rev-parse", "FETCH_HEAD") == head, "branch changed during fetch")
    if subprocess.run(["git", "merge-base", "--is-ancestor", head, base]).returncode == 0:
        return head
    require(git("merge-base", base, head) == base, "bot branch needs manual reconciliation")
    commits = git("rev-list", base+".."+head).splitlines()
    for sha in commits:
        obj = api(DEST, "commits/"+sha)
        require((obj["author"] or {}).get("login") == "github-actions[bot]"
                and len(obj["parents"]) == 1
                and obj["commit"]["message"].startswith("Sync CMS catalog ")
                and set(git("diff", "--name-only", sha+"^", sha).splitlines()) == ALLOWED,
                "preserve manual branch changes")
    git("checkout", "--detach", head)
    return head


def publish():
    env = os.environ
    commit, base, digest = (env[k] for k in ("CMS_SHA", "SKILLS_SHA", "CATALOG_SHA256"))
    require(env["GITHUB_REPOSITORY"] == DEST and env["GITHUB_REF"] == "refs/heads/main"
            and env["GITHUB_EVENT_NAME"] in ("workflow_dispatch", "schedule")
            and git("remote", "get-url", "origin").removesuffix(".git") == "https://github.com/"+DEST
            and git("rev-parse", "HEAD") == base == env["GITHUB_SHA"] and not git("status", "--porcelain"),
            "unexpected publication context")
    require(main_head(SOURCE) == commit and main_head(DEST) == base, "stale comparison")
    files = validate(commit, base, digest, refetch(commit))
    if Path(CAT).read_bytes() == files[CAT]:
        return
    head = prepare_branch(base)
    for name, data in files.items():
        path = Path(name)
        require(path.resolve() == Path.cwd()/name and path.is_file(), "unsafe target")
        path.write_bytes(data)
    git("add", "--", CAT, PIN)
    diff = set(git("diff", "--cached", "--name-only").splitlines())
    require(not diff or diff == ALLOWED, "unexpected candidate paths")
    if diff:
        git("-c", "user.name=github-actions[bot]", "-c",
            "user.email=41898282+github-actions[bot]@users.noreply.github.com",
            "commit", "-m", "Sync CMS catalog "+commit)
    require(main_head(SOURCE) == commit and main_head(DEST) == base, "main changed, retry")
    ref = "refs/heads/"+BRANCH
    remote = git("ls-remote", "--heads", "origin", ref).split()
    require((remote[0] if remote else None) == head, "bot branch changed")
    if diff:
        git("push", "origin", "HEAD:"+ref)
    prs = api(DEST, "pulls?state=open&base=main&head=OpenDash-CMS:"+BRANCH)
    if not prs:
        subprocess.run(["gh", "pr", "create", "--repo", DEST, "--draft", "--base", "main",
                        "--head", BRANCH, "--title", "Sync OpenDash CMS catalog",
                        "--body", "Inspect cms-source.json. Dispatch CI on this branch and review the exact head before merging."],
                       check=True)


if __name__ == "__main__":
    try:
        publish()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as err:
        sys.exit(f"Sync stopped: {err}. See manual reconciliation in README.md.")
