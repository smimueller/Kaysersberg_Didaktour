"""Fachwerkhaus-Prototypen v4 für Kaysersberg (Blender/bpy). Front nach -Y, Z oben.
Elsässisch: Sandsteinsockel und -gewände, Kielbogentür, Fachwerk mit Mann-Figur, Andreaskreuz, Raute
und Feuerbock, Knaggen an der Auskragung, Biberschwanz-Reihen, Krüppelwalm, Aufzugsgiebel.
Jeder Prototyp wird zweimal gebaut: voll (nah) und als sparsames Fern-LOD (<name>_lod.glb).
Maße wie im Spiel: Erdgeschoss 3,2 m, Obergeschosse 2,8 m, Auskragung 0,18 m je Stockwerk zur Gasse."""
import sys, math, os, random, json
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

MATS = [('plaster', (1, 1, 1)), ('timber', (.29, .2, .14)), ('stone', (.62, .59, .55)), ('gplaster', (.82, .78, .72)),
        ('roof', (.48, .22, .16)), ('snow', (.93, .95, .98)), ('glass', (.1, .12, .2)), ('frame', (.35, .24, .17)), ('door', (.3, .19, .12)), ('shutter', (1, 1, 1))]
MI = {n: i for i, (n, _) in enumerate(MATS)}
Z = Vector((0, 0, 1))
GF, UF = 3.2, 2.8      # Geschosshöhen
TILE = .15             # sichtbare Biberschwanz-Reihe (passt zur Textur: 20 Reihen auf 3 m)


class Builder:
    def __init__(s, lod=False):
        s.bm = bmesh.new(); s.uv = s.bm.loops.layers.uv.new('UV'); s.uvdone = set(); s.fixed = set(); s.cy = 0.0; s.lod = lod; s.chim = None
        s.rnd = random.Random(7)

    def face(s, pts, m, uvs=None, out=None):
        """Offene Fläche mit festgelegter Außenseite (out): Normale zeigt dorthin, sonst vom Hausinneren weg."""
        P = [Vector(p) for p in pts]
        nx = Vector((0, 0, 0))
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            nx += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        c = sum(P, Vector()) / len(P)
        o = Vector(out) if out is not None else Vector((c.x, c.y - s.cy, 0))
        if nx.dot(o) < 0:
            P = P[::-1]
            if uvs: uvs = uvs[::-1]
        V = [s.bm.verts.new(p) for p in P]
        f = s.bm.faces.new(V); f.material_index = MI[m]; s.fixed.add(f)
        if uvs:
            for l, uv in zip(f.loops, uvs): l[s.uv].uv = uv
            s.uvdone.add(f)
        return f

    def box(s, c, sz, m, rot=None, uvl=False):
        hx, hy, hz = sz[0] / 2, sz[1] / 2, sz[2] / 2
        L = [Vector((x, y, z)) for x in (-hx, hx) for y in (-hy, hy) for z in (-hz, hz)]
        P = [rot @ p for p in L] if rot is not None else L
        V = [s.bm.verts.new(Vector(c) + p) for p in P]
        F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        AX = [0, 0, 1, 1, 2, 2]
        for fi, f in enumerate(F):
            face = s.bm.faces.new([V[i] for i in f]); face.material_index = MI[m]
            if uvl:
                ax = AX[fi]; o = (c[0] * .37 + c[1] * .61 + c[2] * .23) % 1.7
                for l, i in zip(face.loops, f):
                    q = L[i]; a, b = [(q.y, q.z), (q.x, q.z), (q.x, q.y)][ax]
                    l[s.uv].uv = (a + o, b + o * .5)
                s.uvdone.add(face)
        return V

    def beam(s, a, b, t, m='timber', depth=.16, nrm=None, ch=.03, ext=0.0):
        """Balken a->b, Querschnitt t (in der Wandebene) x depth (aus der Wand). Außenkanten gefast."""
        a, b = Vector(a), Vector(b); d = b - a; L = d.length
        if L < 1e-4: return
        x = d.normalized(); a = a - x * ext; b = b + x * ext; L += 2 * ext
        if nrm is None:
            up = Z if abs(x.z) < .99 else Vector((1, 0, 0)); y = up.cross(x).normalized()
        else:
            y = Vector(nrm); y = (y - x * y.dot(x)).normalized()
        zz = x.cross(y)
        if s.lod or ch <= 0:
            R = Matrix((x, y, zz)).transposed(); s.box((a + b) / 2, (L, depth, t), m, R, uvl=True); return
        hd, ht = depth / 2, t / 2; c = min(ch, ht * .45, hd * .45)
        sec = [(-hd, -ht), (-hd, ht), (hd - c, ht), (hd, ht - c), (hd, -ht + c), (hd - c, -ht)]
        o = (a.x * .37 + a.y * .61 + a.z * .23) % 1.9
        VA = [s.bm.verts.new(a + y * p + zz * q) for p, q in sec]
        VB = [s.bm.verts.new(b + y * p + zz * q) for p, q in sec]
        per = [0]
        for i in range(6):
            p0, p1 = sec[i], sec[(i + 1) % 6]; per.append(per[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
        for i in range(6):
            j = (i + 1) % 6
            f = s.bm.faces.new([VA[i], VA[j], VB[j], VB[i]]); f.material_index = MI[m]
            for l, uv in zip(f.loops, [(o, per[i] + o * .5), (o, per[i + 1] + o * .5), (o + L, per[i + 1] + o * .5), (o + L, per[i] + o * .5)]): l[s.uv].uv = uv
            s.uvdone.add(f)
        for V in (VA, VB[::-1]):
            f = s.bm.faces.new(V); f.material_index = MI[m]
            for l, (p, q) in zip(f.loops, sec if V is VA else sec[::-1]): l[s.uv].uv = (p + o, q)
            s.uvdone.add(f)

    def curve(s, pts, t, m='timber', depth=.16, nrm=None):
        """Gebogenes Holz/Stein aus Segmenten."""
        for i in range(len(pts) - 1): s.beam(pts[i], pts[i + 1], t, m, depth, nrm, ext=.015)

    def finish(s, name):
        bm = s.bm
        bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f not in s.fixed])
        for f in bm.faces:
            if f in s.uvdone: continue
            n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for l in f.loops:
                p = l.vert.co
                l[s.uv].uv = (p.y, p.z) if ax == 0 else ((p.x, p.z) if ax == 1 else (p.x, p.y))
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
        for n, c in MATS:
            mt = bpy.data.materials.get(n) or bpy.data.materials.new(n)
            mt.use_nodes = True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*c, 1)
            me.materials.append(mt)
        return o


