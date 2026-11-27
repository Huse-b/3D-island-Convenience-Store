"""Build an editable tropical island around the unchanged interactive store.

Native coordinates are glTF Y-up, store facade +Z. No third-party assets.
"""
from pathlib import Path
from collections import defaultdict, Counter
import json, math, struct, copy
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[2]
OUT = HERE.parent if HERE.name=='source' else ROOT / 'outputs' / '海岛便利店'
SOURCE = HERE/'Rain24-Base.glb'
OUT.mkdir(parents=True, exist_ok=True)
TAU=math.tau
rng=np.random.default_rng(204)
ISLAND_SCALE=1.10
ISLAND_RX=10.4*ISLAND_SCALE
ISLAND_RZ=12.7*ISLAND_SCALE
ISLAND_CENTER_Z=2.0
ISLAND_RADIUS=12.65
OCEAN_RX=15.0
OCEAN_RZ=17.0
OCEAN_Y=-.455
OCEAN_BOTTOM_Y=-.98
OCEAN_SEGMENTS=160
OCEAN_CORNER_RADIUS=.65
BASE_RX=15.45
BASE_RZ=17.45
BASE_CORNER_RADIUS=1.10
BASE_TOP_Y=-.36
BASE_SHOULDER_Y=-.76
BASE_BEVEL_Y=-1.90
BASE_BOTTOM_Y=-2.12

MATERIALS={
 'Sand / warm ivory': ('e9d5a4',.96),
 'Sand / dune light': ('e4ce96',.96),
 'Sand / sun bleached': ('efddaf',.94),
 'Sand / wet shoreline': ('c7bb91',.74),
 'Sand / underwater': ('b8b58c',.91),
 'Grass / park meadow': ('639b4c',.9),
 'Grass / sunlit': ('82a950',.91),
 'Grass / island meadow': ('558d45',.96),
 'Grass / coastal meadow': ('64984b',.96),
 'Palm / trunk umber': ('967c55',.94),
 'Palm / trunk rings': ('b49a71',.92),
 'Palm / coconut': ('887951',.9),
 'Palm / crown': ('58813d',.87),
 'Palm / frond green': ('39783e',.9),
 'Palm / frond light': ('609240',.91),
 'Palm / frond shadow': ('2f6538',.9),
 'Wood / boardwalk honey': ('c59a67',.83),
 'Wood / boardwalk pale': ('d0a976',.87),
 'Wood / endgrain': ('a58158',.9),
 'Stone / limestone': ('c4c5b0',.91),
 'Stone / warm grey': ('b2b59d',.93),
 'Park / path sand': ('dac69a',.96),
 'Park / bench frame': ('446c60',.67),
 'Park / planter terracotta': ('bd815f',.92),
 'Flower / cream': ('f3e8bc',.91),
 'Flower / coral': ('ef9b7c',.89),
 'Shrub / deep green': ('4f8053',.93),
 'Shrub / lime green': ('80a55e',.91),
 'Ocean / clear turquoise': ('61afa9',.38),
 'Ocean / turquoise edge': ('499ca8',.72),
 'Base / pale seafoam rim': ('b8c9bb',.73),
 'Base / rim shaded edge': ('8ca69d',.79),
 'Base / deep seafoam body': ('396f70',.82),
 'Base / lower charcoal teal': ('234b51',.85),
 'Base / lagoon basin floor': ('81b6aa',.94),
 'Beach / shell pearl': ('eee1c3',.84),
 'Beach / shell peach': ('d9ab8e',.84),
 'Beach / shell honey': ('caa771',.86),
 'Beach / shell rib': ('b99a71',.78),
 'Beach / crab carapace': ('be6346',.76),
 'Beach / crab amber': ('cb824b',.78),
 'Beach / crab underside': ('e2b77c',.82),
 'Beach / crab leg': ('995d43',.79),
 'Beach / crab eye': ('292922',.44),
}
G=defaultdict(lambda:defaultdict(list))

def unit(a):
 a=np.asarray(a,float);l=np.linalg.norm(a)
 return a/max(l,1e-12)

def face(path,pts,mat):
 p=np.asarray(pts,float)
 for i in range(1,len(p)-1):
  tri=p[[0,i,i+1]]
  if np.linalg.norm(np.cross(tri[1]-tri[0],tri[2]-tri[0]))>1e-9:G[path][mat].append(tri)

def topface(path,pts,mat):
 p=np.asarray(pts,float)
 normal=sum((np.cross(p[i]-p[0],p[i+1]-p[0]) for i in range(1,len(p)-1)),np.zeros(3))
 if normal[1]<0:p=p[::-1]
 face(path,p,mat)

def box(path,center,size,mat,angle=0):
 x,y,z=np.asarray(size,float)/2
 p=np.array([[-x,-y,-z],[x,-y,-z],[x,-y,z],[-x,-y,z],[-x,y,-z],[x,y,-z],[x,y,z],[-x,y,z]])
 co,si=math.cos(angle),math.sin(angle)
 p=p@np.array([[co,0,si],[0,1,0],[-si,0,co]])+center
 for q in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
  pts=p[list(q)]
  if np.dot(np.cross(pts[1]-pts[0],pts[2]-pts[0]),pts.mean(0)-center)<0:pts=pts[::-1]
  face(path,pts,mat)

def rod(path,a,b,r0,mat,sides=10,r1=None,cap=True):
 a,b=np.asarray(a,float),np.asarray(b,float);w=unit(b-a)
 u=unit(np.cross((0,1,0) if abs(w[1])<.95 else (1,0,0),w));v=np.cross(w,u)
 vv=np.array([math.cos(TAU*i/sides)*u+math.sin(TAU*i/sides)*v for i in range(sides)])
 lo,hi=a+r0*vv,b+(r1 if r1 is not None else r0)*vv
 if cap:face(path,lo[::-1],mat);face(path,hi,mat)
 for i in range(sides):
  j=(i+1)%sides;face(path,[lo[i],lo[j],hi[j],hi[i]],mat)

def sphere(path,center,scale,mat,segments=10,rings=6):
 center=np.asarray(center);scale=np.asarray(scale)
 p=lambda t,a:center+scale*np.array([math.sin(t)*math.cos(a),math.cos(t),math.sin(t)*math.sin(a)])
 for j in range(rings):
  t0,t1=math.pi*j/rings,math.pi*(j+1)/rings
  for i in range(segments):
   a0,a1=TAU*i/segments,TAU*(i+1)/segments
   q=[p(t0,a0),p(t1,a0),p(t1,a1),p(t0,a1)]
   if np.dot(np.cross(q[1]-q[0],q[2]-q[0]),np.mean(q,0)-center)<0:q=q[::-1]
   face(path,q,mat)

def boundary(t):return 1.

def coast_z(x):
 """Northern edge of the circular shoreline at X (land is toward -Z)."""
 x=float(np.clip(x,-ISLAND_RADIUS,ISLAND_RADIUS))
 return ISLAND_CENTER_Z+math.sqrt(max(0.,ISLAND_RADIUS**2-x*x))


def coast_slope(x):
 x=float(np.clip(x,-ISLAND_RADIUS+1e-4,ISLAND_RADIUS-1e-4))
 return -x/math.sqrt(max(1e-8,ISLAND_RADIUS**2-x*x))


def shore_distances(x,z):
 """Radial distance and a continuous signed offset from the frontal beach arc."""
 dx,dz=float(x),float(z)-ISLAND_CENTER_Z
 radius=math.hypot(dx,dz)
 inward=ISLAND_RADIUS-radius
 angle=math.atan2(dx,dz)  # 0 faces the +Z beach.
 front=inward+max(0.,abs(angle)-math.radians(70.))*ISLAND_RADIUS
 return inward,front


def land_distance(x,z):return min(shore_distances(x,z))


def grass_distance(x,z):
 outer,bay=shore_distances(x,z)
 # Keep a broad 3.85 m frontal beach. The rest of the island has only a
 # narrow natural sandy transition before the grass begins.
 return min(outer-1.18,bay-3.85)


