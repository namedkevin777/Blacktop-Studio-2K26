"""Change Blacktop outfits LIVE in the running game (no-EAC mode only).

The game keeps clothing_benchoutfits.CLOF in memory with the same layout as
the file, but with relptrs turned into absolute pointers. Each (top, bottom)
pair is an array of 2 pointers to UTF-16 strings. We allocate our own
strings in the game and repoint those arrays.

Usage: python -I mem_set.py <team_code e.g. 008_mem> <top> <bottom>
"""
import ctypes, json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from memscan import find_pid, open_proc, read, scan, k32, PROCESS_QUERY_INFORMATION, PROCESS_VM_READ
from mem_clof import locate
from clof import outfits, CONT, STR

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(HERE, 'work', 'outfits', 'clothing_localoutfits', 'clothing_benchoutfits.CLOF')
CORE_ORIG = os.path.join(HERE, 'work', 'outfits', 'clothing_localoutfits', 'clothing_coreoutfits.CLOF')
CACHE = os.path.join(HERE, 'work', 'mem_cache.json')
PROCESS_VM_WRITE, PROCESS_VM_OPERATION = 0x20, 0x8
MEM_COMMIT_RESERVE, PAGE_READWRITE = 0x3000, 0x04

k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_ulong, ctypes.c_ulong]
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                   ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]


def write(h, addr, data):
    n = ctypes.c_size_t()
    if not k32.WriteProcessMemory(h, ctypes.c_void_p(addr), data, len(data), ctypes.byref(n)) or n.value != len(data):
        raise OSError(f'WriteProcessMemory falhou em 0x{addr:x}: {ctypes.get_last_error()}')


def team_index(code):
    orig = open(ORIG, 'rb').read()
    hits = [i for i, o in enumerate(outfits(orig)) if '_' + code in ' '.join(str(x[4]) for x in o)]
    if len(hits) != 1:
        raise SystemExit(f'{code}: {len(hits)} outfits')
    return hits[0]


def pair_slots(h, base, idx):
    """Absolute addresses of the 2-pointer arrays of outfit idx (read from memory)."""
    node = base + 0x18 + 24 * idx
    hh, t, a, p = struct.unpack('<IIQQ', read(h, node, 24))
    if t != CONT:
        raise SystemExit(f'outfit {idx} nao e container (type 0x{t:x})')
    slots = []
    for k in range(a):
        ch, ct, ca, cp = struct.unpack('<IIQQ', read(h, p + 24 * k, 24))
        if ct == STR and ca in (2, 3):  # 3 = com peca por baixo; so trocamos as 2 primeiras
            slots.append(cp)
    return slots


def str_nodes(h, base, idx):
    """Absolute addresses of the STR nodes (2 or 3 pieces) of outfit idx."""
    node = base + 0x18 + 24 * idx
    hh, t, a, p = struct.unpack('<IIQQ', read(h, node, 24))
    if t != CONT:
        raise SystemExit(f'outfit {idx} nao e container (type 0x{t:x})')
    out = []
    for k in range(a):
        ch, ct, ca, cp = struct.unpack('<IIQQ', read(h, p + 24 * k, 24))
        if ct == STR and 2 <= ca <= 16:
            out.append(p + 24 * k)
    return out


def set_outfit(h, base, code, top, bottom):
    blob = b''
    offs = {}
    for s in (top, bottom):
        offs[s] = len(blob)
        blob += s.encode('utf-16le') + b'\0\0'
        blob += b'\0' * (-len(blob) % 8)
    mem = k32.VirtualAllocEx(h, None, 4096, MEM_COMMIT_RESERVE, PAGE_READWRITE)
    if not mem:
        raise OSError(f'VirtualAllocEx falhou: {ctypes.get_last_error()}')
    write(h, mem, blob)
    slots = pair_slots(h, base, team_index(code))
    for s in slots:
        write(h, s, struct.pack('<QQ', mem + offs[top], mem + offs[bottom]))
    return len(slots)


_base_cache = {}


def sigs():
    """Signature of each outfit file in memory: 'base' = bench (NBA teams), 'core' = core
    (Era/All-Time outfits and NPCs). The first outfit node (hash, type, count) is kept as is."""
    out = {'base': open(ORIG, 'rb').read()[0x18:0x28]}
    if os.path.exists(CORE_ORIG):
        out['core'] = open(CORE_ORIG, 'rb').read()[0x18:0x28]
    return out