def tiles(l): return max(1, round(l / 3.4))


# ---------------------------------------------------------------- Wände
class Wall:
    """Lokales Koordinatensystem einer Wandseite: s entlang der Wand, z Höhe, o aus der Wand (außen positiv)."""
    def __init__(s, B, p0, p1):
        s.B = B; s.p0 = Vector((*p0, 0)); p1 = Vector((*p1, 0)); d = p1 - s.p0; s.L = d.length; s.u = d.normalized()
        s.n = Vector((s.u.y, -s.u.x, 0))

    def at(s, a, z, o=0.0): return s.p0 + s.u * a + Vector((0, 0, z)) + s.n * o

    def box(s, a, z, o, w, h, dep, m):
        """Quader in Wandkoordinaten: Mitte (a,z,o), Breite w, Höhe h, Tiefe dep."""
        R = Matrix((s.u, s.n, Z)).transposed(); s.B.box(s.at(a, z, o), (w, dep, h), m, R)

    def beam(s, a0, z0, a1, z1, t, m='timber', o=.06, dep=.16, ext=0.0):
        s.B.beam(s.at(a0, z0, o), s.at(a1, z1, o), t, m, dep, s.n, ext=ext)

    def curve(s, pts, t, m='timber', o=.06, dep=.16):
        s.B.curve([s.at(a, z, o) for a, z in pts], t, m, dep, s.n)


def arc(a0, z0, a1, z1, bow, n=4):
    """Gebogene Strebe von (a0,z0) nach (a1,z1), Bogenhöhe bow (positiv = nach oben/außen gewölbt)."""
    P = []
    dx, dz = a1 - a0, z1 - z0; L = math.hypot(dx, dz); nx, nz = -dz / L, dx / L
    for i in range(n + 1):
        t = i / n; k = math.sin(math.pi * t) * bow
        P.append((a0 + dx * t + nx * k, z0 + dz * t + nz * k))
    return P


def window_up(W, cx, z0, rnd, ww=1.05, wh=1.25, shut=True, lod=False):
    """Fenster im Fachwerk: Rahmen, Kreuzstock, Brett mit Schnee, Klappläden aus Brettern."""
    zc = z0 + .9 + wh / 2
    if lod:
        W.box(cx, zc, .02, ww, wh, .04, 'glass'); W.box(cx, zc - wh / 2 - .04, .1, ww + .14, .08, .16, 'snow')
        if shut:
            for sx in (-1, 1): W.box(cx + sx * (ww / 2 + .27), zc, .08, .5, wh, .04, 'shutter')
        return
    W.box(cx, zc, .015, ww - .04, wh - .04, .03, 'glass')
    for sx in (-1, 1): W.beam(cx + sx * (ww / 2 - .04), zc - wh / 2, cx + sx * (ww / 2 - .04), zc + wh / 2, .09, 'frame', .07, .09)
    for zz in (zc - wh / 2 + .03, zc + wh / 2 - .03): W.beam(cx - ww / 2, zz, cx + ww / 2, zz, .08, 'frame', .07, .09)
    if not lod:
        W.beam(cx, zc - wh / 2 + .05, cx, zc + wh / 2 - .05, .05, 'frame', .05, .05)
        W.beam(cx - ww / 2 + .05, zc + wh * .18, cx + ww / 2 - .05, zc + wh * .18, .05, 'frame', .05, .05)
    # Fensterbank mit Schnee
    W.box(cx, zc - wh / 2 - .05, .14, ww + .16, .07, .2, 'frame'); W.box(cx, zc - wh / 2 - .005, .15, ww + .1, .04, .17, 'snow')
    if shut:
        for sx in (-1, 1):
            sc = cx + sx * (ww / 2 + .27)
            if lod: W.box(sc, zc, .1, .5, wh, .04, 'shutter'); continue
            for k in range(3): W.box(sc - .165 + k * .165, zc, .1 + (k % 2) * .006, .155, wh - .02, .035, 'shutter')
            for zz in (-wh * .32, wh * .32): W.box(sc, zc + zz, .13, .46, .07, .025, 'frame')
            W.beam(sc - .2, zc - wh * .28, sc + .2, zc + wh * .28, .05, 'frame', .13, .025)


def window_stone(W, cx, zc, ww, wh, lod=False, kreuz=True):
    """Fenster im Erdgeschoss mit Sandsteingewände und Kreuzstock."""
    if lod:
        W.box(cx, zc, .03, ww + .3, wh + .3, .04, 'stone'); W.box(cx, zc, .055, ww, wh, .02, 'glass'); return
    W.box(cx, zc, .015, ww, wh, .03, 'glass')
    for sx in (-1, 1): W.beam(cx + sx * (ww / 2 + .08), zc - wh / 2 - .08, cx + sx * (ww / 2 + .08), zc + wh / 2 + .08, .17, 'stone', .07, .14)
    W.beam(cx - ww / 2 - .16, zc + wh / 2 + .1, cx + ww / 2 + .16, zc + wh / 2 + .1, .2, 'stone', .07, .14)
    W.box(cx, zc - wh / 2 - .1, .11, ww + .4, .14, .22, 'stone'); W.box(cx, zc - wh / 2 - .02, .12, ww + .3, .04, .18, 'snow')
    if kreuz and not lod:
        W.beam(cx, zc - wh / 2, cx, zc + wh / 2, .09, 'stone', .05, .1)
        W.beam(cx - ww / 2, zc + wh * .2, cx + ww / 2, zc + wh * .2, .09, 'stone', .05, .1)


