"""Skelett, Gewichte (MPFB game_engine, vereinfacht) und prozedurale Animationen für die Figuren."""
import json, math, numpy as np, bpy
from mathutils import Vector, Matrix, Euler, kdtree
RD = '/home/claude/mpfb2/src/mpfb/data/rigs/standard'
RIG = json.load(open(f'{RD}/rig.game_engine.json'))
KEEP = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head', 'clavicle_l', 'upperarm_l', 'lowerarm_l', 'hand_l', 'clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r',
        'thigh_l', 'calf_l', 'foot_l', 'thigh_r', 'calf_r', 'foot_r']
_W = None
def mapb(b):
    if b in KEEP: return b
    if b.split('_')[0] in ('index', 'middle', 'ring', 'pinky', 'thumb'): return 'hand_' + b[-1]
    if b.startswith('ball'): return 'foot_' + b[-1]
    return 'pelvis'
def base_weights():
    global _W
    if _W is not None: return _W
    W = json.load(open(f'{RD}/weights.game_engine.json'))['weights']
    wt = [dict() for _ in range(19158)]
    for b, lst in W.items():
        mb = mapb(b)
        for i, w in lst: wt[i][mb] = wt[i].get(mb, 0) + w
    for d in wt:
        it = sorted(d.items(), key=lambda a: -a[1])[:4]; s = sum(w for _, w in it) or 1
        d.clear(); d.update({k: w / s for k, w in it})
        if not d: d['pelvis'] = 1
    _W = wt; return wt

def jpos(R, spec):
    st = spec.get('strategy')
    if st == 'CUBE': return Vector(R.P[R.verts_of(spec['cube_name'])].mean(0))
    if st in ('MEAN', 'VERTEX'):
        vi = spec.get('vertex_indices') or [spec.get('vertex_index')]
        return Vector(R.P[vi].mean(0))
    return Vector(spec.get('default_position', (0, 0, 0)))

def build_armature(R, name='rig'):
    arm = bpy.data.armatures.new(name); ob = bpy.data.objects.new(name, arm); bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode='EDIT')
    E = {}
    for b in KEEP:
        d = RIG[b]; eb = arm.edit_bones.new(b); eb.head = jpos(R, d['head']); eb.tail = jpos(R, d['tail'])
        if (eb.tail - eb.head).length < .01: eb.tail = eb.head + Vector((0, 0, .05))
        par = d['parent']
        while par and par not in KEEP: par = RIG[par]['parent']
        if par: eb.parent = E[par]
        eb.use_connect = False; E[b] = eb
    for b, eb in E.items():
        axis = eb.tail - eb.head
        eb.align_roll(Vector((0, 0, 1)) if abs(axis.normalized().z) < .5 and b.startswith('foot') else Vector((0, -1, 0)))
    bpy.ops.object.mode_set(mode='OBJECT')
    return ob

def assign_weights(objs, R):
    """Jedes Teil bekommt die Gewichte des nächsten Grundmodell-Vertex seiner Quellgruppe."""
    wt = base_weights(); trees = {}
    def tree(g):
        if g in trees: return trees[g]
        vi = R.verts_of(g); kd = kdtree.KDTree(len(vi))
        for k, i in enumerate(vi): kd.insert(R.P[i], i)
        kd.balance(); trees[g] = kd; return kd
    for o in objs:
        src = o.get('wsrc', 'body'); kd = tree(src)
        for b in KEEP:
            if b not in o.vertex_groups: o.vertex_groups.new(name=b)
        mw = o.matrix_world
        for v in o.data.vertices:
            co, i, d = kd.find(mw @ v.co)
            for b, w in wt[i].items(): o.vertex_groups[b].add([v.index], w, 'REPLACE')

# ---------------- Animationen ----------------
# Konvention: +X am Oberarm/Oberschenkel = nach vorn heben; Unterarm-X = absolute Ellenbogenbeugung (0 = gestreckt),
# die Beugung des Ruhe-Skeletts (MakeHuman: ca. 60°) wird in make_actions abgezogen. Oberarm-Z: rechts negativ = abspreizen.
FPS = 30
def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def seg(t, pts):
    """stückweise geglättete Interpolation: pts=[(t,v),...]"""
    if t <= pts[0][0]: return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1: return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0))
    return pts[-1][1]
S = math.sin; C = math.cos; P2 = 2 * math.pi

