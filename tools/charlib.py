"""Figurengenerator für Kaysersberg – baut eine Figur in Blender (Blickrichtung -Y, Z oben)."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, col, rough=.8, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    c = col if len(col) == 4 else (*col, 1)
    b.inputs['Base Color'].default_value = c
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m

def hexcol(h):
    h = h.lstrip('#'); r, g, b = (int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
    f = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), 1)

def obj_from(bm, name, m=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if m: o.data.materials.append(m)
    return o

def set_verts(o, f):
    v = np.array([x.co[:] for x in o.data.vertices])
    v = f(v)
    for i, x in enumerate(o.data.vertices): x.co = v[i]
    o.data.update()

def add_mod(o, kind, **kw):
    md = o.modifiers.new(kind, kind)
    for k, v in kw.items(): setattr(md, k, v)
    return md

def apply_all(o):
    bpy.context.view_layer.objects.active = o
    for md in list(o.modifiers):
        with bpy.context.temp_override(object=o, active_object=o):
            bpy.ops.object.modifier_apply(modifier=md.name)

def smooth(o):
    for p in o.data.polygons: p.use_smooth = True

def skin_object(name, nodes, edges, m, sub=2):
    """nodes: list of (pos, rx, ry); edges: index pairs."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([n[0] for n in nodes], edges, [])
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    add_mod(o, 'SKIN')
    sv = o.data.skin_vertices[0].data
    for i, n in enumerate(nodes): sv[i].radius = (n[1], n[2])
    sv[0].use_root = True
    add_mod(o, 'SUBSURF', levels=sub, render_levels=sub)
    apply_all(o); smooth(o)
    o.data.materials.append(m)
    return o

def gauss(v, c, s, amp, axis):
    d = ((v - np.array(c)) / np.array(s)) ** 2
    w = np.exp(-d.sum(1) / 2)
    v[:, axis] += amp * w
    return v

def head(L, skin, eyecol, haircol):
    parts = []
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=30, radius=.1)
    h = obj_from(bm, 'head', skin)
    jaw = L.get('jaw', 1.0); age = L.get('age', 0.4); fem = L.get('fem', 0)
    def shape(v):
        v = v * np.array([.76 - .03 * fem, .9, 1.14])
        z = v[:, 2]
        low = np.clip(-z / .11, 0, 1)
        v[:, 0] *= 1 - .38 * low ** 1.4 * (1.15 - .15 * jaw)
        v[:, 1] *= 1 - .18 * low
        back = np.clip(v[:, 1] / .09, 0, 1)
        v[:, 2] += .012 * back * np.clip(z / .1, 0, 1)
        front = np.clip(-v[:, 1] / .09, 0, 1)
        v[:, 1] -= .012 * front * np.clip(-(z + .07) / .04, 0, 1) * jaw  # Kinn
        for s in (-1, 1):
            v = gauss(v, (s * .033, -.085, .012), (.018, .03, .013), .014, 1)   # Augenhöhle
            v = gauss(v, (s * .047, -.07, -.012), (.02, .03, .018), -.006, 1)  # Wangenknochen
            v = gauss(v, (s * .03, -.08, .034), (.025, .03, .008), -.006 - .003 * (1 - fem), 1)  # Brauenbogen
        v = gauss(v, (0, -.09, -.008), (.01, .04, .028), -.022 - .004 * (1 - fem), 1)  # Nasenrücken
        v = gauss(v, (0, -.1, -.032), (.014, .04, .012), -.012, 1)  # Nasenspitze
        for s in (-1, 1):
            v = gauss(v, (s * .012, -.095, -.036), (.008, .04, .008), -.004, 1)  # Nasenflügel
        v = gauss(v, (0, -.09, -.052), (.028, .04, .005), .004, 1)  # Mundspalte
        v = gauss(v, (0, -.09, -.046), (.02, .04, .006), -.004, 1)  # Oberlippe
        v = gauss(v, (0, -.09, -.058), (.018, .04, .006), -.005, 1)  # Unterlippe
        v[:, 2] += 1.7
        return v
    set_verts(h, shape); smooth(h)
    add_mod(h, 'SUBSURF', levels=1); apply_all(h)
    parts.append(h)
    for s in (-1, 1):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=.0125)
        e = obj_from(bm, 'eye', mat('eyewhite', (.85, .83, .8, 1), .3)); e.location = (s * .032, -.069, 1.713); smooth(e); parts.append(e)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=.0068)
        i = obj_from(bm, 'iris', mat('iris_' + eyecol, hexcol(eyecol), .2)); i.location = (s * .032, -.0795, 1.713); i.scale = (1, .45, 1); smooth(i); parts.append(i)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=.1)
        ear = obj_from(bm, 'ear', skin); ear.scale = (.012, .028, .042); ear.location = (s * .077, .0, 1.705); ear.rotation_euler = (0, 0, s * .35); smooth(ear); parts.append(ear)
        # Lider: dünne Halbschalen über dem Auge
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=.0135)
        lid = obj_from(bm, 'lid', skin)
        lid.location = (s * .032, -.069, 1.7145); smooth(lid)
        bpy.context.view_layer.objects.active = lid
        bm = bmesh.new(); bm.from_mesh(lid.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < .004], context='VERTS'); bm.to_mesh(lid.data); bm.free()
        parts.append(lid)
        # Augenbraue
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        br = obj_from(bm, 'brow', mat('hair_' + haircol, hexcol(haircol), .9)); br.scale = (.026, .006, .005); br.location = (s * .033, -.083, 1.733); br.rotation_euler = (0, s * -.12, 0)
        add_mod(br, 'BEVEL', width=.4, segments=2); apply_all(br); smooth(br); parts.append(br)
    return parts