def door_ogee(W, cx, rnd, lod=False, date=True):
    """Haustür mit Kielbogen (Accolade) im Sandsteingewände, Brettertür mit Bändern, Trittstein."""
    dw, dh = 1.15, 2.2
    W.box(cx, dh / 2 + .2, -.02, dw, dh + .4, .06, 'stone')        # Füllung hinter dem Bogen
    for sx in (-1, 1): W.beam(cx + sx * (dw / 2 + .11), 0, cx + sx * (dw / 2 + .11), dh, .22, 'stone', .07, .16)
    # Kielbogen
    pts = []
    n = 4 if lod else 8
    for sx in (-1, 1):
        side = []
        for i in range(n + 1):
            t = i / n; x = (dw / 2 + .11) * (1 - t); y = dh + .55 * (t ** 1.7) + .1 * math.sin(math.pi * t)
            side.append((cx + sx * x, y))
        pts.append(side)
    for side in pts: W.curve(side, .2, 'stone', .07, .16)
    if not lod:
        W.box(cx, dh + .85, .1, .14, .3, .1, 'stone')                 # Kreuzblume
    # Türblatt aus Brettern
    if lod: W.box(cx, dh / 2, .01, dw, dh, .05, 'door')
    else:
        nb = 5
        for k in range(nb):
            W.box(cx - dw / 2 + dw / nb * (k + .5), dh / 2, .01 + rnd.uniform(-.006, .006), dw / nb - .012, dh - .02, .05, 'door')
        for zz in (.45, dh - .45): W.box(cx - .1, zz, .045, dw * .8, .06, .02, 'frame')
        W.box(cx + dw * .32, 1.05, .05, .05, .16, .04, 'frame')
    W.box(cx, .07, .35, dw + .7, .14, .7, 'stone'); W.box(cx, .15, .4, dw + .6, .03, .5, 'snow')
    if date and not lod: W.box(cx, dh + 1.15, .04, .55, .32, .05, 'stone')


def gate(W, cx, gw, lod=False):
    """Rundbogige Hofeinfahrt mit Keilsteinen und Bohlentor."""
    gh = 2.5; r = gw / 2 + .16
    for sx in (-1, 1): W.beam(cx + sx * r, 0, cx + sx * r, gh, .3, 'stone', .08, .24)
    n = 7 if lod else 11
    for j in range(n):
        a1 = math.pi * j / n; a2 = math.pi * (j + 1) / n
        p1 = (cx - math.cos(a1) * r, gh + math.sin(a1) * r * .6); p2 = (cx - math.cos(a2) * r, gh + math.sin(a2) * r * .6)
        W.beam(p1[0], p1[1], p2[0], p2[1], .34 if j % 2 else .28, 'stone', .08, .24, ext=.01)
    k = int(gw / .3)
    for j in range(k):
        xx = cx - gw / 2 + gw / k * (j + .5)
        top = gh + math.sqrt(max(0, 1 - ((xx - cx) / (gw / 2)) ** 2)) * (gw / 2) * .6 - .12
        W.box(xx, top / 2, .02, gw / k - .015, top, .06, 'door')
    for zz in (.6, 1.9): W.box(cx, zz, .06, gw, .1, .03, 'frame')
    if not lod: W.beam(cx - gw / 2 + .1, .7, cx + gw / 2 - .1, 1.8, .1, 'frame', .07, .03)


def ground_floor(B, side, kind, seed, tor=False, lod=False, back=False):
    """Erdgeschoss: verputztes Mauerwerk, Ecksteine (Eckquaderung), Sockel bis tief in den Boden."""
    W = Wall(B, *side); L = W.L; rnd = random.Random(seed)
    W.box(L / 2, -.55, .05, L + .1, 2.2, .12, 'stone')                 # Sockel (reicht 1,6 m in den Hang)
    if not lod: W.box(L / 2, .57, .1, L + .14, .06, .1, 'stone')        # Sockelgesims
    if not lod:
        for a in (0, L):                                               # Eckquader im Wechsel lang/kurz
            for k in range(5):
                lng = .5 if k % 2 == 0 else .3
                aa = a + (lng / 2 if a == 0 else -lng / 2)
                W.box(aa, .65 + k * .5 + .24, .006, lng, .44, .025, 'stone')
    if back: return
    n = tiles(L); bw = L / n
    for k in range(n):
        cx = (k + .5) * bw
        if kind == 'front' and tor and k == n - 1 and bw > 2.6:
            gate(W, cx, min(2.6, bw - .5), lod); continue
        if kind == 'front' and k == 0:
            door_ogee(W, cx, rnd, lod)
            if not lod and n > 1 and rnd.random() < .5:                 # Kellerhals neben der Tür
                ka = cx + .95
                R = Matrix.Rotation(.42, 3, 'X')
                for j in range(2): W.box(ka + .25 + j * .52, .32, .45, .5, .06, 1.0, 'door')
                W.box(ka + .5, .2, .45, 1.15, .4, 1.05, 'stone')
            continue
        if kind == 'side' and rnd.random() < .55: continue
        window_stone(W, cx, 1.6, .9 if kind == 'front' else .7, 1.05, lod, kreuz=kind == 'front')


def panel(W, a, b, z0, h, motif, lod):
    """Brüstungsfeld zwischen Schwelle (z0) und Fensterbrust (z0+h) mit Ziermotiv."""
    T = .13; zb, zt = z0 + .2, z0 + h
    if lod:
        W.beam(a + .1, zb, b - .1, zt, T); return
    if motif == 'andreas':
        W.beam(a + .1, zb, b - .1, zt, T, ext=.02); W.beam(b - .1, zb, a + .1, zt, T, ext=.02)
    elif motif == 'raute':
        m, zm = (a + b) / 2, (zb + zt) / 2
        for p, q in (((a + .1, zm), (m, zt)), ((m, zt), (b - .1, zm)), ((b - .1, zm), (m, zb)), ((m, zb), (a + .1, zm))):
            W.beam(p[0], p[1], q[0], q[1], T, ext=.03)
        W.beam(m, zb, m, zt, .1)
    elif motif == 'feuerbock':
        m = (a + b) / 2
        W.curve(arc(a + .1, zb, m + .05, zt, -.12), T); W.curve(arc(b - .1, zb, m - .05, zt, .12), T)
        W.beam(m, zb, m, zt, .1)
    else:  # 'chaise' – geschwungenes Andreaskreuz
        W.curve(arc(a + .1, zb, b - .1, zt, .14), T); W.curve(arc(b - .1, zb, a + .1, zt, -.14), T)


