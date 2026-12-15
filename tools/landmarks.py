"""Besondere Gebäude von Kaysersberg (Blender/bpy) in Weltkoordinaten des Spiels.
Gebaut wird in Spielkoordinaten (x, y oben, z); beim Abschluss nach Blender (x, -z, y) gedreht."""
import sys, math, os, json, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

MATS = [('sand', (.72, .5, .44)), ('stone', (.62, .6, .56)), ('slate', (.2, .22, .27)), ('roof', (.5, .22, .16)), ('snow', (.93, .95, .98)),
        ('glassR', (1, .3, .2)), ('glassB', (.3, .4, 1)), ('glassY', (1, .8, .3)), ('dark', (.05, .05, .06)), ('wood', (.33, .22, .15)),
        ('ochre', (.86, .66, .36)), ('iron', (.12, .12, .13)), ('ice', (.82, .88, .95)), ('glassW', (1, .7, .35)),
        ('plank', (.48, .32, .2)), ('tile', (.18, .4, .26)), ('earth', (.3, .26, .22)), ('pewter', (.6, .62, .64)), ('plaster', (.9, .86, .78)), ('leather', (.35, .22, .14)), ('fire', (1, .5, .2)), ('cloth', (.45, .12, .12))]
MI = {n: i for i, (n, _) in enumerate(MATS)}

LAY = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'walls.json')))
RV = LAY['rv']; TOWN = LAY['town']; CAS = LAY['castle']
def sstep(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def segDist(px, pz, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]; l = dx * dx + dz * dz
    t = max(0, min(1, ((px - a[0]) * dx + (pz - a[1]) * dz) / l))
    return math.hypot(px - a[0] - t * dx, pz - a[1] - t * dz)
def riverDist(x, z): return min(segDist(x, z, RV[i], RV[i + 1]) for i in range(len(RV) - 1))
def inPoly(x, z, P):
    c = False; j = len(P) - 1
    for i in range(len(P)):
        xi, zi = P[i]; xj, zj = P[j]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi: c = not c
        j = i
    return c
def groundH(x, z):
    h = 0; nb = -46 + (-170 + 46) * sstep(-118, -150, x); n = sstep(nb, nb - 24, z)
    if n > 0:
        c = 62 * math.exp(-((x - CAS["x"]) ** 2 + (z - CAS["z"]) ** 2) / (2 * 40 * 40))
        side = min(60, (nb - z) * .3) + 3 * math.sin(x * .05) + 2 * math.sin(x * .13 + z * .07)
        h += n * max(c, side * .8)
    s = sstep(345, 390, z)
    if s > 0: h += s * (min(45, (z - 345) * .35) + 2 * math.sin(x * .07))
    w = sstep(-345, -390, x)
    if w > 0: h += w * (min(45, (-x - 345) * .35) + 2 * math.sin(z * .06))
    e = sstep(300, 350, x) * sstep(120, 60, z)
    if e > 0: h += e * min(35, (x - 300) * .3)
    h += 2.4 * sstep(-6, -38, z) * sstep(-136, -122, x) * sstep(-38, -54, x)
    d = riverDist(x, z); quay = inPoly(x, z, TOWN) and d < 9
    h -= 2.4 * (1 - (sstep(5.35, 5.75, d) if quay else sstep(4, 7, d)))
    return h

class LB:
    """Bauen in lokalen Koordinaten (Ursprung o, Drehung ang um die Hochachse)."""
    def __init__(s, b, o, ang): s.b = b; s.o = Vector(o); s.R = Matrix.Rotation(ang, 3, 'Y')
    def P(s, p): return s.o + s.R @ Vector(p)
    def box(s, c, sz, m, R=None): s.b.box(s.P(c), sz, m, s.R @ R if R is not None else s.R)
    def beam(s, a, c, t, d, m, up=(0, 1, 0)): s.b.beam(s.P(a), s.P(c), t, d, m, up=tuple(s.R @ Vector(up)))
    def poly(s, pts, m): s.b.poly([s.P(p) for p in pts], m)

class B:
    def __init__(s): s.bm = bmesh.new()
    def _face(s, V, m):
        try: f = s.bm.faces.new(V); f.material_index = MI[m]
        except ValueError: pass
    def box(s, c, sz, m, R=None):
        hx, hy, hz = sz[0] / 2, sz[1] / 2, sz[2] / 2
        P = [Vector((x, y, z)) for x in (-hx, hx) for y in (-hy, hy) for z in (-hz, hz)]
        if R is not None: P = [R @ p for p in P]
        V = [s.bm.verts.new(Vector(c) + p) for p in P]
        for f in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]: s._face([V[i] for i in f], m)
    def roty(s, a): return Matrix.Rotation(a, 3, 'Y')
    def prism(s, c, r, h, seg, m, r2=None, cap=True, a0=0.0, arc=2 * math.pi):
        """senkrechter Zylinder/Kegelstumpf (y oben)."""
        r2 = r if r2 is None else r2; full = arc >= 2 * math.pi - 1e-6
        n = seg if full else seg + 1
        lo = [s.bm.verts.new(Vector(c) + Vector((math.cos(a0 + arc * i / seg) * r, 0, math.sin(a0 + arc * i / seg) * r))) for i in range(n)]
        hi = [s.bm.verts.new(Vector(c) + Vector((math.cos(a0 + arc * i / seg) * r2, h, math.sin(a0 + arc * i / seg) * r2))) for i in range(n)]
        for i in range(seg):
            j = (i + 1) % n if full else i + 1
            s._face([lo[i], lo[j], hi[j], hi[i]], m)
        if cap:
            if r2 > 1e-4: s._face(hi[::-1] if full else hi[::-1] + [s.bm.verts.new(Vector(c) + Vector((0, h, 0)))], m)
            s._face(lo if full else lo + [s.bm.verts.new(Vector(c))], m)
    def cone(s, c, r, h, seg, m, a0=0.0):
        tip = s.bm.verts.new(Vector(c) + Vector((0, h, 0)))
        ring = [s.bm.verts.new(Vector(c) + Vector((math.cos(a0 + 2 * math.pi * i / seg) * r, 0, math.sin(a0 + 2 * math.pi * i / seg) * r))) for i in range(seg)]
        for i in range(seg): s._face([ring[(i + 1) % seg], ring[i], tip], m)
    def poly(s, pts, m):
        V = [s.bm.verts.new(Vector(p)) for p in pts]; s._face(V, m)
    def beam(s, a, b, t, d, m, up=(0, 1, 0)):
        a, b = Vector(a), Vector(b); dv = b - a; L = dv.length; x = dv.normalized()
        u = Vector(up) if abs(x.dot(Vector(up))) < .99 else Vector((1, 0, 0))
        z = x.cross(u).normalized(); y = z.cross(x)
        s.box((a + b) / 2, (L, t, d), m, Matrix((x, y, z)).transposed())
    def finish(s, name):
        bm = s.bm
        for v in bm.verts: v.co = Vector((v.co.x, -v.co.z, v.co.y))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        uv = bm.loops.layers.uv.new('UV')
        for f in bm.faces:
            n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for l in f.loops:
                p = l.vert.co; l[uv].uv = (p.y, p.z) if ax == 0 else ((p.x, p.z) if ax == 1 else (p.x, p.y))
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
        for n, c in MATS:
            m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True
            m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*c, 1); me.materials.append(m)
        return o

def gable_roof(b, cx, cz, W, D, y0, pitch, ang=0.0, mat='roof', snow=True, eo=.6, ez=.5):
    """Satteldach, First längs lokaler z-Achse, um y gedreht (ang)."""
    R = Matrix.Rotation(ang, 3, 'Y'); rh = W / 2 * pitch; a = math.atan(pitch)
    Ls = math.hypot(W / 2 + eo, (W / 2 + eo) * pitch)
    P = lambda x, y, z: Vector((cx, 0, cz)) + R @ Vector((x, y, z))
    for sd in (-1, 1):
        mid = Vector((sd * (W / 2 + eo) / 2, y0 + rh - (W / 2 + eo) * pitch / 2, 0))
        Rs = R @ Matrix.Rotation(sd * a, 3, 'Z').inverted() if False else R @ Matrix.Rotation(-sd * a, 3, 'Z')
        nrm = Rs @ Vector((0, 1, 0))
        c = P(*mid)
        b.box(c + nrm * .02, (Ls, .18, D + 2 * ez), mat, Rs)
        rows = int(Ls / .32)
        for r in range(rows):
            t = (r + .5) / rows - .5
            b.box(c + Rs @ Vector((t * Ls, 0, 0)) + nrm * .12, (.06, .05, D + 2 * ez), mat, Rs)
        if snow:
            to_r = (P(0, y0 + rh, 0) - P(sd * (W / 2 + eo), y0 - eo * pitch, 0)).normalized()
            sl = Ls * .66
            b.box(c + to_r * (Ls - sl) / 2 + nrm * .18, (sl, .12, D + 2 * ez - .1), 'snow', Rs)
    if snow: b.box(P(0, y0 + rh + .1, 0), (.32, .32, D + 2 * ez - .1), 'snow', R @ Matrix.Rotation(math.pi / 4, 3, 'Z'))
    return rh

