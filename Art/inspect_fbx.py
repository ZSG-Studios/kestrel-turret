"""Run from project root with Blender. Audit the actual exported FBXs, not the work mesh."""
import bpy as b
import numpy as np
from pathlib import Path
import re,sys
assets=Path(__file__).resolve().parent.parent/'Assets'
if '--' in sys.argv:
    assets=Path(sys.argv[-1]).resolve()
directory=assets/'turret/models'
for part in ['base','yaw','cradle']:
    b.ops.wm.read_factory_settings(use_empty=True)
    b.ops.import_scene.fbx(filepath=str(directory/(part+'.fbx')),use_manual_orientation=True,axis_forward='-Y',axis_up='Z',use_custom_normals=True)
    ob=b.data.objects[0]
    me=ob.data
    vd=(directory/(part+'.vmdl')).read_text()
    for mat in me.materials:
        assert mat.name+'.vmat' in vd,mat.name
        material=(directory/(mat.name+'.vmat')).read_text()
        channels=re.findall(r'(Texture\w+)\s+"(turret/[^"]+)"',material)
        for key,path in channels: assert (assets/path).is_file(),path
        print(mat.name,','.join(c[0] for c in channels))
    assert me.uv_layers.active
    uv=np.array([i.uv[:] for i in me.uv_layers.active.data]).reshape((-1,3,2))
    u,v=(uv[:,1]-uv[:,0]),(uv[:,2]-uv[:,0])
    area=np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])/2
    surf=np.array([p.area for p in me.polygons])
    bad=surf[area<1e-12].sum()/surf.sum()
    print(part,'UV range',uv.min(),uv.max(),'coverage sum',area.sum(),'unmapped area fraction',bad)
    normals=np.array([n.vector[:] for n in me.corner_normals]).reshape((-1,3,3))
    fn=np.array([p.normal[:] for p in me.polygons])
    flat=(fn[:,2]>.999999)&(surf>.005)
    if flat.any():
        off=normals[flat,:,2].min(axis=1)<.999
        print('top planes drifting by >2.56 deg',round(surf[flat][off].sum()/surf[flat].sum(),6))
    print('custom normals',me.has_custom_normals)
