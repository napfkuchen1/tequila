#!/usr/bin/env python3
"""compare.py RUN.. [-- RUN..]: the frames a second of every part of a scene, one column per run.

RUN is the name of a run (a folder in play/) or a path to a log. Runs of the same build go together; after `--` those of
another build: then also how far build B is from build A, and whether that is more than runs of one build differ anyway."""
import re
import sys
from pathlib import Path
import tools

SCORE = re.compile(r"scene: score ([\w-]+): (\d+) frames in ([\d.]+) s, ([\d.]+) fps, 1% low ([\d.]+)")

def read(path):
    """part -> (fps, 1 % low), and `overall`: all frames by all seconds, the 1 % low averaged by time"""
    if not Path(path).is_file():
        path = tools.DATA / "play" / path / "outer.log"
    out, frames, seconds, low = {}, 0, 0, 0
    with open(path, encoding="utf-8", errors="replace") as log:
        for line in log:
            m = SCORE.search(re.sub(r"\x1b\[[0-9;]*m", "", line))
            if m and m[1] != "all":
                out[m[1]] = (float(m[4]), float(m[5]))
                frames += int(m[2]); seconds += float(m[3]); low += float(m[5]) * float(m[3])
    if not out:
        sys.exit(f"{path}: no score in it, did the scene run to its end?")
    out["overall"] = (frames / seconds, low / seconds)
    return out


def mean(values):
    return sum(values) / len(values)


def differ(values):
    return 100 * (max(values) - min(values)) / mean(values)


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        sys.exit(__doc__)
    at = args.index("--") if "--" in args else len(args)
    builds = [[read(p) for p in part] for part in (args[:at], args[at + 1 :]) if part]
    runs = [run for build in builds for run in build]
    names = [n for n in runs[0] if all(n in run for run in runs)]
    wide = max(map(len, names)) + 2
    for i, title in enumerate(("FPS", "1 % LOW")):
        head = " |".join(f"{f'build {letter}':>{8 * len(build)}}" for letter, build in zip("AB", builds)) if len(builds) == 2 else ""
        print(f"\n{title:{wide}}{head}")
        for name in names:
            of = [[run[name][i] for run in build] for build in builds]
            line = f"{name:{wide}}" + " |".join("".join(f"{v:8.1f}" for v in values) for values in of)
            spread = max(differ(values) for values in of)
            if len(of) == 2:
                by = 100 * (mean(of[1]) / mean(of[0]) - 1)
                line += f"   B is {by:+5.1f} %"
                if min(map(len, of)) > 1:
                    line += f"   {'a real difference' if abs(by) > spread else 'no clear difference'} (runs of one build differ by {spread:.1f} %)"
            elif len(runs) > 1:
                line += f"   the runs differ by {spread:.1f} %"
            print(line)


if __name__ == "__main__":
    main()
