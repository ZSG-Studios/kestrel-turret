"""Rebuild with Blender 5.3 -b --factory-startup -P Art/geometry.py"""
import bpy as b, os,math
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi
b.ops.wm.read_factory_settings(use_empty=True)
art=Path(__file__).resolve().parent
dst=art/'intermediate'
dst.mkdir(parents=True,exist_ok=True)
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
   grain=rng.uniform(-.097,.097)+.014*sin((i+j)*pi/16)*cos(j*pi/8)
   data.extend([round(255*(rough+grain))]*3)
 path=dst/(name+'_rough.tga');path.write_bytes(data)
 tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=b.data.images.load(str(path));tex.image.colorspace_settings.name='Non-Color'
 m.node_tree.links.new(tex.outputs[0],p.inputs['Roughness'])
 template=(eng/'default.vmat').read_text().split('Layer0',1)[1].replace('materials/default/default_rough.tga','turret/models/'+path.name)
 (dst/(name+'.vmat')).write_text('Layer0'+template.replace('1.000000 1.000000 1.000000',' '.join(map(str,c))).replace('g_flMetalness "0.000"','g_flMetalness "'+str(metal)+'"'))
 return m
iron=paint('ct_iron',(.19,.353,.446),.43,.496)
coal=paint('ct_rubber',(.056,.077,.099),.24,.60)
snow=paint('ct_ivory',(.95,.865,.691),.26,.49)
gold=paint('ct_saffron',(1,.234,.021),.23,.49)
steel=paint('ct_steel',(.55,.61,.65),.76,.36)
#blue=paint('ct_aqua',(.023,.506,.58),.18,.42)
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
 if name=='yaw':
  disc(iron,11,1.56,20,0,0,True,64)
  cut(root,parts[-1])
 import bmesh
 bm=bmesh.new();bm.from_mesh(root.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00012)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 print('nonmanifold',name,sum(not edge.is_manifold for edge in bm.edges),flush=True)
 # A fine machined edge on the most exposed tool edges.
 if name=='cradle':
  steel_slot=list(root.data.materials).index(steel)
  for face in bm.faces:
   if root.data.materials[face.material_index]==iron and .9<face.normal.z<.96 and face.calc_area()>.36:
    face.material_index=steel_slot
 bm.to_mesh(root.data);bm.free()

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
def make(m,points,faces,r):
 import bmesh
 mesh=b.data.meshes.new('Casting');mesh.from_pydata(points,[],faces);mesh.update()
 bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
 ob=b.data.objects.new('Casting',mesh);b.context.collection.objects.link(ob)
 b.ops.object.select_all(action='DESELECT');b.context.view_layer.objects.active=ob;ob.select_set(True)
 finish(m,r,(0,0,0))
def prism(m,points,a,b_,r=.09,axis=1):
 n=len(points)
 make(m,[(x,y,z) if axis==1 else (y,x,z) for y in (a,b_) for x,z in points],[tuple(range(n)),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],r)
def lathe(m,profile,r=.045):
 n=64;k=len(profile)
 make(m,[(rad*cos(i*2*pi/n),rad*sin(i*2*pi/n),z) for rad,z in profile for i in range(n)],[tuple(range(n)),tuple(range(n*(k-1),n*k))]+[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for i in range(n) for j in range(k-1)],r)
def cut(root,cutter):
 b.ops.object.select_all(action='DESELECT');root.select_set(True);b.context.view_layer.objects.active=root
 op=root.modifiers.new('Bore','BOOLEAN');op.operation='DIFFERENCE';op.solver='EXACT';op.object=cutter
 b.ops.object.modifier_apply(modifier=op.name)
 b.data.objects.remove(cutter,do_unlink=True);parts.remove(cutter)
