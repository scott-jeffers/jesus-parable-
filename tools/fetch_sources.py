"""Download the source texts into .sources/ at the exact versions used here. Needs git. Several of them are large."""
import json, subprocess
from pathlib import Path
HERE = Path(__file__).resolve().parent; SRC = HERE.parent / '.sources'; SRC.mkdir(exist_ok=True)
for name, (url, commit) in json.loads((HERE / 'sources.json').read_text()).items():
    d = SRC / name
    if d.exists(): print('have', name); continue
    print('getting', name, flush=True)
    subprocess.run(['git', 'clone', '--quiet', '--filter=blob:none', '--no-checkout', url, str(d)], check=True)
    subprocess.run(['git', '-C', str(d), 'checkout', '--quiet', '--detach', commit], check=True)
