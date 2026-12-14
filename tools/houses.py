"""Fachwerkhaus-Prototypen für Kaysersberg (Blender/bpy). Blick nach -Y, Z oben.
Maße wie im Spiel: Erdgeschoss 3,2 m, Obergeschosse 2,8 m, je Stockwerk 0,25 m Auskragung."""
import sys, math, os, random
import bpy, bmesh
from mathutils import Vector, Matrix

MATS = [('plaster', (1, 1, 1)), ('timber', (.29, .2, .14)), ('stone', (.62, .59, .55)), ('gplaster', (.82, .78, .72)),
        ('roof', (.48, .22, .16)), ('snow', (.93, .95, .98)), ('glass', (.1, .12, .2)), ('frame', (.35, .24, .17)), ('door', (.3, .19, .12)), ('shutter', (1, 1, 1))]
MI = {n: i for i, (n, _) in enumerate(MATS)}

class Builder:
    def __init__(self):
        self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new('UV')
    def box(self, c, s, m, rot=None):
        """c Mittelpunkt, s Größe (x,y,z), rot: Matrix 3x3 um Mittelpunkt."""
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        P = [Vector((x, y, z)) for x in (-hx, hx) for y in (-hy, hy) for z in (-hz, hz)]
        if rot is not None: P = [rot @ p for p in P]
        V = [self.bm.verts.new(Vector(c) + p) for p in P]
        F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        for f in F:
            face = self.bm.faces.new([V[i] for i in f]); face.material_index = MI[m]
        return V
    def quad(self, pts, m):
        V = [self.bm.verts.new(Vector(p)) for p in pts]
        f = self.bm.faces.new(V); f.material_index = MI[m]; return f
    def beam(self, a, b, t, m='timber', depth=.16):
        """Balken von a nach b (in Wandebene), Querschnitt t x depth; Normale der Wand = Achse mit kleinster Ausdehnung."""
        a, b = Vector(a), Vector(b); d = b - a; L = d.length
        c = (a + b) / 2
        dn = d.normalized()
        up = Vector((0, 0, 1)) if abs(dn.z) < .99 else Vector((1, 0, 0))
        x = dn; y = up.cross(x).normalized(); z = x.cross(y)
        R = Matrix((x, y, z)).transposed()
        self.box(c, (L, depth, t), m, R)
    def finish(self, name):
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for l in f.loops:
                p = l.vert.co
                l[self.uv].uv = (p.y, p.z) if ax == 0 else ((p.x, p.z) if ax == 1 else (p.x, p.y))
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
        for n, c in MATS:
            m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
            m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*c, 1)
            me.materials.append(m)
        return o

def tiles(l): return max(1, round(l / 3.6))

