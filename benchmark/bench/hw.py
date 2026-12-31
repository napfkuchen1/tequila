"""Hardware samples once a second beside a run: CPU (all threads, busiest thread), RAM, the game's own memory. The card's values come from nvidia-smi (gpu.csv)."""
import ctypes,csv,threading,time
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
def sampler(path,pid,stop):
    with open(path,'w',newline='') as f:
        o=csv.writer(f); o.writerow(['t','cpu','cpu_max_thread','ram_used_mib','commit_mib','game_ws_mib','game_private_mib']); last=cores()
        while not stop.wait(1):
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
