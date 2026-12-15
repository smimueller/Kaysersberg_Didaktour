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
FPS = 24
def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def seg(t, pts):
    """stückweise geglättete Interpolation: pts=[(t,v),...]"""
    if t <= pts[0][0]: return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1: return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0))
    return pts[-1][1]
S = math.sin; C = math.cos; P2 = 2 * math.pi

def legs_walk(p, amp=1.0):
    d = {}
    for s, ph in (('l', 0), ('r', math.pi)):
        q = p + ph
        d[f'thigh_{s}'] = (.40 * amp * S(q), 0, 0)
        d[f'calf_{s}'] = (-(.08 + .75 * amp * max(0, C(q)) ** 1.6), 0, 0)
        d[f'foot_{s}'] = (.22 * amp * S(q - .9) - .05, 0, 0)
    return d
def arms_rest(d, a=.06, e=.18):
    for s in 'lr':
        d.setdefault(f'upperarm_{s}', (a, 0, 0)); d.setdefault(f'lowerarm_{s}', (e, 0, 0))
    return d

def clip_idle(t, L):
    p = P2 * t / L; d = {}
    d['spine_02'] = (.015 * S(p * 2), 0, 0); d['spine_03'] = (.02 * S(p * 2 + .5), .03 * S(p), 0)
    d['neck_01'] = (.03 * S(p + 1), .18 * S(p * .5 + .3) * ease(abs(S(p * .5))), 0); d['head'] = (.03 * S(p * 2 + 2), .1 * S(p * .5), 0)
    d['pelvis'] = (0, .025 * S(p), .012 * S(p))
    d['upperarm_l'] = (.05 + .02 * S(p * 2), 0, .03); d['upperarm_r'] = (.05 + .02 * S(p * 2 + 1), 0, -.03)
    return arms_rest(d), {'pelvis': (0, .004 * S(p * 2), 0)}
def clip_walk(t, L, carry=None):
    p = P2 * t / L; d = legs_walk(p)
    d['pelvis'] = (0, -.07 * S(p), .03 * C(p)); d['spine_01'] = (.05, 0, 0); d['spine_03'] = (.02, .1 * S(p), 0); d['head'] = (-.04, -.05 * S(p), 0)
    if carry is None:
        d['upperarm_l'] = (-.32 * S(p), 0, .04); d['upperarm_r'] = (.32 * S(p), 0, -.04)
        d['lowerarm_l'] = (.06 + .14 * max(0, -S(p)), 0, 0); d['lowerarm_r'] = (.06 + .14 * max(0, S(p)), 0, 0)
    elif carry == 'front':
        for s, sg in (('l', 1), ('r', -1)): d[f'upperarm_{s}'] = (.32 + .03 * S(p), 0, -sg * .12); d[f'lowerarm_{s}'] = (1.25, 0, 0); d[f'hand_{s}'] = (.1, 0, 0)
        d['spine_01'] = (-.06, 0, 0)
    elif carry == 'shoulder':
        d['upperarm_l'] = (-.3 * S(p), 0, .04); d['lowerarm_l'] = (.25, 0, 0)
        d['upperarm_r'] = (.5, -.3, -1.05); d['lowerarm_r'] = (2.1, 0, 0); d['hand_r'] = (0, 0, .3); d['neck_01'] = (0, 0, .12)
    elif carry == 'side':
        d['upperarm_l'] = (-.3 * S(p), 0, .04); d['lowerarm_l'] = (.25, 0, 0)
        d['upperarm_r'] = (.03, 0, -.12); d['lowerarm_r'] = (.12, 0, 0); d['spine_02'] = (0, 0, .08)
    return d, {'pelvis': (0, .022 * C(2 * p), 0)}
def clip_talk(t, L, side='r'):
    p = P2 * t / L; d = {}
    o = 'l' if side == 'r' else 'r'; sg = -1 if side == 'r' else 1
    g = .5 + .5 * S(p) ; g2 = .5 + .5 * S(p * 2 + 1)
    d[f'upperarm_{side}'] = (.35 + .25 * g, 0, sg * (.25 + .1 * g2)); d[f'lowerarm_{side}'] = (1.0 + .45 * g2, .4 * g, 0); d[f'hand_{side}'] = (-.2 * g, .3 * g2, 0)
    d[f'upperarm_{o}'] = (.12 + .12 * g2 * (S(p * .5) > 0), 0, -sg * .06); d[f'lowerarm_{o}'] = (.35 + .4 * g2 * (S(p * .5) > 0), 0, 0)
    d['neck_01'] = (.05 * S(p * 3), .08 * S(p * .7), 0); d['head'] = (.08 * max(0, S(p * 3 + .5)), .05 * S(p), .03 * S(p * .5))
    d['spine_03'] = (.03 * g, .05 * S(p * .5), 0); d['pelvis'] = (0, .03 * S(p * .5), .01 * S(p * .5))
    return arms_rest(d), {}
