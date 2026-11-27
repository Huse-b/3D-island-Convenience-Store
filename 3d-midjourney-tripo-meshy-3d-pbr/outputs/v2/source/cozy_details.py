"""Refined cozy convenience-store fixtures, meters and Z-up.

Furniture is fixed to the left side so the entrance-to-shelves walking line
around x=-.75 remains unobstructed. All objects belong to one optional group.
"""
from math import sin, cos, pi, sqrt
import random

GROUP = '13 Cozy Details/'


def lathe(s, path, xy, profile, mat, sides=20):
    """Revolve a closed or open radial cross-section [(height, radius), ...]."""
    x,y=xy
    for (z0,r0),(z1,r1) in zip(profile,profile[1:]):
        for i in range(sides):
            t0,t1=2*pi*i/sides,2*pi*(i+1)/sides
            p0=(x+r0*cos(t0),y+r0*sin(t0),z0)
            p1=(x+r0*cos(t1),y+r0*sin(t1),z0)
            p2=(x+r1*cos(t1),y+r1*sin(t1),z1)
            p3=(x+r1*cos(t0),y+r1*sin(t0),z1)
            if r0==0:
                s.face(path,(p0,p2,p3),mat)
            elif r1==0:
                s.face(path,(p0,p1,p2),mat)
            else:
                s.face(path,(p0,p1,p2,p3),mat)


def torus(s, path, center, major, tube, mat, n=20, m=6, plane='xy', start=0, sweep=2*pi):
    """Swept circular tube, primarily for rounded furniture and cup handles."""
    x,y,z=center
    def p(i,j):
        a=start+sweep*i/n; b=2*pi*j/m
        r=major+tube*cos(b)
        if plane=='xz':return (x+r*cos(a),y+tube*sin(b),z+r*sin(a))
        return (x+r*cos(a),y+r*sin(a),z+tube*sin(b))
    for i in range(n):
        for j in range(m):
            # Positive tube sweep has outward winding in XY.
            pts=(p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1))
            s.face(path,pts if plane=='xy' else pts[::-1],mat)


def leaf(s,path,a,b,width,mat='leaf'):
    """A curved, ridged lanceolate leaf with two physical surfaces."""
    ax,ay,az=a; bx,by,bz=b
    dx,dy=bx-ax,by-ay
    inv=1/max(sqrt(dx*dx+dy*dy),1e-5)
    nx,ny=-dy*inv,dx*inv
    rings=[]
    for i in range(5):
        t=i/4
        spread=sin(pi*t)**.85*width
        curve=sin(pi*t)*width*.48
        x,y,z=ax+dx*t,ay+dy*t,az+(bz-az)*t+curve
        rings.append(((x-nx*spread,y-ny*spread,z-.012*sin(pi*t)),
                      (x,y,z+.012*sin(pi*t)),
                      (x+nx*spread,y+ny*spread,z-.012*sin(pi*t))))
    for i in range(4):
        for j in range(2):
            q=(rings[i][j],rings[i+1][j],rings[i+1][j+1],rings[i][j+1])
            s.face(path,q,mat)
            s.face(path,tuple((p[0],p[1],p[2]-.0015) for p in q[::-1]),'green')


def plant(s, name, x,y,z,scale=1,seed=0):
    root=GROUP+'Plants/'+name
    def h(v):return z+v*scale
    lathe(s,root+'/Glazed Ceramic Pot',(x,y),
          ((h(.0),0),(h(.0),.112*scale),(h(.025),.122*scale),
           (h(.193),.147*scale),(h(.22),.142*scale),(h(.224),.130*scale),
           (h(.20),.128*scale),(h(.04),.100*scale)), 'ceramic',12)
    s.cyl(root+'/Soil',(x,y,h(.196)),.125*scale,.008*scale,'soil',sides=12)
    torus(s,root+'/Pot Lip',(x,y,h(.218)),.137*scale,.008*scale,'ceramic',12,5)
    rng=random.Random(seed)
    for i in range(8):
        a=i*2*pi/8+rng.uniform(-.22,.22)
        l=rng.uniform(.17,.29)*scale
        sx,sy=x+cos(a)*.026*scale,y+sin(a)*.026*scale
        hx,hy=x+cos(a)*l*.47,y+sin(a)*l*.47
        hz=h(rng.uniform(.32,.46))
        tx,ty=x+cos(a)*l,y+sin(a)*l
        tz=hz+rng.uniform(.01,.10)*scale
        s.rod(root+'/Stems',(sx,sy,h(.197)),(hx,hy,hz),.006*scale,'leaf',sides=5)
        leaf(s,root+'/Leaves',(hx,hy,hz),(tx,ty,tz),.045*scale)
    for i in range(3):
        a=i*2*pi/3+.3
        s.cyl(root+'/Pebbles',(x+.081*scale*cos(a),y+.081*scale*sin(a),h(.204)),
              .013*scale,.009*scale,'cream',sides=7)


