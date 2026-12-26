from pathlib import Path
import bpy as b,os,math
from math import pi
art=Path(__file__).resolve().parent
dst=art/'raw';dst.mkdir(exist_ok=True)
header=(Path(os.environ['FACEPUNCH_ENGINE'])/'templates/default.vmdl').read_text().splitlines()[0]
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
iron,steel,coal,amber=[b.data.materials.new('ct_'+name) for name in ['iron','steel','rubber','saffron']]
mount=(art.parent/'geometry.py').read_text()
exec(mount[mount.index('parts=[]'):mount.index('def make(')])
# Contact liner, casting and gear inspection plate
box(coal,(0,.111,.5),(.981,.222,.982),.024)
box(iron,(0,.379,.5),(1,.484,1),.045)
box(steel,(0,.623,.5),(.913,.109,.886),.043)
box(iron,(0,.672,.502),(.864,.079,.841),.035)
# Window below the guide rail
box(coal,(.022,.722,.777),(.629,.079,.16),.031)
box(steel,(.013,.763,.777),(.538,.028,.061),.012)
box(amber,(.103,.782,.777),(.152,.059,.109),.017)
# Offset gearbox and torque nut
disc(coal,.407,.228,.086,-.149,.721,True,32)
disc(steel,.407,.207,.142,-.149,.802,True,24)
disc(iron,.407,.164,.095,-.149,.883,True,24)
disc(steel,.407,.097,.11,-.149,.945,True,6)
box(coal,(-.149,.992,.407),(.086,.016,.024),.005)
for j in range(4):
 x=.147+.057*j
 box(coal,(x,.718,.426),(.035,.055,.31),.012,y=.223)
for x in [-.362,.362]:
 for z in [.159,.841]:
  disc(coal,z,.047,.045,x,.72,True,16)
  disc(steel,z,.034,.058,x,.757,True,6)
  disc(iron,z,.017,.021,x,.789,True,6)
export('ct_actuator',0)
exec((art.parent/'prepare.py').read_text().split("if __name__")[0].replace("m.name='ct_'+part","m.name=part"))
art=Path(__file__).resolve().parent
dst=art.parents[1]/'Assets/turret/models'
src=art/'raw'
prepare('ct_actuator')

