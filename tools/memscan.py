"""Read-only memory search in the running NBA2K26.exe (no-EAC mode only).

Usage: python -I memscan.py <text> [<text> ...]
Prints every address where the UTF-16LE text appears, plus a little context.
"""
import ctypes, ctypes.wintypes as wt, sys

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
PROCESS_QUERY_INFORMATION, PROCESS_VM_READ = 0x400, 0x10
MEM_COMMIT, PAGE_GUARD, PAGE_NOACCESS = 0x1000, 0x100, 0x01
READABLE = {0x02, 0x04, 0x08, 0x20, 0x40, 0x80}


class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wt.DWORD), ('PartitionId', wt.WORD),
                ('RegionSize', ctypes.c_size_t), ('State', wt.DWORD),
                ('Protect', wt.DWORD), ('Type', wt.DWORD)]


k32.OpenProcess.restype = wt.HANDLE
k32.VirtualQueryEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]


def find_pid(name='NBA2K26.exe'):
    import subprocess
    out = subprocess.run(['tasklist', '/FI', f'IMAGENAME eq {name}', '/FO', 'CSV', '/NH'],
                         capture_output=True, text=True,
                         creationflags=0x08000000).stdout  # CREATE_NO_WINDOW
    for line in out.splitlines():
        parts = line.strip('"').split('","')
        if parts and parts[0].lower() == name.lower():
            return int(parts[1])
    raise SystemExit('O jogo nao esta aberto.')


def open_proc(pid, access=PROCESS_QUERY_INFORMATION | PROCESS_VM_READ):
    h = k32.OpenProcess(access, False, pid)
    if not h:
        raise SystemExit(f'OpenProcess falhou: {ctypes.get_last_error()}')
    return h


def regions(h):
    addr, mbi = 0, MBI()
    while k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        base, size = mbi.BaseAddress or 0, mbi.RegionSize
        if (mbi.State == MEM_COMMIT and (mbi.Protect & 0xff) in READABLE
                and not mbi.Protect & (PAGE_GUARD | 0x200 | 0x400)):  # guard / nocache / writecombine
            yield base, size, mbi.Type
        addr = base + size
        if addr >= 0x7FFFFFFFFFFF:
            break


def read(h, addr, size):
    buf = ctypes.create_string_buffer(size)
    n = ctypes.c_size_t()
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, size, ctypes.byref(n)):
        return None
    return buf.raw[:n.value]


def scan(h, needles, chunk=32 << 20, private_only=False):
    """All addresses of each needle. One pass over memory for all needles; reads into one
    reused buffer (no copies) and skips uncached / write-combined (GPU) memory."""
    hits = {n: [] for n in needles}
    buf = bytearray(chunk)
    cbuf = (ctypes.c_char * chunk).from_buffer(buf)
    n_read = ctypes.c_size_t()
    for base, size, typ in regions(h):
        if private_only and typ != 0x20000:  # MEM_PRIVATE (heap data, not exe/dll images)
            continue
        off = 0
        while off < size:
            sz = min(chunk, size - off)
            if k32.ReadProcessMemory(h, ctypes.c_void_p(base + off), cbuf, sz, ctypes.byref(n_read)):
                end = n_read.value
                for n in needles:
                    i = buf.find(n, 0, end)
                    while i != -1:
                        hits[n].append((base + off + i, typ))
                        i = buf.find(n, i + 2, end)
            off += sz
    return hits


if __name__ == '__main__':
    sys.stdout.reconfigure(errors='replace')
    pid = find_pid()
    h = open_proc(pid)
    needles = {t.encode('utf-16le') + b'\0\0': t for t in sys.argv[1:]}
    res = scan(h, list(needles))
    for n, lst in res.items():
        print(f'### {needles[n]}: {len(lst)}')
        for a, typ in lst[:20]:
            print(f'  0x{a:x}  type=0x{typ:x}')
