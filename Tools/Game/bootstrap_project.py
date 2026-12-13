#!/usr/bin/env python3
"""Finish the CLI-created Unity project without losing prepared source or saves."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "Game"
UNITY = shutil.which("unity") or str(Path.home() / ".local/bin/unity")
EDITOR = "6000.6.0f1"


def run(*arguments):
    environment = dict(os.environ)
    environment["TMPDIR"] = environment.get("TMPDIR", "/tmp").rstrip("/") + "/"
    subprocess.run([UNITY, *map(str, arguments)], cwd=ROOT, env=environment, check=True)


def main():
    license_result = subprocess.run([UNITY, "license", "status", "--format", "json"],
                                    capture_output=True, text=True)
    try:
        active = json.loads(license_result.stdout).get("data", {}).get("active", False)
    except (ValueError, AttributeError):
        active = False
    if not active:
        sys.exit("Unity license is inactive. Complete unity auth login, then unity license activate --personal --accept-eula. No project files changed.")
    version = PROJECT / "ProjectSettings/ProjectVersion.txt"
    if not version.exists():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        backup = ROOT / ".tooling" / ("prepared-game-" + stamp)
        backup.parent.mkdir(exist_ok=True)
        if PROJECT.exists():
            PROJECT.rename(backup)
        try:
            run("projects", "create", "Game", "--output-dir", ROOT, "--editor-version", EDITOR,
                "--template", "3d", "--bare", "--no-cloud", "--non-interactive")
        finally:
            # Even a failed creation keeps the authored source at its normal tracked path.
            if (backup / "Assets").exists():
                shutil.copytree(backup / "Assets", PROJECT / "Assets", dirs_exist_ok=True)
        if not version.exists():
            sys.exit("Unity creation did not finish. Prepared Assets were restored; inspect the CLI's Editor log.")
    actual = version.read_text().splitlines()[0].split(":", 1)[1].strip()
    if actual != EDITOR:
        sys.exit(f"Expected Unity {EDITOR}, found {actual}; refusing an implicit project upgrade.")
    run("pipeline", "install", "--project-path", PROJECT)
    run("run", PROJECT, "--timeout", "600", "--log-file", ROOT / "Builds/configure.log", "--no-tail",
        "--", "-executeMethod", "Civ3D.Editor.ProjectBuilder.Configure")


if __name__ == "__main__":
    (ROOT / "Builds").mkdir(exist_ok=True)
    main()
