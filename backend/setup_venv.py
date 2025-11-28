#!/usr/bin/env python
"""Script to create virtual environment"""
import subprocess
import sys
import os
from pathlib import Path

# Get the directory where this script is located
script_dir = Path(__file__).parent.absolute()
venv_path = script_dir / "venv"

if venv_path.exists():
    print(f"Virtual environment already exists at {venv_path}")
    sys.exit(0)

print(f"Creating virtual environment at {venv_path}...")

try:
    # Use the same Python interpreter that's running this script
    subprocess.check_call([sys.executable, "-m", "venv", str(venv_path)])
    print("Virtual environment created successfully!")
    print(f"\nTo activate it, run:")
    if os.name == 'nt':  # Windows
        print(f"  {venv_path}\\Scripts\\activate")
    else:  # Unix/Linux/Mac
        print(f"  source {venv_path}/bin/activate")
except subprocess.CalledProcessError as e:
    print(f"Failed to create virtual environment: {e}")
    sys.exit(1)