def lettering(text,pos,sz):
 b.ops.object.text_add(location=pos,rotation=(pi/2,0,pi/2))
 ob=b.context.object;ob.data.body=text;ob.data.align_x='CENTER';ob.data.align_y='CENTER';ob.data.size=sz;ob.data.space_character=1.12;ob.data.extrude=.025;ob.data.resolution_u=4
 b.ops.object.convert(target='MESH');ob.data.materials.append(snow);parts.append(ob)
lathe(iron,[(9.73,.10),(9.73,.79),(8.93,1.27),(7.84,2.49),(7.34,2.64)],.105)
disc(coal,.104,9.51,.208,n=64)
for i in range(4):
 a=(i+.5)*pi/2
 x=10.49*cos(a);y=10.49*sin(a)
 box(iron,(x*.865,y*.865,.64),(6.19,4.58,1.23),.51,a)
 lug=parts[-1]
 disc(iron,1.84,1.243,2.26,x,y,n=32);cut(lug,parts[-1])
 disc(iron,1.85,1.255,2.30,x,y,n=32);cut(parts[0],parts[-1])
 disc(coal,.75,1.12,.13,x,y,n=24)
 disc(steel,.919,.83,.265,x,y,n=6)
 disc(coal,1.044,.345,.067,x,y,n=6)
 # Cast radial strengthening ribs between the deck and each lug.
 box(iron,(x*.767,y*.767,1.77),(1.79,1.15,1.09),.18,a,.57)
disc(steel,2.65,7.41,.29,n=64)
lathe(coal,[(7.19,2.71),(7.19,3.09),(7.81,3.57),(7.81,4.63)],.06)
disc(coal,4.72,7.67,.52,n=64)
for i in range(32):
 a=i*pi/16
 box(gold if i%8==0 else snow,(7.809*cos(a),7.809*sin(a),4.04),(.058,.174 if i%4==0 else .084,.67 if i%4==0 else .33),.012,a)
export('base',0)
lathe(iron,[(7.83,0),(8.02,.32),(8.37,.84),(7.02,1.49)],.09)
# Front identification housing, mirrored angled struts and bolted exterior skins.
prism(iron,[(-5.9,.62),(5.44,.61),(4.92,2.54),(3.66,3.16),(-3.42,3.16),(-5.01,2.69)],-5.22,5.22,.32)
prism(iron,[(-3.37,.64),(3.37,.64),(3.37,2.79),(2.91,3.22),(-2.91,3.22),(-3.37,2.79)],4.50,5.71,.15,0)
box(coal,(5.73,0,2.367),(.156,5.95,1.274),.071)
lettering('KESTREL',(5.816,0,2.37),.983)
for s in (-1,1):
 for z in [2.37]:
  box(steel,(5.836,s*2.685,z),(.097,.19,.19),.043)
 prism(iron,[(-3.73,.55),(3.64,.55),(4.40,1.55),(-5.15,1.69)],s*3.21,s*7.18,.24)
 prism(iron,[(-3.73,.46),(3.55,.46),(4.77,2.51),(1.90,7.88),(2.55,10.7),(2.19,12.26),(.80,13.28),(-1.21,13.12),(-2.74,11.47),(-4.42,4.51),(-5.78,2.37)],s*4.84,s*7.11,.32)
 prism(snow,[(-4.54,1.35),(4.09,1.35),(4.08,2.48),(1.38,7.93),(1.82,10.72),(.02,12.11),(-2.29,10.83),(-3.83,4.19),(-5.03,2.29)],s*6.94,s*7.56,.21)
 prism(iron,[(-3.22,2.12),(2.23,2.12),(-.05,7.83),(-1.92,8.57)],s*7.39,s*7.64,.11)
 prism(coal,[(-2.85,2.42),(1.69,2.42),(-.23,7.46),(-1.67,7.89)],s*7.56,s*7.674,.047)
 for k in range(4 if s>0 else 2):
  box(steel,(-.61-.073*k,s*7.691,3.06+.59*k),(3.13-.40*k,.14,.247),.058)
 for x,z in [(-4.19,2.02),(3.30,2.02),(-2.68,6.43),(.56,7.19)]:
  disc(steel,z,.253,.18,x,s*7.58,True,6);disc(coal,z,.098,.069,x,s*7.675,True,6)
 disc(iron,11,2.576,3.09,0,s*6.435,True)
 disc(steel,11,2.169,.226,0,s*8.03,True)
 for j in range(3):
  a=j*pi*2/3+.53
  disc(coal,11+2.323*sin(a),.081,.134,2.323*cos(a),s*7.994,True,8)
