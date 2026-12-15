"""Requisiten für die Gassen (Blender/bpy): Handkarren, Leiterwagen, Leiter, Hörnerschlitten, Zuber, Korbstapel.
Gleiche Materialnamen wie die Häuser (timber, frame, door, stone, snow, glass) -> im Spiel Textur-Atlas.
Front/Längsachse: +X, Z oben. Boden bei z=0. Ausgabe: <out>/<name>.glb"""
import sys, os, math, random
import bpy
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(__file__))
from houses4 import Builder, bake_export

def cyl(B, a, b, r, seg, m, caps=True):
    a, b = Vector(a), Vector(b); d = (b - a); L = d.length; x = d.normalized()
    up = Vector((0, 0, 1)) if abs(x.z) < .99 else Vector((1, 0, 0)); y = up.cross(x).normalized(); z = x.cross(y)
    ra = r if not isinstance(r, tuple) else r[0]; rb = r if not isinstance(r, tuple) else r[1]
    VA = [B.bm.verts.new(a + (y * math.cos(2 * math.pi * k / seg) + z * math.sin(2 * math.pi * k / seg)) * ra) for k in range(seg)]
    VB = [B.bm.verts.new(b + (y * math.cos(2 * math.pi * k / seg) + z * math.sin(2 * math.pi * k / seg)) * rb) for k in range(seg)]
    from houses4 import MI
    for k in range(seg):
        j = (k + 1) % seg; f = B.bm.faces.new([VA[k], VA[j], VB[j], VB[k]]); f.material_index = MI[m]
    if caps:
        f = B.bm.faces.new(VA); f.material_index = MI[m]; f = B.bm.faces.new(VB[::-1]); f.material_index = MI[m]

def wheel(B, c, R, w, spokes, axis='y'):
    """Speichenrad: Felge aus Segmenten, Nabe, Speichen. Achse entlang y."""
    c = Vector(c); n = 16
    for i in range(n):
        a1 = 2 * math.pi * i / n; a2 = 2 * math.pi * (i + 1) / n
        p1 = c + Vector((math.cos(a1) * R, 0, math.sin(a1) * R)); p2 = c + Vector((math.cos(a2) * R, 0, math.sin(a2) * R))
        B.beam(p1, p2, .075, 'timber', w, (0, 1, 0), ext=.012)
        # eiserner Reifen
        q1 = c + Vector((math.cos(a1) * (R + .035), 0, math.sin(a1) * (R + .035))); q2 = c + Vector((math.cos(a2) * (R + .035), 0, math.sin(a2) * (R + .035)))
        B.beam(q1, q2, .018, 'frame', w * .9, (0, 1, 0), ext=.006)
    cyl(B, c - Vector((0, w * .9, 0)), c + Vector((0, w * .9, 0)), .07, 10, 'timber')
    for k in range(spokes):
        a = 2 * math.pi * k / spokes + .2
        cyl(B, c + Vector((math.cos(a) * .06, 0, math.sin(a) * .06)), c + Vector((math.cos(a) * (R - .03), 0, math.sin(a) * (R - .03))), (.022, .016), 5, 'timber', caps=False)

def handcart():
    B = Builder(); rnd = random.Random(2)
    L, W, z0 = 1.35, .78, .58
    # Boden aus Brettern, Seitenbretter mit Lücken, Rungen
    for k in range(5): B.box((0, -W / 2 + W / 5 * (k + .5), z0), (L, W / 5 - .012, .045), 'door', uvl=True)
    for s in (-1, 1):
        for j in range(2): B.box((0, s * (W / 2 + .02), z0 + .1 + j * .17), (L, .03, .13), 'door', uvl=True)
        for xx in (-L / 2 + .06, 0, L / 2 - .06): B.beam((xx, s * (W / 2 + .045), z0 - .05), (xx, s * (W / 2 + .045), z0 + .38), .05, 'timber', .05, (0, s, 0))
    for e in (-1, 1): B.box((e * (L / 2 + .015), 0, z0 + .17), (.03, W, .3), 'door', uvl=True)
    # Holme, die vorn zu Griffen werden, Querholz
    for s in (-1, 1):
        B.beam((-L / 2 - .05, s * .3, z0 - .06), (L / 2 + .95, s * .3, z0 - .3), .07, 'timber', .06, (0, s, 0))
    B.beam((L / 2 + .85, -.34, z0 - .29), (L / 2 + .85, .34, z0 - .29), .05, 'timber', .05, (1, 0, 0))
    # Stützbein hinten
    for s in (-1, 1): B.beam((-L / 2 + .05, s * .3, z0 - .06), (-L / 2 + .02, s * .3, 0), .05, 'timber', .05, (-1, 0, 0))
    # Achse und Räder
    cyl(B, (.1, -W / 2 - .12, .45), (.1, W / 2 + .12, .45), .03, 6, 'frame')
    for s in (-1, 1): wheel(B, (.1, s * (W / 2 + .1), .45), .43, .05, 8)
    # Schnee im Kasten und auf den Rändern, etwas Ware (Säcke)
    B.box((0, 0, z0 + .07), (L - .08, W - .08, .06), 'snow')
    for k in range(2): B.box((-.25 + k * .5, rnd.uniform(-.1, .1), z0 + .2), (.42, .34, .26), 'frame')
    for s in (-1, 1): B.box((0, s * (W / 2 + .02), z0 + .37), (L - .1, .05, .025), 'snow')
    return B

