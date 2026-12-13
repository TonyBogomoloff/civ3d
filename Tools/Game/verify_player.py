#!/usr/bin/env python3
"""Run acceptance in real, separate Linux Player processes, including rendered frames."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--player", type=Path, required=True)
    parser.add_argument("--phase", choices=["probe", "campaign"], default="campaign")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    player = args.player.resolve(strict=True)
    output = (args.output or ROOT / "Builds/Verification" / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")).resolve()
    output.mkdir(parents=True, exist_ok=True)
    saves = output / "saves"
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        sys.exit("A graphics session is required: verification captures actual rendered Player frames.")
    for phase in (["probe"] if args.phase == "probe" else ["campaign", "reload"]):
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
        print(f"PASS {phase}: {len(receipt['checks'])} checks, {receipt['turn']} turns, {receipt['cities']} cities; {receipt_path}", flush=True)
        for metric in receipt["performance"]:
            print(f"{metric['view']}: {metric['fps']:.1f} fps, p95 {metric['p95Ms']:.2f} ms", flush=True)
    print(output, flush=True)


if __name__ == "__main__":
    main()
