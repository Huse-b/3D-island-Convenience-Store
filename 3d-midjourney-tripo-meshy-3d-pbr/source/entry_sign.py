"""A timber OPEN sign suspended from the left front veranda beam."""
from io import BytesIO
from pathlib import Path
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

GROUP = '29_Hanging_Open_Sign'
LABEL = 'Sign / painted OPEN lettering'
CENTER = (-2.96, 2.38, .78)


def add_geometry(api):
    box, rod, face = (api[k] for k in ('box', 'rod', 'face'))
    api['MATERIALS'].update({
        'Sign / honey teak': ('a17a50', .88),
        'Sign / lagoon board': ('315f55', .94),
        'Sign / natural rope': ('c4ad7b', .98),
        'Sign / aged brass': ('ad9660', .52),
        LABEL: ('ffffff', .96),
    })
    x, y, z = CENTER
    box(GROUP+'/Painted timber board', CENTER, [1.02, .56, .07], 'Sign / lagoon board')
    for xx in (x-.49, x+.49):
        box(GROUP+'/Teak frame', [xx,y,z], [.04,.56,.085], 'Sign / honey teak')
    for yy in (y-.26, y+.26):
        box(GROUP+'/Teak frame', [x,yy,z], [.94,.04,.085], 'Sign / honey teak')
    for side in (1, -1):
        points=[[x-.468,y-.238,z+side*.0355], [x+.468,y-.238,z+side*.0355],
                [x+.468,y+.238,z+side*.0355], [x-.468,y+.238,z+side*.0355]]
        face(GROUP+('/Front OPEN lettering' if side==1 else '/Back OPEN lettering'),
             points if side==1 else points[::-1], LABEL)
    for xx in (x-.33, x+.33):
        # Closed eyelets overlap the board; ropes connect to real ceiling anchors.
        for i in range(16):
            a, b = i*math.tau/16, (i+1)*math.tau/16
            rod(GROUP+'/Brass eyelets',
                [xx+.032*math.cos(a),2.68+.032*math.sin(a),z],
                [xx+.032*math.cos(b),2.68+.032*math.sin(b),z],
                .0065,'Sign / aged brass',6)
        rod(GROUP+'/Twin suspension ropes', [xx,2.71,z], [xx,3.34,z],
            .012,'Sign / natural rope',8)
        box(GROUP+'/Beam fixing blocks',[xx,3.345,z],[.07,.035,.07],'Sign / honey teak')
    return {'group':GROUP, 'text':['OPEN','营业中'], 'style':'teak frame and lagoon painted timber',
            'center_xyz_m':list(CENTER),'board_size_xy_m':[1.02,.56],
            'bottom_clearance_m':2.10,'suspension':'two natural ropes with brass eyelets',
            'ceiling_attachment_y_m':3.34,'double_sided_lettering':True,
            'replaces':'13 Cozy Details/Entry Welcome Plaque'}


def finish(doc, binary):
    old_path='13 Cozy Details/Entry Welcome Plaque'
    removed=set()
    def visit(i):
        if i in removed:return
        removed.add(i)
        for child in doc['nodes'][i].get('children',[]):visit(child)
    roots=[i for i,n in enumerate(doc['nodes']) if n.get('extras',{}).get('assetPath')==old_path]
    assert len(roots)==1, 'Expected the original low welcome plaque'
    for i in roots:visit(i)
    for scene in doc['scenes']:scene['nodes']=[i for i in scene['nodes'] if i not in removed]
    for n in doc['nodes']:
        if 'children' in n:n['children']=[i for i in n['children'] if i not in removed]
    for i in removed:doc['nodes'][i]={}

    image=Image.new('RGB',(1024,520),'#315f55');draw=ImageDraw.Draw(image)
    font_path=Path('C:/Windows/Fonts/msyhbd.ttc')
    font=lambda size:ImageFont.truetype(str(font_path),size) if font_path.exists() else ImageFont.load_default()
    draw.rounded_rectangle((22,22,1001,497),radius=22,outline='#d8c796',width=5)
    draw.text((512,205),'OPEN',font=font(200),fill='#f4e5bf',anchor='mm')
    draw.line((300,329,724,329),fill='#bda775',width=4)
    draw.text((512,406),'营业中',font=font(86),fill='#f4e5bf',anchor='mm')
    encoded=BytesIO();image.save(encoded,format='PNG',optimize=True)
    binary=bytearray(binary)
    def append(data, target=None):
        binary.extend(b'\0'*(-len(binary)%4));offset=len(binary);binary.extend(data)
        view={'buffer':0,'byteOffset':offset,'byteLength':len(data)}
        if target:view['target']=target
        doc['bufferViews'].append(view)
        return len(doc['bufferViews'])-1
    view=append(encoded.getvalue())
    doc['images'].append({'name':'OPEN / 营业中','bufferView':view,'mimeType':'image/png'})
    doc['samplers'].append({'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071})
    doc['textures'].append({'sampler':len(doc['samplers'])-1,'source':len(doc['images'])-1})
    mid=next(i for i,m in enumerate(doc['materials']) if m.get('name')==LABEL)
    doc['materials'][mid]['pbrMetallicRoughness']['baseColorTexture']={'index':len(doc['textures'])-1}
    for mesh in doc['meshes']:
        for p in mesh['primitives']:
            if p.get('material')!=mid:continue
            accessor=doc['accessors'][p['attributes']['POSITION']]
            v=doc['bufferViews'][accessor['bufferView']]
            pos=np.frombuffer(binary,dtype='<f4',count=accessor['count']*3,
                              offset=v.get('byteOffset',0)+accessor.get('byteOffset',0)).reshape(-1,3).copy()
            lo,hi=pos[:,:2].min(0),pos[:,:2].max(0)
            uv=np.asarray((pos[:,:2]-lo)/(hi-lo),dtype='<f4');uv[:,1]=1-uv[:,1]
            if 'Back OPEN' in mesh.get('name',''):uv[:,0]=1-uv[:,0]
            vi=append(uv.tobytes(),34962)
            doc['accessors'].append({'bufferView':vi,'componentType':5126,'count':len(uv),'type':'VEC2'})
            p['attributes']['TEXCOORD_0']=len(doc['accessors'])-1
    binary.extend(b'\0'*(-len(binary)%4));doc['buffers'][0]['byteLength']=len(binary)
    return {'old_low_plaque_removed':True,'removed_old_nodes':len(removed),'label_texture_embedded':True},binary
