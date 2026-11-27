"""Editable reef fish, with portable glTF swimming and tail-fin animation."""
import math
from collections import Counter
import numpy as np

DURATION = 18.0
SAMPLES = 361
GROUP = '27_Marine_Life'
FISH = []
_ENVELOPE_DIRECTIONS = np.column_stack((np.cos(np.arange(8)*math.tau/8), np.sin(np.arange(8)*math.tau/8)))


def _floor_below(api, x, z, radius):
    # The shallow sand skirt rises above the flat lagoon floor. Check the
    # complete horizontal body envelope rather than only its centre point.
    return max(-.98, *(api['ground_height'](x+dx*radius, z+dz*radius)
                       for dx, dz in _ENVELOPE_DIRECTIONS))


def _path(spec, seconds):
    # Each fish follows its own irregular, smoothly joined waypoint path.
    # Periodic speed changes create short glides and quick turns without
    # stopping or making a visible jump when the portable GLB clip loops.
    cycle = 2 * math.pi * seconds / DURATION
    u = spec['phase'] + spec['direction'] * (
        seconds / DURATION
        + spec['pace_amp'] * math.sin(cycle + spec['pace_phase']) / (2 * math.pi)
        + .075 * math.sin(2 * cycle + spec['depth_phase']) / (4 * math.pi))
    knots = spec['knots']
    q = (u % 1.) * len(knots)
    k, t = int(q), q % 1.
    p0, p1, p2, p3 = (knots[(k + j) % len(knots)] for j in (-1, 0, 1, 2))
    a, b, c = -p0 + p2, 2*p0 - 5*p1 + 4*p2 - p3, -p0 + 3*p1 - 3*p2 + p3
    x, z = .5 * (2*p1 + a*t + b*t*t + c*t*t*t)
    dx, dz = .5 * (a + 2*b*t + 3*c*t*t) * spec['direction']
    y = spec['depth'] + spec['depth_amp'] * (
        .67 * math.sin(cycle + spec['depth_phase'])
        + .33 * math.sin(3 * cycle + spec['pace_phase']))
    yaw = math.atan2(-dz, dx)
    return [x, y, z], [0., math.sin(yaw / 2), 0., math.cos(yaw / 2)]