def mug(s, name,x,y,z,angle=0):
    root=GROUP+'Counter Objects/'+name
    profile=((z,0),(z,.030),(z+.008,.034),(z+.085,.041),
             (z+.096,.039),(z+.097,.0345),(z+.085,.034),
             (z+.015,.026),(z+.015,0))
    lathe(s,root+'/Hollow Ceramic',(x,y),profile,'ceramic',12)
    s.cyl(root+'/Coffee',(x,y,z+.077),.033,.002,'soil',sides=12)
    # Handle planes are vertical; locations stay on the counter footprint.
    torus(s,root+'/Handle',(x+.047,y,z+.054),.029,.007,'ceramic',n=10,m=5,plane='xz',
          start=-pi*.60,sweep=pi*1.20)
    lathe(s,root+'/Saucer',(x,y),((z-.009,0),(z-.009,.061),(z-.003,.064),
          (z+.002,.059),(z-.003,.045),(z-.004,0)),'ceramic',12)


def paneling(s):
    root=GROUP+'Wood Wainscot'
    # A low timber lining warms the left wall without covering windows or shelves.
    s.box(root+'/Left Base',(-3.817,2.97,.621),(.040,5.70,1.015),'oak')
    s.box(root+'/Left Skirting',(-3.783,2.97,.164),(.044,5.70,.084),'walnut')
    s.box(root+'/Left Top Rail',(-3.774,2.97,1.133),(.055,5.70,.041),'walnut')
    s.box(root+'/Left Brass Bead',(-3.743,2.97,1.115),(.009,5.70,.009),'brass')
    for i in range(13):
        yy=.20+i*.448
        s.box(root+'/Left Stiles',(-3.785,yy,.64),(.032,.028,.897),'walnut')
    # Back wainscot remains entirely behind the freestanding gondolas.
    s.box(root+'/Rear Base',(0,5.817,.60),(7.63,.033,.97),'oak')
    s.box(root+'/Rear Cap',(0,5.785,1.10),(7.65,.041,.038),'walnut')


def seating(s):
    root=GROUP+'Left Wall Counter'
    s.box(root+'/Timber Top',(-3.506,2.95,.965),(.594,1.88,.071),'oak')
    s.box(root+'/Rounded Front Lip',(-3.204,2.95,.950),(.026,1.90,.044),'walnut')
    s.box(root+'/Brass Edge',(-3.188,2.95,.958),(.009,1.91,.009),'brass')
    for yy in (2.18,3.72):
        s.rod(root+'/Brass Brackets',(-3.78,yy,.93),(-3.277,yy,.93),.013,'brass',sides=8)
        s.rod(root+'/Brass Brackets',(-3.77,yy,.61),(-3.277,yy,.93),.013,'brass',sides=8)
        s.box(root+'/Bracket Plate',(-3.774,yy,.790),(.020,.064,.352),'brass')
        for zz in (.67,.91):
            s.cyl(root+'/Fixing Screws',(-3.76,yy,zz),.006,.006,'steel',sides=8,axis='x')
    for i,yy in enumerate((2.38,3.34),1):
        p=GROUP+f'Stools/Stool {i:02}'
        xx=-2.87
        lathe(s,p+'/Shaped Walnut Seat',(xx,yy),
              ((.666,0),(.666,.200),(.676,.228),(.710,.232),(.721,.216),
               (.713,.165),(.710,0)),'walnut',16)
        for k in range(3):
            a=2*pi*k/3+.20
            lo=(xx+.225*cos(a),yy+.225*sin(a),.122)
            hi=(xx+.150*cos(a),yy+.150*sin(a),.676)
            s.rod(p+'/Tapered Look Legs',lo,hi,.020,'walnut',sides=6)
            s.cyl(p+'/Rubber Feet',(lo[0],lo[1],.121),.023,.023,'rubber',sides=6)
        torus(s,p+'/Brass Footrest',(xx,yy,.333),.194,.011,'brass',n=16,m=5)
    mug(s,'Mug and Saucer 01',-3.40,2.37,1.006)
    mug(s,'Mug and Saucer 02',-3.47,3.23,1.006)
    # Physical books: layered page blocks and stiff card covers.
    for i,(x,y,a,w,h) in enumerate(((-3.52,2.95,.12,.220,.300),(-3.50,2.968,-.08,.205,.280))):
        p=GROUP+f'Counter Objects/Magazine {i+1:02}'
        z=1.011+i*.018
        s.box(p+'/Page Block',(x,y,z),(w-.008,h-.010,.012),'paper',angle=a)
        s.box(p+'/Back Cover',(x,y,z-.007),(w,h,.002),'walnut',angle=a)
        s.box(p+'/Cover',(x,y,z+.007),(w,h,.002),'teal' if i else 'cream',angle=a)
        # Large geometric cover image, without illegible microtype.
        s.box(p+'/Cover Art',(x+.020,y+.035,z+.0085),(w*.54,h*.57,.001),'cream' if i else 'green',angle=a)
    plant(s,'Counter Herb',-3.53,3.66,1.005,.57,21)