def legs_walk(p, amp=1.0):
    """Ruhiger Gang: Knie beugt im Schwung nur mäßig, Fuß rollt ab."""
    d = {}
    for s, ph in (('l', 0), ('r', math.pi)):
        q = p + ph
        swing = max(0, S(q + 1.2))                      # Schwungphase (Bein vorne unterwegs)
        d[f'thigh_{s}'] = (.32 * amp * S(q) + .03, 0, 0)
        d[f'calf_{s}'] = (-(.06 + .62 * amp * swing ** 1.3), 0, 0)
        d[f'foot_{s}'] = (.16 * amp * S(q - .6) + .1 * swing - .04, 0, 0)
    return d
def arms_rest(d, a=.04, e=.22):
    for s, sg in (('l', 1), ('r', -1)):
        d.setdefault(f'upperarm_{s}', (a, 0, sg * .06)); d.setdefault(f'lowerarm_{s}', (e, 0, 0)); d.setdefault(f'hand_{s}', (-.08, 0, 0))
    return d

def clip_idle(t, L):
    """Stehen: Atmen, Gewicht verlagern, gelegentlich ein ruhiger Blick zur Seite."""
    p = P2 * t / L; d = {}
    br = S(p * 3)                                       # Atmung
    look = seg((t / L) % 1, [(0, 0), (.35, 0), (.45, 1), (.65, 1), (.75, 0), (1, 0)]) * .22
    d['spine_02'] = (.012 * br, 0, 0); d['spine_03'] = (.015 * br, .02 * S(p), 0)
    d['neck_01'] = (.02, look * .5, 0); d['head'] = (.02 + .01 * br, look * .5, 0)
    d['pelvis'] = (0, .02 * S(p), .015 * S(p))
    d['thigh_l'] = (0, 0, .02 * S(p)); d['thigh_r'] = (0, 0, .02 * S(p))
    d['upperarm_l'] = (.04 + .01 * br, 0, .07); d['upperarm_r'] = (.04 + .01 * br, 0, -.07)
    d['lowerarm_l'] = (.25, 0, 0); d['lowerarm_r'] = (.25, 0, 0)
    return arms_rest(d), {'pelvis': (0, .003 * br, 0)}
def clip_walk(t, L, carry=None):
    p = P2 * t / L; d = legs_walk(p)
    d['pelvis'] = (0, -.06 * S(p), .02 * C(p)); d['spine_01'] = (.03, .03 * S(p), 0); d['spine_03'] = (.01, .07 * S(p), 0); d['neck_01'] = (0, -.05 * S(p), 0); d['head'] = (-.02, -.04 * S(p), 0)
    sw = lambda s: -S(p) if s == 'l' else S(p)
    if carry is None:
        for s, sg in (('l', 1), ('r', -1)):
            d[f'upperarm_{s}'] = (.22 * sw(s) + .03, 0, sg * .08); d[f'lowerarm_{s}'] = (.22 + .18 * max(0, sw(s)), 0, 0); d[f'hand_{s}'] = (-.08, 0, 0)
    elif carry == 'front':                       # Korb / Holz vor dem Bauch
        for s, sg in (('l', 1), ('r', -1)):
            d[f'upperarm_{s}'] = (.3 + .02 * S(2 * p), 0, sg * .2); d[f'lowerarm_{s}'] = (1.45, 0, 0); d[f'hand_{s}'] = (.1, 0, 0)
        d['spine_01'] = (-.06, 0, 0)
    elif carry == 'shoulder':                    # Sack auf der rechten Schulter
        d['upperarm_l'] = (.22 * sw('l'), 0, .08); d['lowerarm_l'] = (.25 + .15 * max(0, sw('l')), 0, 0)
        d['upperarm_r'] = (.35, 0, -1.25); d['lowerarm_r'] = (2.25, 0, 0); d['hand_r'] = (.2, 0, 0); d['neck_01'] = (0, 0, .12); d['spine_02'] = (0, 0, -.05)
    elif carry == 'side':                        # Eimer rechts, Körper lehnt nach links
        d['upperarm_l'] = (.22 * sw('l'), 0, .25); d['lowerarm_l'] = (.3, 0, 0)
        d['upperarm_r'] = (.02, 0, -.14); d['lowerarm_r'] = (.08, 0, 0); d['spine_02'] = (0, 0, .08)
    return d, {'pelvis': (0, .015 * C(2 * p), 0)}
