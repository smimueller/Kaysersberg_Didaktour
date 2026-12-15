import sys, time, json, os; sys.path.insert(0, '/home/claude/blender'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mhchar import make_character, export_rigged
specs = json.load(open(sys.argv[1])); out = sys.argv[2]; only = sys.argv[3:] or list(specs)
os.makedirs(out, exist_ok=True)
for tag in only:
    t = time.time(); L = specs[tag]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = make_character(L)
    n = export_rigged(objs, make_character.R, tag, f'{out}/{tag}.glb', L.get('ratio', .45), kid=L.get('age', .5) < .3, clips=L.get('clips'))
    print(tag, 'tris', n, 'kb', os.path.getsize(f'{out}/{tag}.glb') // 1024, 'sec', round(time.time() - t, 1), flush=True)
