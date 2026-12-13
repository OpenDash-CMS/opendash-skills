import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT/"scripts"/(name+".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sync = load("sync-catalog")
writer = load("validate-candidate")
SHA = "a"*40


class BuilderQueries(unittest.TestCase):
    def test_term_directory_and_list_sources(self):
        blocks = json.loads((ROOT/sync.CAT).read_text(encoding="utf-8"))["blocks"]

        def fields(block):
            return {item["key"]: item for item in blocks[block]["schema"]["fields"]}

        terms = fields("core/term-list")
        self.assertTrue({"taxonomy_key", "show_count", "parent_only", "hide_empty", "empty_state"} <= terms.keys())
        self.assertEqual(terms["include_ids"]["max_items"], 24)
        self.assertEqual(terms["include_ids"]["type"], "term_ref")
        self.assertEqual(terms["limit"]["max"], 48)
        source = fields("core/list")["term_source"]
        self.assertEqual(source["default"], "explicit")
        self.assertEqual({item["value"] for item in source["options"]},
                         {"explicit", "current_term", "entry_terms"})
        self.assertNotIn("term_source", fields("core/product-categories"))


class Sync(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.state = self.root/"state"
        self.state.mkdir()
        self.before = sync.read_pair(ROOT)
        self.after = sync.candidate(self.before, self.before[0]+b"\n", SHA)
        for p, data in zip(sync.PATHS, self.before):
            (self.root/p).parent.mkdir(exist_ok=True, parents=True)
            (self.root/p).write_bytes(data)

    def test_decisions(self):
        self.assertEqual(sync.candidate(self.before, self.before[0], SHA), self.before)
        self.assertEqual(sync.parse_pair(self.after)["commit"], SHA)
        with self.assertRaises(ValueError):
            sync.parse_pair([self.after[0], self.before[1]])
        files = writer.validate(SHA, "b"*40, sync.sha(self.after[0]), self.after[0])
        self.assertEqual(files, {k.as_posix(): v for k, v in zip(sync.PATHS, self.after)})
        with self.assertRaises(ValueError):
            writer.validate(SHA, "b"*40, sync.sha(self.before[0]), self.after[0])

    def test_refuse_checkout_and_drift(self):
        with patch.object(sync, "git", return_value="b"*40), self.assertRaises(ValueError):
            sync.check_source(self.root, SHA)
        with patch.object(sync, "git", return_value=SHA), self.assertRaises(ValueError):
            sync.check_source(self.root, SHA)
        # Same catalog bytes must still exercise the Markdown contract checker.
        with patch.object(sync, "check_source", return_value=self.before[0]), \
                patch.object(sync.subprocess, "run", side_effect=[None, None, ValueError("stale guide")]) as run:
            with self.assertRaisesRegex(ValueError, "stale guide"):
                sync.validate_cms(self.root, SHA)
            self.assertTrue(str(run.call_args.args[0][1]).endswith("sync_contract_check.py"))

    def test_commit_and_concurrent_edits(self):
        sync.apply(self.root, self.state, self.before, self.after)
        self.assertEqual(sync.read_pair(self.root), self.after)
        with self.assertRaises(ValueError):
            sync.apply(self.root, self.state, self.before, self.after)
        self.assertEqual(sync.read_pair(self.root), self.after)

    def test_recover(self):
        original = sync.replace
        def interrupt(path, data):
            if path == self.root/sync.PIN and data == self.after[1]:
                raise InterruptedError
            original(path, data)
        with patch.object(sync, "replace", interrupt), self.assertRaises(InterruptedError):
            sync.apply(self.root, self.state, self.before, self.after)
        self.assertEqual(sync.read_pair(self.root), self.before)
        with patch.object(sync, "replace", interrupt), patch.object(sync, "recover"), \
                self.assertRaises(InterruptedError):
            sync.apply(self.root, self.state, self.before, self.after)
        self.assertEqual(sync.read_pair(self.root)[0], self.after[0])
        sync.recover(self.root, self.state)
        self.assertEqual(sync.read_pair(self.root), self.before)

    def test_reject_unsafe_publish(self):
        data = self.after[0]
        for value in ("../", "main", "A"*40):
            with self.assertRaises(ValueError):
                writer.validate(value, SHA, sync.sha(data), data)
        for path in ("../out", "malicious", str(sync.CAT)):
            entry = dict(path=path, type="blob", mode="100644", size=9)
            with patch.object(writer, "api", return_value=dict(tree=[entry], truncated=False)), \
                    self.assertRaises(ValueError):
                writer.refetch(SHA)

    def test_manual_head(self):
        with patch.object(writer, "git", side_effect=["old ref", "", "old", SHA, "old"]), \
                patch.object(writer.subprocess, "run") as run, \
                patch.object(writer, "api", return_value={"author": {"login": "human"}}):
            run.return_value.returncode = 1
            with self.assertRaisesRegex(ValueError, "manual"):
                writer.prepare_branch(SHA)


if __name__ == "__main__":
    unittest.main()