def ground_height(x,z):
 # The beach levels out before the furniture, with a gently submerged skirt.
 d=land_distance(x,z)
 return float(np.interp(d,[-1.,-.4,0.,.2,.55,.95],[-1.05,-.75,-.455,-.20,-.055,.004]))


def island():
 path='15_Tropical_Island/Circular island and frontal beach'
 # Clip one complete circular island from the terrain grid. The older
 # crescent indentation is removed; a front-facing arc remains sandy.
 def clip(poly,field,limit,above=True):
  if len(poly)<3:return []
  result=[]
  for p,q in zip(poly,poly[1:]+poly[:1]):
   vp,vq=field(*p)-limit,field(*q)-limit
   ip=vp>=-1e-9 if above else vp<=1e-9
   iq=vq>=-1e-9 if above else vq<=1e-9
   if ip:result.append(p)
   if ip!=iq:
    t=vp/(vp-vq);result.append(p+t*(q-p))
  # Remove coincident corners generated where a contour touches a grid point.
  clean=[]
  for p in result:
   if not clean or np.linalg.norm(p-clean[-1])>1e-7:clean.append(p)
  if len(clean)>1 and np.linalg.norm(clean[0]-clean[-1])<1e-7:clean.pop()
  return clean if len(clean)>2 else []
 def emit(poly,mat):
  if len(poly)<3:return
  pts=[[p[0],ground_height(*p),p[1]] for p in poly]
  topface(path,pts,mat)
 xs=np.arange(-13.2,13.201,.34)
 zs=np.arange(-11.2,15.21,.34)
 levels=(-1.,-.4,0.,.2,.55,.95,100.)
 for xi in range(len(xs)-1):
  for zi in range(len(zs)-1):
   a=np.array([xs[xi],zs[zi]]);b=np.array([xs[xi+1],zs[zi]])
   c=np.array([xs[xi+1],zs[zi+1]]);d=np.array([xs[xi],zs[zi+1]])
   triangles=([a,b,c],[a,c,d]) if (xi+zi)%2 else ([a,b,d],[b,c,d])
   for tri in triangles:
    values=[land_distance(*p) for p in tri]
    if max(values)<-.9:continue
    for low,high in zip(levels,levels[1:]):
     if max(values)<low or min(values)>high:continue
     poly=clip(clip(tri,land_distance,low),land_distance,high,False)
     if not poly:continue
     midpoint=np.mean(poly,0)
     grass=clip(poly,grass_distance,0.)
     if grass:
      variation=math.sin(midpoint[0]*.38+midpoint[1]*.13)+.55*math.cos(midpoint[1]*.46-midpoint[0]*.18)
      emit(grass,'Grass / coastal meadow' if variation>.9 else 'Grass / island meadow')
     sand=clip(poly,grass_distance,0.,False)
     if sand:emit(sand,'Sand / underwater' if high<=0 else 'Sand / wet shoreline' if high<=.55 else 'Sand / warm ivory')

def boardwalk():
 """A continuous raised lanai, flush with the lifted .436 m shop floor."""
 path='18_Boardwalk/Store terrace'
 MATERIALS['Wood / structural teak']=('806446',.94)
 left,right,back,front=-4.55,5.55,-.10,2.28
 ground,top=.004,.436
 plank_t=.075
 # Keep the original terrace footprint and a clear, open front elevation.
 # The rear 35 mm overlap closes the joint to the shop's teak floor.
 for i in range(54):
  pitch=(right-left)/54;x=left+(i+.5)*pitch
  box(path+'/Raised deck planks',[x,top-plank_t/2,(back+front)/2],
      [pitch-.009,plank_t,front-back],
      'Wood / boardwalk honey' if i%7 else 'Wood / boardwalk pale')
 for x in (left,right):
  box(path+'/Side teak fascia',[x,top-.065,(back+front)/2],
      [.065,.13,front-back+.045],'Wood / endgrain')
 box(path+'/Front teak fascia',[(left+right)/2,top-.065,front],
     [right-left+.065,.13,.065],'Wood / boardwalk honey')
 # Exposed load path: planks -> joists -> two continuous bearers -> posts.
 # The open undercroft, darker timber and small foot pads read at low angles.
 for i,x in enumerate(np.linspace(left+.15,right-.15,13)):
  box(path+'/Under-deck joists',[float(x),.318,(back+front)/2],
      [.075,.086,front-back-.10],'Wood / structural teak')
 support_x=(left+.20,-1.35,1.65,right-.20)
 support_z=(.12,front-.21)
 for z in support_z:
  box(path+'/Continuous timber bearers',[(left+right)/2,.238,z],
      [right-left-.18,.15,.14],'Wood / structural teak')
  for x in support_x:
   box(path+'/Limestone foot pads',[x,.013,z],[.27,.034,.27],'Stone / warm grey')
   box(path+'/Exposed structural posts',[x,.157,z],[.15,.288,.15],'Wood / structural teak')
 # Short braces add structure without a solid skirt that would hide the gap.
 for z in support_z:
  for x,sign in ((support_x[0],1),(support_x[-1],-1)):
   rod(path+'/Diagonal timber knee braces',[x,.074,z],
       [x+sign*.43,.293,z],.025,'Wood / structural teak',6)
 # Three open treads on each side, each 330 mm deep and 1.18 m wide.
 # Four equal 108 mm rises include the final rise onto the main deck.
 stairs=[];stair_z=1.12;width=1.18;tread=.33;rise=(top-ground)/4
 for label,edge,direction in (('West',left,-1),('East',right,1)):
  group=path+'/'+label+' side stairs'
  for i in range(3):
   x=edge+direction*(i+.5)*tread;level=top-rise*(i+1)
   box(group+'/Open timber treads',[x,level-.0325,stair_z],
       [tread-.009,.065,width],
       'Wood / boardwalk honey' if i%2==0 else 'Wood / boardwalk pale')
   # Downturned noses make the small, uniform risers readable in sunlight.
   box(group+'/Tread noses',[x+direction*(tread/2-.018),level-.025,stair_z],
       [.028,.05,width],'Wood / endgrain')
  for z in (stair_z-width/2+.11,stair_z+width/2-.11):
   rod(group+'/Sloping teak stringers',
       [edge+direction*.035,.230,z],
       [edge+direction*.82,.025,z],.045,'Wood / structural teak',6)
  outer=edge+direction*.99
  box(group+'/Flush limestone stair footing',[outer-direction*.10,.006,stair_z],
      [.36,.022,width+.10],'Stone / warm grey')
  stairs.append({'side':label.lower(),'bounds_xz_m':
                 [[min(edge,outer)-.04,stair_z-width/2-.05],
                  [max(edge,outer)+.04,stair_z+width/2+.05]],
                 'tread_count':3,'tread_depth_m':tread,'clear_width_m':width,
                 'rise_m':rise,'tread_top_y_m':[round(top-rise*(i+1),3) for i in range(3)]})
 return {'group':'18_Boardwalk','type':'raised timber lanai with exposed posts, bearers and open side stairs',
         'bounds_xz_m':[[left,back],[right,front]],'deck_top_y_m':top,
         'ground_y_m':ground,'height_above_ground_m':top-ground,
         'flush_shop_floor_y_m':top,'plank_thickness_m':plank_t,
         'structural_post_count':len(support_x)*len(support_z),
         'bearer_count':2,'joist_count':13,'solid_skirt':False,'side_stairs':stairs}

def arc_ring(path,cx,cz,r0,r1,y,mat,N=96):
 for i in range(N):
  a,b=TAU*i/N,TAU*(i+1)/N
  q=[[cx+r0*math.cos(a),y,cz+r0*math.sin(a)],[cx+r1*math.cos(a),y,cz+r1*math.sin(a)],[cx+r1*math.cos(b),y,cz+r1*math.sin(b)],[cx+r0*math.cos(b),y,cz+r0*math.sin(b)]]
  topface(path,q,mat)

