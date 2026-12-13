#!/usr/bin/env python3
"""Package a verified Linux Player; never publishes or touches user saves."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
from verify_player import runtime_digest

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipts", type=Path, required=True)
    args = parser.parse_args()
    build = ROOT / "Builds/Linux"
    if not (build / "Civ3D.x86_64").exists():
        parser.error("Linux Player is missing")
    fingerprint = runtime_digest(build / "Civ3D.x86_64")
    for phase in ("campaign", "reload", "growth"):
        receipt = json.loads((args.receipts / (phase + "-receipt.json")).read_text())
        if not receipt.get("passed"):
            parser.error(f"{phase} is not verified")
        if receipt.get("runtimeSha256") != fingerprint:
            parser.error(f"{phase} receipt belongs to a different or unidentified Player")
    dirty = subprocess.check_output(["git", "status", "--porcelain", "--", "Game", "Tools/Game"], cwd=ROOT, text=True)
    if dirty.strip():
        parser.error("Commit the tested Game and Tools/Game source before packaging")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    name = "Civ3D-0.1.0-Linux-x86_64"
    archive = ROOT / "Builds" / (name + ".tar.gz")
    with tempfile.TemporaryDirectory(prefix="civ3d-package-") as temporary:
        destination = Path(temporary) / name
        shutil.copytree(build, destination)
        shutil.copy2(ROOT / "docs/linux-player-readme.txt", destination / "README.txt")
        shutil.copytree(ROOT / "Game/Assets/ThirdParty/Licenses", destination / "Licenses",
                        ignore=shutil.ignore_patterns("*.meta"))
        (destination / "VERSION.json").write_text(json.dumps({"version":"0.1.0","commit":commit,"editor":"6000.6.0f1",
                                                             "runtimeSha256":fingerprint}, indent=2)+"\n")
        screenshots = destination / "Screenshots"
        screenshots.mkdir()
        for phase in ("campaign", "reload", "growth"):
            receipt = json.loads((args.receipts / (phase + "-receipt.json")).read_text())
            for source in receipt["screenshots"]:
                shutil.copy2(source, screenshots / Path(source).name)
            receipt["screenshots"] = ["Screenshots/" + Path(source).name for source in receipt["screenshots"]]
            (destination / (phase + "-receipt.json")).write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+"\n")
        with tarfile.open(archive, "w:gz") as output:
            output.add(destination, arcname=name)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix(archive.suffix + ".sha256").write_text(f"{digest}  {archive.name}\n")
    print(archive)
    print("Run verify_player.py once more against a fresh extraction before publishing this archive.")


if __name__ == "__main__":
    main()
