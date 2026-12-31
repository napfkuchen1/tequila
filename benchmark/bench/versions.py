"""versions.py A B [C ...]: measure versions of Tequila against each other in turn; the first is the base.
A version is a build that is there (build-c-1a2b3c4d5), a release (v1.0.0), a commit, HEAD, a branch, or a PR (pr:450).
A PR alone is measured against exactly the commit it branches off: versions.py pr:450
What has no build yet is built cleanly; versions from before the scenes get them added. The source folder, the original and other builds stay untouched.

--scene short|medium|long|...   default short
--times N                       runs of each version, default 2 (4 or more for differences below 2 %)
--plan                          only show what would happen; builds and starts nothing
--build-only                    build, do not measure; one version is enough then
--reviewed SHA                  the code of a PR has been read. A PR is never built without it: it is foreign code that runs on this PC.
Examples: python versions.py HEAD --build-only
          python versions.py v1.0.0 HEAD --plan
          python versions.py pr:450 --reviewed 1a2b3c4d5 --times 4"""
import argparse, os, re, subprocess, sys
from pathlib import Path
import tools
here = Path(__file__).resolve().parent; B = tools.DATA; PLAY = B/'play'; REPO = None if {'-h', '--help'} & set(sys.argv) else tools.source()
SCENES, FLIGHT, LAST = 'native/crates/tequila-pc/src/scene/mod.rs', 'Step::Fly', 'Step::LookOn'  # what the first and the last change that the benchmark needs brought into the scenes

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('version', nargs='+'); p.add_argument('--scene', default='short'); p.add_argument('--times', type=int, default=2)
p.add_argument('--plan', action='store_true'); p.add_argument('--build-only', action='store_true'); p.add_argument('--reviewed', action='append', default=[])
a = p.parse_args()

def run(*c, env=None):
    return subprocess.run(['git', '-C', str(REPO), *c], capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
def git(*c, env=None):
    r = run(*c, env=env)
    if r.returncode: sys.exit(f'git {" ".join(c)}:\n{r.stdout}{r.stderr}')
    return r.stdout.strip()
def commit(name): r = run('rev-parse', '-q', '--verify', name + '^{commit}'); return r.stdout.strip() if not r.returncode else None
def has(c, word): return run('grep', '-q', '-F', '-e', word, c, '--', SCENES).returncode == 0
def brought(word):
    """The commit that brought a word into the scenes of this source, a merge as a whole."""
    return next(reversed(git('log', '--first-parent', f'-S{word}', '--format=%H', 'HEAD', '--', SCENES).split()), None) or sys.exit(f'{REPO}: no {word} in {SCENES}, use a checkout that contains the benchmark')


def extended(c):
    """Commit c with the scenes on top, if it is from before they were there. Only in the git database, no checkout. Same input, same commit."""
    if has(c, LAST): return c, 'its own scenes'
    last = brought(LAST); first = git('rev-parse', (last if has(c, FLIGHT) else brought(FLIGHT)) + '^1')
    r = run('merge-tree', '--write-tree', '--name-only', '--no-messages', f'--merge-base={first}', c, last)
    if r.returncode: sys.exit(f'{c[:9]}: changes the same places as the scenes do, needs merging by hand:\n' + '\n'.join(sorted(set(r.stdout.split()[1:]))))
    when = git('show', '-s', '--format=%ct', c) + ' +0000'
    who = {f'GIT_{r}_{k}': v for r in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'benchmark'), ('EMAIL', 'benchmark@localhost'), ('DATE', when))}
    return git('commit-tree', r.stdout.split()[0], '-p', c, '-m', f'{c[:9]} with the scenes of {last[:9]}', env=dict(os.environ, **who)), f'scenes of {last[:9]}'

def built(name, c, note):
    """The entry of a commit: its folder, and whether it still has to be built."""
    x, ext = extended(c); short = git('rev-parse', '--short=9', x); folder = f'build-{name}-{short}'
    return dict(name=name, folder=folder, commit=x, label=f'{name}-{c[:9]}', note=f'{note}, {ext}', todo=not (B/folder/'origin.txt').exists())

if any(not s.startswith('build-') for s in a.version):
    git('fetch', '-q', 'origin', '--tags')
