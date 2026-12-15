"""Realistische Figuren aus dem MakeHuman-Grundmodell (CC0) – ohne Add-on."""
import sys; sys.path.insert(0, '/home/claude/blender')
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix
import mh
from charlib import mat, hexcol, lathe, apply_all, add_mod, smooth

def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def rotmat(axis, ang):
    return np.array(Matrix.Rotation(ang, 3, Vector(axis)))

def rot_from_to(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b)
    ax = np.cross(a, b); s = np.linalg.norm(ax); c = np.dot(a, b)
    if s < 1e-6: return np.eye(3)
    return rotmat(ax / s, math.atan2(s, c))

class Rig:
    """Körper + Hilfsformen in Blender-Koordinaten, Arme abgesenkt."""
    def __init__(self, L):
        V = mh.human(gender=L.get('gender', 1), age=L.get('age', .5), muscle=L.get('muscle', .5), weight=L.get('weight', .5), extra=L.get('targets'))
        self.base = mh.load_base()
        P = mh.to_blender(V)
        J = lambda n: mh.to_blender(mh.joint(V, n)[None])[0]
        self.J = {n: J(n) for n in ['joint-l-shoulder', 'joint-r-shoulder', 'joint-l-elbow', 'joint-r-elbow', 'joint-l-hand', 'joint-r-hand', 'joint-l-eye', 'joint-r-eye', 'joint-neck', 'joint-head', 'joint-pelvis', 'joint-l-knee', 'joint-r-knee', 'joint-l-ankle', 'joint-r-ankle', 'joint-spine-1', 'joint-spine-3']}
        zmin = P[:, 2].min(); P[:, 2] -= zmin
        for k in self.J: self.J[k] = self.J[k] - np.array([0, 0, zmin])
        P0 = P.copy()
        drop = L.get('armdrop', 1.0)
        for s in 'lr':
            S, E, H = self.J[f'joint-{s}-shoulder'], self.J[f'joint-{s}-elbow'], self.J[f'joint-{s}-hand']
            d0 = (E - S) / np.linalg.norm(E - S)
            side = np.sign(E[0] - S[0])
            d1 = np.array([side * math.sin(math.radians(9 + 6 * (1 - drop))), .03, -1.0]); d1 /= np.linalg.norm(d1)
            R1 = rot_from_to(d0, d1)
            q = P0 - S; sv = q @ d0
            def segd(A, B):
                t = np.clip(((P0 - A) @ (B - A)) / np.dot(B - A, B - A), 0, 1)
                return np.linalg.norm(P0 - (A + np.outer(t, B - A)), axis=1)
            dist = np.minimum(np.minimum(segd(S, E), segd(E, H)), np.linalg.norm(P0 - H, axis=1) - .05)
            member = 1 - sstep(.08, .12, dist)
            w = sstep(-.03, .07, sv) * member * (np.sign(P0[:, 0] - S[0] + side * .03) == side)
            Pn = S + (q @ R1.T)
            P = P + w[:, None] * (Pn - P)
            # Unterarm leicht nach vorn anwinkeln
            E1 = S + R1 @ (E - S); H1 = S + R1 @ (H - S)
            fd = (H - E) / np.linalg.norm(H - E); s2 = (P0 - E) @ fd
            w2 = sstep(-.02, .05, s2) * w
            axis = np.cross(H1 - E1, [0, -1, 0]); axis /= np.linalg.norm(axis)
            R2 = rotmat(axis, -math.radians(L.get('elbow', -16)))
            P = P + w2[:, None] * ((E1 + (P - E1) @ R2.T) - P)
            self.J[f'joint-{s}-elbow'] = E1; self.J[f'joint-{s}-hand'] = E1 + R2 @ (H1 - E1)
        self.P = P
        self.groups = {}
        for g, vi, ti in self.base['F']:
            self.groups.setdefault(g, []).append((vi, ti))
        self.eyeZ = (self.J['joint-l-eye'][2] + self.J['joint-r-eye'][2]) / 2
        self.eyeY = (self.J['joint-l-eye'][1] + self.J['joint-r-eye'][1]) / 2
        head = self.verts_of('body'); hv = self.P[head]
        hv = hv[(hv[:, 2] > self.eyeZ - .02) & (np.abs(hv[:, 0]) < .12)]
        self.headTop = hv[:, 2].max(); self.headCY = (hv[:, 1].min() + hv[:, 1].max()) / 2

    def verts_of(self, g):
        return sorted({i for vi, _ in self.groups.get(g, []) for i in vi})

    def mesh(self, gname, name, m, keep=None, offset=0.0, faces=None):
        """Teilmesh einer Gruppe; keep(P)->bool je Vertex (alle Ecken müssen behalten werden)."""
        F = faces if faces is not None else self.groups[gname]
        if keep is not None:
            kp = keep(self.P)
            F = [(vi, ti) for vi, ti in F if all(kp[i] for i in vi)]
        used = sorted({i for vi, _ in F for i in vi}); remap = {o: n for n, o in enumerate(used)}
        me = bpy.data.meshes.new(name)
        me.from_pydata([self.P[i].tolist() for i in used], [], [[remap[i] for i in vi] for vi, _ in F])
        uv = me.uv_layers.new(name='UV'); k = 0
        for vi, ti in F:
            for t in ti:
                uv.data[k].uv = self.base['VT'][t] if t >= 0 else (0, 0); k += 1
        o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
        o['wsrc'] = gname
        smooth(o); me.materials.append(m)
        if offset: inflate(o, offset)
        return o

