"""Two shaded beach lounges and a compact, editable surfboard rack.

Native coordinates are glTF Y-up.  The clusters follow the bay shoreline;
their loungers face the water and all furniture feet meet the sampled sand.
"""
import math
import numpy as np


def build(api):
    face, topface, box, rod, sphere = (api[k] for k in ('face','topface','box','rod','sphere'))
    coast, ground = api['coast_z'], api['ground_height']
    api['MATERIALS'].update({
        'Beach / oiled teak':('a78153',.9),
        'Beach / teak pale edges':('c19b68',.92),
        'Beach / parasol ivory canvas':('e9dfbf',.98),
        'Beach / parasol sage canvas':('94ac87',.98),
        'Beach / parasol coral canvas':('d7a18b',.98),
        'Beach / parasol seams':('bdad88',.97),
        'Beach / shade underside':('cfc4a4',.99),
        'Beach / powder coated mast':('d5cbb0',.82),
        'Beach / chair canvas':('ddd2ad',.98),
        'Beach / chair sage cushion':('8ba183',.97),
        'Beach / foot stone':('c4b99b',.97),
        'Beach / surf teal':('388f8c',.5),
        'Beach / surf coral':('cf795e',.52),
        'Beach / surf cream stripe':('eee0b7',.62),
        'Beach / surf dark fin':('476b62',.67),
        'Beach / rack pads':('53685b',.9),
    })
    TAU=math.tau
    def unit(v):
        v=np.asarray(v,float);return v/max(np.linalg.norm(v),1e-10)
    def transform(cx,cz,yaw,base=0):
        co,si=math.cos(yaw),math.sin(yaw)
        def p(x,y,z):return np.array([cx+x*co-z*si,base+y,cz+x*si+z*co])
        return p
    def oriented_prism(path,center,axes,size,mat):
        c=np.asarray(center,float);axes=np.asarray(axes,float)
        local=np.array([[-1,-1,-1],[1,-1,-1],[1,-1,1],[-1,-1,1],
                        [-1,1,-1],[1,1,-1],[1,1,1],[-1,1,1]])*np.asarray(size)/2
        verts=local@axes+c
        for q in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            pts=verts[list(q)]
            if np.dot(np.cross(pts[1]-pts[0],pts[2]-pts[0]),pts.mean(0)-c)<0:pts=pts[::-1]
            face(path,pts,mat)

    def parasol(path,cx,cz,index):
        y=ground(cx,cz)
        # Compact stone foot and powder-coated pole, centered through the table.
        rod(path+'/Weighted stone foot',[cx,y+.002,cz],[cx,y+.070,cz],.21,'Beach / foot stone',16)
        rod(path+'/Continuous mast',[cx,y+.065,cz],[cx,y+2.46,cz],.027,'Beach / powder coated mast',12)
        sphere(path+'/Teak finial',[cx,y+2.49,cz],[.047,.07,.047],'Beach / oiled teak',10,5)
        radius=1.62;segments=48;panels=12
        accent='Beach / parasol sage canvas' if index==1 else 'Beach / parasol coral canvas'
        def vertex(f,a,under=0):
            # Smooth crown with a shallow, generous skirt; no separated wedges.
            yy=y+2.45-.46*f**1.45-under
            return np.array([cx+radius*f*math.cos(a),yy,cz+radius*f*math.sin(a)])
        rings=(0,.18,.42,.68,.87,1)
        for j,(r0,r1) in enumerate(zip(rings,rings[1:])):
            for i in range(segments):
                a,b=TAU*i/segments,TAU*(i+1)/segments
                mat='Beach / parasol ivory canvas' if (i//4)%2==0 else accent
                pts=[vertex(r0,a),vertex(r0,b),vertex(r1,b),vertex(r1,a)]
                topface(path+'/Continuous fabric canopy',pts,mat)
                # An actual underside makes the shade opaque from beach level.
                lower=[v-np.array([0,.018,0]) for v in pts]
                face(path+'/Canvas underside',lower[::-1],'Beach / shade underside')
        for i in range(segments):
            a,b=TAU*i/segments,TAU*(i+1)/segments
            ta,tb=vertex(1,a),vertex(1,b)
            scallop=.052+.02*math.sin((i%4+.5)*math.pi/4)
            qa=ta-np.array([0,scallop,0]);qb=tb-np.array([0,scallop,0])
            mat='Beach / parasol ivory canvas' if (i//4)%2==0 else accent
            q=[ta,tb,qb,qa]
            normal=np.cross(q[1]-q[0],q[2]-q[0]);radial=(ta+tb)/2-np.array([cx,y,cz]);radial[1]=0
            if np.dot(normal,radial)<0:q=q[::-1]
            face(path+'/Scalloped canvas valance',q,mat)
            face(path+'/Valance lining',[v-np.array([math.cos((a+b)/2)*.006,0,math.sin((a+b)/2)*.006]) for v in q[::-1]],'Beach / shade underside')
        for i in range(panels):
            a=TAU*i/panels
            for r0,r1 in zip((0,.18,.42,.68,.87),( .18,.42,.68,.87,1)):
                rod(path+'/Canvas panel seams',vertex(r0,a)-[0,.002,0],vertex(r1,a)-[0,.002,0],.0055,'Beach / parasol seams',5,cap=False)
                rod(path+'/Under canopy ribs',vertex(r0,a,.035),vertex(r1,a,.035),.008,'Beach / powder coated mast',5,cap=False)
            rod(path+'/Mast canopy braces',[cx,y+1.73,cz],vertex(.55,a,.045),.007,'Beach / powder coated mast',5,cap=False)

    def table(path,cx,cz,yaw):
        base=ground(cx,cz);p=transform(cx,cz,yaw,base)
        radius=.39;inner=.041;N=32
        for i in range(N):
            a,b=TAU*i/N,TAU*(i+1)/N
            q=[p(inner*math.cos(a),.67,inner*math.sin(a)),p(inner*math.cos(b),.67,inner*math.sin(b)),
               p(radius*math.cos(b),.67,radius*math.sin(b)),p(radius*math.cos(a),.67,radius*math.sin(a))]
            topface(path+'/Round teak tabletop with mast hole',q,'Beach / teak pale edges')
            face(path+'/Tabletop underside',[v-[0,.045,0] for v in q[::-1]],'Beach / oiled teak')
            lo0=p(radius*math.cos(a),.625,radius*math.sin(a));lo1=p(radius*math.cos(b),.625,radius*math.sin(b))
            face(path+'/Tabletop edge',[q[3],q[2],lo1,lo0],'Beach / oiled teak')
        for a in (math.pi/4,3*math.pi/4,5*math.pi/4,7*math.pi/4):
            top=p(.23*math.cos(a),.625,.23*math.sin(a));bottom=p(.29*math.cos(a),0,.29*math.sin(a))
            bottom[1]=ground(bottom[0],bottom[2])+.003
            rod(path+'/Splayed teak table legs',bottom,top,.023,'Beach / oiled teak',8)
        # Slim battens indicate timber construction without fake printed text.
        for x in (-.19,0,.19):
            if abs(x)<.05:continue
            half=math.sqrt(radius*radius-x*x)*.95
            rod(path+'/Flush tabletop plank joints',p(x,.6705,-half),p(x,.6705,half),.0018,'Beach / oiled teak',4,cap=False)

    def chaise(path,cx,cz,yaw):
        base=ground(cx,cz);p=transform(cx,cz,yaw,base)
        width=.68
        # Seat rails, four real ground supports, and cross-braced side frames.
        for x in (-width/2,width/2):
            rod(path+'/Long teak side rails',p(x,.37,-.22),p(x,.34,.88),.025,'Beach / oiled teak',8)
            for z in (-.19,.73):
                foot=p(x,0,z);foot[1]=ground(foot[0],foot[2])+.004
                rod(path+'/Grounded splayed legs',foot,p(x,.36,z-.035),.025,'Beach / oiled teak',8)
            rod(path+'/Side frame bracing',p(x,.12,-.20),p(x,.33,.70),.018,'Beach / oiled teak',6)
        # Horizontal slats and an upholstered slim seat keep the profile light.
        for i in range(11):
            z=-.19+i*.098;y=.37-.03*(z+.19)/1.07
            box(path+'/Individual seat slats',p(0,y,z),[width,.029,.083],'Beach / teak pale edges',yaw)
        # Reclined backrest slopes inland (-Z) with an open, legible silhouette.
        lower=np.array([0,.39,-.22]);upper=np.array([0,1.00,-.91])
        back=unit(upper-lower);across=np.array([1,0,0]);normal=unit(np.cross(across,back))
        for x in (-width/2,width/2):
            rod(path+'/Reclined back rails',p(x,lower[1],lower[2]),p(x,upper[1],upper[2]),.026,'Beach / oiled teak',8)
        co,si=math.cos(yaw),math.sin(yaw)
        def rotate(v):return np.array([v[0]*co-v[2]*si,v[1],v[0]*si+v[2]*co])
        axes=np.array([rotate(across),rotate(normal),rotate(back)])
        for i in range(10):
            q=lower+(upper-lower)*(i+.5)/10
            oriented_prism(path+'/Reclined teak back slats',p(*q),axes,[width,.026,.077],'Beach / teak pale edges')
        # A modest sage neck roll is recognizable in both the overview and close-up.
        q=lower+(upper-lower)*.84+normal*.035
        oriented_prism(path+'/Sage linen head cushion',p(*q),axes,[.43,.065,.14],'Beach / chair sage cushion')
        for x in (-.40,.40):
            rod(path+'/Low teak arm rails',p(x,.57,-.18),p(x,.55,.36),.022,'Beach / oiled teak',8)
            rod(path+'/Arm support',p(x,.35,.28),p(x,.55,.28),.019,'Beach / oiled teak',6)

    clusters=[]
    for index,cx in enumerate((-6.2,6.2),1):
        cz=coast(cx)-2.2
        slope=(coast(cx+.02)-coast(cx-.02))/.04
        yaw=math.atan(slope);p=transform(cx,cz,yaw)
        root=f'23_Beach_Lounge/Shaded beach lounge {index:02}'
        parasol(root+'/Round canvas parasol',cx,cz,index)
        table(root+'/Round teak table',cx,cz,yaw)
        chairs=[]
        for j,side in enumerate((-1,1),1):
            c=p(side*1.13,0,-.04)
            chaise(root+f'/Reclining beach chair {j:02}',float(c[0]),float(c[2]),yaw-side*.09)
            chairs.append([round(float(c[0]),3),round(float(c[2]),3)])
        clusters.append({'parasol_center_xz':[round(cx,3),round(cz,3)],'parasol_radius_m':1.62,'table_radius_m':.39,'chair_centers_xz':chairs,'orientation_radians':round(yaw,4)})

    # A small shared rack makes the sea-facing bay read as a surfing destination.
    cx=-2.8;cz=coast(cx)-1.5;base=ground(cx,cz)
    slope=(coast(cx+.02)-coast(cx-.02))/.04;yaw=math.atan(slope);p=transform(cx,cz,yaw,base)
    rack='24_Surf_Equipment/Two board beach rack'
    for x in (-.72,.72):
        for z in (-.25,.32):
            foot=p(x,0,z);foot[1]=ground(foot[0],foot[2])+.003
            rod(rack+'/Splayed teak rack feet',foot,p(x,1.10,-.04),.030,'Beach / oiled teak',8)
    for y,z in ((.42,.11),(1.06,-.035)):
        rod(rack+'/Teak support rails',p(-.79,y,z),p(.79,y,z),.032,'Beach / oiled teak',10)
        rod(rack+'/Padded board rests',p(-.60,y+.018,z+.018),p(.60,y+.018,z+.018),.025,'Beach / rack pads',10)
    def surfboard(path,offset,mat):
        n=40;lean=.12
        def point(x,y,z):
            return p(offset+x,.09+y*math.cos(lean)+z*math.sin(lean),.16-y*math.sin(lean)+z*math.cos(lean))
        ring=[]
        for i in range(n):
            a=TAU*i/n
            y=.94+.94*math.cos(a);x=.25*math.sin(a)*(1+.07*math.cos(a))
            ring.append((x,y))
        for i in range(n):
            j=(i+1)%n
            a,b=ring[i],ring[j]
            # Gently convex front/back skins plus a closed rounded rail.
            front=[point(0,.94,.041),point(a[0],a[1],.016),point(b[0],b[1],.016)]
            if np.dot(np.cross(front[1]-front[0],front[2]-front[0]),p(0,0,1)-p(0,0,0))<0:front=front[::-1]
            face(path+'/Convex board deck',front,mat)
            back=[point(0,.94,-.038),point(b[0],b[1],-.016),point(a[0],a[1],-.016)]
            if np.dot(np.cross(back[1]-back[0],back[2]-back[0]),p(0,0,-1)-p(0,0,0))<0:back=back[::-1]
            face(path+'/Board underside',back,mat)
            q=[point(a[0],a[1],.016),point(a[0],a[1],-.016),point(b[0],b[1],-.016),point(b[0],b[1],.016)]
            radial=(q[0]+q[3])/2-point(0,.94,0)
            if np.dot(np.cross(q[1]-q[0],q[2]-q[0]),radial)<0:q=q[::-1]
            face(path+'/Rounded board rails',q,mat)
        # Narrow cream center stripe, conforming to the shallow convex deck.
        for y0,y1 in ((.28,.69),(.73,1.20),(1.24,1.57)):
            q=[point(-.021,y0,.041),point(.021,y0,.041),point(.021,y1,.041),point(-.021,y1,.041)]
            normal=p(0,0,1)-p(0,0,0)
            if np.dot(np.cross(q[1]-q[0],q[2]-q[0]),normal)<0:q=q[::-1]
            face(path+'/Cream deck stripes',q,'Beach / surf cream stripe')
        # A short rear fin appears at the lower end of each stored board.
        verts=[point(0,.29,-.016),point(0,.51,-.016),point(0,.33,-.17)]
        face(path+'/Tail fin',verts,'Beach / surf dark fin');face(path+'/Tail fin reverse',verts[::-1],'Beach / surf dark fin')
    surfboard(rack+'/Lagoon teal surfboard',-.34,'Beach / surf teal')
    surfboard(rack+'/Coral surfboard',.34,'Beach / surf coral')
    return {'shade_sets':clusters,'parasol_count':2,'table_count':2,'beach_chair_count':4,'surfboard_count':2,'surfboard_rack_center_xz':[round(cx,3),round(cz,3)],'chairs_face':'bay / seaward shoreline normal','furniture_grounding':'Each support samples the current terrain height'}
