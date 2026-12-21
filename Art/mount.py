"""Rebuild with Blender 5.3 -b --factory-startup -P Art/mount.py"""
import bpy as b, os,math
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi
b.ops.wm.read_factory_settings(use_empty=True)
art=Path(__file__).resolve().parent
dst=art.parent/'Assets/turret/models'
sc=b.context.scene
eng=Path(os.environ['FACEPUNCH_ENGINE'])/'templates'
header=(eng/'default.vmdl').read_text().splitlines()[0]
mats={}
def paint(name,c,metal,rough):
 import struct,random
 m=b.data.materials.new(name); mats[name]=m;m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal
 m.diffuse_color=(*c,1)
 # Fine powder coat variation in a repeatable linear data map shared with the engine.
 rng=random.Random(name);dim=128
 data=bytearray(struct.pack('<BBBHHBHHHHBB',0,0,2,0,0,0,0,0,dim,dim,24,0))
 for j in range(dim):
  for i in range(dim):
   grain=rng.uniform(-.045,.045)+.014*sin((i+j)*pi/16)*cos(j*pi/8)
   data.extend([round(255*(rough+grain))]*3)
 path=dst/(name+'_rough.tga');path.write_bytes(data)
 tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=b.data.images.load(str(path));tex.image.colorspace_settings.name='Non-Color'
 m.node_tree.links.new(tex.outputs[0],p.inputs['Roughness'])
 template=(eng/'default.vmat').read_text().split('Layer0',1)[1].replace('materials/default/default_rough.tga','turret/models/'+path.name)
 (dst/(name+'.vmat')).write_text('Layer0'+template.replace('1.000000 1.000000 1.000000',' '.join(map(str,c))).replace('g_flMetalness "0.000"','g_flMetalness "'+str(metal)+'"'))
 return m
iron=paint('ct_iron',(.039,.095,.175),.36,.55)
coal=paint('ct_rubber',(.009,.013,.02),.08,.72)
snow=paint('ct_ivory',(.76,.67,.502),.21,.56)
gold=paint('ct_saffron',(.89,.18,.024),.23,.49)
steel=paint('ct_steel',(.141,.17,.201),.79,.41)
blue=paint('ct_aqua',(.023,.506,.58),.18,.42)
parts=[]
def finish(m,r,rot):
 o=b.context.object;b.ops.object.transform_apply(location=False,rotation=False,scale=True)
 o.data.materials.append(m)
 bevel=o.modifiers.new('Edges','BEVEL');bevel.width=r;bevel.segments=2;bevel.harden_normals=True
 o.modifiers.new('Normals','WEIGHTED_NORMAL')
 b.ops.object.convert(target='MESH')
 o.rotation_euler=rot;parts.append(o)
def box(m,pos,size,r=.08,z=0,y=0):
 b.ops.mesh.primitive_cube_add(location=pos);b.context.object.dimensions=size;finish(m,r,(0,y,z))
def disc(m,z,r,h,x=0,y=0,side=False,n=48):
 b.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=h,location=(x,y,z))
 finish(m,min(.105,h*.2,r*.18),(pi/2 if side else 0,0,0))