def cached_ok(h, pid, c, sg):
    """Addresses from cache dict c that are still valid in this game session."""
    if c.get('pid') != pid:
        return {}
    return {k: c[k] for k in sg if c.get(k) is not None and read(h, c[k] + 0x18, 16) == sg[k]}


def get_bases(h, pid, need=('base',)):
    """Addresses of the loaded outfit files; cached per game session (pid). One memory pass for all."""
    sg = sigs()
    c = dict(_base_cache.get(pid) or {})
    if not c:
        try:
            c = json.load(open(CACHE))
        except (OSError, ValueError):
            c = {}
    ok = cached_ok(h, pid, c, sg)
    missing = [k for k in need if k in sg and k not in ok]
    if missing:
        hits = scan(h, [sg[k] for k in missing], private_only=True)
        for k in missing:
            bases = [a - 0x18 for a, _ in hits[sg[k]]]
            if len(bases) != 1:
                raise SystemExit(f'achei {len(bases)} copias das roupas ({k}) na memoria (preciso de 1)')
            ok[k] = bases[0]
        json.dump({'pid': pid, **ok}, open(CACHE, 'w'))
    _base_cache[pid] = {'pid': pid, **ok}
    return ok


def get_base(h, pid, orig=None):
    """Address of the loaded bench outfits (kept for older callers)."""
    return get_bases(h, pid)['base']


def warm():
    """Find (and cache) the addresses ahead of time, read-only. Returns True if ready."""
    pid = find_pid()
    h = open_proc(pid)
    try:
        get_bases(h, pid, ('base', 'core'))
        return True
    finally:
        k32.CloseHandle(h)


def core_index(hsh):
    core = open(CORE_ORIG, 'rb').read()
    n = struct.unpack_from('<Q', core, 0x10)[0]
    for i in range(n):
        if struct.unpack_from('<I', core, 0x18 + 24 * i)[0] == hsh:
            return i
    raise SystemExit(f'traje 0x{hsh:x} nao existe no coreoutfits')


def core_orig_lists(hsh):
    """Original string lists of a core outfit (from the file)."""
    from clof import rd, ustr
    core = open(CORE_ORIG, 'rb').read()
    i = core_index(hsh)
    h, t, a, r, tgt = rd(core, 0x18 + 24 * i)
    out = []
    for k in range(a):
        c = tgt + 24 * k
        _, _, ca, cr, ctgt = rd(core, c)
        vals = []
        for j in range(ca):
            p = ctgt + 8 * j
            q = struct.unpack_from('<q', core, p)[0]
            vals.append(ustr(core, p + q - 1) if q else '')
        out.append(vals)
    return out


def apply_core(h, base, spec):
    """spec: {outfit_hash: [pieces] or None}. Writes a fresh pointer list for each string list
    of those core outfits (None = the original pieces)."""
    want = []  # (child node address in memory, pieces)
    for hsh, pieces in spec.items():
        idx = core_index(hsh)
        hh, t, a, p = struct.unpack('<IIQQ', read(h, base + 0x18 + 24 * idx, 24))
        if hh != hsh:
            raise SystemExit(f'traje 0x{hsh:x} fora do lugar na memoria')
        origs = core_orig_lists(hsh)
        if len(origs) != a:
            raise SystemExit(f'traje 0x{hsh:x}: {a} listas na memoria, esperava {len(origs)}')
        for k in range(a):
            if len(origs[k]) < 2:
                continue
            want.append((p + 24 * k, list(pieces) if pieces else origs[k]))
    if not want:
        return 0
    blob, offs = b'', {}
    for _, ps in want:
        for s in ps:
            if s not in offs:
                offs[s] = len(blob)
                blob += s.encode('utf-16le') + b'\0\0'
                blob += b'\0' * (-len(blob) % 8)
    arrays = []
    for _, ps in want:
        arrays.append(len(blob))
        blob += b'\0' * (8 * len(ps))
    mem = k32.VirtualAllocEx(h, None, max(len(blob), 16), MEM_COMMIT_RESERVE, PAGE_READWRITE)
    if not mem:
        raise OSError(f'VirtualAllocEx falhou: {ctypes.get_last_error()}')
    blob = bytearray(blob)
    for (_, ps), arr in zip(want, arrays):
        for i, s in enumerate(ps):
            struct.pack_into('<Q', blob, arr + 8 * i, mem + offs[s])
    write(h, mem, bytes(blob))
    for (node, ps), arr in zip(want, arrays):
        write(h, node + 8, struct.pack('<QQ', len(ps), mem + arr))
    return len(spec)


