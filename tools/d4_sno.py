#!/usr/bin/env python3
"""Read Diablo IV SNO meta files (0xDEADBEEF) into JSON, using d4data's type definitions.

A Python port of the reader in d4data's parse.js (MIT, (c) 2023 blizzhackers; the
DiabloTools fork keeps definitions.json current: 3.3.0.74415 as of 2026-12-01).
It uses definitions.json and CoreTOC.dat as data only and runs no downloaded code.

Usage:
  d4_sno.py --defs <d4data dir> --toc <base/CoreTOC.dat> FILE_OR_DIR... [-o OUTDIR]

Each input file X.ext becomes OUTDIR/<group>/X.ext.json (stdout when no -o and one file).
"""
import argparse, json, os, struct, sys

DT = {  # basic type hashes used for alignment and special cases
    'POLY': 1683664497, 'FORMULA': 2450313795, 'VARARRAY': 3244749660, 'TAGMAP': 3493213809,
    'CSTRING': 3846829457, 'CHARARRAY': 2175310548, 'FIXEDARRAY': 2388214534, 'OPTIONAL': 3121633597,
    'SNO_NAME': 3339108615, 'RANGE': 3877855748, 'BINDABLE': 322094989, 'NULL': 1028442418,
}
POLY_BASE = 0x5d4bac71


def h32(s, mask=0xFFFFFFFF):
    v = 0
    for ch in s:
        v = (v * 33 + ord(ch)) & 0xFFFFFFFF
    return v & mask