def export(name,height):
 b.ops.object.select_all(action='DESELECT')
 root=parts[0]
 operands=b.data.collections.new('Cast')
 sc.collection.children.link(operands)
 for ob in parts[1:]:operands.objects.link(ob)
 root.select_set(True);b.context.view_layer.objects.active=root
 union=root.modifiers.new('Continuous body','BOOLEAN')
 union.operation='UNION';union.solver='EXACT';union.operand_type='COLLECTION';union.collection=operands;union.material_mode='TRANSFER';union.use_self=True
 b.ops.object.modifier_apply(modifier=union.name)
 for ob in parts[1:]:b.data.objects.remove(ob,do_unlink=True)
 b.data.collections.remove(operands)
 parts[:]=[root]
 b.context.view_layer.objects.active=parts[0]
 b.ops.object.transform_apply(location=True,rotation=True,scale=True)
 obj=b.context.object;obj.name=name;parts.clear()
 assert not obj.data.validate()
 obj.rotation_euler.z=-pi/2;b.ops.object.transform_apply(location=False,rotation=True,scale=False)
 b.ops.export_scene.fbx(filepath=str(dst/(name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',apply_unit_scale=False,bake_anim=False,use_triangles=True)
 remaps='\n'.join('    { from = "%s.vmat" to = "turret/models/%s.vmat" },'%(m.name,m.name) for m in obj.data.materials)
 (dst/(name+'.vmdl')).write_text(header+"""
{
 rootNode = {
  _class = "RootNode"
  children = [
   { _class = "MaterialGroupList" children = [
    { _class = "DefaultMaterialGroup" remaps = [
%s
    ] use_global_default = false global_default_material = "" },
   ] },
   { _class = "RenderMeshList" children = [
    { _class = "RenderMeshFile" name = "%s" filename = "turret/models/%s.fbx" import_scale = 0.01 },
   ] },
  ]
 }
}
"""%(remaps,name,name))
 print('MOUNT',name,obj.dimensions[:],len(obj.data.loop_triangles))
 obj.rotation_euler.z=pi/2;obj.location.z=height
def ring(m,r,h,y,z=11):
 # Split bearings around pitch spindle. Bore radius 1.54 for 1.48 shaft.
 n=48
 points=[(rad*cos(i*2*pi/n),max(-2.60 if r>3.3 else -r,rad*sin(i*2*pi/n)),depth) for rad,depth in [(1.54,-h/2),(r,-h/2),(r,h/2),(1.54,h/2)] for i in range(n)]
 faces=[(j*n+i,j*n+(i+1)%n,((j+1)%4)*n+(i+1)%n,((j+1)%4)*n+i) for j in range(4) for i in range(n)]
 me=b.data.meshes.new('Sleeve');me.from_pydata(points,[],faces);me.update()
 ob=b.data.objects.new('Bearing',me);b.context.collection.objects.link(ob)
 b.ops.object.select_all(action='DESELECT');b.context.view_layer.objects.active=ob;ob.select_set(True)
 ob.location=(0,y,z)
 finish(m,min(.105,h*.21),(pi/2,0,0))
disc(coal,.34,11.5,.48)
disc(iron,1.25,12,1.4)
disc(steel,2.09,9.35,.39)
disc(coal,2.68,9.16,1.08)
disc(iron,3.94,9.42,1.58)
disc(coal,4.81,9.21,.34)
for i in range(16):
 a=i*pi/8
 box(gold if i%4==0 else steel,(9.42*cos(a),9.42*sin(a),3.94),(.064,.3 if i%4==0 else .16,.83 if i%4==0 else .42),.018,a)
 if i%2:
  for m,z,r,h,n in [(coal,1.986,.69,.16,24),(steel,2.124,.5,.17,12),(iron,2.214,.238,.074,6)]:disc(m,z,r,h,10.675*cos(a),10.675*sin(a),False,n)
# Isolated foot pads and underside access plate.
disc(iron,.065,7.1,.13)
for i in range(8):
 a=i*pi/4
 disc(coal,.065,1.16,.13,9.54*cos(a),9.54*sin(a),n=24)
export('base',0)
disc(iron,.88,9.44,1.76)

box(iron,(0,0,2.31),(7.92,16.66,1.94),.35)
for s in (-1,1):
 box(iron,(0,s*5.99,5.90),(5.48,2.45,6.66),.29)
 box(snow,(0,s*7.56,5.90),(5.20,.88,6.46),.29)
 for i in (-1,0,1):box(coal,(i*1.12,s*8.017,5.64),(.39,.09,1.46),.04,y=.35)
 for m,r,y,h in [(iron,3.36,6.50,3.04),(coal,3.05,8.115,.32),(snow,2.87,8.412,.38),(iron,2.16,8.74,.32)]:
  ring(m,r,h,s*y)
 for j in range(4):
  a=(j+.5)*pi/2
  for m,r,y in [(coal,.228,8.618),(steel,.142,8.684)]:disc(m,11+2.52*sin(a),r,.08,2.52*cos(a),s*y,True,12)
box(coal,(3.98,0,2.38),(.18,4.76,.94),.084)
box(blue,(4.079,0,2.38),(.07,3.48,.25),.032)
export('yaw',5)
box(iron,(0,0,.03),(10,8.56,2.7),.32)
box(coal,(0,0,1.47),(9.42,4.68,.34),.1)
for s in (-1,1):
 disc(steel,0,1.48,4.98,0,s*6.54,True)
 disc(coal,0,1.22,.29,0,s*9.14,True)
 box(gold,(.28,s*9.304,0),(1.48,.09,.36),.04)
 box(steel,(0,s*1.42,1.79),(9.14,1.22,.42),.12)
 box(iron,(0,s*3.57,2.32),(6.62,1.32,2.24),.25)
 box(coal,(0,s*2.72,3.1025),(6.14,.44,2.165),.13)
 box(snow,(0,s*3.57,3.67),(6.42,1.22,.62),.13)
 for x in (-2.34,2.34):
  disc(iron,4.019,.324,.14,x,s*3.57,n=24)
  disc(steel,4.1175,.19,.135,x,s*3.57,n=6)
 box(coal,(0,s*3.57,4.0625),(2.12,.94,.245),.075)
 for x in (-1.29,1.29):
  box(gold,(x,s*3.57,4.003),(.25,.90,.102),.022)
 box(steel,(5.04,s*2.82,.03),(.16,1.66,.87),.07)
 # Two ivory arrows on steel tabs indicate inward clamp travel.
 for yy in (2.49,3.10):
  me=b.data.meshes.new('Index')
  verts=[(x,s*(yy+dy),.03+dz) for x in (5.109,5.146) for dy,dz in [(-.21,0),(.18,-.235),(.18,.235)]]
  faces=[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]
  me.from_pydata(verts,[],faces if s>0 else [f[::-1] for f in faces]);me.update()
  ob=b.data.objects.new('Index',me);b.context.collection.objects.link(ob)
  b.ops.object.select_all(action='DESELECT');b.context.view_layer.objects.active=ob;ob.select_set(True)
  finish(snow,.009,(0,0,0))
box(coal,(5.03,0,.03),(.14,3.17,1.28),.065)
box(gold,(5.284,0,.03),(.432,2.04,.78),.12)
export('cradle',16)
b.ops.mesh.primitive_plane_add(size=200)
floor=b.context.object;floor.location.z=-.018;floor.data.materials.append(coal)
def aim(o,pos):
 o.location=pos;o.rotation_euler=(Vector((0,0,8))-o.location).to_track_quat('-Z','Y').to_euler()
b.ops.object.camera_add();sc.camera=b.context.object;aim(sc.camera,(60,-36,41))
sc.camera.data.type='ORTHO';sc.camera.data.ortho_scale=36
for pos,w,c in [((20,-25,42),24900,(1,.94,.84)),((-20,12,31),26700,(.69,.84,1)),((12,24,22),11300,(1,1,1))]:
 b.ops.object.light_add(type='AREA');l=b.context.object;aim(l,pos);l.data.energy=w;l.data.size=28;l.data.color=c
sc.world=b.data.worlds.new('Ambient');sc.world.color=(.315,.36,.425)
sc.render.engine='CYCLES';sc.cycles.samples=12;sc.cycles.use_denoising=True
sc.render.resolution_x=1200;sc.render.resolution_y=1050;sc.render.resolution_percentage=100
sc.render.filepath=str(art/'mount.png')
b.ops.render.render(write_still=True)


sc.camera.data.ortho_scale=18
sc.camera.location=(34,-17,47)
sc.camera.rotation_euler=(Vector((0,0,17))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
sc.render.filepath=str(art/'detail.png')
b.ops.render.render(write_still=True)
sc.camera.data.ortho_scale=32
sc.cycles.samples=8
sc.render.resolution_x=800;sc.render.resolution_y=760
for tag,pos in [('front',(65,0,8)),('side',(0,-65,8)),('rear',(-65,0,8)),('underside',(18,-33,-75))]:
 if tag=='underside':
  floor.hide_render=True
  b.ops.object.light_add(type='AREA');l=b.context.object;aim(l,(8,-10,-28));l.data.energy=18500;l.data.size=18
 aim(sc.camera,pos)
 sc.render.filepath=str(art/(tag+'.png'))
 b.ops.render.render(write_still=True)
