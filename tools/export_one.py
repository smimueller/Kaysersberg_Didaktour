import sys, time, json, os; sys.path.insert(0, '/home/claude/blender')
import bpy
from mhchar import make_character, finish, export
specs = json.load(open(sys.argv[1])); only = sys.argv[2:] or list(specs)
os.makedirs('/home/claude/kaysersberg/assets/npc', exist_ok=True)
for tag in only:
    t = time.time(); L = specs[tag]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    o = finish(make_character(L), tag, bake=True, samples=12)
    n = export(o, f'/home/claude/kaysersberg/assets/npc/{tag}.glb', L.get('ratio', .45))
    print(tag, 'tris', n, 'kb', os.path.getsize(f'/home/claude/kaysersberg/assets/npc/{tag}.glb') // 1024, 'sec', round(time.time() - t, 1), flush=True)