def blade(path,root,tip,width,mat):
 root,tip=np.asarray(root),np.asarray(tip);along=tip-root
 side=unit(np.cross(along,[0,1,0]))*width
 mid=(root+tip)*.5+np.array([0,width*.65,0])
 face(path,[root,mid+side,tip],mat);face(path,[root,tip,mid-side],mat)

def shrub(path,x,z,scale=.65):
 # Dense rosettes remain low enough to keep the store facade readable.
 for k in range(13):
  a=TAU*k/13+rng.uniform(-.1,.1);r=rng.uniform(.38,.7)*scale
  y=.026 if path.startswith('17_') else ground_height(x,z)+.004
  root=np.array([x,y,z]);tip=root+np.array([math.cos(a)*r,rng.uniform(.15,.48)*scale,math.sin(a)*r])
  blade(path,root,tip,.075*scale,'Shrub / lime green' if k%3 else 'Shrub / deep green')

def bench(path,cx,cz,angle):
 co,si=math.cos(angle),math.sin(angle)
 def p(x,y,z):return [cx+x*co-z*si,y,cz+x*si+z*co]
 for i in range(5):box(path+'/Timber seat',p(0,.47,-.21+i*.102),[1.65,.062,.087],'Wood / boardwalk honey' if i%2 else 'Wood / boardwalk pale',angle)
 for x in (-.62,.62):
  for z in (-.17,.17):rod(path+'/Painted frame',p(x,.015,z),p(x,.44,z),.032,'Park / bench frame',8)
  rod(path+'/Painted frame',p(x,.43,-.19),p(x,.98,-.28),.025,'Park / bench frame',8)
 for y,z in ((.69,-.25),(.83,-.28),(.97,-.30)):
  box(path+'/Timber backrest',p(0,y,z),[1.65,.11,.042],'Wood / boardwalk honey',angle)

def park():
 cx,cz=-.2,7.1
 N=96
 for i in range(N):
  a,b=TAU*i/N,TAU*(i+1)/N
  topface('17_Park/Circular lawn',[[cx,.024,cz],[cx+2.36*math.cos(a),.024,cz+2.36*math.sin(a)],[cx+2.36*math.cos(b),.024,cz+2.36*math.sin(b)]],'Grass / park meadow')
 arc_ring('17_Park/Circular promenade',cx,cz,2.36,3.05,.034,'Park / path sand')
 arc_ring('17_Park/Flush pale stone border',cx,cz,3.05,3.13,.037,'Stone / limestone')
 arc_ring('17_Park/Inner stone border',cx,cz,2.31,2.36,.035,'Stone / limestone')
 # Benches are on the perimeter facing the park.
 bench('17_Park/West garden bench',cx-2.68,cz,-.5*math.pi)
 bench('17_Park/East garden bench',cx+2.68,cz,.5*math.pi)
 bench('17_Park/South garden bench',cx,cz+2.72,math.pi)
 for i,(x,z,sc) in enumerate([(-.9,6.3,.9),(.5,7.8,.7),(-.7,7.6,.8),(.6,6.5,.65)]):shrub(f'17_Park/Central planting/Plant {i+1:02}',x,z,sc)
 # A low central stone planter anchors the circular garden.
 rod('17_Park/Central planter',[-.2,.025,7.1],[-.2,.22,7.1],.8,'Stone / limestone',32)
 rod('17_Park/Planter soil',[-.2,.22,7.1],[-.2,.235,7.1],.73,'Sand / dune light',32)
 shrub('17_Park/Central planter/Leaf rosette',-.2,7.1,1.3)
 for i in range(16):
  a=TAU*i/16;rr=.53+rng.random()*.08;x,z=-.2+rr*math.cos(a),7.1+rr*math.sin(a)
  rod('17_Park/Central planter/Flower stems',[x,.24,z],[x,.43,z],.008,'Shrub / deep green',5)
  for j in range(5):
   b=TAU*j/5;sphere('17_Park/Central planter/Frangipani flowers',[x+.035*math.cos(b),.445,z+.035*math.sin(b)],[.04,.018,.04],'Flower / cream' if i%4 else 'Flower / coral',6,3)
 for i in range(42):
  a=rng.uniform(0,TAU);r=math.sqrt(rng.random())*2.20
  x,z=cx+r*math.cos(a),cz+r*math.sin(a)
  if (x+.2)**2+(z-7.1)**2<1.2:continue
  for k in range(3):
   b=a+k*2.1;blade('17_Park/Meadow tufts',[x,.025,z],[x+.08*math.cos(b),.13+rng.random()*.08,z+.08*math.sin(b)],.013,'Grass / sunlit')

def palm(index,x,z,height,lean,spin):
 path=f'16_Palms/Palm {index:02}'
 lean=np.asarray(lean,float)
 def center(t):return np.array([x,ground_height(x,z)+.003,z])+np.array([lean[0]*t*t,height*t,lean[1]*t*t])
 n=22
 for j in range(n):
  a,b=center(j/n),center((j+1)/n)
  r0=.21*(1-.47*j/n);r1=.21*(1-.47*(j+1)/n)
  rod(path+'/Curved ringed trunk',a,b,r0,'Palm / trunk umber',10,r1,False)
  # Raised fine ring at the joint catches the sunlight.
  aa=center((j+.15)/n);bb=center((j+.28)/n)
  rod(path+'/Fine trunk growth rings',aa,bb,r0*1.025,'Palm / trunk rings',10,r0*.99,False)
 crown=center(1)
 sphere(path+'/Crown',crown+[0,.1,0],[.26,.34,.26],'Palm / crown',10,6)
 for j in range(5):
  a=spin+j*TAU/5
  sphere(path+'/Coconut cluster',crown+[.23*math.cos(a),-.20,.23*math.sin(a)],[.15,.18,.15],'Palm / coconut',8,5)
 for k in range(10):
  a=spin+k*TAU/10+(.14 if k%2 else 0);direction=np.array([math.cos(a),0,math.sin(a)]);perp=np.array([-math.sin(a),0,math.cos(a)])
  length=2.05+height*.12+rng.uniform(-.16,.16)
  lift=.58+(k%3)*.12;droop=.96+(k%2)*.4
  def spine(t):return crown+direction*length*t+np.array([0,lift*math.sin(t*math.pi)-droop*t*t+.13,0])
  for j in range(13):
   t0,t1=j/13,(j+1)/13
   rod(path+f'/Frond {k+1:02}/Midrib',spine(t0),spine(t1),.018*(1-j/15),'Palm / crown',5,cap=False)
   # An opaque tapered central blade joins the feathered silhouette, avoiding
   # thin wire crowns at a full-island viewing distance.
   w0=.10*math.sin(math.pi*(t0*.93+.04))+.016
   w1=.10*math.sin(math.pi*(t1*.93+.04))+.004
   topface(path+f'/Frond {k+1:02}/Feather leaflets',[spine(t0)-perp*w0,spine(t0)+perp*w0,spine(t1)+perp*w1,spine(t1)-perp*w1],'Palm / frond green' if k%3 else 'Palm / frond shadow')
  for j in range(1,15):
   t=j/16;root=spine(t);leaflen=(.26+.64*math.sin(math.pi*t))*(1+.07*(k%2))
   for side in (-1,1):
    tip=root+perp*(side*leaflen)+direction*(.24+.18*t)+np.array([0,-.18-.14*t,0])
    mid=root*.42+tip*.58+np.array([0,.075,0]);vec=unit(tip-root);wide=unit(np.cross(vec,[0,1,0]))*(.095+.035*math.sin(math.pi*t))
    ridge=mid+np.array([0,.045,0])
    mat='Palm / frond light' if (k+j)%4==0 else 'Palm / frond shadow' if k%4==0 else 'Palm / frond green'
    # Four triangular faces define a shallow V, readable from above and below.
    topface(path+f'/Frond {k+1:02}/Feather leaflets',[root,mid+wide,ridge],mat)
    topface(path+f'/Frond {k+1:02}/Feather leaflets',[root,ridge,mid-wide],mat)
    topface(path+f'/Frond {k+1:02}/Feather leaflets',[ridge,mid+wide,tip],mat)
    topface(path+f'/Frond {k+1:02}/Feather leaflets',[ridge,tip,mid-wide],mat)
 for j in range(3):
  a=spin+j*TAU/3;rod(path+'/Young upright fronds',crown,crown+[.5*math.cos(a),.9,.5*math.sin(a)],.026,'Palm / crown',5,.009)