def clip_talk(t, L, side='r'):
    """Gespräch: ruhige Handgeste, Nicken, Gewicht verlagern – keine Verdrehung der Unterarme."""
    p = P2 * t / L; x = (t / L) % 1; d = {}
    o = 'l' if side == 'r' else 'r'; sg = -1 if side == 'r' else 1
    g = seg(x, [(0, 0), (.1, 1), (.3, .7), (.45, 1), (.6, .2), (.75, 0), (1, 0)])
    g2 = seg(x, [(0, 0), (.5, 0), (.62, 1), (.8, .8), (.92, 0), (1, 0)])
    d[f'upperarm_{side}'] = (.15 + .3 * g, 0, sg * (.1 + .06 * g)); d[f'lowerarm_{side}'] = (.35 + 1.0 * g, 0, 0); d[f'hand_{side}'] = (-.08 - .25 * g, 0, 0)
    d[f'upperarm_{o}'] = (.08 + .15 * g2, 0, -sg * .08); d[f'lowerarm_{o}'] = (.3 + .8 * g2, 0, 0)
    nod = seg(x, [(0, 0), (.15, 1), (.25, 0), (.55, 0), (.65, 1), (.72, 0), (1, 0)])
    d['neck_01'] = (.03 + .05 * nod, .05 * S(p), 0); d['head'] = (.03 + .04 * nod, .03 * S(p), 0)
    d['spine_03'] = (.02 * g, .03 * S(p * .5), 0); d['pelvis'] = (0, .025 * S(p * .5), .01 * S(p * .5))
    return arms_rest(d), {}
import os
HP = [float(v) for v in os.environ.get('HP', '1.65,-.78,1.3,.55').split(',')]
def clip_hammer(t, L, low=False):
    """Hammerschlag rechts, Zange links auf dem Amboss. Ausholen seitlich am Kopf vorbei, Schlag bei x=.7."""
    x = t / L
    K = [(0, 0), (.42, 1), (.55, 1), (.7, 0), (.78, .06), (1, 0)]        # 0 = Schlagpunkt, 1 = ausgeholt
    k = seg(x, K)
    if not low:
        sh = .55 + (HP[0] - .55) * k; ab = -.12 + (HP[1] + .12) * k; el = .35 + (HP[2] - .35) * k; tw = HP[3] * k
        lean = .16 - .08 * k
        d = {'upperarm_r': (sh, tw, ab), 'lowerarm_r': (el, 0, 0), 'hand_r': (-.15 + .45 * k - .25 * seg(x, [(0, 0), (.62, 0), (.7, 1), (.8, 0), (1, 0)]), 0, 0),
             'upperarm_l': (.62, 0, .12), 'lowerarm_l': (.75, 0, 0), 'hand_l': (-.2, 0, 0),
             'spine_01': (lean, 0, 0), 'spine_02': (.06, -.12 * k, 0), 'spine_03': (.02, -.06 * k, 0), 'neck_01': (.12, 0, 0), 'head': (.18 - .08 * k, .05 * k, 0),
             'thigh_l': (.18, 0, 0), 'calf_l': (-.22, 0, 0), 'thigh_r': (-.1, 0, 0), 'calf_r': (-.05, 0, 0)}
    else:
        sh = .3 + (1.2 - .3) * k; el = .2 + (1.3 - .2) * k
        d = {'upperarm_r': (sh, 0, -.15 - .15 * k), 'lowerarm_r': (el, 0, 0), 'hand_r': (-.1 + .3 * k, 0, 0),
             'upperarm_l': (.45, 0, .1), 'lowerarm_l': (.5, 0, 0),
             'spine_01': (.38, 0, 0), 'spine_02': (.1, -.08 * k, 0), 'neck_01': (-.05, 0, 0), 'head': (.1, 0, 0),
             'thigh_l': (.45, 0, 0), 'calf_l': (-.6, 0, 0), 'foot_l': (.15, 0, 0), 'thigh_r': (.3, 0, 0), 'calf_r': (-.55, 0, 0), 'foot_r': (.25, 0, 0)}
    return d, {'pelvis': (0, -.07 if low else -.015, 0)}
def clip_arrange(t, L):
    x = t / L
    r1 = seg(x, [(0, .1), (.15, .9), (.4, .9), (.55, .15), (1, .1)]); r2 = seg(x, [(0, .1), (.45, .1), (.6, .85), (.85, .85), (1, .1)])
    d = {'spine_01': (.14 + .22 * max(r1, r2), 0, 0), 'spine_02': (.06, .12 * (r1 - r2), 0), 'head': (.25, .08 * (r1 - r2), 0),
         'upperarm_r': (.2 + .75 * r1, 0, -.1), 'lowerarm_r': (.5 + .35 * r1, 0, 0), 'hand_r': (-.2 * r1, 0, 0),
         'upperarm_l': (.2 + .75 * r2, 0, .1), 'lowerarm_l': (.5 + .35 * r2, 0, 0), 'hand_l': (-.2 * r2, 0, 0)}
    return d, {}