def gable_wall(b, cx, cz, W, y0, rh, zoff, ang, mat):
    R = Matrix.Rotation(ang, 3, 'Y')
    pts = [Vector((-W / 2, y0, zoff)), Vector((W / 2, y0, zoff)), Vector((0, y0 + rh, zoff))]
    pts = [Vector((cx, 0, cz)) + R @ p for p in pts]
    b.poly(pts if zoff > 0 else pts[::-1], mat); b.poly(pts[::-1] if zoff > 0 else pts, mat)

def lancet(b, c, w, h, normal, mat_glass, frame='sand', tracery=True):
    """Spitzbogenfenster in einer Wand; c = Mitte unten, normal = Außennormale (x oder z)."""
    nx, nz = normal
    t = Vector((-nz, 0, nx))  # tangential
    n = Vector((nx, 0, nz)); c = Vector(c)
    pts = []
    for i in range(9):
        ang = math.pi * i / 8
        x = -math.cos(ang) * w / 2; y = h - w / 2 + math.sin(ang) * w / 2 * 1.25
        pts.append((x, y))
    shape = [(-w / 2, 0)] + pts + [(w / 2, 0)]
    gl = [c + t * x + Vector((0, y, 0)) + n * .03 for x, y in shape]
    b.poly(gl if (nx + nz) > 0 else gl[::-1], mat_glass)
    for i in range(len(shape) - 1):
        a = c + t * shape[i][0] + Vector((0, shape[i][1], 0)) + n * .1
        e = c + t * shape[i + 1][0] + Vector((0, shape[i + 1][1], 0)) + n * .1
        b.beam(a, e, .22, .3, frame)
    if tracery:
        b.beam(c + n * .08 + Vector((0, 0, 0)), c + n * .08 + Vector((0, h - w * .3, 0)), .08, .1, frame)
        for k in range(1, 4):
            y = (h - w / 2) * k / 4
            b.beam(c + n * .08 + t * (-w / 2) + Vector((0, y, 0)), c + n * .08 + t * (w / 2) + Vector((0, y, 0)), .05, .06, 'iron')

def arch_recess(b, c, w, h, normal, depth=.6, mat='dark', ring='stone'):
    """Rundbogige Öffnung (dunkle Fläche) mit Steinring."""
    nx, nz = normal; t = Vector((-nz, 0, nx)); n = Vector((nx, 0, nz)); c = Vector(c)
    pts = [(-w / 2, 0)] + [(-math.cos(math.pi * i / 10) * w / 2, h - w / 2 + math.sin(math.pi * i / 10) * w / 2) for i in range(11)] + [(w / 2, 0)]
    V = [c + t * x + Vector((0, y, 0)) + n * .02 for x, y in pts]
    b.poly(V if (nx + nz) > 0 else V[::-1], mat)
    for i in range(1, len(pts) - 2):
        a = c + t * pts[i][0] * 1.08 + Vector((0, pts[i][1] * 1.0 + .06, 0)) + n * .1
        e = c + t * pts[i + 1][0] * 1.08 + Vector((0, pts[i + 1][1] + .06, 0)) + n * .1
        b.beam(a, e, .3, .22, ring)

