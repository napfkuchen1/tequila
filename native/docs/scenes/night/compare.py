#!/usr/bin/env python3
"""compare.py LOG.. [-- LOG..]: the frames a second of every section of a scene, a column a log.

Logs of the same build together; after `--` those of another build: then also how far the second build is from
the first, and whether that is more than the runs of one build are apart. Takes the "scene: score" lines."""
import re
import sys

SCORE = re.compile(r"scene: score ([\w-]+): \d+ frames in [\d.]+ s, ([\d.]+) fps, 1% low ([\d.]+)")


def read(path):
    out = {}
    with open(path, encoding="utf-8", errors="replace") as log:
        for line in log:
            m = SCORE.search(re.sub(r"\x1b\[[0-9;]*m", "", line))
            if m and m[1] != "all":
                out[m[1]] = (float(m[2]), float(m[3]))
    if not out:
        sys.exit(f"{path}: no score in it, did the scene run to its end?")
    out["mean"] = tuple(sum(v[i] for v in out.values()) / len(out) for i in (0, 1))
    return out


def mean(values):
    return sum(values) / len(values)


def apart(values):
    return 100 * (max(values) - min(values)) / mean(values)


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    at = args.index("--") if "--" in args else len(args)
    builds = [[read(p) for p in part] for part in (args[:at], args[at + 1 :]) if part]
    runs = [run for build in builds for run in build]
    names = [n for n in runs[0] if all(n in run for run in runs)]
    for i, title in enumerate(("frames a second", "1 % low")):
        print(f"\n{title}")
        for name in names:
            of = [[run[name][i] for run in build] for build in builds]
            line = f"{name:12}" + " |".join("".join(f"{v:8.1f}" for v in values) for values in of)
            spread = max(apart(values) for values in of)
            line += f"   apart {spread:4.1f} %"
            if len(of) == 2:
                by = 100 * (mean(of[1]) / mean(of[0]) - 1)
                repeated = min(map(len, of)) > 1
                line += f"   second build {by:+5.1f} %" + ("" if not repeated else ", more than runs are apart" if abs(by) > spread else ", within the spread")
            print(line)


main()