def wall_side(B, p0, p1, z0, h, ground, seed, gable=None, tor=False, skip=None):
    """Eine Wandseite von p0 nach p1 (Grundriss, außen liegt links von p0->p1 gesehen von außen)."""
    rnd = random.Random(seed)
    p0 = Vector((*p0, 0)); p1 = Vector((*p1, 0)); d = p1 - p0; L = d.length; u = d.normalized()
    nrm = Vector((u.y, -u.x, 0))  # nach außen
    n = tiles(L); bw = L / n
    out = nrm * .05
    at = lambda s, z, o=0.0: p0 + u * s + Vector((0, 0, z)) + nrm * o
    if ground:
        B.box(at(L / 2, .25, .05), (0, 0, 0), 'stone') if False else None
        # Sockel
        c = at(L / 2, .3, .06); B.box(c, (L + .12 if abs(u.x) > .5 else .14, .14 if abs(u.x) > .5 else L + .12, .6), 'stone')
        for k in range(n):
            cx = (k + .5) * bw
            door = gable == 'front' and k == 0
            if tor and gable == 'front' and k == n - 1:
                gw, gh = min(2.6, bw - .5), 2.5
                for s in (-1, 1): B.box(at(cx + s * (gw / 2 + .14), gh / 2, .08), (.28 if abs(u.x) > .5 else .22, .22 if abs(u.x) > .5 else .28, gh), 'stone')
                for j in range(9):
                    a1 = math.pi * j / 9; a2 = math.pi * (j + 1) / 9; am = (a1 + a2) / 2
                    px = cx - math.cos(am) * (gw / 2 + .14); pz = gh + math.sin(am) * (gw / 2 + .14) * .55
                    B.box(at(px, pz, .08), (.42 if abs(u.x) > .5 else .22, .22 if abs(u.x) > .5 else .42, .28), 'stone')
                for j in range(int(gw / .32)):
                    xx = cx - gw / 2 + .16 + j * .32
                    top = gh + math.sqrt(max(0, 1 - ((xx - cx) / (gw / 2)) ** 2)) * (gw / 2) * .55 - .1
                    B.box(at(xx, top / 2, .03), (.3 if abs(u.x) > .5 else .06, .06 if abs(u.x) > .5 else .3, top), 'door')
                for zz in (.6, 1.9): B.box(at(cx, zz, .07), (gw if abs(u.x) > .5 else .06, .06 if abs(u.x) > .5 else gw, .1), 'timber')
                continue
            if door:
                # Tür mit Steingewände
                for s in (-1, 1): B.box(at(cx + s * .72, 1.2, .08), (.24 if abs(u.x) > .5 else .2, .2 if abs(u.x) > .5 else .24, 2.4), 'stone')
                B.box(at(cx, 2.5, .08), (1.68 if abs(u.x) > .5 else .2, .2 if abs(u.x) > .5 else 1.68, .26), 'stone')
                B.box(at(cx, 1.15, .015), (1.2 if abs(u.x) > .5 else .1, .1 if abs(u.x) > .5 else 1.2, 2.3), 'door')
                B.box(at(cx, .06, .25), (1.6 if abs(u.x) > .5 else .5, .5 if abs(u.x) > .5 else 1.6, .12), 'stone')
            else:
                wz = 1.55
                for s in (-1, 1): B.box(at(cx + s * .55, wz, .07), (.16 if abs(u.x) > .5 else .14, .14 if abs(u.x) > .5 else .16, 1.3), 'stone')
                for zz in (wz - .7, wz + .7): B.box(at(cx, zz, .08), (1.3 if abs(u.x) > .5 else .16, .16 if abs(u.x) > .5 else 1.3, .14), 'stone')
                B.box(at(cx, wz, .012), (.94 if abs(u.x) > .5 else .04, .04 if abs(u.x) > .5 else .94, 1.26), 'glass')
                B.box(at(cx, wz, .035), (.06 if abs(u.x) > .5 else .05, .05 if abs(u.x) > .5 else .06, 1.26), 'frame')
                B.box(at(cx, wz + .1, .035), (.94 if abs(u.x) > .5 else .05, .05 if abs(u.x) > .5 else .94, .05), 'frame')
        return
    # Fachwerk
    T = .19
    tb = lambda a, b, t=T: B.beam(at(a[0], a[1], .06), at(b[0], b[1], .06), t)
    tb((0, z0 + .1), (L, z0 + .1), .2); tb((0, z0 + h - .11), (L, z0 + h - .11), .2)
    for k in range(n + 1):
        s = min(max(k * bw, .11), L - .11); tb((s, z0 + .2), (s, z0 + h - .2), .22 if k in (0, n) else T)
    wy0, wy1 = z0 + .85, z0 + 2.05
    for k in range(n):
        a = k * bw; b = a + bw; cx = (a + b) / 2
        tb((a + .1, wy0), (b - .1, wy0), .16); tb((a + .1, wy1), (b - .1, wy1), .16)
        for s in (-1, 1): tb((cx + s * .58, wy0 + .08), (cx + s * .58, wy1 - .08), .15)
        # Andreaskreuz unter dem Fenster, Streben außen
        tb((cx - .5, z0 + .2), (cx + .5, wy0 - .08), .13); tb((cx + .5, z0 + .2), (cx - .5, wy0 - .08), .13)
        if k == 0: tb((a + .15, z0 + .2), (a + .62 if bw > 1.6 else a + .4, wy0 + .5), .15)
        if k == n - 1: tb((b - .15, z0 + .2), (b - .62 if bw > 1.6 else b - .4, wy0 + .5), .15)
        tb((a + .12, wy1 + .08), (cx - .62, z0 + h - .2), .13); tb((b - .12, wy1 + .08), (cx + .62, z0 + h - .2), .13)
        # Fenster
        g = at(cx, (wy0 + wy1) / 2, .012)
        B.box(g, (1.0 if abs(u.x) > .5 else .04, .04 if abs(u.x) > .5 else 1.0, 1.04), 'glass')
        for fx in (-.17, .17): B.box(at(cx + fx, (wy0 + wy1) / 2, .02), (.05 if abs(u.x) > .5 else .05, .05, 1.04), 'frame')
        B.box(at(cx, (wy0 + wy1) / 2 + .12, .02), (1.0 if abs(u.x) > .5 else .05, .05 if abs(u.x) > .5 else 1.0, .05), 'frame')
        if rnd.random() < .6:
            for sd in (-1, 1):
                B.box(at(cx + sd * .86, (wy0 + wy1) / 2, .1), (.5 if abs(u.x) > .5 else .05, .05 if abs(u.x) > .5 else .5, 1.06), 'shutter')
                for zz in (-.3, .3): B.box(at(cx + sd * .86, (wy0 + wy1) / 2 + zz, .13), (.46 if abs(u.x) > .5 else .03, .03 if abs(u.x) > .5 else .46, .06), 'frame')
        if rnd.random() < .3:
            B.box(at(cx, wy0 - .06, .2), (1.1 if abs(u.x) > .5 else .3, .3 if abs(u.x) > .5 else 1.1, .2), 'timber')
            B.box(at(cx, wy0 + .07, .2), (1.05 if abs(u.x) > .5 else .27, .27 if abs(u.x) > .5 else 1.05, .07), 'snow')
    # Balkenköpfe der Auskragung
    for k in range(int(L / .55) + 1):
        B.box(at(min(.2 + k * .55, L - .2), z0 - .1, .1), (.14 if abs(u.x) > .5 else .3, .3 if abs(u.x) > .5 else .14, .16), 'timber')