def church(b):
    C = LAY['church']; cx, cz, L, W, H, tw, th, tx = C['cx'], C['cz'], C['L'], C['W'], C['H'], C['tw'], C['th'], C['tx']
    k = H / 12; k_ = k; ar = 5.7 * W / 12
    b.box((cx, H / 2, cz), (L, H, W), 'sand')
    b.box((cx, .4, cz), (L + .4, .8, W + .4), 'stone')
    nb = round((L - 2.4) / 4.8); st = (L - 2.4) / nb
    for i in range(nb + 1):
        x = cx - L / 2 + 1.2 + i * st
        for sd in (-1, 1):
            z = cz + sd * (W / 2 + .55)
            b.box((x, 4 * k, z), (1.0, 8 * k, 1.1), 'sand'); b.box((x, 9 * k, cz + sd * (W / 2 + .35)), (.9, 3 * k, .7), 'sand')
            b.box((x, 10.6 * k, cz + sd * (W / 2 + .3)), (1.0, .3, .8), 'stone')
    cols = ['glassR', 'glassB', 'glassY']
    for i in range(nb):
        x = cx - L / 2 + 1.2 + (i + .5) * st
        for sd in (-1, 1): lancet(b, (x, 3.4 * k, cz + sd * W / 2), 1.7, 6.0 * k, (0, sd), cols[i % 3])
    b.box((cx, H + .25, cz), (L + .3, .5, W + .3), 'stone')
    gable_roof(b, cx, cz, W, L, H, 1.3, ang=math.pi / 2)
    gable_wall(b, cx, cz, W, H, W / 2 * 1.3, L / 2, math.pi / 2, 'sand'); gable_wall(b, cx, cz, W, H, W / 2 * 1.3, -L / 2, math.pi / 2, 'sand')
    # Chor (halbes Achteck)
    ax = cx + L / 2
    b.prism((ax, 0, cz), ar, H - 1, 8, 'sand', a0=-math.pi / 2, arc=math.pi, cap=False)
    for i in range(5):
        a = -math.pi / 2 + math.pi * i / 4
        b.box((ax + math.cos(a) * (ar + .4), 4.5 * k, cz + math.sin(a) * (ar + .4)), (1.0, 9 * k, 1.0), 'sand', b.roty(-a))
    for i in range(4):
        a = -math.pi / 2 + math.pi * (i + .5) / 4
        lancet(b, (ax + math.cos(a) * (ar - .15), 3.4 * k, cz + math.sin(a) * (ar - .15)), 1.3, 5.2 * k, (math.cos(a), math.sin(a)), cols[(i + 1) % 3], tracery=False)
    b.prism((ax, H - 1, cz), ar + .6, 0.01, 8, 'slate', r2=.2, a0=-math.pi / 2, arc=math.pi, cap=False)
    b.cone((ax, H - 1, cz), .01, .01, 3, 'slate')
    # Kegeldach des Chors
    seg = 8
    for i in range(seg):
        a1 = -math.pi / 2 + math.pi * i / seg; a2 = -math.pi / 2 + math.pi * (i + 1) / seg
        p1 = (ax + math.cos(a1) * (ar + .6), H - 1, cz + math.sin(a1) * (ar + .6)); p2 = (ax + math.cos(a2) * (ar + .6), H - 1, cz + math.sin(a2) * (ar + .6))
        b.poly([p2, p1, (ax, H + 6.5, cz)], 'roof'); b.poly([p1, p2, (ax, H + 6.5, cz)], 'roof')
    # Westturm
    b.box((tx, th / 2, cz), (tw, th, tw), 'sand')
    for y in (th * .3, th * .6, th - .3): b.box((tx, y, cz), (tw + .4, .35, tw + .4), 'stone')
    for sx in (-1, 1):
        for sz in (-1, 1): b.box((tx + sx * (tw / 2 + .15), th * .35, cz + sz * (tw / 2 + .15)), (.9, th * .7, .9), 'sand')
    for nrm in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for o in (-1, 1):
            p = Vector((tx, th * .74, cz)) + Vector((nrm[0], 0, nrm[1])) * (tw / 2) + Vector((-nrm[1], 0, nrm[0])) * o * 1.4
            lancet(b, p, 1.1, 4.0, nrm, 'dark', tracery=False)
            for k in range(5):
                q = p + Vector((0, .6 + k * .6, 0)) + Vector((nrm[0], 0, nrm[1])) * .06
                b.box(q, (1.0 if nrm[1] else .08, .08, .08 if nrm[1] else 1.0), 'wood')
    # Helm
    sp = 8
    for i in range(sp):
        a1 = 2 * math.pi * i / sp + math.pi / 8; a2 = 2 * math.pi * (i + 1) / sp + math.pi / 8
        r = tw * .69
        p1 = (tx + math.cos(a1) * r, th, cz + math.sin(a1) * r); p2 = (tx + math.cos(a2) * r, th, cz + math.sin(a2) * r)
        b.poly([p2, p1, (tx, th + 15, cz)], 'slate')
        mid = ((p1[0] + p2[0]) / 2, th, (p1[2] + p2[2]) / 2)
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.box((tx + sx * tw * .46, th + .8, cz + sz * tw * .46), (.7, 1.6, .7), 'sand'); b.cone((tx + sx * tw * .46, th + 1.6, cz + sz * tw * .46), .55, 2.2, 4, 'slate', a0=math.pi / 4)
    b.box((tx, th + 15.3, cz), (.12, 1.4, .12), 'iron'); b.box((tx, th + 15.6, cz), (.8, .1, .1), 'iron')
    # Portal (Westseite)
    px = tx - tw / 2
    arch_recess(b, (px - .02, 0, cz), 2.6, 4.2, (-1, 0), ring='sand')
    for k in range(3): b.box((px - .6 - k * .5, .1 + k * .0, cz), (.5, .2 - k * .0, 4.5 - k * .6), 'stone')

    # --- Details: Archivolten am Westportal, Tympanon, Säulen
    for k in range(1, 4):
        rr = 1.3 + k * .32; n = 14
        for i in range(n):
            a1 = math.pi * i / n; a2 = math.pi * (i + 1) / n
            p1 = (px - .05 - k * .12, 4.2 - 1.3 + math.sin(a1) * rr, cz - math.cos(a1) * rr); p2 = (px - .05 - k * .12, 4.2 - 1.3 + math.sin(a2) * rr, cz - math.cos(a2) * rr)
            b.beam(p1, p2, .26, .3, 'sand' if k % 2 else 'stone', up=(1, 0, 0))
        for sz in (-1, 1):
            b.prism((px - .1 - k * .12, 0, cz + sz * rr), .15, 2.9, 8, 'sand')
            b.box((px - .1 - k * .12, 2.95, cz + sz * rr), (.42, .22, .42), 'stone')
    tym = [(px - .04, 2.9, cz - 1.3)] + [(px - .04, 2.9 + math.sin(math.pi * i / 12) * 1.3, cz - math.cos(math.pi * i / 12) * 1.3) for i in range(13)]
    b.poly(tym[::-1], 'sand')
    b.box((px - .07, 3.35, cz), (.06, .9, .08), 'stone'); b.box((px - .07, 3.55, cz), (.06, .08, .6), 'stone')
    # --- Turmuhren und Gurt
    for nrm in ((-1, 0), (0, 1)):
        n = Vector((nrm[0], 0, nrm[1])); c = Vector((tx, th * .56, cz)) + n * (tw / 2 + .06)
        b.box(c, (1.9 if nrm[1] else .08, 1.9, .08 if nrm[1] else 1.9), 'stone')
        b.box(c + n * .05, (1.6 if nrm[1] else .06, 1.6, .06 if nrm[1] else 1.6), 'ochre')
        b.box(c + n * .1 + Vector((0, .3, 0)), (.08 if nrm[1] else .06, .62, .06 if nrm[1] else .08), 'iron')
        b.box(c + n * .1 + Vector((.22 * abs(nrm[1]), .0, .22 * abs(nrm[0]))), (.48 if nrm[1] else .06, .07, .06 if nrm[1] else .48), 'iron')
    # --- Gauben im Turmhelm
    for k in range(4):
        a = math.pi / 2 * k; dx, dz = math.cos(a), math.sin(a); r = tw * .69 * (1 - 3.2 / 15) - .5
        c = Vector((tx + dx * r, th + 3.2, cz + dz * r))
        b.box(c + Vector((0, .6, 0)), (1.2 if dz else 1.3, 1.2, 1.3 if dz else 1.2), 'sand')
        b.box(c + Vector((dx * .66, .55, dz * .66)), (.5 if dz else .04, .8, .04 if dz else .5), 'dark')
        gable_roof(b, c.x, c.z, 1.5, 1.6, c.y + 1.2, 1.1, ang=a + math.pi / 2, mat='slate', eo=.1, ez=.15)
    b.prism((tx, th + 15.9, cz), .22, .44, 8, 'pewter', r2=.22)
    # --- Dachreiter über dem Ostende des Langhauses
    dx_ = cx + L / 2 - 3.5; ry = H + W / 2 * 1.3 - .6
    b.prism((dx_, ry, cz), .95, 2.6, 8, 'wood'); b.prism((dx_, ry + .9, cz), .97, 1.2, 8, 'dark', cap=False)
    for i in range(8):
        a = math.pi * 2 * i / 8; b.box((dx_ + math.cos(a) * .95, ry + 1.5, cz + math.sin(a) * .95), (.14, 1.25, .14), 'wood')
    b.cone((dx_, ry + 2.6, cz), 1.25, 5.0, 8, 'slate'); b.box((dx_, ry + 7.9, cz), (.08, .9, .08), 'iron'); b.box((dx_, ry + 8.05, cz), (.5, .07, .07), 'iron')
    # --- Südliche Vorhalle mit Giebel und Rundfenster
    vx = cx - 4.0; vz = cz + W / 2; vd = 2.6; vw = 4.4; vh = 4.2
    b.box((vx, vh / 2, vz + vd / 2), (vw, vh, vd), 'sand'); b.box((vx, .3, vz + vd / 2), (vw + .3, .6, vd + .3), 'stone')
    arch_recess(b, (vx, 0, vz + vd + .01), 2.2, 3.3, (0, 1), ring='stone')
    gable_roof(b, vx, vz + vd / 2 + .2, vw, vd + .6, vh, 1.15, ang=0, eo=.3, ez=.2)
    gable_wall(b, vx, vz + vd / 2 + .2, vw, vh, vw / 2 * 1.15, (vd + .6) / 2 - .05, 0, 'sand')
    rc = Vector((vx, vh + .95, vz + vd + .5)); n = 16
    for i in range(n):
        a1 = 2 * math.pi * i / n; a2 = 2 * math.pi * (i + 1) / n
        b.beam(rc + Vector((math.cos(a1) * .55, math.sin(a1) * .55, 0)), rc + Vector((math.cos(a2) * .55, math.sin(a2) * .55, 0)), .14, .14, 'stone', up=(0, 0, 1))
    b.poly([rc + Vector((math.cos(2 * math.pi * i / n) * .5, math.sin(2 * math.pi * i / n) * .5, -.02)) for i in range(n)], 'glassR')
    # --- Schneehauben auf den Strebepfeilern
    for i in range(nb + 1):
        x = cx - L / 2 + 1.2 + i * st
        for sd in (-1, 1): b.box((x, 10.8 * k_ + .2, cz + sd * (W / 2 + .3)), (.9, .12, .7), 'snow')