def inflate(o, d, noise=0.0, seed=1):
    me = o.data; me.update()
    rng = np.random.default_rng(seed)
    for v in me.vertices:
        n = v.normal
        k = d + (noise * math.sin(v.co.x * 61 + v.co.z * 23) * math.sin(v.co.y * 47 + v.co.z * 31) if noise else 0)
        v.co += n * k
    me.update()

def shell(R, group, name, m, maskfn, thick, inner=.004, noise=0.0, region=None, seed=1, solid=.005):
    """Schale mit weichem Rand: Maske 0..1, außerhalb taucht sie unter die Haut."""
    o = R.mesh(group, name, m, keep=region)
    me = o.data; me.update()
    Q = np.array([v.co[:] for v in me.vertices]); M = np.clip(maskfn(Q), 0, 2.5)
    for i, v in enumerate(me.vertices):
        mk = M[i]
        nz = noise * math.sin(v.co.x * 61 + v.co.z * 23 + seed) * math.sin(v.co.y * 47 + v.co.z * 31) if noise else 0
        v.co += v.normal * (thick * mk + nz * mk - inner * (1 - mk))
    bm = bmesh.new(); bm.from_mesh(me)
    dead = [f for f in bm.faces if all(M[v.index] < .002 for v in f.verts)]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(me); bm.free(); me.update()
    if solid: add_mod(o, 'SOLIDIFY', thickness=solid, offset=-1); apply_all(o)
    return o

def paint(o, fn, name='Col'):
    """Vertex-Farbe je Ecke: fn(np.array Nx3 Positionen) -> Nx3 Farbe."""
    me = o.data
    ca = me.color_attributes.get(name) or me.color_attributes.new(name, 'BYTE_COLOR', 'CORNER')
    P = np.array([me.vertices[l.vertex_index].co[:] for l in me.loops])
    C = fn(P)
    for i, c in enumerate(C): ca.data[i].color = (*c, 1)
    me.color_attributes.active_color = ca

