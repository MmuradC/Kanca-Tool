"""Release metadata and deterministic packaging tests."""

from __future__ import annotations

import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import build_package  # noqa: E402


class ReleaseTests(unittest.TestCase):
    def test_versions_match_addons(self):
        version = build_package.version_of(ROOT)
        self.assertEqual(version, "0.1.1")

        blender_init = (ROOT / "blender_addon" / "kanca" / "__init__.py").read_text(encoding="utf-8")
        blender_match = re.search(r'"version"\s*:\s*\((\d+),\s*(\d+),\s*(\d+)\)', blender_init)
        self.assertIsNotNone(blender_match)
        blender_version = ".".join(blender_match.groups())
        self.assertEqual(blender_version, version)

        godot_config = (ROOT / "godot_addon" / "addons" / "kanca" / "plugin.cfg").read_text(encoding="utf-8")
        godot_match = re.search(r'version="([0-9.]+)"', godot_config)
        self.assertIsNotNone(godot_match)
        self.assertEqual(godot_match.group(1), version)

    def _build(self, out: Path) -> None:
        completed = subprocess.run(
            [sys.executable, str(ROOT / "build_package.py"), "--source", str(ROOT), "--out", str(out)],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)

    def test_archives_are_deterministic_and_complete(self):
        version = build_package.version_of(ROOT)
        with tempfile.TemporaryDirectory() as first_tmp, tempfile.TemporaryDirectory() as second_tmp:
            first = Path(first_tmp)
            second = Path(second_tmp)
            self._build(first)
            self._build(second)

            archive_names = [
                f"kanca-tool-{version}.zip",
                f"kanca-blender-addon-{version}.zip",
                f"kanca-godot-addon-{version}.zip",
            ]
            for name in archive_names:
                first_hash = hashlib.sha256((first / name).read_bytes()).hexdigest()
                second_hash = hashlib.sha256((second / name).read_bytes()).hexdigest()
                self.assertEqual(first_hash, second_hash, name)

            checksums = (first / "SHA256SUMS").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(checksums), 3)
            for line, name in zip(checksums, archive_names):
                expected = hashlib.sha256((first / name).read_bytes()).hexdigest()
                self.assertEqual(line, f"{expected}  {name}")

            full = first / archive_names[0]
            with zipfile.ZipFile(full) as archive:
                names = set(archive.namelist())
            root = f"kanca-tool-{version}"
            for required in (
                "README.md",
                "VERSION",
                "CHANGELOG.md",
                "SECURITY.md",
                "install.py",
                "verify.py",
                "build_package.py",
                "docs/install.md",
                "docs/images/blender-scene.png",
                "examples/minimal-cutscene/build.sh",
                "demo/godot_project/addons/kanca/plugin.cfg",
                "blender_addon/kanca/__init__.py",
            ):
                self.assertIn(f"{root}/{required}", names)
            self.assertFalse(any("/archive/" in name or "/thesis/" in name for name in names))
            self.assertFalse(any("__pycache__" in name or name.endswith(".pyc") for name in names))
            self.assertFalse(any(name.endswith(".blend") for name in names))

            with zipfile.ZipFile(first / archive_names[1]) as blender_zip:
                self.assertIn("kanca/__init__.py", blender_zip.namelist())
                self.assertIn("kanca/preferences.py", blender_zip.namelist())
            with zipfile.ZipFile(first / archive_names[2]) as godot_zip:
                self.assertIn("addons/kanca/plugin.cfg", godot_zip.namelist())
                self.assertIn("addons/kanca/runtime/kanca_runtime.gd", godot_zip.namelist())

    def test_cli_scripts_have_help(self):
        for script in ("install.py", "verify.py", "build_package.py"):
            completed = subprocess.run(
                [sys.executable, str(ROOT / script), "--help"],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertIn("usage:", completed.stdout.lower())


if __name__ == "__main__":
    unittest.main()