def hair(L, haircol, headobj):
    """Haarkappe und Bart als Schalen um den Kopf."""
    out = []
    hm = mat('hair_' + haircol, hexcol(haircol), .9)
    style = L.get('hairstyle', 'short')
    if style != 'none':
        c = headobj.copy(); c.data = headobj.data.copy(); bpy.context.collection.objects.link(c)
        c.data.materials.clear(); c.data.materials.append(hm)
        line = {'short': .03, 'long': .028, 'bald': .075, 'tonsure': .03}.get(style, .03)
        bm = bmesh.new(); bm.from_mesh(c.data)
        kill = []
        for v in bm.verts:
            z = v.co.z - 1.7; y = v.co.y
            front = y < -.02
            lim = line if front else (-.04 if style != 'long' else -.1)
            if style == 'bald': lim = .07 if front else .04
            if z < lim or (abs(v.co.x) > .06 and z < .0 and not y > .02): kill.append(v)
        bmesh.ops.delete(bm, geom=kill, context='VERTS')
        rng = random.Random(3)
        for v in bm.verts:
            n = v.normal
            v.co += n * (.008 + .006 * rng.random())
        if style == 'tonsure':
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z - 1.7 > .085], context='VERTS')
        bm.to_mesh(c.data); bm.free(); smooth(c)
        add_mod(c, 'SOLIDIFY', thickness=.006); apply_all(c)
        out.append(c)
    if L.get('beard'):
        c = headobj.copy(); c.data = headobj.data.copy(); bpy.context.collection.objects.link(c)
        c.data.materials.clear(); c.data.materials.append(hm)
        bm = bmesh.new(); bm.from_mesh(c.data)
        kill = [v for v in bm.verts if not (v.co.z - 1.7 < -.022 and v.co.y < .03 and not (abs(v.co.x) < .016 and -.06 < v.co.z - 1.7 < -.04))]
        bmesh.ops.delete(bm, geom=kill, context='VERTS')
        for v in bm.verts:
            v.co += v.normal * (.007 + .01 * max(0, -(v.co.z - 1.7 + .06)) / .04)
            if v.co.z - 1.7 < -.08: v.co.y -= .01; v.co.z -= .012 * L.get('beardlen', 1)
        bm.to_mesh(c.data); bm.free(); smooth(c)
        add_mod(c, 'SOLIDIFY', thickness=.004); apply_all(c)
        out.append(c)
    return out