def details():
  # Palms remain on the grass side of the circular island; the two beach
  # furniture groups occupy x≈±6.2 along the expanded front beach.
 palms=[(-6.8,-4.9,5.9,(-.45,-.2),.4),(6.8,-4.5,6.4,(.5,-.15),1.3),
        (-8.8,.6,5.3,(-.25,.35),.1),(8.8,.4,5.6,(.3,.2),2.0),
        (-4.8,-8.1,5.2,(-.5,.15),.8),(4.6,-8.2,5.7,(.45,.1),1.7),
        (-8.4,4.1,5.3,(-.1,-.35),1.6),(8.6,3.7,5.5,(.2,-.3),.7)]
 for i,p in enumerate(palms,1):
  assert grass_distance(p[0],p[1])>0.,('Palm must stand on grass',p)
  palm(i,*p)
 plants=[(-5.4,-5.1,.9),(5.4,-5.2,.85),(-7.7,1.5,.85),(7.7,1.5,.9),
         (-5.7,2.9,.7),(5.7,3.0,.7),(-4.5,-7.8,.8),(4.5,-7.8,.8),(0.,-9.0,.8)]
 for i,(x,z,sc) in enumerate(plants):
  if grass_distance(x,z)>0:shrub(f'19_Beach_Details/Tropical underplanting {i+1:02}',x,z,sc)
 # Rocks frame the outer coast, leaving the sandy bay open for swimming/surfing.
 rocks=0
 for attempt in range(200):
  if rocks>=26:break
  a=rng.uniform(0,TAU);f=rng.uniform(.91,.965)
  x=ISLAND_RX*f*boundary(a)*math.cos(a);z=ISLAND_CENTER_Z+ISLAND_RZ*f*boundary(a)*math.sin(a)
  if land_distance(x,z)<.22 or shore_distances(x,z)[1]<2.8:continue
  s=rng.uniform(.15,.44);y=ground_height(x,z)+s*.15;rocks+=1
  sphere(f'19_Beach_Details/Shore limestone {rocks:02}',[x,y,z],[s,s*.62,s*.77],'Stone / limestone' if rocks%3 else 'Stone / warm grey',9,5)
 for i in range(380):
  x=rng.uniform(-10.5,10.5);z=rng.uniform(-10.,11.)
  if -.3<z<2.5 and -5<x<5.8:continue
  if -6.3<z<.15 and -4.3<x<4.3:continue
  # Clear sand around both parasol/table/chair groups and the board rack.
  if any((x-fx)**2+(z-(coast_z(fx)-2.2))**2<2.5**2 for fx in (-6.2,6.2)):continue
  if (x+2.8)**2+(z-(coast_z(-2.8)-1.5))**2<1.35**2:continue
  meadow=grass_distance(x,z)>.12
  if not meadow and (land_distance(x,z)<1.6 or i%9):continue
  y=ground_height(x,z)+.003
  path='19_Beach_Details/Scattered meadow tufts' if meadow else '19_Beach_Details/Bay dune tufts'
  for j in range(3):
   b=i*.7+j*2.1;h=.04+rng.random()*.04
   blade(path,[x,y,z],[x+.045*math.cos(b),y+h,z+.045*math.sin(b)],.006,'Grass / island meadow' if i%3 else 'Grass / coastal meadow')

def _clip_beach_polygon(poly,field,limit,above=True):
 """Clip one XZ polygon against a scalar shoreline contour."""
 if len(poly)<3:return []
 result=[]
 for p,q in zip(poly,poly[1:]+poly[:1]):
  vp,vq=field(*p)-limit,field(*q)-limit
  ip=vp>=-1e-9 if above else vp<=1e-9
  iq=vq>=-1e-9 if above else vq<=1e-9
  if ip:result.append(p)
  if ip!=iq:
   t=vp/(vp-vq);result.append(p+t*(q-p))
 clean=[]
 for p in result:
  if not clean or np.linalg.norm(p-clean[-1])>1e-7:clean.append(p)
 if len(clean)>1 and np.linalg.norm(clean[0]-clean[-1])<1e-7:clean.pop()
 return clean if len(clean)>2 else []


def expand_front_beach():
 """Lay a conforming sand apron along the bay, extending its walkable beach.

 Clip the existing triangles and interpolate their exact planes so the sand
 never crosses a differently sampled grid on the sloped waterline.
 """
 path='27_Beach_Expansion/Widened curved bay beach'
 width=3.85
 bay=lambda x,z:shore_distances(x,z)[1]
 cells=0;source_triangles=0
 sources=[tri for key,mats in G.items() if key.startswith('15_Tropical_Island/')
          for triangles in mats.values() for tri in triangles]
 for source in sources:
    tri=np.asarray(source)[:,[0,2]]
    vals=[land_distance(*p) for p in tri]
    if max(vals)<.035:continue
    poly=_clip_beach_polygon(list(tri),land_distance,.035)
    poly=_clip_beach_polygon(poly,bay,.16)
    poly=_clip_beach_polygon(poly,bay,width,False)
    if len(poly)<3:continue
    plane=np.linalg.solve(np.column_stack((tri[:,0],tri[:,1],np.ones(3))),np.asarray(source)[:,1])
    pts=[[x,float(np.dot([x,z,1],plane))+.004,z] for x,z in poly]
    topface(path,pts,'Sand / sun bleached')
    cells+=len(poly)-2;source_triangles+=1
 return {'group':'27_Beach_Expansion','bay_beach_width_m':width,
         'expansion_method':'clipped directly from original terrain planes; no independently sampled mesh intersections',
         'surface_offset_m':.004,'source_triangles':source_triangles,'triangles':cells}


