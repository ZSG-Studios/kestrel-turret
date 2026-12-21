import sys;sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parent))
from prepare import *
import re
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
for name,h in [('base',0),('yaw',5),('cradle',16)]:
 ob=imported(dst/(name+'.fbx'));ob.location.z=h;ob.rotation_euler.z=math.pi/2
 for m in ob.data.materials:
  text=(dst/(m.name+'.vmat')).read_text()
  m.use_nodes=True;nodes=m.node_tree.nodes;links=m.node_tree.links;nodes.clear()
  shader=nodes.new('ShaderNodeBsdfPrincipled');output=nodes.new('ShaderNodeOutputMaterial')
  links.new(shader.outputs[0],output.inputs[0])
  shader.inputs['Metallic'].default_value=float(re.search('g_flMetalness "([^"]+)',text)[1])
  def texture(key):
   tex=nodes.new('ShaderNodeTexImage')
   tex.image=b.data.images.load(str(dst/re.search('Texture'+key+' "turret/models/([^"]+)',text)[1]),check_existing=True)
   if key!='Color':tex.image.colorspace_settings.name='Non-Color'
   return tex.outputs[0]
  mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.56
  links.new(texture('Color'),mix.inputs[1]);links.new(texture('AmbientOcclusion'),mix.inputs[2])
  links.new(mix.outputs[0],shader.inputs['Base Color']);links.new(texture('Roughness'),shader.inputs['Roughness'])
b.ops.mesh.primitive_plane_add(size=300)
floor=b.context.object;floor.location.z=-.012
mat=b.data.materials.new('Paving');mat.use_nodes=True
p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=.88
noise=mat.node_tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=68;noise.inputs['Detail'].default_value=7
ramp=mat.node_tree.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.084,.08,.072,1);ramp.color_ramp.elements[1].color=(.255,.251,.233,1)
mat.node_tree.links.new(noise.outputs[0],ramp.inputs[0]);mat.node_tree.links.new(ramp.outputs[0],p.inputs['Base Color'])
floor.data.materials.append(mat)
def aim(o,pos):o.location=pos;o.rotation_euler=(Vector((0,0,9))-o.location).to_track_quat('-Z','Y').to_euler()
b.ops.object.light_add(type='SUN');l=b.context.object;aim(l,(30,-18,52));l.data.energy=3.7;l.data.color=(1,.924,.824);l.data.angle=.086
b.ops.object.light_add(type='AREA');l=b.context.object;aim(l,(-30,14,29));l.data.energy=12700;l.data.size=21;l.data.color=(.78,.875,1)
sc.world=b.data.worlds.new('Sky');sc.world.color=(.434,.506,.63)
b.ops.object.camera_add();sc.camera=b.context.object;aim(sc.camera,(57,-45,40))
sc.camera.data.type='ORTHO';sc.camera.data.ortho_scale=33
sc.render.engine='CYCLES';sc.cycles.samples=10;sc.cycles.use_denoising=True
sc.render.resolution_x=1200;sc.render.resolution_y=1050;sc.render.resolution_percentage=100
sc.render.filepath=str(art/'mount.png')
b.ops.render.render(write_still=True)
sc.camera.data.type='PERSP';sc.camera.data.sensor_fit='HORIZONTAL';sc.camera.data.angle=math.radians(40)
sc.camera.location=(49,-35,38)
sc.camera.rotation_euler=(Vector((0,0,9))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
sc.render.resolution_x=1440;sc.render.resolution_y=1120
sc.render.filepath=str(art/'matched.png')
b.ops.render.render(write_still=True)
sc.camera.data.type='ORTHO'
sc.camera.data.ortho_scale=19
sc.camera.location=(34,-17,47)
sc.camera.rotation_euler=(Vector((0,0,17))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
sc.render.filepath=str(art/'detail.png')
b.ops.render.render(write_still=True)
sc.camera.data.ortho_scale=32
sc.cycles.samples=6
sc.render.resolution_x=800;sc.render.resolution_y=760
for tag,pos in [('front',(65,0,8)),('side',(0,-65,8)),('rear',(-65,0,8)),('underside',(18,-33,-75))]:
 if tag=='underside':
  floor.hide_render=True
  b.ops.object.light_add(type='AREA');l=b.context.object;aim(l,(8,-10,-28));l.data.energy=18500;l.data.size=18
 aim(sc.camera,pos)
 sc.render.filepath=str(art/(tag+'.png'))
 b.ops.render.render(write_still=True)