def apply_live(spec, core=None):
    """spec: {team_code: (top, bottom) or None}. None = original clothes.
    core: {coreoutfits hash: pieces or None} for the Era/All-Time outfits.
    Returns number of teams changed. Raises SystemExit/OSError with a message."""
    orig = open(ORIG, 'rb').read()
    outs = outfits(orig)
    pid = find_pid()
    h = open_proc(pid, PROCESS_QUERY_INFORMATION | PROCESS_VM_READ | PROCESS_VM_WRITE | PROCESS_VM_OPERATION)
    try:
        bases = get_bases(h, pid)
        # clássicos: só procura o coreoutfits se algum traje foi escolhido; para voltar ao
        # original basta o endereço já conhecido (se nunca mexemos, o jogo já está original)
        use_core = bool(core) and (any(core.values()) or 'core' in bases)
        if use_core:
            bases = get_bases(h, pid, ('base', 'core'))
        base = bases['base']
        n_core = apply_core(h, bases['core'], core) if use_core else 0

        # what each slot of each team should point to
        want = {}
        for code, pair in spec.items():
            idx = team_index(code)
            orig_pairs = [v.split(' / ') for d, o, hh, t, v in outs[idx][1:] if t == STR]
            want[code] = (idx, [pair if pair else tuple(p) for p in orig_pairs])

        blob, offs = b'', {}
        for idx, pairs in want.values():
            for p in pairs:
                for s in p:
                    if s not in offs:
                        offs[s] = len(blob)
                        blob += s.encode('utf-16le') + b'\0\0'
                        blob += b'\0' * (-len(blob) % 8)
        # cada combinacao ganha uma lista nova de 2 ou 3 ponteiros (3 = com peca por baixo)
        arrays = []
        for idx, pairs in want.values():
            for p in pairs:
                arrays.append(len(blob))
                blob += b'\0' * (8 * len(p))
        mem = k32.VirtualAllocEx(h, None, max(len(blob), 16), MEM_COMMIT_RESERVE, PAGE_READWRITE)
        if not mem:
            raise OSError(f'VirtualAllocEx falhou: {ctypes.get_last_error()}')
        blob = bytearray(blob)
        k = 0
        for idx, pairs in want.values():
            for p in pairs:
                for i, s in enumerate(p):
                    struct.pack_into('<Q', blob, arrays[k] + 8 * i, mem + offs[s])
                k += 1
        write(h, mem, bytes(blob))
        k = 0
        for code, (idx, pairs) in want.items():
            nodes = str_nodes(h, base, idx)
            if len(nodes) != len(pairs):
                raise SystemExit(f'{code}: {len(nodes)} combinacoes na memoria, esperava {len(pairs)}')
            for node, p in zip(nodes, pairs):
                # quantidade de pecas e ponteiro para a lista (absoluto na memoria)
                write(h, node + 8, struct.pack('<QQ', len(p), mem + arrays[k]))
                k += 1
        return len(want) + n_core
    finally:
        k32.CloseHandle(h)


if __name__ == '__main__':
    code, top, bottom = sys.argv[1:4]
    pid = find_pid()
    h = open_proc(pid, PROCESS_QUERY_INFORMATION | PROCESS_VM_READ | PROCESS_VM_WRITE | PROCESS_VM_OPERATION)
    from mem_clof import installed_clof
    bases = locate(h, installed_clof())
    if len(bases) != 1:
        raise SystemExit(f'achei {len(bases)} copias do arquivo de roupas na memoria (preciso de 1)')
    n = set_outfit(h, bases[0], code, top, bottom)
    print(f'OK {code}: {n} combinacoes trocadas para {top} / {bottom}')
