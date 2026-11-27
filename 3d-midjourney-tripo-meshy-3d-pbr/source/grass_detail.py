"""Batched, low 3D meadow grass blended into the existing island lawn.

The plants are actual folded leaf geometry.  Their roots stay on the remaining
meadow after the widened sand apron, with open shop and terrace footprints.
"""
import math

import numpy as np

GROUP = '30_Grass_Clumps'


def add_geometry(api):
    face = api['face']
    ground = api['ground_height']
    grass_distance = api['grass_distance']
    shore = api['shore_distances']
    coast = api['coast_z']
    rng = np.random.default_rng(73129)
    palette = api['MATERIALS']
    palette.update({
        'Grass / blade root': ('568b45', .98),
        'Grass / blade deep green': ('4e8141', .98),
        'Grass / blade meadow': ('598c46', .98),
        'Grass / blade sunlit edge': ('62934b', .98),
        'Grass / young leaf': ('68974f', .98),
        'Grass / dry tips': ('879653', .98),
        'Grass / broadleaf jade': ('548647', .97),
        'Grass / broadleaf light': ('60914d', .97),
        'Grass / broadleaf vein': ('739c56', .98),
    })
    palms = [(-6.8,-4.9),(6.8,-4.5),(-8.8,.6),(8.8,.4),
             (-4.8,-8.1),(4.6,-8.2),(-8.4,4.1),(8.6,3.7)]
    shrubs = [(-5.4,-5.1,.9),(5.4,-5.2,.85),(-7.7,1.5,.85),
              (7.7,1.5,.9),(-5.7,2.9,.7),(5.7,3.0,.7),
              (-4.5,-7.8,.8),(4.5,-7.8,.8),(0.,-9.0,.8)]
    patches = [(-7.0,-4.4),(7.1,-3.5),(-8.3,-.4),(8.2,-.2),
               (-6.3,-7.2),(5.4,-7.7),(-2.7,-8.8),(1.4,-9.0),
               (-7.4,2.5),(7.8,2.1),(-4.9,-1.3),(5.0,-1.2)]

    def allowed(x, z, margin=.34):
        # The original grass field begins at bay distance 2.35 m, while the
        # added apron reaches 3.85 m.  Test both so no grass grows through sand.
        if grass_distance(x,z) < margin or shore(x,z)[1] < 3.85 + margin:
            return False
        if -4.65 < x < 4.65 and -6.65 < z < .30:
            return False
        if -4.88 < x < 5.87 and -.18 < z < 2.58:
            return False
        # The raised timber terrace now has short stairs on both sides.
        # Keep an extra leaf-length buffer so tips do not cross stair treads.
        if .30 < z < 1.94 and (-5.76 < x < -4.33 or 5.33 < x < 6.76):
            return False
        if any((x-px)**2+(z-pz)**2 < .43**2 for px,pz in palms):
            return False
        if any((x-px)**2+(z-pz)**2 < (.35*size)**2 for px,pz,size in shrubs):
            return False
        for fx in (-6.2,6.2):
            if (x-fx)**2+(z-(coast(fx)-2.2))**2 < 2.65**2:
                return False
        if (x+2.8)**2+(z-(coast(-2.8)-1.5))**2 < 1.5**2:
            return False
        return True

    def batch_path(x, z, kind):
        # A handful of spatial batches keeps the new plants inexpensive to
        # draw without creating a mesh for every single leaf or clump.
        side = 'West' if x < 0 else 'East'
        band = 'Rear' if z < -5 else 'Middle' if z < 0 else 'Coastal'
        return f'{GROUP}/{side} {band}/{kind}'

    blade_count = 0
    broad_leaf_count = 0
    bounds = [math.inf,math.inf,-math.inf,-math.inf]
    centers = []
    leaf_max = 0.
    leaf_heights = []
    taller_edge_clumps = 0

    def ribbon(path, base, angle, length, rise, width, broad=False, pale=False):
        """A bent, shallow V section: two distinct lit leaf surfaces."""
        nonlocal leaf_max
        base = np.asarray(base,float)
        direction = np.array([math.cos(angle),0.,math.sin(angle)])
        across = np.array([-math.sin(angle),0.,math.cos(angle)])
        # Four stations form three curved segments with a tapered point.
        ts = (0., .32, .69, 1.)
        points=[]
        for t in ts:
            center=base+direction*(length*(.16*t+.84*t*t))
            center+=np.array([0.,rise*math.sin(t*math.pi*.64),0.])
            center+=across*(math.sin(t*math.pi)*length*.07)
            shape=(.10+.90*math.sin(math.pi*t)**.65) if t<1 else 0.
            half=width*shape
            # Midrib is a real ridge, not a flat triangle with a printed line.
            ridge=center+np.array([0.,half*(.14 if broad else .22),0.])
            points.append((center-across*half,ridge,center+across*half))
            leaf_max=max(leaf_max,float(ridge[1]-base[1]))
        leaf_heights.append(max(float(p[1][1]-base[1]) for p in points))
        if broad:
            left='Grass / broadleaf jade'
            right='Grass / broadleaf light'
        else:
            left='Grass / blade deep green' if pale else 'Grass / blade meadow'
            right='Grass / young leaf' if pale else 'Grass / blade sunlit edge'
        for i in range(3):
            a,b=points[i],points[i+1]
            # Roots take the lawn's own mid green; the brighter upper face is
            # only one small step away, so clumps no longer look pasted on.
            lm='Grass / blade root' if i==0 else left
            rm='Grass / blade root' if i==0 else right
            if i==2:
                face(path,[a[0],a[1],b[1]],lm)
                face(path,[a[1],a[2],b[1]],rm)
            else:
                face(path,[a[0],a[1],b[1],b[0]],lm)
                face(path,[a[1],a[2],b[2],b[1]],rm)
        if broad:
            # A narrow raised central vein follows the leaf's actual curve.
            for i in range(3):
                a,b=points[i][1],points[i+1][1]
                vein=across*(width*.022*(1.-ts[i]))
                face(path,[a-vein+[0,.0004,0],a+vein+[0,.0004,0],
                           b+vein*.4+[0,.0004,0],b-vein*.4+[0,.0004,0]],
                     'Grass / broadleaf vein')

    # A clustered process produces tufts around trunks and in meadow pockets,
    # with occasional outliers, rather than a regular evenly spaced lawn.
    tries=0
    while len(centers)<450 and tries<30000:
        tries+=1
        if rng.random()<.66:
            px,pz=patches[int(rng.integers(len(patches)))]
            x,z=rng.normal(px,1.40),rng.normal(pz,1.25)
        else:
            x,z=rng.uniform(-10.6,10.6),rng.uniform(-10.2,5.3)
        if not allowed(x,z):continue
        # A continuous density field softly joins patches into the base lawn.
        # It avoids both uniform dots and hard isolated clumps.
        density=.55+.17*math.sin(x*.83+z*.19)+.15*math.cos(z*.74-x*.16)
        if rng.random()>density:continue
        if any((x-a)**2+(z-b)**2<.16**2 for a,b in centers):continue
        centers.append((float(x),float(z)))
        y=ground(x,z)+.0015
        size=float(rng.uniform(.88,1.08))
        bay=shore(x,z)[1]
        # A small number of slightly longer leaves sit at the meadow edge,
        # while the foreground and platform borders remain closely cropped.
        edge_tall=(len(centers)%31==0 and 4.4<bay<6.0 and abs(x)>6.0)
        if edge_tall:taller_edge_clumps+=1
        turn=float(rng.uniform(0,math.tau))
        n=int(rng.integers(3,5))
        path=batch_path(x,z,'Low fine meadow blades')
        for j in range(n):
            # Unequal leaning angles prevent the old starburst silhouette.
            a=turn+float(rng.uniform(-1.15,1.15))+j*.83
            r=float(rng.uniform(.004,.023))*size
            base=[x+r*math.cos(a),y,z+r*math.sin(a)]
            rise=float(rng.uniform(.055,.132))*size
            if edge_tall:rise=float(rng.uniform(.137,.170))
            ribbon(path,base,a,float(rng.uniform(.055,.115))*size,
                   rise,float(rng.uniform(.0035,.0065))*size,pale=(j%5==0))
            blade_count+=1
        bounds[0]=min(bounds[0],x);bounds[1]=min(bounds[1],z)
        bounds[2]=max(bounds[2],x);bounds[3]=max(bounds[3],z)

    assert len(centers)==450, f'Insufficient valid grassland positions: {len(centers)}'

    broad_centers=[]
    tries=0
    while len(broad_centers)<55 and tries<10000:
        tries+=1
        px,pz=palms[int(rng.integers(len(palms)))]
        a=float(rng.uniform(0,math.tau));r=float(rng.uniform(.65,2.25))
        x,z=px+r*math.cos(a),pz+r*math.sin(a)
        if not allowed(x,z,.45):continue
        if any((x-a)**2+(z-b)**2<.22**2 for a,b in broad_centers):continue
        if any((x-a)**2+(z-b)**2<.105**2 for a,b in centers):continue
        broad_centers.append((float(x),float(z)))
        y=ground(x,z)+.0015
        path=batch_path(x,z,'Low creeping groundcover')
        spin=float(rng.uniform(0,math.tau))
        for j in range(4):
            angle=spin+j*math.tau/4+float(rng.uniform(-.25,.25))
            ribbon(path,[x,y,z],angle,float(rng.uniform(.055,.105)),
                   float(rng.uniform(.026,.065)),float(rng.uniform(.009,.018)),broad=True)
            broad_leaf_count+=1
        bounds[0]=min(bounds[0],x);bounds[1]=min(bounds[1],z)
        bounds[2]=max(bounds[2],x);bounds[3]=max(bounds[3],z)

    assert len(broad_centers)==55, f'Insufficient broadleaf positions: {len(broad_centers)}'
    tris=sum(len(tt) for p,mats in api['G'].items() if p.startswith(GROUP+'/')
             for tt in mats.values())
    assert tris<20000, f'Grass detail budget exceeded: {tris}'
    return {'group':GROUP,'grass_clumps':len(centers),'broadleaf_clumps':len(broad_centers),
            'total_clumps':len(centers)+len(broad_centers),'grass_blades':blade_count,
            'broad_leaves':broad_leaf_count,'geometry_triangles':tris,
            'spatial_batches':len([p for p in api['G'] if p.startswith(GROUP+'/')]),
            'root_xz_bounds_m':[[round(bounds[0],3),round(bounds[1],3)],
                                [round(bounds[2],3),round(bounds[3],3)]],
            'max_leaf_height_m':round(leaf_max,3),
            'median_leaf_height_m':round(float(np.median(leaf_heights)),3),
            'leaf_height_p90_m':round(float(np.percentile(leaf_heights,90)),3),
            'taller_edge_clumps':taller_edge_clumps,
            'geometry':'low fine three-segment V-fold blades with lawn-coloured roots and small creeping leaves; no billboards',
            'placement_checks':'all roots on dry grassland beyond the 3.85m beach apron; store, raised terrace, both side stairs, beach furniture and palm trunks excluded',
            'seed':73129}
