"""Pferd aus Skin-Modifier-Graphen (Blender/bpy). Blickrichtung -Y (im Spiel +Z), Z oben.
Objekte: body (mit Beinen), neck (Drehpunkt am Widerrist), head (Drehpunkt am Genick), tail (Drehpunkt am Schweifansatz), blanket.
Vertexfarben: Hufe, Mähne, Maul dunkel; die Fellfarbe setzt das Spiel als Materialfarbe."""
import sys, math
import bpy, bmesh
from mathutils import Vector

def skin_obj(name, pivot, verts, edges, radii, subd=1, shade=None):
    piv = Vector(pivot)
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(Vector(v) - piv) for v in verts], edges, [])
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.location = piv
    md = o.modifiers.new('skin', 'SKIN'); md.use_smooth_shade = True
    for i, r in enumerate(radii):
        sv = me.skin_vertices[0].data[i]; sv.radius = (r if isinstance(r, (int, float)) else r[0], r if isinstance(r, (int, float)) else r[1])
    me.skin_vertices[0].data[0].use_root = True
    if subd: s = o.modifiers.new('sub', 'SUBSURF'); s.levels = subd; s.render_levels = subd
    bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
    paint(o, shade)
    return o

def paint(o, fn):
    me = o.data
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); me.color_attributes.active_color = ca
    mw = o.matrix_world
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = mw @ me.vertices[me.loops[li].vertex_index].co
            c = fn(v) if fn else (1, 1, 1)
            ca.data[li].color = (*c, 1)
    for p in me.polygons: p.use_smooth = True

def prim(kind, name, loc, scale, col, rot=(0, 0, 0)):
    if kind == 'cone': bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=1, depth=2, location=loc, rotation=rot)
    elif kind == 'sphere': bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=1, location=loc, rotation=rot)
    else: bpy.ops.mesh.primitive_cube_add(size=2, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    paint(o, lambda v: col); return o

def join(objs, name, pivot):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join()
    o = bpy.context.active_object; o.name = name
    # Ursprung auf den Drehpunkt setzen
    bpy.context.scene.cursor.location = pivot; bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    return o

def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    def coat(v):
        if v.z < .075: return (.14, .12, .11)                       # Huf
        if v.z < .3: return (.82, .8, .78)                          # Fessel etwas dunkler
        return (1, 1, 1)
    # Rumpf mit Beinen
    V = [(0, .8, 1.33), (0, .5, 1.37), (0, 0, 1.31), (0, -.45, 1.33), (0, -.7, 1.32)]
    R = [(.2, .25), (.29, .34), (.32, .37), (.3, .36), (.23, .3)]
    E = [(0, 1), (1, 2), (2, 3), (3, 4)]
    def leg(pts, rr, attach):
        i0 = len(V)
        for p, r in zip(pts, rr): V.append(p); R.append(r)
        E.append((attach, i0))
        for k in range(len(pts) - 1): E.append((i0 + k, i0 + k + 1))
    for s in (-1, 1):
        leg([(s * .19, -.62, 1.05), (s * .2, -.64, .74), (s * .2, -.64, .5), (s * .2, -.63, .22), (s * .2, -.66, .1), (s * .2, -.7, .035)], [.15, .085, .07, .052, .062, .072], 3)
        leg([(s * .2, .52, 1.08), (s * .22, .4, .78), (s * .2, .66, .5), (s * .2, .64, .22), (s * .2, .66, .1), (s * .2, .69, .035)], [.19, .12, .07, .052, .062, .072], 1)
    body = skin_obj('body', (0, 0, 0), V, E, R, 1, coat)
    # Hals mit Mähne
    NP = Vector((0, -.7, 1.5))
    neck = skin_obj('neck_s', NP, [(0, -.62, 1.42), (0, -.8, 1.6), (0, -.93, 1.8), (0, -1.0, 1.95)], [(0, 1), (1, 2), (2, 3)], [(.15, .25), (.12, .19), (.1, .15), (.09, .12)], 1, None)
    mane = [prim('cube', f'mane{k}', (0, -.66 - k * .065, 1.63 + k * .06), (.03, .05, .08), (.13, .1, .08), (-.7, 0, 0)) for k in range(6)]
    neck = join([neck] + mane, 'neck', NP)
    # Kopf
    HP = Vector((0, -1.0, 1.93))
    def headc(v):
        return (.25, .2, .18) if v.y < -1.42 else (1, 1, 1)
    head = skin_obj('head_s', HP, [(0, -1.0, 1.93), (0, -1.16, 1.84), (0, -1.36, 1.64), (0, -1.47, 1.53)], [(0, 1), (1, 2), (2, 3)], [(.12, .14), (.12, .13), (.095, .1), (.085, .085)], 1, headc)
    ears = [prim('cone', f'ear{s}', (s * .07, -1.0, 2.08), (.035, .025, .07), (.9, .9, .9), (-.2, s * .2, 0)) for s in (-1, 1)]
    eyes = [prim('sphere', f'eye{s}', (s * .105, -1.12, 1.86), (.022, .022, .022), (.05, .05, .05)) for s in (-1, 1)]
    fl = prim('cube', 'forelock', (0, -1.06, 1.98), (.03, .06, .06), (.13, .1, .08), (-.4, 0, 0))
    head = join([head] + ears + eyes + [fl], 'head', HP)
    # Schweif
    TP = Vector((0, .82, 1.34))
    tail = skin_obj('tail', TP, [(0, .82, 1.34), (0, .92, 1.12), (0, .95, .78), (0, .92, .5)], [(0, 1), (1, 2), (2, 3)], [.05, .09, .07, .025], 1, lambda v: (.13, .1, .08))
    # Decke über dem Rücken
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.44, depth=.95, location=(0, -.05, 1.33), rotation=(math.pi / 2, 0, 0))
    bl = bpy.context.active_object; bl.name = 'blanket'
    bm = bmesh.new(); bm.from_mesh(bl.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -.18 or (v.co.y < .0 and False)], context='VERTS') if False else None
    # nur obere Hälfte: Vertices unterhalb des Bauchs löschen
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (bl.matrix_world @ v.co).z < 1.08], context='VERTS')
    bm.to_mesh(bl.data); bm.free()
    sol = bl.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = .03; bpy.context.view_layer.objects.active = bl; bpy.ops.object.modifier_apply(modifier='sol')
    bpy.ops.object.select_all(action='DESELECT'); bl.select_set(True); bpy.context.view_layer.objects.active = bl
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    paint(bl, lambda v: (1, 1, 1))
    for o in bpy.data.objects: o.select_set(o.type == 'MESH')
    for o in bpy.data.objects:
        if o.type == 'MESH': print(o.name, len(o.data.polygons), tuple(round(c, 2) for c in o.location))
    bpy.ops.export_scene.gltf(filepath=out, use_selection=True, export_format='GLB', export_vertex_color='ACTIVE', export_normals=True, export_materials='NONE', export_yup=True)

if __name__ == '__main__':
    build(sys.argv[1])
