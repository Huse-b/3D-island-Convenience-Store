"""Exterior parts for Rain 24; meters, Z up, facade toward -Y."""

import math
import random


def build(s):
    b, c, r, f = s.box, s.cyl, s.rod, s.face

    def yz_face(path, y, x0, x1, z0, z1, material):
        f(path, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], material)

    def horiz(path, z, x0, x1, y0, y1, material):
        f(path, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], material)

    # Building envelope; roof can be hidden to inspect the floor layout.
    g = '01_Shell/'
    b(g+'Floor_Platform', (0, 3, -.02), (8, 6, .24), 'concrete')
    horiz(g+'Interior_Tile', .101, -3.86, 3.86, .03, 5.86, 'tile')
    b(g+'Walls/Back', (0, 5.92, 1.72), (8, .16, 3.24), 'facade')
    for x, side in ((-3.92, 'Left'), (3.92, 'Right')):
        b(g+'Walls/'+side, (x, 2.94, 1.72), (.16, 5.96, 3.24), 'facade')
        b(g+'Walls/'+side+'_Base', (x+(.045 if x>0 else -.045), 2.93, .22), (.10, 5.95, .24), 'trim')
        b(g+'Walls/'+side+'_Upper_Band', (x+(.09 if x>0 else -.09), 2.91, 2.71), (.035, 5.98, .07), 'navy')
    for x in (-3.89, 3.89):
        b(g+'Front_Corner_Piers', (x, .005, 1.46), (.22, .26, 2.72), 'facade')
        b(g+'Front_Pier_Bases', (x, -.051, .28), (.25, .18, .36), 'trim')
    b(g+'Front_Fascia', (0, -.015, 3.06), (8.04, .24, .72), 'navy')
    b(g+'Fascia_Upper_Reveal', (0, -.157, 3.395), (8.05, .045, .042), 'trim')
    b(g+'Fascia_Lower_Reveal', (0, -.172, 2.741), (8.1, .09, .072), 'frame')
    b(g+'Roof/Canopy_Slab', (0, 2.79, 3.47), (8.27, 6.46, .22), 'trim')
    b(g+'Roof/Parapet_Front', (0, -.432, 3.584), (8.30, .085, .132), 'navy')
    b(g+'Roof/Parapet_Back', (0, 6.011, 3.584), (8.30, .085, .132), 'navy')
    for x in (-4.105, 4.105):
        b(g+'Roof/Parapet_Sides', (x, 2.79, 3.584), (.085, 6.44, .132), 'navy')
    b(g+'Roof/Canopy_Underside', (0, -.26, 3.343), (8.22, .35, .045), 'dark')
    b(g+'Roof/Rooftop_Vent', (2.62, 4.38, 3.68), (.90, .76, .24), 'trim')
    b(g+'Roof/Vent_Cap', (2.62, 4.38, 3.814), (1.0, .85, .053), 'dark')
    for y in (1.0, 2.36, 3.72, 5.08):
        b(g+'Side_Panel_Seams', (4.004, y, 1.53), (.009, .014, 2.55), 'trim')
    b(g+'Service_Door/Frame', (4.013, 4.94, 1.21), (.052, 1.025, 2.22), 'frame')
    b(g+'Service_Door/Leaf', (4.047, 4.94, 1.21), (.032, .921, 2.107), 'trim')
    b(g+'Service_Door/Handle', (4.076, 4.615, 1.13), (.046, .13, .033), 'steel')
    b(g+'Wall_Exhaust/Plate', (4.018, 3.78, 2.38), (.045, .66, .37), 'trim')
    for i in range(6):
        b(g+'Wall_Exhaust/Louvers', (4.047, 3.78, 2.25+i*.05), (.026, .56, .017), 'dark')
    r(g+'Side_Drainpipe/Vertical', (4.042, 5.71, .21), (4.042, 5.71, 3.22), .036, 'frame', sides=8)
    r(g+'Side_Drainpipe/Elbow', (4.042, 5.71, .21), (4.18, 5.71, .08), .036, 'frame', sides=8)
    for z in (.43, 1.37, 2.31, 3.13):
        c(g+'Side_Drainpipe/Clips', (4.042, 5.71, z), .047, .038, 'trim', sides=8)

    # Fixed door hardware and two independent sliding assemblies.
    g = '02_Sliding_Doors/'
    b(g+'Fixed_Track/Head_Box', (-.75, .011, 2.589), (2.30, .195, .205), 'frame')
    b(g+'Fixed_Track/Bottom_Rail', (-.75, -.011, .119), (2.31, .16, .044), 'steel')
    b(g+'Fixed_Track/Header_Trim', (-.75, -.102, 2.626), (2.21, .027, .084), 'trim')
    b(g+'Fixed_Track/Motion_Sensor', (-.75, -.128, 2.562), (.235, .058, .063), 'black')
    for x in (-1.9, .4):
        b(g+'Fixed_Track/Jambs', (x, -.002, 1.34), (.065, .129, 2.47), 'frame')
    for side, l, rr, y, grab in (
        ('Leaf_L', -1.865, -.735, .010, -.836),
        ('Leaf_R', -.765, .365, -.037, -.664),
    ):
        p = g+side+'/'
        for x in (l+.025, rr-.025):
            b(p+'Frame', (x, y, 1.331), (.050, .077, 2.35), 'frame')
        for z, h in ((.203, .141), (2.472, .068)):
            b(p+'Frame', ((l+rr)*.5, y, z), (rr-l, .077, h), 'frame')
        yz_face(p+'Glass', y-.009, l+.046, rr-.046, .269, 2.443, 'glass')
        b(p+'Grip', (grab, y-.06, 1.24), (.034, .041, .28), 'steel')
        for z in (1.125, 1.352):
            b(p+'Grip', (grab, y-.035, z), (.035, .07, .036), 'steel')
        for i in range(12):
            x = l+.11+i*.083
            yz_face(p+'Safety_Band', y-.013, x, x+.033, 1.025, 1.047, 'window_print')
    b(g+'Entry_Mat', (-.75, .57, .107), (2.24, .81, .012), 'dark')

    # Muted glass streaks and window graphics remain independent of the glass.
    rng = random.Random(1947)
    g = '03_Glazing/'
    for bay, l, rr, mull in (
        ('Bay_L', -3.78, -1.9, (-2.79,)),
        ('Bay_R', .4, 3.78, (1.53, 2.67)),
    ):
        p = g+bay+'/'
        b(p+'Sill', ((l+rr)*.5, -.052, .112), (rr-l, .165, .075), 'frame')
        b(p+'Frame', ((l+rr)*.5, -.010, 2.669), (rr-l, .11, .064), 'frame')
        b(p+'Frame', ((l+rr)*.5, -.010, 2.316), (rr-l, .093, .037), 'frame')
        for x in (l+.029, *mull, rr-.029):
            b(p+'Frame', (x, -.019, 1.391), (.055, .11, 2.55), 'frame')
        cuts = (l+.053, *mull, rr-.053)
        for i, (a, bb) in enumerate(zip(cuts, cuts[1:]), 1):
            yz_face(p+f'Pane_{i:02}', -.031, a+.025, bb-.025, .15, 2.643, 'glass')
            for _ in range(13):
                x = rng.uniform(a+.068, bb-.068)
                zz = rng.uniform(.56, 2.60)
                h = rng.uniform(.048, .41)
                w = rng.uniform(.0012, .0044)
                drift = rng.uniform(-.008, .007)
                f(p+'Water_Trails', [(x+drift, -.034, zz-h), (x+drift+w, -.034, zz-h), (x+w*1.9, -.034, zz), (x, -.034, zz)], 'glass_mark')
            for j in range(9):
                x = a+.06 + j*(bb-a-.12)/9
                yz_face(p+'Safety_Dots', -.036, x, x+.024, 1.002, 1.024, 'window_print')
        yz_face(p+'Lower_Frost_Band', -.033, l+.065, rr-.065, .176, .253, 'window_print')

    # Custom single-stroke sign: cyan rain mark, coral wordmark, cyan digits.
    g = '04_Neon_Sign/'
    b(g+'Enclosure', (-.04, -.204, 3.063), (6.10, .15, .53), 'dark')
    b(g+'Mount_Brackets', (-2.63, -.136, 3.065), (.18, .21, .29), 'trim')
    b(g+'Mount_Brackets', (2.55, -.136, 3.065), (.18, .21, .29), 'trim')
    for z in (2.817, 3.308):
        b(g+'Body_Reveal', (-.04, -.286, z), (6.09, .026, .021), 'frame')
    for x in (-2.79, 2.71):
        b(g+'End_Glint', (x, -.296, 3.065), (.09, .018, .165), 'cyan')

    def stroke(path, x, z, w, h, sets, material, radius):
        for pts in sets:
            for aa, bb in zip(pts, pts[1:]):
                r(path, (x+w*aa[0], -.302, z+h*aa[1]), (x+w*bb[0], -.302, z+h*bb[1]), radius, material, sides=3)

    droplet = [[(.50, 1), (.00, .28), (.20, .025), (.80, .025), (1, .28), (.50, 1)], [(.50, .45), (.50, .20)]]
    stroke(g+'Cyan_Droplet', -2.16, 2.922, .266, .302, droplet, 'cyan', .019)
    glyph = {
        'R': [[(0, 0), (0, 1), (1, 1), (1, .53), (0, .53)], [(.5, .53), (1, 0)]],
        'A': [[(0, 0), (.50, 1), (1, 0)], [(.22, .43), (.78, .43)]],
        'I': [[(.49, 0), (.49, 1)], [(0, 0), (1, 0)], [(0, 1), (1, 1)]],
        'N': [[(0, 0), (0, 1), (1, 0), (1, 1)]],
        '2': [[(0, 1), (1, 1), (1, .55), (0, 0), (1, 0)]],
        '4': [[(0, 1), (0, .40), (1, .40)], [(.76, 1), (.76, 0)]],
    }
    for i, letter in enumerate('RAIN'):
        stroke(g+'Coral_Wordmark', -1.55+i*.54, 2.925, .375, .286, glyph[letter], 'coral', .016)
    for i, letter in enumerate('24'):
        stroke(g+'Cyan_Digits', .96+i*.49, 2.925, .345, .286, glyph[letter], 'cyan', .016)

    # Street and puddles: actual mask geometry with separate materials.
    g = '05_Pavement/'
    b(g+'Sidewalk/Slab', (0, -1.235, -.084), (18.6, 2.52, .226), 'concrete')
    b(g+'Road/Asphalt_Slab', (0, -6.53, -.195), (18.6, 8.19, .19), 'asphalt')
    b(g+'Sidewalk/Curb', (0, -2.448, -.039), (18.62, .16, .153), 'curb')
    b(g+'Sidewalk/Entry_Threshold', (-.75, -.16, .053), (2.36, .34, .095), 'curb')
    for i, x in enumerate((-8.6, -7.1, -5.6, -4.1, -2.6, -1.1, .40, 1.9, 3.4, 4.9, 6.4, 7.9)):
        horiz(g+'Sidewalk/Expansion_Joints', .030, x, x+.011, -2.36, -.03, 'trim')
    for i in range(-3,4):
        yz = -7.03
        horiz(g+'Road/Lane_Marks', -.098, 2.75*i-.57, 2.75*i+.57, yz, yz+.066, 'paint')
    for x in (-3.82, 4.22):
        b(g+'Road/Drain_Castings', (x, -2.665, -.098), (.53, .295, .023), 'frame')
        for j in range(7):
            horiz(g+'Road/Drain_Slots', -.085, x-.22+j*.063, x-.192+j*.063, -2.771, -2.559, 'black')
    for i, (x, y, rx, ry) in enumerate((
        (-4.86, -3.45, 1.28, .45), (-2.06, -3.92, 1.32, .63), (.88, -3.27, 1.38, .32),
        (3.03, -4.55, 1.50, .71), (-.28, -5.73, 1.70, .61), (-3.84, -6.22, 1.38, .41),
        (5.20, -3.53, .93, .34), (5.38, -6.2, 1.27, .32), (2.43, -8.30, 1.30, .51),
        (-1.16, -8.29, 1.15, .53), (-6.25, -5.30, 1.08, .44), (-.90, -2.78, .58, .17),
    )):
        count = 13+i%4
        edge = []
        for j in range(count):
            theta = math.tau*j/count
            variation = rng.uniform(.72, 1.07)
            edge.append((x+math.cos(theta)*rx*variation, y+math.sin(theta)*ry*variation, -.096+i*.00005))
        mid = (x, y, edge[0][2])
        for j in range(count):
            f(g+f'Road/Puddle_{i+1:02}', [mid, edge[j], edge[(j+1)%count]], 'puddle')

    # Municipal arc-arm street lamp; lens is independently emissive.
    g = '06_Streetlight/'
    xx, yy = 7.10, -2.27
    b(g+'Footing/Pedestal', (xx, yy, .07), (.45, .42, .09), 'concrete')
    c(g+'Footing/Steel_Base', (xx, yy, .178), .137, .152, 'dark', sides=10)
    c(g+'Pole/Lower_Sleeve', (xx, yy, .429), .085, .373, 'frame', sides=10)
    c(g+'Pole/Mast', (xx, yy, 1.965), .048, 3.18, 'steel', sides=10)
    for a, bb in zip([(xx, yy, 3.52), (7.06, yy, 3.71), (6.92, yy, 3.83), (6.73, yy, 3.87)], [(7.06, yy, 3.71), (6.92, yy, 3.83), (6.73, yy, 3.87), (6.48, yy, 3.855)]):
        r(g+'Pole/Swept_Arm', a, bb, .041, 'steel', sides=8)
    b(g+'Head/Shell', (6.40, yy, 3.828), (.42, .22, .103), 'dark')
    b(g+'Head/Diffuser', (6.40, yy, 3.766), (.365, .166, .047), 'warm')
    b(g+'Pole/Access_Cover', (xx, yy-.045, .55), (.058, .025, .151), 'dark')
    for dx in (-.086, .086):
        for dy in (-.086, .086):
            c(g+'Footing/Anchor_Bolts', (xx+dx, yy+dy, .118), .016, .024, 'steel', sides=6)
