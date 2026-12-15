#!/usr/bin/env python3
"""Install Kanca add-ons and desktop entries.

Examples:
    python3 install.py --blender-addon
    python3 install.py --godot-project /path/to/project
    python3 install.py --desktop
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
BLENDER_ADDON = ROOT / "blender_addon" / "kanca"
GODOT_ADDON = ROOT / "godot_addon" / "addons" / "kanca"


def version() -> str:
    for line in (ROOT / "VERSION").read_text(encoding="utf-8").splitlines():
        if line.startswith("package_version="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("VERSION is missing or has no package_version= line")


def blender_scripts_dir(blender: str) -> Path:
    expression = "import bpy; print('KANCA_SCRIPTS=' + bpy.utils.user_resource('SCRIPTS'))"
    try:
        completed = subprocess.run(
            [blender, "--background", "--factory-startup", "--python-expr", expression],
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except FileNotFoundError as error:
        raise SystemExit(f"Blender executable not found: {blender}") from error
    except subprocess.TimeoutExpired as error:
        raise SystemExit("Blender did not answer while locating its user scripts folder") from error

    output = completed.stdout + "\n" + completed.stderr
    for line in output.splitlines():
        if line.startswith("KANCA_SCRIPTS="):
            return Path(line.split("=", 1)[1].strip()).expanduser().resolve()
    detail = output.strip().splitlines()[-1] if output.strip() else "no output"
    raise SystemExit(f"Could not locate Blender user scripts folder: {detail}")


def install_blender_addon(blender: str, dry_run: bool) -> None:
    if not BLENDER_ADDON.is_dir():
        raise SystemExit(f"Blender add-on source is missing: {BLENDER_ADDON}")
    scripts_dir = blender_scripts_dir(blender)
    target = scripts_dir / "addons" / "kanca"
    print(f"Blender scripts: {scripts_dir}")
    print(f"Add-on target:   {target}")
    if dry_run:
        print("dry-run: Blender add-on was not copied")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(BLENDER_ADDON, target, dirs_exist_ok=True)
    print("Kanca Blender add-on copied. Enable 'Kanca Live Sync' in Blender Preferences > Add-ons.")


def install_godot_addon(project_value: str, dry_run: bool) -> None:
    if not GODOT_ADDON.is_dir():
        raise SystemExit(f"Godot add-on source is missing: {GODOT_ADDON}")
    project = Path(project_value).expanduser().resolve()
    if not (project / "project.godot").is_file():
        raise SystemExit(f"Not a Godot project (project.godot missing): {project}")
    target = project / "addons" / "kanca"
    print(f"Godot project: {project}")
    print(f"Add-on target: {target}")
    if target.exists() and target.resolve() == GODOT_ADDON.resolve():
        print("Add-on is already linked to this project.")
        return
    if dry_run:
        print("dry-run: Godot add-on was not copied")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(GODOT_ADDON, target, dirs_exist_ok=True)
    print("Kanca Godot add-on copied. Enable 'Kanca Live Sync' in Project > Project Settings > Plugins.")


def install_desktop(dry_run: bool) -> None:
    script = ROOT / "app" / "install_desktop.sh"
    if not script.is_file():
        raise SystemExit(f"Desktop installer is missing: {script}")
    if sys.platform != "linux":
        raise SystemExit("The desktop installer is available on Linux only")
    if dry_run:
        print(f"dry-run: would run {script}")
        return
    completed = subprocess.run(["bash", str(script)], check=False)
    if completed.returncode != 0:
        raise SystemExit(completed.returncode)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=f"Install Kanca-Tool {version()}")
    parser.add_argument("--blender-addon", action="store_true", help="copy the Blender add-on into Blender's user folder")
    parser.add_argument("--blender", default=os.environ.get("BLENDER", "blender"), help="Blender executable (default: blender)")
    parser.add_argument("--godot-project", metavar="DIR", help="copy the Godot add-on into a Godot project")
    parser.add_argument("--desktop", action="store_true", help="install Linux application-menu entries for Kanca Studio")
    parser.add_argument("--dry-run", action="store_true", help="show actions without writing files")
    args = parser.parse_args(argv)

    if not (args.blender_addon or args.godot_project or args.desktop):
        parser.print_help()
        return 2
    if args.blender_addon:
        install_blender_addon(args.blender, args.dry_run)
    if args.godot_project:
        install_godot_addon(args.godot_project, args.dry_run)
    if args.desktop:
        install_desktop(args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
