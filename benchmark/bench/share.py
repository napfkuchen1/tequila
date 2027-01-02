"""share.py [RUN ...] [--copy] [--out FILE]: results as Markdown, for a pull request, an issue or a chat. Without a name: the newest run that counts.

One run: a table of its parts. Several runs of one scene (`base-1 quality-1`, or `quality-*`): a row for each, and only the settings they differ in are in the table.
What was the same all along stands once below it, as a record: the PC, the versions, the settings, the date in GMT.

--copy       puts it into the clipboard as well
--out FILE   writes it to a file as well (run.py does so for every run: benchmark/run/NAME.md)
Examples: python share.py --copy
          python share.py base-1 quality-1 --out both.md"""
import argparse, fnmatch, json, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
import compare, frames, report, run, tools
# Where the parts of the benchmark's own scenes play and what happens there, as in docs/benchmark.md. Parts of other scenes have only their name.
PLACES = {'city-walk': 'beach road, on foot past a police scene and bars, 22:00', 'sunset-drive': 'highway by car, 20:05', 'rain-drive': 'by car in heavy rain, 23:00', 'fog-drive': 'by car in fog, 23:00', 'sandstorm-drive': 'by car through a sandstorm, 14:00',
          'camera-flight': 'the camera flies along the beach road, 22:00', 'explosions': 'by car with explosions, 22:00', 'weather-change-city': 'city by car, the weather changes', 'weather-change-country': 'country by car, the weather changes'}
# What the benchmark gives to every game it starts, so that it is not taken for something somebody chose.
OWN = {'LARP_DLSS_PRESET': '5'}


def place(scene, part): return next((v for k, v in PLACES.items() if part == k or part.startswith(k + '-')), '') if scene in run.MINUTES else ''


def asked(text): return dict(re.findall(r'(\w+)=([^,\s]+)', (re.search(r'(?m)^settings .*?options set: (.*)$', text) or ['', ''])[1]))


def played(text):
    """When a run was started, in GMT: the first line of the game's log, which is in GMT whatever Windows is set to."""
    start = re.search(r'(?m)^(\d{4}-\d\d-\d\dT[\d:.]+Z)', text); return datetime.fromtimestamp(tools.seconds(start[1]), timezone.utc).strftime('%Y-%m-%d %H:%M') if start else '?'


def last(v): return re.sub(r'.*[\\/]', '', v.rstrip('\\/')) if re.search(r'[\\/]', v) else v
def cell(v): return report.cell(v).replace('@', '@&#8203;')  # (GitHub tells whoever is named with one)


def variables(config):
    """({LARP_...: value} somebody chose, as it was at the end). Paths say whose PC it is: only their last part stays."""
    return {k: last(v) for kv in config.get('set', []) for k, _, v in [kv.partition('=')] if k != 'LARP_CACHE_DIR' and OWN.get(k) != v}


def rays(text, settings, chosen):
    """Whether the game traced rays, by what its log says. `ray_tracing` decides it, and a card that cannot do it."""
    if 'this card traces no rays' in text: return 'off, this card cannot do it'
    if 'ray tracing is off: nothing is built for rays' in text: return 'off'
    return f'on ({settings.get("ray_tracing") or chosen.get("LARP_RAY_TRACING") or "hardware"})' if re.search(r'structures: [1-9]\d* built', text) else '?'


