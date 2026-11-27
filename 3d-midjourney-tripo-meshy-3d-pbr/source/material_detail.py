"""Deterministic, embedded surface detail for the Hawaiian island model.

The existing palette remains the colour reference.  Shared neutral colour,
normal and roughness maps add physical detail, with metre-based UVs; labels,
glass, lighting and painted graphics retain their original materials.
"""
from collections import Counter
import copy
from io import BytesIO
import math

import numpy as np
from PIL import Image

RESOLUTION = 512
# UV tile size in metres (across the grain, along the grain), relief in metres.
SPECS = {
    'timber': ((.42, 2.10), .00065),
    'endgrain': ((.42, .42), .0005),
    'palm_roof': ((.75, 1.25), .00125),
    'bamboo': ((.42, 1.35), .0007),
    'woven_bamboo': ((.46, .46), .0007),
    'sand': ((2.0, 2.0), .0015),
    'grass_ground': ((2.0, 2.0), .0012),
    'palm_bark': ((.58, 1.10), .0011),
    'stone': ((1.25, 1.25), .0012),
    'canvas': ((.28, .28), .00010),
    'plaster': ((1.2, 1.2), .00035),
    'rope': ((.08, .45), .00015),
    'leaf': ((.18, .60), .00015),
    'carapace': ((.20, .20), .00012),
}


def _noise(seed, cells, n=RESOLUTION):
    """Periodic value noise with a smooth first derivative at tile boundaries."""
    rng = np.random.default_rng(seed)
    grid = rng.normal(0, 1, (cells, cells)).astype(np.float32)
    s = np.arange(n, dtype=np.float32) / n * cells
    i = np.floor(s).astype(int); f = s-i
    f = f*f*f*(f*(f*6-15)+10)
    a = grid[i[:, None] % cells, i[None, :] % cells]
    b = grid[i[:, None] % cells, (i[None, :]+1) % cells]
    c = grid[(i[:, None]+1) % cells, i[None, :] % cells]
    d = grid[(i[:, None]+1) % cells, (i[None, :]+1) % cells]
    x = f[None, :]; y = f[:, None]
    return a*(1-x)*(1-y)+b*x*(1-y)+c*(1-x)*y+d*x*y