def clip_throw(t, L):
    x = t / L
    cr = seg(x, [(0, 0), (.25, 1), (.42, 1), (.58, 0), (1, 0)])
    wind = seg(x, [(0, 0), (.45, 0), (.62, 1), (.68, 1), (.74, 0), (1, 0)]); fol = seg(x, [(0, 0), (.68, 0), (.74, 1), (.85, 1), (1, 0)])
    d = {'spine_01': (.55 * cr - .12 * wind + .25 * fol, .25 * wind - .2 * fol, 0), 'spine_02': (.2 * cr, 0, 0), 'head': (.2 * cr - .15 * wind, 0, 0),
         'thigh_l': (.9 * cr + .25 * fol, 0, 0), 'calf_l': (-1.3 * cr, 0, 0), 'foot_l': (.4 * cr, 0, 0), 'thigh_r': (.9 * cr - .2 * fol, 0, 0), 'calf_r': (-1.3 * cr, 0, 0), 'foot_r': (.4 * cr, 0, 0),
         'upperarm_r': (.9 * cr + 2.3 * wind + 1.3 * fol, 0, -.2 - .35 * wind), 'lowerarm_r': (.4 + .5 * cr + 1.4 * wind - .2 * fol, 0, 0),
         'upperarm_l': (.9 * cr + .5 * wind, 0, .15 + .3 * wind), 'lowerarm_l': (.4 + .5 * cr + .4 * wind, 0, 0)}
    return d, {'pelvis': (0, -.32 * cr, 0)}

CLIPS = {'idle': (6.0, clip_idle), 'walk': (1.05, clip_walk), 'carry': (1.1, lambda t, L: clip_walk(t, L, 'front')), 'shoulder': (1.1, lambda t, L: clip_walk(t, L, 'shoulder')),
         'bucket': (1.05, lambda t, L: clip_walk(t, L, 'side')), 'talk': (4.0, clip_talk), 'chat': (5.0, lambda t, L: clip_talk(t, L, 'l')), 'hammer': (1.3, clip_hammer),
         'cooper': (1.0, lambda t, L: clip_hammer(t, L, True)), 'arrange': (3.6, clip_arrange), 'throw': (2.4, clip_throw)}

def rest_elbow(ob, s):
    """Beugung des Ellenbogens im Ruhe-Skelett (Winkel zwischen Ober- und Unterarm)."""
    ua = ob.data.bones[f'upperarm_{s}']; la = ob.data.bones[f'lowerarm_{s}']
    a = (ua.tail_local - ua.head_local).normalized(); b = (la.tail_local - la.head_local).normalized()
    return math.acos(max(-1, min(1, a.dot(b))))

def make_actions(ob, names=None, kid=False):
    pb = ob.pose.bones
    for b in pb: b.rotation_mode = 'XYZ'
    if not ob.animation_data: ob.animation_data_create()
    REL = {f'lowerarm_{s}': rest_elbow(ob, s) for s in 'lr'}
    bpy.context.scene.render.fps = FPS
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    acts = []
    for nm in (names or CLIPS):
        L, fn = CLIPS[nm]
        if kid and nm in ('walk', 'carry', 'shoulder', 'bucket'): L *= .8
        act = bpy.data.actions.new(nm); ob.animation_data.action = act
        n = max(2, round(L * FPS))
        for k in range(n + 1):
            t = L * k / n; fr = 1 + k
            rot, loc = fn(t % L if k < n else 0, L)
            for b in pb:
                r = list(rot.get(b.name, (0, 0, 0)))
                if b.name in REL:
                    if b.name not in rot: r[0] = .22
                    r[0] -= REL[b.name]
                b.rotation_euler = Euler(r, 'XYZ'); b.keyframe_insert('rotation_euler', frame=fr, group=b.name)
                l = loc.get(b.name)
                b.location = Vector(l) if l else Vector((0, 0, 0))
                if b.name == 'pelvis': b.keyframe_insert('location', frame=fr, group=b.name)
        act.use_fake_user = True; acts.append(act)
        tr = ob.animation_data.nla_tracks.new(); tr.name = nm; st = tr.strips.new(nm, 1, act); tr.mute = True
    ob.animation_data.action = None
    for b in pb: b.rotation_euler = (0, 0, 0); b.location = (0, 0, 0)
    return acts
