from setuptools import setup

setup(
    app=["debate_sorter.py"],
    setup_requires=["py2app"],
    options={"py2app": {
        "packages": ["rumps"],
        "plist": {
            "CFBundleName": "Debate Sorter",
            "CFBundleIdentifier": "com.debate.sorter",
            "LSUIElement": True,  # menu bar only, no Dock icon
        },
    }},
)