class Reader:
    def __init__(self, defs_dir, toc_path=None):
        self.defs = {int(k): v for k, v in json.load(open(os.path.join(defs_dir, 'definitions.json'))).items()}
        self.field_names = {f['hash']: f['name'] for t in self.defs.values() for f in (t.get('fields') or [])}
        attrs = json.load(open(os.path.join(defs_dir, 'attributeList.json')))
        self.attrs = {v['eAttrib']: v for v in (attrs.values() if isinstance(attrs, dict) else attrs)}
        self.groups = json.load(open(os.path.join(defs_dir, 'json', 'snoGroups.json')))
        self.file_info = json.load(open(os.path.join(defs_dir, 'json', 'snoFileInfo.json')))
        self.toc, self.format_hashes = {}, {}
        if toc_path:
            self._read_toc(open(toc_path, 'rb').read())
        self.type_for_format = {}
        special = {6: 'AnimationDefinition', 7: 'Animation2DDefinition', 46: 'UIDialogDefinition', 150: 'UIModalDefinition'}
        for g, (gname, _ext) in self.file_info.items():
            fh = self.format_hashes.get(int(g))
            th = h32(special.get(int(g), gname + 'Definition'))
            if fh and th in self.defs:
                self.type_for_format[fh] = th
        # without a TOC, still map definitions that carry their own dwFormatHash
        for th, t in self.defs.items():
            if t.get('dwFormatHash'):
                self.type_for_format.setdefault(t['dwFormatHash'], th)

    def _read_toc(self, b):
        off, new = 4, False
        n = struct.unpack_from('<I', b, 0)[0]
        if n == 0xbcde6611:
            new, off = True, 8
            n = struct.unpack_from('<I', b, 4)[0]
        counts = struct.unpack_from('<%dI' % n, b, off)
        offs = struct.unpack_from('<%dI' % n, b, off + 4 * n)
        fmts = struct.unpack_from('<%dI' % n, b, off + 12 * n)
        start = (12 if new else 8) + (16 if new else 12) * n
        for c in range(1, n):
            self.format_hashes[c] = fmts[c]
        for c in range(n):
            base = start + offs[c]
            for i in range(counts[c]):
                g, sid, pn = struct.unpack_from('<iii', b, base + 12 * i)
                p = pn + base + 12 * counts[c]
                e = b.find(b'\0', p, p + 256)
                self.toc[sid] = (b[p:e if e >= 0 else p + 256].decode('utf-8', 'replace').strip(), g)

    # --- alignment -------------------------------------------------------------
    def align(self, th, in_tagmap=False):
        ths = th if isinstance(th, list) else [th]
        t = self.defs[ths[0]]
        if 'fields' in t and isinstance(t['fields'], list):
            return max([self.align(f['type']) for f in t['fields']] or [4])
        if t['type'] != 'basic':
            return 4
        hh = t['hash']
        if hh in (DT['POLY'], DT['FORMULA'], DT['VARARRAY'], DT['TAGMAP'], DT['CSTRING']):
            return 4 if in_tagmap else 8
        if hh == DT['CHARARRAY']:
            return 1
        if hh in (DT['FIXEDARRAY'], DT['OPTIONAL'], DT['RANGE']):
            return self.align(ths[1])
        if hh == DT['SNO_NAME']:
            return 4
        if hh == DT['BINDABLE']:
            return 8
        return t.get('size') or 4

    # --- references ------------------------------------------------------------
    def sno_ref(self, sid, group_hint):
        if sid in (-1, 0):
            return None
        name, g = self.toc.get(sid, (None, group_hint or -1))
        r = {'sno': sid, 'group': self.groups.get(str(g), g)}
        if name:
            r['name'] = name
        return r

    # --- reading ---------------------------------------------------------------
    def read(self, b, ths, off, field, res):
        """Returns the value; adds bytes consumed to res[0]."""
        if ths[0] == DT['NULL']:
            return None
        t = self.defs[ths[0]]
        if t['type'] == 'complex':
            out = {'__type__': t['name']}
            sub = [0]
            for f in t['fields']:
                out[f['name']] = self.read(b, f['type'], off + f['offset'], f, sub)
            ea = out.get('eAttribute')
            if isinstance(ea, int) and ea != -1 and ea in self.attrs:
                out['__eAttribute_name__'] = self.attrs[ea].get('name')
            res[0] += t['size']
            return out
        fn = getattr(self, 'r_' + t['name'], None)
        if fn is None:
            raise ValueError('unhandled type ' + t['name'])
        return fn(b, ths, off, field or {}, res)

    def _i32(self, b, o): return struct.unpack_from('<i', b, o)[0]
    def _u32(self, b, o): return struct.unpack_from('<I', b, o)[0]

    def _bool(self, v, field):
        return bool(v) if field.get('serializedBitCount') == 1 else v

    def r_DT_BYTE(self, b, ths, o, f, res): res[0] += 1; return self._bool(b[o], f)
    def r_DT_WORD(self, b, ths, o, f, res): res[0] += 2; return self._bool(struct.unpack_from('<H', b, o)[0], f)
    def r_DT_ENUM(self, b, ths, o, f, res): res[0] += 4; return self._i32(b, o)
    def r_DT_INT(self, b, ths, o, f, res): res[0] += 4; return self._bool(self._i32(b, o), f)
    def r_DT_UINT(self, b, ths, o, f, res): res[0] += 4; return self._bool(self._u32(b, o), f)
    def r_DT_STARTLOC_NAME(self, b, ths, o, f, res): res[0] += 4; return self._u32(b, o)
    def r_DT_FLOAT(self, b, ths, o, f, res): res[0] += 4; return round(struct.unpack_from('<f', b, o)[0], 6)
    def r_DT_INT64(self, b, ths, o, f, res): res[0] += 8; return self._bool(struct.unpack_from('<q', b, o)[0], f)
    def r_DT_LONGENUM(self, b, ths, o, f, res): res[0] += 8; return struct.unpack_from('<q', b, o)[0]
    def r_DT_ACD_NETWORK_NAME(self, b, ths, o, f, res): res[0] += 8; return '%x' % struct.unpack_from('<Q', b, o)[0]
    r_DT_SHARED_SERVER_DATA_ID = r_DT_ACD_NETWORK_NAME

    def r_DT_SNO(self, b, ths, o, f, res):
        res[0] += 4
        return self.sno_ref(self._i32(b, o), f.get('group'))

    def r_DT_SNO_NAME(self, b, ths, o, f, res):
        res[0] += 8
        return self.sno_ref(self._i32(b, o + 4), self._i32(b, o))

    def r_DT_GBID(self, b, ths, o, f, res):
        res[0] += 4
        v = self._u32(b, o)
        return None if v == 0xFFFFFFFF else {'gbid': v, 'gbType': f.get('group')}

    def r_DT_OPTIONAL(self, b, ths, o, f, res):
        sub = [0]
        v = self.read(b, ths[1:], o, f, sub)
        res[0] += 4
        return v if self._i32(b, o) else None

    def r_DT_RANGE(self, b, ths, o, f, res):
        sub = [0]
        a = self.read(b, ths[1:], o, f, sub)
        c = self.read(b, ths[1:], o + sub[0], f, sub)
        res[0] += sub[0]
        return [a, c]

    def r_DT_FIXEDARRAY(self, b, ths, o, f, res):
        sub, out = [0], []
        for _ in range(max(0, f.get('arrayLength', 0))):
            out.append(self.read(b, ths[1:], o + sub[0], f, sub))
        res[0] += sub[0]
        return out

    def r_DT_CHARARRAY(self, b, ths, o, f, res):
        n = max(0, f.get('arrayLength', 0))
        res[0] += n
        return b[o:o + n].split(b'\0')[0].decode('utf-8', 'replace')

    def r_DT_CSTRING(self, b, ths, o, f, res):
        res[0] += 16
        so, sz = self._i32(b, o + 8), self._i32(b, o + 12)
        if sz < 1 or so < 1:
            return ''
        return b[so:so + sz].rstrip(b'\0').decode('utf-8', 'replace')

    def r_DT_STRING_FORMULA(self, b, ths, o, f, res):
        res[0] += 32
        so, sz = self._i32(b, o + 8), self._i32(b, o + 12)
        return b[so:so + max(sz, 0)].rstrip(b'\0').decode('utf-8', 'replace').strip()

    def r_DT_RGBACOLOR(self, b, ths, o, f, res): res[0] += 4; return list(b[o:o + 4])
    def r_DT_RGBACOLORVALUE(self, b, ths, o, f, res): res[0] += 16; return [round(x, 6) for x in struct.unpack_from('<4f', b, o)]
    def r_DT_BCVEC2I(self, b, ths, o, f, res): res[0] += 8; return list(struct.unpack_from('<2i', b, o))
    def r_DT_VECTOR2D(self, b, ths, o, f, res): res[0] += 8; return [round(x, 6) for x in struct.unpack_from('<2f', b, o)]
    def r_DT_VECTOR3D(self, b, ths, o, f, res): res[0] += 12; return [round(x, 6) for x in struct.unpack_from('<3f', b, o)]
    def r_DT_VECTOR4D(self, b, ths, o, f, res): res[0] += 16; return [round(x, 6) for x in struct.unpack_from('<4f', b, o)]

    def _external(self, f):
        return bool(f.get('flags', 0) & 0x600000)

    def r_DT_VARIABLEARRAY(self, b, ths, o, f, res):
        res[0] += 16
        do, ds = self._i32(b, o + 8), self._i32(b, o + 12)
        if self._external(f):
            return {'__external__': self.defs[ths[1]]['name'], 'offset': do, 'size': ds}
        out = []
        if ds < 1 or do < 1 or do + ds > len(b):
            return out
        while ds > 0:
            sub = [0]
            out.append(self.read(b, ths[1:], do, f, sub))
            if sub[0] < 1:
                break
            do += sub[0]; ds -= sub[0]
        return out

    def r_DT_POLYMORPHIC_VARIABLEARRAY(self, b, ths, o, f, res):
        res[0] += 24
        do, ds, cnt = self._i32(b, o + 8), self._i32(b, o + 12), self._i32(b, o + 16)
        if self._external(f):
            return {'__external__': self.defs[ths[1]]['name'], 'offset': do, 'size': ds, 'count': cnt}
        out = []
        if ds < 1 or cnt < 1 or cnt >= 1000 or do < 1 or do + ds > len(b):
            return out
        do += cnt * 8; ds -= cnt * 8
        for _ in range(cnt):
            if ds <= 0:
                break
            base = self.read(b, [POLY_BASE], do, f, [0])
            sub = [0]
            out.append(self.read(b, [base['dwType']] + ths[1:], do, f, sub))
            do += sub[0]; ds -= sub[0]
        return out

    def r_DT_TAGMAP(self, b, ths, o, f, res):
        res[0] += 16
        do, ds = self._i32(b, o + 8), self._i32(b, o + 12)
        if ds < 1 or do < 1 or do + ds > len(b):
            return None
        n = self._i32(b, do); do += 4
        infos = []
        for _ in range(n):
            nh, th = self._u32(b, do), self._u32(b, do + 4); do += 8
            tl = [th]
            for ti in range(2):
                t = self.defs.get(tl[ti])
                if not t or not (t.get('flags', 0) & 0x8000):
                    break
                if ti >= 1 and tl[0] == DT['BINDABLE'] and tl[1] == DT['CSTRING']:
                    break
                tl.append(self._u32(b, do)); do += 4
            infos.append((nh, tl))
        out = {}
        for nh, tl in infos:
            a = self.align(tl, True)
            if do % a:
                do += a - do % a
            sub = [0]
            name = self.field_names.get(nh, '0x%x' % nh)
            out[name] = self.read(b, tl, do, {'type': tl, 'hash': nh, 'name': name}, sub)
            if sub[0] < 1:
                break
            do += sub[0]
        return out

    def r_DT_BINDABLEPROPERTY(self, b, ths, o, f, res):
        out = {'DataStore': self.r_DT_CSTRING(b, ths, o, f, [0]),
               'DataPath': self.r_DT_CSTRING(b, ths, o + 16, f, [0]),
               'FormatterId': self._i32(b, o + 32)}
        o += 48; res[0] += 48
        sub = [0]
        out['value'] = self.read(b, ths[1:], o, f, sub)
        res[0] += sub[0]
        if (o + sub[0]) % 8:
            res[0] += 4
        return out

    # --- files -----------------------------------------------------------------
    def parse_file(self, data):
        if len(data) < 16 or struct.unpack_from('<I', data, 0)[0] != 0xDEADBEEF:
            raise ValueError('not an SNO meta file')
        fmt = struct.unpack_from('<I', data, 4)[0]
        sid = struct.unpack_from('<I', data, 16)[0]
        if fmt == 0 and sid in self.toc:
            fmt = self.format_hashes.get(self.toc[sid][1], 0)
        th = self.type_for_format.get(fmt)
        if th is None:
            raise ValueError('no definition for format hash %d' % fmt)
        out = self.read(data[16:], [th], 0, None, [0])
        return dict({'__snoID__': sid, '__name__': self.toc.get(sid, (None,))[0]}, **out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--defs', required=True, help='d4data checkout (definitions.json, attributeList.json, json/)')
    ap.add_argument('--toc', help='base/CoreTOC.dat (names references; needed for files with format hash 0)')
    ap.add_argument('-o', '--out')
    ap.add_argument('inputs', nargs='+')
    a = ap.parse_args()
    r = Reader(a.defs, a.toc)
    files = []
    for p in a.inputs:
        if os.path.isdir(p):
            for root, _, fs in os.walk(p):
                files += [os.path.join(root, x) for x in sorted(fs)]
        else:
            files.append(p)
    ok = bad = 0
    for p in files:
        try:
            obj = r.parse_file(open(p, 'rb').read())
            ok += 1
        except Exception as e:  # keep going; report at the end
            bad += 1
            print('ERR %s: %s' % (p, e), file=sys.stderr)
            continue
        if a.out:
            d = os.path.join(a.out, os.path.basename(os.path.dirname(p)))
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, os.path.basename(p) + '.json'), 'w') as fh:
                json.dump(obj, fh, indent=1)
        else:
            json.dump(obj, sys.stdout, indent=1); print()
    print('parsed %d, failed %d' % (ok, bad), file=sys.stderr)


if __name__ == '__main__':
    main()