def rathaus(b):
    Rh = LAY['rathaus']; x, z, w, d = Rh['x'], Rh['z'], Rh['w'], Rh['d']; q = w / 16
    b.box((x, 1.8, z), (w, 3.6, d), 'stone')
    b.box((x, 5.1, z), (w, 3, d), 'ochre'); b.box((x, 8.1, z), (w, 3, d), 'ochre')
    for y in (3.6, 6.6, 9.6): b.box((x, y, z), (w + .3, .28, d + .3), 'stone')
    for sx in (-1, 1):
        for sz in (-1, 1):
            for k in range(8): b.box((x + sx * (w / 2 - .25), 3.8 + k * .73, z + sz * (d / 2 - .25)), (.62 if k % 2 else .5, .36, .62 if k % 2 == 0 else .5), 'stone')
    for i, ox in enumerate((-5 * q, 0, 5 * q)):
        arch_recess(b, (x + ox, 0, z + d / 2 + .01), 3.0, 3.3, (0, 1), ring='stone')
    def ren_window(c, normal, lit=True):
        nx, nz = normal; t = Vector((-nz, 0, nx)); n = Vector((nx, 0, nz)); c = Vector(c)
        b.box(c + n * .03, (1.1 if nz else .04, 1.5, .04 if nz else 1.1), 'glassW' if lit else 'dark')
        for s in (-1, 1): b.box(c + t * s * .62 + n * .09, (.18 if nz else .16, 1.8, .16 if nz else .18), 'stone')
        for s in (-1, 1): b.box(c + Vector((0, s * .83, 0)) + n * .09, (1.42 if nz else .16, .18, .16 if nz else 1.42), 'stone')
        b.box(c + n * .1, (.1 if nz else .1, 1.5, .1), 'stone'); b.box(c + Vector((0, .25, 0)) + n * .1, (1.1 if nz else .1, .1, .1 if nz else 1.1), 'stone')
    for fy in (5.1, 8.1):
        for ox in (-6 * q, -3.2 * q, 3.2 * q, 6 * q):
            ren_window((x + ox, fy, z + d / 2), (0, 1)); ren_window((x + ox, fy, z - d / 2), (0, -1), lit=False)
        for oz in (-2.4, 2.4):
            for sx in (-1, 1): ren_window((x + sx * w / 2, fy, z + oz), (sx, 0), lit=sx > 0)
    # Erker
    ez = z + d / 2 + .7
    b.box((x, 6.5, ez), (2.8, 3.4, 1.4), 'ochre'); b.box((x, 4.6, ez - .1), (2.4, .4, 1.2), 'stone'); b.box((x, 4.2, ez - .2), (1.8, .4, 1.0), 'stone')
    ren_window((x, 6.5, ez + .7), (0, 1))
    for sx in (-1, 1): ren_window((x + sx * 1.4, 6.5, ez), (sx, 0))
    b.cone((x, 8.2, ez), 2.1, 1.8, 4, 'slate', a0=math.pi / 4)
    # Dach + Treppengiebel
    gable_roof(b, x, z, d, w, 9.6, 1.2, ang=math.pi / 2)
    for sx in (-1, 1):
        for i in range(5):
            bw = d - i * 2
            b.box((x + sx * (w / 2 + .05), 9.6 + i * 1.2 + .6, z), (.8, 1.2, bw + .2), 'ochre')
            b.box((x + sx * (w / 2 + .05), 9.6 + (i + 1) * 1.2 + .05, z + bw / 2 - .25), (.9, .12, .7), 'stone')
            b.box((x + sx * (w / 2 + .05), 9.6 + (i + 1) * 1.2 + .05, z - bw / 2 + .25), (.9, .12, .7), 'stone')
            b.box((x + sx * (w / 2 + .05), 9.6 + (i + 1) * 1.2 + .14, z + bw / 2 - .25), (.85, .1, .65), 'snow')
            b.box((x + sx * (w / 2 + .05), 9.6 + (i + 1) * 1.2 + .14, z - bw / 2 + .25), (.85, .1, .65), 'snow')
        ren_window((x + sx * (w / 2 + .45), 11.5, z), (sx, 0), lit=False)
    for ox in (-3.5 * q, 3.5 * q):
        dx = x + ox; dz = z + d / 2 - 1.0
        b.box((dx, 11.2, dz), (1.6, 1.6, 1.8), 'ochre'); ren_window((dx, 11.2, dz + .9), (0, 1))
        gable_roof(b, dx, dz + .2, 1.8, 2.2, 12.0, 1.0, ang=0, eo=.2, ez=.1)

    # --- Dachreiter mit Ratsglocke
    ry = 9.6 + d / 2 * 1.2 - .5
    b.prism((x, ry, z), .9, 2.0, 8, 'ochre'); b.prism((x, ry + .9, z), .92, 1.0, 8, 'dark', cap=False)
    for i in range(8):
        a = math.pi * 2 * i / 8; b.box((x + math.cos(a) * .9, ry + 1.4, z + math.sin(a) * .9), (.14, 1.05, .14), 'wood')
    b.prism((x, ry + 1.15, z), .32, .55, 8, 'pewter', r2=.14)
    b.cone((x, ry + 2.0, z), 1.15, 3.8, 8, 'slate'); b.prism((x, ry + 5.8, z), .16, .32, 8, 'pewter', r2=.16); b.box((x, ry + 6.4, z), (.06, .8, .06), 'iron')
    # --- Reichswappen (schwarzer Adler auf Gold) unter dem Erker
    wc = Vector((x, 4.95, ez + .72))
    b.box(wc, (1.1, 1.25, .08), 'stone'); b.box(wc + Vector((0, 0, .05)), (.92, 1.05, .04), 'ochre')
    E = [((0, .18), (.12, .5)), ((0, -.12), (.14, .34)), ((-.26, .14), (.36, .12)), ((.26, .14), (.36, .12)), ((-.34, .02), (.18, .24)), ((.34, .02), (.18, .24)), ((-.1, -.36), (.06, .18)), ((.1, -.36), (.06, .18)), ((0, .44), (.1, .1))]
    for (ex, ey), (sx_, sy_) in E: b.box(wc + Vector((ex, ey, .08)), (sx_, sy_, .03), 'iron')
    # --- Säulen mit Kapitellen zwischen den Lauben
    for ox in (-2.5 * q - .4, 2.5 * q + .4):
        for zz in (z + d / 2 + .12,):
            b.prism((x + ox, 0, zz), .3, 3.0, 10, 'stone'); b.box((x + ox, 3.1, zz), (.8, .25, .5), 'stone'); b.box((x + ox, .12, zz), (.75, .24, .75), 'stone')
    # --- Traufgesims mit Konsolen an der Marktseite
    for i in range(int(w / .9)):
        b.box((x - w / 2 + .45 + i * .9, 9.45, z + d / 2 + .18), (.2, .3, .4), 'stone')