def body(L, skin):
    k = L.get('build', 1.0); fem = L.get('fem', 0)
    sh = .19 - .02 * fem
    N = [
        ((0, 0, .95), .15 * k, .11 * k),    #0 Becken
        ((0, 0, 1.08), .13 * k, .1 * k),    #1 Taille
        ((0, 0, 1.28), .16 * k, .11 * k),   #2 Brust
        ((0, 0, 1.45), .1, .08),             #3 Schulterbasis
        ((0, -.005, 1.56), .045, .045),      #4 Hals
        ((-sh, .01, 1.44), .06, .055),       #5 Schulter L
        ((-sh - .05, .02, 1.17), .045, .045),#6 Ellbogen
        ((-sh - .08, -.01, .93), .032, .028),#7 Handgelenk
        ((sh, .01, 1.44), .06, .055),
        ((sh + .05, .02, 1.17), .045, .045),
        ((sh + .08, -.01, .93), .032, .028),
        ((-.095, 0, .93), .085 * k, .085 * k),#11 Hüfte
        ((-.1, -.01, .52), .055, .055),
        ((-.1, .02, .09), .04, .045),
        ((-.1, -.11, .035), .045, .03),
        ((.095, 0, .93), .085 * k, .085 * k),
        ((.1, -.01, .52), .055, .055),
        ((.1, .02, .09), .04, .045),
        ((.1, -.11, .035), .045, .03),
    ]
    E = [(0, 1), (1, 2), (2, 3), (3, 4), (3, 5), (5, 6), (6, 7), (3, 8), (8, 9), (9, 10), (0, 11), (11, 12), (12, 13), (13, 14), (0, 15), (15, 16), (16, 17), (17, 18)]
    b = skin_object('body', N, E, skin, 2)
    return b

def hand(side, skin, wrist):
    x0, y0, z0 = wrist
    s = side
    N = [((x0, y0, z0), .028, .018), ((x0 + s * .008, y0 - .005, z0 - .05), .033, .014), ((x0 + s * .01, y0 - .008, z0 - .085), .035, .012)]
    E = [(0, 1), (1, 2)]
    for fi, off in enumerate((-.022, -.007, .008, .022)):
        L = [.04, .03, .02][0:3]; ln = (.9, 1.0, .95, .78)[fi]
        prev = 2; base = (x0 + s * .01 + off * .9 * 1, y0 - .008, z0 - .09)
        pts = [(base[0] + off * .1, base[1] - .004, base[2] - .028 * ln), (base[0] + off * .15, base[1] - .008, base[2] - .052 * ln), (base[0] + off * .18, base[1] - .012, base[2] - .07 * ln)]
        for i, p in enumerate(pts):
            N.append((p, .0085 - i * .0012, .0075 - i * .001)); E.append((prev, len(N) - 1)); prev = len(N) - 1
    tb = [(x0 - s * .005, y0 - .025, z0 - .055), (x0 - s * .0, y0 - .04, z0 - .08), (x0 + s * .004, y0 - .05, z0 - .1)]
    prev = 1
    for i, p in enumerate(tb):
        N.append((p, .01 - i * .0012, .009)); E.append((prev, len(N) - 1)); prev = len(N) - 1
    return skin_object('hand', N, E, skin, 2)