def wagon():
    """Leiterwagen mit Deichsel (vierrädrig)."""
    B = Builder(); L, W, z0 = 2.6, 1.1, .78
    for k in range(7): B.box((0, -W / 2 + W / 7 * (k + .5), z0), (L, W / 7 - .012, .05), 'door', uvl=True)
    for s in (-1, 1):
        # Leiterwände: Bäume oben und unten, Sprossen
        B.beam((-L / 2, s * W / 2, z0 + .05), (L / 2, s * W / 2, z0 + .05), .08, 'timber', .07, (0, s, 0))
        B.beam((-L / 2 - .1, s * (W / 2 + .12), z0 + .62), (L / 2 + .1, s * (W / 2 + .12), z0 + .62), .07, 'timber', .07, (0, s, 0))
        for k in range(13):
            xx = -L / 2 + .1 + k * (L - .2) / 12
            cyl(B, (xx, s * W / 2, z0 + .08), (xx, s * (W / 2 + .12), z0 + .6), .02, 5, 'timber', caps=False)
        B.box((0, s * (W / 2 + .12), z0 + .67), (L + .1, .06, .04), 'snow')
    for xx in (-.8, .8):
        cyl(B, (xx, -W / 2 - .16, .5), (xx, W / 2 + .16, .5), .04, 6, 'frame')
        for s in (-1, 1): wheel(B, (xx, s * (W / 2 + .14), .5), .48 if xx < 0 else .42, .06, 10)
    # Langbaum und Deichsel
    B.beam((-1.1, 0, .55), (1.1, 0, .55), .1, 'timber', .1, (0, 1, 0))
    # Gabeldeichsel: zwei Scherbäume links und rechts des Pferdes, Ortscheit vorn am Wagen
    for s in (-1, 1): B.curve([(1.15, s * .32, .55), (2.0, s * .44, .78), (3.0, s * .47, .98), (3.55, s * .45, 1.0)], .07, 'timber', .07, (0, s, 0))
    B.beam((1.35, -.5, .62), (1.35, .5, .62), .06, 'timber', .06, (1, 0, 0))
    # Ladung: Fässer und Schnee
    for k, xx in enumerate((-.7, 0, .7)):
        cyl(B, (xx, -.2, z0 + .05), (xx, -.2, z0 + .72), (.25, .25), 12, 'door')
        for hz in (.18, .55): cyl(B, (xx, -.2, z0 + hz), (xx, -.2, z0 + hz + .04), .255, 12, 'frame', caps=False)
        B.box((xx, -.2, z0 + .74), (.36, .36, .03), 'snow')
    B.box((0, .3, z0 + .08), (L - .3, .38, .07), 'snow')
    return B

def ladder():
    B = Builder(); H = 3.4; lean = .9
    for s in (-1, 1):
        B.beam((0, s * .22, 0), (lean, s * .2, H), .07, 'timber', .055, (-1, 0, 0))
    for k in range(10):
        t = (k + .6) / 10.6; x = lean * t; z = H * t
        cyl(B, (x, -.22, z), (x, .22, z), .018, 6, 'timber', caps=False)
        if k % 2 == 0: B.box((x + .012, 0, z + .028), (.04, .4, .018), 'snow')
    return B