def upper_floor(B, side, z0, h, kind, seed, lod=False, boards=False, first_jetty=True):
    """Obergeschoss in Fachwerk. kind: front/side/back."""
    W = Wall(B, *side); L = W.L; rnd = random.Random(seed)
    T = .19
    # Schwelle, Rähm, Eckständer
    W.beam(0, z0 + .1, L, z0 + .1, .2, ext=.06); W.beam(0, z0 + h - .1, L, z0 + h - .1, .2, ext=.06)
    for a in (.12, L - .12): W.beam(a, z0 + .2, a, z0 + h - .2, .24)
    if boards:                                                    # Scheune: senkrechte Bretter mit Deckleisten
        k = int(L / .3)
        for j in range(k): W.box((j + .5) * L / k, z0 + h / 2, .03 + (j % 2) * .012, L / k - .01, h - .3, .03, 'door')
        if kind == 'front': W.box(L / 2, z0 + 1.4, .06, 1.1, 1.2, .04, 'frame')
        return
    if lod and kind != 'front':
        return
    if kind == 'back':
        n = tiles(L); bw = L / n
        for k in range(1, n): W.beam(k * bw, z0 + .2, k * bw, z0 + h - .2, T)
        for k in range(n): W.beam(k * bw + .2, z0 + .2, k * bw + bw - .2, z0 + h - .2, .14)
        if kind == 'back' and not lod:
            for k in range(n): window_up(W, (k + .5) * bw, z0, rnd, .8, 1.0, shut=False, lod=lod)
        return
    n = tiles(L); bw = L / n
    motifs = ['andreas', 'raute', 'feuerbock', 'chaise']
    mo = motifs[seed % 4] if kind == 'front' else 'andreas'
    wy0, wy1 = z0 + .85, z0 + 2.15
    for k in range(n + 1):
        if 0 < k < n: W.beam(k * bw, z0 + .2, k * bw, z0 + h - .2, T)
    for k in range(n):
        a = k * bw; b = a + bw; cx = (a + b) / 2
        ww = min(1.15, bw - 1.4) if kind == 'front' else .85
        win = kind == 'front' or rnd.random() < .45
        # Brustriegel und Sturzriegel über die ganze Feldbreite
        W.beam(a + .1, wy0, b - .1, wy0, .15); W.beam(a + .1, wy1, b - .1, wy1, .15)
        if win:
            for sx in (-1, 1): W.beam(cx + sx * (ww / 2 + .08), wy0 + .07, cx + sx * (ww / 2 + .08), wy1 - .07, .14)
            window_up(W, cx, z0, rnd, ww, 1.2, shut=kind == 'front' and rnd.random() < .75, lod=lod)
            panel(W, cx - ww / 2 - .1, cx + ww / 2 + .1, z0, .85, mo, lod)
        else:
            panel(W, a + .1, b - .1, z0 + .1, h - .3, 'andreas', lod)
        # Mann-Figur an den Eckfeldern: Fuß- und Kopfstreben, an der Gassenseite gebogen
        if k == 0 or k == n - 1:
            s = 1 if k == 0 else -1; post = a + .15 if k == 0 else b - .15
            if kind == 'front' and not lod:
                W.curve(arc(post, z0 + .2, post + s * .95, wy0 + .45, .1 * s), .15)
                W.curve(arc(post, z0 + h - .2, post + s * .95, wy1 - .45, -.1 * s), .15)
            else:
                W.beam(post, z0 + .2, post + s * .9, wy0 + .4, .15); W.beam(post, z0 + h - .2, post + s * .9, wy1 - .4, .15)
        # Streben im Sturzfeld
        if not lod:
            W.beam(a + .2, wy1 + .07, a + .55, z0 + h - .2, .12); W.beam(b - .2, wy1 + .07, b - .55, z0 + h - .2, .12)
    if kind == 'front' and first_jetty:
        # Balkenköpfe der Auskragung und Füllholz, Knaggen unter den Eckständern
        W.box(L / 2, z0 - .14, .02, L, .16, .2, 'timber')
        if not lod:
            for k in range(int(L / .6) + 1):
                W.box(min(.25 + k * .6, L - .25), z0 - .14, .2, .16, .2, .22, 'timber')
            for a, s in ((.12, 1), (L - .12, -1)):
                W.curve([(a, z0 - 1.0), (a, z0 - .55), (a, z0 - .25)], .2, 'timber', .14, .24)
                W.box(a, z0 - .62, .26, .2, .7, .18, 'timber')


def jetty_soffit(B, W_, D0, D1, oy0, oy1, z):
    """Untersicht der Auskragung (schließt die Lücke zwischen Geschossen)."""
    yF0 = oy0 - D0 / 2; yF1 = oy1 - D1 / 2
    if abs(yF0 - yF1) < 1e-3: return
    B.face([(-W_ / 2, yF1, z), (W_ / 2, yF1, z), (W_ / 2, yF0, z), (-W_ / 2, yF0, z)], 'timber', out=(0, 0, -1))


