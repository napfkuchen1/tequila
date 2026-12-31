"""play.py <run> <build folder> <scene> [--ini k=v ...] [--set K=V ...] [--minutes N] [--overlay off|small|full]
Plays a scene in a COPY of the player's save, with controller input by LARP_INPUT_SCRIPT. The player's data is only read."""
import argparse, ctypes, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
sys.argv, args = sys.argv[:1], sys.argv[1:]; sys.path.insert(0, str(Path(__file__).resolve().parent))
p = argparse.ArgumentParser(); p.add_argument('run'); p.add_argument('build'); p.add_argument('scene')
p.add_argument('--ini', action='append', default=[]); p.add_argument('--set', action='append', default=[]); p.add_argument('--record', type=float, default=0); p.add_argument('--minutes', type=float, default=15); p.add_argument('--record-at', default=''); p.add_argument('--burst', type=int, default=0, help='so many frames in a row, whole, into the folder burst, from 1 s after a flight of the scene begins (motion.py)'); p.add_argument('--no-save', action='store_true'); p.add_argument('--saves', default='saves')
p.add_argument('--dumps', action='store_true', help='keep the lists and buffers the game writes beside every picture, 100 MB a part'); p.add_argument('--overlay', choices=('off', 'small', 'full'), default='small', help='the display of fps, frame time and load over the picture'); p.add_argument('--resolution', default='2560x1440')
a = p.parse_args(args)
import tools
here = tools.BENCH; S = tools.DATA; teq = tools.tequila(); game = tools.game(); SMI, PM, FF = tools.nvidia_smi(), tools.presentmon(), tools.ffmpeg()
if a.record and not FF: sys.exit('--record needs ffmpeg: put it into the PATH or write `ffmpeg = PATH` into benchmark.ini')
shaders = S/a.build/'shader-replace'  # they belong to the version of the build
if not shaders.is_dir(): shaders = teq/'shader-replace'
backup = None if a.no_save else tools.save()
if not backup: print('No save: the game starts without one')
def running():
    t = subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True, errors='replace').stdout.lower()
    return 'tequila' in t or 'game_scarlett' in t
for _ in range(30):  # one that was just ended may take a while to go
    if not running(): break
    time.sleep(1)
else: sys.exit('a tequila is running; not started')
out = S/'play'/a.run
if out.exists(): sys.exit(f'{out} exists')
title = out/'data'/tools.TITLE; title.mkdir(parents=True)
if backup: shutil.copytree(backup/a.saves, title/'saves')
else: (title/'saves').mkdir()
# the same settings on every PC, not those of the player
shutil.copytree(here/'settings'/'storage', title/'storage'); shutil.copy2(here/'settings'/'settings.ini', title)
ini = (title/'settings.ini').read_text().splitlines()
for kv in ['frame_rate=60', 'motion_blur=off', 'depth_of_field=off', 'skip_intro=on'] + a.ini:
    k, v = kv.split('=', 1); i = next((i for i, l in enumerate(ini) if re.match(rf'\s*{re.escape(k)}\s*=', l)), None)
    if i is None: ini.insert(0, f'{k} = {v}')
    else: ini[i] = f'{k} = {v}'
(title/'settings.ini').write_text('\n'.join(ini) + '\n')
pad = out/'pad.txt'; pad.write_text('# steps are appended while the scene runs\n')
shots = out/'shots'; shots.mkdir(); mods = out/'mods'; mods.mkdir()
e = dict(os.environ)
for k in [k for k in e if k.startswith('LARP_')]: del e[k]
e |= dict(LARP_DATA_DIR=str(out/'data'), LARP_CACHE_DIR=str(S/'cache'), LARP_MODS_DIR=str(mods), LARP_DLSS_PATH=str(teq/'dlss'), LARP_FSR_PATH=str(teq/'fsr'),
    LARP_XESS_PATH=str(teq/'xess'), LARP_DLSS_INT8_DIR=str(teq/'dlss-int8'), LARP_LOG='info', NO_COLOR='1', LARP_RT='hardware', LARP_MIP_BIAS='stable', LARP_ENGINE='native',
    LARP_RESOLUTION=a.resolution, LARP_SUBRENDER_WORKERS='auto', LARP_LAZY_PIPELINES='0', LARP_PERF_OVERLAY={'off': '0', 'small': 'mini', 'full': '1'}[a.overlay], LARP_WEATHER_FIX='1', LARP_DS_SPEAKER='0',
    LARP_STREAMLINE_DIR=str(teq/'streamline'), LARP_MFG_UNLOCKER=str(teq/'mfg'/'MFGUnlocker.dll'), LARP_SHADER_REPLACE=str(shaders),
    LARP_SKIP_START='1', LARP_SCENE=str(Path(a.scene).resolve()), LARP_SCENE_SHOTS=str(shots), LARP_SCENE_END='quit', LARP_SCENE_CURTAIN='1', LARP_INPUT_SCRIPT=str(pad), LARP_NO_PADS='1')