def _population(api, species):
    """Use a sparse seaward ring, with juveniles chiefly along side/rear shores."""
    rng = np.random.default_rng(867319)
    result = []
    # A circular island leaves a narrow crescent of front water. Use only
    # three adult paths there; the rest favour the broader side and rear
    # channels. Small fish stay out of the main front view almost entirely.
    plans = [('Front channel', si, False) for si in (0, 2, 4)]
    for zone, count in (('West shore', 4), ('East shore', 4), ('Rear shore', 13)):
        for i in range(count):
            plans.append((zone, (i * 2 + (0 if zone == 'West shore' else 1)) % 6, False))
    shore_counts = {'Front channel': 2, 'West shore': 7,
                    'East shore': 7, 'Rear shore': 12}
    for zone, count in shore_counts.items():
        for i in range(count):
            plans.append((zone, (6 + i) % 8, True))
    for index, (zone, si, small) in enumerate(plans):
        entry = species[si]
        scale = rng.uniform(.28, .47) if small else rng.uniform(.76, 1.02)
        if entry.get('streamer'):
            scale = min(scale, .90)
        length = .58 * entry['shape'][0] * scale
        height = .085 * entry['shape'][1] * scale
        # Keep even the idol's tall streamer and the tail above the lagoon
        # floor and below the water surface throughout its full path.
        top = height * (2.15 if entry.get('streamer') else 1.40)
        low_y = -.98 + height*1.2 + .025
        high_y = -.455 - top - .060
        depth_amp = rng.uniform(.008, .022) if small else rng.uniform(.006, .014)
        depth = rng.uniform(low_y + depth_amp, high_y - depth_amp)
        for attempt in range(1400):
            if zone == 'Front channel':
                angle = math.radians(rng.uniform(-9.0,9.0))
                radius = rng.uniform(13.85,15.1) if small else rng.uniform(14.15,15.1)
                center = np.array([math.sin(angle)*radius, 2+math.cos(angle)*radius])
                rx, rz = rng.uniform(.25, .58), rng.uniform(.18, .34)
            elif zone in ('West shore', 'East shore'):
                sign = -1 if zone == 'West shore' else 1
                lo,hi=(65.,120.) if small else (72.,108.)
                theta=math.radians(rng.uniform(lo,hi)*sign)
                radius=rng.uniform(13.35,14.3) if small else rng.uniform(13.95,14.65)
                center=np.array([math.sin(theta)*radius,2+math.cos(theta)*radius])
                rx,rz=(rng.uniform(.20,.42),rng.uniform(.22,.52)) if small else (rng.uniform(.20,.44),rng.uniform(.22,.48))
                angle=theta
            else:
                theta=math.radians(rng.uniform(115.,245.))
                radius=rng.uniform(13.30,14.55) if small else rng.uniform(13.8,15.0)
                center=np.array([math.sin(theta)*radius,2+math.cos(theta)*radius])
                rx,rz=(rng.uniform(.30,.76),rng.uniform(.16,.35)) if small else (rng.uniform(.40,.95),rng.uniform(.17,.38))
                angle=theta
            min_spacing = .65 if small else (1.75 if zone == 'Front channel' else .82)
            if any(np.linalg.norm(center - s['center']) < min_spacing for s in result):
                continue
            n = int(rng.integers(6, 10))
            angles = np.arange(n) * math.tau/n + rng.uniform(-.13, .13, n)
            radii = rng.uniform(.72, 1.16, n)
            local = np.column_stack((np.cos(angles)*rx*radii, np.sin(angles)*rz*radii))
            co, sn = math.cos(angle), math.sin(angle)
            knots = local @ np.array([[co, sn], [-sn, co]]) + center
            spec = {**entry, 'index':index, 'school':si+1, 'zone':zone,
                    'small':small, 'scale':scale, 'center':center, 'knots':knots,
                    'phase':rng.uniform(0, 1), 'direction':int(rng.choice((-1, 1))),
                    'pace_amp':rng.uniform(.16, .54), 'pace_phase':rng.uniform(0, math.tau),
                    'depth_phase':rng.uniform(0, math.tau), 'depth_amp':depth_amp,
                    'depth':depth, 'length':length, 'height':height,
                    'width':.085*entry['shape'][2]*scale, 'tail_anchor':-.41*length,
                    'tail_cycles':int(rng.integers(29, 58)), 'tail_phase':rng.uniform(0, math.tau)}
            valid = True
            for t in np.linspace(0, DURATION, 181):
                pos, _ = _path(spec, float(t))
                if (-api['land_distance'](pos[0], pos[2])-length*.65 < (.55 if small else .90)
                    or abs(pos[0])+length*.65 >= 14.45
                    or abs(pos[2]-2)+length*.65 >= 16.45
                    or pos[1]-height*1.2 < _floor_below(api,pos[0],pos[2],length*.65)+.018):
                    valid = False
                    break
            if valid:
                break
        else:
            raise AssertionError(('Cannot fit natural swimming path', zone, index))
        number = sum(s['kind'] == entry['kind'] for s in result) + 1
        spec['name'] = f'{entry["kind"]} {number:02}'
        result.append(spec)
    return result


