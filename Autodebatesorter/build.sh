#!/bin/bash
# Run from this folder on a Mac:  bash build.sh
set -e
if [ "$(uname)" != "Darwin" ]; then
  echo "Error: Debate Sorter only builds and runs on macOS (detected: $(uname))." >&2
  exit 1
fi
cd "$(dirname "$0")"
python3 -m venv .venv
source .venv/bin/activate
pip install rumps py2app setuptools
rm -rf build dist
python setup.py py2app
cp -R "dist/Debate Sorter.app" /Applications/
open "/Applications/Debate Sorter.app"
