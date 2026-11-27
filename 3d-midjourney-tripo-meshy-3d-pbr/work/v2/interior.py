"""Modular convenience-store fixtures: coordinates in meters, Z up."""
from math import pi


def front(s, path, x, y, z, w, h, mat):
    """Decal quad in the X/Z plane, front-facing (-Y)."""
    s.face(path, ((x-w/2,y,z-h/2), (x+w/2,y,z-h/2),
                  (x+w/2,y,z+h/2), (x-w/2,y,z+h/2)), mat)


def back(s, path, x, y, z, w, h, mat):
    """Reverse-facing print panel on the package back (+Y)."""
    s.face(path, ((x-w/2,y,z+h/2), (x+w/2,y,z+h/2),
                  (x+w/2,y,z-h/2), (x-w/2,y,z-h/2)), mat)


def pouch_shell(s, path, x, y, z, h, w, d, mat):
    """Tapered stand-up pouch with sealed shoulders and a gusseted base."""
    outline=((-0.42,0),(0.42,0),(0.50,.07),(0.50,.76),
             (0.34,.90),(-0.34,.90),(-0.50,.76),(-0.50,.07))
    front_pts=[(x+u*w,y-d/2,z+v*h) for u,v in outline]
    back_pts=[(x+u*w,y+d/2,z+v*h) for u,v in outline]
    s.face(path,front_pts,mat)
    s.face(path,list(reversed(back_pts)),mat)
    for i in range(len(outline)):
        j=(i+1)%len(outline)
        s.face(path,(front_pts[j],front_pts[i],back_pts[i],back_pts[j]),mat)


def lights(s):
    for i, (x, y) in enumerate(((-2.05,1.62),(2.05,1.62),(-2.05,4.26),(2.05,4.26)), 1):
        root=f'07 Ceiling Lights/Light Bar {i:02}'
        s.box(root+'/Metal Housing',(x,y,3.453),(1.88,.163,.079),'frame')
        s.box(root+'/Warm Diffuser',(x,y,3.408),(1.76,.119,.024),'warm')
        for xx in (x-.91,x+.91):
            s.box(root+'/End Caps',(xx,y,3.429),(.053,.166,.035),'cream')


def rack(s, i, x, y):
    root=f'08 Store Shelves/Shelf {i:02}'
    s.box(root+'/Back Panel',(x,y+.222,1.192),(1.64,.061,2.105),'cream')
    s.box(root+'/Kick Panel',(x,y-.201,.191),(1.637,.052,.168),'navy')
    for xx in (x-.815,x+.815):
        for yy in (y-.208,y+.214):
            s.box(root+'/Uprights',(xx,yy,1.193),(.044,.049,2.19),'frame')
        s.box(root+'/Feet',(xx,y,.141),(.09,.50,.052),'dark')
    for z in (.325,.79,1.255,1.72):
        s.box(root+'/Shelves',(x,y-.004,z-.028),(1.615,.456,.056),'white')
        s.box(root+'/Shelf Edge Rails',(x,y-.242,z-.018),(1.617,.028,.060),'teal')
        for j in range(6):
            xx=x-.65+.26*j
            front(s,root+'/Shelf Edge Price Cards',xx,y-.2565,z-.016,.083,.029,'paper')
            front(s,root+'/Shelf Edge Card Rules',xx+.019,y-.2567,z-.016,.029,.006,'dark')
    s.box(root+'/Header Board',(x,y+.164,2.178),(1.611,.100,.146),'navy')
    for j, color in enumerate((('coral','lemon','teal'),('teal','cyan','cream'),('orange','coral','cream'))[i-1]):
        front(s,root+'/Header Markings',x-.62+.143*j,y+.1135,2.176,.102,.047,color)
    front(s,root+'/Header Markings',x+.45,y+.1135,2.176,.42,.016,'cream')


