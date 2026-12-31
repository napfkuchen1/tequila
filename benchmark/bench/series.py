"""series.py [--scene SCENE] [--times 2] "base" "NAME: OPTIONS for run.py" ...
Several variants one after another, unattended and in turn (A B A B). Runs that hang are repeated. At the end each variant beside the first.
The comparison also goes to benchmark/run/series-DATE.log.
Example: python series.py --scene city-rain base "perf: --ini upscaler_mode=performance" "v1: --build build-v1.0.0" """
import argparse, os, re, shlex, subprocess, sys, time
from pathlib import Path
import tools
here = Path(__file__).resolve().parent; os.chdir(here)
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('--scene', default='short'); p.add_argument('--times', type=int, default=2); p.add_argument('variant', nargs='+')
a = p.parse_args(); where = ['--scene', a.scene]
want = [(n.strip(), shlex.split(o)) for n, _, o in (v.partition(':') for v in a.variant)]; stamp = time.strftime('%m%d-%H%M'); runs = {n: [] for n, _ in want}
results = tools.ROOT/'run'; results.mkdir(parents=True, exist_ok=True); play = tools.DATA/'play'; play.mkdir(parents=True, exist_ok=True); out = open(results/f'series-{stamp}.log', 'w', encoding='utf-8')
def say(text): print(text, flush=True); out.write(text + '\n'); out.flush()
for i in range(1, a.times + 1):
    for n, options in want:
        run = f'{n}-{stamp}-{i}'
        code = subprocess.run([sys.executable, 'run.py', run, *where, *options], stdout=open(play/'series.log', 'a', encoding='utf-8'), env=dict(os.environ, PYTHONUTF8='1')).returncode
        if code: say(f'{run}: not valid, see benchmark\\run\\{run}*.log'); continue
        runs[n].append(sorted(q.name for q in play.glob(run + '*') if not (q/'invalid').exists())[-1])
        low = (results/f'{runs[n][-1]}.log').read_text(encoding='utf-8'); say(f'{runs[n][-1]}: done' + ''.join(f'\n  {l}' for l in low.splitlines() if l.startswith('WARNING')))
for n, _ in want:  # a crash is part of the result, even if the run was repeated
    for q in sorted(play.glob(f'{n}-{stamp}-*')):
        if (q/'invalid').exists(): say(f"{q.name}: thrown away, " + ((re.findall(r'unhandled exception .*', (q/'outer.log').read_text(encoding='utf-8', errors='replace')) or ['no crash message (a hang?)'])[0]))
first = want[0][0]
for n, _ in want[1:]:
    if not (runs[first] and runs[n]): say(f'\n{first} and {n}: no valid runs of both, nothing to compare'); continue
    o = subprocess.run([sys.executable, 'compare.py', *runs[first], '--', *runs[n]], capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, PYTHONUTF8='1'))
    say(f'\n===== A: {first}   B: {n}' + (o.stdout + o.stderr).rstrip())
say(f'\nSaved to: {tools.short(out.name)}')