if a.burst: e |= dict(LARP_CAPTURE=str(out/'burst'), LARP_CAPTURE_FULLRES='1', LARP_CAPTURE_FRAMES=str(a.burst))
e |= dict(kv.split('=', 1) for kv in a.set)
from importlib import util
u = ctypes.windll.user32; from ctypes import wintypes as w
def window(pid_root):
    found = []
    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def each(h, _):
        pid = w.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if u.IsWindowVisible(h):
            q = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid.value)
            if q:
                b = ctypes.create_unicode_buffer(600); n = w.DWORD(600); ctypes.windll.kernel32.QueryFullProcessImageNameW(q, 0, b, ctypes.byref(n)); ctypes.windll.kernel32.CloseHandle(q)
                if b.value.lower().endswith('\\native\\tequila.exe'):
                    r = w.RECT(); u.GetClientRect(h, ctypes.byref(r)); found.append((r.right*r.bottom, h))
        return True
    u.EnumWindows(each, 0); return max(found)[1] if found else None
def game_pid():
    h = window(0); p = w.DWORD()
    if h: u.GetWindowThreadProcessId(h, ctypes.byref(p))
    return p.value
def front(raise_it):
    h = window(0)
    if not h: return None
    if raise_it and u.GetForegroundWindow() != h:
        u.keybd_event(0x12, 0, 0, 0); u.SetForegroundWindow(h); u.keybd_event(0x12, 0, 2, 0); time.sleep(.3)
    return u.GetForegroundWindow() == h
def driver_events(since):
    ms = int((time.time() - since) * 1000)
    q = f"*[System[Provider[@Name='nvlddmkm' or @Name='Display'] and TimeCreated[timediff(@SystemTime) <= {ms}]]]"
    return subprocess.run(['wevtutil', 'qe', 'System', f'/q:{q}', '/c:5', '/f:text'], capture_output=True, text=True, errors='replace').stdout.strip()
from PIL import ImageGrab, ImageStat
import hw
def screen_light():
    # what the primary monitor really shows (the game's own shots are taken before the picture is presented)
    im = ImageGrab.grab().convert('RGB')
    if not (shots/'screen.jpg').exists(): im.save(shots/'screen.jpg', quality=92)  # one as the player sees it, with the display
    return max(ImageStat.Stat(im.resize((320, 180))).stddev)
WALK = ['+0s stick l 0 1', '+0.5s down A', '+3s stick r 0.5 0', '+4s stick r 0 0', '+7s stick r -0.5 0', '+8s stick r 0 0', '+11s up A', '+11s stick l 0 0']
MENU = ['+0.5s press MENU', '+4s press A', '+7s press B', '+8.5s press B', '+10s press B']
def main_monitor():
    # the game is on the main monitor (its corner is 0,0); the others show the player's own things
    from ctypes import wintypes as w
    at = []; P = ctypes.WINFUNCTYPE(ctypes.c_int, w.HMONITOR, w.HDC, ctypes.POINTER(w.RECT), w.LPARAM)
    ctypes.windll.user32.EnumDisplayMonitors(None, None, P(lambda h, d, r, l: at.append((r[0].left, r[0].top)) or 1), 0)
    return at.index((0, 0))
def record(name):
    # every picture the screen gets, generated ones too, with its time
    global rec; rec = subprocess.Popen([FF, '-hide_banner', '-y', '-f', 'lavfi', '-i', f'gfxcapture=monitor_idx={main_monitor()}:capture_cursor=0:capture_border=0:max_framerate=240', '-t', str(a.record), '-fps_mode', 'passthrough', 
        '-c:v', 'hevc_nvenc', '-preset', 'p2', '-rc', 'constqp', '-qp', '14', str(out/f'{name}.mkv')], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open(out/'ffmpeg.log', 'a'))
