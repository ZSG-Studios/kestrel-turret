import bpy as b
from pathlib import Path
from mathutils.bvhtree import BVHTree
def contacts(v,f):
 parent=list(range(len(v)))
 def root(i):
  while parent[i]!=i:i=parent[i]
  return i
 for tri in f:
  for j in tri:parent[root(j)]=root(tri[0])
 tree=BVHTree.FromPolygons(v,f)
 pairs={(min(a,b),max(a,b)) for a,b in tree.overlap(tree) if not set(f[a]).intersection(f[b])}
 print(len({root(i) for i in parent}),'islands',len(pairs),'triangle pairs',len({tuple(sorted([root(f[a][0]),root(f[b_][0])])) for a,b_ in pairs}),'component pairs')
 return pairs
if __name__=='__main__':
 for name in ['base','yaw','cradle']:
  b.ops.wm.read_factory_settings(use_empty=True)
  b.ops.import_scene.fbx(filepath=str(Path.cwd()/'Assets/turret/models'/(name+'.fbx')),use_manual_orientation=True,axis_forward='-Y',axis_up='Z')
  o=b.data.objects[0];print(name)
  contacts([v.co for v in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons])
