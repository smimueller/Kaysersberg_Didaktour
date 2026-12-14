"""MakeHuman-Grundmodell (CC0) ohne Add-on: OBJ + Formvorlagen direkt einlesen."""
import gzip, os, numpy as np
D = '/home/claude/mpfb2/src/mpfb/data'
_cache = {}

def load_base():
    if 'base' in _cache: return _cache['base']
    V, VT, F = [], [], []
    grp = None
    for line in open(f'{D}/3dobjs/base.obj'):
        if line.startswith('v '): V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('vt '): VT.append([float(x) for x in line.split()[1:3]])
        elif line.startswith('g '): grp = line.split()[1]
        elif line.startswith('f '):
            idx = [p.split('/') for p in line.split()[1:]]
            F.append((grp, [int(i[0]) - 1 for i in idx], [int(i[1]) - 1 if len(i) > 1 and i[1] else -1 for i in idx]))
    b = dict(V=np.array(V), VT=np.array(VT), F=F)
    _cache['base'] = b
    return b

def target(path):
    if path in _cache: return _cache[path]
    idx, d = [], []
    with gzip.open(path, 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) == 4 and not line.startswith('#'):
                idx.append(int(p[0])); d.append([float(x) for x in p[1:]])
    t = (np.array(idx, int), np.array(d))
    _cache[path] = t
    return t

def add_target(V, name, w):
    if abs(w) < 1e-4: return
    p = f'{D}/targets/{name}.target.gz'
    if not os.path.exists(p): print('fehlt', name); return
    i, d = target(p)
    if len(i): V[i] += w * d

def tri(v, pts, names):
    """lineare Gewichte zwischen Stützstellen"""
    out = {}
    for k in range(len(pts)):
        lo = pts[k - 1] if k else None; hi = pts[k + 1] if k + 1 < len(pts) else None
        x = pts[k]
        if v == x: w = 1
        elif lo is not None and lo < v < x: w = (v - lo) / (x - lo)
        elif hi is not None and x < v < hi: w = (hi - v) / (hi - x)
        else: w = 0
        if w > 0: out[names[k]] = w
    return out

def human(gender=1.0, age=.5, muscle=.5, weight=.5, extra=None):
    """age: 0 Baby, .1875 Kind (11), .5 jung (25), 1 alt (90)."""
    b = load_base(); V = b['V'].copy()
    G = {'female': 1 - gender, 'male': gender}
    A = tri(age, [0, .1875, .5, 1], ['baby', 'child', 'young', 'old'])
    M = tri(muscle, [0, .5, 1], ['minmuscle', 'averagemuscle', 'maxmuscle'])
    W = tri(weight, [0, .5, 1], ['minweight', 'averageweight', 'maxweight'])
    for g, gw in G.items():
        for a, aw in A.items():
            add_target(V, f'macrodetails/caucasian-{g}-{a}', gw * aw)
            for m, mw in M.items():
                for w, ww in W.items():
                    add_target(V, f'macrodetails/universal-{g}-{a}-{m}-{w}', gw * aw * mw * ww)
    for name, w in (extra or {}).items():
        add_target(V, name, w)
    return V

def groups():
    b = load_base(); out = {}
    for g, vi, ti in b['F']:
        out.setdefault(g, []).append((vi, ti))
    return out

def to_blender(V):
    """MakeHuman (dm, Y oben, Blick +Z) → Blender (m, Z oben, Blick -Y)."""
    P = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1) * .1
    return P

def joint(V, name):
    b = load_base(); ids = set()
    for g, vi, ti in b['F']:
        if g == name: ids.update(vi)
    return V[list(ids)].mean(0)
