"""Offline FBX assembly check. Blender background mode from addon root."""
from pathlib import Path
import bpy, bmesh, math
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
models=Path(__file__).resolve().parent.parent/'Assets/turret/models'
def tree(v,f):
    return BVHTree.FromPolygons(v,f,all_triangles=True)
def import_geometry(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(models/(name+'.fbx')),use_manual_orientation=True,axis_forward='-Y',axis_up='Z')
    obj=bpy.data.objects[0]
    mesh=bmesh.new()
    mesh.from_mesh(obj.data)
    # Measured engine conversion: a 5.5-unit +X nose became +550 Y on default import.
    assert 'import_scale = 0.01 ' in (models/(name+'.vmdl')).read_text()
    mesh.transform(Matrix.Rotation(math.pi/2,4,'Z')@obj.matrix_world)
    mesh.verts.index_update()
    vertices=[v.co.copy() for v in mesh.verts]
    faces=[tuple(v.index for v in f.verts) for f in mesh.faces]
    if name=='cradle':
        assert max(v.x for v in vertices)>abs(min(v.x for v in vertices))
        assert max(v.y for v in vertices)>8.5
    assert all(len(f)==3 for f in faces)
    assert all(e.is_manifold for e in mesh.edges), "Open/nonmanifold FBX "+name
    islands=[]
    for vert in mesh.verts:
        if vert.tag: continue
        stack=[vert]
        fs=set()
        while stack:
            v=stack.pop()
            if v.tag: continue
            v.tag=True
            fs.update(v.link_faces)
            stack.extend(e.other_vert(v) for e in v.link_edges)
        tris=[tuple(v.index for v in f.verts) for f in fs]
        used=set(i for f in tris for i in f)
        center=sum((vertices[i] for i in used),Vector())/len(used)
        lo=Vector(min(vertices[i][d] for i in used) for d in range(3))
        hi=Vector(max(vertices[i][d] for i in used) for d in range(3))
        islands.append((tree(vertices,tris),center,lo,hi,vertices[min(used)]))
    hits=[]
    hidden=[]
    def inside(sample,solid):
        # For disjoint closed surfaces, one contained point proves full enclosure.
        pos,norm,idx,distance=solid.find_nearest(sample)
        return distance>0.00001 and (sample-pos).dot(norm)<-0.00001
    for i,(a,ca,la,ha,va) in enumerate(islands):
        for b,cb,lb,hb,vb in islands[i+1:]:
            if a.overlap(b):
                hits.append([tuple(round(t,2) for t in c) for c in (ca,cb)])
            elif ((all(la[d]<=lb[d] and ha[d]>=hb[d] for d in range(3)) and inside(vb,a)) or
                  (all(lb[d]<=la[d] and hb[d]>=ha[d] for d in range(3)) and inside(va,b))):
                hidden.append((ca,cb))
    print(name,'enclosed',len(hidden),'examples',hidden[:2])
    print(name,'islands',len(islands),'contact pairs',len(hits),'examples',hits[:5])
    mesh.free()
    return vertices,faces,len(hits)+len(hidden)
base,yaw,pitch=[import_geometry(n) for n in ('base','yaw','cradle')]
z0=max(v.z for v in base[0])
gap=5+min(v.z for v in yaw[0])-z0
fixed=tree(*yaw[:2])
clashes=[]
distance=1000
for a in range(-90,91):
    rot=Matrix.Rotation(math.radians(a),3,'Y')
    v=[rot@p+Vector((0,0,11)) for p in pitch[0]]
    distance=min(distance,5+min(p.z for p in v)-z0)
    if tree(v,pitch[1]).overlap(fixed): clashes.append(a)
print('181 pitch samples, collisions:',clashes,'minimum base to cradle clearance',distance,'base to yaw gap',gap)
print('All yaw angles covered by vertical separation of moving assembly and base')


assert not clashes and distance>0 and gap>0
assert not any(shape[2] for shape in (base,yaw,pitch))
# A 10-unit-long box at the mount, with a tiny test offset from its resting plane.
from itertools import product
for width,bed in ((4.8,2.0),(8,4.19)):
    verts=[Vector((x,y,z)) for x,y,z in product((-5,5),(-width/2,width/2),(bed+.001,bed+4))]
    faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    proxy=BVHTree.FromPolygons(verts,faces)
    assert not proxy.overlap(tree(*pitch[:2]))
    assert not BVHTree.FromPolygons([p+Vector((0,0,11)) for p in verts],faces).overlap(fixed)
    contact=max(p.z for p in pitch[0] if abs(p.y)<width/2 and abs(p.x)<5)
    print('Width',width,'support gap',bed-contact)
    assert -.0001<=bed-contact<.01
