#!/usr/bin/env python3
"""Build deterministic Kanca-Tool release archives.

    python3 build_package.py --out dist

Outputs:
  kanca-tool-<version>.zip
  kanca-blender-addon-<version>.zip
  kanca-godot-addon-<version>.zip
  SHA256SUMS
"""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import sys
import zipfile

ARCHIVE_NAME = "kanca-tool"
FIXED_DATE = (2026, 1, 1, 0, 0, 0)

INCLUDE_DIRS = (
    "app",
    "bench",
    "blender_addon",
    "demo",
    "docs",
    "examples",
    "godot_addon",
    "protocol",
    "tests",
)
INCLUDE_FILES = (
    "README.md",
    "LICENSE",
    "LICENSES.md",
    "VERSION",
    "CHANGELOG.md",
    "SECURITY.md",
    "install.py",
    "verify.py",
    "build_package.py",
    ".gitignore",
)
EXECUTABLES = {
    "app/install_desktop.sh",
    "tests/smoke.sh",
    "examples/minimal-cutscene/build.sh",
    "install.py",
    "verify.py",
    "build_package.py",
}
EXCLUDED_PARTS = {
    ".git",
    ".github",
    "dist",
    "__pycache__",
    ".venv",
    "venv",
    ".godot",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".idea",
    ".vscode",
}
EXCLUDED_PREFIXES = (
    "demo/godot_project/bake",
    "tests/godot_project/baked",
    "examples/minimal-cutscene/out",
    "thesis/build",
)
EXCLUDED_SUFFIXES = (".pyc", ".blend", ".blend1", ".blend2", ".bak")


def version_of(source: Path) -> str:
    try:
        for line in (source / "VERSION").read_text(encoding="utf-8").splitlines():
            if line.startswith("package_version="):
                return line.split("=", 1)[1].strip()
    except OSError:
        pass
    raise SystemExit("VERSION is missing or has no package_version= line")


def excluded(relative: Path) -> bool:
    text = relative.as_posix()
    if any(part in EXCLUDED_PARTS for part in relative.parts):
        return True
    if any(text == prefix or text.startswith(prefix + "/") for prefix in EXCLUDED_PREFIXES):
        return True
    if relative.name.endswith(EXCLUDED_SUFFIXES) or ".bak" in relative.name:
        return True
    return False


def walk_files(base: Path, relative_base: Path | None = None) -> list[tuple[Path, Path]]:
    files: list[tuple[Path, Path]] = []
    if not base.exists():
        return files
    for directory, dirnames, filenames in os.walk(base, followlinks=True):
        dirnames[:] = sorted(name for name in dirnames if name not in EXCLUDED_PARTS)
        directory_path = Path(directory)
        for filename in sorted(filenames):
            path = directory_path / filename
            relative = path.relative_to(base) if relative_base is None else relative_base / path.relative_to(base)
            if excluded(relative) or not path.is_file():
                continue
            files.append((relative, path))
    return files


def full_package_files(source: Path) -> list[tuple[Path, Path]]:
    files: list[tuple[Path, Path]] = []
    for filename in INCLUDE_FILES:
        path = source / filename
        if not path.is_file():
            raise SystemExit(f"required package file is missing: {filename}")
        files.append((Path(filename), path))
    for directory in INCLUDE_DIRS:
        files.extend(walk_files(source / directory, Path(directory)))
    files.sort(key=lambda item: item[0].as_posix())
    return files


def write_zip(archive: Path, root_name: str, files: list[tuple[Path, Path]], marks: set[str]) -> None:
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for relative, path in files:
            info = zipfile.ZipInfo(f"{root_name}/{relative.as_posix()}", date_time=FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            mode = 0o755 if relative.as_posix() in marks else 0o644
            info.external_attr = (mode & 0xFFFF) << 16
            info.create_system = 3
            zf.writestr(info, path.read_bytes())


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Build deterministic Kanca-Tool release archives")
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--out", type=Path, default=Path("dist"))
    args = parser.parse_args(argv)

    source = args.source.expanduser().resolve()
    out = args.out.expanduser().resolve()
    for required in (
        "VERSION",
        "README.md",
        "install.py",
        "verify.py",
        "blender_addon/kanca/__init__.py",
        "godot_addon/addons/kanca/plugin.cfg",
        "app/kanca_studio.py",
        "demo/blender/build_demo_scene.py",
    ):
        if not (source / required).is_file():
            print(f"! source is missing required file: {required}", file=sys.stderr)
            return 2

    version = version_of(source)
    out.mkdir(parents=True, exist_ok=True)

    full_archive = out / f"{ARCHIVE_NAME}-{version}.zip"
    blender_archive = out / f"kanca-blender-addon-{version}.zip"
    godot_archive = out / f"kanca-godot-addon-{version}.zip"

    full_files = full_package_files(source)
    write_zip(
        full_archive,
        f"{ARCHIVE_NAME}-{version}",
        full_files,
        marks=EXECUTABLES,
    )

    blender_files = walk_files(source / "blender_addon" / "kanca")
    write_zip(blender_archive, "kanca", blender_files, marks=set())

    godot_files = walk_files(source / "godot_addon" / "addons" / "kanca")
    write_zip(godot_archive, "addons/kanca", godot_files, marks=set())

    archives = [full_archive, blender_archive, godot_archive]
    checksum_lines = [f"{sha256(path)}  {path.name}" for path in archives]
    (out / "SHA256SUMS").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")

    print(f"built {full_archive}")
    print(f"  {len(full_files)} files, {full_archive.stat().st_size / (1024 * 1024):.1f} MiB")
    print(f"built {blender_archive}")
    print(f"built {godot_archive}")
    print(f"checksums: {out / 'SHA256SUMS'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