def add_geometry(api):
    """Append dispersed reef fish and small shore fish; preserve other geometry."""
    global FISH
    FISH = []
    palette = api['MATERIALS']
    palette.update({
        # A restrained reef palette keeps the foreground legible under the
        # turquoise water. Species still differ through silhouette and bands.
        'Fish / sun yellow': ('78a8a3', .56),
        'Fish / yellow fin': ('5d8c91', .62),
        'Fish / lagoon blue': ('3f778d', .54),
        'Fish / blue fin': ('356377', .62),
        'Fish / silver blue': ('829da1', .48),
        'Fish / silver belly': ('aec5c1', .61),
        'Fish / charcoal markings': ('34515a', .63),
        'Fish / eye black': ('1d3439', .39),
        'Fish / eye ivory': ('c7d2c6', .55),
        'Fish / idol ivory': ('cbd3c8', .52),
        'Fish / idol black': ('33464b', .60),
        'Fish / parrot turquoise': ('4a9e9b', .49),
        'Fish / parrot green': ('6d9e78', .55),
        'Fish / parrot orange': ('b87965', .58),
        'Fish / clown orange': ('b87868', .52),
        'Fish / clown ivory': ('d9ddd2', .49),
        'Fish / clown black': ('405257', .58),
        'Fish / sergeant gold': ('819d79', .55),
        'Fish / sergeant stripe': ('4b6064', .61),
        'Shell / coral cream': ('e7d7b5', .84),
        'Shell / warm pink': ('d78b79', .77),
        'Shell / pale gold': ('c8b06e', .81),
        'Shell / ridge highlight': ('f0e4ca', .76),
    })
    sphere, face = api['sphere'], api['face']
    # Larger reef fish inhabit the open bay; little fish also explore all shores.
    species = [
        {'kind':'Yellow butterflyfish','body':'Fish / sun yellow','fin':'Fish / yellow fin','shape':(1.0,1.35,.78),'bands':2,'accent':'Fish / charcoal markings'},
        {'kind':'Blue tang','body':'Fish / lagoon blue','fin':'Fish / blue fin','shape':(1.0,.92,.83),'bands':0,'accent':'Fish / charcoal markings','tang':True},
        {'kind':'Moorish idol','body':'Fish / idol ivory','fin':'Fish / idol black','shape':(1.0,1.55,.69),'bands':4,'accent':'Fish / idol black','streamer':True},
        {'kind':'Parrotfish','body':'Fish / parrot turquoise','fin':'Fish / parrot green','shape':(1.12,1.0,.90),'bands':2,'accent':'Fish / parrot orange','beak':True},
        {'kind':'Clownfish','body':'Fish / clown orange','fin':'Fish / clown orange','shape':(1.0,.96,.91),'bands':3,'accent':'Fish / clown ivory','edged':True},
        {'kind':'Sergeant major','body':'Fish / silver blue','fin':'Fish / sergeant gold','shape':(1.0,1.0,.82),'bands':5,'accent':'Fish / sergeant stripe'},
    ]
    species.extend([
        {'kind':'Lagoon silverside','body':'Fish / silver blue','fin':'Fish / silver belly','shape':(1.15,.63,.65),'bands':0,'accent':'Fish / charcoal markings'},
        {'kind':'Blue chromis','body':'Fish / lagoon blue','fin':'Fish / blue fin','shape':(.92,.94,.78),'bands':0,'accent':'Fish / charcoal markings'},
    ])
    FISH = _population(api, species)
    minimum_clearance = float('inf')
    maximum_surface_y = -100.
    minimum_bottom_y = 100.
    minimum_floor_clearance = 100.
    for spec in FISH:
        school = spec
        length, height, width, scale = (spec[k] for k in ('length','height','width','scale'))
        p = GROUP + '/' + spec['name']
        body, fin = spec['body'], spec['fin']
        sphere(p + '/Rounded body', [0,0,0], [length*.43,height,width], body, 14, 8)
        sphere(p + '/Tapered snout', [length*.33,-height*.12,0], [length*.15,height*.55,width*.65], body, 8, 5)
        # A raised triangular dorsal fin and paired side fins give a legible silhouette.
        def solid_fin(path, points, thickness, material):
            points = np.asarray(points, float)
            offset = np.asarray(thickness, float) * .5
            a, b = points-offset, points+offset
            normal=np.cross(points[1]-points[0],points[2]-points[0])
            if np.dot(normal,offset)>0:
                face(path,a[::-1],material);face(path,b,material)
            else:
                face(path,a,material);face(path,b[::-1],material)
            for k in range(len(points)):
                j=(k+1)%len(points);quad=np.array([a[k],a[j],b[j],b[k]])
                outward=quad.mean(axis=0)-points.mean(axis=0)
                if np.dot(np.cross(quad[1]-quad[0],quad[2]-quad[0]),outward)<0:quad=quad[::-1]
                face(path,quad,material)
        solid_fin(p+'/Dorsal fin', [[-length*.27,height*.65,0],[-length*.05,height*1.37,0],[length*.25,height*.65,0]], [0,0,.018*scale], fin)
        solid_fin(p+'/Lower fin', [[-length*.23,-height*.55,0],[-length*.14,-height*1.15,0],[length*.15,-height*.70,0]], [0,0,.012*scale], fin)
        for side in (-1,1):
            solid_fin(p+'/Paired pectoral fins', [[length*.09,-.01*scale,side*width*.75],[-length*.08,-.025*scale,side*width*1.8],[-length*.14,.025*scale,side*width*.63]], [0,.011*scale,0],fin)
            sphere(p+'/Eye rims', [length*.29,height*.18,side*width*.73], [.027*scale,.027*scale,.013*scale], 'Fish / eye ivory',8,5)
            sphere(p+'/Black eyes', [length*.295,height*.18,side*width*.83], [.017*scale,.018*scale,.009*scale], 'Fish / eye black',8,5)
        # Species-specific side markings remain legible at miniature scale.
        if school.get('tang'):
            for side in (-1,1):
                sphere(p+'/Tang dark eye mask',[length*.23,.012*scale,side*width*.88],[length*.13,height*.72,.018*scale],school['accent'],10,6)
        elif school.get('beak'):
            sphere(p+'/Parrotfish orange beak',[length*.48,-height*.06,0],[length*.10,height*.38,width*.58],school['accent'],8,5)
            for side in (-1,1):sphere(p+'/Parrotfish cheek',[length*.20,-height*.08,side*width*.89],[.055*scale,.035*scale,.014*scale],school['accent'],8,5)
        if school.get('streamer'):
            solid_fin(p+'/Moorish idol streamer',[[length*.12,height*.70,0],[length*.43,height*2.15,0],[length*.28,height*.72,0]],[0,0,.014*scale],school['accent'])
        for band in range(school['bands']):
            x=-length*.20 + (band+1)*length*.40/(school['bands']+1)
            bandmat=school['accent']
            bandwidth=(.022 if school.get('edged') else .030)*scale
            for side in (-1,1):
                sphere(p+f'/Reef pattern {band+1:02}',[x,0,side*width*.78],
                       [bandwidth,height*.82,width*.19],bandmat,8,5)
                if school.get('edged'):
                    # Narrow dark edging separates the clownfish's pale bars.
                    for dx in (-bandwidth*1.18,bandwidth*1.18):
                        sphere(p+'/Clownfish bar edging',[x+dx,0,side*width*.79],
                               [bandwidth*.20,height*.84,width*.18],'Fish / clown black',8,5)
        if school.get('tang'):
            for side in (-1,1):
                sphere(p+'/Tang golden tail',[ -length*.39,0,side*width*.12],
                       [length*.08,height*.92,width*.48],'Fish / sergeant gold',8,5)
        # These fin vertices are local to their own pivot, placed in add_animation.
        solid_fin(p+'/Tail pivot/Forked tail',[[.025*scale,0,0],[-length*.20,height*.90,0],[-length*.16,0,0],[-length*.20,-height*.90,0]],[0,0,.018*scale],
                  'Fish / sergeant gold' if school.get('tang') else fin)
        for t in np.linspace(0,DURATION,721):
            pos,_=_path(spec,float(t))
            clearance=-api['land_distance'](pos[0],pos[2]) - length*.65
            minimum_clearance=min(minimum_clearance,clearance)
            assert clearance>(.54 if spec['small'] else .89),('Fish path intersects coast',spec['name'],pos,clearance)
            assert abs(pos[0])+length*.65<14.45 and abs(pos[2]-2)+length*.65<16.45
            floor_clearance=pos[1]-height*1.2-_floor_below(api,pos[0],pos[2],length*.65)
            minimum_floor_clearance=min(minimum_floor_clearance,floor_clearance)
            assert floor_clearance>.017
            maximum_surface_y=max(maximum_surface_y,pos[1]+height*(2.15 if spec.get('streamer') else 1.4))
            minimum_bottom_y=min(minimum_bottom_y,pos[1]-height*1.2)
    assert maximum_surface_y<-.455
    assert minimum_bottom_y>-.98
    return {'group':GROUP,'fish_count':len(FISH),'schools':len(species),
            'adult_fish_count':24,'small_fish_count':28,
            'distribution_zones':dict(Counter(s['zone'] for s in FISH)),
            'species_counts':dict(Counter(s['kind'] for s in FISH)),
            'length_range_m':[round(min(s['length'] for s in FISH),3),round(max(s['length'] for s in FISH),3)],
            'path_style':'independent irregular smooth waypoint loops with variable pace',
            'lowest_fish_bottom_y':round(minimum_bottom_y,3),
            'minimum_sand_or_basin_clearance_m':round(minimum_floor_clearance,3),
            'species':[s['kind'] for s in species],
            'loop_duration_seconds':DURATION,'shore_clearance_m':round(minimum_clearance,3),
            'highest_fish_surface_y':round(maximum_surface_y,3),'water_surface_y':-.455,
            'all_paths_submerged_and_clear_of_land':True}