def bridge(b0):
    A, Bq = LAY['bridge']['a'], LAY['bridge']['b']; ln = math.hypot(Bq[0] - A[0], Bq[1] - A[1])
    b = LB(b0, ((A[0] + Bq[0]) / 2, 0, (A[1] + Bq[1]) / 2), math.atan2(Bq[0] - A[0], Bq[1] - A[1]))
    x, zc, half = 0.0, 0.0, ln / 2
    by = lambda z: .35 + 1.85 * (1 - ((z - zc) / half) ** 2)
    hs = half * .31; spans = [(zc - 2.0 - hs, hs), (zc + 2.0 + hs, hs)]; WL, RISE = -1.15, 2.25
    def arch_y(z):
        for c, h in spans:
            if abs(z - c) < h: return WL + math.sqrt(max(0, 1 - ((z - c) / h) ** 2)) * RISE
        return 9
    step = .25; z = zc - half
    while z < zc + half - 1e-6:
        zm = z + step / 2; top = by(zm) - .04; bot = max(-1.9, min(arch_y(zm), top - .45))
        b.box((x, (top + bot) / 2, zm), (5.6, top - bot, step + .02), 'stone')
        for sx in (-1, 1):
            b.box((x + sx * 2.62, top + .44, zm), (.42, .96, step + .02), 'stone')        # Brüstung
        z += step
    # glatte Oberflächen (Fahrbahn, Gesims, Abdeckplatten) als durchgehende Bänder statt Stufen
    def band(x0, x1, yo, t, m, top=True, sides=True):
        N = 70
        for i in range(N):
            z0 = zc - half + 2 * half * i / N; z1 = zc - half + 2 * half * (i + 1) / N; y0 = by(z0) + yo; y1 = by(z1) + yo
            if top: b.poly([(x0, y0, z0), (x0, y1, z1), (x1, y1, z1), (x1, y0, z0)], m)
            if sides:
                b.poly([(x1, y0, z0), (x1, y1, z1), (x1, y1 - t, z1), (x1, y0 - t, z0)], m)
                b.poly([(x0, y0 - t, z0), (x0, y1 - t, z1), (x0, y1, z1), (x0, y0, z0)], m)
                b.poly([(x0, y0 - t, z0), (x1, y0 - t, z0), (x1, y1 - t, z1), (x0, y1 - t, z1)][::-1], m)
    band(-2.4, 2.4, .03, .05, 'snow', sides=False)
    for sx in (-1, 1):
        xa, xb = sorted((sx * 2.33, sx * 2.91))
        band(xa, xb, 1.06, .13, 'sand'); band(xa + .05, xb - .05, 1.13, .07, 'snow')
        xa, xb = sorted((sx * 2.82, sx * 3.0)); band(xa, xb, -.12, .2, 'sand')
    # Bogensteine (Keilsteine) an beiden Ansichtsseiten, im Wechsel lang/kurz
    for c, h in spans:
        n = 17
        for i in range(n):
            a1 = math.pi * i / n; a2 = math.pi * (i + 1) / n
            for sx in (-1, 1):
                p1 = (x + sx * 2.84, WL + math.sin(a1) * RISE, c - math.cos(a1) * h); p2 = (x + sx * 2.84, WL + math.sin(a2) * RISE, c - math.cos(a2) * h)
                b.beam(p1, p2, .55 if i % 2 else .38, .14, 'sand', up=(1, 0, 0))
        # Laibung (Unterseite des Bogens) als Steinband
        for i in range(n):
            a1 = math.pi * i / n; a2 = math.pi * (i + 1) / n
            p1 = (x, WL + math.sin(a1) * RISE - .04, c - math.cos(a1) * h); p2 = (x, WL + math.sin(a2) * RISE - .04, c - math.cos(a2) * h)
            b.beam(p1, p2, .1, 5.5, 'stone', up=(1, 0, 0))
    # Mittelpfeiler mit Wellenbrechern auf beiden Seiten
    b.box((x, -.9, zc), (5.6, 2.2, 4.0), 'stone')
    for sd in (-1, 1):
        X0 = x + sd * 2.8; X1 = x + sd * 5.0
        for y0, y1 in ((-1.9, .55),):
            q = [(X0, y0, zc - 2.0), (X0, y0, zc + 2.0), (X1, y0, zc)]
            b.poly(q if sd < 0 else q[::-1], 'stone')
            for i in range(3):
                a_, c_ = q[i], q[(i + 1) % 3]
                quad = [a_, c_, (c_[0], y1, c_[2]), (a_[0], y1, a_[2])]
                b.poly(quad if sd > 0 else quad[::-1], 'stone')
            top = [(X0, y1, zc - 2.0), (X0, y1, zc + 2.0), (X1, y1, zc)]
            b.poly(top[::-1] if sd < 0 else top, 'stone')
        # Steinhaube auf dem Wellenbrecher (Pyramide über dem Dreieck)
        tq = [(X0, .55, zc - 2.0), (X0, .55, zc + 2.0), (X1, .55, zc)]; ap = ((X0 * 2 + X1) / 3, 1.5, zc)
        for i in range(3):
            tri = [tq[i], tq[(i + 1) % 3], ap]
            b.poly(tri if sd > 0 else tri[::-1], 'sand')
    # Kanzel über dem Wellenbrecher (Standplatz der Brückenkapelle, Kragsteine darunter)
    b.box((x + 4.2, 1.28, zc), (2.9, 1.5, 3.9), 'stone')
    for k in range(-3, 4): b.box((x + 5.55, .45, zc + k * .55), (.3, .35, .25), 'sand')
    b.box((x + 4.2, 2.06, zc), (3.0, .08, 4.0), 'sand')
    # Widerlager / Ufermauerköpfe
    for e in (-1, 1):
        b.box((x, -.7, zc + e * (half - .9)), (6.4, 2.6, 2.0), 'stone')
        for sx in (-1, 1): b.box((x + sx * 3.05, .9, zc + e * (half - .45)), (.7, 1.6, .7), 'sand')

def walls(b, data):
    W = data['walls']
    for wl in W:
        (ax, az), (cx, cz) = wl[0], wl[1]; top = wl[2] if len(wl) > 2 else 7
        dx, dz = cx - ax, cz - az; L = math.hypot(dx, dz)
        if L < .5: continue
        mx, mz = (ax + cx) / 2, (az + cz) / 2
        ang = math.atan2(dx, dz)
        R = Matrix.Rotation(ang, 3, 'Y')
        base = min(groundH(ax, az), groundH(cx, cz), 0) - 1.5; g = top - 7
        b.box((mx, (base + 6.3 + g) / 2, mz), (1.6, 6.3 + g - base, L + .05), 'stone', R)
        # Wehrgang-Brüstung außen mit Zinnen, innen niedrige Mauer
        mid = Vector((mx, 0, mz)); tz = Vector((dx, 0, dz)).normalized(); nn = Vector((tz.z, 0, -tz.x))
        q = mid + nn * 3
        if inPoly(q.x, q.z, TOWN): nn = -nn
        b.box(mid + nn * .55 + Vector((0, 6.75 + g, 0)), (.5, .9, L), 'stone', R)
        k = 0; t = .45
        while t < L - .3:
            p = Vector((ax, 0, az)) + tz * t + nn * .55
            b.box(p + Vector((0, 7.75 + g, 0)), (.55, 1.1, .85), 'stone', R)
            if k % 2 == 0: b.box(p + Vector((0, 7.6 + g, 0)) + nn * .29, (.02, .55, .1), 'dark', R)
            b.box(p + Vector((0, 8.35 + g, 0)), (.6, .1, .9), 'snow', R)
            t += 1.7; k += 1
        b.box(mid - nn * .65 + Vector((0, 6.6 + g, 0)), (.3, .6, L), 'stone', R)
        b.box(mid + Vector((0, 6.35 + g, 0)), (.9, .08, L), 'snow', R)
    for T in data['towers']:
        x, z, r, h = T['x'], T['z'], T['r'], T['h']
        base = min(groundH(x, z), 0) - 1; g = max(0, groundH(x, z))
        b.prism((x, base, z), r * 1.06, h - base, 16, 'stone', r2=r)
        b.prism((x, h - .2, z), r + .25, .35, 16, 'stone')
        for k in range(6):
            a = 2 * math.pi * k / 6 + .3
            for y in (4 + g, 8.5 + g):
                b.box((x + math.cos(a) * (r + .02), y, z + math.sin(a) * (r + .02)), (.12, .7, .12), 'dark', b.roty(-a))
        b.cone((x, h + .15, z), r + .7, r * 1.8, 16, 'slate')
        b.cone((x, h + .15 + r * .9, z), (r + .7) * .5 + .05, r * .9 + .05, 16, 'snow')
    for G in data['gates']:
        x, z, ang = G['x'], G['z'], G['ang']
        R = Matrix.Rotation(ang, 3, 'Y'); Wd, P, D, H = 4.4, 2.6, 7, 13
        g0 = max(0, groundH(x, z)); loc = lambda lx, ly, lz: Vector((x, g0, z)) + R @ Vector((lx, ly, lz))
        for sd in (-1, 1): b.box(loc(sd * (Wd / 2 + P / 2), H / 2 - 1, 0), (P, H + 2, D), 'stone', R)
        b.box(loc(0, 4.8 + (H - 4.8) / 2, 0), (Wd, H - 4.8, D), 'stone', R)
        for sz in (-1, 1):
            for i in range(9):
                a1 = math.pi * i / 9; a2 = math.pi * (i + 1) / 9
                p1 = loc(-math.cos(a1) * Wd / 2, 3.0 + math.sin(a1) * 1.8, sz * (D / 2 + .05)); p2 = loc(-math.cos(a2) * Wd / 2, 3.0 + math.sin(a2) * 1.8, sz * (D / 2 + .05))
                b.beam(p1, p2, .35, .25, 'sand')
            for wx in (-2.2, 2.2):
                b.box(loc(wx, 9.5, sz * (D / 2 + .02)), (.7, 1.0, .06), 'glassW' if sz > 0 and wx < 0 else 'dark', R)
        for y in (H - .2,): b.box(loc(0, y, 0), (Wd + 2 * P + .4, .4, D + .4), 'stone', R)
        tw = Wd + 2 * P + .6
        for i in range(4):
            a1 = math.pi / 4 + math.pi / 2 * i; a2 = a1 + math.pi / 2
            rr = tw * .72
            p1 = loc(math.cos(a1) * rr, H, math.sin(a1) * rr * D / tw * 1.0); p2 = loc(math.cos(a2) * rr, H, math.sin(a2) * rr * D / tw)
            b.poly([p1, p2, loc(0, H + 6, 0)], 'slate'); b.poly([p2, p1, loc(0, H + 6, 0)], 'slate')

