from collections import Counter, defaultdict
from math import cos, sin, tau
from pathlib import Path
import io
import json
import struct
import numpy as np
from PIL import Image
from PIL import ImageDraw, ImageFont
from functools import lru_cache


def srgb(h):
    if isinstance(h, str):
        h = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in h]


# name: sRGB color, roughness, metallic; optional mapping/alpha/emission
PALETTE = {
    'facade': ('d9cbb2', .74, .0, 'facade'),
    'trim': ('344b4c', .43, .22),
    'concrete': ('9fabb6', .72, .0, 'concrete'),
    'asphalt': ('555e6b', .48, .0, 'asphalt'),
    'tile': ('e0d1b3', .51, .0, 'tile'),
    'curb': ('b0b9c3', .66, .0, 'concrete'),
    'dark': ('293644', .55, .12),
    'frame': ('9a8b70', .28, .78),
    'glass': ('cfe2dc', .07, .0, None, .12),
    'glass_mark': ('a9cbd6', .28, .0, None, .22),
    'navy': ('304440', .57, .06),
    'coral': ('ff9b65', .31, .0, None, 1, 3.0),
    'cyan': ('84cfc5', .27, .0, None, 1, 2.5),
    'warm': ('ffdfa0', .3, .0, None, 1, 2.2),
    'steel': ('b1bec5', .31, .83),
    'puddle': ('364656', .075, .0),
    'paint': ('f1eccf', .63, .01),
    'window_print': ('c2e9e1', .52, .0),
    'black': ('111925', .45, .04),
    'cream': ('ded3b3', .65, .0),
    'white': ('e5decb', .42, .03),
    'lemon': ('f6d368', .57, .0),
    'orange': ('f28b4e', .59, .0),
    'red': ('ca493d', .62, .0),
    'pink': ('e9979a', .57, .0),
    'teal': ('458f90', .56, .0),
    'green': ('7eac77', .58, .0),
    'blue': ('537ea9', .58, .0),
    'cart': ('ccc0a8', .81, .0),
    'paper': ('fff3d8', .78, .0),
    'noodle': ('f1c282', .77, .0),
    'broth': ('b97943', .23, .0),
    'rubber': ('25303a', .84, .0),
    'oak': ('bf9468', .42, .0, 'oak'),
    'brass': ('ba9454', .29, .82),
    'ceramic': ('eee1c4', .26, .0),
    'leaf': ('467157', .57, .0),
    'linen': ('e5cea2', .84, .0),
    'soil': ('34281f', 1., .0),
    'walnut': ('8c6042', .42, .0, 'oak'),
    'label_tea': ('ffffff', .62, .0, 'label_tea'),
    'label_snack': ('ffffff', .67, .0, 'label_snack'),
    'label_pantry': ('ffffff', .65, .0, 'label_pantry'),
    'label_soda': ('ffffff', .62, .0, 'label_soda'),
    'label_back': ('ffffff', .78, .0, 'label_back'),
}

SCALE = {'facade': 1., 'concrete': 1.2, 'asphalt': 1.8, 'tile': 1.2, 'oak': 1.0}
SCALE.update({name:1.0 for name in ('label_tea','label_snack','label_pantry','label_soda','label_back')})


def png(a):
    b = io.BytesIO()
    Image.fromarray(np.uint8(np.clip(a, 0, 255))).save(b, format='PNG', optimize=True)
    return b.getvalue()