def clip_hammer(t, L, low=False):
    x = t / L
    up = seg(x, [(0, .55), (.5, 2.5 if not low else 1.9), (.62, 2.5 if not low else 1.9), (.72, .55), (1, .55)])
    el = seg(x, [(0, .5), (.5, 1.7), (.62, 1.75), (.72, .35), (1, .5)])
    d = {'upperarm_r': (up, 0, -.18), 'lowerarm_r': (el, 0, 0), 'hand_r': (seg(x, [(0, 0), (.6, -.5), (.72, .4), (1, 0)]), 0, 0),
         'upperarm_l': (.55, 0, .15), 'lowerarm_l': (1.0, 0, 0), 'spine_01': (.12 if not low else .3, 0, 0), 'spine_02': (.08 + .06 * seg(x, [(0, 0), (.7, 1), (1, 0)]), .06, 0),
         'neck_01': (.15, 0, 0), 'head': (.18, 0, 0), 'thigh_l': (.12, 0, 0), 'calf_l': (-.16, 0, 0), 'thigh_r': (-.06, 0, 0)}
    if low: d.update({'thigh_l': (.35, 0, 0), 'calf_l': (-.5, 0, 0), 'thigh_r': (.25, 0, 0), 'calf_r': (-.4, 0, 0)})
    return d, {'pelvis': (0, -.05 if low else 0, 0)}
def clip_arrange(t, L):
    p = P2 * t / L; x = t / L
    r1 = seg(x, [(0, .1), (.15, .85), (.4, .85), (.55, .15), (1, .1)]); r2 = seg(x, [(0, .1), (.45, .1), (.6, .8), (.85, .8), (1, .1)])
    d = {'spine_01': (.12 + .2 * max(r1, r2), 0, 0), 'spine_02': (.06, .1 * (r1 - r2), 0), 'head': (.25, 0, 0),
         'upperarm_r': (.25 + .55 * r1, 0, -.1), 'lowerarm_r': (.4 + .6 * r1, 0, 0), 'upperarm_l': (.25 + .55 * r2, 0, .1), 'lowerarm_l': (.4 + .6 * r2, 0, 0)}
    return d, {}
def clip_throw(t, L):
    x = t / L
    cr = seg(x, [(0, 0), (.25, 1), (.42, 1), (.58, 0), (1, 0)])
    wind = seg(x, [(0, 0), (.45, 0), (.62, 1), (.68, 1), (.74, 0), (1, 0)]); fol = seg(x, [(0, 0), (.68, 0), (.74, 1), (.85, 1), (1, 0)])
    d = {'spine_01': (.55 * cr - .12 * wind + .25 * fol, .25 * wind - .2 * fol, 0), 'spine_02': (.2 * cr, 0, 0), 'head': (.2 * cr - .15 * wind, 0, 0),
         'thigh_l': (.9 * cr + .25 * fol, 0, 0), 'calf_l': (-1.3 * cr, 0, 0), 'foot_l': (.4 * cr, 0, 0), 'thigh_r': (.9 * cr - .2 * fol, 0, 0), 'calf_r': (-1.3 * cr, 0, 0), 'foot_r': (.4 * cr, 0, 0),
         'upperarm_r': (.9 * cr + 2.6 * wind + 1.2 * fol, 0, -.2 - .3 * wind), 'lowerarm_r': (.4 * cr + 1.6 * wind + .2 * fol, 0, 0),
         'upperarm_l': (.9 * cr + .5 * wind, 0, .15 + .3 * wind), 'lowerarm_l': (.4 * cr + .4 * wind, 0, 0)}
    return d, {'pelvis': (0, -.32 * cr, 0)}

CLIPS = {'idle': (6.0, clip_idle), 'walk': (1.05, clip_walk), 'carry': (1.1, lambda t, L: clip_walk(t, L, 'front')), 'shoulder': (1.1, lambda t, L: clip_walk(t, L, 'shoulder')),
         'bucket': (1.05, lambda t, L: clip_walk(t, L, 'side')), 'talk': (4.0, clip_talk), 'chat': (5.0, lambda t, L: clip_talk(t, L, 'l')), 'hammer': (1.2, clip_hammer),
         'cooper': (.95, lambda t, L: clip_hammer(t, L, True)), 'arrange': (3.6, clip_arrange), 'throw': (2.4, clip_throw)}

def make_actions(ob, names=None, kid=False):
    pb = ob.pose.bones
    for b in pb: b.rotation_mode = 'XYZ'
    if not ob.animation_data: ob.animation_data_create()
    acts = []
    for nm in (names or CLIPS):
        L, fn = CLIPS[nm]
        if kid and nm in ('walk', 'carry', 'shoulder', 'bucket'): L *= .8
        act = bpy.data.actions.new(nm); ob.animation_data.action = act
        n = max(2, round(L * FPS / 2))
        for k in range(n + 1):
            t = L * k / n; fr = 1 + k * 2
            rot, loc = fn(t % L if k < n else 0, L)
            for b in pb:
                r = rot.get(b.name, (0, 0, 0)); b.rotation_euler = Euler(r, 'XYZ'); b.keyframe_insert('rotation_euler', frame=fr, group=b.name)
                l = loc.get(b.name)
                b.location = Vector(l) if l else Vector((0, 0, 0))
                if b.name == 'pelvis': b.keyframe_insert('location', frame=fr, group=b.name)
        act.use_fake_user = True; acts.append(act)
        tr = ob.animation_data.nla_tracks.new(); tr.name = nm; st = tr.strips.new(nm, 1, act); tr.mute = True
    ob.animation_data.action = None
    for b in pb: b.rotation_euler = (0, 0, 0); b.location = (0, 0, 0)
    return acts
