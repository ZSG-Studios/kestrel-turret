import bpy as b, bmesh, math, re
from mathutils import Matrix
from pathlib import Path
models=Path(__file__).resolve().parents[2]/'Assets/turret/models'
for name,bounds in [('ct_actuator',[-.5,0,0,.5,1,1])]:
 b.ops.wm.read_factory_settings(use_empty=True)
 b.ops.import_scene.fbx(filepath=str(models/(name+'.fbx')),use_manual_orientation=True,axis_forward='-Y',axis_up='Z')
 ob=b.data.objects[0];me=ob.data
 bm=bmesh.new();bm.from_mesh(me);assert all(e.is_manifold for e in bm.edges)
 assert me.uv_layers.active
 text=(models/(name+'.vmdl')).read_text()
 for m in me.materials:
  assert m.name+'.vmat' in text
  for path in re.findall('turret/models/(.*?png)',(models/(m.name+'.vmat')).read_text()):assert (models/path).exists()
 pts=[Matrix.Rotation(math.pi/2,4,'Z')@v.co for v in bm.verts]
 got=[fn(p[j] for p in pts) for fn in (min,max) for j in range(3)]
 assert all(abs(a-c)<1e-5 for a,c in zip(got,bounds)),got
 print(name,got)
 if name=='ct_actuator':
  assert max((Matrix.Rotation(math.pi,4,'Z')@p).y for p in pts)<1e-5
  assert sum(abs(p.y)<1e-5 for p in pts)>=4