# ---------------------------------------------------------------- Giebel
def gable(B, Wd, y, z0, rh, sgn, seed, lod=False, hip=0.0, hoist=False, boards=False):
    """Giebelwand bei y (sgn=-1 vorn). hip>0: Krüppelwalm, Giebel endet bei rh*(1-hip)."""
    rnd = random.Random(seed)
    top = rh * (1 - hip)
    hw = lambda z: Wd / 2 * (1 - (z - z0) / rh)
    o = sgn * .1
    # Giebelscheibe als Körper (geschlossen)
    if hip > 0:
        P = [(-Wd / 2, z0), (Wd / 2, z0), (hw(z0 + top), z0 + top), (-hw(z0 + top), z0 + top)]
    else:
        P = [(-Wd / 2, z0), (Wd / 2, z0), (0, z0 + rh)]
    for yy, dirn in ((y, sgn), (y - sgn * .2, -sgn)):
        B.face([(x, yy, zz) for x, zz in P], 'door' if boards else 'plaster', out=(0, dirn, 0))
    cxp = sum(p[0] for p in P) / len(P); czp = sum(p[1] for p in P) / len(P)
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        q = [(a[0], y, a[1]), (b[0], y, b[1]), (b[0], y - sgn * .2, b[1]), (a[0], y - sgn * .2, a[1])]
        mx, mz = (a[0] + b[0]) / 2 - cxp, (a[1] + b[1]) / 2 - czp
        B.face(q, 'plaster', out=(mx, 0, mz))
    if boards:
        return
    nrm = (0, sgn, 0); yy = y + sgn * .06
    bm = lambda p, q, t=.17: B.beam((p[0], yy, p[1]), (q[0], yy, q[1]), t, 'timber', .16, nrm)
    bm((-Wd / 2 + .1, z0 + .1), (Wd / 2 - .1, z0 + .1), .2)
    zc = z0 + rh * .48                           # Kehlbalkenlage teilt den Giebel in zwei Geschosse
    if zc < z0 + top - .3: bm((-hw(zc) + .05, zc), (hw(zc) - .05, zc), .18)
    # Ortgangsparren entlang der Schräge
    zs = z0 + top - .1
    for s in (-1, 1): bm((s * (Wd / 2 - .12), z0 + .15), (s * (hw(zs) - .12), zs), .2)
    if hip > 0: bm((-hw(z0 + top) + .1, z0 + top - .1), (hw(z0 + top) - .1, z0 + top - .1), .18)
    # Stiele und Streben im unteren Giebelgeschoss
    zt1 = min(zc, z0 + top) - .1
    for s in (-1, 1):
        xp = s * hw(zt1) * .45
        bm((xp, z0 + .2), (xp, zt1), .16)
        if not lod: B.curve([(xp * t + s * (hw(z0) - .35) * (1 - t), yy, z0 + .2 + (zt1 - z0 - .35) * math.sin(t * math.pi / 2)) for t in (0, .35, .7, 1)], .14, 'timber', .16, nrm)
    # zwei Giebelfenster unten
    wz = z0 + .75
    for s in (-1, 1):
        cx = s * hw(wz + 1) * .45 * 0 + s * min(1.3, hw(wz + 1.1) - .8)
        if hw(wz + 1.1) < 1.4: continue
        B.box((cx, y + sgn * .02, wz + .45), (.62, .04, .8), 'glass')
        for sx in (-1, 1): B.beam((cx + sx * .36, yy, wz), (cx + sx * .36, yy, wz + .9), .1, 'frame', .12, nrm)
        B.beam((cx - .4, yy, wz + .95), (cx + .4, yy, wz + .95), .1, 'frame', .12, nrm)
        B.box((cx, yy + sgn * .08, wz - .03), (.8, .16, .06), 'frame'); B.box((cx, yy + sgn * .09, wz + .01), (.74, .14, .03), 'snow')
    # oberes Giebelgeschoss: Aufzugsluke mit Aufzugsbalken (vorn) oder Lüftungsöffnung
    if zc + 1.6 < z0 + top:
        hz = zc + .2
        if hoist:
            B.box((0, y + sgn * .02, hz + .6), (.8, .05, 1.15), 'door')
            for sx in (-1, 1): B.beam((sx * .46, yy, hz), (sx * .46, yy, hz + 1.25), .12, 'timber', .16, nrm)
            B.beam((-.5, yy, hz + 1.25), (.5, yy, hz + 1.25), .14, 'timber', .16, nrm)
            hb = z0 + top - .35 if hip > 0 else min(z0 + rh - .6, hz + 2.0)
            B.beam((0, y - sgn * .2, hb), (0, y + sgn * .95, hb), .16, 'timber', .16, (0, 0, 1))
            if not lod:
                B.box((0, y + sgn * .85, hb - .18), (.12, .1, .18), 'frame')
                B.box((0, y + sgn * .6, hb + .1), (.18, .7, .04), 'snow')
        elif not lod:
            for k in range(3): B.box(((k - 1) * .16, y + sgn * .02, hz + .45), (.07, .05, .4), 'glass')
    if hip > 0:
        return
    # Strebe zum First
    for s in (-1, 1): bm((s * .1, zc + .1), (s * hw(z0 + rh * .8) * .6, z0 + rh * .78), .13)