def gable_tri(B, W, y, z0, rh, sgn):
    """Giebeldreieck mit Fachwerk bei y (sgn=-1 vorn)."""
    o = sgn * .06
    B.quad([(-W / 2, y, z0), (W / 2, y, z0), (0, y, z0 + rh)][::(-sgn)], 'plaster') if False else None
    V = [B.bm.verts.new(Vector(p)) for p in [(-W / 2, y, z0), (W / 2, y, z0), (0, y, z0 + rh)]]
    f = B.bm.faces.new(V if sgn < 0 else V[::-1]); f.material_index = MI['plaster']
    yy = y + o
    B.beam((-W / 2 + .1, yy, z0 + .1), (W / 2 - .1, yy, z0 + .1), .2)
    B.beam((0, yy, z0 + .1), (0, yy, z0 + rh - .3), .18)
    hz = z0 + rh * .45; hw = W / 2 * (1 - .45)
    B.beam((-hw + .1, yy, hz), (hw - .1, yy, hz), .16)
    for s in (-1, 1):
        B.beam((s * .1, yy, z0 + .2), (s * (W / 2 - .6), yy, hz - .05), .14)
        B.beam((s * W / 2 * .95, yy, z0 + .15), (s * .12, yy, z0 + rh * .95), .2)
    # Giebelfenster
    gz = z0 + rh * .25
    B.box((0, y + sgn * .012, gz + .2), (.7, .04, .7), 'glass')
    for s in (-1, 1): B.box((s * .38, yy, gz + .2), (.1, .06, .8), 'frame')

