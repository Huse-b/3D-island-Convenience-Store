"""Prepare a self-contained, versioned delivery; no writes outside this project."""
from pathlib import Path
import json,hashlib,shutil,zipfile
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/v2'
WORK=ROOT/'work/v2'
SOURCE=OUT/'source'
SOURCE.mkdir(exist_ok=True)
for p in WORK.glob('*.py'):
    if p.name!='night_render.py':shutil.copyfile(p,SOURCE/p.name)
for name in ('viewer.js','viewer-template.html'):
    shutil.copyfile(WORK/name,SOURCE/name)
shutil.copytree(ROOT/'outputs/source/vendor',SOURCE/'vendor',dirs_exist_ok=True)
shutil.copyfile(ROOT/'outputs/THIRD-PARTY-NOTICES.txt',OUT/'THIRD-PARTY-NOTICES.txt')
for name in ('Cozy-Exterior.png','Cozy-Interior.png'):
    with Image.open(OUT/name) as im:
        assert im.size==(1920,1080)
        im.verify()
assert (OUT/'Rain24-Cozy.blend').read_bytes()[:7]==b'BLENDER'
validation=json.loads((OUT/'Validation.json').read_text('utf-8'))
assert validation['status']=='pass' and validation['triangles']<=17500
qa=json.loads((WORK/'interaction-qa.json').read_text('utf-8'))
assert qa['status'] in ('pass','not_browser_verified')
validation['interaction_qa']=qa
(OUT/'Validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf-8')
files=[p for p in OUT.rglob('*') if p.is_file() and p.suffix not in('.zip','.blend1')
       and p.name not in ('Delivery-Manifest.json','SHA256.txt') and '__pycache__' not in p.parts]
manifest={'title':'RAIN 24 · Warm Shelter','version':2,'revision':'2.1-umbrella','status':'complete',
          'features':['Warmer lighting and refined PBR details','Clickable door entry and sliding animation',
                      'Full 360-degree interior look with four position presets','Independent product close-ups with front/back/label views',
                      'Sliding freezer lids and removable oden cover actions','Door entry and return to street',
                      'Ray-traced-look rendering: screen-space AO, wet-road reflections, bloom and warm grading (toggleable)',
                      'On-model vending interaction: coin slot, product buttons, pickup flap, refund and restock; status on machine LED',
                      'Vending display glass uses runtime envMapIntensity 0.2 and roughness 0.25',
                      'On-model doorway umbrellas: take, open or fold, return through the welcome plaque or rack, and switch umbrellas after automatic return',
                      'Grounded basket and folded umbrella tips in GLB; taken umbrellas rest on the pavement',
                      'Complete runtime umbrella with eight fabric gores, eight main ribs, eight stretchers, continuous shaft, runner, finial and J handle; static triangle count remains unchanged',
                      'Browser interaction status is recorded in Validation.json'],
          'triangles':validation['triangles'],'files':[
              {'path':p.relative_to(OUT).as_posix(),'bytes':p.stat().st_size,
               'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(files)]}
(OUT/'Delivery-Manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
archive=OUT/'Rain24-Cozy-Kit.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(files+[OUT/'Delivery-Manifest.json']):
        z.write(p,'Rain24-Cozy/'+p.relative_to(OUT).as_posix())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
digest=hashlib.sha256(archive.read_bytes()).hexdigest()
(OUT/'SHA256.txt').write_text(digest+'  '+archive.name+'\n',encoding='ascii')
print(json.dumps({'archive':archive.name,'bytes':archive.stat().st_size,'sha256':digest,'files':len(files)+1}))
