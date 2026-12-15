"""Bäume des gemäßigten Mischwalds im Winter (Blender/bpy, Z oben) + Textur-Atlas.
Laubbäume kahl (Buche, Eiche, Esskastanie, Linde, Nussbaum, Kopfweide, Hasel) mit Zweig-Karten,
Nadelbäume (Weißtanne, Fichte, Waldkiefer) mit Astetagen und Schnee. Je Art ein Nah- und ein Fernmodell.
Aufruf: python3 trees.py <out.glb> <atlas.png>"""
import sys, math, random, os
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
from PIL import Image, ImageDraw, ImageFilter

# ---------------------------------------------------------------- Atlas (1024x512)
# links: Zweige mit Alpha (512x512) – rechts oben: Rinde (opak), rechts unten: Nadelzweig (Alpha)
AW, AH = 1024, 512
def make_atlas(path):
    rnd = random.Random(3); SS = 2
    img = Image.new('RGBA', (AW, AH), (0, 0, 0, 0))
    def spray(size, col, depth, L0, w0, spread, n0, snowp, lean=0.0):
        """Zweigbüschel: Basis unten Mitte, wächst nach oben (v-Richtung der Karte)."""
        im = Image.new('RGBA', (size * SS, size * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        def tw(x, y, ang, L, w, dep):
            if dep == 0 or L < 2 * SS: return
            x2 = x + math.cos(ang) * L; y2 = y - math.sin(ang) * L
            d.line([(x, y), (x2, y2)], fill=col, width=max(1, int(w)))
            if dep <= 3 and rnd.random() < snowp and abs(math.cos(ang)) > .25:
                d.line([(x, y - w * .8), (x2, y2 - w * .8)], fill=(236, 241, 250, 255), width=max(1, int(w * .7)))
            if dep <= 2 and rnd.random() < .35: d.ellipse([x2 - w, y2 - w, x2 + w, y2 + w], fill=col)   # Knospen
            n = 2 if rnd.random() < .6 else 3
            for i in range(n):
                tw(x2, y2, ang + (i - (n - 1) / 2) * spread * rnd.uniform(.6, 1.2) + rnd.uniform(-.2, .2), L * rnd.uniform(.66, .8), max(1, w * .72), dep - 1)
        for k in range(n0):
            tw(size * SS / 2 + rnd.uniform(-8, 8) * SS, size * SS - 2, math.pi / 2 + lean + rnd.uniform(-.35, .35), L0 * SS * rnd.uniform(.85, 1.1), w0 * SS, depth)
        return im.resize((size, size), Image.LANCZOS)
    # Zweig-Kacheln: 0 Buche/Linde (fein, dicht), 1 Eiche/Kastanie (knorrig), 2 Ruten (Weide/Hasel), 3 Obst/Nuss
    img.paste(spray(256, (88, 80, 74, 255), 8, 46, 3.0, .62, 3, .25), (0, 0))
    img.paste(spray(256, (66, 55, 46, 255), 7, 50, 3.6, .85, 3, .3), (256, 0))
    rod = Image.new('RGBA', (256 * SS, 256 * SS), (0, 0, 0, 0)); dr = ImageDraw.Draw(rod)
    for k in range(26):
        x0 = rnd.uniform(.2, .8) * 256 * SS; a = math.pi / 2 + (x0 / (256 * SS) - .5) * .5 + rnd.uniform(-.12, .12)
        L = rnd.uniform(170, 250) * SS; pts = [(256 * SS / 2 + (x0 - 128 * SS) * .25, 256 * SS - 2)]
        for i in range(1, 9):
            t = i / 8; pts.append((pts[0][0] + math.cos(a) * L * t + (x0 - 128 * SS) * .75 * t, pts[0][1] - math.sin(a) * L * t))
        dr.line(pts, fill=(118 + rnd.randint(-15, 15), 86, 54, 255), width=int(rnd.uniform(2, 3.5) * SS))
        if rnd.random() < .5: dr.line([(p[0], p[1] - 2 * SS) for p in pts[3:]], fill=(236, 241, 250, 255), width=SS)
    img.paste(rod.resize((256, 256), Image.LANCZOS), (0, 256))
    img.paste(spray(256, (80, 68, 58, 255), 7, 52, 3.4, .8, 2, .3), (256, 256))
    # Rinde (rechts oben, opak) mit Schneestreifen oben
    rng = np.random.default_rng(5)
    h, w = 256, 512
    base = np.ones((h, w, 3)) * np.array([.42, .38, .34])
    from scipy.ndimage import gaussian_filter
    n1 = gaussian_filter(rng.random((h, w)), (10, 1.5)); n1 = (n1 - n1.min()) / (n1.max() - n1.min())
    cracks = gaussian_filter((rng.random((h, w)) < .04).astype(float), (9, .7)); cracks = np.clip(cracks * 30, 0, 1)
    bark = base * (.75 + .5 * n1[..., None]) * (1 - .5 * cracks[..., None])
    bark = np.clip(bark * 255, 0, 255).astype(np.uint8)
    bark[:20] = np.clip(np.array([236, 240, 248]) * (.94 + .06 * rng.random((20, w, 1))), 0, 255).astype(np.uint8)
    img.paste(Image.fromarray(bark, 'RGB').convert('RGBA'), (512, 0))
    # Nadel-Astplatten (rechts unten): zwei Platten 256x256, Stiel senkrecht (Basis unten)
    def plate(seed, wide, green, snow):
        r = random.Random(seed); im = Image.new('RGBA', (256 * SS, 256 * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        cx = 128 * SS; H = 250 * SS
        d.line([(cx, 256 * SS), (cx, 256 * SS - H)], fill=(52, 40, 30, 255), width=5 * SS)
        for i in range(70):
            t = i / 70; y = 256 * SS - 6 * SS - t * (H - 10 * SS)
            half = wide * SS * (math.sin(math.pi * min(1, t * 1.15 + .05)) ** .7) * (1 - t * .35)
            for sd in (-1, 1):
                ex = cx + sd * half; ey = y - half * .55
                d.line([(cx, y), (ex, ey)], fill=(46, 36, 28, 255), width=2 * SS)
                for j in range(9):
                    u = j / 9; px = cx + (ex - cx) * u; py = y + (ey - y) * u
                    for nn in (-1, 1):
                        a = math.atan2(ey - y, ex - cx) + nn * r.uniform(.7, 1.1)
                        ln = r.uniform(8, 13) * SS
                        c = (green[0] + r.randint(-8, 10), green[1] + r.randint(-10, 14), green[2] + r.randint(-6, 8), 255)
                        d.line([(px, py), (px + math.cos(a) * ln, py + math.sin(a) * ln)], fill=c, width=3 * SS)
                if r.random() < snow:
                    sx = cx + sd * half * r.uniform(.1, .8); d.ellipse([sx - 12 * SS, y - 16 * SS, sx + 12 * SS, y - 2 * SS], fill=(232, 238, 248, 255))
        return im.resize((256, 256), Image.LANCZOS)
    img.paste(plate(7, 110, (30, 62, 42), .5), (512, 256))   # Fichte
    img.paste(plate(8, 120, (24, 54, 40), .45), (768, 256))  # Tanne (dunkler, breiter)
    img.save(path)

# UV-Bereiche im Atlas (u0,v0,u1,v1) in 0..1, v von unten
def cell(i):
    x, y = [(0, 0), (256, 0), (0, 256), (256, 256)][i]
    return (x / AW, 1 - (y + 256) / AH, (x + 256) / AW, 1 - y / AH)
BARK = (512 / AW + .01, .5 + .01, 1 - .01, 1 - 24 / AH)
SNOWUV = (512 / AW + .05, 1 - 16 / AH, 1 - .05, 1 - 4 / AH)
NEED = (512 / AW, 0, 768 / AW, .5)
NEED2 = (768 / AW, 0, 1, .5)

# ---------------------------------------------------------------- Geometrie
class G:
    def __init__(s):
        s.bm = bmesh.new(); s.uv = s.bm.loops.layers.uv.new('UV'); s.col = s.bm.loops.layers.color.new('Col')
    def tri_or_quad(s, V, uvs, cols):
        f = s.bm.faces.new(V)
        for l, uv, c in zip(f.loops, uvs, cols): l[s.uv].uv = uv; l[s.col] = c
        return f
    def tube(s, pts, radii, sides, col=(1, 1, 1, 1), snow=.0):
        """Verjüngter Ast entlang pts; Schnee oben (Vertexfarbe) bei snow>0."""
        u0, v0, u1, v1 = BARK
        rings = []; up = Vector((0, 0, 1))
        for i, p in enumerate(pts):
            p = Vector(p); t = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
            a = up.cross(t); a = a.normalized() if a.length > 1e-4 else Vector((1, 0, 0)); b = t.cross(a)
            ring = []
            for k in range(sides):
                ang = 2 * math.pi * k / sides; dvec = a * math.cos(ang) + b * math.sin(ang)
                ring.append((s.bm.verts.new(p + dvec * radii[i]), dvec))
            rings.append(ring)
        L = 0
        for i in range(len(pts) - 1):
            seg = (Vector(pts[i + 1]) - Vector(pts[i])).length
            for k in range(sides):
                k2 = (k + 1) % sides
                A, B, C_, D = rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]
                uvs = [(u0 + (u1 - u0) * k / sides, v0 + (L * .35) % (v1 - v0)), (u0 + (u1 - u0) * (k + 1) / sides, v0 + (L * .35) % (v1 - v0)),
                       (u0 + (u1 - u0) * (k + 1) / sides, v0 + ((L + seg) * .35) % (v1 - v0)), (u0 + (u1 - u0) * k / sides, v0 + ((L + seg) * .35) % (v1 - v0))]
                if uvs[2][1] < uvs[1][1]: uvs[2] = (uvs[2][0], v1); uvs[3] = (uvs[3][0], v1)
                cols = [(min(1, col[0]), min(1, col[1]), min(1, col[2]), 1)] * 4
                up_ = (A[1].z + B[1].z + C_[1].z + D[1].z) / 4
                if up_ > .45 and random.random() < snow * 1.4:
                    su0, sv0, su1, sv1 = SNOWUV; uvs = [(su0, sv0), (su1, sv0), (su1, sv1), (su0, sv1)]; cols = [(1, 1, 1, 1)] * 4
                s.tri_or_quad([A[0], B[0], C_[0], D[0]], uvs, cols)
            L += seg
    def card(s, p, d, wid, ln, uvr, roll=0.0, col=(1, 1, 1, 1), cross=True):
        """Zweig-Karte: unten bei p, wächst in Richtung d; zwei gekreuzte Flächen."""
        p = Vector(p); d = Vector(d).normalized()
        a = Vector((0, 0, 1)).cross(d); a = a.normalized() if a.length > 1e-4 else Vector((1, 0, 0))
        a = Quaternion(d, roll) @ a
        for k in range(2 if cross else 1):
            ax = a if k == 0 else d.cross(a).normalized()
            P = [p - ax * wid / 2, p + ax * wid / 2, p + ax * wid / 2 + d * ln, p - ax * wid / 2 + d * ln]
            u0, v0, u1, v1 = uvr
            V = [s.bm.verts.new(q) for q in P]
            s.tri_or_quad(V, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], [col] * 4)
    def finish(s, name):
        me = bpy.data.meshes.new(name); s.bm.to_mesh(me); s.bm.free()
        o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
        if me.color_attributes: me.color_attributes.active_color = me.color_attributes[0]
        m = bpy.data.materials.get('tree') or bpy.data.materials.new('tree'); me.materials.append(m)
        return o

def bend(p0, d, L, n, gravity, rnd, wob=.12):
    pts = [Vector(p0)]; dirv = Vector(d).normalized()
    for i in range(n):
        dirv = (dirv + Vector((rnd.uniform(-wob, wob), rnd.uniform(-wob, wob), gravity))).normalized()
        pts.append(pts[-1] + dirv * (L / n))
    return pts

def deciduous(name, H, spread, kind, seed, lod):
    """Kahler Laubbaum. kind: beech, oak, chestnut, linden, walnut, fruit."""
    rnd = random.Random(seed); g = G()
    P = {'beech': (.24, .58, .07, 5, (1.05, 1.0, .98), 0, 1.0), 'oak': (.34, .32, -.02, 5, (.78, .74, .7), 1, .8), 'chestnut': (.32, .4, .02, 5, (.86, .8, .74), 1, .9),
         'linden': (.4, .45, .05, 6, (.9, .86, .82), 0, 1.0), 'walnut': (.28, .35, .0, 4, (1.1, 1.08, 1.05), 3, .85), 'fruit': (.13, .5, .03, 4, (.82, .76, .7), 3, .7)}[kind]
    r0, fork, grav, nb, col, tw, dens = P
    col = (*col, 1)
    trunkH = H * (.38 if kind in ('oak', 'walnut', 'fruit') else .5)
    sides = 4 if lod else 7
    tr = bend((0, 0, -.3), (rnd.uniform(-.05, .05), rnd.uniform(-.05, .05), 1), trunkH + .3, 3 if lod else 6, .0, rnd, .05)
    g.tube(tr, [r0 * (1.25 - .5 * i / (len(tr) - 1)) for i in range(len(tr))], sides, col, .35)
    top = tr[-1]
    def branch(p, d, L, r, lvl):
        n = 2 if lod else max(2, 5 - lvl)
        pts = bend(p, d, L, n, grav * (1 + lvl * .6), rnd, .15)
        if lvl < 2 or not lod:
            g.tube(pts, [r * (1 - .7 * i / n) + .006 for i in range(n + 1)], 3 if (lod or lvl >= 2) else 5, col, .6)
        end = pts[-1]
        if lvl >= (2 if lod else 3):
            # Zweig-Karten am Ende und entlang
            k = 1 if lod else 2
            for j in range(k):
                q = pts[max(1, len(pts) - 1 - j)]
                dd = (Vector(d) + Vector((rnd.uniform(-.5, .5), rnd.uniform(-.5, .5), .35))).normalized()
                s_ = L * (1.3 if lod else .9) * dens
                g.card(q, dd, s_ * .95, s_, cell(tw), rnd.uniform(0, 3), (1, 1, 1, 1), cross=not lod)
            return
        nch = rnd.randint(2, 3) if lvl > 0 else nb
        for c in range(nch):
            t = rnd.uniform(.45, 1.0) if lvl > 0 else 1.0
            q = pts[int(t * (len(pts) - 1))]
            az = rnd.uniform(0, 2 * math.pi) if lvl > 0 else 2 * math.pi * c / nch + rnd.uniform(-.3, .3)
            el = fork + rnd.uniform(-.15, .15)
            dd = (Vector(d) * .45 + Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))) * .9).normalized()
            branch(q, dd, L * rnd.uniform(.55, .72), r * .6, lvl + 1)
    L1 = (H - trunkH) * .75 + spread * .35
    for c in range(nb):
        az = 2 * math.pi * c / nb + rnd.uniform(-.3, .3); el = fork + rnd.uniform(-.1, .2)
        dd = Vector((math.cos(az) * math.cos(el) * spread / H * 1.6, math.sin(az) * math.cos(el) * spread / H * 1.6, math.sin(el))).normalized()
        branch(top - Vector((0, 0, rnd.uniform(0, trunkH * .25))), dd, L1, r0 * .6, 1)
    return g.finish(name)