@lru_cache(maxsize=20)
def texture_set(kind, size=1024):
    """Seamless, procedural BaseColor, tangent normal and glTF ORM maps."""
    if kind.startswith('label_'):
        styles={
            'label_tea':('f1eddc','244b3e','78916d','RAIN 24 / TEA COUNTER','KOHARU','ROASTED TEA','500 ML','leaf'),
            'label_snack':('f6e2c2','713c2d','d17b45','RAIN 24 / PANTRY','RICE CRISP','SEA SALT','45 G','rice'),
            'label_pantry':('f2e8d3','38493d','c77b43','RAIN 24 / NIGHT KITCHEN','MISO BOWL','WARM NOODLES','85 G','bowl'),
            'label_soda':('f3e5b6','294f46','d18b37','RAIN 24 / COLD CASE','YUZU FIZZ','CITRUS SODA','330 ML','yuzu'),
            'label_back':('f4efdf','34413a','71836a','RAIN 24 / PRODUCT DETAILS','INGREDIENTS','ALLERGENS · KEEP COOL','SEE PACK','back'),
        }
        bg,ink,accent,brand,title,subtitle,net,motif=styles[kind]
        im=Image.new('RGB',(size,size),'#'+bg);d=ImageDraw.Draw(im)
        k=size/1024
        def box(coords):return tuple(round(v*k) for v in coords)
        def ft(n,bold=False):
            # 依次尝试 Windows / macOS / Linux 上的 Arial（或兼容字体）
            names=('C:/Windows/Fonts/arialbd.ttf','/System/Library/Fonts/Supplemental/Arial Bold.ttf','/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf') if bold else ('C:/Windows/Fonts/arial.ttf','/System/Library/Fonts/Supplemental/Arial.ttf','/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf')
            for path in names:
                try:return ImageFont.truetype(path,max(8,round(n*k)))
                except OSError:continue
            raise OSError('找不到 Arial / Liberation Sans 字体，请安装后重试')
        def text(x,y,value,n,color=None,bold=False):
            d.text((round(x*k),round(y*k)),value,fill='#'+(color or ink),font=ft(n,bold),anchor='mm')
        d.rounded_rectangle(box((38,38,986,986)),radius=24*k,outline='#'+ink,width=max(2,round(5*k)))
        if motif=='back':
            text(512,116,brand,42,accent,True)
            text(512,226,title,68,ink,True)
            d.line((115*k,286*k,909*k,286*k),fill='#'+accent,width=max(2,round(5*k)))
            text(340,355,'INGREDIENTS',38,ink,True)
            for i,w in enumerate((600,720,650,690)):
                y=(409+i*38)*k
                d.rounded_rectangle((130*k,y,(130+w)*k,y+5*k),radius=2*k,fill='#'+ink)
            text(350,615,'NUTRITION / PER 100 G',34,ink,True)
            for i in range(4):
                y=(657+i*42)*k
                d.line((145*k,y,625*k,y),fill='#'+accent,width=max(1,round(3*k)))
                d.line((625*k,y,875*k,y),fill='#'+ink,width=max(1,round(3*k)))
            text(325,840,subtitle,24,ink)
            for i in range(58):
                x=(650+i*4.1)*k
                if i%5 not in (0,3):d.rectangle((x,780*k,x+2*k,910*k),fill='#'+ink)
            d.rectangle(box((804,868,890,954)),outline='#'+accent,width=max(2,round(4*k)))
            for x,y in ((820,884),(858,884),(820,922)):
                d.rectangle(box((x,y,x+19,y+19)),fill='#'+ink)
        else:
            d.rounded_rectangle(box((106,76,918,196)),radius=34*k,fill='#'+accent)
            text(512,137,brand,42,'f8f1df',True)
            title_size={'KOHARU':142,'RICE CRISP':105,'MISO BOWL':116,'YUZU FIZZ':112}[title]
            text(512,330,title,title_size,ink,True)
            text(512,447,subtitle,49,accent,True)
            d.line((160*k,505*k,864*k,505*k),fill='#'+accent,width=max(3,round(7*k)))
            cx,cy=512*k,670*k
            if motif=='leaf':
                d.ellipse((cx-145*k,cy-75*k,cx+145*k,cy+75*k),outline='#'+accent,width=max(3,round(7*k)))
                d.polygon([(cx-120*k,cy+40*k),(cx-35*k,cy-55*k),(cx+118*k,cy-38*k),(cx+28*k,cy+54*k)],fill='#'+accent)
                d.line((cx-92*k,cy+35*k,cx+91*k,cy-23*k),fill='#'+bg,width=max(2,round(6*k)))
                for x,y in ((-18,-5),(28,-17),(-54,17)):
                    d.line((cx+x*k,cy+y*k,cx+(x+24)*k,cy+(y-34)*k),fill='#'+bg,width=max(2,round(5*k)))
            elif motif=='rice':
                for x,y,r in ((-86,-12,46),(-12,-42,51),(65,-4,45),(-38,46,43),(48,48,40)):
                    d.ellipse((cx+(x-r)*k,cy+(y-r*.63)*k,cx+(x+r)*k,cy+(y+r*.63)*k),fill='#'+accent,outline='#'+ink,width=max(2,round(4*k)))
                for x,y in ((-70,-8),(-5,-39),(67,-6),(-35,44),(49,48)):
                    d.ellipse((cx+(x-5)*k,cy+(y-3)*k,cx+(x+5)*k,cy+(y+3)*k),fill='#'+bg)
            elif motif=='bowl':
                d.arc((cx-180*k,cy-128*k,cx+180*k,cy+125*k),start=0,end=180,fill='#'+accent,width=max(6,round(13*k)))
                d.polygon([(cx-154*k,cy),(cx+154*k,cy),(cx+112*k,cy+94*k),(cx-112*k,cy+94*k)],fill='#'+accent)
                d.arc((cx-122*k,cy-25*k,cx+122*k,cy+67*k),start=4,end=176,fill='#'+bg,width=max(3,round(6*k)))
                for dx in (-48,0,48):
                    d.arc((cx+(dx-35)*k,cy-113*k,cx+(dx+27)*k,cy-36*k),start=195,end=335,fill='#'+ink,width=max(3,round(6*k)))
            elif motif=='yuzu':
                d.ellipse((cx-106*k,cy-104*k,cx+106*k,cy+104*k),fill='#'+accent,outline='#'+ink,width=max(3,round(7*k)))
                d.ellipse((cx-57*k,cy-52*k,cx+56*k,cy+62*k),outline='#'+bg,width=max(3,round(7*k)))
                for dx,dy in ((-39,-25),(28,-30),(-2,35)):
                    d.ellipse((cx+(dx-9)*k,cy+(dy-9)*k,cx+(dx+9)*k,cy+(dy+9)*k),fill='#'+bg)
                d.polygon([(cx+10*k,cy-104*k),(cx+68*k,cy-165*k),(cx+104*k,cy-93*k)],fill='#'+ink)
            text(512,837,net,49,ink,True)
            text(512,922,'SMALL COMFORTS  ·  OPEN ALL NIGHT',23,accent,True)
            for i in range(34):
                x=(365+i*8)*k
                if i%4 in (0,2):d.rectangle((x,952*k,x+3*k,973*k),fill='#'+ink)
        a=np.asarray(im,dtype=float)
        rng=np.random.default_rng(854+sum(ord(c) for c in kind))
        a+=rng.normal(0,.45,(size,size,1))
        normal=np.zeros((size,size,3))+[128,128,255]
        orm=np.zeros((size,size,3))+[255,180 if motif=='back' else 160,0]
        return {'basecolor':png(a),'normal_gl':png(normal),'orm':png(orm)}
    seed = {'asphalt': 168, 'concrete': 722, 'facade': 643, 'tile': 210, 'oak': 846}[kind]
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size] / size
    fy = np.fft.fftfreq(size) * size
    fr = np.hypot(fy[:, None], fy[None, :])
    raw = rng.normal(size=(size, size))
    spectrum = np.fft.fft2(raw)
    def noise(low, high):
        passthru = np.exp(-.5 * (fr/high)**2) * (1 - np.exp(-.5 * (fr/low)**2))
        a = np.fft.ifft2(spectrum * passthru).real
        return np.clip(a / max(a.std(), 1e-8), -2.7, 2.7)
    fine, mid, broad = noise(48, 147), noise(11, 44), noise(2.5, 11)
    ao = np.ones_like(x)
    if kind == 'asphalt':
        shade = .97 + .025*broad + .016*mid + .024*fine
        wet = np.clip(.51 + .19*broad + .075*mid, 0, 1)
        rough = .18 + .23*wet + .024*fine
        height = .029*fine + .016*mid + .009*broad
    elif kind == 'concrete':
        shade = 1.00 + .048*broad + .028*mid + .024*fine
        rough = .72 + .055*broad + .038*fine
        height = .048*fine + .024*mid
    elif kind == 'facade':
        seam = (np.abs(((y*3 + .5) % 1) - .5) < .008).astype(float)
        shade = .99 + .016*broad + .013*fine - .055*seam
        rough = .71 + .033*mid + .035*seam
        height = .019*fine - .044*seam
    elif kind == 'tile':
        dist = np.minimum(np.abs(((x*4 + .5) % 1) - .5), np.abs(((y*4 + .5) % 1) - .5))
        seam = np.clip((.009-dist)/.007, 0, 1)
        shade = .99 + .013*broad + .008*fine - .23*seam
        rough = .39 + .04*broad + .23*seam
        height = .010*fine - .08*seam
        ao -= .13*seam
    else:
        # Periodic anisotropic timber grain: fine pores, long fibers and a soft crown.
        frequency = np.exp(-.5*(fy[:,None]/8)**2-.5*(fy[None,:]/160)**2)
        fibers = np.fft.ifft2(spectrum*frequency).real
        fibers = np.clip(fibers / max(fibers.std(),1e-8),-2.5,2.5)
        streak = np.sin(tau*(x*37 + .12*np.sin(tau*y) + .06*broad))
        pore = np.maximum(0, fibers-1.3)
        shade = 1.02 + .026*streak + .026*fibers + .012*broad - .018*pore
        rough = .40 + .018*streak + .022*fibers + .012*fine
        height = .009*streak + .012*fibers + .007*fine
    grad_x = (np.roll(height, -1, axis=1)-np.roll(height, 1, axis=1))*.5
    grad_y = (np.roll(height, -1, axis=0)-np.roll(height, 1, axis=0))*.5
    height_normal = np.stack((-grad_x, grad_y, np.ones_like(x)), -1)
    height_normal /= np.linalg.norm(height_normal, axis=-1, keepdims=True)
    col = PALETTE[kind][0]
    rgb = np.array([int(col[i:i + 2], 16) for i in (0, 2, 4)])
    return {
        'basecolor': png(shade[..., None] * rgb),
        'normal_gl': png((height_normal*.5 + .5)*255),
        'orm': png(np.stack((ao, np.clip(rough, .06, 1.0), np.full_like(x, PALETTE[kind][2])), -1)*255),
    }