def product(s, root, x, y, z, h, w, kind, base, band):
    if kind == 'box':
        d=w*.64
        s.box(root+'/Carton',(x,y,z+h/2),(w,d,h),base)
        front(s,root+'/Graphic',x,y-d/2-.001,z+h*.60,w*.80,h*.52,band)
        front(s,root+'/Graphic',x,y-d/2-.0015,z+h*.20,w*.52,h*.06,'cream')
        back(s,root+'/Back Info',x,y+d/2+.001,z+h*.52,w*.74,h*.54,'paper')
    elif kind == 'pouch':
        d=w*.45
        pouch_shell(s,root+'/Pouch',x,y,z,h,w,d,base)
        front(s,root+'/Heat Seal',x,y-d/2-.002,z+h*.90,w*.78,h*.10,band)
        front(s,root+'/Graphic',x,y-d/2-.003,z+h*.50,w*.82,h*.52,band)
        front(s,root+'/Graphic',x,y-d/2-.004,z+h*.22,w*.52,h*.06,'cream')
        back(s,root+'/Back Info',x,y+d/2+.001,z+h*.49,w*.72,h*.50,'paper')
    elif kind == 'can':
        r=w*.46
        s.cyl(root+'/Body',(x,y,z+h/2),r,h,base,sides=8)
        s.cyl(root+'/Lid',(x,y,z+h+.005),r*1.026,.010,'steel',sides=8)
        front(s,root+'/Graphic',x,y-r-.001,z+h*.58,w*.72,h*.48,band)
        back(s,root+'/Back Info',x,y+r+.001,z+h*.53,w*.58,h*.52,'paper')
    else:
        r=w*.42
        s.cyl(root+'/Bottle',(x,y,z+h*.43),r,h*.86,base,sides=7)
        s.cyl(root+'/Bottleneck',(x,y,z+h*.90),r*.55,h*.13,base,sides=7)
        s.cyl(root+'/Cap',(x,y,z+h*.985),r*.59,h*.076,band,sides=7)
        front(s,root+'/Label',x,y-r-.001,z+h*.44,w*.70,h*.40,'cream')
        back(s,root+'/Back Info',x,y+r+.001,z+h*.48,w*.58,h*.50,'paper')


def stock(s, i, x, y):
    root=f'09 Grocery/Grocery Set {i:02}'
    palettes=(('red','lemon','cart','cream','pink','teal'),
              ('blue','teal','lemon','cream','orange','coral'),
              ('orange','pink','green','blue','cart','lemon'))
    palette=palettes[i-1]
    rows=(('box','box','box','box','box','pouch'),
          ('pouch','pouch','pouch','box','box','box'),
          ('can','can','can','can','box','box'),
          ('bottle','bottle','box','box','pouch','pouch'))
    for row,z in enumerate((.326,.791,1.256,1.721)):
        for j,kind in enumerate(rows[row]):
            xx=x-.652+.26*j+(0.013 if (row+j)%3==0 else 0)
            yy=y-.135+(.018 if (row+j)%4==0 else 0)
            clr=palette[(j+row)%len(palette)]
            band=('cream','orange','cream','red','cream','teal')[(j+2*row+i)%6]
            if band==clr: band='navy'
            h0={'box':.290,'pouch':.252,'can':.202,'bottle':.312}[kind]
            w0={'box':.205,'pouch':.213,'can':.160,'bottle':.170}[kind]
            h=h0*(.83+.075*((row*2+j)%4))
            w=w0*(.92+.053*((row+j)%3))
            product(s,root+f'/Tier {row+1}/{j+1:02} {kind.title()}',xx,yy,z,h,w,kind,clr,band)


def freezer(s):
    x,y=-2.70,1.05
    root='10 Chest Freezer/Chest Freezer'
    s.box(root+'/Enamel Cabinet',(x,y,.232),(1.53,.79,.252),'white')
    for xx in (x-.729,x+.729):
        s.box(root+'/Enamel Cabinet',(xx,y,.611),(.072,.79,.545),'white')
    for yy in (y-.365,y+.365):
        s.box(root+'/Enamel Cabinet',(x,yy,.611),(1.435,.061,.545),'white')
        s.box(root+'/Rim',(x,yy,.914),(1.56,.063,.066),'frame')
    for xx in (x-.758,x+.758):
        s.box(root+'/Rim',(xx,y,.914),(.056,.681,.066),'frame')
    s.box(root+'/Insulated Liner',(x,y,.643),(1.375,.66,.035),'cream')
    for xx in (x-.69,x+.69):
        s.box(root+'/Kick Base',(xx,y,.134),(.14,.684,.067),'dark')
    for i,xx in enumerate((x-.368,x+.368)):
        rr=root+'/'+('Left Glass Lid' if i==0 else 'Right Glass Lid')
        zz=.943+i*.013
        for y2 in (y-.30,y+.30):
            s.box(rr+'/Sliding Frame',(xx,y2,zz),(.738,.036,.032),'steel')
        for x2 in (xx-.354,xx+.354):
            s.box(rr+'/Sliding Frame',(x2,y,zz),(.028,.568,.032),'frame')
        s.face(rr+'/Glazing',((xx-.341,y-.280,zz+.009),(xx+.341,y-.280,zz+.009),
                              (xx+.341,y+.280,zz+.009),(xx-.341,y+.280,zz+.009)),'glass')
        hx=xx+(.245 if i==0 else -.245)
        s.box(rr+'/Handle',(hx,y-.242,zz+.036),(.122,.032,.033),'black')
    front(s,root+'/Front Graphic',x,y-.396,.730,1.54,.039,'teal')
    front(s,root+'/Front Graphic',x-.407,y-.397,.515,.396,.151,'cyan')
    for j,dz in enumerate((-.032,0,.032)):
        front(s,root+'/Front Graphic',x-.407,y-.398,.515+dz,.25*(1 if j==1 else .67),.010,'navy')
    for j in range(8):
        front(s,root+'/Vent Decal',x+.402+(j-3.5)*.034,y-.397,.473,.017,.145,'dark')
    for row in range(2):
        for j in range(7):
            dx=x-.565+j*.187
            col=('cream','blue','coral','teal','pink','lemon','cart')[(j+3*row)%7]
            dz=.722+.010*((j+row)%3)
            s.box(root+'/Frozen Stock', (dx,y-.163+row*.31,dz), (.135,.179,.14),col,angle=(j%3-1)*.075)


