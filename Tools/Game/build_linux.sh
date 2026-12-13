#!/usr/bin/env bash
set -euo pipefail
repo_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
unity_cli="${UNITY_CLI:-$HOME/.local/bin/unity}"
export TMPDIR="${TMPDIR:-/tmp}/"
mkdir -p "$repo_dir/Builds" "$repo_dir/docs/evidence/game"
python3 "$repo_dir/Tools/Game/bootstrap_project.py"
"$unity_cli" test "$repo_dir/Game" --mode EditMode --filter Civ3D.Tests.RulesAndSaveTests --output "$repo_dir/docs/evidence/game/editmode.xml" --timeout 600 -- -nographics -logFile "$repo_dir/Builds/editmode.log"
"$unity_cli" run "$repo_dir/Game" --timeout 900 --log-file "$repo_dir/Builds/build-empty.log" --no-tail -- -executeMethod Civ3D.Editor.ProjectBuilder.BuildEmpty
python3 "$repo_dir/Tools/Game/verify_player.py" --player "$repo_dir/Builds/Linux-m0/Civ3D.x86_64" --phase smoke
"$unity_cli" run "$repo_dir/Game" --timeout 900 --log-file "$repo_dir/Builds/build-probe.log" --no-tail -- -executeMethod Civ3D.Editor.ProjectBuilder.BuildProbe
python3 "$repo_dir/Tools/Game/verify_player.py" --player "$repo_dir/Builds/Linux-m1/Civ3D.x86_64" --phase probe
"$unity_cli" run "$repo_dir/Game" --timeout 900 --log-file "$repo_dir/Builds/build-linux.log" --no-tail -- -executeMethod Civ3D.Editor.ProjectBuilder.BuildLinux
python3 "$repo_dir/Tools/Game/verify_player.py" --player "$repo_dir/Builds/Linux/Civ3D.x86_64"
