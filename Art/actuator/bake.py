from pathlib import Path
art=Path(__file__).resolve().parent
s=(art.parent/'bake.py').read_text().split('res=int(sys.argv')[0]
exec(s.replace("stem='ct_'+name+'_'","stem=name+'_'").replace("pts*scale","pts*scale*4").replace("distances/.054","distances/.014").replace("distances/.121","distances/.036").replace(")*25+512",")*145+512").replace('h>.066','h>.013').replace('h*.37','h*2.1'))
src=art/'raw'
for label in labels: (src/('ct_'+label+'.vmat')).write_text((Path(os.environ['FACEPUNCH_ENGINE'])/'templates/default.vmat').read_text())
dst=art.parents[1]/'Assets/turret/models'
res=1024
for name in ['ct_actuator']:
 bake(name)
 vd=dst/(name+'.vmdl'); vd.write_text(vd.read_text().replace('ct_ct_','ct_'))