# ---------------------------------------------------------------- Dach
def roof_plane(B, E0, E1, R0, R1, K=None, m='roof', lod=False, snow_from=None, flip=False, under=True, seed=0):
    """Ziegelfläche zwischen Traufe E0-E1 und First R0-R1. K=(K0,K1,tk): Knick der Seitenkante bei tk (Krüppelwalm).
    Reihen mit Stufe (Sägezahn), UV passend zur Biberschwanz-Textur. snow_from: Anteil ab dem Schnee liegt."""
    E0, E1, R0, R1 = map(Vector, (E0, E1, R0, R1))
    def edge(t):
        if K is None: return E0.lerp(R0, t), E1.lerp(R1, t)
        K0, K1, tk = Vector(K[0]), Vector(K[1]), K[2]
        if t <= tk: return E0.lerp(K0, t / tk), E1.lerp(K1, t / tk)
        u = (t - tk) / (1 - tk); return K0.lerp(R0, u), K1.lerp(R1, u)
    mid0 = (E0 + E1) / 2; mid1 = (R0 + R1) / 2; Ls = (mid1 - mid0).length
    nrm = (E1 - E0).cross(R0 - E0).normalized()
    if nrm.z < 0: nrm = -nrm
    lip = .035
    nrow = max(1, int(Ls / TILE))
    dn = (mid0 - mid1).normalized()
    # Unterseite und Traufkante
    if under:
        a0, a1 = edge(0); b0, b1 = edge(1)
        off = -nrm * .14
        if R0 != R1: B.face([a0 + off, b0 + off, b1 + off, a1 + off], 'timber', out=-nrm)
        else: B.face([a0 + off, b0 + off, a1 + off], 'timber', out=-nrm)
        B.face([a0 + off, a1 + off, a1 + nrm * .01, a0 + nrm * .01], 'frame', out=dn)
    if lod:
        a0, a1 = edge(0); b0, b1 = edge(1)
        q = [a0, a1, b1, b0] if R0 != R1 else [a0, a1, b0]
        uvs = [(0, 0), ((a1 - a0).length, 0), ((a1 - a0).length, Ls), (0, Ls)] if R0 != R1 else [(0, 0), ((a1 - a0).length, 0), ((a1 - a0).length / 2, Ls)]
        B.face(q, 'roof', uvs, out=nrm)
    else:
        sf = snow_from if snow_from is not None else 1.1
        for i in range(nrow):
            t0 = i / nrow; t1 = (i + 1) / nrow
            if t0 >= sf + .02: break                    # unter dem Schnee keine Ziegelreihen
            a0, a1 = edge(t0); b0, b1 = edge(t1)
            v0, v1 = i * TILE, (i + 1) * TILE
            w0 = (a1 - a0).length; w1 = (b1 - b0).length
            ua = (a0 - E0).dot((E1 - E0).normalized()); ub = (b0 - E0).dot((E1 - E0).normalized())
            A0, A1 = a0 + nrm * lip, a1 + nrm * lip
            if w1 > 1e-3:
                B.face([A0, A1, b1, b0], 'roof', [(ua, v0), (ua + w0, v0), (ub + w1, v1), (ub, v1)], out=nrm)
            else:
                B.face([A0, A1, b0], 'roof', [(ua, v0), (ua + w0, v0), (ub, v1)], out=nrm)
            B.face([a0, a1, A1, A0], 'roof', [(ua, v0 - .03), (ua + w0, v0 - .03), (ua + w0, v0), (ua, v0)], out=dn)
    # Schnee: dicke Decke mit gerundeter Unterkante
    if snow_from is not None and snow_from < 1:
        th = .13
        t0 = snow_from
        a0, a1 = edge(t0); b0, b1 = edge(.999)
        up = nrm * (th + (lip if not lod else 0))
        down = (mid0 - mid1).normalized()
        B.face([a0 + up, a1 + up, b1 + up, b0 + up] if (b1 - b0).length > 1e-3 else [a0 + up, a1 + up, b0 + up], 'snow', out=nrm)
        # gerundete Vorderkante (Viertelkreis)
        segs = 1 if lod else 3; prev = None
        for j in range(segs + 1):
            ang = math.pi / 2 * j / segs
            off = up * math.cos(ang) + down * (th * .9) * math.sin(ang) + nrm * (lip if not lod else 0) * (1 - math.cos(ang)) * 0
            p0, p1 = a0 + off, a1 + off
            if prev: B.face([prev[0], prev[1], p1, p0], 'snow', out=up.normalized() * math.cos(ang) + down * math.sin(ang) + down * .01)
            prev = (p0, p1)
        # Seitenkanten
        for (p, q, oo) in ((a0, b0, a0 - a1), (a1, b1, a1 - a0)):
            B.face([p, q, q + up, p + up], 'snow', out=oo)


def gable_roof(B, W, D, zt, pitch, seed, lod=False, hip_f=0.0, hip_b=0.0, eo=.22, ez=.42, chimney=True, snow=(.3, .7)):
    """Satteldach (First entlang y) mit optionalem Krüppelwalm vorn/hinten. Rückgabe: Firsthöhe über zt."""
    rnd = random.Random(seed)
    rh = W / 2 * pitch
    ze = zt - eo * pitch; xe = W / 2 + eo
    yF, yB = -(D / 2 + ez), D / 2 + ez
    zr = zt + rh
    # First verkürzt bei Krüppelwalm
    def hipdat(h):
        if h <= 0: return None
        zk = zt + rh * (1 - h); xk = W / 2 * h + .0
        inset = (zr - zk) / pitch * .9
        return zk, xk, inset
    hf, hb = hipdat(hip_f), hipdat(hip_b)
    rF = yF + (hf[2] + ez * .6 if hf else 0); rB = yB - (hb[2] + ez * .6 if hb else 0)
    sf = rnd.uniform(*snow)
    for s in (-1, 1):
        E0, E1 = (s * xe, yF, ze), (s * xe, yB, ze)
        R0, R1 = (0, rF, zr), (0, rB, zr)
        K = None
        if hf or hb:
            # Knickpunkt auf Höhe des Walmansatzes
            zk = (hf or hb)[0]; tk = (zk - ze) / (zr - ze); xk = s * (W / 2 * (hip_f or hip_b))
            K = ((xk, yF + (ez * .4 if hf else 0), zk), (xk, yB - (ez * .4 if hb else 0), zk), tk)
            # Kanten vorn/hinten ohne Walm bleiben gerade
            if not hf: K = ((xk, yF, zk), K[1], tk)
            if not hb: K = (K[0], (xk, yB, zk), tk)
        e0, e1, r0, r1, k_ = (E0, E1, R0, R1, K) if s > 0 else (E1, E0, R1, R0, (K[1], K[0], K[2]) if K else None)
        roof_plane(B, e0, e1, r0, r1, k_, lod=lod, snow_from=sf + rnd.uniform(-.1, .1), seed=seed + s)
        if not lod:
            # Ortgangbretter an den Giebelseiten (nur unterhalb des Walms)
            for yy, h in ((yF, hf), (yB, hb)):
                zt2 = h[0] if h else zr; xt = W / 2 * (h and (hip_f if yy == yF else hip_b) or 0)
                B.beam((s * (xe + .02), yy, ze - .05), (s * xt, yy, zt2 - .05 + (0 if h else .05)), .26, 'frame', .05, (0, -1 if yy < 0 else 1, 0))
            # Sparrenköpfe unter der Traufe
            for k in range(int((yB - yF) / .9)):
                yy = yF + .45 + k * .9
                B.beam((s * (W / 2 - .05), yy, zt - .12), (s * (xe - .03), yy, ze - .02), .12, 'timber', .1, (0, 0, -1))
    # Walmflächen
    for h, yy, ry, sg in ((hf, yF, rF, -1), (hb, yB, rB, 1)):
        if not h: continue
        zk, xk, inset = h
        e0, e1 = (-xk - .05, yy + (-sg) * 0 - sg * .0, zk - .05), (xk + .05, yy, zk - .05)
        if sg > 0: e0, e1 = e1, e0
        roof_plane(B, e0, e1, (0, ry, zr), (0, ry, zr), lod=lod, snow_from=.05, seed=seed + 7)
    # Firstschnee
    B.box((0, (rF + rB) / 2, zr + .14), (.36, (rB - rF) + .1, .2), 'snow', Matrix.Rotation(math.pi / 4, 3, 'Y'))
    if chimney:
        cx = W * .22 * (1 if rnd.random() < .5 else -1); cy = rnd.uniform(-D * .2, D * .2)
        ztop = zt + rh * (1 - abs(cx) / (W / 2)) + 1.0
        B.box((cx, cy, (zt + ztop) / 2), (.62, .62, ztop - zt), 'gplaster')
        B.box((cx, cy, ztop + .05), (.8, .8, .1), 'stone')
        if not lod:
            for sx in (-1, 1): B.box((cx + sx * .22, cy, ztop + .22), (.12, .5, .24), 'stone')
            B.box((cx, cy, ztop + .38), (.72, .62, .08), 'stone'); B.box((cx, cy, ztop + .45), (.66, .56, .07), 'snow')
        else:
            B.box((cx, cy, ztop + .14), (.75, .75, .08), 'snow')
        B.chim = (cx, cy, ztop + .5)
    return rh