# Keyed service connector, one side only. Recessed insulator and three contacts.
disc(steel,5.28,.865,.39,-.951,-7.794,True,8)
socket=parts[-1]
disc(coal,5.28,.610,.48,-.951,-8.002,True,32);cut(socket,parts[-1])
disc(coal,5.28,.55,.117,-.951,-7.79,True,24)
for k in range(3):
 a=k*2*pi/3+pi/2
 disc(gold,5.28+.286*sin(a),.089,.221,-.951+.286*cos(a),-7.93,True,12)
for k in range(3):
 prism(gold,[(-1.77+.437*k,6.39),(-1.517+.437*k,6.39),(-1.298+.437*k,6.86),(-1.551+.437*k,6.86)],-7.663,-7.699,.011)
# Offset gearbox with a fluted cap on the drive side.
prism(iron,[(-4.28,2.32),(-2.12,2.32),(-1.63,3.04),(-1.63,6.13),(-2.81,6.64),(-4.28,4.75)],7.33,8.36,.22)
disc(coal,4.18,1.04,.28,-2.93,8.39,True,24)
disc(steel,4.18,.806,.38,-2.93,8.59,True,12)
disc(iron,4.18,.524,.18,-2.93,8.80,True,6)
export('yaw',5)
# Tapered quick-release saddle with spring loaded cam.
prism(iron,[(-4.97,-.51),(-3.89,-1.33),(3.64,-1.33),(5.03,-.31),(5.03,.97),(4.54,1.38),(-4.61,1.38),(-4.97,.87)],-4.29,4.29,.215)
box(coal,(0,0,1.47),(9.08,4.68,.34),.1)
for s in (-1,1):
 disc(steel,0,1.48,4.11,0,s*6.186,True)
 disc(coal,0,1.144,.18,0,s*8.28,True,32)
 disc(steel,0,.788,.23,0,s*8.433,True,6)
 if s<0:
  box(gold,(.95,-8.368,0),(.328,.078,.187),.027)
 disc(iron,0,.407,.11,0,s*8.569,True,6)
 box(steel,(0,s*1.42,1.79),(8.88,1.22,.42),.12)
 prism(iron,[(-3.94,1.24),(3.89,1.24),(2.89,3.85),(-2.96,3.85)],s*2.9,s*4.132,.13)
 box(coal,(0,s*2.72,3.1025),(5.96,.44,2.165),.13)
 box(steel,(0,s*3.57,3.79),(5.62,1.12,.38),.12)
 for x in (-2.14,2.14):
  disc(coal,4.019,.317,.14,x,s*3.57,n=16)
  disc(steel,4.1175,.19,.135,x,s*3.57,n=6)
 box(coal,(0,s*3.57,4.0625),(2.91,.91,.245),.075)
box(coal,(4.996,0,.304),(.26,6.74,1.08),.11)
prism(steel,[(-3.19,-.43),(-1.89,-.43),(-1.51,.71),(-1.99,1.22),(-3.19,1.22)],4.79,5.40,.1,0)
prism(gold,[(-2.58,-.046),(-2.25,.854),(-.97,.92),(.91,.426),(3.41,.426),(3.41,-.29),(.58,-.29),(-1.05,.12)],5.32,5.81,.104,0)
box(coal,(5.255,2.82,.04),(.396,.88,.808),.092)
box(steel,(5.84,-2.132,.425),(.21,.562,.56),.104)
for i in range(3):box(iron,(5.813,1.94+.468*i,.06),(.065,.182,.471),.026)
export('cradle',16)
