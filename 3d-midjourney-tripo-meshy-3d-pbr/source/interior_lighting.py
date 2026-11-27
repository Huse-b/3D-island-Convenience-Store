"""Timber-framed diffuse ceiling lights and portable glTF light anchors."""
import copy

PANEL_CENTERS=[(x,z) for x in (-2.05,2.05) for z in (-1.62,-4.26)]


def add_geometry(api):
    palette=api['MATERIALS'];box=api['box']
    palette.update({
        'Light / teak frame':('98724d',.89),
        'Light / warm linen':('d8cdb4',.96),
        'Light / recessed baffle':('6f634e',.94),
    })
    for i,(x,z) in enumerate(PANEL_CENTERS,1):
        p=f'22_Interior_Lighting/Diffuse ceiling panel {i:02}'
        box(p+'/Recessed backing',[x,3.308,z],[1.75,.055,.56],'Light / recessed baffle')
        box(p+'/Large linen diffuser',[x,3.263,z],[1.58,.018,.40],'Light / warm linen')
        for xx in (x-.837,x+.837):
            box(p+'/Teak surround',[xx,3.273,z],[.074,.06,.56],'Light / teak frame')
        for zz in (z-.248,z+.248):
            box(p+'/Teak surround',[x,3.273,zz],[1.60,.06,.064],'Light / teak frame')


def redesign(doc):
    # The luminous area replaces the thin, bright bars while their legacy group
    # remains as an anchor, preserving all unrelated object names and transforms.
    for n in doc['nodes']:
        if n.get('name')=='07_Ceiling_Lights':
            n['children']=[]
            n.pop('mesh',None)
    def linear(h):
        a=[int(h[i:i+2],16)/255 for i in (0,2,4)]
        return [v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in a]
    mats=doc['materials']
    warm_id=next(i for i,m in enumerate(mats) if m.get('name')=='warm')
    soft=copy.deepcopy(mats[warm_id]);soft['name']='Island pendant soft diffuser'
    soft['pbrMetallicRoughness']={'baseColorFactor':linear('d8cbb0')+[1],'roughnessFactor':.96,'metallicFactor':0}
    soft['emissiveFactor']=[v*.08 for v in linear('e7d5b3')]
    soft.pop('extensions',None)
    soft_id=len(mats);mats.append(soft)
    for n in doc['nodes']:
        p=n.get('extras',{}).get('assetPath','').replace('_',' ').lower()
        if 'pendant lamps/' in p and 'warm diffuser' in p and 'mesh' in n:
            for prim in doc['meshes'][n['mesh']]['primitives']:prim['material']=soft_id
    for m in mats:
        name=m.get('name','');p=m.get('pbrMetallicRoughness',{})
        if name=='Light / warm linen':m['emissiveFactor']=[v*.06 for v in linear('e8dbc0')]
        if name in ('white','cream','ceramic','linen'):
            p['roughnessFactor']=max(p.get('roughnessFactor',.7),.82 if name!='linen' else .96)
            p['metallicFactor']=0
        if name=='tile':
            p['baseColorFactor']=[.72,.76,.71,1]
            p['roughnessFactor']=.94;p['metallicFactor']=0
            p.pop('metallicRoughnessTexture',None)
        if name in ('oak','walnut'):
            p['roughnessFactor']=.8;p['metallicFactor']=0
            p.pop('metallicRoughnessTexture',None)
        if name in ('glass','glass_mark'):
            p['roughnessFactor']=.2 if name=='glass' else .28
        if name=='warm':
            m['emissiveFactor']=[v*.12 for v in linear('dfc69b')]
            m.pop('extensions',None)
    # Punctual lights are included in the editable model as well as the viewer.
    # Four gentle samples below each broad diffuser approximate its spatial spread.
    ext=doc.setdefault('extensions',{}).setdefault('KHR_lights_punctual',{'lights':[]})
    lamps=ext['lights'];group=next(i for i,n in enumerate(doc['nodes']) if n.get('name')=='22_Interior_Lighting')
    total=0;count=0
    def light(name,pos,intensity,color,range):
        nonlocal total,count
        li=len(lamps);lamps.append({'name':name,'type':'point','color':linear(color),'intensity':intensity,'range':range})
        ni=len(doc['nodes']);doc['nodes'].append({'name':name,'translation':list(pos),'extensions':{'KHR_lights_punctual':{'light':li}},'extras':{'islandSoftLight':True}})
        doc['nodes'][group].setdefault('children',[]).append(ni)
        total+=intensity;count+=1
    for i,(x,z) in enumerate(PANEL_CENTERS,1):
        for j,(dx,dz) in enumerate(((-.48,-.105),(.48,-.105),(-.48,.105),(.48,.105)),1):
            light(f'Island diffuse panel {i} sample {j}',(x+dx,3.17,z+dz),1.0,'ffe9cc',5.8)
    for i,z in enumerate((-2.50,-3.45),1):
        light(f'Island shaded pendant {i}',(-3.20,2.54,z),.75,'ffe1b5',2.4)
    light('Island counter task light',(.05,2.64,-1.1),1.1,'ffe8ca',3.2)
    light('Island shelf bounce',(0,2.73,-4.5),1.0,'fff1db',3.5)
    doc['extensionsUsed']=list(dict.fromkeys(doc.get('extensionsUsed',[])+['KHR_lights_punctual']))
    report={'design':'Four broad linen ceiling diffusers in teak frames, shaded pendants and low-power task lighting','temperature':'warm neutral / approx 3000 K','lights':count,'point_intensity_sum_cd':round(total,3),'ceiling_panel_size_m':[1.58,.40],'diffuser_emission_factor':.06,'exposure_in_viewer':.85}
    doc.setdefault('extras',{})['interior_lighting']=report
    return report
