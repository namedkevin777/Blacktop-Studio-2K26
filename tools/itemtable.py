"""NBA 2K26 clothing item table reader/patcher.

Files come from clothing_itemtable.iff (see iff_unpack.ps1):
  clothing_item_table.CasualsTable          name index: 24-byte records
      u32 key, u32 b, u32 c, u32 0, i64 relptr(name)  (name at rec+15+relptr)
  item_table.ConsolidatedClothingItems      definitions: 40-byte records
      u32 magic(0xBA9BBAFD), u32 key, u32 b, u32 c, u32 e, u32 f, u32 0,
      u32 n_parts, i64 relptr(parts)
"""
import struct

CAS_HDR = 0x40
CAS_REC = 24
ITM_HDR = 0x28
ITM_REC = 40


def cstr(b, o):
    return b[o:b.index(b'\0', o)].decode('latin1')


class Casuals:
    def __init__(self, path):
        self.b = open(path, 'rb').read()
        self.count = struct.unpack_from('<I', self.b, 0x18)[0]
        self.by_name = {}
        for i in range(self.count):
            o = CAS_HDR + i * CAS_REC
            key, bb, c, _, ptr = struct.unpack_from('<IIIIq', self.b, o)
            t = o + 15 + ptr
            if not (0 < t < len(self.b)):
                continue
            self.by_name[cstr(self.b, t)] = (key, bb, c)


class Items:
    def __init__(self, path):
        self.b = bytearray(open(path, 'rb').read())
        self.count = struct.unpack_from('<I', self.b, 0x1C)[0]
        self.by_key = {}
        for i in range(self.count):
            o = ITM_HDR + i * ITM_REC
            magic, key = struct.unpack_from('<II', self.b, o)
            if magic != 0xBA9BBAFD:
                break
            self.by_key[key] = o

    def rec(self, key):
        o = self.by_key[key]
        f = struct.unpack_from('<IIIIIIIIq', self.b, o)
        return o, f

    def parts_addr(self, key):
        o, f = self.rec(key)
        return o + 32 + f[8], f[7]