def add_animation(doc, binary):
    """Attach a portable glTF animation with 18-second loops and individual tail beats."""
    if not FISH:
        raise RuntimeError('Call marine_life.add_geometry before add_animation')
    nodes = doc['nodes']
    paths = {n.get('extras',{}).get('assetPath'):i for i,n in enumerate(nodes)}
    binary = bytearray(binary)
    def accessor(values, kind, bounds=False):
        data=np.ascontiguousarray(values,dtype='<f4')
        binary.extend(b'\0'*(-len(binary)%4));offset=len(binary);binary.extend(data.tobytes())
        views=doc.setdefault('bufferViews',[]);views.append({'buffer':0,'byteOffset':offset,'byteLength':data.nbytes})
        result={'bufferView':len(views)-1,'componentType':5126,'count':len(data),'type':kind}
        if bounds:result.update(min=np.atleast_1d(data.min(axis=0)).tolist(),max=np.atleast_1d(data.max(axis=0)).tolist())
        accessors=doc.setdefault('accessors',[]);accessors.append(result);return len(accessors)-1
    times=np.linspace(0,DURATION,SAMPLES,dtype='<f4')
    input_id=accessor(times,'SCALAR',True)
    animation={'name':'Island reef fish / 18 second swimming loop','samplers':[],'channels':[],
               'extras':{'fish_count':len(FISH),'portable_animation':True,'duration_seconds':DURATION}}
    def track(node,kind,values):
        output=accessor(values,'VEC4' if kind=='rotation' else 'VEC3')
        index=len(animation['samplers'])
        animation['samplers'].append({'input':input_id,'output':output,'interpolation':'LINEAR'})
        animation['channels'].append({'sampler':index,'target':{'node':node,'path':kind}})
    for spec in FISH:
        path=GROUP+'/'+spec['name'];ni=paths[path];ti=paths[path+'/Tail pivot']
        positions=[];rotations=[];tails=[]
        previous=None
        for t in times:
            pos,quat=_path(spec,float(t))
            if previous is not None and np.dot(previous,quat)<0:quat=[-q for q in quat]
            previous=quat;positions.append(pos);rotations.append(quat)
            tail_cycles=spec['tail_cycles']
            angle=.32*math.sin(2*math.pi*tail_cycles*float(t)/DURATION+spec['tail_phase'])
            tails.append([0,math.sin(angle/2),0,math.cos(angle/2)])
        nodes[ni]['translation']=positions[0];nodes[ni]['rotation']=rotations[0]
        nodes[ni].setdefault('extras',{})['marineFish']={'species':spec['kind'],'school':spec['school'],'index':spec['index'],'small':spec['small'],'zone':spec['zone'],'length_m':round(spec['length'],3)}
        nodes[ti]['translation']=[spec['tail_anchor'],0,0];nodes[ti]['rotation']=tails[0]
        track(ni,'translation',positions);track(ni,'rotation',rotations);track(ti,'rotation',tails)
    doc.setdefault('animations',[]).append(animation)
    binary.extend(b'\0'*(-len(binary)%4));doc['buffers']=[{'byteLength':len(binary)}]
    report={'clip':animation['name'],'duration_seconds':DURATION,'fish_count':len(FISH),
            'animation_channels':len(animation['channels']),'tail_animation':True,'portable_gltf_animation':True}
    doc.setdefault('extras',{})['marine_life_animation']=report
    return report,binary