def checkout(s):
    root='11 Checkout/Checkout Counter'
    x,y=1.24,1.16
    s.box(root+'/Laminate Body',(x,y,.532),(1.62,.644,.796),'navy')
    s.box(root+'/Recessed Toe Kick',(x,y+.039,.152),(1.53,.534,.099),'black')
    s.box(root+'/Oak Countertop',(x,y,.950),(1.734,.731,.066),'oak')
    s.box(root+'/Counter Apron',(x,y-.315,.813),(1.62,.037,.076),'teal')
    s.box(root+'/Face Inset',(x,y-.330,.495),(1.398,.018,.446),'cream')
    for j in range(15):
        s.box(root+'/Fluted Face',(x-.643+j*.0919,y-.344,.493),(.020,.020,.414),'oak')
    xx,yy=x-.565,y+.030
    s.box(root+'/POS/Base',(xx,yy,1.009),(.239,.209,.037),'dark')
    s.box(root+'/POS/Stand',(xx,yy,1.087),(.102,.101,.153),'black')
    s.box(root+'/POS/Display',(xx,yy+.038,1.218),(.294,.072,.185),'dark')
    front(s,root+'/POS/Customer Screen',xx,yy+.001,1.227,.198,.100,'cyan')
    front(s,root+'/POS/Customer Screen',xx,yy,1.227,.104,.014,'navy')
    s.box(root+'/POS/Payment Keypad',(x-.249,y-.215,.997),(.112,.158,.037),'dark')
    for j in range(4):
        s.box(root+'/POS/Payment Keypad',(x-.249,y-.258+j*.028,1.017),(.061,.011,.004),'paper')


def oden(s):
    root='12 Oden Warmer/Oden Warmer'
    x,y=1.628,1.079
    s.box(root+'/Steel Body',(x,y,1.088),(.666,.442,.199),'steel')
    s.box(root+'/Broth Tray',(x,y,1.190),(.580,.374,.018),'broth')
    for xx in (x-.307,x+.307):
        s.box(root+'/Tray Rim',(xx,y,1.212),(.039,.419,.058),'steel')
    for yy in (y-.190,y+.190):
        s.box(root+'/Tray Rim',(x,yy,1.212),(.575,.032,.058),'steel')
    for xx in (x-.100,x+.100):
        s.box(root+'/Dividers',(xx,y,1.204),(.012,.352,.042),'steel')
    s.box(root+'/Dividers',(x,y,1.203),(.579,.012,.039),'steel')
    s.cyl(root+'/Control Knob',(x+.204,y-.230,1.067),.038,.032,'rubber',sides=12,axis='y')
    s.cyl(root+'/Heat Lamp',(x-.218,y-.223,1.077),.011,.011,'coral',sides=8,axis='y')
    front(s,root+'/Front Label',x-.072,y-.222,1.097,.177,.024,'navy')
    s.box(root+'/Removable Lid/Steel Panel',(x,y+.218,1.378),(.656,.026,.381),'steel')
    s.box(root+'/Removable Lid/Rubber Grip',(x,y+.178,1.477),(.187,.053,.034),'black')
    for j in range(3):
        xx=x-.19+.19*j
        s.cyl(root+'/Daikon',(xx-.029,y+.083,1.227),.052,.056,'cream',sides=9)
        s.cyl(root+'/Fish Cakes',(xx+.029,y+.086,1.224),.046,.056,'noodle',sides=7)
        s.cyl(root+'/Fish Cakes',(xx-.025,y-.088,1.231),.048,.063,('orange','cart','noodle')[j],sides=8)
        s.cyl(root+'/Eggs',(xx+.040,y-.089,1.227),.039,.050,'cream',sides=9)
        s.rod(root+'/Skewers',(xx-.019,y-.102,1.233),(xx+.037,y-.017,1.338),.006,'oak',sides=6)


def build(s):
    lights(s)
    for i,x in enumerate((-1.87,.10,2.07),1):
        rack(s,i,x,4.30)
        stock(s,i,x,4.30)
    freezer(s)
    checkout(s)
    oden(s)