def xform(B, n0, R=None, d=(0, 0, 0)):
    B.bm.verts.ensure_lookup_table()
    for v in B.bm.verts[n0:]:
        if R is not None: v.co = R @ v.co
        v.co += Vector(d)


def dormer(B, x, yF, zb, lod, w=1.6, h=1.6, dep=2.2):
    """Aufzugsgaube auf der vorderen Dachfläche (Front bei y=yF), mit eigenem kleinem Satteldach."""
    B.box((x, yF + dep / 2, zb + h / 2), (w, dep, h), 'plaster')
    nrm = (0, -1, 0); yy = yF - .05
    for s in (-1, 1): B.beam((x + s * (w / 2 - .08), yy, zb), (x + s * (w / 2 - .08), yy, zb + h), .16, 'timber', .14, nrm)
    for zz in (zb + .08, zb + h - .08): B.beam((x - w / 2, yy, zz), (x + w / 2, yy, zz), .15, 'timber', .14, nrm)
    B.box((x, yF - .03, zb + .78), (.86, .05, 1.1), 'door')
    B.beam((x, yF + .4, zb + h + .2), (x, yF - .85, zb + h + .2), .14, 'timber', .14, (0, 0, 1))
    p = 1.1; rh = (w / 2 + .15) * p
    n0 = len(B.bm.verts)
    for s in (-1, 1):
        roof_plane(B, (s * (w / 2 + .15), -.2, 0), (s * (w / 2 + .15), dep + .2, 0), (0, -.2, rh), (0, dep + .2, rh), lod=lod, snow_from=.25, under=True)
    B.face([(-w / 2, 0, 0), (w / 2, 0, 0), (0, 0, rh - .1)], 'plaster', out=(0, -1, 0))
    xform(B, n0, None, (x, yF, zb + h))


def erker(B, ex, ey, z, ew, ed, eh, lod):
    """Hölzerner Erker auf Steinkonsole, mit Pultdach."""
    B.box((ex, ey, z + eh / 2), (ew, ed, eh), 'plaster')
    nrm = (0, -1, 0); yy = ey - ed / 2 - .05
    for sx in (-1, 1): B.beam((ex + sx * (ew / 2 - .09), yy, z), (ex + sx * (ew / 2 - .09), yy, z + eh), .18, 'timber', .14, nrm)
    for zz in (z + .1, z + .75, z + eh - .1): B.beam((ex - ew / 2, yy, zz), (ex + ew / 2, yy, zz), .15, 'timber', .14, nrm)
    gw = ew - .5
    B.box((ex, ey - ed / 2 - .01, z + 1.45), (gw, .04, 1.1), 'glass')
    for fx in (-.33, 0, .33): B.beam((ex + fx * gw, yy, z + .85), (ex + fx * gw, yy, z + 2.05), .06, 'frame', .08, nrm)
    for sx in (-1, 1): B.box((ex + sx * (ew / 2 + .01), ey - .05, z + 1.45), (.04, ed - .45, .9), 'glass')
    if not lod:
        for sx in (-1, 1): B.curve([(ex + sx * (ew / 2 - .2), yy + .02, z + .8 - .02), (ex + sx * (ew / 2 - .45), yy + .02, z + .45), (ex + sx * (ew / 2 - .2), yy + .02, z + .15)], .08, 'timber', .12, nrm)
    # Steinkonsole, gestuft
    for k, (sw, sd, sh) in enumerate(((ew - .1, ed - .05, .2), (ew - .4, ed - .3, .25), (ew - .8, ed - .55, .3))):
        B.box((ex, ey + .03 * k + k * .1, z - .1 - k * .22), (sw, sd, sh if not lod else sh), 'stone')
    # Pultdach
    R = Matrix.Rotation(-.6, 3, 'X')
    B.box((ex, ey - .1, z + eh + .22), (ew + .3, ed + .5, .12), 'roof', R); B.box((ex, ey - .08, z + eh + .33), (ew + .2, ed + .35, .1), 'snow', R)