def facts(name, by_log=False):
    """{what: value} of a run: everything that has to be known to play it again or to understand it. `by_log`: processor and memory as the game's log names them, which every run has."""
    log = compare.find(name); text = log.read_text(encoding='utf-8', errors='replace'); known = compare.about(name); config = report.config(name); pc = config.get('pc', {}); settings = asked(text); chosen = variables(config); up = tools.upscaler(text); v = report.version(name)
    find = lambda p: (m := re.search(p, text)) and m[1].strip(); rr = run.asks(settings); card = find(r'(?m)^native +(.+?), driver')
    fg = settings.get('frame_generation', 'off'); mine = ', '.join(f'{k}={x}' for k, x in chosen.items()) or 'none'
    given = {k: last(v) for kv in config.get('ini', []) for k, _, v in [kv.partition('=')]}; shown = {'upscaler', 'upscaler_mode', 'ray_reconstruction', 'ray_tracing', 'motion_blur', *tools.FREE_INI, 'frame_generator'} | set(tools.profile(known['profile'])[1] if known['profile'] in tools.PROFILES and known['profile'] != 'series-s' else ())
    return {'Played (GMT)': played(text), 'Scene': known['scene'] or '?', 'Tequila': v['version'], 'Build': v['label'], 'Commit of the build': v['built'][:9] or None,
            'Graphics card': card or '?', 'Graphics driver': known['driver'] or '?', 'Processor': not by_log and pc.get('processor') or find(r'the PC: (.+?), [0-9]+ threads') or '?', 'Memory (RAM)': not by_log and pc.get('memory') or find(r'; ([0-9.]+ GiB) of memory') or '?', 'Windows': f'{pc["windows"]} (build {pc["build"]})' if pc.get('windows') else None,
            'Resolution': up['output'] or '?', 'Screen': up['screen'], 'Upscaler': up['line'], 'DLSS preset': (up['preset'] or '?') + (' (of Ray Reconstruction)' if up['rays'] else '') if up['name'] == 'DLSS' else f'none ({up["name"].upper() if up["name"] == "fsr" else up["name"]})',
            'Ray tracing': rays(text, settings, chosen), 'Ray Reconstruction': ('on' if up['rays'] else 'asked for, but not at work') if rr else 'off', 'Frame generation': fg + (' with the MFG Unlocker' if tools.UNLOCKED.search(text) else ''), 'Motion blur': settings.get('motion_blur', '?'),
            'V-Sync, frame limit, Reflex': known['limiter'] if not known['limiter'].startswith(('none', 'frame generation')) else 'off' if settings.get('reflex', 'off') == 'off' else f'off, Reflex {settings["reflex"]} (generated frames need it)', 'Profile': tools.PROFILES.get(known['profile'], '?'), 'Display over the picture': known['display'] or '?', 'LARP_ variables': mine,
            'Other settings': ', '.join(f'{k}={x}' for k, x in given.items() if k not in shown) or None}


def values(name):
    """[{measure: value}] of the parts of a run and of the whole, with what the game alone used and the fps on the screen."""
    log = compare.find(name); text = log.read_text(encoding='utf-8', errors='replace'); parts = frames.of(text, log.parent); hw = run.table(log.parent/'hw.csv', True);
    for p, of in [*((p, [p]) for p in parts), (all_ := frames.overall(parts), parts)]:
        inside = lambda rows: [v for q in of for t, v in rows if q['end'] - q['seconds'] <= t <= q['end']]
        p['shown'] = run.screen(text, [(q['end'], q['seconds'], q['fps']) for q in of]); p['cpu'], p['ram'], _, p['vram'], p['gpu'], _ = run.by_game(inside(hw))
    return [*parts, all_]


# What belongs together stands together: the rates, the times of the frames, the graphics card with its memory, the processor and the memory of the PC.
COLUMNS = (('fps', 'FPS', frames.cut), ('shown', 'FG FPS', frames.cut), ('low01', '0.1% low', frames.cut), ('low', '1% low', frames.cut), ('p90', 'P90', '{:.1f} ms'), ('p95', 'P95', '{:.1f} ms'), ('p99', 'P99', '{:.1f} ms'), ('longest', 'Longest', '{:.1f} ms'), ('stutters', 'Stutters', '{}'),
           ('gpu', 'GPU', '{:.0f} %'), ('vram', 'VRAM', '{:.1f} GB'), ('cpu', 'CPU', '{:.0f} %'), ('ram', 'RAM', '{:.1f} GB'))


