"""Find which outfits (.CLOF) reference given clothing items.
Usage: python -I clof_find.py <CasualsTable> <clof_dir> <substring>
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blacktop_patch import casual_keys

cas, d, sub = sys.argv[1:4]
names = casual_keys(open(cas, 'rb').read())
want = {k: n for n, k in names.items() if sub in n}
print(len(want), 'items match', sub)
for root, _, fs in os.walk(d):
    for fn in fs:
        if not fn.endswith('.CLOF'):
            continue
        b = open(os.path.join(root, fn), 'rb').read()
        hits = {}
        for o in range(0, len(b) - 3, 4):
            k = struct.unpack_from('<I', b, o)[0]
            if k in want:
                hits.setdefault(want[k], []).append(hex(o))
        if hits:
            print('==', fn)
            for n, os_ in sorted(hits.items()):
                print('  ', n, os_[:6], len(os_))
