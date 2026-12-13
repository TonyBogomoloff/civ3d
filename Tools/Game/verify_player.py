#!/usr/bin/env python3
"""Run acceptance in real, separate Linux Player processes, including rendered frames."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]


def runtime_digest(player):
    """Bind receipts to all shipped executable/data files, excluding reports and user saves."""
    directory = player.parent
    data = directory / (player.stem + "_Data")
    if not data.is_dir():
        raise ValueError(f"Missing Player data: {data}")
    files = {player, *directory.glob("*.so"), *directory.glob("UnityCrashHandler*")}
    for folder in (data, directory / "MonoBleedingEdge"):
        if folder.exists():
            files.update(p for p in folder.rglob("*") if p.is_file())
    digest = hashlib.sha256()
    for path in sorted(files):
        digest.update(str(path.relative_to(directory)).encode() + b"\0")
        with path.open("rb") as stream:
            while block := stream.read(1024 * 1024):
                digest.update(block)
        digest.update(b"\0")
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--player", type=Path, required=True)
    parser.add_argument("--phase", choices=["smoke", "probe", "campaign", "reload", "growth"], default="campaign")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    player = args.player.resolve(strict=True)
    fingerprint = runtime_digest(player)
    output = (args.output or ROOT / "Builds/Verification" / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")).resolve()
    output.mkdir(parents=True, exist_ok=True)
    if args.phase in ("reload", "growth") and not (output / "expected-saved-state.json").exists():
        parser.error("Reload/growth require --output pointing to a completed campaign's verification directory")
    saves = output / "saves"
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        sys.exit("A graphics session is required: verification captures actual rendered Player frames.")
    for phase in ([args.phase] if args.phase != "campaign" else ["campaign", "reload", "growth"]):
        command = [str(player), "-force-glcore", "-screen-fullscreen", "0", "-screen-width", "1920", "-screen-height", "1080",
                   "-logFile", str(output / f"{phase}-player.log"), "--save-directory", str(saves),
                   "--verify-poc", phase, "--verification-output", str(output)]
        result = subprocess.run(command, cwd=player.parent, timeout=360)
        receipt_path = output / f"{phase}-receipt.json"
        if result.returncode or not receipt_path.exists():
            sys.exit(f"Player {phase} failed (exit {result.returncode}); see {output}")
        receipt = json.loads(receipt_path.read_text())
        if not receipt.get("passed"):
            sys.exit(f"Player {phase}: {receipt.get('error')}")
        if runtime_digest(player) != fingerprint:
            sys.exit("Player files changed during verification; build and verify again")
        receipt["runtimeSha256"] = fingerprint
        receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
        print(f"PASS {phase}: {len(receipt['checks'])} checks, {receipt['turn']} turns, {receipt['cities']} cities; {receipt_path}", flush=True)
        for metric in receipt["performance"]:
            print(f"{metric['view']}: {metric['fps']:.1f} fps, p95 {metric['p95Ms']:.2f} ms", flush=True)
    print(output, flush=True)


if __name__ == "__main__":
    main()