def unit(v):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


class Scene:
    def __init__(self):
        self.geometry = defaultdict(lambda: defaultdict(list))

    def face(self, path, points, mat):
        pts = np.asarray(points, dtype=float)
        for i in range(1, len(pts)-1):
            tri = pts[[0, i, i+1]]
            normal = np.cross(tri[1]-tri[0], tri[2]-tri[0])
            if np.linalg.norm(normal) < 1e-10:
                continue
            if mat not in PALETTE:
                raise ValueError(f'{path}: missing material {mat}')
            self.geometry[path][mat].append(tri)

    def box(self, path, center, size, mat, angle=0):
        x, y, z = np.asarray(size, dtype=float)/2
        pts = np.array([[-x,-y,-z], [x,-y,-z], [x,y,-z], [-x,y,-z],
                        [-x,-y,z], [x,-y,z], [x,y,z], [-x,y,z]])
        c, s = cos(angle), sin(angle)
        pts = pts @ np.array([[c,s,0],[-s,c,0],[0,0,1]]) + center
        for q in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.face(path, pts[list(q)], mat)

    def cyl(self, path, center, radius, height, mat, sides=12, axis='z'):
        axis = {'x': (1,0,0), 'y': (0,1,0), 'z': (0,0,1)}.get(axis, axis)
        vec = np.asarray(axis) * height / 2
        center = np.asarray(center)
        self.rod(path, center-vec, center+vec, radius, mat, sides)

    def rod(self, path, a, b, radius, mat, sides=8):
        a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
        w = unit(b-a)
        basis = (0,1,0) if abs(w[2]) > .9 else (0,0,1)
        u = unit(np.cross(basis, w))
        v = np.cross(w, u)
        ring = np.array([radius*(cos(tau*i/sides)*u + sin(tau*i/sides)*v) for i in range(sides)])
        lo, hi = ring+a, ring+b
        self.face(path, lo[::-1], mat)
        self.face(path, hi, mat)
        for i in range(sides):
            j = (i+1) % sides
            self.face(path, [lo[i], lo[j], hi[j], hi[i]], mat)

    def counts(self):
        result = Counter()
        for path, mats in self.geometry.items():
            result[path.split('/')[0]] += sum(map(len, mats.values()))
        return dict(sorted(result.items()))

    def export(self, target):
        target = Path(target)
        out = {'asset': {'version': '2.0', 'generator': 'Night Mart / modular geometry'},
               'scene': 0, 'scenes': [{'name': 'RAINMART | 雨夜便利店', 'nodes': []}],
               'nodes': [], 'meshes': [], 'materials': [], 'accessors': [], 'bufferViews': [],
               'buffers': [], 'textures': [], 'images': [], 'samplers': [
                   {'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}]}
        binary = bytearray()
        def view(data, target_type=None):
            binary.extend(b'\x00' * (-len(binary) % 4))
            value = {'buffer': 0, 'byteOffset': len(binary), 'byteLength': len(data)}
            if target_type is not None:
                value['target'] = target_type
            binary.extend(data)
            out['bufferViews'].append(value)
            return len(out['bufferViews'])-1
        def access(a, style, target_type, bounds=False):
            v = {'bufferView': view(a.tobytes(), target_type), 'count': len(a), 'type': style,
                 'componentType': 5126 if a.dtype.kind == 'f' else 5123}
            if bounds:
                v.update(min=a.min(0).tolist(), max=a.max(0).tolist())
            out['accessors'].append(v)
            return len(out['accessors'])-1
        used = {m for group in self.geometry.values() for m in group}
        used_maps = {PALETTE[m][3] for m in used if len(PALETTE[m])>3 and PALETTE[m][3]}
        tmaps = {}
        for name in SCALE:
            if name not in used_maps:
                continue
            tmaps[name] = {}
            for channel, img in texture_set(name).items():
                out['images'].append({'name': f'{name}_{channel}.png', 'mimeType': 'image/png', 'bufferView': view(img)})
                out['textures'].append({'sampler': 0, 'source': len(out['images'])-1})
                tmaps[name][channel] = {'index': len(out['textures'])-1}
        mids = {}
        for name, spec in PALETTE.items():
            if name not in used:
                continue
            color, rough, metal = spec[:3]
            maps, alpha, emissive = (spec[3:] + (None, 1., 0.))[:3] if len(spec) == 3 else (
                spec[3], spec[4] if len(spec)>4 else 1., spec[5] if len(spec)>5 else 0.)
            pb = {'baseColorFactor': srgb(color)+[alpha], 'roughnessFactor': rough, 'metallicFactor': metal}
            obj = {'name': name, 'pbrMetallicRoughness': pb}
            if maps:
                ref = tmaps[maps]
                pb.update(baseColorFactor=[1,1,1,alpha], baseColorTexture=ref['basecolor'],
                          roughnessFactor=1, metallicFactor=1, metallicRoughnessTexture=ref['orm'])
                obj.update(normalTexture=ref['normal_gl'], occlusionTexture=ref['orm'])
                if name=='walnut':
                    pb['baseColorFactor']=[.52,.42,.33,alpha]
            if alpha < 1:
                obj.update(alphaMode='BLEND', doubleSided=True)
            if emissive:
                obj['emissiveFactor'] = srgb(color)
                obj['extensions'] = {'KHR_materials_emissive_strength': {'emissiveStrength': emissive}}
                out['extensionsUsed'] = ['KHR_materials_emissive_strength']
            if name == 'puddle':
                obj['extensions'] = {'KHR_materials_clearcoat': {'clearcoatFactor': 1, 'clearcoatRoughnessFactor': .06}}
                if 'KHR_materials_clearcoat' not in out.get('extensionsUsed', []):
                    out.setdefault('extensionsUsed', []).append('KHR_materials_clearcoat')
            mids[name] = len(out['materials'])
            out['materials'].append(obj)
        ext = out.get('extensionsUsed', [])
        if any('KHR_materials_clearcoat' in m.get('extensions', {}) for m in out['materials']):
            out['extensionsUsed'] = list(dict.fromkeys(ext + ['KHR_materials_clearcoat']))
        # Group origins use the bottom center; nested moving parts have usable local origins.
        bounds = {}
        for path, group in self.geometry.items():
            aa = np.concatenate([np.concatenate(t) for t in group.values()])
            mn, mx = aa.min(0), aa.max(0)
            parts = path.split('/')
            for i in range(1, len(parts)+1):
                p = '/'.join(parts[:i])
                if p not in bounds:
                    bounds[p] = (mn.copy(), mx.copy())
                else:
                    bounds[p] = (np.minimum(mn,bounds[p][0]), np.maximum(mx,bounds[p][1]))
        pos = {}
        node_ids = {}
        def y_up(a):
            return np.stack((a[...,0], a[...,2], -a[...,1]), -1)
        for p, (mn, mx) in bounds.items():
            up, _, label = p.rpartition('/')
            pos[p] = (mn+mx)/2
            pos[p][2] = mn[2]
            diff = pos[p]-(pos[up] if up else np.zeros(3))
            n = {'name': label, 'translation': y_up(diff).tolist(), 'extras': {'assetPath': p}}
            node_ids[p] = len(out['nodes'])
            out['nodes'].append(n)
            (out['nodes'][node_ids[up]].setdefault('children', []) if up else out['scenes'][0]['nodes']).append(node_ids[p])
        for path, mats in self.geometry.items():
            primitives = []
            for m, tris in mats.items():
                tri = np.array(tris)
                norm = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
                norm /= np.linalg.norm(norm, axis=1, keepdims=True)
                normals = np.repeat(y_up(norm), 3, axis=0)
                if path.startswith('13 Cozy Details'):
                    adjacent=defaultdict(list)
                    for it, corners in enumerate(tri):
                        for corner in corners:
                            adjacent[tuple(np.round(corner,6))].append(it)
                    smooth=[]
                    for it,corners in enumerate(tri):
                        for corner in corners:
                            indices=adjacent[tuple(np.round(corner,6))]
                            average=sum((norm[ii] for ii in indices if np.dot(norm[it],norm[ii])>.75),np.zeros(3))
                            smooth.append(average/np.linalg.norm(average))
                    normals=y_up(np.asarray(smooth))
                points = y_up(tri.reshape(-1,3)-pos[path])
                arr = []
                for p, n in zip(tri, norm):
                    dim = int(np.argmax(np.abs(n)))
                    # glTF UV image origin is top-left.
                    uv = p[:, [1,2] if dim==0 else [0,2] if dim==1 else [0,1]].copy()
                    uv[:,1] *= -1 if dim != 2 else 1
                    arr.append(uv / SCALE.get(PALETTE[m][3] if len(PALETTE[m]) > 3 else None, 1.0))
                uvs = np.array(arr).reshape(-1,2)
                if m.startswith('label_'):
                    rawpts=tri.reshape(-1,3)
                    # Printed label quads face the storefront, so X/Z are the print axes.
                    low, high=rawpts.min(0),rawpts.max(0)
                    u=(rawpts[:,0]-low[0])/max(high[0]-low[0],1e-8)
                    # Back-info panels face +Y: seen from behind the X axis runs right-to-left, so flip U to keep text readable.
                    u=np.where(np.repeat(norm[:,1]>0,3),1-u,u)
                    uvs=np.column_stack((u,1-(rawpts[:,2]-low[2])/max(high[2]-low[2],1e-8)))
                vertex_data = np.concatenate((points, normals, uvs), axis=1).round(6)
                unique, inv = np.unique(vertex_data, axis=0, return_inverse=True)
                assert len(unique) <= 65535
                attrs = {key: access(np.asarray(unique[:,lo:hi], dtype='<f4'), fmt, 34962, key=='POSITION')
                         for key, lo, hi, fmt in (('POSITION',0,3,'VEC3'),('NORMAL',3,6,'VEC3'),('TEXCOORD_0',6,8,'VEC2'))}
                idx = access(np.asarray(inv.reshape(-1), dtype='<u2'), 'SCALAR', 34963)
                primitives.append({'attributes': attrs, 'indices': idx, 'material': mids[m], 'mode': 4})
            mesh = {'name': path, 'primitives': primitives}
            out['nodes'][node_ids[path]]['mesh'] = len(out['meshes'])
            out['meshes'].append(mesh)
        binary.extend(b'\x00' * (-len(binary) % 4))
        out['buffers'] = [{'byteLength': len(binary)}]
        js = json.dumps(out, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        js += b' ' * (-len(js) % 4)
        with target.open('wb') as f:
            f.write(struct.pack('<4sII', b'glTF', 2, 28+len(js)+len(binary)))
            f.write(struct.pack('<I4s', len(js), b'JSON') + js)
            f.write(struct.pack('<I4s', len(binary), b'BIN\x00') + binary)
        return out, tmaps