def beach_fauna():
 """Place small shells and recognizable beach crabs only on dry beach sand."""
 shells='28_Beach_Fauna/Scattered shells'
 crab_root='28_Beach_Fauna/Sand crabs'
 bay=lambda x,z:shore_distances(x,z)[1]
 def valid_sand(x,z,min_land=.16):
  return (land_distance(x,z)>min_land and .20<bay(x,z)<3.72
          and abs(x)<10.8
          and not (-4.9<x<5.85 and -.4<z<2.5))
 def clear_of_furniture(x,z,radius=.1):
  for fx in (-6.2,6.2):
   fz=coast_z(fx)-2.2
   if (x-fx)**2+(z-fz)**2 < (2.4+radius)**2:return False
  return (x+2.8)**2+(z-(coast_z(-2.8)-1.5))**2 > (1.75+radius)**2

 # Sample loose shoreline groupings instead of uniform polka-dot placement.
 clusters=tuple((x,coast_z(x)-offset) for x,offset in
                ((-9.0,2.8),(-7.1,2.5),(-4.2,2.5),(-.5,2.0),
                 (3.4,2.6),(7.8,2.5),(9.0,2.8)))
 centers=[];tries=0
 while len(centers)<34 and tries<3500:
  tries+=1
  gx,gz=clusters[rng.integers(0,len(clusters))]
  x=float(rng.normal(gx,.82));z=float(rng.normal(gz,.62))
  if not valid_sand(x,z) or not clear_of_furniture(x,z,.22):continue
  if any((x-a)**2+(z-b)**2<.32**2 for a,b in centers):continue
  centers.append((x,z))
 for i,(cx,cz) in enumerate(centers,1):
  rng_scale=float(rng.uniform(.72,1.22));yaw=float(rng.uniform(0,TAU))
  length=.205*rng_scale;width=.145*rng_scale;height=.067*rng_scale
  co,si=math.cos(yaw),math.sin(yaw)
  def sp(u,v,y):
   x=cx+u*co-v*si;z=cz+u*si+v*co
   return np.array([x,ground_height(x,z)+.012+y,z])
  mat=('Beach / shell pearl','Beach / shell peach','Beach / shell honey')[i%3]
  ring_count=5;segments=12
  # Flattened clam shells: concentric domed quads, narrow hinge at the back.
  ring_r=(0,.27,.52,.77,1)
  for band,(r0,r1) in enumerate(zip(ring_r,ring_r[1:])):
   for j in range(segments):
    a,b=TAU*j/segments,TAU*(j+1)/segments
    def q(r,ang):
     scallop=1+.045*math.cos(8*ang)
     u=length*r*math.cos(ang)*scallop
     v=width*r*math.sin(ang)*scallop
     crown=height*math.sqrt(max(0,1-r*r))
     return sp(u,v,crown)
    quad=[q(r0,a),q(r0,b),q(r1,b),q(r1,a)]
    topface(shells+'/Pearled clam shell',quad,mat)
  # A small hinge and eight fine radiating growth ridges make the shell legible.
  base=ground_height(cx,cz)+.016
  for j in range(8):
   a=TAU*j/8+.11
   co2,si2=math.cos(yaw),math.sin(yaw)
   x0=cx+.013*co2;z0=cz+.013*si2
   x1=cx+length*.91*math.cos(a)*co2-width*.91*math.sin(a)*si2
   z1=cz+length*.91*math.cos(a)*si2+width*.91*math.sin(a)*co2
   a0=np.array([x0,ground_height(x0,z0)+height*.97+.013,z0])
   a1=np.array([x1,ground_height(x1,z1)+height*.15+.014,z1])
   rod(shells+'/Fine shell growth ribs',a0,a1,.0035,'Beach / shell rib',5,cap=False)
  sphere(shells+'/Shell hinge',[cx,base+height*.27,cz],[.024*rng_scale,.015*rng_scale,.030*rng_scale],'Beach / shell rib',8,4)
  # A couple of paired, partly-open shells occur in just a few groups.
  if i in (8,21,30):
   sphere(shells+'/Open shell lower valve',[cx,base+.007,cz+.18*rng_scale],[.10*rng_scale,.017,.14*rng_scale],'Beach / shell pearl',10,5)
   sphere(shells+'/Open shell upper valve',[cx,base+.030*rng_scale,cz+.17*rng_scale],
          [.095*rng_scale,.038*rng_scale,.13*rng_scale],'Beach / shell peach',10,5)

 # Seven shore crabs, each with a local body and articulated child pivots.
 crab_centers=[];tries=0
 while len(crab_centers)<7 and tries<2200:
  tries+=1;cx=float(rng.uniform(-9.0,9.0))
  cd=float(rng.uniform(.65,3.45));cz=coast_z(cx)-cd*math.sqrt(1+coast_slope(cx)**2)
  if not valid_sand(cx,cz,.50) or not clear_of_furniture(cx,cz,.40):continue
  if not .55<bay(cx,cz)<3.35:continue
  if -5.2<cx<6.15 and -.7<cz<2.8:continue
  if any((cx-x)**2+(cz-z)**2<1.18**2 for x,z,_ in crab_centers):continue
  crab_centers.append((cx,cz,float(rng.uniform(0,TAU))))
 crab_actors=[]
 for i,(cx,cz,heading) in enumerate(crab_centers,1):
  # Build in a tangent / cross-shore local frame so the animals follow the bay.
  slope=coast_slope(cx);norm=math.sqrt(1+slope*slope)
  tx,tz=1/norm,slope/norm
  nx,nz=-slope/norm,1/norm
  ch,sh=math.cos(heading),math.sin(heading)
  # Rotate local body forward across the shoreline with a small natural variation.
  fx,fz=nx*ch+tx*sh,nz*ch+tz*sh
  radius=float(rng.uniform(.78,1.16))
  path=crab_root+f'/Crab {i:02}'
  # The decorator assigns root/pivot transforms after GLB merging. Geometry is
  # generated around each pivot, so escaping crabs can lift legs and wave claws.
  body=[0,.065*radius,0]
  crab_actors.append({'asset_path':path,'id':i,'radius_scale':radius,
                      'center_xyz':[cx,ground_height(cx,cz)+.012,cz],
                      'heading_y':math.atan2(fx,fz)})
  shell_material='Beach / crab carapace' if i%3 else 'Beach / crab amber'
  sphere(path+'/Body/Low orange carapace',body,[.115*radius,.041*radius,.091*radius],shell_material,12,6)
  sphere(path+'/Body/Sandy underbody',[0,.045*radius,0],[.092*radius,.019*radius,.071*radius],'Beach / crab underside',10,5)
  sphere(path+'/Body/Mouth',[0,.056*radius,.094*radius],[.023*radius,.013*radius,.013*radius],'Beach / crab leg',8,4)
  for side in (-1,1):
   sign=float(side);letter='L' if side<0 else 'R'
   # Three articulated legs per side, rooted at the body edge.
   for j in range(3):
    p=path+f'/Leg {letter}{j+1}'
    hip=np.zeros(3);knee=np.array([sign*.065*radius,.020*radius,-.027*radius])
    foot=np.array([sign*.135*radius,-.036*radius,-.070*radius])
    rod(p+'/Upper segment',hip,knee,.009*radius,'Beach / crab leg',6)
    rod(p+'/Lower segment',knee,foot,.0065*radius,'Beach / crab leg',6)
   # Short claw arms and two raised eyestalks at the cross-shore front.
   p=path+f'/Claw {letter}'
   elbow=np.array([sign*.027*radius,.017*radius,.048*radius])
   tip=np.array([sign*.060*radius,.025*radius,.096*radius])
   rod(p+'/Raised arm',[0,0,0],elbow,.013*radius,'Beach / crab carapace',7)
   rod(p+'/Forearm',elbow,tip,.011*radius,'Beach / crab carapace',7)
   sphere(p+'/Pincer palm',tip,[.030*radius,.024*radius,.030*radius],'Beach / crab amber',9,5)
   for jaw in (-1,1):
    rod(p+'/Open pincer tips',tip+[jaw*.015*radius,0,.016*radius],
        tip+[jaw*.009*radius,.004*radius,.052*radius],.007*radius,'Beach / crab amber',6,r1=.003*radius)
   p=path+f'/Eye {letter}'
   eye_top=np.array([sign*.007*radius,.045*radius,.005*radius])
   rod(p+'/Raised stalk',[0,0,0],eye_top,.0065*radius,'Beach / crab leg',6,cap=False)
   sphere(p+'/Glossy eye',eye_top,[.012*radius,.013*radius,.012*radius],'Beach / crab eye',9,5)
   sphere(p+'/Eye highlight',eye_top+[0,.004*radius,.010*radius],[.0035*radius,.0035*radius,.002*radius],'Beach / shell pearl',6,3)
 return {'expanded_bay_beach_m':3.85,'sand_apron_group':'27_Beach_Expansion','fauna_group':'28_Beach_Fauna',
         'shell_count':len(centers),'open_shell_groups':[8,21,30],'crab_count':len(crab_centers),
         'shell_center_xz':[[round(x,3),round(z,3)] for x,z in centers],
         'crab_center_xz':[[round(x,3),round(z,3)] for x,z,_ in crab_centers],
         'crab_actors':crab_actors,
         'placement_checks':'All centers lie on dry sand; shells and crabs avoid tables, chairs, parasols and surfboard rack'}

def rounded_rectangle(rx,rz,radius,y):
 """160 matched perimeter samples, counterclockwise in the XZ plane.

 Each corner includes its two tangent endpoints; the adjacent endpoints join
 across the straight side. The inner water and outer frame share arc centres.
 """
 corners=((rx-radius,rz-radius,0),(-rx+radius,rz-radius,math.pi/2),
          (-rx+radius,-rz+radius,math.pi),(rx-radius,-rz+radius,3*math.pi/2))
 return [[cx+radius*math.cos(a+j*math.pi/(2*39)),y,
          ISLAND_CENTER_Z+cz+radius*math.sin(a+j*math.pi/(2*39))]
         for cx,cz,a in corners for j in range(40)]


