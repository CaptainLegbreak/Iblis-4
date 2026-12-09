#!/usr/bin/env python3
"""Export Diablo IV power (.pow) script formulas. Standard library only.

  d4_pow.py POWER_DIR OUT_PREFIX [--grep REGEX]

POWER_DIR is an exported base/meta/Power folder (rustydemon-cli export --path base/meta/Power). Writes
OUT_PREFIX.json (every power: id, file, formulas) and OUT_PREFIX.csv (one row per formula).

Layout (client 3.3.0.74415; from Rusty Demon's pow_preview.rs and checked on the exported files):
  0x00  u32 0xDEADBEEF
  0x10  u32 power SNO id; the fixed structure starts here, and offsets below are relative to 0x10
  0xBB8 (u32 offset, u32 size) of the script formula array
  each 0x20-byte formula entry: +0x08 (u32 offset, u32 size) of the formula text,
                                +0x18 (u32 offset, u32 size) of its compiled bytecode
Formula i is the power's scaling factor SF_i. Formulas reference each other (SF_n), the per-level tables
(Table(n, sLevel)), upgrades (Mod.*) and affixes (Affix.*).
"""
import csv
import glob
import json
import os
import re
import struct
import sys

MAGIC = 0xDEADBEEF


def formulas(data):
    if len(data) < 0xBC0 or struct.unpack_from('<I', data, 0)[0] != MAGIC:
        return None
    off, size = struct.unpack_from('<II', data, 0xBB8)
    base = 0x10 + off
    if size == 0:
        return []
    if size % 0x20 or size > 1 << 20 or base + size > len(data):
        return None
    out = []
    for i in range(size // 0x20):
        e = base + i * 0x20
        toff, tsize = struct.unpack_from('<II', data, e + 8)
        text = data[0x10 + toff:0x10 + toff + tsize].split(b'\0')[0]
        out.append(text.decode('utf-8', 'replace'))
    return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    src, prefix = argv[0], argv[1]
    rx = re.compile(argv[3]) if len(argv) > 3 and argv[2] == '--grep' else None
    powers, bad = [], []
    for path in sorted(glob.glob(os.path.join(src, '*.pow'))):
        name = os.path.basename(path)[:-4]
        if rx and not rx.search(name):
            continue
        with open(path, 'rb') as f:
            data = f.read()
        fs = formulas(data)
        if fs is None:
            bad.append(name)
            continue
        powers.append({'name': name, 'id': struct.unpack_from('<I', data, 0x10)[0], 'formulas': fs})
    with open(prefix + '.json', 'w', encoding='utf-8') as f:
        json.dump(powers, f, ensure_ascii=False, indent=1)
    with open(prefix + '.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['power', 'power_id', 'sf', 'formula'])
        for p in powers:
            for i, t in enumerate(p['formulas']):
                w.writerow([p['name'], p['id'], f'SF_{i}', t])
    n = sum(len(p['formulas']) for p in powers)
    print(f'{len(powers)} powers, {n} formulas; {len(bad)} files not in the expected layout')
    if bad:
        print('  e.g. ' + ', '.join(bad[:8]))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
