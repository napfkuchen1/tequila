"""tools.py: finds everything the benchmark needs, so that its folder works anywhere on any PC.

`benchmark.ini` in the folder benchmark comes first (one `key = value` a line, see README.md), then the usual places, then a question.
Run it directly to see what was found: python tools.py"""
import json, os, re, shutil, sys
from pathlib import Path
BENCH = Path(__file__).resolve().parent; ROOT = BENCH.parent; INI = ROOT/'benchmark.ini'; TITLE = '7952987A'
LOCAL = Path(os.environ.get('LOCALAPPDATA', '.')); FILES = Path(os.environ.get('ProgramFiles', 'C:/Program Files')); FILES86 = Path(os.environ.get('ProgramFiles(x86)', 'C:/Program Files (x86)'))
PARTS = ('dlss', 'dlss-int8', 'fsr', 'xess', 'streamline', 'mfg', 'shader-replace')  # of a Tequila folder


def config():
    if not INI.exists(): return {}
    lines = (l.split('#')[0].partition('=') for l in INI.read_text(encoding='utf-8-sig').splitlines())
    return {k.strip().lower(): v.strip().strip('"') for k, _, v in lines if k.strip() and v.strip()}


def keep(key, value):
    """Write one line of benchmark.ini, the others stay as they are."""
    lines = INI.read_text(encoding='utf-8-sig').splitlines() if INI.exists() else ['# Settings of the benchmark on this PC. All of them are optional, see README.md']
    lines = [l for l in lines if not re.match(rf'\s*{key}\s*=', l)] + [f'{key} = {value}']
    INI.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def given(key):
    """The path in benchmark.ini, relative ones from the folder benchmark. One that does not exist is an error, not a reason to take another."""
    if v := config().get(key):
        p = ROOT/v
        return p if p.exists() else sys.exit(f'benchmark.ini: {key} = {v} does not exist')


def data():
    """Where builds, runs, shaders and the copy of the save go. Tequila refuses to keep data of the game inside its source, so: a folder beside the clone."""
    if v := config().get('data'): return (ROOT/v).resolve()
    clone = next((p for p in BENCH.parents if (p/'.larp-root').is_file()), None)
    return clone.parent/f'{clone.name}-benchmark' if clone else ROOT


def ask(key, question, good):
    while sys.stdin and sys.stdin.isatty():
        v = input(question + ' (empty: stop) ').strip().strip('"')
        if not v: break
        if good(Path(v)): keep(key, v); return Path(v)
        print('Not found there.')
    sys.exit(f'Missing: {key}. Write a line `{key} = PATH` into {INI}')


def game():
    """The program of the game."""
    if p := given('game'): return p/'game_scarlett_master.exe' if p.is_dir() else p
    try: p = Path(json.loads((LOCAL/'AmericasLauncher'/'config.json').read_text(encoding='utf-8-sig')).get('GameExe') or '?')
    except (OSError, ValueError): p = Path('?')
    return p if p.is_file() else ask('game', 'Path of game_scarlett_master.exe:', lambda p: p.is_file() and p.suffix.lower() == '.exe')


def tequila():
    """An ordinary Tequila folder: it lends the upscalers and the files a build needs. Only read."""
    good = lambda p: (p/'streamline').is_dir() and (p/'dlss').is_dir()
    if p := given('tequila'): return p if good(p) else sys.exit(f'benchmark.ini: tequila = {p} is no Tequila folder (dlss and streamline are missing)')
    for p in (DATA/'runtime', LOCAL/'tequila-n'):
        if good(p): return p
    return ask('tequila', 'Folder of an ordinary Tequila (with tequila.exe, dlss, streamline):', good)


def save():
    """A copy of the player's save, made once, so that playing on does not change the benchmark. None: there is none."""
    mine = DATA/'save'/TITLE
    if not (mine/'saves').is_dir():
        for p in (tequila(), LOCAL/'tequila-n'):
            if any((p/'data'/TITLE/'saves').rglob('SARC*')): shutil.copytree(p/'data'/TITLE/'saves', mine/'saves'); print(f'Copied the save of {p} (the original stays untouched)'); break
    return mine if (mine/'saves').is_dir() else None


def builds():
    """The builds that are there, newest first."""
    return sorted((p.parent.name for p in DATA.glob('build-*/tequila.exe')), key=lambda n: -(DATA/n/'tequila.exe').stat().st_mtime)


def build():
    """The build that is measured unless another one is asked for."""
    if b := config().get('build'): return b
    return next(iter(builds()), None) or sys.exit('There is no build yet. README.md, "Build", says how to make one.')


def program(key, *places):
    """An extra program: benchmark.ini, the PATH, the usual places. None: the benchmark goes without it."""
    p = given(key) or shutil.which(key) or next((p for p in places if p.is_file()), None)
    return str(p) if p else None


def nvidia_smi(): return program('nvidia-smi', Path(os.environ.get('SystemRoot', 'C:/Windows'))/'System32'/'nvidia-smi.exe')
def ffmpeg(): return program('ffmpeg')
def presentmon():
    # the one of RivaTuner has the version in its name
    return program('presentmon', *sorted((FILES86/'RivaTuner Statistics Server'/'Plugins'/'Client'/'PresentMonDataProvider').glob('PresentMon-*-x64*.exe'), key=lambda p: ('DLSS' in p.name, p.name), reverse=True))


def bash():
    """Git's own bash, not the one of WSL that may be in the PATH."""
    git = shutil.which('git'); near = [d/'bin'/'bash.exe' for d in Path(git).resolve().parents] if git else []
    return str(given('bash') or next((p for p in (*near, FILES/'Git'/'bin'/'bash.exe') if p.is_file()), None) or sys.exit('Git for Windows is missing (https://git-scm.com)'))


def source():
    """The source of Tequila, a git clone: the one this folder is in. Only versions.py needs it."""
    p = given('source') or ROOT.parent
    return p if (p/'.git').exists() else sys.exit(f'{p} is no git clone. Get one with\n  git clone https://github.com/recompdev/tequila\nand use the benchmark folder in it, or write `source = PATH` into {INI}')


def short(path):
    """A path as seen from the folder that holds the source, for messages: tequila\\benchmark\\run\\..."""
    try: return str(Path(path).resolve().relative_to(ROOT.parent.parent))
    except ValueError: return str(path)


DATA = data()
if __name__ == '__main__':
    sys.stdin = None  # only look, ask nothing
    print(f'{"folder":12} {ROOT}\n{"data":12} {DATA}\n{"settings":12} {INI if INI.exists() else "no benchmark.ini, not needed"}')
    for name, find, need in (('game', game, 'needed'), ('tequila', tequila, 'needed'), ('build', build, 'needed'), ('nvidia-smi', nvidia_smi, 'without it: no clock, temperature and memory of the card'),
                             ('presentmon', presentmon, 'without it: no pm.csv'), ('ffmpeg', ffmpeg, 'only for --record'), ('source', source, 'only for versions.py'), ('bash', bash, 'only for versions.py')):
        try: found = find()
        except SystemExit as why: found = None; need += f'. {str(why).splitlines()[0]}'
        print(f'{name:12} {found or "NOT FOUND (" + need + ")"}')