def static_ocean():
 # The sea remains bounded around the unchanged island, now in a framed tray.
 # The viewer replaces this group with an animated surface of identical extent.
 top=rounded_rectangle(OCEAN_RX,OCEAN_RZ,OCEAN_CORNER_RADIUS,OCEAN_Y)
 bottom=rounded_rectangle(OCEAN_RX,OCEAN_RZ,OCEAN_CORNER_RADIUS,OCEAN_BOTTOM_Y)
 center=[0,OCEAN_Y,ISLAND_CENTER_Z]
 for i in range(OCEAN_SEGMENTS):
  j=(i+1)%OCEAN_SEGMENTS
  topface('20_Ocean_Static/Editable turquoise ocean',[center,top[i],top[j]],'Ocean / clear turquoise')
  face('20_Ocean_Static/Turquoise water cut edge',[top[i],top[j],bottom[j],bottom[i]],'Ocean / turquoise edge')


def diorama_base():
 """Layered rectangular presentation slab; no changes to island content."""
 outer_top=rounded_rectangle(BASE_RX,BASE_RZ,BASE_CORNER_RADIUS,BASE_TOP_Y)
 inner_top=rounded_rectangle(OCEAN_RX,OCEAN_RZ,OCEAN_CORNER_RADIUS,BASE_TOP_Y)
 outer_shoulder=rounded_rectangle(BASE_RX,BASE_RZ,BASE_CORNER_RADIUS,BASE_SHOULDER_Y)
 inner_shoulder=rounded_rectangle(OCEAN_RX,OCEAN_RZ,OCEAN_CORNER_RADIUS,BASE_SHOULDER_Y)
 body_bottom=rounded_rectangle(BASE_RX,BASE_RZ,BASE_CORNER_RADIUS,BASE_BEVEL_Y)
 foot=rounded_rectangle(BASE_RX-.12,BASE_RZ-.12,BASE_CORNER_RADIUS-.12,BASE_BOTTOM_Y)
 for i in range(OCEAN_SEGMENTS):
  j=(i+1)%OCEAN_SEGMENTS
  topface('25_Diorama_Base/Light seafoam perimeter frame',
          [outer_top[i],outer_top[j],inner_top[j],inner_top[i]],'Base / pale seafoam rim')
  face('25_Diorama_Base/Frame outer fascia',
       [outer_top[i],outer_top[j],outer_shoulder[j],outer_shoulder[i]],'Base / rim shaded edge')
  face('25_Diorama_Base/Frame inner reveal',
       [inner_top[j],inner_top[i],inner_shoulder[i],inner_shoulder[j]],'Base / rim shaded edge')
  # A closed ring bottom meets the supporting slab without an open seam.
  face('25_Diorama_Base/Frame underside',
       [outer_shoulder[i],outer_shoulder[j],inner_shoulder[j],inner_shoulder[i]],'Base / rim shaded edge')
  topface('25_Diorama_Base/Supporting slab top',
          [[0,-1.35,ISLAND_CENTER_Z],
           [outer_shoulder[i][0],-1.35,outer_shoulder[i][2]],
           [outer_shoulder[j][0],-1.35,outer_shoulder[j][2]]],'Base / lagoon basin floor')
  face('25_Diorama_Base/Thick seafoam slab side',
       [outer_shoulder[i],outer_shoulder[j],body_bottom[j],body_bottom[i]],'Base / deep seafoam body')
  face('25_Diorama_Base/Dark lower beveled edge',
       [body_bottom[i],body_bottom[j],foot[j],foot[i]],'Base / lower charcoal teal')
  face('25_Diorama_Base/Closed underside',
       [[0,BASE_BOTTOM_Y,ISLAND_CENTER_Z],foot[i],foot[j]],'Base / lower charcoal teal')
 return {'group':'25_Diorama_Base','shape':'rounded_rectangle','center_xz':[0,ISLAND_CENTER_Z],
         'dimensions_xz_m':[2*BASE_RX,2*BASE_RZ],'corner_radius_m':BASE_CORNER_RADIUS,
         'frame_width_m':BASE_RX-OCEAN_RX,'top_y':BASE_TOP_Y,'shoulder_y':BASE_SHOULDER_Y,
         'body_bottom_y':BASE_BEVEL_Y,'bottom_y':BASE_BOTTOM_Y,'bottom_bevel_inset_m':.12,
         'island_content_unchanged':True}


def terrain_coverage():
 """Projected triangle area, subtracting store and timber-walk footprints."""
 def area(p):
  if len(p)<3:return 0.
  p=np.asarray(p);return abs(float(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1)))*.5)
 def intersection(poly,rect):
  poly=[np.array(p,dtype=float) for p in poly]
  for axis,limit,lower in ((0,rect[0],True),(0,rect[1],False),(1,rect[2],True),(1,rect[3],False)):
   if not poly:break
   result=[]
   for p,q in zip(poly,poly[1:]+poly[:1]):
    ip=(p[axis]>=limit) if lower else (p[axis]<=limit)
    iq=(q[axis]>=limit) if lower else (q[axis]<=limit)
    if ip:result.append(p)
    if ip!=iq:
     t=(limit-p[axis])/(q[axis]-p[axis]);result.append(p+t*(q-p))
   poly=result
  return area(poly)
 footprints=[(-4,4,-6,0),(-4.61,5.61,0,2.25)]
 total=grass=covered=0.
 for path,mats in G.items():
  if not path.startswith('15_'):continue
  for mat,tris in mats.items():
   if mat=='Sand / underwater':continue
   for tri in tris:
    p=np.asarray(tri)[:,[0,2]];a=area(p);occ=sum(intersection(p,r) for r in footprints);visible=max(0.,a-occ)
    total+=visible;covered+=occ
    if mat.startswith('Grass /'):grass+=visible
 return {'metric':'Projected base-terrain triangle area above sea level, excluding store and timber terrace footprints; old park removed',
         'exposed_terrain_m2':round(total,3),'grass_m2':round(grass,3),'sand_m2':round(total-grass,3),
         'grass_fraction':round(grass/total,4),'excluded_building_walk_area_m2':round(covered,3)}


def terrain_topology():
 """Verify the island stays within a complete circle and all shores connect."""
 worst=-float('inf');dry_triangles=0
 for path,mats in G.items():
  if not path.startswith('15_'):continue
  for mat,tris in mats.items():
   if mat=='Sand / underwater':continue
   for tri in tris:
    x,_,z=np.mean(tri,axis=0);dry_triangles+=1
    worst=max(worst,-land_distance(x,z))
 assert worst<.04,('Terrain crosses circular shoreline',worst)
 # Flood-fill sampled sea from the outside; the middle bay must be reachable.
 xs=np.arange(-14.,14.01,.5);zs=np.arange(-15.,20.01,.5)
 wet={(i,j) for i,x in enumerate(xs) for j,z in enumerate(zs) if land_distance(x,z)<=0.}
 reached=set();pending=[p for p in wet if p[0] in (0,len(xs)-1) or p[1] in (0,len(zs)-1)]
 while pending:
  p=pending.pop()
  if p in reached:continue
  reached.add(p)
  for q in ((p[0]-1,p[1]),(p[0]+1,p[1]),(p[0],p[1]-1),(p[0],p[1]+1)):
   if q in wet and q not in reached:pending.append(q)
 samples=[(0.,15.1),(5.,14.1),(-5.,14.1),(-13.4,2.),(13.4,2.),(0.,-11.6)]
 for x,z in samples:
  p=(int(round((x-xs[0])/.5)),int(round((z-zs[0])/.5)))
  assert p in reached,('Bay is not open to ocean',x,z)
 assert not any(p.startswith('17_Park') for p in G)
 assert any(p.startswith('20_Ocean_Static') for p in G)
 ocean_points=np.concatenate([np.asarray(tris).reshape(-1,3)
                             for p,mats in G.items() if p.startswith('20_Ocean_Static')
                             for tris in mats.values()])
 q=np.abs(ocean_points[:,[0,2]]-[0,ISLAND_CENTER_Z])-[OCEAN_RX-OCEAN_CORNER_RADIUS,OCEAN_RZ-OCEAN_CORNER_RADIUS]
 ocean_distance=np.linalg.norm(np.maximum(q,0),axis=1)+np.minimum(np.maximum(q[:,0],q[:,1]),0)-OCEAN_CORNER_RADIUS
 assert np.max(ocean_distance)<=1e-9,'Sea exceeds the finite rounded-rectangle boundary'
 assert np.all(ocean_points[:,1]>=OCEAN_BOTTOM_Y-1e-9)
 assert np.all(ocean_points[:,1]<=OCEAN_Y+1e-9)
 return {'dry_terrain_triangles_checked':dry_triangles,'max_circle_shore_overlap_m':round(worst,5),
         'shore_water_samples_connected_to_ocean':True,'sample_spacing_m':.5,'removed_old_circular_park':True,
         'static_ocean_surface_included':True,'finite_ocean_boundary_verified':True,
         'ocean_surface_triangles':OCEAN_SEGMENTS,'ocean_boundary_triangles':OCEAN_SEGMENTS*2,
         'ocean_boundary_shape':'rounded_rectangle','diorama_base_included':any(p.startswith('25_Diorama_Base') for p in G)}

