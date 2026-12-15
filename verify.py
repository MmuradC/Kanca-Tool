#!/usr/bin/env python3
"""Check Kanca-Tool's files and optional Blender/Godot toolchain."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
MIN_PYTHON = (3, 11, 0)
MIN_BLENDER = (4, 2, 0)
MIN_GODOT = (4, 7, 0)
REQUIRED_PATHS = (
    "README.md",
    "LICENSE",
    "LICENSES.md",
    "VERSION",
    "CHANGELOG.md",
    "SECURITY.md",
    "install.py",
    "app/kanca_studio.py",
    "blender_addon/kanca/__init__.py",
    "godot_addon/addons/kanca/plugin.cfg",
    "demo/blender/build_demo_scene.py",
    "demo/godot_project/project.godot",
    "protocol/schema.json",
    "protocol/golden/vectors.json",
    "tests/smoke.sh",
)


def version_tuple(value: str) -> tuple[int, ...]:
    return tuple(int(part) for part in value.split(".")[:3])


def read_version() -> str:
    for line in (ROOT / "VERSION").read_text(encoding="utf-8").splitlines():
        if line.startswith("package_version="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("VERSION is missing or has no package_version= line")


def tool_output(command: list[str]) -> str | None:
    try:
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    return completed.stdout + "\n" + completed.stderr


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Verify a Kanca-Tool checkout or release package")
    parser.add_argument("--blender", default=os.environ.get("BLENDER", "blender"))
    parser.add_argument("--godot", default=os.environ.get("GODOT", "godot"))
    parser.add_argument("--require-tools", action="store_true", help="fail when Blender or Godot is missing")
    args = parser.parse_args(argv)

    errors: list[str] = []
    warnings: list[str] = []

    print(f"Kanca-Tool {read_version()}")
    print(f"Location: {ROOT}")

    if sys.version_info < MIN_PYTHON:
        errors.append(f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ required; found {sys.version.split()[0]}")
    else:
        print(f"[ok] Python {sys.version.split()[0]}")

    for relative in REQUIRED_PATHS:
        if not (ROOT / relative).is_file():
            errors.append(f"missing required file: {relative}")
    if not any(error.startswith("missing required") for error in errors):
        print(f"[ok] {len(REQUIRED_PATHS)} required files are present")

    try:
        import PySide6  # type: ignore

        print(f"[ok] PySide6 {getattr(PySide6, '__version__', 'installed')} (Kanca Studio)")
    except Exception:
        warnings.append("PySide6 is not installed; Kanca Studio needs it")

    blender_text = tool_output([args.blender, "--version"])
    if blender_text is None:
        message = f"Blender not found: {args.blender}"
        if args.require_tools:
            errors.append(message)
        else:
            warnings.append(message)
    else:
        match = re.search(r"Blender\s+(\d+\.\d+\.\d+)", blender_text)
        if not match:
            warnings.append("Blender version could not be parsed")
        elif version_tuple(match.group(1)) < MIN_BLENDER:
            errors.append(f"Blender {MIN_BLENDER[0]}.{MIN_BLENDER[1]}+ required; found {match.group(1)}")
        else:
            print(f"[ok] Blender {match.group(1)}")

    godot_text = tool_output([args.godot, "--version"])
    if godot_text is None:
        message = f"Godot not found: {args.godot}"
        if args.require_tools:
            errors.append(message)
        else:
            warnings.append(message)
    else:
        match = re.search(r"(\d+\.\d+\.\d+)", godot_text)
        if not match:
            warnings.append("Godot version could not be parsed")
        elif version_tuple(match.group(1)) < MIN_GODOT:
            errors.append(f"Godot {MIN_GODOT[0]}.{MIN_GODOT[1]}+ required; found {match.group(1)}")
        else:
            print(f"[ok] Godot {match.group(1)}")

    for warning in warnings:
        print(f"[warn] {warning}")
    for error in errors:
        print(f"[fail] {error}", file=sys.stderr)

    if errors:
        print(f"verification failed: {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1
    print(f"verification passed with {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