def make_character(L, bake=True):
    random.seed(L.get('seed', 1))
    R = Rig(L); P = R.P; J = R.J; make_character.R = R
    objs = []
    skin = mat('skin_' + L.get('skin', '#d6a07e'), hexcol(L.get('skin', '#d6a07e')), .55)
    neckZ = J['joint-neck'][2]
    hands = [J['joint-l-hand'], J['joint-r-hand']]
    mitts = L.get('mitts', True)
    def keep_body(Q):
        k = Q[:, 2] > neckZ - .07
        if not mitts:
            for h in hands: k |= np.linalg.norm(Q - h, axis=1) < .13
        if L.get('bare_forearm'):
            for s in 'lr':
                e = J[f'joint-{s}-elbow']; h = J[f'joint-{s}-hand']
                t = np.clip(((Q - e) @ (h - e)) / np.dot(h - e, h - e), 0, 1)
                k |= np.linalg.norm(Q - (e + np.outer(t, h - e)), axis=1) < .07
        return k
    body = R.mesh('body', 'body', skin, keep=keep_body)
    eyeZ = R.eyeZ; eyeY = R.eyeY
    def skinpaint(Q):
        C = np.ones((len(Q), 3))
        mz = eyeZ - .072
        lips = np.exp(-(((Q[:, 0]) / .022) ** 2 + ((Q[:, 2] - mz) / .009) ** 2)) * (Q[:, 1] < eyeY - .02)
        C *= 1 - lips[:, None] * np.array([.05, .32, .3])
        for s in (-1, 1):
            ch = np.exp(-(((Q[:, 0] - s * .045) / .025) ** 2 + ((Q[:, 2] - (eyeZ - .035)) / .022) ** 2)) * (Q[:, 1] < eyeY)
            C *= 1 - ch[:, None] * np.array([0, .12, .1]) * L.get('rosy', 1)
        nose = np.exp(-((Q[:, 0] / .012) ** 2 + ((Q[:, 2] - (eyeZ - .045)) / .012) ** 2)) * (Q[:, 1] < eyeY - .03)
        C *= 1 - nose[:, None] * np.array([0, .1, .08])
        for s in (-1, 1):
            so = np.exp(-(((Q[:, 0] - s * .033) / .02) ** 2 + ((Q[:, 2] - (eyeZ + .004)) / .012) ** 2)) * (Q[:, 1] < eyeY + .01)
            C *= 1 - so[:, None] * np.array([.1, .14, .1]) * L.get('tired', 1)
        if L.get('gender', 1) > .5 and not L.get('beard') and L.get('age', .5) > .25:
            st = sstep(eyeZ - .06, eyeZ - .09, Q[:, 2]) * sstep(neckZ - .02, neckZ + .03, Q[:, 2]) * (Q[:, 1] < R.headCY + .01)
            C *= 1 - st[:, None] * np.array([.1, .1, .06])
        g = np.sin(Q[:, 0] * 310) * np.sin(Q[:, 1] * 270) * np.sin(Q[:, 2] * 290)
        C *= (1 + .025 * g)[:, None]
        return C
    paint(body, skinpaint); objs.append(body)
    if mitts:
        # Fäustlinge statt gespreizter Finger: Ellipsoid über die Hand (PCA der Hand-Vertices) mit Bündchen
        mc = L.get('mitt', random.choice(['#7a6248', '#8a4a3a', '#5a6a7a', '#9a8a6a', '#6a5a48']))
        mm = mat('mitt_' + mc, hexcol(mc), .95)
        for s_ in 'lr':
            h = np.array(J[f'joint-{s_}-hand']); e = np.array(J[f'joint-{s_}-elbow']); dv = (h - e) / np.linalg.norm(h - e)
            Pb = R.P; sel = Pb[(np.linalg.norm(Pb - h, axis=1) < .16) & (((Pb - h) @ dv) > -.005)]
            if len(sel) < 20: continue
            c = sel.mean(0); U, S_, Vt = np.linalg.svd(sel - c, full_matrices=False)
            ext = np.array([np.percentile(np.abs((sel - c) @ Vt[i]), 96) for i in range(3)])
            ext = np.maximum(ext * np.array([.92, .72, 1.0]), [.032, .028, .02]) + .004
            ext[0] = min(ext[0], .095)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1)
            mo = bpy.context.active_object; mo.name = 'mitt_' + s_
            M = Matrix([list(Vt[0] * ext[0]), list(Vt[1] * ext[1]), list(Vt[2] * ext[2])]).transposed()
            for v in mo.data.vertices: v.co = Vector(c) + M @ v.co
            for o_ in (mo,):
                o_.data.materials.clear(); o_.data.materials.append(mm); o_['wsrc'] = 'body'; smooth(o_); objs.append(o_)
    # Wimpern
    lash = mat('lash', hexcol('#1a1410'), .9)
    objs.append(R.mesh('helper-l-eyelashes-1', 'lash', lash, faces=R.groups['helper-l-eyelashes-1'] + R.groups['helper-l-eyelashes-2'] + R.groups['helper-r-eyelashes-1'] + R.groups['helper-r-eyelashes-2']))
    # Augen
    eyem = mat('eyeball', (1, 1, 1, 1), .15)
    iris = hexcol(L.get('eyes', '#5a4630'))[:3]
    for s in 'lr':
        ev = R.verts_of(f'helper-{s}-eye'); E = R.P[ev]; c = E.mean(0); r = (E.max(0) - E.min(0)).max() / 2 * .98
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=18, radius=r)
        me = bpy.data.meshes.new('eye'); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new('eye', me); bpy.context.collection.objects.link(o); o.location = c; smooth(o); me.materials.append(eyem)
        def eyecol(Q, c=c, r=r):
            d = (Q) / r; f = -d[:, 1]
            C = np.tile([.86, .84, .8], (len(Q), 1))
            C[f > .82] = iris; C[f > .93] = [.03, .03, .03]
            return C
        paint(o, eyecol); objs.append(o)
    hairc = mat('hair_' + L.get('hair', '#4a3020'), hexcol(L.get('hair', '#4a3020')), .85)
    hb = R.verts_of('body')
    # Augenbrauen
    def browm(Q):
        M = np.zeros(len(Q))
        for sd in 'lr':
            ex = J[f'joint-{sd}-eye'][0]
            e = ((Q[:, 0] - ex * 1.05) / .025) ** 2 + ((Q[:, 2] - (eyeZ + .021 + .006 * (1 - np.abs(Q[:, 0] - ex) / .025))) / .0055) ** 2
            M = np.maximum(M, 1 - sstep(.5, 1.0, e))
        return M * (Q[:, 1] < eyeY)
    objs.append(shell(R, 'body', 'brow', hairc, browm, .0022, inner=.002, region=lambda Q: (Q[:, 2] > eyeZ) & (Q[:, 2] < eyeZ + .045) & (Q[:, 1] < eyeY + .01), solid=0))
    # Haare
    style = L.get('hairstyle', 'short'); cyh = R.headCY
    headreg = lambda Q: Q[:, 2] > neckZ - .12
    if style != 'none' and L.get('hat') not in ('kerchief', 'coif', 'hood'):
        def hairm(Q):
            y = Q[:, 1] - cyh
            line = np.interp(y, [-.1, -.05, .0, .05, .1], [eyeZ + .07, eyeZ + .052, eyeZ + .02, eyeZ - .045 - (.05 if style == 'long' else 0), eyeZ - .075 - (.08 if style == 'long' else 0)])
            M = sstep(line - .006, line + .01, Q[:, 2])
            for sd in 'lr':
                ex = J[f'joint-{sd}-eye']
                ear = np.array([np.sign(ex[0]) * .072, cyh + .008, eyeZ - .012])
                d = np.sqrt(((Q[:, 0] - ear[0]) / .03) ** 2 + ((Q[:, 1] - ear[1]) / .035) ** 2 + ((Q[:, 2] - ear[2]) / .04) ** 2)
                M *= sstep(.8, 1.2, d)
            if style == 'bald': M *= sstep(.045, .065, np.hypot(Q[:, 0], (Q[:, 1] - cyh) * .8)) + sstep(eyeZ + .02, eyeZ - .01, Q[:, 2])
            if style == 'tonsure': M *= sstep(.035, .05, np.hypot(Q[:, 0], Q[:, 1] - cyh - .015))
            return np.clip(M, 0, 1)
        objs.append(shell(R, 'body', 'hair', hairc, hairm, .009, noise=.003, region=headreg, seed=3))
    if L.get('beard'):
        bl = L.get('beardlen', 1)
        def beardm(Q):
            mz = eyeZ - .072
            M = sstep(eyeZ - .05, eyeZ - .068, Q[:, 2]) * sstep(cyh + .02, cyh - .015, Q[:, 1]) * sstep(neckZ - .05 * bl, neckZ - .0, Q[:, 2])
            cheek = sstep(.045, .06, np.abs(Q[:, 0])) * sstep(eyeZ - .085, eyeZ - .06, Q[:, 2])
            M *= 1 - cheek
            mouth = ((Q[:, 0]) / .03) ** 2 + ((Q[:, 2] - mz) / .013) ** 2
            M *= sstep(.8, 1.3, mouth)
            nose = (np.abs(Q[:, 0]) < .022) & (Q[:, 2] > mz + .01)
            M *= 1 - nose * sstep(mz + .01, mz + .02, Q[:, 2])
            return M
        b = shell(R, 'body', 'beard', hairc, beardm, .007, noise=.003, region=lambda Q: (Q[:, 2] > neckZ - .1) & (Q[:, 2] < eyeZ), seed=5, solid=0)
        for v in b.data.vertices:
            low = max(0, (eyeZ - .1) - v.co.z) / .05
            v.co += Vector((0, -.008 * low * bl, -.012 * low * bl))
        add_mod(b, 'SOLIDIFY', thickness=.005, offset=-1); apply_all(b); objs.append(b)
    # Kleidung
    k = L.get('build', 1)
    top = mat('top_' + L.get('tunic', L['robe']), hexcol(L.get('tunic', L['robe'])), .92)
    robe = mat('robe_' + L['robe'], hexcol(L['robe']), .92)
    hipZ = J['joint-pelvis'][2]
    shirt = R.mesh('helper-tights', 'shirt', top, keep=lambda Q: Q[:, 2] > hipZ - .06, offset=.012)
    inflate(shirt, 0, noise=.004, seed=7)
    add_mod(shirt, 'SOLIDIFY', thickness=.004, offset=-1); apply_all(shirt); objs.append(shirt)
    long_ = L.get('long', True)
    kneeZ = J['joint-l-knee'][2]
    sk = R.mesh('helper-skirt', 'skirt', robe if long_ else top, offset=.02)
    zt = max(v.co.z for v in sk.data.vertices); zb = min(v.co.z for v in sk.data.vertices)
    hem = .045 if long_ else kneeZ + .02
    cx = np.mean([v.co.x for v in sk.data.vertices]); cy = np.mean([v.co.y for v in sk.data.vertices])
    nf = L.get('folds', 9); fa = L.get('foldamp', 1)
    for v in sk.data.vertices:
        t = (zt - v.co.z) / (zt - zb)
        v.co.z = zt - t * (zt - hem)
        a = math.atan2(v.co.y - cy, v.co.x - cx)
        f = 1 + t * (.1 * (1 if long_ else .5) + .045 * fa * (math.sin(a * nf) * .7 + math.sin(a * nf * 2.3 + 1.1) * .3))
        v.co.x = cx + (v.co.x - cx) * f; v.co.y = cy + (v.co.y - cy) * f
    sk.data.update(); add_mod(sk, 'SOLIDIFY', thickness=.005, offset=-1); apply_all(sk); objs.append(sk)
    boot = mat('boot', hexcol('#2a1e14'), .55)
    ankZ = J['joint-l-ankle'][2]
    if not long_:
        hose = mat('hose_' + L.get('hose', '#4a4038'), hexcol(L.get('hose', '#4a4038')), .9)
        objs.append(R.mesh('helper-tights', 'hose', hose, keep=lambda Q: (Q[:, 2] < hipZ + .02) & (Q[:, 2] > ankZ + .05), offset=.006))
    sh = R.mesh('helper-tights', 'shoe', boot, keep=lambda Q: Q[:, 2] < (ankZ + (.14 if not long_ else .06)), offset=.01)
    objs.append(sh)
    # Gürtel
    waist = (hipZ + J['joint-spine-1'][2]) / 2 + .02
    skv = np.array([v.co[:] for v in sk.data.vertices]); waist = skv[:, 2].max() - .012; ring = skv[skv[:, 2] > waist - .02]
    if len(ring):
        bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=.018, major_segments=48, minor_segments=8, location=(ring[:, 0].mean(), ring[:, 1].mean(), waist))
        bt = bpy.context.active_object
        rx = (ring[:, 0].max() - ring[:, 0].min()) / 2 + .006; ry = (ring[:, 1].max() - ring[:, 1].min()) / 2 + .006
        bt.scale = (rx, ry, 1); bt.data.materials.append(mat('leder', hexcol('#3a2414'), .55))
        bpy.ops.object.transform_apply(scale=True)
        for v in bt.data.vertices: pass
        smooth(bt); objs.append(bt)
        if L.get('pouch'):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.05, location=(ring[:, 0].mean() + rx * .7, ring[:, 1].mean() - ry * .55, waist - .06))
            pu = bpy.context.active_object; pu.scale = (.8, .45, 1.1); pu.data.materials.append(mat('leder', hexcol('#3a2414'), .55)); smooth(pu); objs.append(pu)
    if L.get('apron'):
        am = mat('apron_' + L['apron'], hexcol(L['apron']), .95)
        SV = np.array([(o.matrix_world @ v.co)[:] for o in objs if o.type == 'MESH' and o.name.split('.')[0].startswith(('skirt', 'robe', 'dress', 'coat', 'tunic')) for v in o.data.vertices] or [v.co[:] for v in sk.data.vertices])
        SV = SV[(SV[:, 2] < kneeZ + .55) & (SV[:, 2] > .02)]
        top = SV[:, 2].max() - .02; bot = (hem + (.12 if long_ else .0))
        def radius_at(z, ang):
            band = SV[np.abs(SV[:, 2] - z) < .06]
            if len(band) < 4: band = SV
            a = np.arctan2(band[:, 1] - cy, band[:, 0] - cx); r = np.hypot(band[:, 0] - cx, band[:, 1] - cy)
            m = np.abs((a - ang + np.pi) % (2 * np.pi) - np.pi) < .5
            return (r[m].max() if m.any() else r.max())
        NU, NV = 9, 12; hw = .17 if long_ else .14; verts = []; faces = []
        for j in range(NV + 1):
            z = top - (top - bot) * j / NV
            for i in range(NU + 1):
                xo = -hw + 2 * hw * i / NU
                rr = radius_at(z, -math.pi / 2) + .03 + .02 * j / NV
                ang = -math.pi / 2 + math.asin(max(-.95, min(.95, xo / rr)))
                verts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr - .004 * math.sin(j * 1.3) * (j > 0), z))
        for j in range(NV):
            for i in range(NU):
                k = j * (NU + 1) + i; faces.append((k, k + 1, k + NU + 2, k + NU + 1))
        from mathutils.bvhtree import BVHTree
        from mathutils import Vector as _V
        dg = bpy.context.evaluated_depsgraph_get(); trees = []
        for o in bpy.context.scene.objects:
            if o.type == 'MESH' and o.name.lower().startswith(('skirt', 'robe', 'dress', 'coat', 'tunic')):
                try: trees.append(BVHTree.FromObject(o, dg))
                except Exception: pass
        nv = []
        for (x, y, z) in verts:
            dx, dy = x - cx, y - cy; L0 = math.hypot(dx, dy) or 1; d = _V((dx / L0, dy / L0, 0))
            best = L0
            for t in trees:
                hit = t.ray_cast(_V((cx, cy, z)) + d * 1.5, -d)
                if hit[0] is not None: best = max(best, (hit[0] - _V((cx, cy, z))).length + .028)
            nv.append((cx + d.x * best, cy + d.y * best, z))
        verts = nv
        me = bpy.data.meshes.new('apron'); me.from_pydata(verts, [], faces); ap = bpy.data.objects.new('apron', me); bpy.context.collection.objects.link(ap)
        ap['wsrc'] = 'helper-skirt'; me.materials.append(am); smooth(ap)
        add_mod(ap, 'SOLIDIFY', thickness=.004, offset=-1); apply_all(ap); objs.append(ap)
    if L.get('cloak'):
        cm_ = mat('cloak_' + L['cloak'], hexcol(L['cloak']), .9)
        def backm(Q):
            a = np.abs(np.arctan2(Q[:, 1] - R.headCY, Q[:, 0]) + math.pi / 2)
            open_ = 1 - sstep(.45, .7, a) * 1.0
            open_ = open_ * sstep(neckZ - .05, neckZ - .1, Q[:, 2])
            M = sstep(neckZ + .01, neckZ - .03, Q[:, 2]) * sstep(hipZ - .1, hipZ - .03, Q[:, 2]) * (1 - open_) * sstep(.33, .26, np.abs(Q[:, 0]))
            return M
        objs.append(shell(R, 'helper-tights', 'cloak', cm_, backm, .045, inner=.01, region=lambda Q: (Q[:, 2] > hipZ - .12) & (np.abs(Q[:, 0]) < .36), seed=13))
        def cbm(Q):
            a = np.abs(np.arctan2(Q[:, 1] - cy, Q[:, 0] - cx) + math.pi / 2)
            return sstep(.5, .75, a)
        cs = shell(R, 'helper-skirt', 'cloakskirt', cm_, cbm, .05, inner=-.02, solid=0)
        for v in cs.data.vertices:
            t = (zt - v.co.z) / (zt - zb); v.co.z = zt - t * (zt - (.12))
            a = math.atan2(v.co.y - cy, v.co.x - cx); f = 1.1 + t * .14 + .03 * t * math.sin(a * 7)
            v.co.x = cx + (v.co.x - cx) * f; v.co.y = cy + (v.co.y - cy) * f
        cs.data.update(); add_mod(cs, 'SOLIDIFY', thickness=.006, offset=-1); apply_all(cs); objs.append(cs)
        if L.get('fur'):
            bpy.ops.mesh.primitive_torus_add(major_radius=.1, minor_radius=.028, major_segments=32, minor_segments=10, location=(0, R.headCY + .015, neckZ - .045))
            fu = bpy.context.active_object; fu.scale = (1.35, 1.05, .8); fu.data.materials.append(mat('fur', hexcol(L['fur']), 1)); smooth(fu); objs.append(fu)
    # Kopfbedeckung
    hat = L.get('hat'); T = R.headTop; cy0 = R.headCY
    def lat(name, prof, m, **kw):
        o = lathe(name, [(z + T, r) for z, r in prof], m, **kw); o.location.y = cy0; return o
    if hat == 'toque':
        objs.append(lat('muetze', [(-.035, .1), (0, .104), (.05, .118), (.08, .124), (.11, .116), (.13, .09), (.14, 0)], mat('weiss', hexcol('#efebe2'), .9), seg=40, ysc=1.08, folds=7, foldamp=.06, foldz=9))
    if hat == 'cap':
        objs.append(lat('kappe', [(-.03, .102), (-.01, .114), (.015, .118), (.035, .1), (.048, .055), (.052, 0)], mat('cap_' + L.get('hc', '#7a2a2a'), hexcol(L.get('hc', '#7a2a2a')), .9), seg=40, ysc=1.08, folds=11, foldamp=.035, foldz=9))
    if hat == 'tall':
        hm = mat('tall_' + L.get('hc', '#1f1f26'), hexcol(L.get('hc', '#1f1f26')), .7)
        objs.append(lat('hut', [(-.03, .17), (-.022, .17), (-.02, .1), (.1, .095), (.11, 0)], hm, seg=40, ysc=1.05))
    if hat in ('hood', 'kerchief', 'coif'):
        hm = mat(hat + '_' + L.get('hc', '#5a4632'), hexcol(L.get('hc', '#5a4632' if hat == 'hood' else '#efe9dc')), .95)
        def hoodm(Q):
            fy = sstep(cy0 + .0, cy0 - .03, Q[:, 1])
            fz = eyeZ - (.02 if hat == 'coif' else .03)
            e = (Q[:, 0] / (.068 if hat != 'coif' else .1)) ** 2 + ((Q[:, 2] - fz) / (.085 if hat != 'coif' else .06)) ** 2
            face = fy * (1 - sstep(.75, 1.05, e))
            if hat == 'coif':
                face = np.maximum(face, 1 - sstep(eyeZ + .02, eyeZ + .045, Q[:, 2]))
            low = sstep(neckZ - (.08 if hat == 'hood' else .02), neckZ + .02, Q[:, 2])
            ear = 0
            for sd in (-1, 1):
                ear = ear + np.exp(-(((Q[:, 0] - sd * .075) / .02) ** 2 + ((Q[:, 1] - cy0 - .008) / .03) ** 2 + ((Q[:, 2] - eyeZ + .012) / .035) ** 2))
            return low * (1 - face) * (1 + 1.3 * ear)
        objs.append(shell(R, 'body', hat, hm, hoodm, .026 if hat == 'hood' else .014, noise=.004, region=lambda Q: Q[:, 2] > neckZ - .14, seed=11))
        if hat == 'hood':
            o = lat('zipfel', [(-.02, .07), (.04, .045), (.09, .02), (.12, 0)], hm, seg=16); o.location.y = cy0 + .05; o.rotation_euler = (-.6, 0, 0); objs.append(o)
    if hat == 'barett':
        hm = mat('barett_' + L.get('hc', '#1f1a22'), hexcol(L.get('hc', '#1f1a22')), .8)
        o = lat('barett', [(-.05, .098), (-.044, .145), (-.034, .16), (-.024, .15), (-.01, .115), (.008, .06), (.014, 0)], hm, seg=48, ysc=1.0, folds=14, foldamp=.03, foldz=9)
        objs.append(o)
    if hat == 'helmet':
        hm = mat('helm', hexcol('#8a9098'), .35, .9)
        objs.append(lat('helm', [(-.035, .2), (-.028, .2), (-.025, .118), (.02, .118), (.06, .09), (.08, .03), (.083, 0)], hm, seg=40, ysc=1.05))
    return objs