def sled():
    """Hörnerschlitten: geschwungene Kufen mit Hörnern, Sitzlatten, Schnee."""
    B = Builder(); L = 1.4; rnd = random.Random(4)
    for s in (-1, 1):
        pts = [(-L / 2, s * .28, .04), (L / 2 - .25, s * .28, .04)]
        for k in range(1, 7):
            a = math.pi / 2 * k / 6; pts.append((L / 2 - .25 + math.sin(a) * .25, s * .28, .04 + (1 - math.cos(a)) * .25))
        pts.append((L / 2 - .05, s * .28, .55)); pts.append((L / 2 - .2, s * .28, .78))           # Horn
        B.curve(pts, .045, 'timber', .05, (0, s, 0))
        for xx in (-.55, -.2, .15, .45): B.beam((xx, s * .28, .06), (xx, s * .26, .3), .04, 'timber', .04, (0, s, 0))
        B.beam((-L / 2 + .05, s * .27, .3), (L / 2 - .1, s * .27, .3), .05, 'timber', .05, (0, s, 0))
    for k in range(6): B.box((-.6 + k * .2, 0, .33), (.14, .62, .025), 'door')
    B.box((0, 0, .36), (1.0, .5, .04), 'snow')
    return B

def tub():
    B = Builder(); R0, R1, H, n = .45, .38, .5, 16
    for k in range(n):
        a = 2 * math.pi * k / n; c, s = math.cos(a), math.sin(a)
        B.beam((c * R1, s * R1, 0), (c * R0, s * R0, H), 2 * math.pi * R0 / n - .008, 'door', .035, (c, s, 0))
    for hz, rr in ((.1, R1 + .012), (.38, R0 - .015)):
        for k in range(n):
            a1 = 2 * math.pi * k / n; a2 = 2 * math.pi * (k + 1) / n
            B.beam((math.cos(a1) * (rr + .02), math.sin(a1) * (rr + .02), hz), (math.cos(a2) * (rr + .02), math.sin(a2) * (rr + .02), hz), .045, 'frame', .012, (math.cos(a1), math.sin(a1), 0), ext=.01)
    cyl(B, (0, 0, .03), (0, 0, .07), R1 - .02, 14, 'door')
    cyl(B, (0, 0, .3), (0, 0, .44), R0 - .04, 14, 'snow')
    for s in (-1, 1): B.box((s * (R0 + .04), 0, H - .02), (.1, .08, .12), 'door')
    return B

def baskets():
    B = Builder(); rnd = random.Random(9)
    def basket(c, r, h):
        c = Vector(c); n = 14
        for k in range(n):
            a = 2 * math.pi * k / n
            cyl(B, c + Vector((math.cos(a) * r * .8, math.sin(a) * r * .8, 0)), c + Vector((math.cos(a) * r, math.sin(a) * r, h)), .012, 4, 'timber', caps=False)
        for j in range(6):
            t = (j + .5) / 6; rr = r * (.8 + .2 * t) + .006
            for k in range(n):
                a1 = 2 * math.pi * k / n; a2 = 2 * math.pi * (k + 1) / n
                B.beam(c + Vector((math.cos(a1) * rr, math.sin(a1) * rr, h * t)), c + Vector((math.cos(a2) * rr, math.sin(a2) * rr, h * t)), h / 6 - .006, 'door', .014, (math.cos(a1), math.sin(a1), 0), ch=0)
        cyl(B, c + Vector((0, 0, .01)), c + Vector((0, 0, .03)), r * .8, 12, 'door')
        return c + Vector((0, 0, h))
    t1 = basket((0, 0, 0), .26, .36); basket((.52, .06, 0), .24, .34); t3 = basket((.24, .02, .36), .22, .3)
    cyl(B, t3 + Vector((0, 0, 0)), t3 + Vector((0, 0, .05)), .21, 12, 'snow')
    B.box((0, 0, .37), (.3, .3, .03), 'snow')
    return B

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    only = sys.argv[2:]
    for nm, fn in (('cart', handcart), ('wagon', wagon), ('ladder', ladder), ('sled', sled), ('tub', tub), ('baskets', baskets)):
        if only and nm not in only: continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        B = fn(); o = B.finish(nm)
        bake_export(o, f'{out}/{nm}.glb', samples=8)
        print(nm, sum(len(p.vertices) - 2 for p in o.data.polygons), flush=True)