def castle(b):
    x, z = CAS['x'], CAS['z']; g = groundH(x, z)
    b.prism((x, g - 3, z), 5.4, 26, 20, 'stone', r2=5.0)
    b.prism((x, g + 22.6, z), 5.9, 1.2, 20, 'stone')
    for k in range(14):
        a = 2 * math.pi * k / 14
        b.box((x + math.cos(a) * 5.6, g + 24.4, z + math.sin(a) * 5.6), (.7, 1.2, .9), 'stone', b.roty(-a))
        b.box((x + math.cos(a) * 5.6, g + 25.05, z + math.sin(a) * 5.6), (.75, .1, .95), 'snow', b.roty(-a))
    for k in range(5):
        a = 2 * math.pi * k / 5
        b.box((x + math.cos(a) * 5.25, g + 10 + k * 2.5, z + math.sin(a) * 5.25), (.15, .9, .15), 'dark', b.roty(-a))
    N, Rr = 12, 15; prev = None
    for i in range(N + 1):
        a = i / N * math.pi * 2 + math.pi / 2 + .26
        p = (x + math.cos(a) * Rr, z + math.sin(a) * Rr * 1.25)
        if prev and i != 12:
            (a1, b1), (a2, b2) = prev, p
            dx, dz = a2 - a1, b2 - b1; L = math.hypot(dx, dz); ang = math.atan2(dx, dz)
            base = min(groundH(a1, b1), groundH(a2, b2)) - 3; top = max(groundH(a1, b1), groundH(a2, b2)) + 5
            R = Matrix.Rotation(ang, 3, 'Y')
            b.box(((a1 + a2) / 2, (top + base) / 2, (b1 + b2) / 2), (1.6, top - base, L), 'stone', R)
            t = .4; tz = Vector((dx, 0, dz)).normalized()
            while t < L - .3:
                q = Vector((a1, 0, b1)) + tz * t
                b.box(q + Vector((0, top + .5, 0)), (1.4, 1.0, .8), 'stone', R); b.box(q + Vector((0, top + 1.05, 0)), (1.45, .1, .85), 'snow', R)
                t += 1.6
        prev = p
    px, pz, pa = x + 7, z - 7, .3
    pb = groundH(x + 7, z - 6)
    R = Matrix.Rotation(pa, 3, 'Y')
    b.box((px, pb + 2.5, pz), (10, 9, 6), 'stone', R)
    for k in range(4):
        q = Vector((px, 0, pz)) + R @ Vector((-3.6 + k * 2.4, 0, 3.02))
        b.box(q + Vector((0, pb + 4.5, 0)), (.9 if True else .06, 1.4, .06), 'glassW' if k % 2 else 'dark', R)
    gable_roof(b, px, pz, 6, 10, pb + 7, 1.24, ang=pa + math.pi / 2)

def chapel(b):
    x, z = LAY['chapel']['x'], LAY['chapel']['z']
    b.box((x, 3, z), (6, 6, 10), 'sand'); b.box((x, .3, z), (6.4, .6, 10.4), 'stone')
    for i in range(3):
        zz = z - 3.3 + i * 3.3
        for sx in (-1, 1):
            b.box((x + sx * 3.4, 2.6, zz), (.8, 5.2, .7), 'sand')
        if i < 2:
            for sx in (-1, 1): lancet(b, (x + sx * 3, 1.8, zz + 1.65), 1.0, 3.2, (sx, 0), 'glassY', tracery=False)
    gable_roof(b, x, z, 6, 10, 6, 1.4)
    for sz in (-1, 1): gable_wall(b, x, z, 6, 6, 3 * 1.4, sz * 5, 0, 'sand')
    arch_recess(b, (x, 0, z + 5.01), 1.6, 2.6, (0, 1), ring='sand')
    b.box((x, 6 + 4.2 + .6, z + 3), (.9, 1.2, .9), 'wood'); b.cone((x, 6 + 4.2 + 1.2, z + 3), .9, 3.0, 6, 'slate')

def bake_export(o, path, samples=6):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples
    sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.light_settings.distance = .9
    me = o.data; ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); me.color_attributes.active_color = ca
    sc.render.bake.target = 'VERTEX_COLORS'
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='AO')
    n = len(ca.data); A = np.zeros(n * 4); ca.data.foreach_get('color', A); A = A.reshape(-1, 4)
    A[:, :3] = .6 + .4 * A[:, :3]; ca.data.foreach_set('color', A.ravel())
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_vertex_color='ACTIVE', export_normals=True, export_texcoords=True, export_materials='EXPORT', export_yup=True)

# ---------------- Innenräume ----------------
def room_shell(b, X, Z, w, d, h, wall='plank', floor='plank', ceil='plank', vault=False, panels=True):
    if floor == 'plank':
        for i in range(int(w / .3)):
            x = X - w / 2 + .15 + i * .3
            b.box((x, -.03, Z), (.29, .06, d), 'plank')
    else:
        for i in range(int(w / .8)):
            for j in range(int(d / .8)):
                b.box((X - w / 2 + .4 + i * .8 + (j % 2) * .2, -.04, Z - d / 2 + .4 + j * .8), (.76, .08, .76), floor)
    if not vault:
        b.box((X, h + .05, Z), (w, .1, d), ceil)
        for i in range(int(w / 1.2) + 1):
            b.box((X - w / 2 + .3 + i * 1.2, h - .14, Z), (.22, .26, d), 'wood')
    for sd, (cx, cz, L, along_x) in enumerate([(X, Z - d / 2, w, True), (X, Z + d / 2, w, True), (X - w / 2, Z, d, False), (X + w / 2, Z, d, False)]):
        if along_x: b.box((cx, h / 2, cz + (-.06 if sd == 0 else .06)), (L, h, .12), wall)
        else: b.box((cx + (-.06 if sd == 2 else .06), h / 2, cz), (.12, h, L), wall)
        if panels and wall in ('plank', 'plaster', 'ochre'):
            n = int(L / .9)
            for k in range(n):
                t = -L / 2 + .45 + k * L / n
                o = (.0 if along_x else 0)
                if along_x:
                    zz = cz + (.02 if sd == 0 else -.02)
                    b.box((cx + t, .65, zz), (L / n - .12, 1.1, .04), 'wood'); b.box((cx + t, .65, zz + (.02 if sd == 0 else -.02)), (L / n - .3, .85, .03), 'plank')
                else:
                    xx = cx + (.02 if sd == 2 else -.02)
                    b.box((xx, .65, cz + t), (.04, 1.1, L / n - .12), 'wood'); b.box((xx + (.02 if sd == 2 else -.02), .65, cz + t), (.03, .85, L / n - .3), 'plank')
            if along_x: b.box((cx, 1.25, cz + (.05 if sd == 0 else -.05)), (L, .08, .1), 'wood')
            else: b.box((cx + (.05 if sd == 2 else -.05), 1.25, cz), (.1, .08, L), 'wood')
    # Tür
    b.box((X, 1.15, Z + d / 2 - .03), (1.3, 2.3, .06), 'wood')
    for sx in (-1, 1): b.box((X + sx * .75, 1.2, Z + d / 2 - .06), (.2, 2.5, .12), 'wood')
    b.box((X, 2.5, Z + d / 2 - .06), (1.7, .2, .12), 'wood')

def table(b, x, z, L, W, y=.8, mat='plank'):
    b.box((x, y, z), (L, .1, W), mat)
    for sx in (-1, 1):
        b.box((x + sx * (L / 2 - .4), y / 2, z), (.12, y, W * .7), 'wood'); b.box((x + sx * (L / 2 - .4), .06, z), (.15, .12, W * .9), 'wood')
    b.box((x, .3, z), (L - .8, .1, .1), 'wood')

def bench(b, x, z, L, along_x=True):
    b.box((x, .45, z), (L, .07, .36) if along_x else (.36, .07, L), 'plank')
    for k in (-1, 1):
        if along_x: b.box((x + k * (L / 2 - .3), .22, z), (.08, .44, .3), 'wood')
        else: b.box((x, .22, z + k * (L / 2 - .3)), (.3, .44, .08), 'wood')

def candle(b, x, y, z):
    b.prism((x, y, z), .05, .05, 6, 'pewter'); b.prism((x, y + .05, z), .025, .2, 6, 'plaster'); b.box((x, y + .29, z), (.02, .05, .02), 'fire')

def chest(b, x, z, w=1.3, d=.65, h=.7, locks=1):
    b.box((x, h / 2, z), (w, h, d), 'wood'); b.box((x, h + .04, z), (w + .04, .08, d + .04), 'wood')
    for sx in (-.4, .4): b.box((x + sx * w, h / 2, z), (.06, h + .1, d + .03), 'iron')
    for k in range(locks): b.box((x - (locks - 1) * .15 + k * .3, h * .7, z + d / 2 + .02), (.12, .16, .03), 'iron')