def linear_color(h):
 a=np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
 return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4).tolist()

def export_environment():
 doc={'asset':{'version':'2.0','generator':'Island24 procedural environment'},'scene':0,'scenes':[{'name':'Island24 / Tropical island','nodes':[]}],'nodes':[],'meshes':[],'materials':[],'accessors':[],'bufferViews':[],'buffers':[]}
 bin=bytearray();mids={}
 for name,(hex,rough) in MATERIALS.items():
  mids[name]=len(doc['materials']);doc['materials'].append({'name':name,'pbrMetallicRoughness':{'baseColorFactor':linear_color(hex)+[1],'roughnessFactor':rough,'metallicFactor':0},'doubleSided':any(s in name for s in ('frond','Grass','Shrub','Flower'))})
 def access(data,kind,target,bounds=False):
  data=np.ascontiguousarray(data);bin.extend(b'\0'*(-len(bin)%4));offset=len(bin);bin.extend(data.tobytes())
  doc['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':data.nbytes,'target':target})
  a={'bufferView':len(doc['bufferViews'])-1,'componentType':5126 if data.dtype.kind=='f' else 5125,'count':len(data),'type':kind}
  if bounds:a.update(min=data.min(0).tolist(),max=data.max(0).tolist())
  doc['accessors'].append(a);return len(doc['accessors'])-1
 ids={}
 for path in G:
  parts=path.split('/')
  for i in range(1,len(parts)+1):
   p='/'.join(parts[:i]);par,_,label=p.rpartition('/')
   if p in ids:continue
   ids[p]=len(doc['nodes']);doc['nodes'].append({'name':label,'extras':{'assetPath':p}})
   if par:doc['nodes'][ids[par]].setdefault('children',[]).append(ids[p])
   else:doc['scenes'][0]['nodes'].append(ids[p])
 for path,mats in G.items():
  primitives=[]
  for mat,tris in mats.items():
   tri=np.asarray(tris);norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);norm/=np.linalg.norm(norm,axis=1,keepdims=True)
   normals=np.repeat(norm,3,axis=0);points=tri.reshape(-1,3)
   if path.startswith('15_') or 'Shore limestone' in path or 'Coconut' in path or path.endswith('/Crown'):
    adjacent=defaultdict(list)
    for idx,p in enumerate(points):adjacent[tuple(np.round(p,5))].append(idx//3)
    smooth=[]
    for idx,p in enumerate(points):
     n=norm[idx//3];near=adjacent[tuple(np.round(p,5))];n2=sum((norm[k] for k in near if np.dot(n,norm[k])>.55),np.zeros(3));smooth.append(unit(n2))
    normals=np.asarray(smooth)
   points=np.asarray(points,dtype='<f4');normals=np.asarray(normals,dtype='<f4');idx=np.arange(len(points),dtype='<u4')
   primitives.append({'attributes':{'POSITION':access(points,'VEC3',34962,True),'NORMAL':access(normals,'VEC3',34962)},'indices':access(idx,'SCALAR',34963),'material':mids[mat],'mode':4})
  doc['nodes'][ids[path]]['mesh']=len(doc['meshes']);doc['meshes'].append({'name':path,'primitives':primitives})
 bin.extend(b'\0'*(-len(bin)%4));doc['buffers']=[{'byteLength':len(bin)}]
 return doc,bin

def readglb(path):
 b=path.read_bytes();assert struct.unpack_from('<4sII',b)==(b'glTF',2,len(b));jl=struct.unpack_from('<I',b,12)[0];doc=json.loads(b[20:20+jl]);bl=struct.unpack_from('<I',b,20+jl)[0]
 return doc,bytearray(b[28+jl:28+jl+bl])

def remove_entry_umbrellas(doc):
 # Keep node indices stable for animations while removing the complete fixture.
 path='13 Cozy Details/Entry Umbrella Stand'
 roots={i for i,n in enumerate(doc['nodes']) if n.get('extras',{}).get('assetPath')==path}
 assert len(roots)==1, 'Expected exactly one entry umbrella stand'
 removed=set()
 def visit(i):
  if i in removed:return
  removed.add(i)
  for c in doc['nodes'][i].get('children',[]):visit(c)
 for i in roots:visit(i)
 umbrellas=sum(doc['nodes'][i].get('name','').startswith('Umbrella ') for i in removed)
 assert umbrellas==3, f'Expected three entry umbrellas, got {umbrellas}'
 for scene in doc['scenes']:
  scene['nodes']=[i for i in scene.get('nodes',[]) if i not in removed]
 for node in doc['nodes']:
  if 'children' in node:node['children']=[i for i in node['children'] if i not in removed]
 for i in removed:doc['nodes'][i]={}
 return {'entry_umbrellas_removed':umbrellas,'entry_umbrella_stand_removed':True,
         'removed_nodes':len(removed)}

def merge(store,sbin,env,ebin):
 store=copy.deepcopy(store)
 # Prune only from the active scene graph: preserve original local transforms and IDs.
 remove={i for i,n in enumerate(store['nodes']) if n.get('name','').startswith(('05_Pavement','06_Streetlight')) or n.get('name')=='Water_Trails'}
 for sc in store['scenes']:sc['nodes']=[i for i in sc['nodes'] if i not in remove]
 for n in store['nodes']:
  if 'children'in n:n['children']=[i for i in n['children'] if i not in remove]
 keys=('nodes','meshes','materials','accessors','bufferViews','textures','images','samplers')
 offsets={k:len(store.get(k,[])) for k in keys}
 sbin.extend(b'\0'*(-len(sbin)%4));bo=len(sbin)
 for n in env['nodes']:
  if 'children'in n:n['children']=[i+offsets['nodes'] for i in n['children']]
  if 'mesh'in n:n['mesh']+=offsets['meshes']
 for m in env['meshes']:
  for p in m['primitives']:
   p['attributes']={k:v+offsets['accessors'] for k,v in p['attributes'].items()}
   if 'indices'in p:p['indices']+=offsets['accessors']
   if 'material'in p:p['material']+=offsets['materials']
 for a in env['accessors']:
  if 'bufferView'in a:a['bufferView']+=offsets['bufferViews']
 for v in env['bufferViews']:v['buffer']=0;v['byteOffset']=v.get('byteOffset',0)+bo
 for key in keys:store.setdefault(key,[]).extend(env.get(key,[]))
 store['scenes'][store.get('scene',0)]['nodes'].extend(i+offsets['nodes'] for i in env['scenes'][0]['nodes'])
 sbin.extend(ebin);store['buffers']=[{'byteLength':len(sbin)}]
 store['scenes'][0]['name']='ISLAND 24 / Open surf bay and beachside convenience store'
 store['asset']['generator']='Island24 / Original RAIN 24 store with procedural tropical environment'
 store['extras']={'design':'Complete circular tropical island with a broad +Z frontal beach; convenience store on the grassy side; former crescent indentation filled',
                  'up':'Y','storeFront':'+Z','shoreline':{'centerXZ':[0,ISLAND_CENTER_Z],'radiusM':ISLAND_RADIUS,
                  'coastZ':'2 + sqrt(12.65^2 - x^2)',
                  'landRule':'inside a complete circle of radius 12.65 m','frontBeachSectorDegrees':140,
                  'frontBeachWidthM':3.85,
                  'waterY':OCEAN_Y,'linearScale':ISLAND_SCALE,'envelopeAreaScale':ISLAND_SCALE**2},
                  'oceanPatch':{'shape':'rounded_rectangle','centerXZ':[0,ISLAND_CENTER_Z],
                  'halfExtentsXZ':[OCEAN_RX,OCEAN_RZ],'cornerRadiusM':OCEAN_CORNER_RADIUS,
                  'surfaceY':OCEAN_Y,'bottomY':OCEAN_BOTTOM_Y,'boundarySegments':OCEAN_SEGMENTS},
                  'dioramaBase':{'group':'25_Diorama_Base','shape':'rounded_rectangle',
                  'dimensionsXZ':[2*BASE_RX,2*BASE_RZ],'topY':BASE_TOP_Y,'bottomY':BASE_BOTTOM_Y,
                  'frameWidthM':BASE_RX-OCEAN_RX,'islandContentUnchanged':True}}
 return store,sbin

def writeglb(path,doc,bin):
 j=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode();j+=b' '*(-len(j)%4);bin.extend(b'\0'*(-len(bin)%4))
 path.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin)

def validate(doc,bin):
 sizes={5126:4,5125:4,5123:2,5121:1};dims={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16};types={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}
 def arr(ai):
  a=doc['accessors'][ai];v=doc['bufferViews'][a['bufferView']];offset=v.get('byteOffset',0)+a.get('byteOffset',0);n=a['count']*dims[a['type']]
  assert offset+n*sizes[a['componentType']]<=len(bin)
  return np.frombuffer(bin,dtype=types[a['componentType']],count=n,offset=offset).reshape(a['count'],dims[a['type']])
 for v in doc['bufferViews']:assert v.get('byteOffset',0)+v['byteLength']<=len(bin)
 for ai,a in enumerate(doc['accessors']):assert np.all(np.isfinite(arr(ai))),ai
 active=set()
 def visit(ni):
  assert 0<=ni<len(doc['nodes']);assert ni not in active;active.add(ni)
  for c in doc['nodes'][ni].get('children',[]):visit(c)
 for i in doc['scenes'][0]['nodes']:visit(i)
 triangles=0;mesh_count=0
 for ni in active:
  n=doc['nodes'][ni]
  if 'mesh'not in n:continue
  mesh_count+=1
  for p in doc['meshes'][n['mesh']]['primitives']:
   pos=arr(p['attributes']['POSITION']);idx=arr(p['indices']).reshape(-1)
   assert idx.max()<len(pos);assert len(idx)%3==0
   normal=arr(p['attributes']['NORMAL']);assert np.max(np.abs(np.linalg.norm(normal,axis=1)-1))<.002
   tri=pos[idx.reshape(-1,3)];assert np.all(np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-10)
   triangles+=len(idx)//3
 return {'active_nodes':len(active),'active_meshes':mesh_count,'active_triangles':triangles,'all_accessors_finite':True,'all_indices_valid':True,'normals_unit_length':True,'nondegenerate_triangles':True,'removed_scene_groups':['05_Pavement','06_Streetlight'],'removed_glass_water_trails':True}

if __name__=='__main__':
 import store_style,interior_lighting,beach_furniture,beverage_shop,marine_life,entry_sign,grass_detail,beach_life,material_detail,scene_depth
 island();terrace=boardwalk();details();static_ocean();base=diorama_base()
 substructure=scene_depth.add_geometry(globals())
 beach_apron=expand_front_beach();beach_animals=beach_fauna()
 architecture=store_style.add_store_geometry(globals());interior_lighting.add_geometry(globals())
 beach_layout=beach_furniture.build(globals())
 beverages=beverage_shop.add_geometry(globals())
 marine=marine_life.add_geometry(globals())
 hanging_sign=entry_sign.add_geometry(globals())
 grass_clusters=grass_detail.add_geometry(globals())
 env,ebin=export_environment();store,sbin=readglb(SOURCE)
 entry_cleanup=remove_entry_umbrellas(store)
 store_finish=store_style.restyle_store(store)
 store_finish.pop('unchanged_materials',None)
 doc,bin=merge(store,sbin,env,ebin)
 lighting=interior_lighting.redesign(doc)
 beverage_finish,bin=beverage_shop.redesign(doc,bin)
 marine_animation,bin=marine_life.add_animation(doc,bin)
 sign_finish,bin=entry_sign.finish(doc,bin)
 crab_behavior=beach_life.decorate_crabs(doc,beach_animals)
 surface_details,bin=material_detail.apply(doc,bin)
 scene_layers,bin=scene_depth.finish(doc,bin,globals())
 checks=validate(doc,bin);writeglb(OUT/'Island24.glb',doc,bin)
 counts=Counter()
 for p,mats in G.items():counts[p.split('/')[0]]+=sum(len(tt) for tt in mats.values())
 report={'title':'ALOHA 24 / Hawaiian open-air drinks and swimming reef fish','source_store':str(SOURCE),'units':'meters','up_axis':'Y','store_front':'+Z',
         'layout':{'store_xz_bounds':[[-4,-6],[4,0]],'island_center_xz':[0,ISLAND_CENTER_Z],'island_shape':'circle',
                   'island_radius_m':ISLAND_RADIUS,'island_radii_xz':[ISLAND_RADIUS,ISLAND_RADIUS],
                   'island_scale':ISLAND_SCALE,'nominal_dimensions_xz_m':[2*ISLAND_RADIUS,2*ISLAND_RADIUS],
                   'ocean_y':OCEAN_Y,'old_circular_park_removed':True,'palms':8,
                   'ocean_patch':{'shape':'rounded_rectangle','center_xz':[0,ISLAND_CENTER_Z],
                                  'half_extents_xz_m':[OCEAN_RX,OCEAN_RZ],'corner_radius_m':OCEAN_CORNER_RADIUS,
                                  'bounds_xz_m':[[-OCEAN_RX,ISLAND_CENTER_Z-OCEAN_RZ],[OCEAN_RX,ISLAND_CENTER_Z+OCEAN_RZ]],
                                  'bottom_y':OCEAN_BOTTOM_Y,'boundary_segments':OCEAN_SEGMENTS},
                   'coastline_function':'2 + sqrt(12.65^2 - x^2)',
                   'front_crescent_indentation_filled':True,'front_beach_angle_degrees':140,
                   'bay_open_to_ocean':False,'bay_beach_width_m':3.85,'store_on_grass_side':True},
         'terrain_cover':terrain_coverage(),'terrain_topology':terrain_topology(),'environment_triangles':dict(counts),'checks':checks,
         'note':'Circular island with complete northern arc and no crescent-shaped indentation. Front 140-degree beach sector is 3.85 m wide; beach furnishings are placed by shoreline offset. Store and lights stay raised over the supported .436 m timber terrace.'}
 report.update(architecture=architecture,store_finish=store_finish,interior_lighting=lighting,beach_facilities=beach_layout,diorama_base=base,entry_cleanup=entry_cleanup,
               beach_expansion=beach_apron,beach_fauna=beach_animals,
               beverages={**beverages,**beverage_finish},marine_life={**marine,**marine_animation},
               hanging_open_sign={**hanging_sign,**sign_finish},grass_clusters=grass_clusters,
               crab_behavior=crab_behavior,surface_details=surface_details,
               raised_terrace=terrace,store_substructure=substructure,scene_layers=scene_layers)
 (OUT/'Environment-Manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps({'model':str(OUT/'Island24.glb'),'triangles':checks['active_triangles'],
                   'fish':report['marine_life']['fish_count'],'beverage_items':report['beverages']['clickable_items'],
                   'checks_passed':True},ensure_ascii=True,indent=2))