if len(a.version) == 1 and not a.build_only and not a.version[0].startswith('pr:'): sys.exit('One version alone is no comparison (only a PR brings its own base).')
todo = []
for s in a.version:
    if s.startswith('build-'):
        if not (B/s/'tequila.exe').exists(): sys.exit(f'{B/s} does not exist. Available: ' + ', '.join(sorted(q.name for q in B.glob('build-*'))))
        todo.append(dict(name=s[6:], folder=s, note='existing build', todo=False)); continue
    if m := re.fullmatch(r'pr:(\d+)', s):
        n = m[1]; ref = f'refs/bench/pr-{n}'; git('fetch', '-q', 'origin', f'+refs/pull/{n}/head:{ref}')
        head = commit(ref); base = git('merge-base', 'origin/main', head); diff = f'{base}..{head}'
        if head == base: sys.exit(f'PR {n} is in main already; give it as a commit.')
        if len(a.version) == 1: todo.append(built('base', base, f'base of PR {n}'))
        e = built(f'pr{n}', head, f'PR {n}'); todo.append(e)
        ok = any(len(g) >= 7 and head.startswith(g.lower()) for g in a.reviewed)
        print(f'PR {n} at {head[:9]}, against {base[:9]}:\n{git("diff", "--stat=110", diff)}')
        risky = [f for f in git('diff', '--name-only', diff).splitlines() if re.search(r'(^|/)(build\.rs|prebuild\.rs|Cargo\.(toml|lock)|rust-toolchain\S*)$|\.cargo/|\.(ps1|bat|cmd|sh|py|dll|exe|lib)$', f)]
        if risky: print('Runs while building, or brings foreign parts. Read these with special care:\n  ' + '\n  '.join(risky))
        if e['todo'] and not ok: e['stop'] = f'PR {n} has not been reviewed. Read it: git -C {REPO.as_posix()} diff {base[:9]} {head[:9]}\nThen call again with --reviewed {head[:9]}. If the PR changes, it has to be reviewed again.'
        continue
    c = commit(s) if re.fullmatch(r'HEAD|v\d[\w.-]*|[0-9a-f]{7,40}', s) else commit(f'refs/heads/{s}') or commit(f'refs/remotes/{s}')
    if not c: sys.exit(f'{s}: no build, release, commit or PR (pr:NUMBER). Newest releases: ' + ', '.join(git('tag', '--sort=-creatordate').split()[:4]))
    todo.append(built(s if s.startswith('v') else 'c', c, git('show', '-s', '--format=%h %s', c)))
names = [e['folder'] for e in todo]
if len(set(names)) != len(names): sys.exit('The same version twice: ' + ', '.join(names))
if not (here/'scenes'/a.scene/'scene.txt').exists(): sys.exit(f'There is no scene {a.scene}')
print('\nPlan:')
for e in todo: print(f"  {e['folder']}: {'will be built' if e['todo'] else 'is there'} ({e['note']})")
print(f'  {"build only" if a.build_only else f"measure {a.scene}, {a.times} runs each, in turn; new builds get one warm-up run first"}', flush=True)
if stop := [e['stop'] for e in todo if 'stop' in e]: print('\n' + '\n'.join(stop)); sys.exit(0 if a.plan else 1)
if a.plan: sys.exit()

busy = subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True, errors='replace').stdout.lower()
if 'tequila' in busy or 'game_scarlett' in busy: sys.exit('Tequila is running. Close it first.')
for e in todo:
    if not e['todo']: continue
    PLAY.mkdir(parents=True, exist_ok=True); log = PLAY/f"build-log-{e['folder'][6:]}.log"; print(f"building {e['folder']} (log: {tools.short(log)})", flush=True)
    git('update-ref', f"refs/heads/bench/{e['folder'][6:]}", e['commit'])  # keeps the commit and takes it along into the fresh copy
    with open(log, 'w', encoding='utf-8') as f:
        if subprocess.run([tools.bash(), (here/'build-clean.sh').as_posix(), REPO.as_posix(), e['commit'], (B/e['folder']).as_posix(), e['label'], tools.tequila().as_posix()], stdout=f, stderr=subprocess.STDOUT).returncode:
            sys.exit(f"{e['folder']}: the build failed\n" + '\n'.join(log.read_text(encoding='utf-8', errors='replace').splitlines()[-25:]))
if a.build_only: sys.exit()
env = dict(os.environ, PYTHONUTF8='1')
for e in todo:  # the first run fills the shader cache and does not count
    done = B/f"cache-{e['folder']}"/f'warm-{a.scene}'
    if done.exists() or (e['note'] == 'existing build' and done.parent.exists()): continue
    i = 1
    while (PLAY/f"warm-{e['folder'][6:]}-{a.scene}-{i}").exists(): i += 1
    if subprocess.run([sys.executable, 'run.py', f"warm-{e['folder'][6:]}-{a.scene}-{i}", '--scene', a.scene, '--build', e['folder']], cwd=here, env=env, stdout=open(PLAY/'series.log', 'a')).returncode:
        sys.exit(f"{e['folder']}: the warm-up run was not valid, see benchmark/run")
    done.touch(); print(f"{e['folder']}: warm", flush=True)
sys.exit(subprocess.run([sys.executable, 'series.py', '--scene', a.scene, '--times', str(a.times), *(f"{e['name'] if [x['name'] for x in todo].count(e['name']) == 1 else e['folder'][6:]}: --build {e['folder']}" for e in todo)], cwd=here, env=env).returncode)