def butzen(b, x, y, z, w, h, normal):
    nx, nz = normal
    b.box((x, y, z), (.06 if nx else w, h, w if nx else .06), 'glassB')
    for i in range(int(w / .16)):
        for j in range(int(h / .16)):
            ox = -w / 2 + .08 + i * .16; oy = -h / 2 + .08 + j * .16
            b.box((x + (nx * .04 if nx else ox), y + oy, z + (nz * .04 if nz else ox)), (.02 if nx else .03, .03, .03 if nx else .02), 'iron')
    for sx in (-1, 1):
        b.box((x + (0 if nx else sx * (w / 2 + .1)), y, z + (sx * (w / 2 + .1) if nx else 0)), (.3 if nx else .18, h + .3, .18 if nx else .3), 'wood')

def chandelier(b, x, y, z, r=.6):
    b.box((x, y + .6, z), (.03, 1.2, .03), 'iron')
    for k in range(10):
        a1 = 2 * math.pi * k / 10; a2 = 2 * math.pi * (k + 1) / 10
        b.beam((x + math.cos(a1) * r, y, z + math.sin(a1) * r), (x + math.cos(a2) * r, y, z + math.sin(a2) * r), .05, .05, 'iron')
    for k in range(5):
        a = 2 * math.pi * k / 5; candle(b, x + math.cos(a) * r, y + .02, z + math.sin(a) * r)

def cask(b, x, y, z, r=1.05, L=1.8, axis='x'):
    seg = 18
    for i in range(seg):
        a1 = 2 * math.pi * i / seg; a2 = 2 * math.pi * (i + 1) / seg
        for k in range(6):
            t1 = -L / 2 + k * L / 6; t2 = t1 + L / 6
            bulge = lambda t: r * (1 + .08 * math.cos(t / L * math.pi))
            P = lambda a, t: (x + t, y + math.sin(a) * bulge(t), z + math.cos(a) * bulge(t)) if axis == 'x' else (x + math.cos(a) * bulge(t), y + math.sin(a) * bulge(t), z + t)
            b.poly([P(a1, t1), P(a2, t1), P(a2, t2), P(a1, t2)], 'plank' if i % 2 else 'wood')
    for t in (-L / 2 + .15, -L / 6, L / 6, L / 2 - .15):
        for i in range(seg):
            a1 = 2 * math.pi * i / seg; a2 = 2 * math.pi * (i + 1) / seg; rr = r * (1 + .08 * math.cos(t / L * math.pi)) + .02
            P = lambda a: (x + t, y + math.sin(a) * rr, z + math.cos(a) * rr) if axis == 'x' else (x + math.cos(a) * rr, y + math.sin(a) * rr, z + t)
            b.beam(P(a1), P(a2), .06, .07, 'iron')
    for sd in (-1, 1):
        V = [(x + sd * L / 2, y + math.sin(2 * math.pi * i / seg) * r * .99, z + math.cos(2 * math.pi * i / seg) * r * .99) if axis == 'x' else (x + math.cos(2 * math.pi * i / seg) * r * .99, y + math.sin(2 * math.pi * i / seg) * r * .99, z + sd * L / 2) for i in range(seg)]
        b.poly(V if sd > 0 else V[::-1], 'wood'); b.poly(V[::-1] if sd > 0 else V, 'wood')
        b.box((x + sd * (L / 2 + .02), y - r * .45, z) if axis == 'x' else (x, y - r * .45, z + sd * (L / 2 + .02)), (.08, .12, .12), 'wood')

def room_stube(b):
    X, Z, w, d, h = 2000, 0, 12, 8, 3.4
    room_shell(b, X, Z, w, d, h)
    for i in range(int(w / 1.2)):
        for j in range(int(d / 1.2)):
            b.box((X - w / 2 + .6 + i * 1.2, h - .02, Z - d / 2 + .6 + j * 1.2), (1.0, .04, 1.0), 'wood')
    # Kachelofen
    ox, oz = X + 4.6, Z - 3.2
    b.box((ox, .25, oz), (1.9, .5, 1.5), 'stone')
    for i in range(5):
        for j in range(4):
            b.box((ox - .72 + i * .36, .7 + j * .36, oz + .66), (.33, .33, .06), 'tile')
            b.box((ox - .86, .7 + j * .36, oz - .52 + i * .3), (.06, .33, .27), 'tile')
    b.box((ox, 1.1, oz), (1.6, 1.3, 1.3), 'tile'); b.box((ox, 1.8, oz), (1.8, .12, 1.5), 'tile')
    b.box((ox, 2.3, oz - .1), (1.1, .9, 1.0), 'tile'); b.box((ox, 2.8, oz - .1), (1.25, .12, 1.15), 'tile')
    for i in range(3):
        for j in range(2): b.box((ox - .36 + i * .36, 2.1 + j * .36, oz + .42), (.32, .32, .05), 'tile')
    bench(b, ox - 1.3, oz + .2, 1.6, along_x=False)
    # Tisch, Bänke, Geschirr
    table(b, X - .8, Z - .6, 6, 1.2)
    bench(b, X - .8, Z - 1.6, 6); bench(b, X - .8, Z + .4, 6)
    for k in range(6):
        tx = X - 3.2 + k; tz = Z - .6 + (.3 if k % 2 else -.3)
        b.prism((tx, .85, tz), .085, .2, 10, 'pewter', r2=.075); b.box((tx + .1, .95, tz), (.04, .12, .03), 'pewter')
        b.prism((tx + .25, .85, tz - .1 * (1 if k % 2 else -1)), .14, .02, 12, 'pewter')
    candle(b, X - 2.2, .85, Z - .6); candle(b, X + .6, .85, Z - .6)
    chandelier(b, X - .8, 2.4, Z - .6)
    # Wandbank hinten
    bench(b, X - 1.5, Z - d / 2 + .3, 7)
    chest(b, X - 4.9, Z - 3.3)
    # Wandbord mit Zinnkrügen
    b.box((X + 1.8, 1.8, Z - d / 2 + .18), (2.4, .05, .3), 'plank')
    for k in range(5): b.prism((X + .9 + k * .45, 1.83, Z - d / 2 + .18), .07, .22, 10, 'pewter', r2=.055)
    for zz in (-2, 1.2): butzen(b, X - w / 2 + .02, 1.8, Z + zz, .9, 1.3, (1, 0))

def room_rat(b):
    X, Z, w, d, h = 2060, 0, 14, 9, 3.8
    room_shell(b, X, Z, w, d, h, wall='plaster')
    for i in range(int(w / 1.4)):
        for j in range(int(d / 1.4)):
            b.box((X - w / 2 + .7 + i * 1.4, h - .02, Z - d / 2 + .7 + j * 1.4), (1.2, .04, 1.2), 'wood')
    b.box((X, .82, Z - .6), (7, .1, 1.6), 'wood'); b.box((X, .78, Z - .6), (7.1, .04, 1.7), 'cloth')
    for sx in range(-3, 4, 2):
        for sz in (-1, 1): b.prism((X + sx, 0, Z - .6 + sz * .55), .07, .78, 8, 'wood')
    for k in range(4):
        for sz in (-1, 1):
            cx = X - 2.6 + k * 1.75; cz = Z - .6 + sz * 1.25
            b.box((cx, .45, cz), (.5, .08, .5), 'plank')
            for lx in (-.2, .2):
                for lz in (-.2, .2): b.box((cx + lx, .22, cz + lz), (.05, .44, .05), 'wood')
            b.box((cx, .95, cz + sz * .24), (.5, .9, .05), 'wood'); b.box((cx, .95, cz + sz * .27), (.36, .6, .03), 'cloth')
    b.box((X, .3, Z - 2.6), (.8, .6, .7), 'wood'); b.box((X, .62, Z - 2.6), (.8, .06, .7), 'cloth'); b.box((X, 1.3, Z - 2.95), (.95, 2.0, .12), 'wood'); b.box((X, 2.35, Z - 2.95), (1.05, .15, .16), 'wood')
    chest(b, X + 5.6, Z - 3.7, 1.4, .7, .8, locks=3)
    b.prism((X + .9, .87, Z - .4), .09, .03, 14, 'cloth'); b.prism((X + 1.15, .87, Z - .5), .05, .22, 8, 'pewter', r2=.07)
    for px, pz in ((-.6, -.8), (-1.8, -.3), (2.2, -.9)): b.box((X + px, .88, Z + pz), (.4, .01, .3), 'plaster')
    b.prism((X - 1.2, .87, Z - .9), .05, .08, 8, 'iron')
    candle(b, X - 1.2, .87, Z - .6); candle(b, X + 1.6, .87, Z - .6)
    chandelier(b, X, 2.8, Z - .6, .8)
    b.box((X - 6.6, 1.2, Z + 1.5), (.6, 2.4, 1.6), 'wood'); b.box((X - 6.28, 1.2, Z + 1.5), (.04, 2.2, .02), 'iron')
    for xx in (-4.5, 4.5): butzen(b, X + xx, 2.0, Z + d / 2 - .02, 1.0, 1.6, (0, 1))