def willow(name, seed, lod):
    """Kopfweide: kurzer dicker Stamm, Kopf mit geraden Ruten."""
    rnd = random.Random(seed); g = G()
    tr = bend((0, 0, -.3), (rnd.uniform(-.15, .15), 0, 1), 2.6, 2 if lod else 4, 0, rnd, .1)
    g.tube(tr, [.32, .3, .36, .42, .45][:len(tr)], 4 if lod else 7, (.8, .74, .66, 1), .5)
    head = tr[-1]
    for k in range(6 if lod else 16):
        az = rnd.uniform(0, 2 * math.pi); el = rnd.uniform(1.0, 1.45)
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        g.card(head + d * .2, d, 1.0, rnd.uniform(1.8, 3.0), cell(2), rnd.uniform(0, 3), cross=not lod)
    return g.finish(name)

def hazel(name, seed, lod):
    rnd = random.Random(seed); g = G()
    for k in range(4 if lod else 9):
        az = rnd.uniform(0, 2 * math.pi); el = rnd.uniform(.95, 1.4)
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        g.card(Vector((rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), -.1)), d, 1.4, rnd.uniform(1.8, 2.8), cell(2), rnd.uniform(0, 3), cross=not lod)
    return g.finish(name)

def conifer(name, kind, H, seed, lod):
    """Nadelbaum: Stamm + Astetagen aus hängenden Astplatten mit Nadel-Textur, Schnee obenauf."""
    rnd = random.Random(seed); g = G()
    if kind == 'pine':
        tr = bend((0, 0, -.3), (rnd.uniform(-.06, .06), rnd.uniform(-.06, .06), 1), H * .78, 3 if lod else 6, 0, rnd, .06)
        g.tube(tr, [.26 - .12 * i / (len(tr) - 1) for i in range(len(tr))], 4 if lod else 7, (1.05, .72, .55, 1), .3)
        top = tr[-1]
        for c in range(3 if lod else 6):                         # Schirmkrone aus Ast-Büscheln
            az = rnd.uniform(0, 2 * math.pi); dd = Vector((math.cos(az), math.sin(az), rnd.uniform(.2, .7))).normalized()
            pts = bend(top - Vector((0, 0, rnd.uniform(0, 1.5))), dd, rnd.uniform(1.4, 2.4), 2, -.05, rnd)
            if not lod: g.tube(pts, [.08, .06, .03], 4, (1.0, .72, .55, 1), .5)
            e = pts[-1]
            for k in range(2 if lod else 4):
                a2 = rnd.uniform(0, 2 * math.pi); d2 = Vector((math.cos(a2), math.sin(a2), rnd.uniform(-.1, .2))).normalized()
                g.card(e - d2 * .6 + Vector((0, 0, rnd.uniform(-.2, .3))), d2, 1.5, 1.8, NEED2, rnd.uniform(-.3, .3), cross=False)
                g.card(e - d2 * .6 + Vector((0, 0, .15)), d2, 1.3, 1.6, NEED2, math.pi / 2, cross=False)
        return g.finish(name)
    tr = bend((0, 0, -.3), (0, 0, 1), H + .3, 3 if lod else 6, 0, rnd, .02)
    g.tube(tr, [.3 * (1 - i / (len(tr) - 1)) + .03 for i in range(len(tr))], 4 if lod else 6, (.9, .78, .7, 1), .2)
    NR = NEED if kind == 'spruce' else NEED2
    tiers = 5 if lod else (13 if kind == 'spruce' else 11)
    for i in range(tiers):
        t = i / (tiers - 1); z = H * (.18 + .8 * t)
        rad = (H * (.3 if kind == 'spruce' else .27)) * (1 - t) ** .9 + .25
        nbr = 6 if lod else 9
        droop = -.35 if kind == 'spruce' else -.12
        for k in range(nbr):
            az = 2 * math.pi * (k + rnd.uniform(-.2, .2) + (i % 2) * .5) / nbr
            d = Vector((math.cos(az), math.sin(az), droop + rnd.uniform(-.08, .08))).normalized()
            p = Vector((0, 0, z)) + d * .05
            # Astplatte: flache Karte mit Nadeltextur, leicht nach unten gebogen
            wid = rad * (.85 if kind == 'spruce' else 1.0)
            g.card(p, d, wid, rad * 1.1, NR, rnd.uniform(-.25, .25), cross=False)
            if not lod and rad > .9:
                g.card(p + d * rad * .45 + Vector((0, 0, -.08)), (d + Vector((0, 0, -.35))).normalized(), wid * .75, rad * .65, NR, rnd.uniform(-.4, .4), cross=False)
    g.card(Vector((0, 0, H * .9)), (0, 0, 1), .9, H * .12, NR, 0, cross=True)
    return g.finish(name)