def whole(v): return v.replace(' ', '\u00a0')  # a column that gets narrow breaks at every ordinary space, also between a number and its unit


def lines(names):
    """The Markdown of these runs."""
    if twice := sorted({n for n in names if names.count(n) > 1}): sys.exit(f'The same run twice: {", ".join(twice)}')
    by_log = not all(report.config(n).get('pc') for n in names)  # named in two ways, one PC would look like two
    of = {n: facts(n, by_log) for n in names}; got = {n: values(n) for n in names}; first = of[names[0]]; many = len(names) > 1
    if len({f['Scene'] for f in of.values()}) > 1: sys.exit('The runs are of different scenes')
    parts = [p['name'] for p in got[names[0]]]
    if any([p['name'] for p in g] != parts for g in got.values()): sys.exit('The runs measured different parts')
    columns = [c for c in COLUMNS if any(p[c[0]] is not None for g in got.values() for p in g)]; generated = any(c[0] == 'shown' for c in columns)
    counted = [p['stutters'] for g in got.values() for p in g]; calm = not any(counted) and None not in counted  # a column of zeros says less than a sentence
    if calm: columns = [c for c in columns if c[0] != 'stutters']
    for n, g in got.items():
        if generated and of[n]['Frame generation'] == 'off': [p.update(shown='off') for p in g]
    head = [whole('Base FPS' if k == 'fps' and generated else t) for k, t, _ in columns]; form = lambda how, v: '?' if v is None else v if v == 'off' else how(v) if callable(how) else how.format(v); row = lambda p: [whole(form(how, p[k])) for k, _, how in columns]
    dates = sorted(f.pop('Played (GMT)') for f in of.values()); differ = [k for k in first if len({f[k] for f in of.values()}) > 1]
    sheet = lambda head, body, words: [l if i != 1 else '|' + '---|' * words + '---:|' * (len(head) - words) for i, l in enumerate(report.rows(head, body))]  # words to the left, numbers to the right
    o = [f'### Tequila benchmark: {cell(first["Scene"])}', '']
    if many:
        o += [*sheet(['Run', *differ, *head], [[n, *(of[n][k] or '?' for k in differ), *row(got[n][-1])] for n in names], 1 + len(differ)), '', '**Part by part**', '', *sheet(['Part', 'Run', *head], [[p, n, *row(got[n][i])] for i, p in enumerate(parts[:-1]) for n in names], 2)]
    else: o += report.rows(['Part', *head], [[(f'**{p["name"]}**' if p['name'] == 'overall' else p['name']), *row(p)] for p in got[names[0]]])
    o += ['', ('Base FPS are the frames the game renders. FG FPS are with frame generation: those and the generated ones.' if generated else 'FPS are frames the game rendered, without generated ones.') + ' P90, P95 and P99: so many of 100 frames took no longer.'
          + (f' {"No frame stuttered: none took" if calm else "A stutter is a frame that took"} at least {frames.TWICE} times the usual time around it, and {frames.MORE} ms more.' if calm or any(c[0] == 'stutters' for c in columns) else '') + (' GPU, VRAM, CPU and RAM are what the game used by itself, as Windows counts it.' if any(c[0] in ('gpu', 'cpu', 'vram', 'ram') for c in columns) else '')]
    where = [(p, w) for p in parts[:-1] if (w := place(first['Scene'], p))]
    o += ['', '**Record**' + (' (the same in all runs)' if many else ''), '', '| | |', '|---|---|', *([] if many else [f'| Run | {cell(names[0])} |']), f'| Played (GMT) | {" to ".join(dict.fromkeys((dates[0], dates[-1])))} |', *(l for k, v in first.items() if v and k not in differ for l in (f'| {k} | {cell(v)} |', *((f'| Place: {p} | {w} |' for p, w in where) if k == 'Scene' else ())))]
    warned = [(n, re.sub(r' \([^()]*\.exe[^()]*\)', '', w)) for n in names for w in told(n)]  # (which programs somebody has open is nobody's business)
    if warned: o += ['', '**Warnings**', '', *(f'- {n + ": " if many else ""}{cell(w)}' for n, w in warned)]
    return o


