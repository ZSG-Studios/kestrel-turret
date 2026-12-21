import numpy as np,struct,zlib,sys,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
art=Path(__file__).resolve().parent
dst=art.parent/'Assets/turret/models'
src=art/'intermediate'
labels=['iron','rubber','steel','ivory','saffron']
colors=np.array([[102,119,127],[55,58,56],[163,162,151],[199,188,162],[174,86,38]],np.float32)
rough=np.array([.565,.723,.405,.608,.54],np.float32)
def png(file,x):
 def chunk(name,data):return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data))
 raw=b''.join(b'\0'+line.tobytes() for line in x[::-1])
 file.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',len(x),len(x),8,2 if x.ndim==3 else 0,0,0,0))+chunk(b'IDAT',zlib.compress(raw,3))+chunk(b'IEND',b''))
def raster(name):
 d=np.load(art/(name+'.npz'));p=d['p'][d['t']];u=d['uv']*res-.5
 hit=np.full((res,res),-1,np.int32);W=np.zeros((res,res,3),np.float32)
 lo=np.maximum(0,np.ceil(u.min(1))).astype(int);hi=np.minimum(res,np.floor(u.max(1))+1).astype(int)
 a=u[:,1]-u[:,0];h=u[:,2]-u[:,0];det=a[:,0]*h[:,1]-h[:,0]*a[:,1]
 count=0
 for i,((l,b),(r,t)) in enumerate(zip(lo,hi)):
  if l>=r or b>=t:continue
  x=np.arange(l,r)-u[i,0,0];y=np.arange(b,t)[:,None]-u[i,0,1]
  v=(x*h[i,1]-y*h[i,0])/det[i];w=(y*a[i,0]-x*a[i,1])/det[i];m=(v>=0)&(w>=0)&(v+w<=1)
  count+=np.count_nonzero(hit[b:t,l:r][m]>=0)
  hit[b:t,l:r][m]=i
  W[b:t,l:r][m]=np.stack([1-v[m]-w[m],v[m],w[m]],1)
 print(name,'overlap',count,'covered',np.count_nonzero(hit>=0),flush=True)
 mask=hit>=0;ii=hit[mask];weights=W[mask]
 points=np.einsum('ijk,ij->ik',p[ii],weights)
 # Signed physical distances to creases on the same triangle.
 height=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)[:,None]/np.maximum(1e-10,np.linalg.norm(np.roll(p,-1,axis=1)-p,axis=2))
 distances=np.roll(weights,1,axis=1)*height[ii]
 E=d['edge'][ii]; A=np.clip((abs(E)-.095)*3,0,1)
 wear=(A*np.exp(-distances/.054)*(E>0)).max(1)
 seam=(A*np.exp(-distances/.121)*(E<0)).max(1)
 return points,d['n'][ii],d['idx'][ii],wear,seam,mask
