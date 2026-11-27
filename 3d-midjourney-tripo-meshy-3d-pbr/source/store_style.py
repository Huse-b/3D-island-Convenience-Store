"""Hawaiian half-open lanai architecture for the beachside drinks store.

Coordinates remain glTF Y-up, with the open storefront facing +Z.
The original island and exterior interactive equipment retain their locations.
"""
import numpy as np


def linear_color(value):
    rgb = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]


def add_store_geometry(api):
    """Add a palm-shingle roof and an open timber-and-bamboo Hawaiian lanai."""
    topface, box, rod = api['topface'], api['box'], api['rod']
    face, sphere = api['face'], api['sphere']
    api['MATERIALS'].update({
        'Island / palm roof straw': ('9c8965', .98),
        'Island / palm roof honey': ('a18d69', .98),
        'Island / palm roof weathered': ('94815f', .99),
        'Island / roof underlay': ('756b50', 1.0),
        'Island / structural teak': ('8e704d', .9),
        'Island / teak cut ends': ('a08056', .93),
        'Island / bamboo ceiling': ('d0c2a0', .98),
        'Island / bamboo slats': ('c3b28e', .97),
        'Island / brass fixings': ('8d815b', .74),
        'Island / honey deck': ('b29365', .93),
        'Island / deck alternate': ('a78a5f', .94),
        'Island / woven bamboo': ('c7ae7e', .96),
        'Island / rattan weave shadow': ('9b825a', .96),
        'Island / sign mahogany': ('70503a', .95),
        'Island / carved ivory lettering': ('f4e1ad', .93),
        'Island / hibiscus coral': ('da7967', .94),
        'Island / hibiscus gold': ('e8bc65', .94),
    })
    group = '21_Island_Architecture'
    roof = group + '/Island_Roof'
    # A low, broad hipped roof gives the shop a tropical pavilion silhouette.
    # Front is +Z; ridge runs along X with tapered hips at either end.
    a = np.array([-4.60, 3.48, .87])
    b = np.array([4.60, 3.48, .87])
    c = np.array([4.60, 3.48, -6.55])
    d = np.array([-4.60, 3.48, -6.55])
    e = np.array([-2.35, 4.85, -2.84])
    f = np.array([2.35, 4.85, -2.84])
    faces = ((a, b, e, f, 28), (d, c, e, f, 28),
             (b, c, f, f, 22), (d, a, e, e, 22))
    shades = ('Island / palm roof straw', 'Island / palm roof honey',
              'Island / palm roof weathered')
    for fi, (left, right, up_left, up_right, columns) in enumerate(faces):
        def point(u, t):
            return (left * (1 - u) + right * u) * (1 - t) + (up_left * (1 - u) + up_right * u) * t
        topface(roof + '/Continuous waterproof underlay',
                [left, right, up_right, up_left], 'Island / roof underlay')
        # Staggered, overlapping strips read as handlaid palm shingles, rather
        # than a single shiny roof plane. Each face shares one compact mesh.
        for row in range(13):
            t0 = row / 13
            t1 = min(1., (row + 1.12) / 13)
            segments = max(6, round(columns * (1 - .22 * t0)))
            shift = .5 if row % 2 else 0.
            cuts = [0.] + [(i + shift) / segments for i in range(1, segments)
                           if (i + shift) / segments < 1.] + [1.]
            for col, (u0, u1) in enumerate(zip(cuts, cuts[1:])):
                gap = min(.0014, (u1 - u0) * .035)
                u0 += gap if col else 0.
                u1 -= gap if col < len(cuts) - 2 else 0.
                lift = np.array([0., .017 + .004 * (1 - t0), 0.])
                p = [point(u0, t0) + lift, point(u1, t0) + lift,
                     point(u1, t1) + lift, point(u0, t1) + lift]
                shade = shades[1 if (row * 11 + col * 3 + fi) % 17 == 0
                               else 2 if (row * 5 + col + fi * 3) % 13 == 0 else 0]
                topface(roof + '/Coursed natural palm shingles', p, shade)
    # Timber ridge and hip battens protect the palm roof edges.
    rod(roof + '/Teak ridge cap', e + [0, .058, 0], f + [0, .058, 0],
        .062, 'Island / structural teak', 8)
    for corner, peak in ((a, e), (b, f), (c, f), (d, e)):
        rod(roof + '/Timber hip caps', corner + [0, .035, 0], peak + [0, .035, 0],
            .035, 'Island / teak cut ends', 6)
    # Broad, matte fascia frames the natural roof and conceals its thin edges.
    for z in (.85, -6.53):
        box(roof + '/Deep teak eaves', [0, 3.435, z], [9.22, .14, .12],
            'Island / structural teak')
    for x in (-4.58, 4.58):
        box(roof + '/Deep teak eaves', [x, 3.435, -2.84], [.12, .14, 7.42],
            'Island / structural teak')
    # Interior ceiling sits above the broad diffuser lights. It belongs to the
    # roof group so revealing the shop also removes the new bamboo ceiling.
    box(roof + '/Matte pale bamboo ceiling', [0, 3.36, -2.97], [7.75, .065, 5.85],
        'Island / bamboo ceiling')
    for i in range(40):
        x = -3.81 + i * .195
        box(roof + '/Fine bamboo ceiling joints', [x, 3.325, -2.97],
            [.009, .009, 5.84], 'Island / bamboo slats')
    for z in (-.10, -2.97, -5.84):
        box(roof + '/Exposed ceiling beams', [0, 3.285, z], [7.84, .085, .11],
            'Island / structural teak')
    # Slim veranda columns align with the outer storefront piers. Keeping
    # them inset avoids the vending-machine controls and the umbrella rack.
    for x in (-3.88, 3.88):
        box(group + '/Veranda timber columns', [x, 1.70, .72], [.145, 3.34, .145],
            'Island / structural teak')
        box(group + '/Column feet', [x, .095, .72], [.19, .13, .19],
            'Island / teak cut ends')
        box(group + '/Column capitals', [x, 3.325, .72], [.26, .11, .24],
            'Island / teak cut ends')
    box(roof + '/Front veranda crossbeam', [0, 3.405, .72], [8.03, .13, .15],
        'Island / structural teak')
    # Repeated short rafters read from street-level, while leaving the entire
    # door and sign unobstructed. All rafters share a single generated mesh.
    for x in np.linspace(-4.28, 4.28, 20):
        box(roof + '/Exposed eave rafters', [float(x), 3.35, .38],
            [.065, .075, .96], 'Island / teak cut ends')
    # The original glass enclosure and tall side walls are removed below.
    # This deck, sparse posts and waist-height rattan panels define an open lanai.
    for i, x in enumerate(np.linspace(-3.77, 3.77, 40)):
        box(group + '/Hawaiian teak deck planks', [float(x), .108, -2.98],
            [.183, .016, 5.83], 'Island / deck alternate' if i % 5 == 0 else 'Island / honey deck')
    for x in (-3.91, 3.91):
        for z in (-2.50, -5.82):
            box(group + '/Open lanai structural posts', [x, 1.755, z],
                [.14, 3.25, .14], 'Island / structural teak')
            box(group + '/Lanai post capitals', [x, 3.29, z],
                [.24, .12, .24], 'Island / teak cut ends')
        # Rattan wainscot ends short of the front, leaving the store entry open.
        box(group + '/Waist high bamboo half walls', [x, .58, -3.10],
            [.07, .91, 5.05], 'Island / woven bamboo')
        for y in (.17, 1.06):
            box(group + '/Bamboo half wall rails', [x, y, -3.10],
                [.115, .085, 5.17], 'Island / structural teak')
        for z in np.linspace(-5.56, -.64, 55):
            box(group + '/Rattan vertical weave', [x + (-.042 if x < 0 else .042), .61, float(z)],
                [.012, .80, .013], 'Island / rattan weave shadow')
        for y in np.linspace(.25, .96, 7):
            box(group + '/Rattan horizontal weave', [x + (-.049 if x < 0 else .049), float(y), -3.10],
                [.012, .014, 4.98], 'Island / rattan weave shadow')
        box(roof + '/Open side upper beam', [x, 3.30, -2.55],
            [.14, .13, 6.20], 'Island / structural teak')
        # Short knee braces keep both elevations visibly open above the rail.
        for z, direction in ((-.65, -1), (-5.53, 1)):
            rod(roof + '/Open timber knee braces', [x, 2.72, z],
                [x, 3.25, z + direction * .60], .045, 'Island / teak cut ends', 6)
    # Rear-wall joinery forms a quiet backdrop for drinks shelves.
    for x in (-3.83, -.05, 3.83):
        box(group + '/Rear wall timber uprights', [x, 1.72, -5.875],
            [.085, 3.17, .05], 'Island / structural teak')
    for y in (.24, 3.23):
        box(group + '/Rear wall bamboo rails', [0, y, -5.875],
            [7.75, .075, .055], 'Island / structural teak')
    # A hanging, carved wooden ALOHA plaque replaces the urban illuminated sign.
    # A small clear lower strip is available for the viewer's drinks/bar subtitle.
    sign_center = np.array([0., 2.98, .84])
    outline = [(-2.43, 0.), (-2.22, -.30), (2.22, -.30),
               (2.43, 0.), (2.22, .30), (-2.22, .30)]
    front = [sign_center + [x, y, .06] for x, y in outline]
    back = [sign_center + [x, y, -.06] for x, y in outline]
    face(group + '/Aloha sign face', front, 'Island / sign mahogany')
    face(group + '/Aloha sign back', back[::-1], 'Island / sign mahogany')
    for i in range(len(front)):
        j = (i + 1) % len(front)
        face(group + '/Aloha sign edge', [front[i], back[i], back[j], front[j]],
             'Island / teak cut ends')
    for x in (-1.99, 1.99):
        rod(group + '/Sign hanging ropes', [x, 3.27, .84], [x, 3.41, .72],
            .018, 'Island / brass fixings', 7)
    glyphs = {
        'A': [[(0, 0), (.5, 1), (1, 0)], [(.23, .42), (.77, .42)]],
        'L': [[(0, 1), (0, 0), (1, 0)]],
        'O': [[(.5 + .5 * np.cos(a), .5 + .5 * np.sin(a))
               for a in np.linspace(0, np.pi * 2, 17)]],
        'H': [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, .49), (1, .49)]],
    }
    for i, character in enumerate('ALOHA'):
        x0 = -1.27 + i * .54
        for stroke in glyphs[character]:
            for a, b in zip(stroke, stroke[1:]):
                rod(group + '/Carved ALOHA letters',
                    [x0 + a[0] * .37, 2.91 + a[1] * .29, .918],
                    [x0 + b[0] * .37, 2.91 + b[1] * .29, .918],
                    .017, 'Island / carved ivory lettering', 6)
    # Stylised hibiscus rosettes are carved into both ends of the plaque.
    for x, mat in ((-1.83, 'Island / hibiscus coral'), (1.83, 'Island / hibiscus gold')):
        for i in range(5):
            a = i / 5 * np.pi * 2
            sphere(group + '/Hibiscus plaque carving',
                   [x + .076 * np.cos(a), 2.98 + .076 * np.sin(a), .923],
                   [.062, .062, .013], mat, 8, 4)
        sphere(group + '/Hibiscus carving centre', [x, 2.98, .941],
               [.031, .031, .013], 'Island / carved ivory lettering', 8, 4)
    return {
        'style': 'Hawaiian half-open lanai drinks store with palm shingles, teak posts and rattan half walls',
        'structure': 'Front fully open between slim veranda columns; side elevations open above 1.1 m rattan rails; rear wall retained',
        'front_clear_opening_m': 7.60,
        'side_half_wall_height_m': 1.10,
        'entry_clear_zone_xz': [[-1.85, -.3], [.35, .8]],
        'sign': {'text': 'ALOHA', 'face_path': group + '/Aloha sign face',
                 'center_xyz': [0, 2.98, .90], 'face_size_xy_m': [4.86, .60],
                 'subtitle_clear_rect_xyz': [[-1.25, 2.74, .921], [1.25, 2.84, .921]]},
        'roof_group': 'Island_Roof',
        'roof_height_range_m': [3.435, 4.97],
        'roof_eave_xz_bounds': [[-4.6, -6.55], [4.6, .87]],
        'ceiling_y_m': 3.36,
        'veranda_columns_xz': [[-3.88, .72], [3.88, .72]],
    }


