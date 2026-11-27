"""Continuous terrain colour and a supported, level raised Hawaiian shop."""
import math
import numpy as np

STORE_LIFT = .32
STORE_GROUPS = {'01_Shell','02_Sliding_Doors','03_Glazing','04_Neon_Sign',
                '07_Ceiling_Lights','08_Store_Shelves','09_Grocery','10_Chest_Freezer',
                '11_Checkout','12_Oden_Warmer','13_Cozy_Details','14_Vending_Machine',
                '21_Island_Architecture','22_Interior_Lighting',
                '26_Hawaiian_Beverage_Shop','29_Hanging_Open_Sign'}


def add_geometry(api):
    box, ground = api['box'], api['ground_height']
    path = '31_Store_Substructure'
    # These supports are already in world space; the building itself is lifted
    # after all product metadata and local light transforms have been attached.
    for x in (-3.72, 0., 3.72):
        for z in (-5.75, -3., -.32):
            y = ground(x,z)
            box(path+'/Timber piers',[x,(y+.205)/2,z],[.18,.205-y,.18],
                'Wood / endgrain')
    for x in (-3.72, 0., 3.72):
        box(path+'/Longitudinal bearers',[x,.235,-3.02],[.15,.11,5.8],
            'Wood / endgrain')
    for z in np.linspace(-5.85,-.16,13):
        box(path+'/Visible floor joists',[0,.291,float(z)],[7.85,.07,.09],
            'Wood / boardwalk honey')
    return {'store_lift_m':STORE_LIFT,'indoor_and_terrace_top_y_m':.436,
            'timber_piers':9,'open_underfloor':True,'group':path}


def finish(doc,binary,api):
    binary=bytearray(binary)
    lifted=[]
    for i in doc['scenes'][doc.get('scene',0)]['nodes']:
        node=doc['nodes'][i]
        if node.get('name','').replace(' ','_') not in STORE_GROUPS:continue
        t=node.setdefault('translation',[0.,0.,0.]);t[1]+=STORE_LIFT
        lifted.append(node['name'])
    # Smooth, world-anchored colour fields supplement the fine surface maps.
    # Multipliers stay subtle and continuous across individual terrain faces.
    count=0;vertices=0
    def read(index):
        a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']]
        start=v.get('byteOffset',0)+a.get('byteOffset',0)
        return np.frombuffer(binary,dtype='<f4',count=a['count']*3,offset=start).copy().reshape(-1,3)
    def append_values(values,kind='VEC3'):
        values=np.asarray(values,dtype='<f4')
        binary.extend(b'\0'*(-len(binary)%4));offset=len(binary)
        binary.extend(values.tobytes())
        doc['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':values.nbytes,'target':34962})
        doc['accessors'].append({'bufferView':len(doc['bufferViews'])-1,
            'componentType':5126,'count':len(values),'type':kind,
            'min':values.min(0).tolist(),'max':values.max(0).tolist()})
        return len(doc['accessors'])-1
    floor_thinned=False
    for mesh in doc['meshes']:
        path=mesh.get('name','')
        if path=='01_Shell/Floor_Platform':
            # Keep the original top face and XZ footprint, exposing the new
            # joists below a timber floor instead of retaining a thick slab.
            for p in mesh['primitives']:
                values=read(p['attributes']['POSITION'])
                top=float(values[:,1].max());bottom=float(values[:,1].min())
                values[:,1]=top-.10+(values[:,1]-bottom)*(.10/(top-bottom))
                p['attributes']['POSITION']=append_values(values)
            floor_thinned=True
        if not path.startswith(('15_Tropical_Island/','27_Beach_Expansion/')):continue
        for p in mesh['primitives']:
            pos=read(p['attributes']['POSITION']);x,z=pos[:,0],pos[:,2]
            mat=doc['materials'][p['material']].get('name','')
            field=.5+.27*np.sin(x*.51+np.sin(z*.32))+.18*np.cos(z*.63-x*.22)
            field=np.clip(field,0,1)
            if mat.startswith('Grass /'):
                # Shared broad modulation reads as an uneven, living meadow.
                shade=.86+.13*field
                colors=np.stack((shade*.98,shade,shade*.96),axis=1)
            else:
                shade=.93+.065*field
                colors=np.stack((shade,shade*.995,shade*.977),axis=1)
            # Local ground contact under trees and the raised timber structures.
            occlusion=np.zeros(len(pos))
            for tx,tz in ((-6.8,-4.9),(6.8,-4.5),(-8.8,.6),(8.8,.4),
                          (-4.8,-8.1),(4.6,-8.2),(-8.4,4.1),(8.6,3.7)):
                occlusion+=.075*np.exp(-((x-tx)**2+(z-tz)**2)/.7)
            colors*=np.clip(1-occlusion,.86,1)[:,None]
            values=np.asarray(colors,dtype='<f4')
            p['attributes']['COLOR_0']=append_values(values)
            count+=1;vertices+=len(values)
    doc['buffers'][0]['byteLength']=len(binary)
    report={'store_lift_m':STORE_LIFT,'lifted_groups':lifted,
            'continuous_terrain_tint_primitives':count,'terrain_tint_vertices':vertices,
            'terrain_geometry_preserved':True,'shop_floor_slab_thickness_m':.10,
            'shop_floor_thinned_to_expose_joists':floor_thinned,
            'palette':'low contrast meadow and warm sand with tree contact shading'}
    doc.setdefault('extras',{})['scene_depth']=report
    return report,binary
