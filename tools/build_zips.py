#!/usr/bin/env python3
"""Build one upload zip per plugin into dist/.

    python3 tools/build_zips.py

Each zip holds the plugin's root: .claude-plugin/plugin.json, README.md and
skills/. Shared files are synced first, and the build stops if a copy differs.
"""
import os
import subprocess
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGINS = os.path.join(REPO, "plugins")
DIST = os.path.join(REPO, "dist")
SKIP_DIRS = {"__pycache__"}
SKIP_FILES = {".DS_Store"}


def main():
    sync = os.path.join(REPO, "tools", "sync_shared.py")
    subprocess.run([sys.executable, sync], check=True)
    subprocess.run([sys.executable, sync, "--check"], check=True)
    os.makedirs(DIST, exist_ok=True)
    for name in sorted(os.listdir(PLUGINS)):
        root = os.path.join(PLUGINS, name)
        if not os.path.isfile(os.path.join(root, ".claude-plugin", "plugin.json")):
            continue
        dest = os.path.join(DIST, "%s-plugin.zip" % name)
        count = 0
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
            for folder, dirs, files in os.walk(root):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                for f in sorted(files):
                    if f in SKIP_FILES or f.endswith(".pyc"):
                        continue
                    path = os.path.join(folder, f)
                    z.write(path, os.path.relpath(path, root))
                    count += 1
        print("%s  (%d files, %d KB)" % (os.path.relpath(dest, REPO), count,
                                         os.path.getsize(dest) // 1024))


if __name__ == "__main__":
    main()