def restyle_store(doc):
    """Detach the old glazed enclosure, leaving a back wall and floor anchors."""
    materials = doc['materials']
    source_names = {i: material.get('name', '') for i, material in enumerate(materials)}
    variants = {}

    def finish(name, color, rough=.9, metallic=0.):
        key = (name, color, rough, metallic)
        if key not in variants:
            variants[key] = len(materials)
            materials.append({'name': name, 'pbrMetallicRoughness': {
                'baseColorFactor': linear_color(color) + [1],
                'roughnessFactor': rough, 'metallicFactor': metallic}})
        return variants[key]

    seafoam = finish('Island / matte seafoam facade', 'bacdb6', .96)
    plaster = finish('Island / warm plaster piers', 'd8ccb0', .95)
    teak = finish('Island / oiled teak joinery', '9a7851', .8)
    lagoon = finish('Island / deep lagoon fascia', '365b51', .9)
    dark_teak = finish('Island / dark teak trim', '755d42', .88)
    roof_count = 0
    changed_primitives = 0
    removed_architecture = []
    paths = {i: n.get('extras', {}).get('assetPath', '') for i, n in enumerate(doc['nodes'])}
    for node in doc['nodes']:
        path = node.get('extras', {}).get('assetPath', '')
        if path == '01_Shell':
            keep = {'01_Shell/Floor_Platform', '01_Shell/Interior_Tile', '01_Shell/Walls'}
            node['children'] = [i for i in node.get('children', []) if paths[i] in keep]
        elif path == '01_Shell/Walls':
            node['children'] = [i for i in node.get('children', []) if paths[i] == '01_Shell/Walls/Back']
        elif path in ('02_Sliding_Doors', '03_Glazing', '04_Neon_Sign'):
            removed_architecture.append(path)
            node['children'] = []
            node.pop('mesh', None)
            node.setdefault('extras', {})['hawaiianOpenLanaiAnchor'] = True
    for node in doc['nodes']:
        path = node.get('extras', {}).get('assetPath', '')
        if path == '01_Shell/Roof':
            roof_count = len(node.get('children', []))
            node['children'] = []
            node.pop('mesh', None)
        if 'mesh' not in node:
            continue
        primitives = doc['meshes'][node['mesh']]['primitives']
        for primitive in primitives:
            original = source_names.get(primitive.get('material'), '')
            replacement = None
            if path.startswith('01_Shell/') and not path.startswith('01_Shell/Roof/'):
                if original == 'facade':
                    replacement = plaster if 'Front_Corner_Piers' in path else seafoam
                elif original == 'navy':
                    replacement = lagoon
                elif original in ('trim', 'frame'):
                    replacement = teak
                elif original == 'dark':
                    replacement = dark_teak
            elif path.startswith(('02_Sliding_Doors/', '03_Glazing/')):
                if original == 'frame':
                    replacement = teak
            elif path.startswith('04_Neon_Sign/'):
                if original == 'dark':
                    replacement = lagoon
                elif original in ('frame', 'trim'):
                    replacement = dark_teak
            if replacement is not None:
                primitive['material'] = replacement
                changed_primitives += 1
    return {
        'detached_original_roof_children': roof_count,
        'architectural_primitives_restyled': changed_primitives,
        'material_variants_added': len(variants),
        'interactive_store_coordinates_preserved': True,
        'removed_enclosure_groups': removed_architecture,
        'old_side_walls_and_front_fascia_removed': True,
        'front_open_ratio': .95,
        'half_open_lanai': True,
        'unchanged_materials': ['tile', 'white', 'cream', 'warm', 'grocery labels'],
    }
