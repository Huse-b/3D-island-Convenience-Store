"""Build an additive, detailed second edition without overwriting the first edition."""
from pathlib import Path
import json
from itertools import product
import numpy as np
from asset_core import Scene, PALETTE, SCALE, texture_set
import exterior, interior, cozy_details, vending

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/v2'
OUT.mkdir(exist_ok=True,parents=True)

class DetailedScene(Scene):
    def box(self,path,center,size,mat,angle=0):
        # Actual bevel geometry on packaging and touchable counter surfaces.
        selected=(path.startswith(('09','14')) and path.endswith('/Carton')) or (
            path.startswith('11') and path.endswith('/Oak Countertop')) or (
            path.startswith('10') and path.endswith('/Enamel Cabinet'))
        if not selected:
            return super().box(path,center,size,mat,angle)
        h=np.array(size,dtype=float)/2
        r=min(.006,float(h.min())*.23)
        q=h-r
        co,si=np.cos(angle),np.sin(angle)
        rot=np.array([[co,si,0],[-si,co,0],[0,0,1]])
        def face(pts):
            p=np.array(pts,dtype=float)
            normal=np.cross(p[1]-p[0],p[2]-p[0])
            if np.dot(normal,p.mean(0))<0:p=p[::-1]
            self.face(path,p@rot+center,mat)
        for axis in range(3):
            a,b=[k for k in range(3) if k!=axis]
            for sign in(-1,1):
                pts=[]
                for j,k in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                    p=np.zeros(3);p[axis]=sign*h[axis];p[a]=j*q[a];p[b]=k*q[b];pts.append(p)
                face(pts)
        for axis in range(3):
            a,b=[k for k in range(3) if k!=axis]
            for sa,sb in product((-1,1),repeat=2):
                pts=[]
                for along,first in [(-1,True),(1,True),(1,False),(-1,False)]:
                    p=np.zeros(3);p[axis]=along*q[axis]
                    p[a]=sa*(h[a] if first else q[a]);p[b]=sb*(q[b] if first else h[b]);pts.append(p)
                face(pts)
        for signs in product((-1,1),repeat=3):
            pts=[]
            for axis in range(3):
                p=q.copy();p[axis]=h[axis];pts.append(p*np.array(signs))
            face(pts)

TRIANGLE_CAP=17500   # v2 最终版：新增门外零食售货机后由 15,000 提高到 17,500
s=DetailedScene()
exterior.build(s);interior.build(s);cozy_details.build(s);vending.build(s)

# Replace selected geometric color swatches with printed paper labels.
for path,mats in list(s.geometry.items()):
    if not path.startswith(('09','14')) or not path.endswith(('/Graphic','/Label','/Back Info')):continue
    if path.endswith('/Back Info'):label='label_back'
    elif 'Bottle' in path:label='label_tea'
    elif 'Can' in path:label='label_soda'
    elif 'Pouch' in path:label='label_snack'
    else:label='label_pantry'
    # Only the large front label gets print; small decorative lines retain their colors.
    choices=[(np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0])),m,t) for m,tt in mats.items() for t in tt]
    if not choices:continue
    biggest=max(x[0] for x in choices)
    for m,tt in list(mats.items()):
        take=[t for t in tt if np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))>biggest*.95]
        keep=[t for t in tt if np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))<=biggest*.95]
        if take:
            mats[label].extend(take)
            if keep:mats[m]=keep
            else:del mats[m]

counts=s.counts();total=sum(counts.values());assert total<=TRIANGLE_CAP,(counts,total)
doc,_=s.export(OUT/'Rain24-Cozy.glb')
report={'title':'RAIN 24 · Warm Shelter','version':2,'revision':'2.1-umbrella','units':'meter','triangles':total,
        'triangle_cap':TRIANGLE_CAP,'triangles_by_group':counts,'materials':len(doc['materials']),
        'nodes':len(doc['nodes']),'meshes':len(doc['meshes']),
        'texture_resolution':1024,'embedded_maps':len(doc['images']),
        'new_features':['Warmer PBR palette','1024px seamless surface maps','Product-specific tea, soda, snack and meal labels with enlarged front and back panels',
                        'Tapered heat-sealed pouches and chamfered cartons/counter','Cozy seating, mugs, plants, umbrella stand',
                        'Grounded umbrella basket and folded umbrella tips with continuous shafts','Smooth curved props','Clickable sliding-door entry and interactive item inspections in the HTML viewer',
                        'Full 360-degree fixed-position interior look controls',
                        'Sliding freezer lids and removable oden warmer lid in the 3D inspector',
                        'Outdoor snack vending machine (15 slots, coils, pickup flap, LED) with all purchase actions on the model']}
(OUT/'Asset-Manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=True,indent=2))
