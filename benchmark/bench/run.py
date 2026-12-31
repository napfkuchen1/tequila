"""run.py [NAME] [--scene SCENE] [--build BUILD] [--compare RUN ...] [play.py options]
Plays one scene on one build and sums it up. The summary also goes to benchmark/run/NAME.log.

--scene SCENE       short (default), medium, long, or any folder in scenes/
--build BUILD       a build folder beside bench/ (default: `build` in benchmark.ini, else the newest)
--overlay KIND      small (default: one line with fps, frame time and load), full (with graphs) or off
--compare RUN ...   an earlier run (its name) to put beside this one; without it the summary is about this run alone
Everything else goes to play.py, e.g.: run.py perf-1 --scene short --ini upscaler_mode=performance"""
import os, re, subprocess, sys, time
from datetime import datetime
from pathlib import Path
import compare, tools
here = Path(__file__).resolve().parent; os.chdir(here); RESULTS = tools.ROOT/'run'
MINUTES = {'short': 3, 'medium': 6, 'long': 11}
log = None; said = []


def say(*lines):
    """To the screen and to the result file."""
    text = '\n'.join(lines); print(text, flush=True); said.append(text)
    if log: log.write_text('\n'.join(said) + '\n', encoding='utf-8')


def invalid(why):
    say('', f'RESULT: NOT VALID. {why}', 'Do not use the numbers of this run. Please run it again.', f'Saved to: {tools.short(log)}'); sys.exit(1)


def option(a, name, many=False):
    if name not in a: return [] if many else None
    i = a.index(name); j = i + 1
    while many and j < len(a) and not a[j].startswith('-'): j += 1
    if not many: j = i + 2
    got = a[i + 1:j]; del a[i:j]
    if not got: sys.exit(f'{name} needs a value')
    return got if many else got[0]


def seconds(stamp):  # the log is in UTC
    return datetime.fromisoformat(stamp.replace('Z', '+00:00')).timestamp()


def table(path, head):
    """[(time, values)] of gpu.csv (no head, local time) or a csv with a head (unix time)."""
    out = []
    if not path.exists(): return out
    for l in open(path, encoding='utf-8', errors='replace').read().splitlines()[1 if head else 0:]:
        w = [x.strip() for x in l.split(',')]
        try: out.append((float(w[0]), [float(x) for x in w[1:]]) if head else (datetime.strptime(w[0], '%Y/%m/%d %H:%M:%S.%f').timestamp(), [float(x) for x in w[1:7]] + [int(w[7], 16)]))
        except (ValueError, IndexError): pass
    return out


