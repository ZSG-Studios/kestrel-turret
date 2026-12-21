import bpy as b
from pathlib import Path
p=Path.cwd()/'Assets/turret/models'
from mathutils.bvhtree import BVHTree
from mathutils import Matrix,Vector
import math
geo={}
for name,d,z in [('base',(20.025,20.025,4.98),0),('yaw',(16.663,17.222,13.576),0),('cradle',(10.915,17.248,5.665),-1.48)]:
 b.ops.wm.read_factory_settings(use_empty=True)
 b.ops.import_scene.fbx(filepath=str(p/(name+'.fbx')),use_manual_orientation=True,axis_forward='-Y',axis_up='Z')
 o=b.data.objects[0]
 o.data.transform(Matrix.Rotation(math.pi/2,4,'Z'))
 o.data.update()
 b.context.view_layer.update()
 assert 'import_scale = 0.01' in (p/(name+'.vmdl')).read_text()
 print(name,o.dimensions[:],o.location[:],min((o.matrix_world@v.co).z for v in o.data.vertices))
 assert all(abs(x-y)<.01 for x,y in zip(o.dimensions,d))
 assert abs(min((o.matrix_world@v.co).z for v in o.data.vertices)-z)<.01
 for m in o.data.materials:assert (p/(m.name+'.vmat')).exists() and m.name in (p/(name+'.vmdl')).read_text()
 geo[name]=([o.matrix_world@v.co for v in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons])
v,f=geo['cradle']
assert min(abs(p.y) for p in v if p.z>2.001)>=2.499
assert sum(abs(p.z-2)<.001 and abs(p.y)<2.49 for p in v)>6
assert sum(abs(abs(p.y)-2.5)<.001 and p.z>2.001 for p in v)>6
assert abs(max(pt.z for pt in v)-4.185)<.001
base,bf=geo['base']
yaw,yf=geo['yaw']
assert 5+min(pt.z for pt in yaw)-max(pt.z for pt in base)>.019
fixed=BVHTree.FromPolygons(yaw,yf)
bottom=BVHTree.FromPolygons([pt-Vector((0,0,5)) for pt in base],bf)
for a in range(-180,181):
 rot=Matrix.Rotation(math.radians(a),3,'Y')
 tilt=BVHTree.FromPolygons([rot@p+Vector((0,0,11)) for p in v],f)
 assert not tilt.overlap(fixed) and not tilt.overlap(bottom),a
print('361 pitch samples clear. Pads and rails verified.')
