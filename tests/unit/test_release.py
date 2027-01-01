import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".github"))
from package_skill import SKILL, build, release_version  # noqa: E402


class ReleaseVersionTests(unittest.TestCase):
    def package(self, version):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / "package.json"
        path.write_text(json.dumps({"version": version}), encoding="utf-8")
        return path

    def test_accepts_stable_semver(self):
        self.assertEqual("1.0.0", release_version(self.package("1.0.0"), "tag", "v1.0.0"))

    def test_rejects_noncanonical_versions(self):
        for version in ("01.0.0", "1.00.0", "1.0.00", "1.0", "1.0.0-rc.1", "1.0.0+build"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                release_version(self.package(version))

    def test_rejects_mismatched_tag(self):
        with self.assertRaises(ValueError):
            release_version(self.package("1.0.0"), "tag", "v1.0.1")

    def test_install(self):
        body = (SKILL / "SKILL.md").read_bytes()
        self.assertLessEqual(len(body), 6144)
        self.assertLessEqual(len(body.splitlines()), 150)
        self.assertTrue(body.startswith(b"---\nname: forkwing\ndescription:"))

    def test_project_with_a_copied_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "init", "-q", tmp], check=True)
            skill = shutil.copytree(SKILL, Path(tmp) / ".agents/skills/forkwing")
            cli = Path(tmp) / "cli.py"
            cli.write_text("print('Helo')")

            def output():
                return subprocess.check_output([sys.executable, cli], text=True).strip()

            self.assertEqual(output(), "Helo")
            cli.write_text(cli.read_text().replace("Helo", "Hello"))
            self.assertEqual(output(), "Hello")
            shutil.rmtree(skill)
            self.assertFalse(skill.exists())
            self.assertEqual(output(), "Hello")

    def test_archive_uses_package_version(self):
        target = build()
        self.assertEqual(f"forkwing-v{release_version()}.zip", target.name)
        with ZipFile(target) as archive:
            self.assertTrue(archive.namelist())
        checksum = target.with_suffix(".zip.sha256").read_text(encoding="ascii")
        self.assertTrue(checksum.endswith(f"  {target.name}\n"))


if __name__ == "__main__":
    unittest.main()