def roof(B, W, D, zt, pitch, chimney=True, seed=1):
    rnd = random.Random(seed)
    rh = W / 2 * pitch; eo, ez = .55, .45
    ang = math.atan(pitch)
    Ls = math.hypot(W / 2 + eo, (W / 2 + eo) * pitch)
    for s in (-1, 1):
        mid = Vector((s * (W / 2 - (W / 2 + eo) / 2 + .0), 0, zt + rh - (W / 2 + eo) * pitch / 2))
        mid.x = s * (W / 2 + eo) / 2
        R = Matrix.Rotation(s * ang, 3, 'Y')
        nrm = R @ Vector((0, 0, 1))
        B.box(mid + nrm * .02, (Ls, D + 2 * ez, .16), 'roof', R)
        # Ziegelreihen
        rows = int(Ls / .3)
        for r in range(rows):
            t = (r + .5) / rows - .5
            p = mid + (R @ Vector((t * Ls * s * -1 * -1, 0, 0))) if False else mid + R @ Vector((t * Ls, 0, 0))
            B.box(p + nrm * .11, (.06, D + 2 * ez, .05), 'roof', R)
        # Schnee (obere 2/3)
        frac = rnd.uniform(.55, .75)
        sl = Ls * frac
        sp = mid + R @ Vector((-s * (Ls - sl) / 2 * -1 if False else (Ls / 2 - sl / 2) * (-1 if s > 0 else 1) * -1, 0, 0))
        # Mittelpunkt der Schneefläche Richtung First verschieben
        towards_ridge = R @ Vector((-s * 1, 0, 0)) if False else (Vector((0, 0, zt + rh)) - Vector((s * (W / 2 + eo), 0, zt - eo * pitch))).normalized()
        sp = mid + towards_ridge * (Ls - sl) / 2
        B.box(sp + nrm * .17, (sl, D + 2 * ez - .1, .12), 'snow', R)
    # Firstschnee
    bm = B.bm
    B.box((0, 0, zt + rh + .12), (.35, D + 2 * ez - .1, .18), 'snow', Matrix.Rotation(math.pi / 4, 3, 'Y'))
    if chimney:
        cx = W * .22 * (1 if rnd.random() < .5 else -1); cy = rnd.uniform(-D * .25, D * .2)
        ztop = zt + rh * (1 - abs(cx) / (W / 2)) + .9
        B.box((cx, cy, (zt + ztop) / 2), (.7, .7, ztop - zt), 'stone')
        B.box((cx, cy, ztop + .05), (.9, .9, .1), 'stone')
        B.box((cx, cy, ztop + .14), (.85, .85, .08), 'snow')
        B.chim = (cx, cy, ztop + .2)
    return rh

