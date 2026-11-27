"""Independent GLB validation for the refined RAIN 24 model.

The core structural checks are adapted from the first delivery validator.
Run from the project root: python work/v2/validate_cozy.py
"""
import argparse
import json
import math
import struct
from pathlib import Path


def validate_glb(src):
    data = src.read_bytes()
    issues = []
    magic, version, size = struct.unpack_from('<III', data)
    assert magic == 0x46546C67 and version == 2 and size == len(data)
    chunks = []
    cursor = 12
    while cursor < len(data):
        n, kind = struct.unpack_from('<II', data, cursor)
        assert n % 4 == 0 and cursor + 8 + n <= len(data)
        chunks.append((kind, data[cursor+8:cursor+8+n]))
        cursor += 8+n
    assert cursor == len(data) and chunks[0][0] == 0x4E4F534A
    j = json.loads(chunks[0][1])
    b = next(v for k,v in chunks if k == 0x004E4942)
    assert len(j['buffers']) == 1
    assert j['buffers'][0]['byteLength'] <= len(b) <= j['buffers'][0]['byteLength']+3
    for i,bv in enumerate(j['bufferViews']):
        assert bv['buffer'] == 0
        assert bv.get('byteOffset',0) >= 0
        assert bv.get('byteOffset',0)+bv['byteLength'] <= j['buffers'][0]['byteLength']

    formats={5120:'b',5121:'B',5122:'h',5123:'H',5125:'I',5126:'f'}
    components={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT2':4,'MAT3':9,'MAT4':16}
    cache={}
    def acc(i):
        if i in cache:return cache[i]
        assert 0 <= i < len(j['accessors'])
        a=j['accessors'][i]
        assert 'sparse' not in a
        bv=j['bufferViews'][a['bufferView']]
        fmt='<'+formats[a['componentType']]*components[a['type']]
        element=struct.calcsize(fmt)
        stride=bv.get('byteStride',element)
        off=a.get('byteOffset',0)
        assert a['count'] >= 0 and stride >= element and off >= 0
        end=off+(a['count']-1)*stride+element if a['count'] else off
        assert end <= bv['byteLength']
        start=bv.get('byteOffset',0)+off
        assert start % struct.calcsize(formats[a['componentType']]) == 0
        vals=[struct.unpack_from(fmt,b,start+n*stride) for n in range(a['count'])]
        assert all(math.isfinite(c) for v in vals for c in v)
        cache[i]=vals
        return vals

    for i in range(len(j['accessors'])):acc(i)
    triangles={}
    max_normal_error=0.
    degenerate=0
    for mi,mesh in enumerate(j['meshes']):
        total=0
        for pi,p in enumerate(mesh['primitives']):
            assert p.get('mode',4)==4
            attrs=p['attributes']
            pos=acc(attrs['POSITION'])
            assert j['accessors'][attrs['POSITION']]['type']=='VEC3'
            nor=acc(attrs['NORMAL'])
            uv=acc(attrs['TEXCOORD_0'])
            assert len(nor)==len(uv)==len(pos)
            max_normal_error=max(max_normal_error,max(abs(math.sqrt(sum(x*x for x in v))-1) for v in nor))
            ia=j['accessors'][p['indices']]
            assert ia['type']=='SCALAR' and ia['componentType'] in (5121,5123,5125)
            idx=[v[0] for v in acc(p['indices'])]
            assert len(idx)%3==0 and all(0<=v<len(pos) for v in idx)
            assert 0<=p['material']<len(j['materials'])
            for k in range(0,len(idx),3):
                a,c,d=[pos[v] for v in idx[k:k+3]]
                u=[c[i]-a[i] for i in range(3)]
                v=[d[i]-a[i] for i in range(3)]
                cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
                if sum(x*x for x in cross)<1e-24:degenerate+=1
            total+=len(idx)//3
        triangles[mi]=total

    groups={}
    reachable=set()
    draw_calls=0
    def walk(ni,group,chain):
        nonlocal draw_calls
        assert 0<=ni<len(j['nodes']) and ni not in chain
        reachable.add(ni)
        n=j['nodes'][ni]
        for key in ('translation','rotation','scale','matrix'):
            assert all(math.isfinite(v) for v in n.get(key,[]))
        if 'mesh' in n:
            assert 0<=n['mesh']<len(j['meshes'])
            groups[group]+=triangles[n['mesh']]
            draw_calls+=len(j['meshes'][n['mesh']]['primitives'])
        for child in n.get('children',[]):walk(child,group,chain|{ni})

    scene=j['scenes'][j.get('scene',0)]
    for root in scene['nodes']:
        group=j['nodes'][root]['name']
        groups[group]=0
        walk(root,group,set())

    caps={'01':1800,'02':800,'03':1200,'04':500,'05':700,'06':600,'07':640,'08':1950,'09':4000,'10':1300,'11':600,'12':1000,'13':6500,'14':2600}
    for group,n in groups.items():
        cap=caps[group[:2]]
        if n>cap:issues.append(f'{group}: {n} triangles exceeds group cap {cap}')
    if sum(groups.values())>17500:issues.append('Scene exceeds 17500 triangle cap')
    if degenerate:issues.append(f'{degenerate} degenerate triangles')
    if max_normal_error>1e-4:issues.append(f'Non-unit normals: maximum error {max_normal_error}')
    image_sizes=[]
    for i,img in enumerate(j['images']):
        assert 'uri' not in img and img['mimeType']=='image/png'
        bv=j['bufferViews'][img['bufferView']]
        raw=b[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]
        assert raw.startswith(b'\x89PNG\r\n\x1a\n')
        w,h=struct.unpack_from('>II',raw,16)
        image_sizes.append({'name':img.get('name',str(i)),'width':w,'height':h})
    for tex in j['textures']:
        assert 0<=tex['source']<len(j['images'])
        if 'sampler' in tex:assert 0<=tex['sampler']<len(j['samplers'])
    def textures(v):
        if isinstance(v,dict):
            for k,c in v.items():
                if k.endswith('Texture'):
                    assert isinstance(c,dict) and 0<=c['index']<len(j['textures'])
                textures(c)
        elif isinstance(v,list):
            for c in v:textures(c)
    textures(j['materials'])

    report={
        'file':src.name,'status':'pass' if not issues else 'fail','file_bytes':len(data),
        'triangles':sum(groups.values()),'triangle_cap':17500,'triangles_by_group':groups,
        'nodes':len(j['nodes']),'reachable_nodes':len(reachable),'meshes':len(j['meshes']),
        'draw_calls_without_runtime_batching':draw_calls,
        'materials':len(j['materials']),'textures':len(j['textures']),'images':image_sizes,
        'accessors':len(j['accessors']),'buffer_views':len(j['bufferViews']),
        'maximum_normal_length_error':max_normal_error,'degenerate_triangles':degenerate,
        'checks':['GLB header, chunk sizes and lengths','Buffer and accessor bounds, stride and alignment',
                  'All accessor values finite','Position, normal and UV counts match',
                  'Indices legal and triangle counts divisible by three','Normal vectors unit within 0.0001',
                  'No zero-area triangles within local geometry','Scene hierarchy acyclic, transform values finite',
                  'Materials and embedded texture references valid','Per-group and overall triangle caps'],
        'issues':issues,
        'limits':['Draw calls are a static primitive count before any runtime batching.',
                  'This structural check does not certify artistic appearance or engine-specific transparency.']
    }
    # World bounds: this exporter bakes rotation/scale into geometry and emits translations.
    bounds={}
    part_bounds={}
    def add_bounds(ni, parent, group, path=''):
        node=j['nodes'][ni]
        path=(path+'/'+node['name']).lstrip('/')
        assert not node.get('matrix') and not node.get('rotation') and not node.get('scale')
        local=node.get('translation',[0,0,0])
        offset=[parent[i]+local[i] for i in range(3)]
        if 'mesh' in node:
            for primitive in j['meshes'][node['mesh']]['primitives']:
                for p in acc(primitive['attributes']['POSITION']):
                    point=[p[i]+offset[i] for i in range(3)]
                    if path not in part_bounds:part_bounds[path]=[point.copy(),point.copy()]
                    else:
                        part_bounds[path][0]=[min(part_bounds[path][0][i],point[i]) for i in range(3)]
                        part_bounds[path][1]=[max(part_bounds[path][1][i],point[i]) for i in range(3)]
                    if group not in bounds:bounds[group]=[point.copy(),point.copy()]
                    else:
                        bounds[group][0]=[min(bounds[group][0][i],point[i]) for i in range(3)]
                        bounds[group][1]=[max(bounds[group][1][i],point[i]) for i in range(3)]
        for child in node.get('children',[]):add_bounds(child,offset,group,path)
    for root_node in scene['nodes']:
        add_bounds(root_node,[0,0,0],j['nodes'][root_node]['name'])
    report['world_bounds_gltf_y_up_m']={k:{'min':v[0],'max':v[1]} for k,v in bounds.items()}
    # Verify actual exported geometry contacts its support surfaces. Runtime
    # corrections must never conceal a floating static GLB delivery.
    sidewalk=part_bounds['05_Pavement/Sidewalk/Slab']
    basket=part_bounds['13 Cozy Details/Entry Umbrella Stand/Weighted Base']
    support={'pavement_top_y_m':sidewalk[1][1], 'basket_bottom_y_m':basket[0][1],
             'basket_top_y_m':basket[1][1], 'basket_gap_m':basket[0][1]-sidewalk[1][1], 'umbrellas':[]}
    if abs(support['basket_gap_m'])>1e-5:issues.append('Umbrella basket is not on the pavement')
    for number in range(1,4):
        prefix=f'13 Cozy Details/Entry Umbrella Stand/Umbrella {number:02}/'
        bottom=min(box[0][1] for path,box in part_bounds.items() if path.startswith(prefix))
        gap=bottom-basket[1][1]
        support['umbrellas'].append({'index':number,'bottom_y_m':bottom,'support_gap_m':gap})
        if abs(gap)>1e-5:issues.append(f'Umbrella {number} tip is not resting on the basket base')
    report['umbrella_static_support']=support
    report['checks'].append('Umbrella basket rests on pavement; all three folded tips rest on its weighted base')
    label_materials=[m for m in j['materials'] if m['name'].startswith('label_')]
    assert {m['name'] for m in label_materials}=={'label_tea','label_snack','label_pantry','label_soda','label_back'}
    for mat in label_materials:
        pbr=mat['pbrMetallicRoughness']
        for slot in ('baseColorTexture','metallicRoughnessTexture'):
            assert slot in pbr
        assert 'normalTexture' in mat and 'occlusionTexture' in mat
    assert len(j['materials'])==45 and len(j['textures'])==30 and len(image_sizes)==30
    assert all(i['width']==i['height']==1024 for i in image_sizes)
    assert len(groups)==14
    label_uv_bounds={}
    for mesh in j['meshes']:
        for primitive in mesh['primitives']:
            name=j['materials'][primitive['material']]['name']
            if not name.startswith('label_'):continue
            uv=acc(primitive['attributes']['TEXCOORD_0'])
            assert all(-1e-5<=v<=1.00001 for pair in uv for v in pair)
            if name not in label_uv_bounds:label_uv_bounds[name]=[[1.,1.],[0.,0.]]
            box=label_uv_bounds[name]
            for pair in uv:
                for i in range(2):box[0][i]=min(box[0][i],pair[i]);box[1][i]=max(box[1][i],pair[i])
    report['printed_label_uv_bounds']=label_uv_bounds
    report['maps_expected']='5 seamless surface materials and 5 printed package label materials, each with BaseColor/Normal/ORM at 1024x1024'
    report['group_caps']=caps
    report['checks']+=['All 14 group budgets and 17500 overall cap',
                       '30 embedded 1024x1024 maps and 45 materials',
                       'Five printed package label styles have complete PBR channels and UVs within 0..1',
                       'World group bounds computed through full translation hierarchy']
    report['animation']={'embedded_glb_animations':len(j.get('animations',[])),
                         'note':'GLB stores closed sliding doors; HTML viewer moves the independent leaf nodes and camera.'}
    report['navigation_notes']={'glTF_axes':'Y up; storefront toward +Z',
        'door_center_world_m':[-.75,1.28,.025],
        'interior_camera_world_m':[-.75,1.62,-1.65],
        'note':'Navigation is a scripted entry/exit route, preset interior anchor points, and full 360-degree fixed-position look controls; item close-ups use an independent 3D canvas.'}
    report['status']='pass' if not issues else 'fail'
    return report


if __name__=='__main__':
    root=Path(__file__).resolve().parents[2]
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--src',type=Path,default=root/'outputs/v2/Rain24-Cozy.glb')
    p.add_argument('--out',type=Path,default=root/'outputs/v2/Validation.json')
    args=p.parse_args()
    report=validate_glb(args.src)
    args.out.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('file','status','triangles','nodes','meshes',
        'draw_calls_without_runtime_batching','materials','textures','degenerate_triangles',
        'maximum_normal_length_error','issues')},indent=2))
    raise SystemExit(0 if report['status']=='pass' else 1)