def _maps(family, seed):
    n = RESOLUTION
    u, v = np.meshgrid(np.arange(n)/n, np.arange(n)/n)
    broad = _noise(seed, 4)
    medium = _noise(seed+1, 20)
    fine = _noise(seed+2, 96)
    grain = np.random.default_rng(seed+3).normal(0, 1, (n, n))
    height = .35*broad+.35*medium+.10*fine
    # Neutral maps modulate the existing base colour, instead of imposing a
    # different palette.  Fine grain remains gentle at the full-island view.
    variation = .025*broad+.016*medium+.007*grain
    if family == 'timber':
        warp = .12*np.sin(v*math.tau)+.06*np.sin(v*math.tau*3+u*math.tau)
        lines = np.sin(math.tau*(u*30+warp))
        fine_lines = np.sin(math.tau*(u*97+warp*1.7))
        # Long pores and a few growth-line knots make the grain less uniform.
        knot = np.zeros_like(u)
        for cx, cy, rx, ry in ((.28,.31,.075,.12),(.79,.76,.048,.08)):
            dx = (u-cx+.5) % 1-.5; dy = (v-cy+.5) % 1-.5
            radius = np.sqrt((dx/rx)**2+(dy/ry)**2)
            envelope = np.exp(-radius*radius*.65)
            knot += envelope*(.58+.42*np.sin(radius*13))
        pores = np.maximum(0, fine_lines-.65)**2
        height = .30*lines+.10*fine_lines+.14*medium-.25*knot
        variation = .022*broad+.024*lines+.010*fine_lines-.070*knot-.025*pores
    elif family == 'endgrain':
        r = np.sqrt((u-.48)**2+(v-.47)**2)
        rings = np.sin(math.tau*(r*19+.10*medium))
        height = .24*rings+.10*fine
        variation = .024*rings+.019*broad+.008*grain
    elif family == 'palm_roof':
        fibres = np.sin(math.tau*(u*59+.035*np.sin(v*math.tau*2)))
        bundles = np.sin(math.tau*(u*15+.025*np.sin(v*math.tau)))
        worn = np.maximum(0, medium-.45)
        height = .32*fibres+.27*bundles+.20*medium
        variation = .028*broad+.027*bundles+.016*fibres-.018*worn
    elif family == 'bamboo':
        fibres = np.sin(math.tau*(u*83+.02*np.sin(v*math.tau*3)))
        strips = np.sin(math.tau*u*12)
        joints = np.exp(-((np.minimum(v,1-v))/.012)**2)
        height = .17*strips+.08*fibres+.10*medium-.24*joints
        variation = .021*strips+.009*fibres+.014*broad-.035*joints
    elif family == 'woven_bamboo':
        # Alternating raised bands interlace, rather than reading as a grid.
        iu = np.floor(u*20).astype(int); iv = np.floor(v*20).astype(int)
        horizontal = (iu+iv) % 2 == 0
        sx = np.sin(math.pi*((u*20) % 1))
        sy = np.sin(math.pi*((v*20) % 1))
        strand = np.where(horizontal, sy, sx)
        fibre = np.where(horizontal, np.sin(u*math.tau*103), np.sin(v*math.tau*103))
        height = strand*.48+fibre*.04+fine*.05
        variation = .050*(strand-.5)+.011*fibre+.015*broad
    elif family == 'sand':
        ripples = np.sin(math.tau*(v*10+.09*np.sin(u*math.tau*2)))
        flecks = np.clip(grain, -2, 2)
        height = .07*ripples+.24*fine+.17*grain+.11*medium
        variation = .012*ripples+.015*broad+.013*fine+.010*flecks
    elif family == 'grass_ground':
        # Close-cropped grass felt supports the tiny 3D shoots.  Mixed short
        # directions remove the old conspicuous comb pattern; broad changes
        # stay mild so ground and leaf roots share the same middle green.
        stroke_a=np.sin(math.tau*(u*71+v*17+.035*medium))
        stroke_b=np.sin(math.tau*(u*23-v*79+.025*broad))
        stroke_c=np.sin(math.tau*(u*57+v*61))
        short=(stroke_a*.45+stroke_b*.35+stroke_c*.20)*np.clip(.5+.28*fine,0,1)
        height=.17*medium+.12*fine+.055*short
        variation=.017*broad+.014*medium+.008*fine+.004*short
    elif family == 'palm_bark':
        growth = np.sin(math.tau*(v*14+.05*np.sin(u*math.tau*3)))
        cracks = np.maximum(0, np.sin(u*math.tau*34+.24*medium)-.25)**2
        height = .22*growth-.22*cracks+.13*medium+.07*fine
        variation = .032*growth-.037*cracks+.023*broad+.010*fine
    elif family == 'stone':
        height = .36*broad+.28*medium+.16*fine+.045*grain
        variation = .025*broad+.026*medium+.009*fine
    elif family == 'canvas':
        warp = np.sin(u*math.tau*96); weft = np.sin(v*math.tau*96)
        height = .17*warp+.17*weft+.05*medium
        variation = .010*warp+.010*weft+.009*broad+.004*grain
    elif family == 'plaster':
        height = .18*medium+.18*fine+.08*grain
        variation = .012*broad+.010*medium+.005*fine
    elif family == 'rope':
        twist = np.sin(math.tau*(u*5+v*7))
        fibres = np.sin(math.tau*(u*65+v*25))
        height = .30*twist+.10*fibres
        variation = .025*twist+.010*fibres+.013*broad
    elif family == 'leaf':
        veins = np.sin(math.tau*(u*8+np.abs(v-.5)*5))
        height = .13*veins+.10*medium
        variation = .015*veins+.016*broad+.007*fine
    elif family == 'carapace':
        speckles = np.maximum(0, medium-.55)
        height = .18*fine+.09*grain
        variation = .028*speckles+.014*fine+.010*broad

    shade = np.clip(.895+variation, .65, 1.)
    rgb = np.stack([shade, shade, shade], axis=-1)
    # Correct the old material factor for the mean linear modulation, keeping
    # the average appearance close to the previous, approved colour palette.
    mean_linear = float(np.mean(np.where(rgb <= .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4)))
    width, length = SPECS[family][0]; relief = SPECS[family][1]
    dx = (np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))*relief/(2*width/n)
    dy = (np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))*relief/(2*length/n)
    normal = np.stack([-dx, -dy, np.ones_like(dx)], axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    roughness = np.clip(.974-.016*medium-.010*fine, .90, 1.)
    orm = np.stack([np.ones_like(roughness),roughness,np.zeros_like(roughness)],axis=-1)
    return ((rgb*255).astype('uint8'), ((normal*.5+.5)*255).astype('uint8'),
            (orm*255).astype('uint8'), mean_linear)


def _family(name):
    n = name.lower()
    if n.startswith('sand /') or n == 'park / path sand':return 'sand'
    if n in ('grass / island meadow','grass / coastal meadow','grass / park meadow'):return 'grass_ground'
    if n.startswith('palm / trunk') or n == 'palm / coconut':return 'palm_bark'
    if n.startswith('palm / frond'):return 'leaf'
    if 'palm roof' in n:return 'palm_roof'
    if 'woven bamboo' in n or 'rattan weave' in n:return 'woven_bamboo'
    if 'bamboo ceiling' in n or 'bamboo slats' in n:return 'bamboo'
    if n.startswith('stone /') or n == 'beach / foot stone':return 'stone'
    if n.startswith('beach /') and ('canvas' in n or 'cushion' in n or 'shade underside' in n):return 'canvas'
    if n in ('island / matte seafoam facade','island / warm plaster piers'):return 'plaster'
    if n == 'sign / natural rope':return 'rope'
    if n in ('beach / crab carapace','beach / crab amber'):return 'carapace'
    if 'cut end' in n or n == 'wood / endgrain':return 'endgrain'
    if ('teak' in n or n.startswith('wood / boardwalk') or 'honey deck' in n or
            'deck alternate' in n or n == 'island / sign mahogany'):return 'timber'
    return None


DTYPES = {5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
DIMS = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}


def _read(doc, binary, index):
    a = doc['accessors'][index]; view = doc['bufferViews'][a['bufferView']]
    dtype = np.dtype(DTYPES[a['componentType']]); columns = DIMS[a['type']]
    start = view.get('byteOffset',0)+a.get('byteOffset',0)
    stride = view.get('byteStride',dtype.itemsize*columns)
    return np.ndarray((a['count'],columns),dtype=dtype,buffer=binary,
                      offset=start,strides=(stride,dtype.itemsize)).copy()


def _grain_axis(path, points):
    p = path.lower()
    if any(k in p for k in ('column','upright','structural post','timber legs','support legs')):return 1
    if any(k in p for k in ('deck plank','boardwalk','eave rafter','side upper beam','half wall rail')):return 2
    if 'rear wall' in p and 'rail' in p:return 0
    if 'ceiling beam' in p or 'crossbeam' in p:return 0
    if 'fine bamboo' in p:return 2
    return int(np.argmax(np.ptp(points,axis=0)))


def _uv(points, family, path):
    """Per-triangle box projections avoid stretched UVs on vertical faces."""
    tri = points.reshape(-1,3,3)
    normal = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    dominant = np.argmax(np.abs(normal),axis=1)
    width, length = SPECS[family][0]
    uv = np.zeros((len(tri),3,2),dtype='<f4')
    grain = _grain_axis(path,points)
    for axis in range(3):
        mask = dominant==axis
        if not np.any(mask):continue
        remaining = [i for i in range(3) if i != axis]
        if family in ('sand','grass_ground'):
            a,b = (0,2) if axis==1 else remaining
        elif family == 'palm_roof':
            # The narrow fibres run downhill on each of the four roof slopes.
            subset = tri[mask]
            choose_x = np.abs(normal[mask,0]) > np.abs(normal[mask,2])
            uv[mask,:,0] = np.where(choose_x[:,None],subset[:,:,2]/width,subset[:,:,0]/width)
            uv[mask,:,1] = np.where(choose_x[:,None],subset[:,:,0]/length,subset[:,:,2]/length)
            continue
        elif family in ('palm_bark','woven_bamboo','rope'):
            b = 1 if axis!=1 else remaining[-1]
            a = next(i for i in remaining if i!=b)
        elif family in ('timber','bamboo','leaf'):
            b = grain if grain!=axis else max(remaining,key=lambda i:np.ptp(points[:,i]))
            a = next(i for i in remaining if i!=b)
        else:
            a,b = remaining
        uv[mask,:,0]=tri[mask,:,a]/width
        uv[mask,:,1]=tri[mask,:,b]/length
    assert np.all(np.isfinite(uv))
    return uv.reshape(-1,2)


def apply(doc, binary):
    """Apply material maps in place and return (summary, updated binary)."""
    binary = bytearray(binary)
    assert 'material_detail' not in doc.get('extras',{}), 'Surface detail was already applied'
    active_nodes = set()
    def walk(i):
        if i in active_nodes:return
        active_nodes.add(i)
        for c in doc['nodes'][i].get('children',[]):walk(c)
    for i in doc['scenes'][doc.get('scene',0)]['nodes']:walk(i)
    mesh_paths = {}
    for i in sorted(active_nodes):
        node = doc['nodes'][i]
        if 'mesh' in node:mesh_paths.setdefault(node['mesh'],node.get('extras',{}).get('assetPath',node.get('name','')))
    active_materials={p.get('material') for i in mesh_paths for p in doc['meshes'][i]['primitives']}
    chosen = {}
    for i in sorted(active_materials):
        if i is None:continue
        mat=doc['materials'][i]; pbr=mat.get('pbrMetallicRoughness',{})
        family=_family(mat.get('name',''))
        if family and not pbr.get('baseColorTexture') and mat.get('alphaMode','OPAQUE')=='OPAQUE':
            chosen[i]=family

    def append_view(data,target=None):
        binary.extend(b'\0'*(-len(binary)%4)); offset=len(binary);binary.extend(data)
        view={'buffer':0,'byteOffset':offset,'byteLength':len(data)}
        if target:view['target']=target
        doc['bufferViews'].append(view)
        return len(doc['bufferViews'])-1
    def accessor(data,typ,component=5126,normalized=False):
        data=np.ascontiguousarray(data)
        a={'bufferView':append_view(data.tobytes(),34963 if typ=='SCALAR' else 34962),
           'componentType':component,'count':len(data),'type':typ}
        if normalized:a['normalized']=True
        if typ=='VEC3' and data.dtype.kind=='f':a.update(min=data.min(0).tolist(),max=data.max(0).tolist())
        doc['accessors'].append(a);return len(doc['accessors'])-1
    sampler=len(doc.setdefault('samplers',[]))
    doc['samplers'].append({'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497})
    def texture(pixels,name):
        out=BytesIO();Image.fromarray(pixels).save(out,format='PNG',optimize=True)
        doc.setdefault('images',[]).append({'name':name,'bufferView':append_view(out.getvalue()),'mimeType':'image/png'})
        doc.setdefault('textures',[]).append({'name':name,'sampler':sampler,'source':len(doc['images'])-1})
        return len(doc['textures'])-1
    textures={};means={};texture_bytes_before=len(binary)
    for family in sorted(set(chosen.values())):
        seed=9131+list(SPECS).index(family)*71
        colour,normal,orm,mean=_maps(family,seed)
        textures[family] = [texture(pixels,f'Surface / {family} / {kind}')
                            for pixels,kind in ((colour,'colour'),(normal,'normal'),(orm,'roughness'))]
        means[family]=mean
    image_bytes=len(binary)-texture_bytes_before
    detailed_materials={}
    for mid,family in chosen.items():
        # A few retired source meshes share the old wall materials.  Give only
        # active meshes the detailed variant so unused resources remain valid
        # even when they do not carry UVs for the new textures.
        mat=copy.deepcopy(doc['materials'][mid])
        detailed_materials[mid]=len(doc['materials']);doc['materials'].append(mat)
        pbr=mat.setdefault('pbrMetallicRoughness',{})
        base=pbr.get('baseColorFactor',[1,1,1,1])
        pbr['baseColorFactor']=[min(1.,float(c)/means[family]) for c in base[:3]]+[base[3]]
        colour,normal,rough=textures[family]
        pbr['baseColorTexture']={'index':colour}
        pbr['metallicRoughnessTexture']={'index':rough}
        mat['normalTexture']={'index':normal,'scale':.68 if family in ('grass_ground','palm_roof') else .55}
        mat.setdefault('extras',{})['surfaceDetail']={'family':family,'tileSizeMetres':list(SPECS[family][0])}
    primitives=0;uv_vertices=0;deindexed=0;family_counts=Counter()
    for mi,path in mesh_paths.items():
        for p in doc['meshes'][mi]['primitives']:
            family=chosen.get(p.get('material'))
            if not family or p.get('mode',4)!=4:continue
            p['material']=detailed_materials[p['material']]
            positions=_read(doc,binary,p['attributes']['POSITION'])
            indices=(_read(doc,binary,p['indices']).reshape(-1).astype(int) if 'indices' in p
                     else np.arange(len(positions)))
            assert len(indices)%3==0
            sequential=len(indices)==len(positions) and np.array_equal(indices,np.arange(len(positions)))
            if not sequential:
                for semantic,ai in list(p['attributes'].items()):
                    if semantic in ('TANGENT','TEXCOORD_0'):continue
                    a=doc['accessors'][ai]; values=_read(doc,binary,ai)[indices]
                    p['attributes'][semantic]=accessor(values,a['type'],a['componentType'],a.get('normalized',False))
                for target in p.get('targets',[]):
                    for semantic,ai in list(target.items()):
                        a=doc['accessors'][ai]; target[semantic]=accessor(_read(doc,binary,ai)[indices],a['type'],a['componentType'])
                p['indices']=accessor(np.arange(len(indices),dtype='<u4').reshape(-1,1),'SCALAR',5125)
                deindexed+=1
            uv=_uv(positions[indices],family,path)
            p['attributes']['TEXCOORD_0']=accessor(uv,'VEC2')
            p['attributes'].pop('TANGENT',None)
            primitives+=1;uv_vertices+=len(uv);family_counts[family]+=1
    binary.extend(b'\0'*(-len(binary)%4));doc['buffers'][0]['byteLength']=len(binary)
    report={'generator':'Fixed-seed procedural seamless PBR surface maps; no network assets',
            'resolution_px':[RESOLUTION,RESOLUTION],'families':sorted(textures),
            'material_count':len(chosen),'texture_count':len(textures)*3,
            'embedded_png_bytes':image_bytes,'textured_primitives':primitives,
            'uv_vertex_count':uv_vertices,'deindexed_primitives':deindexed,
            'family_primitives':dict(family_counts),
            'palette_preserved_by_mean_linear_compensation':True,
            'all_uv_finite':True,'existing_label_textures_preserved':True,
            'original_materials_retained_for_retired_meshes':True,
            'grass_blade_and_broadleaf_materials_preserved':True}
    doc.setdefault('extras',{})['material_detail']=report
    return report,binary
