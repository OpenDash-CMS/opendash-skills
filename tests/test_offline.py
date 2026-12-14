import hashlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"packages/opendash-theme-kit"))
import check_contract as check


class Offline(unittest.TestCase):
    def test_pin(self):
        pin = dict(format=1, repository="OpenDash-CMS/opendash-cms", commit="a"*40,
                   catalog_sha256=hashlib.sha256(b"ok").hexdigest())
        check.check_pin(pin, b"ok")
        with self.assertRaises(ValueError):
            check.check_pin(pin, b"changed")
        for change in (dict(format=True), dict(repository="other"), dict(commit="main"), dict(extra=1)):
            with self.assertRaises(ValueError):
                check.check_pin(pin | change, b"ok")

    def test_core_first_workflow(self):
        skills = Path(__file__).resolve().parents[1] / "skills"
        for name in ("theme", "theme-design", "theme-authoring", "theme-qa", "theme-release", "stitch-to-theme"):
            skill = skills / ("opendash-" + name)
            body = (skill / "SKILL.md").read_text()
            link = next(line for line in body.splitlines() if "core-first.md" in line)
            self.assertTrue((skill / link.split("core-first.md")[0].split("(")[-1] / "core-first.md").is_file())
        remote = (skills / "opendash-theme-authoring/references/commerce-remote.md").read_text()
        self.assertIn("read-only", remote)
        for retired in ("Commerce layouts", "Store styles", "Export the JSON sources"):
            self.assertNotIn(retired, remote)