def finish(objs, name, bake=True, samples=16):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
        for md in list(o.modifiers): pass
    for o in objs:
        if o.modifiers: apply_all(o)
        if not o.data.color_attributes:
            paint(o, lambda Q: np.ones((len(Q), 3)))
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.object.join(); o = bpy.context.active_object; o.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if bake:
        sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples
        ao = o.data.color_attributes.new('AO', 'BYTE_COLOR', 'CORNER'); o.data.color_attributes.active_color = ao
        sc.render.bake.target = 'VERTEX_COLORS'; sc.render.bake.use_selected_to_active = False
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type='AO')
        col = o.data.color_attributes['Col']; n = len(col.data)
        A = np.zeros(n * 4); ao.data.foreach_get('color', A); C = np.zeros(n * 4); col.data.foreach_get('color', C)
        A = A.reshape(-1, 4); C = C.reshape(-1, 4)
        C[:, :3] *= (.35 + .65 * A[:, :3])
        col.data.foreach_set('color', C.ravel())
        o.data.color_attributes.remove(ao)
        o.data.color_attributes.active_color = o.data.color_attributes['Col']
    for m in o.data.materials:
        nt = m.node_tree; b = nt.nodes['Principled BSDF']
        vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
        mix.inputs['A'].default_value = b.inputs['Base Color'].default_value
        nt.links.new(vc.outputs['Color'], mix.inputs['B']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    return o


def export(o, path, ratio=.45):
    if ratio < 1:
        add_mod(o, 'DECIMATE', ratio=ratio, use_collapse_triangulate=True); apply_all(o)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_materials='EXPORT', export_yup=True, export_apply=True)
    return sum(len(p.vertices) - 2 for p in o.data.polygons)