rec = None; armed = False; burst_at = 0
t0 = time.time(); exe = S/a.build/'tequila.exe'
cmd = [str(exe), 'run', '--execute', '--console', 'series-s', str(game)]
rtss = 'rtss.exe' in subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True, errors='replace').stdout.lower()
(out/'config.json').write_text(json.dumps(dict(cmd=cmd, rtss=rtss, overlay=a.overlay, tequila=str(teq), ini=a.ini, set=a.set, scene=a.scene, start=time.strftime('%FT%T'), save=str(backup/a.saves) if backup else 'none'), indent=1))
proc = subprocess.Popen(cmd, env=e, stdout=open(out/'outer.log', 'w'), stderr=subprocess.STDOUT)
smi = SMI and subprocess.Popen([SMI, '--query-gpu=timestamp,memory.used,utilization.gpu,clocks.gr,clocks.mem,temperature.gpu,power.draw,clocks_throttle_reasons.active,pcie.link.gen.current', '--format=csv,noheader,nounits', '-l', '1'], stdout=open(out/'gpu.csv', 'w'))
pm = PM and subprocess.Popen([PM, '--output_file', str(out/'pm.csv'), '--session_name', 'teqbench', '--stop_existing_session', '--no_console_stats', '--date_time', '--exclude', 'dwm.exe', '--timed', '900', '--terminate_after_timed'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
hw_stop = hw.start(out/'hw.csv', game_pid)
import ab; ab_stop = ab.start(out/'ab.csv')
log = title/'logs'/'tequila-native.log'; done = 0; seen_front = 0; lost = 0; last_ev = t0; why = 'ended by itself'; measuring = False; up = None; last_look = 0; dark = 0; looks = []
while proc.poll() is None:
    time.sleep(.02 if a.burst else .2); now = time.time()
    if burst_at and now >= burst_at: (out/'burst'/'now').touch(); burst_at = 0
    f = front(seen_front < 40)
    if f: seen_front += .2
    elif f is False: lost += .2
    if now - t0 > a.minutes * 60: why = 'time is up'; break
    if measuring and f and now - last_look > 10:
        last_look = now; v = screen_light(); looks.append(v); dark = dark + 1 if v < 3 else 0
        if dark >= 3: why = 'SCREEN BLACK for three looks'; break
    if up and now - up > 40: why = 'HANG: the title has said nothing for 40 s'; break
    if now - last_ev > 15:
        last_ev = now; ev = driver_events(t0)
        if ev: why = 'GPU DRIVER EVENT\n' + ev; break
    try:
        with open(log, 'rb') as fh: fh.seek(done); new = fh.read()
    except OSError: continue
    new = new[:new.rfind(b'\n') + 1]; done += len(new)
    if new and (up or b'scene: the world is up' in new): up = now
    for l in new.decode('utf-8', 'replace').splitlines():
        if 'scene:' in l or 'input script' in l: print(f'{now - t0:6.0f}s', l.split('INFO ')[-1][:200], flush=True)
        if 'scene: not run: ' in l: subprocess.run(['taskkill', '/t', '/f', '/pid', str(proc.pid)], capture_output=True)  # it would stand there for ever
        if 'scene: measure ' in l: measuring = True
        if a.burst and 'scene: a flight begins' in l:
            burst_at = now + 1
            if a.record and (z := re.search(r'a flight begins at (\S+?),', l)): record(z[1])
        # (from the moment the part's traffic sets off, not when its measuring is over)
        if a.record_at and f'scene: go {a.record_at}: there' in l: armed = True
        if a.record and armed and re.search(r'the player looks on|scene: drive Some|scene: zone ', l): record(a.record_at); armed = False; a.record_at = ''
        if re.search(r'scene: measure \S+-stand: ', l):
            with open(pad, 'a') as fh: fh.write('\n'.join(WALK) + '\n')
            if a.record: record(re.search(r'measure (.+?)-stand', l)[1])
        # (The next stop has the menu if the scene has a MENU part for it: opened once the walk is over.)
        w2 = re.search(r'scene: measure (\S+)-walk: ', l)
        if w2 and f'measure {w2[1]}-MENU' in Path(a.scene).read_text():
            with open(pad, 'a') as fh: fh.write('\n'.join(MENU) + '\n')
if proc.poll() is None:
    subprocess.run(['taskkill', '/t', '/f', '/pid', str(proc.pid)], capture_output=True)
rec and rec.poll() is None and rec.terminate()
smi and smi.terminate(); hw_stop.set(); ab_stop and ab_stop.set(); PM and subprocess.run([PM, '--session_name', 'teqbench', '--terminate_existing_session'], capture_output=True); time.sleep(1)
if not a.dumps:
    for f in shots.iterdir():
        if re.search(r'-(targets\d*|buffers|list)\.(bmp|txt)$', f.name): f.unlink()
if not log.exists(): sys.exit('The game did not start:\n' + ''.join(open(out/'outer.log', encoding='utf-8', errors='replace').readlines()[-6:]))
gen = sum('generated' in l and ' fps, ' in l for l in open(log, encoding='utf-8', errors='replace'))
print(f'screen looks {len(looks)}, black {sum(v < 3 for v in looks)}, least contrast {min(looks, default=-1):.1f} | lines with generated frames {gen}')
print('END:', why, '| exit', proc.wait(), f'| {time.time() - t0:.0f} s | window in front {seen_front:.0f}+ s, not in front {lost:.0f} s | driver events:', driver_events(t0) or 'none')
