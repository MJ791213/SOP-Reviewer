#!/usr/bin/env python3
"""Build one upload zip per plugin into dist/.

    python3 tools/build_zips.py

Each zip holds the plugin's root: .claude-plugin/plugin.json, README.md and
skills/. Shared files are synced first, and the build stops if a copy differs.

Company data that must not sit in a public repository goes in private/<plugin>/
(git-ignored), laid out like the plugin root. A file there replaces the file of
the same path in the zip - for example the controlled standards list:

    private/sop-qa-review/skills/sop-qa-review/assets/controlled-standards-list.json
"""
import os
import subprocess
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGINS = os.path.join(REPO, "plugins")
DIST = os.path.join(REPO, "dist")
PRIVATE = os.path.join(REPO, "private")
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
        members, overlaid = {}, []
        for base in (root, os.path.join(PRIVATE, name)):
            for folder, dirs, files in os.walk(base):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                for f in sorted(files):
                    if f in SKIP_FILES or f.endswith(".pyc"):
                        continue
                    path = os.path.join(folder, f)
                    rel = os.path.relpath(path, base)
                    if base != root:
                        overlaid.append(rel)
                    members[rel] = path
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
            for rel in sorted(members):
                z.write(members[rel], rel)
        print("%s  (%d files, %d KB)" % (os.path.relpath(dest, REPO), len(members),
                                         os.path.getsize(dest) // 1024))
        for rel in overlaid:
            print("    from private/: %s" % rel)


if __name__ == "__main__":
    main()