def told(name):
    """The warnings of a run, without the paths of its options."""
    try: warned = json.loads((compare.find(name).parent/'result.json').read_text(encoding='utf-8')).get('warnings', [])
    except (OSError, ValueError): return []
    config = report.config(name)
    for v in sorted((kv.partition('=')[2] for what in ('ini', 'set') for kv in config.get(what, [])), key=len, reverse=True):
        if last(v) != v: warned = [w.replace(v, last(v)) for w in warned]
    return [re.sub(r'(?<!\w)[A-Za-z]:[\\/]+[^\s,;"]+', lambda m: last(m[0].rstrip(':.')), w) for w in warned]


def counts(folder):
    """Whether a run ended well and is still said to."""
    try: return bool(json.loads((folder/'result.json').read_text(encoding='utf-8')).get('valid')) and not (folder/'invalid').exists()
    except (OSError, ValueError): return False


def chosen(given):
    """The names of the runs somebody asked for: also by a file of benchmark/run, in other capitals, or as `quality-*`, which Windows does not resolve."""
    there = {d.name.lower(): d.name for d in (tools.DATA/'play').glob('*')}; out = []
    for n in map(str.strip, given):
        if re.search(r'[*?]', n):
            found = sorted(d for low, d in there.items() if fnmatch.fnmatchcase(low, n.lower()) and counts(tools.DATA/'play'/d)); out += [d for d in found if d not in out]
            if not found: sys.exit(f'No run that counts is called {n}')
            continue
        if Path(n).suffix in ('.log', '.md') and n.lower() not in there: n = Path(n).stem
        out.append(there.get(n.lower(), n))
    return out


def newest():
    """The name of the last run that counts."""
    for d in sorted((d for d in (tools.DATA/'play').glob('*') if (d/'result.json').is_file()), key=lambda d: (d/'result.json').stat().st_mtime, reverse=True):
        if counts(d): return d.name
    sys.exit('There is no run that counts yet')


def copy(text):
    """Into the clipboard. False if Windows does not take it."""
    try: return not subprocess.run(['clip'], input=text.encode('utf-16-le'), capture_output=True, timeout=20).returncode
    except (OSError, subprocess.TimeoutExpired): return False


def main():
    p = argparse.ArgumentParser(allow_abbrev=False, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('runs', nargs='*'); p.add_argument('--copy', action='store_true'); p.add_argument('--out')
    if sys.stdout.encoding.lower() not in ('utf-8', 'utf8'): sys.stdout.reconfigure(encoding='ascii', errors='xmlcharrefreplace')  # into a file or a pipe Windows mixes up two code pages; `&#160;` is the same in Markdown
    a = p.parse_args(); names = chosen(a.runs) or [newest()]
    if a.out and Path(a.out).is_file() and (old := Path(a.out).read_bytes()) and b'### Tequila benchmark' not in old[:40]: sys.exit(f'--out {a.out}: there is another file already, and it is not such a result. Nothing was written')
    text = '\n'.join(lines(names)) + '\n'; print(text, end='')
    bad = report.unfit(text); note = lambda s: print(s, file=sys.stderr)
    if bad: note('\nLook at this before you publish it: ' + '; '.join(f'line {n}, {what}' for n, what in bad))
    if a.out:
        try: Path(a.out).write_text(text, encoding='utf-8', newline='\n')
        except OSError as why: sys.exit(f'--out {a.out}: {why.strerror}')
        note(f'\nSaved to: {tools.short(a.out)}')
    if a.copy: note('\nCopied to the clipboard.') if copy(text) else sys.exit('\nWindows did not take it into the clipboard: copy it from above')


if __name__ == '__main__': main()