def house(w, d, fl, pitch=1.24, seed=1, name='house', erker=False, tor=False):
    B = Builder()
    B.box((0, 0, 1.6), (w - .02, d - .02, 3.2), 'gplaster')
    sides = lambda W, D: [((-W / 2, -D / 2), (W / 2, -D / 2), 'front'), ((W / 2, -D / 2), (W / 2, D / 2), 'side'), ((W / 2, D / 2), (-W / 2, D / 2), 'back'), ((-W / 2, D / 2), (-W / 2, -D / 2), 'side')]
    for i, (a, b, kind) in enumerate(sides(w, d)):
        wall_side(B, a, b, 0, 3.2, True, seed + i, gable=kind, tor=tor)
    z = 3.2; W, D = w, d
    for f in range(fl):
        W += .5; D += .3
        B.box((0, 0, z + 1.4), (W - .04, D - .04, 2.8), 'plaster')
        for i, (a, b, kind) in enumerate(sides(W, D)):
            wall_side(B, a, b, z, 2.8, False, seed * 7 + f * 4 + i)
        if erker and f == 0:
            ew, ed, eh = min(2.4, W * .34), .85, 2.4; ex = (W / 2 - ew / 2 - .5) * (1 if seed % 2 else -1); ey = -D / 2 - ed / 2; ez = z + 1.4
            B.box((ex, ey, ez), (ew, ed, eh), 'plaster')
            B.box((ex, ey + .05, z - .05), (ew - .2, ed - .1, .3), 'stone'); B.box((ex, ey + .25, z - .45), (ew - .6, ed - .5, .5), 'stone')
            for sx in (-1, 1):
                for sy in (-1,):
                    B.box((ex + sx * (ew / 2 - .08), ey + sy * (ed / 2 - .08), ez), (.18, .18, eh), 'timber')
            B.box((ex, ey - ed / 2 - .01, ez + .1), (ew - .5, .04, 1.2), 'glass')
            for fx in (-.25, 0, .25): B.box((ex + fx * (ew - .5), ey - ed / 2 - .03, ez + .1), (.06, .05, 1.2), 'frame')
            B.box((ex, ey - ed / 2 - .03, ez + .4), (ew - .5, .05, .06), 'frame')
            for sx in (-1, 1): B.box((ex + sx * (ew / 2 + .01), ey - .05, ez + .1), (.04, ed - .45, 1.0), 'glass')
            B.box((ex, ey - ed / 2 - .06, ez - .62), (ew, .12, .12), 'timber'); B.box((ex, ey - ed / 2 - .06, ez + .78), (ew, .12, .12), 'timber')
            R = Matrix.Rotation(-.55, 3, 'X')
            B.box((ex, ey - .1, ez + eh / 2 + .28), (ew + .3, ed + .45, .12), 'roof', R); B.box((ex, ey - .08, ez + eh / 2 + .38), (ew + .2, ed + .3, .1), 'snow', R)
        z += 2.8
    rh = W / 2 * pitch
    for sg in (-1, 1): gable_tri(B, W, sg * D / 2, z, rh, sg)
    roof(B, W, D, z, pitch, seed=seed)
    global LAST; LAST = B
    o = B.finish(name)
    return o

def bake_export(o, path, samples=8):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples
    me = o.data
    # für ein brauchbares AO mehr Stützpunkte
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    md = o.modifiers.new('r', 'REMESH') if False else None
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); me.color_attributes.active_color = ca
    sc.render.bake.target = 'VERTEX_COLORS'
    # Boden für AO
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0)); gp = bpy.context.active_object
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='AO')
    bpy.data.objects.remove(gp)
    import numpy as np
    n = len(ca.data); A = np.zeros(n * 4); ca.data.foreach_get('color', A); A = A.reshape(-1, 4)
    A[:, :3] = .62 + .38 * A[:, :3]; ca.data.foreach_set('color', A.ravel())
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_vertex_color='ACTIVE', export_normals=True, export_texcoords=True, export_materials='EXPORT', export_yup=True)

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    protos = [(w, 9.5, fl, 1.24, v) for w in (6, 7, 8, 9) for fl in (1, 2) for v in ('', 'b', 'c')] + [(14, 9, 2, 1.24, ''), (16, 10, 2, 1.3, ''), (2.6, 2.4, 0, 1.24, '')]
    import json; meta = {}
    only = sys.argv[2:]
    for i, (w, d, fl, p, v) in enumerate(protos):
        nm = f'h_{w:g}_{d:g}_{fl}'.replace('.', '-') + (f'_{v}' if v else '')
        if only and nm not in only: continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        o = house(w, d, fl, p, seed=i + 3, name=nm, erker=(v == 'b' and fl >= 1), tor=(v == 'c' and w >= 7))
        meta[nm] = dict(w=w, d=d, fl=fl, chim=list(LAST.chim) if hasattr(LAST, 'chim') else None)
        # Würfel unterteilen nicht nötig – Kanten-AO reicht
        bake_export(o, f'{out}/{nm}.glb')
        print(nm, sum(len(p.vertices) - 2 for p in o.data.polygons), os.path.getsize(f'{out}/{nm}.glb') // 1024, 'KB', flush=True)
    json.dump(meta, open(f'{out}/houses.json', 'w'))
