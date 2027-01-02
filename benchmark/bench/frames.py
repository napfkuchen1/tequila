"""What the frames of a run say: from the time of every single frame, which the game keeps in shots/PART.frames.txt, or from its log alone for versions that do not.

All of it is of the frames the game rendered while a part was measured. Loading, the picture at the end of a part and the way to the next one are not in it."""
import bisect, math, re
from pathlib import Path
from tools import seconds
AROUND = 30  # frames before and after one, which say what was usual there
TWICE, MORE = 2, 8  # a stutter took this many times as long as usual, and this many ms longer: at 200 fps twice as long is nothing one sees
SCORE = re.compile(r'(?m)^(?:(\S+Z) )?.*scene: score (?!all:)([\w.-]+): (\d+) frames in ([\d.]+) s, ([\d.]+) fps, 1% low ([\d.]+)(?:, 0\.1% low ([\d.]+))?(?:.*?median ([\d.]+) ms)?(?:.*?99th percentile ([\d.]+) ms)?(?:.*?longest ([\d.]+) ms)?')
KEYS = ('fps', 'low', 'low01', 'p90', 'p95', 'p99', 'longest', 'median', 'stutters')


def cut(v, digits=1):
    """A number with its other decimals cut off, not rounded: 59.97 fps are 59.9 and not 60.0."""
    return f'{math.floor(v * 10 ** digits + 1e-6) / 10 ** digits:.{digits}f}'


def stutters(times):
    """How many frames took far longer than those around them. Slow all the time is no stutter, that is what the fps say.
    What three of four frames around did not exceed is usual: where every second or third one is long, in a steady rhythm, that is the rhythm and not hundreds of stutters."""
    n = len(times); wide = min(n, 2 * AROUND + 1); near = sorted(times[:wide]); at = 0; count = 0
    for i, ms in enumerate(times):
        while at < min(i - AROUND, n - wide): near.pop(bisect.bisect_left(near, times[at])); bisect.insort(near, times[at + wide]); at += 1
        usual = near[(len(near) - 1) * 3 // 4]; count += ms >= TWICE * usual and ms >= usual + MORE
    return count


def numbers(times):
    """Frames a second, of the slowest hundredth and thousandth, and the milliseconds 90, 95 and 99 of 100 frames did not take longer than."""
    up = sorted(times); n = len(up); slow = lambda part: (k := math.ceil(n / part)) * 1000 / sum(up[-k:]); within = lambda p: up[math.ceil(n * p / 100) - 1]
    return dict(fps=1000 * n / sum(up), low=slow(100), low01=slow(1000), p90=within(90), p95=within(95), p99=within(99), longest=up[-1], median=up[n - 1 - n // 2], stutters=stutters(times))


def kept(play, part, count, long):
    """The times the game kept of a part, in ms; None if there are none, or if they are not those the log speaks of."""
    try: times = [float(x) for x in (Path(play)/'shots'/f'{part}.frames.txt').read_text(encoding='utf-8').split()]
    except (OSError, ValueError): return None
    return times if len(times) == count and all(0 < t < 1e7 for t in times) and abs(sum(times) / 1000 - long) < .2 else None


def of(text, play=None):
    """[{name, end, count, seconds, times or None, and KEYS}] of the parts of a run by its log. What nobody knows is None."""
    out = []
    for m in SCORE.finditer(re.sub(r'\x1b\[[0-9;]*m', '', text)):
        num = lambda i: float(m[i]) if m[i] else None; count, long = int(m[3]), float(m[4]); times = kept(play, m[2], count, long) if play else None
        out.append(dict(name=m[2], end=seconds(m[1]) if m[1] else 0, count=count, seconds=sum(times) / 1000 if times else long, times=times) | (numbers(times) if times else dict(fps=num(5), low=num(6), low01=num(7), p90=None, p95=None, p99=num(9), longest=num(10), median=num(8), stutters=None)))
    return out


def overall(parts):
    """The parts together: all frames by all seconds, both lows averaged by time, the percentiles over all frames, the longest of all and the sum of the stutters."""
    long = sum(p['seconds'] for p in parts); by_time = lambda k: sum(p[k] * p['seconds'] for p in parts) / long if all(p[k] is not None for p in parts) else None
    all_ = [t for p in parts for t in p['times']] if all(p['times'] for p in parts) else None; n = numbers(all_) if all_ else dict.fromkeys(KEYS)
    worst = [p['longest'] for p in parts]; count = [p['stutters'] for p in parts]
    return n | dict(name='overall', seconds=long, count=sum(p['count'] for p in parts), fps=sum(p['count'] for p in parts) / long, low=by_time('low'), low01=by_time('low01'), longest=None if None in worst else max(worst), stutters=None if None in count else sum(count))
