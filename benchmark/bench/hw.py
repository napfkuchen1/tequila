"""Hardware samples once a second beside a run: CPU (all threads, busiest thread), RAM, the game's own memory. The card's values come from nvidia-smi (gpu.csv)."""
import ctypes,csv,os,struct,threading,time
from ctypes import wintypes as w
class MS(ctypes.Structure):
    _fields_=[('n',w.DWORD),('load',w.DWORD)]+[(k,ctypes.c_uint64) for k in('phys','physfree','commit','commitfree','v','vf','x')]
class PM(ctypes.Structure):
    _fields_=[('cb',w.DWORD),('faults',w.DWORD)]+[(k,ctypes.c_size_t) for k in('peak','ws','a','b','c','d','pf','ppf','private')]
class CPU(ctypes.Structure):
    _fields_=[(k,ctypes.c_int64) for k in('idle','kernel','user','dpc','irq')]+[('n',w.ULONG)]
k=ctypes.windll.kernel32; k.OpenProcess.restype=w.HANDLE; k.K32GetProcessMemoryInfo.argtypes=[w.HANDLE,ctypes.c_void_p,w.DWORD]; k.CloseHandle.argtypes=[w.HANDLE]
def cores():
    a=(CPU*64)(); n=w.ULONG(); ctypes.windll.ntdll.NtQuerySystemInformation(8,a,ctypes.sizeof(a),ctypes.byref(n)); return [(c.idle,c.kernel+c.user) for c in a[:n.value//ctypes.sizeof(CPU)]]
def processes():
    """{pid: (name, parent, processor time so far in 100 ns)} of everything that runs, from one question to Windows."""
    size=1<<20; n=w.ULONG()
    while True:
        b=ctypes.create_string_buffer(size); r=ctypes.windll.ntdll.NtQuerySystemInformation(5,b,size,ctypes.byref(n))&0xffffffff
        if r!=0xc0000004 or size>1<<26: break  # STATUS_INFO_LENGTH_MISMATCH: more room
        size*=2
    out={}; at=0
    while not r:
        step,=struct.unpack_from('<I',b,at); user,kernel,long=struct.unpack_from('<qqH',b,at+40); text,=struct.unpack_from('<Q',b,at+64); me,parent=struct.unpack_from('<QQ',b,at+80)
        out[me]=(ctypes.wstring_at(text,long//2) if text else '',parent,user+kernel)
        if not step: break
        at+=step
    return out
LEAST=3  # percent of the processor; less than that is how exactly Windows counts
def others(before,now,mine,share):
    """What programs that do not belong to the benchmark used between two looks: [(percent of the whole processor, name)], most first. `share`: 100 ns of all threads."""
    ours={mine}; more=True
    while more: more={p for p,(_,parent,_) in now.items() if parent in ours and p not in ours}; ours|=more
    use={}; seen=0
    for p,(name,_,t) in now.items():
        was=before.get(p,('',0,0)); t-=was[2] if was[0]==name and was[2]<=t else 0  # (one that began since the last look used all of it since then)
        seen+=t if p else 0
        if p in (0,4) or p in ours or name.lower()=='dwm.exe': continue  # (idle, Windows itself, and what puts the picture on the screen)
        use[name]=use.get(name,0)+100*t/share
    if 0 in now and 0 in before:  # what began and ended between two looks is in no list (a compiler starts hundreds of those): it is what is left
        left=100*(share-(now[0][2]-before[0][2])-seen)/share
        if left>LEAST: use['short-lived programs']=left
    return sorted(((v,n) for n,v in use.items()),reverse=True)
def sampler(path,pid,stop):
    beside=open(os.path.join(os.path.dirname(path),'others.csv'),'w',newline='',encoding='utf-8'); names=csv.writer(beside); names.writerow(['t','cpu','most','cpu_most']); seen,when=processes(),time.perf_counter()
    with open(path,'w',newline='') as f:
        o=csv.writer(f); o.writerow(['t','cpu','cpu_max_thread','ram_used_mib','commit_mib','game_ws_mib','game_private_mib']); last=cores()
        while not stop.wait(1):
            there,at=processes(),time.perf_counter(); o2=others(seen,there,os.getpid(),(at-when)*1e7*(os.cpu_count() or 1)); seen,when=there,at
            names.writerow([f'{time.time():.1f}',f'{sum(v for v,_ in o2):.1f}',*((o2[0][1],f'{o2[0][0]:.1f}') if o2 else ('',0))]); beside.flush()
            now=cores(); u=[100*(1-(b[0]-a[0])/max(1,b[1]-a[1])) for a,b in zip(last,now)]; last=now
            m=MS(); m.n=ctypes.sizeof(m); k.GlobalMemoryStatusEx(ctypes.byref(m)); g=PM(); g.cb=ctypes.sizeof(g); p=pid()
            if p:
                h=k.OpenProcess(0x1000,False,p)
                if h: k.K32GetProcessMemoryInfo(h,ctypes.byref(g),g.cb); k.CloseHandle(h)
            o.writerow([f'{time.time():.1f}',f'{sum(u)/len(u):.1f}',f'{max(u):.1f}',(m.phys-m.physfree)>>20,(m.commit-m.commitfree)>>20,g.ws>>20,g.private>>20]); f.flush()
def start(path,pid):
    s=threading.Event(); threading.Thread(target=sampler,args=(path,pid,s),daemon=True).start(); return s
if __name__=='__main__':
    s=start('hw-test.csv',lambda:0); time.sleep(4); s.set(); print(open('hw-test.csv').read())