def summary(name, build, scene, text, generated, overlay):
    play = tools.DATA/'play'/name; warn = []
    find = lambda pattern: (m := re.search(pattern, text)) and m[1].strip()
    settings = dict(re.findall(r'(\w+)=([^,\s]+)', find(r'(?m)^settings .*?options set: (.*)$') or ''))
    parts = [(m[2], seconds(m[1]), int(m[3]), float(m[4]), float(m[5]), float(m[6]), float(m[7])) for m in re.finditer(
        r'(?m)^(\S+Z) .*scene: score (?!all:)([\w-]+): (\d+) frames in ([\d.]+) s, ([\d.]+) fps, 1% low ([\d.]+),.*?longest ([\d.]+) ms', text)]
    inside = lambda rows, end, long: [v for t, v in rows if end - long <= t <= end]
    gpu, hw = table(play/'gpu.csv', False), table(play/'hw.csv', True); mean = lambda v: sum(v) / len(v) if v else 0
    card = [r for p in parts for r in inside(gpu, p[1], p[3])]; pc = [r for p in parts for r in inside(hw, p[1], p[3])]
    say('', '=' * 78, f'TEQUILA BENCHMARK   {scene}   {time.strftime("%Y-%m-%d %H:%M")}', '=' * 78,
        f'Build       {find(r"TEQUILA-BUILD-ID:([^;]+)") or "?"}   (folder {build})',
        f'Graphics    {find(r"(?m)^native +(.+?), driver") or "?"}, driver {find(r", driver ([0-9.]+)") or "?"}',
        f'Processor   {find(r"the PC: (.+?), [0-9]+ threads") or "?"}',
        f'Memory      {find(r"; ([0-9.]+ GiB) of memory") or "?"}',
        'Picture     ' + ', '.join(f'{label} {settings[k]}' for k, label in (('resolution', 'resolution'), ('upscaler', 'upscaler'), ('upscaler_mode', 'mode'), ('frame_generation', 'frame generation'), ('reflex', 'reflex')) if k in settings),
        f'Display     {overlay}   (compare only runs with the same display)')
    wide = max(len(p[0]) for p in parts) + 2
    say('', f'{"PART":{wide}}{"SECONDS":>8}{"FPS":>8}{"1% LOW":>8}{"LONGEST FRAME":>15}{"CARD CLOCK":>12}{"CARD TEMP":>11}')
    for n, end, frames, long, fps, low, worst in parts:
        g = inside(gpu, end, long)
        say(f'{n:{wide}}{long:8.0f}{fps:8.1f}{low:8.1f}{worst:12.0f} ms' + (f'{mean([r[2] for r in g]):8.0f} MHz{mean([r[4] for r in g]):9.0f} C' if g else ''))
    total = sum(p[3] for p in parts); all_fps = sum(p[2] for p in parts) / total
    say('-' * (wide + 62), f'{"OVERALL":{wide}}{total:8.0f}{all_fps:8.1f}{sum(p[5] * p[3] for p in parts) / total:8.1f}{max(p[6] for p in parts):12.0f} ms')
    if card:
        top = float(subprocess.run([tools.nvidia_smi(), '--query-gpu=clocks.max.gr', '--format=csv,noheader,nounits'], capture_output=True, text=True).stdout.split()[0])
        full = float(subprocess.run([tools.nvidia_smi(), '--query-gpu=memory.total', '--format=csv,noheader,nounits'], capture_output=True, text=True).stdout.split()[0])
        clock = mean([r[2] for r in card]); busy = mean([r[1] for r in card])
        say('', f'Graphics card   {busy:.0f} % busy, {clock:.0f} MHz, {mean([r[5] for r in card]):.0f} W, at most {max(r[4] for r in card):.0f} C, memory at most {max(r[0] for r in card) / 1024:.1f} of {full / 1024:.1f} GB')
        held = lambda bits: mean([bool(r[6] & bits) for r in card]) > .3
        why = 'it was too hot' if held(0x20 | 0x40) else 'it reached its power limit' if held(0x4 | 0x80) else 'neither heat nor the power limit explains it; another program or a driver state may hold it there. Close overlays and recording tools, or restart the PC'
        slow = [r[2] for r in card if r[1] > 80 and r[2] < .78 * top]  # working hard, and still far below its clock
        if len(slow) > .05 * len(card): warn.append(f'The graphics card ran at only {mean(slow):.0f} MHz for {100 * len(slow) / len(card):.0f} % of the time (it can reach up to {top:.0f} MHz): {why}. The fps are lower than this PC can do. Do not compare this run with others.')
    else: say('', 'Graphics card   no values (nvidia-smi was not found)')
    if pc: say(f'Processor       {mean([r[0] for r in pc]):.0f} % busy, busiest thread {mean([r[1] for r in pc]):.0f} %, memory in use at most {max(r[2] for r in pc) / 1024:.1f} GB')
    fg = settings.get('frame_generation', 'off')
    if fg != 'off' and not generated: warn.append(f'Frame generation {fg} was asked for, but no generated frames were seen.')
    if "Converting the game's shaders" in text: warn.append('This was the first run of this build: the game converted its shaders. Do not count it, run it again.')
    for p in parts:
        if p[6] > 200: warn.append(f'{p[0]}: one frame took {p[6]:.0f} ms, a visible hitch.')
    say('', 'FPS             frames the game really renders each second' + (f'. Frame generation {fg} shows more on screen, that is not counted here' if fg != 'off' and generated else ''),
        '1% LOW          fps during the slowest 1 % of frames: the closer to FPS, the smoother',
        'LONGEST FRAME   the worst single hitch')
    say('', f'RESULT: VALID{", WITH WARNINGS" if warn else ""}. Every part was measured completely.', *(f'WARNING: {w}' for w in warn),
        'Runs of the same build differ by about 1 to 2 %. For a comparison, run each build at least twice.')
    say('', f'Pictures: {tools.short(play / "shots")}', f'Saved to: {tools.short(log)}')


