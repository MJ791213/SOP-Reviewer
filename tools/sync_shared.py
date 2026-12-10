#!/usr/bin/env python3
"""Copy the files both plugins use from shared/ into each plugin.

    python3 tools/sync_shared.py           copy shared/ into both plugins
    python3 tools/sync_shared.py --check   exit 1 if any copy differs

A plugin has to be self-contained: it is installed, zipped and uploaded on its
own, so it cannot reach outside its own folder. The files below are therefore
kept once in shared/ and copied into each plugin. Edit them in shared/, never
in a plugin, then run this script. Each plugin's self-test runs on its own
copy.
"""
import filecmp
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARED = os.path.join(ROOT, "shared")
PLUGINS = {
    "sop-qa-review": os.path.join(ROOT, "plugins", "sop-qa-review", "skills", "sop-qa-review"),
    "sop-compliance-content-review": os.path.join(
        ROOT, "plugins", "sop-compliance-content-review", "skills",
        "sop-compliance-content-review"),
}


def shared_files():
    out = []
    for base, _dirs, files in os.walk(SHARED):
        for f in sorted(files):
            if f.endswith(".pyc") or f == ".DS_Store":
                continue
            out.append(os.path.relpath(os.path.join(base, f), SHARED))
    return sorted(out)


def main():
    check = "--check" in sys.argv
    stale = []
    for rel in shared_files():
        src = os.path.join(SHARED, rel)
        for name, root in PLUGINS.items():
            dst = os.path.join(root, rel)
            same = os.path.isfile(dst) and filecmp.cmp(src, dst, shallow=False)
            if same:
                continue
            if check:
                stale.append("%s: %s" % (name, rel))
            else:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                print("copied %s -> %s" % (rel, name))
    if check and stale:
        print("out of date (run tools/sync_shared.py):")
        for s in stale:
            print("  " + s)
        sys.exit(1)
    print("%d shared files, both plugins %s" % (len(shared_files()),
                                               "in sync" if check else "synced"))


if __name__ == "__main__":
    main()