def one_material(o):
    """Grundfarben der Teile in die Vertexfarben backen, ein Material für die ganze Figur."""
    me = o.data; col = me.color_attributes['Col']
    base = []
    for m in me.materials:
        try:
            nt = m.node_tree; b = nt.nodes['Principled BSDF']; mix = [n for n in nt.nodes if n.type == 'MIX']
            c = mix[0].inputs['A'].default_value if mix else b.inputs['Base Color'].default_value
            base.append(tuple(c)[:3])
        except Exception: base.append((1, 1, 1))
    names = [m.name for m in me.materials]
    for poly in me.polygons:
        mi = poly.material_index; bc = base[mi] if mi < len(base) else (1, 1, 1); nm = names[mi] if mi < len(names) else ''
        cloth = not any(nm.startswith(k) for k in ('skin', 'eye', 'lash', 'hair', 'helm', 'boot'))
        for li in poly.loop_indices:
            c = col.data[li].color; f = 1.0
            if cloth:
                p = me.vertices[me.loops[li].vertex_index].co
                f *= 1 + .05 * math.sin(p.x * 97 + p.z * 41) * math.sin(p.y * 83 + p.z * 59) + .035 * math.sin(p.z * 420) * math.sin(p.x * 380)
                if p.z < .4: f *= .72 + .28 * (p.z / .4)  # Saum: Schneematsch und Schmutz
            if cloth: c = [max(.55, c[0]), max(.55, c[1]), max(.55, c[2])]
            col.data[li].color = (c[0] * bc[0] * f, c[1] * bc[1] * f, c[2] * bc[2] * f, 1)
    for poly in me.polygons: poly.material_index = 0
    me.materials.clear()
    m = bpy.data.materials.new('char'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = .8
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'; nt.links.new(vc.outputs['Color'], b.inputs['Base Color'])
    me.materials.append(m)

def export_rigged(objs, R, name, path, ratio=.45, kid=False, clips=None, samples=12):
    import rig
    for o in objs:
        if o.modifiers: apply_all(o)
    rig.assign_weights(objs, R)
    if ratio < 1:
        # jedes Teil für sich verkleinern: so fallen dünne Teile (Beine, Schuhe) nicht in sich zusammen
        RAT = {'body': .5, 'shirt': .42, 'skirt': .5, 'beard': .35, 'hair': .6, 'eye': .3, 'Torus': .35, 'robe': .45, 'tunic': .45, 'cloak': .45, 'hood': .5, 'hat': .55, 'cap': .55, 'fur': .5, 'coat': .45, 'dress': .45}
        for ob in objs:
            if ob.name.lower().startswith(('shirt', 'tunic', 'dress', 'robe', 'coat', 'top')):
                md = ob.modifiers.new('sm', 'SMOOTH'); md.factor = .8; md.iterations = 14; apply_all(ob); inflate(ob, .012)   # keine Körperdetails unter dem Stoff
            r = next((v for k, v in RAT.items() if ob.name.lower().startswith(k.lower())), 1.0)
            if r >= 1 or len(ob.data.polygons) < 300: continue
            md = ob.modifiers.new('dec', 'DECIMATE'); md.ratio = r; md.use_collapse_triangulate = True
            if abs(sum(v.co.x for v in ob.data.vertices) / max(1, len(ob.data.vertices))) < .02: md.use_symmetry = True; md.symmetry_axis = 'X'
            apply_all(ob)
    o = finish(objs, name, bake=True, samples=samples)
    am = [i for i, m in enumerate(o.data.materials) if m and m.name.startswith('apron_')]
    if am:
        o['apron_verts'] = sorted({vi for p in o.data.polygons if p.material_index in am for vi in p.vertices})
    one_material(o)
    arm = rig.build_armature(R, name + '_rig')
    o.parent = arm; md = o.modifiers.new('arm', 'ARMATURE'); md.object = arm
    rig.make_actions(arm, clips, kid=kid)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_materials='EXPORT',
        export_yup=True, export_apply=False, export_skins=True, export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True, export_frame_step=1, export_optimize_animation_size=True, export_def_bones=False)
    return sum(len(p.vertices) - 2 for p in o.data.polygons)