# ---------------------------------------------------------------- Haus
def house(w, d, fl, pitch=1.24, seed=1, name='house', erk=False, tor=False, trauf=False, boards=False, lod=False):
    B = Builder(lod); oy = 0.0; rnd = random.Random(seed * 13)
    sides = lambda W, D, oy: [((-W / 2, oy - D / 2), (W / 2, oy - D / 2), 'front'), ((W / 2, oy - D / 2), (W / 2, oy + D / 2), 'side'),
                              ((W / 2, oy + D / 2), (-W / 2, oy + D / 2), 'back'), ((-W / 2, oy + D / 2), (-W / 2, oy - D / 2), 'side')]
    # Kern des Erdgeschosses (reicht in den Boden)
    B.box((0, 0, (GF - 1.6) / 2), (w - .02, d - .02, GF + 1.6), 'gplaster')
    for i, (a, b, kind) in enumerate(sides(w, d, 0)):
        ground_floor(B, (a, b), kind, seed + i, tor=tor, lod=lod, back=kind == 'back')
    z = GF; W, D = w, d; Dp, oyp = d, 0.0
    for f in range(fl):
        D += .36; oy -= .18
        B.box((0, oy, z + UF / 2), (W - .04, D - .04, UF), 'door' if boards else 'plaster')
        jetty_soffit(B, W, Dp, D, oyp, oy, z)
        for i, (a, b, kind) in enumerate(sides(W, D, oy)):
            upper_floor(B, (a, b), z, UF, kind, seed * 7 + f * 4 + i, lod=lod, boards=boards)
        if erk and f == 0:
            ew, ed, eh = min(2.4, W * .34), .85, 2.45
            ex = (W / 2 - ew / 2 - .5) * (1 if seed % 2 else -1); ey = oy - D / 2 - ed / 2
            erker(B, ex, ey, z + .15, ew, ed, eh, lod)
        z += UF; Dp, oyp = D, oy
    n0 = len(B.bm.verts)
    hipF = rnd.random() < .45 and not trauf and not boards
    hipB = hipF and rnd.random() < .7
    hip = .26
    if not trauf:
        rh = W / 2 * pitch
        for sg in (-1, 1):
            gable(B, W, sg * D / 2, z, rh, sg, seed + sg, lod, hip=hip if (hipF if sg < 0 else hipB) else 0.0, hoist=sg < 0 and fl >= 1 and W >= 6, boards=boards)
        gable_roof(B, W, D, z, pitch, seed, lod, hip_f=hip if hipF else 0, hip_b=hip if hipB else 0, ez=.42 if not boards else .3)
        xform(B, n0, d=(0, oy, 0))
        if B.chim: B.chim = (B.chim[0], B.chim[1] + oy, B.chim[2])
    else:
        rh = D / 2 * pitch
        for sg in (-1, 1): gable(B, D, sg * W / 2, z, rh, sg, seed + sg * 3, lod, hip=0.0, hoist=False)
        gable_roof(B, D, W, z, pitch, seed, lod, eo=.3, ez=.22)
        Rz = Matrix.Rotation(math.pi / 2, 3, 'Z'); xform(B, n0, Rz, (0, oy, 0))
        if B.chim: c = Rz @ Vector(B.chim); B.chim = (c.x, c.y + oy, c.z)
        if W >= 8 and rnd.random() < .85:
            yF = oy - D / 2 + D * .22; zr = z + rh * (1 - (D * .28) / (D / 2 + .3)) - .3
            dormer(B, rnd.uniform(-W * .2, W * .2), yF, zr, lod)
    o = B.finish(name + ('_lod' if lod else ''))
    o['chim'] = list(B.chim) if B.chim else []
    return o


def bake_export(o, path, samples=8, seed=0):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples
    me = o.data
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); me.color_attributes.active_color = ca
    sc.render.bake.target = 'VERTEX_COLORS'
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0)); gp = bpy.context.active_object
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='AO')
    bpy.data.objects.remove(gp)
    n = len(ca.data); A = np.zeros(n * 4); ca.data.foreach_get('color', A); A = A.reshape(-1, 4)
    A[:, :3] = .6 + .4 * A[:, :3]
    # Holz, Läden, Türen und Steine: jedes Teil leicht anders getönt (Alterung)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    rnd = random.Random(seed); seen = set(); vary = {MI['timber']: .16, MI['frame']: .12, MI['door']: .14, MI['shutter']: .1, MI['stone']: .1, MI['roof']: .05}
    loop_of_face = []
    li = 0
    for f in me.polygons: loop_of_face.append((f.loop_start, f.loop_total))
    for f in bm.faces:
        if f.index in seen or f.material_index not in vary: continue
        # Insel über gemeinsame Kanten
        stack = [f]; isl = []
        seen.add(f.index)
        while stack:
            g = stack.pop(); isl.append(g.index)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen and h.material_index == f.material_index: seen.add(h.index); stack.append(h)
        k = 1 + rnd.uniform(-1, 1) * vary[f.material_index]
        for fi in isl:
            s0, nl = loop_of_face[fi]
            A[s0:s0 + nl, :3] *= k
    bm.free()
    A[:, :3] = np.clip(A[:, :3], 0, 1)
    ca.data.foreach_set('color', A.ravel())
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_vertex_color='ACTIVE', export_normals=True, export_texcoords=True, export_materials='EXPORT', export_yup=True)


if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    P = []
    for w in (5, 6, 7, 8, 9, 10):
        for fl in (1, 2, 3):
            P.append((f'g_{w}_{fl}', dict(w=w, d=11, fl=fl)))
            if fl >= 2 and w >= 6: P.append((f'g_{w}_{fl}b', dict(w=w, d=11, fl=fl, erk=True)))
            if fl <= 2 and w >= 7: P.append((f'g_{w}_{fl}c', dict(w=w, d=11, fl=fl, tor=True)))
    for w in (8, 10, 12, 14):
        for fl in (1, 2): P.append((f't_{w}_{fl}', dict(w=w, d=10, fl=fl, trauf=True, pitch=1.06)))
    P += [('g_14_2', dict(w=14, d=10, fl=2)), ('g_16_2', dict(w=16, d=10, fl=2, pitch=1.3)), ('s_6', dict(w=6, d=7, fl=1, tor=True, boards=True)), ('s_9', dict(w=9, d=7, fl=1, tor=True, boards=True)), ('hut', dict(w=2.6, d=2.4, fl=0))]
    only = sys.argv[2:]
    mp = f'{out}/houses.json'
    meta = json.load(open(mp)) if os.path.exists(mp) else {}
    for i, (nm, kw) in enumerate(P):
        if only and nm not in only: continue
        for lod in (False, True):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            k = dict(kw); k.setdefault('pitch', 1.24)
            o = house(k.pop('w'), k.pop('d'), k.pop('fl'), k.pop('pitch'), seed=i + 3, name=nm, lod=lod, **k)
            bb = [v.co for v in o.data.vertices]
            if not lod:
                ch = o['chim']
                meta[nm] = dict(lod=True, w=kw['w'], d=kw['d'], fl=kw['fl'], chim=list(ch) if len(ch) else None, front=-min(v.y for v in bb if v.z > -.5))
            fn = f'{out}/{nm}{"_lod" if lod else ""}.glb'
            bake_export(o, fn, samples=8 if not lod else 4, seed=i)
            print(nm, 'lod' if lod else 'full', sum(len(p.vertices) - 2 for p in o.data.polygons), os.path.getsize(fn) // 1024, 'KB', flush=True)
    json.dump(meta, open(mp, 'w'))
