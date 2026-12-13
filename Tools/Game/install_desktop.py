#!/usr/bin/env python3
"""Install the desktop launcher for this checkout's Linux Player."""
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
result = subprocess.run(['xdg-user-dir', 'DESKTOP'], capture_output=True, text=True, check=True)
desktop = Path(result.stdout.strip())
if not desktop.is_dir():
    raise SystemExit(f'Desktop directory not found: {desktop}')
launcher = desktop / 'Попутанные берега.desktop'
# Quote Exec according to the desktop-entry spec, including paths with spaces.
command = str(root / 'Tools/Game/launch_linux.sh')
for char in ('\\', '"', '`', '$'):
    command = command.replace(char, '\\' + char)
command = command.replace('%', '%%')
text = ('[Desktop Entry]\nVersion=1.0\nType=Application\n'
        'Name=Попутанные берега\nComment=Островная стратегия в духе Civilization\n'
        f'Exec="{command}"\nIcon={root}/Tools/Game/Desktop/poputannye-berega.svg\n'
        f'Path={root}/Builds/Linux\nTerminal=false\nCategories=Game;StrategyGame;\nStartupNotify=false\n')
if launcher.exists() and launcher.read_text() != text:
    raise SystemExit(f'Refusing to overwrite a different launcher: {launcher}')
launcher.write_text(text)
launcher.chmod(0o755)
print(launcher)
