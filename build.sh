#!/bin/bash
# Run from this folder on your Mac:  bash build.sh
set -e
cd "$(dirname "$0")"
python3 -m venv .venv
source .venv/bin/activate
pip install rumps py2app setuptools
rm -rf build dist
python setup.py py2app
cp -R "dist/Debate Sorter.app" /Applications/
open "/Applications/Debate Sorter.app"