def room_schmiede(b):
    X, Z, w, d, h = 2120, 0, 9, 8, 3.6
    room_shell(b, X, Z, w, d, h, wall='stone', floor='earth', panels=False)
    ex, ez = X - 2.8, Z - 3.1
    for i in range(6):
        for j in range(3): b.box((ex - 1.0 + i * .4 + (j % 2) * .2, .17 + j * .33, ez + .82), (.38, .31, .06), 'stone')
    b.box((ex, .5, ez), (2.2, 1, 1.6), 'stone'); b.box((ex, 1.02, ez + .1), (1.4, .06, .9), 'fire')
    for k in range(6): b.box((ex - .5 + k * .2, 1.07, ez + .1 + (k % 2) * .2 - .1), (.15, .08, .15), 'earth')
    b.prism((ex, 1.9, ez), 1.6, 1.4, 4, 'stone', r2=.45, a0=math.pi / 4); b.box((ex, 3.2, ez), (.7, 1.3, .7), 'stone')
    bx = ex + 1.5
    b.box((bx, 1.0, ez), (.55, .06, 1.2), 'wood'); b.box((bx, 1.35, ez), (.55, .06, 1.2), 'wood')
    b.poly([(bx - .27, 1.03, ez - .6), (bx - .27, 1.32, ez - .6), (bx - .27, 1.32, ez + .6), (bx - .27, 1.03, ez + .6)], 'leather')
    b.poly([(bx + .27, 1.03, ez + .6), (bx + .27, 1.32, ez + .6), (bx + .27, 1.32, ez - .6), (bx + .27, 1.03, ez - .6)], 'leather')
    b.box((bx, 1.6, ez - .7), (.06, .6, .06), 'wood')
    ax, az = X - .4, Z - 1
    b.prism((ax, 0, az), .32, .5, 10, 'wood'); b.box((ax, .62, az), (.36, .25, .24), 'iron'); b.box((ax, .82, az), (.3, .15, .18), 'iron')
    b.box((ax, .97, az), (.72, .16, .26), 'iron')
    tip = b.bm.verts
    b.beam((ax + .36, .97, az), (ax + .72, 1.0, az), .1, .12, 'iron'); b.beam((ax + .72, 1.0, az), (ax + .9, 1.04, az), .05, .06, 'iron')
    b.box((ax - .1, 1.1, az + .05), (.3, .06, .08), 'wood'); b.box((ax + .07, 1.12, az + .05), (.1, .1, .1), 'iron')
    tx, tz = X - 3.6, Z - .6
    b.box((tx, .35, tz), (1.4, .7, .7), 'plank'); b.box((tx, .62, tz), (1.25, .04, .55), 'glassB')
    for k in range(5):
        y = 1.3 + (k % 2) * .2
        b.box((X + 4.42, y, Z - 2.4 + k * .6), (.05, .7, .04), 'iron'); b.box((X + 4.4, y + .35, Z - 2.4 + k * .6), (.06, .16, .2), 'iron')
    for k in range(4):
        for i in range(7):
            a1 = math.pi * 1.3 * i / 7 - .15; a2 = math.pi * 1.3 * (i + 1) / 7 - .15
            cz = Z - 2.2 + k * .5
            b.beam((X + 4.44, 2.5 + math.cos(a1) * .12, cz + math.sin(a1) * .12), (X + 4.44, 2.5 + math.cos(a2) * .12, cz + math.sin(a2) * .12), .03, .03, 'iron')
    table(b, X + 3.2, Z + 2.6, 2.2, .8, .9)
    b.box((X + 2.5, 1.05, Z + 2.6), (.2, .25, .2), 'iron')
    b.prism((X + 2.5, 0, Z + 1.0), .35, .9, 10, 'plank')
    for k in range(6): b.box((X + 2.4 + (k % 3) * .1, 1.2, Z + .95 + (k // 3) * .1), (.03, .7, .03), 'iron')
    for i in range(16):
        a = 2 * math.pi * i / 16
        b.box((X + 1.0, .8 + math.sin(a) * .45, Z + 2.5 + math.cos(a) * .45), (.18, .2, .2), 'stone')
    b.box((X + 1.0, .8, Z + 2.5), (.3, .08, .08), 'wood')

def room_keller(b):
    X, Z, w, d, h = 2180, 0, 8, 14, 2.2
    for i in range(int(w / .8)):
        for j in range(int(d / .8)): b.box((X - w / 2 + .4 + i * .8, -.04, Z - d / 2 + .4 + j * .8), (.76, .08, .76), 'stone')
    for sx in (-1, 1): b.box((X + sx * (w / 2 + .06), h / 2, Z), (.12, h, d), 'stone')
    for sz in (-1, 1): b.box((X, (h + 4) / 2, Z + sz * (d / 2 + .06)), (w, h + 4, .12), 'stone')
    seg = 18
    for i in range(seg):
        a1 = math.pi * i / seg; a2 = math.pi * (i + 1) / seg; r = w / 2
        p = lambda a, z: (X - math.cos(a) * r, h + math.sin(a) * r, z)
        b.poly([p(a2, Z - d / 2), p(a1, Z - d / 2), p(a1, Z + d / 2), p(a2, Z + d / 2)], 'stone')
        b.poly([p(a1, Z - d / 2), p(a2, Z - d / 2), p(a2, Z + d / 2), p(a1, Z + d / 2)], 'stone')
    for k in range(-3, 4):
        zz = Z + k * 2
        for i in range(seg):
            a1 = math.pi * i / seg; a2 = math.pi * (i + 1) / seg; r = w / 2 - .12
            b.beam((X - math.cos(a1) * r, h + math.sin(a1) * r, zz), (X - math.cos(a2) * r, h + math.sin(a2) * r, zz), .3, .35, 'stone', up=(0, 0, 1))
        for sx in (-1, 1): b.box((X + sx * (w / 2 - .1), h / 2, zz), (.25, h, .35), 'stone')
    for sx in (-1, 1):
        for zz in (-4.6, -2.2, .2, 2.6):
            cask(b, X + sx * 2.8, 1.15, Z + zz, axis='z' if False else 'x')
            b.box((X + sx * 2.8, .12, Z + zz), (1.6, .25, 1.8), 'wood')
            for zo in (-.6, .6): b.box((X + sx * 2.8, .35, Z + zz + zo), (1.5, .3, .2), 'wood')
    table(b, X, Z + 2.4, .9, .9, .75)
    b.prism((X + .2, .8, Z + 2.3), .05, .12, 8, 'pewter', r2=.04); b.prism((X - .15, .8, Z + 2.5), .05, .12, 8, 'pewter', r2=.04)
    candle(b, X, .8, Z + 2.6)
    for k in range(5): b.box((X, .1 + k * .22, Z + 6.6 - k * .32), (2, .2, .5), 'stone')
    b.box((X - 1.15, 1.2, Z + 5.9), (.12, .06, 1.6), 'wood')
    b.box((X, 1.15, Z + d / 2 - .03), (1.3, 2.3, .06), 'wood')

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    data = LAY
    which = sys.argv[2:] or ['church', 'rathaus', 'bridge', 'walls', 'castle', 'chapel']
    for nm in which:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        b = B()
        {'church': church, 'rathaus': rathaus, 'bridge': bridge, 'castle': castle, 'chapel': chapel, 'room_stube': room_stube, 'room_rat': room_rat, 'room_schmiede': room_schmiede, 'room_keller': room_keller}.get(nm, lambda bb: walls(bb, data))(b)
        o = b.finish(nm)
        bake_export(o, f'{out}/{nm}.glb')
        print(nm, sum(len(p.vertices) - 2 for p in o.data.polygons), os.path.getsize(f'{out}/{nm}.glb') // 1024, 'KB', flush=True)
