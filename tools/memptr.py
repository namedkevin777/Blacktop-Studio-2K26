"""Read-only: find UTF-16 strings in the game and then find 8-byte pointers to them.

Usage: python -I memptr.py <text>
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from memscan import find_pid, open_proc, scan, read, regions

if __name__ == '__main__':
    sys.stdout.reconfigure(errors='replace')
    h = open_proc(find_pid())
    s = sys.argv[1].encode('utf-16le') + b'\0\0'
    addrs = [a for a, _ in scan(h, [s])[s]]
    print('strings:', [hex(a) for a in addrs])
    ptrs = [struct.pack('<Q', a) for a in addrs]
    res = scan(h, ptrs)
    for a, p in zip(addrs, ptrs):
        print(f'\n-> 0x{a:x}: {len(res[p])} ponteiros')
        for pa, typ in res[p][:6]:
            ctx = read(h, pa - 32, 96) or b''
            print(f'   0x{pa:x}  {ctx.hex(" ", 8)}')
