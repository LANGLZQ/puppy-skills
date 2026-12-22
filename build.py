#!/usr/bin/env python3
import subprocess, sys
cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed",
       "--name", "puppy-skills", "--collect-all", "skillcore", "puppy_skills.py"]
print("Running:", " ".join(cmd)); raise SystemExit(subprocess.call(cmd))