def lathe(name, prof, m, seg=48, ysc=.8, folds=0, foldamp=0.0, foldz=1.0, xoff=0.0):
    """prof: list of (z, r) bottom→top. Falten unterhalb foldz."""
    bm = bmesh.new()
    rings = []
    for z, r in prof:
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            f = 1.0
            if folds and z < foldz:
                t = (foldz - z) / foldz
                f += foldamp * t * (math.sin(a * folds) * .7 + math.sin(a * folds * 2.3 + 1.3) * .3)
            ring.append(bm.verts.new((xoff + math.cos(a) * r * f, math.sin(a) * r * f * ysc, z)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(seg):
            a, b = rings[j][i], rings[j][(i + 1) % seg]; c, d = rings[j + 1][(i + 1) % seg], rings[j + 1][i]
            bm.faces.new((a, b, c, d))
    o = obj_from(bm, name, m); smooth(o)
    return o

def tube(name, pts, radii, m, seg=16):
    """Ärmel/Röhre entlang Punkten."""
    bm = bmesh.new(); rings = []
    for i, p in enumerate(pts):
        p = Vector(p)
        d = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        a = d.orthogonal().normalized(); b = d.cross(a)
        ring = [bm.verts.new(p + (a * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * radii[i]) for k in range(seg)]
        rings.append(ring)
    for j in range(len(rings) - 1):
        for k in range(seg):
            bm.faces.new((rings[j][k], rings[j][(k + 1) % seg], rings[j + 1][(k + 1) % seg], rings[j + 1][k]))
    o = obj_from(bm, name, m); smooth(o)
    return o

def character(L):
    """L: Beschreibung. Gibt Liste aller Objekte zurück."""
    random.seed(L.get('seed', 1))
    skin = mat('skin_' + L.get('skin', '#d9a07c'), hexcol(L.get('skin', '#d9a07c')), .55)
    objs = []
    hp = head(L, skin, L.get('eyes', '#4a3424'), L.get('hair', '#4a3020'))
    objs += hp
    objs += hair(L, L.get('hair', '#4a3020'), hp[0])
    objs.append(body(L, skin))
    k = L.get('build', 1.0); fem = L.get('fem', 0); sh = .19 - .02 * fem
    for s in (-1, 1):
        objs.append(hand(s, skin, (s * (sh + .08), -.01, .93)))
    robe = mat('robe_' + L['robe'], hexcol(L['robe']), .9)
    tunic = mat('tunic_' + L.get('tunic', L['robe']), hexcol(L.get('tunic', L['robe'])), .85)
    # Gewand: Rock + Oberteil als Drehkörper
    long_ = L.get('long', True)
    hem = .06 if long_ else .5
    prof = [(hem, .3 * k + (.04 if long_ else 0)), (hem + .02, .29 * k + (.04 if long_ else 0)), (.45, .25 * k), (.8, .19 * k), (.98, .165 * k), (1.08, .145 * k), (1.2, .165 * k), (1.32, .175 * k), (1.42, .15), (1.5, .085), (1.55, .062)]
    objs.append(lathe('gewand', prof, tunic if not long_ else robe, folds=L.get('folds', 9), foldamp=.07, foldz=1.0))
    if not long_:
        # Beinkleider + Stiefel
        for s in (-1, 1):
            objs.append(tube('bein', [(s * .1, 0, .93), (s * .1, -.01, .52), (s * .1, .015, .14)], [.088 * k, .06, .048], mat('hose_' + L.get('hose', '#4a4038'), hexcol(L.get('hose', '#4a4038')), .9)))
    boot = mat('boot', hexcol('#2e2218'), .7)
    for s in (-1, 1):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=.1)
        b = obj_from(bm, 'schuh', boot); b.scale = (.48, 1.05, .45 if long_ else 1.1); b.location = (s * .1, -.05, .05 if long_ else .1); smooth(b); objs.append(b)
    # Ärmel
    for s in (-1, 1):
        x = s * sh
        objs.append(tube('aermel', [(x * .6, .01, 1.46), (x, .012, 1.43), (x + s * .05, .02, 1.17), (x + s * .078, -.008, .965), (x + s * .08, -.01, .955)],
                         [.075, .075, .062, .05 + .01 * L.get('wide', 0), .035], tunic))
    # Gürtel
    bpy.ops.mesh.primitive_torus_add(major_radius=.152 * k, minor_radius=.014, major_segments=48, minor_segments=8, location=(0, 0, 1.08))
    belt = bpy.context.active_object; belt.scale = (1, .8, 1); belt.data.materials.append(mat('leder', hexcol('#3a2616'), .6)); smooth(belt); objs.append(belt)
    if L.get('apron'):
        am = mat('apron_' + L['apron'], hexcol(L['apron']), .95)
        segs = 14; bm = bmesh.new(); rows = []
        for j in range(9):
            z = 1.07 - j * (1.07 - (.25 if long_ else .55)) / 8
            prof_r = np.interp(z, [p[0] for p in prof], [p[1] for p in prof]) + .012
            row = []
            for i in range(segs):
                a = -math.pi / 2 + (i / (segs - 1) - .5) * (1.6 + .3 * j / 8)
                f = 1 + .03 * math.sin(i * 1.9 + j * .3) * j / 8
                row.append(bm.verts.new((math.cos(a) * prof_r * f, math.sin(a) * prof_r * .8 * f - .005, z)))
            rows.append(row)
        for j in range(len(rows) - 1):
            for i in range(segs - 1):
                bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
        ap = obj_from(bm, 'schuerze', am); smooth(ap); add_mod(ap, 'SOLIDIFY', thickness=.004); apply_all(ap); objs.append(ap)
    hat = L.get('hat')
    if hat == 'toque':
        hm = mat('weiss', hexcol('#eeeae0'), .9)
        objs.append(lathe('muetze', [(1.755, .088), (1.79, .094), (1.84, .11), (1.87, .118), (1.9, .11), (1.92, .085), (1.93, .0)], hm, seg=32, ysc=.95, folds=7, foldamp=.08, foldz=2.0, xoff=0))
        objs[-1].location.y = .005
    if hat == 'hood':
        hm = mat('hood_' + L.get('hc', '#5a4632'), hexcol(L.get('hc', '#5a4632')), .95)
        h = lathe('kapuze', [(1.45, .2), (1.52, .17), (1.6, .11), (1.7, .105), (1.8, .1), (1.86, .075), (1.9, .03), (1.91, 0)], hm, seg=36, ysc=1.0, folds=6, foldamp=.04, foldz=1.6)
        bm = bmesh.new(); bm.from_mesh(h.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -.035 and 1.6 < v.co.z < 1.83 and abs(v.co.x) < .075], context='VERTS')
        bm.to_mesh(h.data); bm.free(); h.location.y = .012
        add_mod(h, 'SOLIDIFY', thickness=.008); apply_all(h); objs.append(h)
    if hat == 'cap':
        hm = mat('cap_' + L.get('hc', '#7a2a2a'), hexcol(L.get('hc', '#7a2a2a')), .9)
        objs.append(lathe('kappe', [(1.765, .098), (1.79, .108), (1.82, .11), (1.845, .095), (1.86, .05), (1.865, 0)], hm, seg=32, ysc=.95, folds=10, foldamp=.04, foldz=2))
    if hat == 'kerchief':
        hm = mat('tuch_' + L.get('hc', '#efe9dc'), hexcol(L.get('hc', '#efe9dc')), .95)
        h = lathe('haube', [(1.62, .07), (1.66, .1), (1.72, .108), (1.78, .104), (1.83, .085), (1.86, .05), (1.87, 0)], hm, seg=36, ysc=1.05, folds=5, foldamp=.03, foldz=1.7)
        bm = bmesh.new(); bm.from_mesh(h.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -.025 and v.co.z < 1.79], context='VERTS')
        bm.to_mesh(h.data); bm.free(); h.location.y = .008
        add_mod(h, 'SOLIDIFY', thickness=.006); apply_all(h); objs.append(h)
    return objs

def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); o = bpy.context.active_object; o.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o

def bake_ao(o, samples=24):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples
    ca = o.data.color_attributes.new('AO', 'BYTE_COLOR', 'CORNER'); o.data.color_attributes.active_color = ca
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    sc.render.bake.target = 'VERTEX_COLORS'
    bpy.ops.object.bake(type='AO')

def decimate(o, ratio):
    add_mod(o, 'DECIMATE', ratio=ratio); apply_all(o)

def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)
