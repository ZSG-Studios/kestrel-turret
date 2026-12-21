from pathlib import Path
import bpy as b,bmesh,numpy as np,math,time,sys,os
from mathutils import Matrix,Vector
art=Path(__file__).resolve().parent
dst=art.parent/'Assets/turret/models'
src=art/'intermediate'
def imported(path):
 b.ops.object.select_all(action='DESELECT')
 b.ops.import_scene.fbx(filepath=str(path),use_manual_orientation=True,axis_forward='-Y',axis_up='Z')
 ob=b.context.selected_objects[0];b.context.view_layer.objects.active=ob;return ob
def prepare(part):
 b.ops.wm.read_factory_settings(use_empty=True)
 ob=imported(src/(part+'.fbx'));mesh=ob.data
 labels=[m.name.split('.')[0][3:] for m in mesh.materials]
 print(part,labels,flush=True)
 if mesh.has_custom_normals:b.ops.mesh.customdata_custom_splitnormals_clear()
 bm=bmesh.new();bm.from_mesh(mesh)
 for f in bm.faces:f.smooth=True
 for e in bm.edges:e.smooth=e.calc_face_angle()<.33
 bm.to_mesh(mesh);bm.free();mesh.update()
 while mesh.uv_layers:mesh.uv_layers.remove(mesh.uv_layers[0])
 mesh.uv_layers.new(name='Atlas')
 b.ops.object.mode_set(mode='EDIT');b.ops.mesh.select_all(action='SELECT')
 b.ops.uv.smart_project(angle_limit=math.radians(32 if part=="base" else 36 if part!="cradle" else 54),island_margin=.002,area_weight=.35,margin_method='SCALED',scale_to_bounds=True)
 b.ops.object.mode_set(mode='OBJECT')
 for uv in mesh.uv_layers.active.data:uv.uv=uv.uv*.992+Vector((.004,.004))
 print('projected',part,flush=True)
 # Use angle weighted fans at shallow bends; split all creases above 19 degrees.
 bm=bmesh.new();bm.from_mesh(mesh);bm.faces.ensure_lookup_table()
 tris=np.array([[v.index for v in f.verts] for f in bm.faces],np.int32)
 points=np.array([tuple(v.co) for v in bm.verts],np.float32)
 norm=np.array([tuple(f.normal) for f in bm.faces],np.float32)
 ids=np.array([['iron','rubber','steel','ivory','saffron'].index(labels[f.material_index]) for f in bm.faces])
 edges=np.array([[l.edge.calc_face_angle_signed() for l in f.loops] for f in bm.faces],np.float32)
 uv=bm.loops.layers.uv.active
 tc=np.array([[tuple(l[uv].uv) for l in f.loops] for f in bm.faces],np.float32)
 bm.free()
 spl=[tuple(x.vector) for x in mesh.corner_normals]
 for f in mesh.polygons:
  if max(abs(x) for x in f.normal)>.999999:
   for i in f.loop_indices:spl[i]=tuple(f.normal)
 mesh.normals_split_custom_set(spl)
 np.savez(art/(part+'.npz'),p=points,t=tris,n=norm,idx=ids,edge=edges,uv=tc)
 # Keep V5 materials separate for metalness control.
 text=(src/(part+'.vmdl')).read_text()
 for m,label in zip(mesh.materials,labels):
  if m.use_nodes: m.node_tree.nodes.clear()
  m.name='ct_'+part+'_'+label
  text=text.replace('ct_'+label+'.vmat',m.name+'.vmat')
 (dst/(part+'.vmdl')).write_text(text)
 b.ops.export_scene.fbx(filepath=str(dst/(part+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',apply_unit_scale=False,bake_anim=False,use_triangles=True)
if __name__=='__main__':
 for name in ['base','yaw','cradle']:prepare(name)