def pendants(s):
    for i,y in enumerate((2.50,3.45),1):
        root=GROUP+f'Pendant Lamps/Lamp {i:02}'
        x=-3.20
        s.cyl(root+'/Ceiling Rose',(x,y,3.331),.073,.031,'brass',sides=12)
        s.rod(root+'/Cable',(x,y,3.31),(x,y,2.806),.006,'black',sides=6)
        # Open lampshade profile includes inner wall and a rolled lower edge.
        lathe(s,root+'/Linen Shade',(x,y),
              ((2.577,.211),(2.60,.229),(2.67,.223),(2.80,.080),
               (2.817,.061),(2.814,.054),(2.795,.071),(2.664,.213),
               (2.602,.218),(2.583,.204)),'linen',16)
        torus(s,root+'/Brass Shade Rim',(x,y,2.592),.218,.009,'brass',n=16,m=5)
        s.cyl(root+'/Warm Diffuser',(x,y,2.606),.191,.010,'warm',sides=16)
        lathe(s,root+'/Brass Top',(x,y),((2.802,.071),(2.836,.048),(2.848,0)),'brass',12)


def entrance(s):
    root=GROUP+'Entry Umbrella Stand'
    x,y=-2.27,-.56
    # Match exterior.py's sidewalk top. The basket sits on the pavement and
    # all folded tips rest on its weighted base, rather than floating above it.
    pavement_top, base_height = .029, .045
    base_top = pavement_top + base_height
    rack_z = lambda z: z - (.084 - base_height/2 - pavement_top)
    umbrella_z = lambda z: z - .16 + base_top
    s.cyl(root+'/Weighted Base',(x,y,pavement_top+base_height/2),.162,base_height,'walnut',sides=12)
    for z,r in ((.110,.157),(.235,.164),(.438,.175)):
        torus(s,root+'/Brass Rings',(x,y,rack_z(z)),r,.008,'brass',n=12,m=5)
    for i in range(10):
        a=2*pi*i/10
        s.rod(root+'/Brass Uprights',(x+.153*cos(a),y+.153*sin(a),rack_z(.102)),
              (x+.173*cos(a),y+.173*sin(a),rack_z(.442)),.006,'brass',sides=5)
    for i,(dx,dy,h,mat) in enumerate(((-.061,-.029,.77,'navy'),(.052,.054,.82,'teal'),(.027,-.066,.70,'cream'))):
        p=root+f'/Umbrella {i+1:02}'
        xx,yy=x+dx,y+dy
        profile=((.16,0),(.24,.042),(.54,.034),(.59,.016),(.605,.012))
        lathe(s,p+'/Folded Fabric',(xx,yy),tuple((umbrella_z(z),r) for z,r in profile),mat,8)
        # The continuous shaft is also present inside the folded fabric.
        s.rod(p+'/Shaft',(xx,yy,umbrella_z(.16)),(xx,yy,umbrella_z(h)),.006,'steel',sides=6)
        torus(s,p+'/Hook',(xx+.022,yy,umbrella_z(h)),.023,.008,'walnut',n=8,m=5,
              plane='xz',start=0,sweep=pi)
        s.rod(p+'/Grip',(xx+.045,yy,umbrella_z(h-.045)),(xx+.045,yy,umbrella_z(h)),.008,'walnut',sides=6)
    # Low welcome placard mounted on the side of the entry, not in the walkway.
    p=GROUP+'Entry Welcome Plaque'
    s.box(p+'/Walnut Backing',(-2.78,-.073,.78),(.46,.043,.30),'walnut')
    s.box(p+'/Brass Border',(-2.78,-.099,.78),(.423,.010,.265),'brass')
    s.box(p+'/Face',(-2.78,-.106,.78),(.396,.008,.238),'cream')
    # Three simple steam strokes above a cup mark: readable at normal distance.
    s.box(p+'/Cup Mark',(-2.78,-.112,.737),(.125,.006,.060),'teal')
    torus(s,p+'/Cup Handle',(-2.700,-.114,.737),.025,.006,'teal',n=10,m=5,plane='xz')
    for dx,dd in ((-.046,.012),(0,-.012),(.046,.012)):
        s.rod(p+'/Steam Marks',(-2.78+dx,-.114,.795),(-2.78+dx+dd,-.114,.839),.005,'teal',sides=5)
    plant(s,'Front Window Plant',3.18,.60,.102,1.35,8)


def build(s):
    paneling(s)
    seating(s)
    pendants(s)
    entrance(s)


# Lighting anchors are emitter centers, for area or point lights in the stage.
LIGHT_ANCHORS = ((-3.20,2.50,2.58),(-3.20,3.45,2.58))
COLLISION_FURNITURE = (
    {'name':'left wall counter','center':(-3.506,2.95,.965),'size':(.64,1.92,.09)},
    {'name':'stool 01','center':(-2.87,2.38,.42),'size':(.49,.49,.62)},
    {'name':'stool 02','center':(-2.87,3.34,.42),'size':(.49,.49,.62)},
    {'name':'front plant','center':(3.18,.60,.50),'size':(.85,.85,.90)},
)