def standard():
    """What every run is played with, unless it says otherwise. DLSS needs a card of NVIDIA."""
    ini = ('upscaler=dlss', 'upscaler_mode=balanced', 'reflex=boost', 'frame_generation=2x', 'frame_generator=dlss') if tools.nvidia_smi() else ('upscaler=fsr', 'upscaler_mode=balanced', 'frame_generation=off')
    return ['--set', 'LARP_DLSS_PRESET=5', *(x for kv in ini for x in ('--ini', kv))]


def main():
    global log
    a = sys.argv[1:]
    if a and a[0] in ('-h', '--help'): sys.exit(__doc__)
    scene = option(a, '--scene') or 'short'; build = option(a, '--build'); beside = option(a, '--compare', many=True)
    overlay = option(a, '--overlay') or 'small'; file = here/'scenes'/scene/'scene.txt'
    if not file.exists(): sys.exit(f'There is no scene {scene}. Available: ' + ', '.join(sorted(p.parent.name for p in here.glob('scenes/*/scene.txt'))))
    build = build or tools.build()
    if not (tools.DATA/build/'tequila.exe').exists(): sys.exit(f'There is no build {build}. Available: ' + ', '.join(tools.builds()))
    steps = file.read_text(encoding='utf-8'); at = [float(x) for x in re.findall(r'^at ([\d.]+)', steps, re.M)]
    name = a.pop(0) if a and not a[0].startswith('-') else time.strftime(scene + '-%Y%m%d-%H%M')
    base = ['--minutes', '30', '--overlay', overlay, '--set', f'LARP_CACHE_DIR={tools.DATA / ("cache-" + build)}']  # every build keeps its own shaders
    base += standard()
    RESULTS.mkdir(parents=True, exist_ok=True)
    tools.game(); tools.tequila()  # what is missing is asked for here, play.py cannot
    print(f'Running {scene} on {build}: about {MINUTES.get(scene) or round((max(at, default=0) + 150) / 60)} minutes. Please do not touch the PC until the result appears.', flush=True)
    for attempt in (1, 2, 3):
        log = RESULTS/f'{name}.log'; said.clear()
        p = subprocess.run([sys.executable, 'play.py', name, build, str(file), *base, *a], capture_output=True, text=True, encoding='utf-8', errors='replace', env=dict(os.environ, PYTHONUTF8='1'))
        end = next((l for l in p.stdout.splitlines() if l.startswith('END:')), '')
        # The title itself hangs now and then while it makes traffic (v1.0.0 most of all): that says nothing of the speed, so once more. Not after a driver event.
        if attempt == 3 or not end or not (end.startswith('END: HANG') or 'exit 3221225477' in end) or not end.endswith('none'): break
        (tools.DATA/'play'/name/'invalid').touch(); say(end, 'RESULT: NOT VALID. The game hung or crashed. Trying once more.')
        name = re.sub(r'-w\d$', '', name) + f'-w{attempt + 1}'
    if p.returncode or not end: invalid('The game could not be started or watched:\n' + (p.stdout + p.stderr)[-1500:])
    text = (tools.DATA/'play'/name/'outer.log').read_text(encoding='utf-8', errors='replace')
    want, got = len(re.findall(r'^(?:measure|zone) ', steps, re.M)), len(re.findall(r'scene: score (?!all:)[\w-]+:', text))
    if not end.endswith('driver events: none'): invalid(f'The graphics driver reported a problem during the run.\n{end}')
    if 'ended by itself | exit 0' not in end: invalid(f'The game did not end the way it should.\n{end}')
    if got != want: invalid(f'Only {got} of {want} parts were measured.')
    asked, came = len(re.findall(r'^traffic (?!off)', steps, re.M)), len(re.findall(r'traffic: after [\d.]+ s \d+ of \d+ vehicles are there', text))
    if came < asked: invalid(f'The traffic of {asked - came} of {asked} parts never appeared.')
    summary(name, build, scene, text, bool(re.search(r'generated frames [1-9]', p.stdout)), overlay)
    if beside:
        o = subprocess.run([sys.executable, 'compare.py', *beside, '--', name], capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, PYTHONUTF8='1'))
        say('', f'COMPARISON   A: {", ".join(beside)}   B: this run', (o.stdout + o.stderr).rstrip())


if __name__ == '__main__': main()
