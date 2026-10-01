#!/usr/bin/env python3
"""Create the permanent runtime on macOS, Linux, or Windows."""
from pathlib import Path
import subprocess
import sys
import venv

root = Path(__file__).resolve().parents[1]
env = root / '.venv'
if not env.exists():
    venv.EnvBuilder(with_pip=True).create(env)
python = env / ('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')
subprocess.run([str(python), '-m', 'pip', 'install', '-r', str(root / 'requirements.txt')], check=True)
subprocess.run([str(python), '-m', 'unittest', 'discover', '-s', str(root / 'tests')], cwd=root, check=True)
print('Runtime ready:', python)