def bake(name):
 rng=np.random.default_rng(9381)
 pts,n,ids,wear,seam,mask=raster(name)
 x,y,z=pts.T;nx,ny,nz=n.T
 # Multi-direction depth buffer over the part for local self-occlusion.
 occ=np.zeros(len(x),np.float32);total=occ.copy()
 for i in range(30):
  theta=i*2.39996;v=(i+.5)/15-1;s=np.sin(theta);c=np.cos(theta);r=np.sqrt(1-v*v)
  P=c*x+s*y;Z=(P*r+v*z).astype('f');I=((-s*x+c*y)*25+512).astype('i')+1024*((P*v-r*z)*25+512).astype('i')
  buf=np.full(1024**2,-100,'f');np.maximum.at(buf,I,Z)
  h=buf[I]-Z;fo=np.clip((nx*c+ny*s)*r+nz*v,0,1).astype('f')
  occ+=fo*(h>.066)*np.exp(-h*.37);total+=fo
 occ=np.minimum(occ/total*1.95,1)
 def noise(scale):
  # Trilinear object-space value noise.
  a=pts*scale;idx=np.floor(a).astype(np.int32);frac=a-idx;frac=frac**2*(3-2*frac)
  seed=idx[:,0]+idx[:,1]*997+idx[:,2]*13033
  lut=rng.uniform(-1,1,65536).astype('f');acc=np.zeros(len(x),'f')
  for i in range(8):
   k,j,l=i&1,(i>>1)&1,i>>2
   acc+=lut[(seed+k+997*j+13033*l)&65535]*np.prod(np.where([k,j,l],frac,1-frac),1)
  return acc
 cloud=noise(.42);dust=noise(2.7);grain=noise(15);fine=rng.standard_normal(len(x),dtype='f')
 metal=ids==2;paint=(ids==0)|(ids==3)|(ids==4)
 # Short abrasive streaks, lathed metal rings and milled contact runners.
 scratch=np.zeros(len(x),'f')
 for i in [0.13,1.69,-.63,.73]:
  line=(x*np.cos(i)+y*np.sin(i)+z*(i-.31))*2.22+cloud*.18
  scratch=np.maximum(scratch,np.maximum(0,1-np.abs(line-np.round(line))*36)*np.clip((dust+grain*.31+np.sin(i*80+x+y+z)*.32-.18)*3,0,1))
 radial=np.sqrt(x*x+y*y) if name=='base' else np.sqrt(y*y+(z-(11 if name=='yaw' else 0))**2)
 turning=np.sin(radial*118+cloud*.74)*metal
 patch=cloud*.6+dust*.33+grain*.19
 chip=np.clip((wear*.92+patch*.46+grain*.25+fine*.068+scratch*.38-.54)*5,0,1)*paint
 dirt=np.clip((occ*.85+seam*.6)*(1.08+dust*.53+grain*.23),0,1)
 oil=np.clip(dirt*.7+patch*.39-.17,0,1)
 tone=1+cloud*.098+dust*.052+grain*.053+fine*.033+turning*.056+scratch*.34
 color=colors[ids]*tone[:,None]
 color+=((wear*(17+grain*9)+dust*4)[:,None]*np.array([1,.9,.78]))
 color+=(np.array([173,169,156])-color)*chip[:,None]
 color*=1-dirt[:,None]*np.array([.30,.355,.40])
 color+=np.maximum(0,dust+cloud*.6-.24)[:,None]*np.array([11,5,1])
 R=rough[ids]+.116*patch+.046*grain+.038*fine+.055*turning-.14*wear-.18*oil-.105*scratch+.10*dirt
 AO=np.clip(1-occ*.59-seam*.18,.23,1)
 pixels=np.zeros((res,res,5),np.uint8)
 pixels[mask]=np.clip(np.column_stack((color,R*255,AO*255)),0,255).astype('uint8')
 for step in range(10):
  new=mask.copy()
  for axis in (0,1):
   for shift in (-1,1):
    add=np.roll(mask,shift,axis)&~new
    pixels[add]=np.roll(pixels,shift,axis)[add];new|=add
  mask=new
 pixels[~mask]=[95,106,109,149,255]
 stem='ct_'+name+'_'
 png(dst/(stem+'color.png'),pixels[:,:,:3]);png(dst/(stem+'rough.png'),pixels[:,:,3]);png(dst/(stem+'ao.png'),pixels[:,:,4])
 for i in np.unique(ids):
  s=(src/('ct_'+labels[i]+'.vmat')).read_text()
  def replace(field,value):
   nonlocal s
   s=s.replace(next(row for row in s.splitlines() if row.strip().startswith(field+' ')),'\t'+field+' "'+value+'"')
  replace('g_vColorTint','[1 1 1 0]');replace('g_flMetalness',str([.26,.03,.82,.16,.24][i]))
  for key,suffix in [('Color','color'),('Roughness','rough'),('AmbientOcclusion','ao')]:replace('Texture'+key,'turret/models/'+stem+suffix+'.png')
  (dst/(stem+labels[i]+'.vmat')).write_text(s)
 print('baked',name,flush=True)
res=int(sys.argv[1]) if len(sys.argv)>1 else 2048
with ThreadPoolExecutor(3) as pool:list(pool.map(bake,['base','yaw','cradle']))