if __name__ == '__main__':
    out, atlas = sys.argv[1], sys.argv[2]
    make_atlas(atlas)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    SPEC = [('beech', lambda s, l: deciduous('beech', 19, 6.5, 'beech', s, l)), ('beech2', lambda s, l: deciduous('beech2', 16, 5.5, 'beech', s + 9, l)),
            ('oak', lambda s, l: deciduous('oak', 15, 8, 'oak', s, l)), ('chestnut', lambda s, l: deciduous('chestnut', 14, 6.5, 'chestnut', s, l)),
            ('linden', lambda s, l: deciduous('linden', 17, 7.5, 'linden', s, l)), ('walnut', lambda s, l: deciduous('walnut', 10, 6, 'walnut', s, l)),
            ('fruit', lambda s, l: deciduous('fruit', 5.5, 3.2, 'fruit', s, l)), ('willow', lambda s, l: willow('willow', s, l)), ('hazel', lambda s, l: hazel('hazel', s, l)),
            ('fir', lambda s, l: conifer('fir', 'fir', 20, s, l)), ('spruce', lambda s, l: conifer('spruce', 'spruce', 18, s, l)), ('pine', lambda s, l: conifer('pine', 'pine', 16, s, l))]
    objs = []
    for i, (nm, fn) in enumerate(SPEC):
        for lod in (False, True):
            o = fn(11 + i * 7, lod); o.name = nm + ('_lod' if lod else ''); o.data.name = o.name; objs.append(o)
            print(o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), flush=True)
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, use_selection=True, export_format='GLB', export_vertex_color='ACTIVE', export_normals=True, export_texcoords=True, export_materials='EXPORT', export_yup=True)
