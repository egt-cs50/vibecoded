#!/usr/bin/env 
import sys

if sys.platform != "darwin":
    sys.exit(f"Debate Sorter can only be built on macOS (detected: {sys.platform}).")

import importlib.util
from setuptools import setup

# Newer Pythons add stdlib modules py2app may miss; include them if they exist.
extra = [m for m in ("_math_integer",) if importlib.util.find_spec(m)]

setup(
    app=["debate_sorter.py"],
    setup_requires=["py2app"],
    options={"py2app": {
        "iconfile": "icon.icns",
        "packages": ["rumps"],
        "includes": extra,
        "plist": {
            "CFBundleName": "Debate Sorter",
            "CFBundleIdentifier": "com.debate.sorter",
            "LSUIElement": True,  # menu bar only, no Dock icon
        },
    }},
)