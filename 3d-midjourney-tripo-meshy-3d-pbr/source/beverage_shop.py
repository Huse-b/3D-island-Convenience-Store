"""A labelled Hawaiian drinks, spirits and cocktail shop for the open lanai."""
from collections import Counter
import copy
from io import BytesIO
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

GROUP = '26_Hawaiian_Beverage_Shop'
ITEMS = {}
LABELS = {}


def add_geometry(api):
    """Generate new shop stock/furniture, without touching island coordinates."""
    ITEMS.clear(); LABELS.clear()
    box, rod, sphere, face = (api[n] for n in ('box', 'rod', 'sphere', 'face'))
    palette = api['MATERIALS']
    palette.update({
        'Drink / teak': ('97714c', .87), 'Drink / cut teak': ('bf9868', .84),
        'Drink / woven bamboo': ('c5ac79', .96), 'Drink / deep lagoon': ('285e59', .86),
        'Drink / shelf charcoal': ('304d46', .92), 'Drink / chilled cream': ('e3dec8', .8),
        'Drink / steel': ('a9b5ad', .35), 'Drink / dark seal': ('365a55', .89),
        'Drink / brass': ('a59358', .55), 'Drink / clear glass': ('d4ece5', .17),
        'Drink / aqua bottle': ('78bab7', .25), 'Drink / green bottle': ('4d7950', .28),
        'Drink / amber bottle': ('ab753b', .27), 'Drink / dark rum': ('6c4a31', .32),
        'Drink / wine red': ('4f3339', .3), 'Drink / cap cream': ('e4d6ae', .63),
        'Drink / cap black': ('30413a', .57), 'Drink / pineapple': ('e7b84c', .65),
        'Drink / coconut': ('dde4bc', .71), 'Drink / guava': ('dc807b', .64),
        'Drink / soda': ('76aaa0', .53), 'Drink / liquid mai tai': ('d7a146', .24),
        'Drink / liquid blue hawaii': ('3da6bf', .22), 'Drink / liquid colada': ('e9dcad', .36),
        'Drink / ice': ('d8e9e3', .2), 'Drink / lime': ('82a64d', .77),
        'Drink / lime flesh': ('d1d88a', .75), 'Drink / orange': ('e5a14a', .75),
        'Drink / orange flesh': ('efcd7f', .76), 'Drink / mint': ('468653', .9),
        'Drink / pineapple skin': ('a99a4b', .85), 'Drink / coral parasol': ('ce8571', .88),
        'Drink / sage parasol': ('8bb49c', .88), 'Drink / cream parasol': ('e9d9ae', .88),
        'Drink / straw': ('ead9b0', .84), 'Drink / paper napkin': ('eee5cc', .97),
    })

    def item(path, title, category, description):
        p = GROUP + '/' + path
        ITEMS[p] = {'title': title, 'category': category, 'description': description}
        return p

    def label(path, center, size, key, title, subtitle, color, small='ALOHA / ISLAND 24'):
        name = 'Drink / Label ' + key
        palette[name] = ('ffffff', .9)
        LABELS[name] = {'title': title, 'subtitle': subtitle, 'color': color, 'small': small}
        x, y, z = center; w, h = size
        face(path + '/Label', [[x-w/2,y-h/2,z],[x+w/2,y-h/2,z],
                              [x+w/2,y+h/2,z],[x-w/2,y+h/2,z]], name)

    def lathe(path, x, y, z, profile, material, sides=12):
        # Profile has no zero-radius ring: explicit caps avoid degenerate poles.
        rings = [[[x+r*math.cos(i*math.tau/sides),y+h,z+r*math.sin(i*math.tau/sides)]
                  for i in range(sides)] for h, r in profile]
        for a, b in zip(rings, rings[1:]):
            for i in range(sides):
                j=(i+1)%sides
                face(path, [a[i],b[i],b[j],a[j]], material)
        face(path, rings[0], material)
        face(path, rings[-1][::-1], material)

    def can(path, x, y, z, flavor, title, color, english):
        lathe(path+'/Can',x,y,z,[(0,.061),(.018,.069),(.226,.069),(.244,.061)],'Drink / '+flavor)
        rod(path+'/Brushed silver lid',[x,y+.244,z],[x,y+.251,z],.06,'Drink / steel',12)
        box(path+'/Pull tab',[x,y+.256,z],[.023,.009,.035],'Drink / steel')
        label(path,[x,y+.125,z+.0705],[.109,.135],flavor,title,english,color)

    def bottle(path, x, y, z, kind, title, english, color):
        body={'water':'Drink / aqua bottle','beer':'Drink / amber bottle','rum':'Drink / dark rum',
              'whisky':'Drink / amber bottle','wine':'Drink / wine red','gin':'Drink / green bottle'}[kind]
        height=.45 if kind!='beer' else .34
        k=height/.45
        lathe(path+'/Shaped bottle',x,y,z,[(0,.065),(.018*k,.076),(.27*k,.076),
              (.315*k,.065),(.355*k,.031),(.43*k,.031),(.445*k,.034)],body)
        rod(path+'/Sealed cap',[x,y+.435*k,z],[x,y+.461*k,z],.035,
            'Drink / cap cream' if kind in ('rum','whisky') else 'Drink / cap black',12)
        label(path,[x,y+.19*k,z+.077],[.115,.16*k],kind,title,english,color)
        if kind in ('rum','whisky','wine'):
            label(path+'/Neck seal',[x,y+.39*k,z+.032],[.041,.045],kind+' neck',
                  '24','ISLAND',color,small='')

    def shelf(path, cx, width):
        box(path+'/Quiet back',[cx,1.5,-5.76],[width,2.58,.055],'Drink / shelf charcoal')
        for x in (cx-width/2+.04,cx+width/2-.04):
            box(path+'/Teak upright',[x,1.5,-5.43],[.08,2.60,.66],'Drink / teak')
        for y in (.36,1.06,1.76,2.46):
            box(path+'/Timber display shelf',[cx,y,-5.43],[width,.075,.65],'Drink / cut teak')
            box(path+'/Shelf lip',[cx,y+.052,-5.08],[width,.045,.045],'Drink / teak')
        box(path+'/Lower cabinet',[cx,.18,-5.43],[width,.30,.65],'Drink / woven bamboo')

    # The centre circulation aisle remains clear, with all tall stock at the rear.
    shelving=item('Fixtures/Spirits display','热带酒类陈列架','店铺设施','木质分区酒架，陈列啤酒、朗姆、威士忌、葡萄酒及金酒。')
    shelf(shelving,-.50,2.05);shelf(shelving,2.18,2.35)
    label(shelving+'/Beer header',[-.5,2.76,-5.06],[1.84,.27],'beer header','BEER & RUM','啤酒  /  朗姆酒','#c7b985')
    label(shelving+'/Spirits header',[2.18,2.76,-5.06],[2.10,.27],'spirits header','ISLAND SPIRITS','威士忌  /  葡萄酒  /  金酒','#d1b68a')
    families=[('beer','海岛啤酒','ISLAND LAGER','#bd9a4d'),
              ('rum','深色朗姆','DARK RUM','#b5845a'),
              ('whisky','岛风威士忌','ISLAND WHISKY','#ba8e5d'),
              ('wine','热带红葡萄酒','RED WINE','#b77775'),
              ('gin','植物金酒','BOTANICAL GIN','#7fa88c')]
    # 33 individual bottles, grouped by category, with small space between labels.
    bottle_count=0
    for row, y in enumerate((.40,1.10,1.80)):
        for col in range(5):
            kind,title,eng,color=families[0 if row==0 else 1]
            p=item(f'Spirits/Left row {row+1}/Bottle {col+1:02}',title,'酒类',f'{title}瓶装陈列，木架分区摆放；适合查看瓶型与标签。')
            bottle(p,-1.28+col*.39,y,-5.39,kind,title,eng,color);bottle_count+=1
        for col in range(6):
            kind,title,eng,color=families[2+row%3]
            p=item(f'Spirits/Right row {row+1}/Bottle {col+1:02}',title,'酒类',f'{title}瓶装陈列，标签与封口独立建模。')
            bottle(p,1.23+col*.38,y,-5.39,kind,title,eng,color);bottle_count+=1

    fridge=item('Fixtures/Cold drinks cabinet','冷饮展示柜','店铺设施','浅色通风冷饮柜，透明柜门内陈列果汁、椰子水、苏打水与矿泉水。')
    fx,fz=-2.87,-5.20
    box(fridge+'/Cabinet body',[fx,1.43,fz],[1.52,2.68,.85],'Drink / chilled cream')
    box(fridge+'/Dark insulated recess',[fx,1.45,fz+.448],[1.32,2.35,.025],'Drink / deep lagoon')
    for yy in (.39,1.00,1.61,2.22):
        box(fridge+'/Cold shelf',[fx,yy,fz+.66],[1.27,.045,.49],'Drink / steel')
    for xx in (fx-.68,fx+.68):
        box(fridge+'/Frame upright',[xx,1.45,fz+.93],[.065,2.38,.08],'Drink / dark seal')
    for yy in (.265,2.64):
        box(fridge+'/Frame crosspiece',[fx,yy,fz+.93],[1.42,.065,.08],'Drink / dark seal')
    # Keep the glazed door on the display frame and immediately in front of
    # the shelf lips; the earlier forward offset made it read as detached.
    box(fridge+'/Clear front glass',[fx,1.45,fz+.917],[1.29,2.29,.018],'Drink / clear glass')
    box(fridge+'/Long handle',[fx+.57,1.43,fz+.949],[.028,.64,.043],'Drink / cut teak')
    for i in range(10):
        box(fridge+'/Vent grille',[fx-.57+i*.127,.16,fz+.45],[.063,.055,.015],'Drink / dark seal')
    label(fridge+'/Header',[fx,2.82,fz+.46],[1.47,.29],'cold header','COLD DRINKS','果汁  /  椰子水  /  苏打水','#a1bbae')
    drink_count=0
    flavors=[('pineapple','菠萝果汁','#e4bc61','PINEAPPLE'),('coconut','椰子水','#abc1a0','COCONUT WATER'),
             ('guava','番石榴果汁','#db9a8f','GUAVA'),('soda','海岛苏打','#89b4ae','SPARKLING')]
    for row,y in enumerate((.43,1.04,1.65)):
        for col in range(4):
            flavor,title,color,eng=flavors[(row+col)%4]
            p=item(f'Cold drinks/Chilled row {row+1}/Can {col+1:02}',title,'清凉饮料',f'冰镇{title}，罐身与拉环独立建模。')
            can(p,fx-.45+col*.30,y,fz+.68,flavor,title,color,eng);drink_count+=1
    for col in range(4):
        p=item(f'Cold drinks/Water/Bottle {col+1:02}','矿泉水','清凉饮料','清爽瓶装矿泉水，浅蓝色瓶身。')
        bottle(p,fx-.45+col*.30,2.26,fz+.68,'water','矿泉水','MINERAL WATER','#a5c2c3');drink_count+=1

    # A front-facing timber service bar anchors the open shop, clear of entry x=-.75.
    counter=item('Fixtures/Tiki service bar','夏威夷调酒吧台','店铺设施','竹编饰面与木质工作台，设有水槽、调酒壶、冰桶与鸡尾酒展示。')
    bx,bz=2.34,-1.30
    box(counter+'/Recessed toe kick',[bx,.12,bz],[2.45,.18,.72],'Drink / deep lagoon')
    box(counter+'/Woven bamboo cabinet',[bx,.57,bz],[2.56,.90,.83],'Drink / woven bamboo')
    box(counter+'/Thick oiled teak top',[bx,1.073,bz],[2.78,.115,1.01],'Drink / cut teak')
    for xx in np.linspace(bx-1.23,bx+1.23,28):
        box(counter+'/Bamboo front ribs',[float(xx),.59,bz+.425],[.025,.77,.028],'Drink / teak')
    for yy in (.20,.98):
        box(counter+'/Teal frame rails',[bx,yy,bz+.445],[2.60,.055,.045],'Drink / deep lagoon')
    rod(counter+'/Brass foot rail',[bx-1.20,.20,bz+.65],[bx+1.20,.20,bz+.65],.025,'Drink / brass',10)
    for xx in (bx-.95,bx+.95):
        rod(counter+'/Foot rail bracket',[xx,.20,bz+.42],[xx,.20,bz+.65],.018,'Drink / brass',8)
    label(counter+'/Front sign',[bx,.62,bz+.47],[1.05,.40],'bar front','ALOHA BAR','FRESH  /  MIXED  /  CHILLED','#a8baa0')

    menu=item('Fixtures/Cocktail menu','热带调酒菜单','店铺设施','Mai Tai、Blue Hawaii、Piña Colada 三款热带调制酒。')
    box(menu+'/Bamboo menu backing',[2.65,2.61,-4.74],[1.95,.88,.055],'Drink / teak')
    label(menu,[2.65,2.61,-4.70],[1.80,.76],'cocktail menu','COCKTAILS','MAI TAI  /  BLUE HAWAII\nPINA COLADA','#9aafa0','夏威夷调制酒 / MADE FRESH')

    def fruit_wheel(path,x,y,z,radius,kind):
        mat='Drink / lime' if kind=='lime' else 'Drink / orange'
        flesh='Drink / lime flesh' if kind=='lime' else 'Drink / orange flesh'
        rod(path+'/Fruit rind',[x,y,z-.011],[x,y,z+.011],radius,mat,14)
        rod(path+'/Fruit flesh',[x,y,z+.012],[x,y,z+.015],radius*.81,flesh,14)
        for i in range(6):
            a=i*math.tau/6
            rod(path+'/Citrus segment',[x,y,z+.017],[x+math.cos(a)*radius*.72,y+math.sin(a)*radius*.72,z+.017],.0028,
                'Drink / paper napkin',5)

    def parasol(path,x,y,z,radius,color):
        rod(path+'/Parasol stick',[x,y-.20,z],[x,y+.11,z],.004,'Drink / straw',6)
        for i in range(12):
            a,b=i*math.tau/12,(i+1)*math.tau/12
            face(path+'/Paper umbrella',[[x,y+.12,z],[x+radius*math.cos(a),y+.065,z+radius*math.sin(a)],
                 [x+radius*math.cos(b),y+.065,z+radius*math.sin(b)]],'Drink / '+color)

    def cocktail(path,x,y,z,kind):
        color={'mai tai':'Drink / liquid mai tai','blue hawaii':'Drink / liquid blue hawaii','colada':'Drink / liquid colada'}[kind]
        box(path+'/Linen coaster',[x,y+.004,z],[.29,.008,.28],'Drink / paper napkin')
        if kind=='mai tai':
            lathe(path+'/Glass tumbler',x,y+.01,z,[(0,.082),(.018,.091),(.29,.104)],'Drink / clear glass',16)
            lathe(path+'/Amber cocktail',x,y+.03,z,[(0,.079),(.23,.095)],color,16)
            top=.30
        elif kind=='blue hawaii':
            lathe(path+'/Tall hurricane glass',x,y+.01,z,[(0,.085),(.018,.085),(.032,.040),(.09,.034),(.14,.070),(.27,.092),(.36,.071)],'Drink / clear glass',16)
            lathe(path+'/Turquoise cocktail',x,y+.15,z,[(0,.066),(.12,.087),(.19,.071)],color,16)
            top=.37
        else:
            lathe(path+'/Rounded colada goblet',x,y+.01,z,[(0,.085),(.018,.085),(.035,.032),(.105,.031),(.14,.075),(.23,.103),(.34,.086)],'Drink / clear glass',16)
            lathe(path+'/Cream pineapple cocktail',x,y+.15,z,[(0,.071),(.08,.096),(.17,.083)],color,16)
            top=.35
        for dx,dz in ((-.035,-.02),(.028,.025)):
            box(path+'/Ice cubes',[x+dx,y+top-.035,z+dz],[.045,.038,.045],'Drink / ice',.3)
        rod(path+'/Bamboo straw',[x+.035,y+.09,z-.02],[x+.075,y+top+.19,z-.005],.006,'Drink / straw',7)
        fruit_wheel(path,x-.076,y+top+.018,z+.035,.064,'lime' if kind=='blue hawaii' else 'orange')
        if kind in ('mai tai','colada'):
            parasol(path,x-.060,y+top+.105,z-.022,.108,'coral parasol' if kind=='mai tai' else 'cream parasol')
        if kind=='colada':
            sphere(path+'/Pineapple garnish',[x+.082,y+top+.027,z+.025],[.035,.072,.019],'Drink / pineapple',8,4)
            for dz in (-.012,.006):
                face(path+'/Pineapple crown',[[x+.062,y+top+.065,z+dz],[x+.075,y+top+.155,z+dz],[x+.105,y+top+.08,z+dz]],'Drink / mint')
        else:
            for j in range(2):
                sphere(path+'/Fresh mint garnish',[x-.02+j*.035,y+top+.035,z-.04],[.027,.012,.042],'Drink / mint',8,4)

    cocktails=[('mai tai','Mai Tai 迈泰','朗姆酒与热带果香，琥珀色酒液、冰块、柑橘与纸伞装饰。'),
               ('blue hawaii','Blue Hawaii 蓝色夏威夷','蓝色热带调制酒，飓风杯、青柠片与吸管。'),
               ('colada','Piña Colada 椰林飘香','奶油色椰香菠萝调制酒，圆杯配菠萝装饰和纸伞。')]
    for i,(kind,title,description) in enumerate(cocktails):
        p=item(f'Cocktails/{kind.title()}',title,'现调鸡尾酒',description)
        cocktail(p,1.45+i*.59,1.135,-1.08,kind)
    # Small name cards sit in front of the three prepared drinks.
    for i,short in enumerate(('MAI TAI','BLUE HAWAII','PINA COLADA')):
        label(GROUP+'/Menu cards/'+short,[1.45+i*.59,1.18,-.827],[.44,.092],'card '+short,short,'','#ddd4af','')

    shaker=item('Bar tools/Cocktail shaker','不锈钢调酒壶','吧台设备','三段式调酒壶与量酒器，放在吧台工作区。')
    lathe(shaker+'/Shaker body',3.25,1.135,-1.52,[(0,.075),(.02,.081),(.24,.058),(.27,.041)],'Drink / steel',14)
    rod(shaker+'/Shaker cap',[3.25,1.40,-1.52],[3.25,1.46,-1.52],.042,'Drink / steel',12)
    lathe(shaker+'/Double jigger',3.49,1.135,-1.52,[(0,.037),(.07,.021),(.15,.049)],'Drink / brass',12)
    ice=item('Bar tools/Ice bucket','冰桶与夹钳','吧台设备','木质把手冰桶，内有冰块；与调酒壶组成调制酒工作区。')
    lathe(ice+'/Ice pail',3.29,1.135,-1.06,[(0,.105),(.20,.145)],'Drink / steel',14)
    rod(ice+'/Ice surface',[3.29,1.30,-1.06],[3.29,1.31,-1.06],.129,'Drink / ice',14)
    for dx,dz in ((-.06,-.02),(.03,-.04),(.05,.035),(-.02,.06)):
        box(ice+'/Ice pieces',[3.29+dx,1.325,-1.06+dz],[.063,.043,.06],'Drink / ice',.4)
    rod(ice+'/Tongs arm',[3.39,1.34,-1.07],[3.54,1.36,-1.01],.008,'Drink / steel',6)
    rod(ice+'/Tongs arm',[3.39,1.34,-1.07],[3.53,1.36,-.97],.008,'Drink / steel',6)
    sink=item('Bar tools/Bar sink','小型调酒水槽','吧台设备','台面内嵌水槽和弯管水龙头。')
    box(sink+'/Dark recessed basin',[1.42,1.138,-1.63],[.42,.025,.23],'Drink / dark seal')
    for xx in (1.19,1.65):box(sink+'/Sink rim',[xx,1.149,-1.63],[.02,.023,.27],'Drink / steel')
    for zz in (-1.77,-1.49):box(sink+'/Sink rim',[1.42,1.149,zz],[.48,.023,.02],'Drink / steel')
    rod(sink+'/Tap upright',[1.42,1.14,-1.82],[1.42,1.40,-1.82],.016,'Drink / steel',9)
    rod(sink+'/Tap spout',[1.42,1.40,-1.82],[1.42,1.40,-1.65],.016,'Drink / steel',9)
    # Replace the former coffee-cup objects on the lanai counter with cold drinks.
    supports=item('Fixtures/Lanai counter supports','临海座位木吧台','店铺设施','保留原有窗边木吧台和高脚凳，并以落地木腿支撑半开放侧面的桌板。')
    for zz in (-2.23,-3.67):
        box(supports+'/Solid timber legs',[-3.65,.52275,zz],[.075,.8135,.075],'Drink / teak')
    box(supports+'/Counter support beam',[-3.65,.884,-2.95],[.095,.09,1.59],'Drink / teak')
    for i,kind in enumerate(('blue hawaii','colada')):
        title='海风座位上的'+('蓝色夏威夷' if i==0 else '椰林飘香')
        p=item(f'Lanai drinks/Prepared glass {i+1}',title,'现调鸡尾酒','左侧海风座位的热带冷饮。')
        cocktail(p,-3.46,1.001,-2.65-i*.84,kind)
    triangles=sum(len(t) for p,m in api['G'].items() if p.startswith(GROUP) for t in m.values())
    return {'group':GROUP,'style':'Hawaiian open-air drinks and cocktail bar','products':bottle_count+drink_count+5,
            'stocked_bottles':bottle_count,'cold_drinks':drink_count,'prepared_cocktails':5,
            'interactive_items':len(ITEMS),'categories':dict(Counter(v['category'] for v in ITEMS.values())),
            'geometry_triangles':triangles,'circulation_aisle_xz':[[-1.35,-4.65],[-.10,.65]],
            'fridge_door_fit':{'shelf_to_glass_gap_m':.003,'glass_inside_frame':True,'handle_to_glass_gap_m':.001}}


def _label_image(spec):
    width,height=768,384
    image=Image.new('RGB',(width,height),'#f3edda');draw=ImageDraw.Draw(image)
    color=spec['color'];draw.rectangle((14,14,width-15,height-15),outline=color,width=14)
    draw.rectangle((35,35,width-36,94),fill=color)
    path=Path('C:/Windows/Fonts/msyh.ttc')
    def font(size):
        return ImageFont.truetype(str(path),size) if path.exists() else ImageFont.load_default()
    def fit(text,max_size,width):
        size=max_size
        while size>14 and draw.textbbox((0,0),text,font=font(size))[2]>width:size-=2
        return font(size)
    small=spec.get('small','ALOHA / ISLAND 24')
    draw.text((width/2,64),small,font=fit(small,29,660),fill='#264b43',anchor='mm')
    title=spec['title'];draw.text((width/2,170),title,font=fit(title,76,665),fill='#264b43',anchor='mm')
    lines=spec['subtitle'].split('\n')
    for i,line in enumerate(lines):
        draw.text((width/2,258+i*43),line,font=fit(line,35,660),fill='#56746a',anchor='mm')
    draw.line((width*.25,329,width*.75,329),fill=color,width=5)
    data=BytesIO();image.save(data,format='PNG',optimize=True)
    return data.getvalue()


def redesign(doc, binary):
    """Remove grocery-era fittings, embed product labels and clickable metadata."""
    binary=bytearray(binary)
    cleared=[]
    for node in doc['nodes']:
        name=node.get('name','').replace('_',' ')
        if any(name.startswith(prefix) for prefix in ('08 Store Shelves','09 Grocery','10 Chest Freezer','11 Checkout','12 Oden Warmer')):
            node.pop('mesh',None);node['children']=[];cleared.append(node.get('name'))
        path=node.get('extras',{}).get('assetPath','')
        if path.replace('_',' ').startswith('13 Cozy Details/Counter Objects') and path.count('/')==1:
            node.pop('mesh',None);node['children']=[];cleared.append('13/Counter Objects')
        if path in ITEMS:
            node.setdefault('extras',{})['beverageItem']=ITEMS[path]
    # The street machine now sells only soft drinks. Preserve the named stock,
    # buttons and pickup hierarchy so its existing interaction remains usable.
    vending_specs={
        'bottle':('椰子水','COCONUT WATER','#abc1a0','coconut','Drink / coconut'),
        'can':('菠萝苏打','PINEAPPLE SODA','#e4bc61','vending soda','Drink / pineapple'),
        'pouch':('番石榴果汁','GUAVA JUICE','#db9a8f','guava','Drink / guava'),
        'box':('热带果汁','TROPICAL JUICE','#a9bc96','vending juice','Drink / coconut'),
    }
    for kind,(title,english,color,key,body) in vending_specs.items():
        name='Drink / Label '+key
        if name not in LABELS:
            LABELS[name]={'title':title,'subtitle':english,'color':color,'small':'ALOHA / COLD DRINKS'}
            doc['materials'].append({'name':name,'pbrMetallicRoughness':{'baseColorFactor':[1,1,1,1],
                                        'roughnessFactor':.9,'metallicFactor':0}})
    material_ids={m.get('name'):i for i,m in enumerate(doc['materials'])}
    vending={}
    for node in doc['nodes']:
        path=node.get('extras',{}).get('assetPath','')
        normalized=path.replace('_',' ')
        if not normalized.startswith('14 Vending Machine/Slots/Item '):continue
        item_name=normalized.split('/')[2]
        slot=item_name.split(' ')[-1]
        kind='bottle' if slot.startswith('A') else 'can' if slot.startswith('B') else 'box' if slot.startswith('D') or slot=='E2' else 'pouch'
        title,english,color,key,body=vending_specs[kind]
        vending[slot]={'title':title,'kind':kind,'alcohol':False}
        if normalized.count('/')==2:node.setdefault('extras',{})['beverageVending']=vending[slot]
        if 'mesh' not in node:continue
        mesh=copy.deepcopy(doc['meshes'][node['mesh']]);node['mesh']=len(doc['meshes']);doc['meshes'].append(mesh)
        leaf=normalized.split('/')[-1]
        for primitive in mesh['primitives']:
            name=doc['materials'][primitive.get('material',0)].get('name','')
            if name in ('label_pantry','label_back'):
                primitive['material']=material_ids['Drink / Label '+key]
            elif leaf in ('Bottle','Bottleneck','Body','Pouch','Carton'):
                primitive['material']=material_ids[body]
    doc.setdefault('samplers',[]).append({'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071})
    sampler=len(doc['samplers'])-1
    label_materials={}
    for i,material in enumerate(doc['materials']):
        name=material.get('name','')
        if name=='Drink / clear glass':
            material['alphaMode']='BLEND';material['doubleSided']=True
            material['pbrMetallicRoughness']['baseColorFactor'][3]=.14
        if name=='Drink / ice':
            material['pbrMetallicRoughness']['roughnessFactor']=.25
        if name not in LABELS:continue
        png=_label_image(LABELS[name]);binary.extend(b'\0'*(-len(binary)%4));offset=len(binary);binary.extend(png)
        doc.setdefault('bufferViews',[]).append({'buffer':0,'byteOffset':offset,'byteLength':len(png)})
        doc.setdefault('images',[]).append({'name':name,'bufferView':len(doc['bufferViews'])-1,'mimeType':'image/png'})
        doc.setdefault('textures',[]).append({'sampler':sampler,'source':len(doc['images'])-1})
        material['pbrMetallicRoughness'].update(baseColorFactor=[1,1,1,1],baseColorTexture={'index':len(doc['textures'])-1})
        material['doubleSided']=True
        label_materials[i]=name
    # Generated labels are front-facing XY quads, hence their UVs are unambiguous.
    for mesh in doc['meshes']:
        for primitive in mesh['primitives']:
            if primitive.get('material') not in label_materials:continue
            a=doc['accessors'][primitive['attributes']['POSITION']];view=doc['bufferViews'][a['bufferView']]
            offset=view.get('byteOffset',0)+a.get('byteOffset',0)
            pos=np.frombuffer(binary,dtype='<f4',count=a['count']*3,offset=offset).reshape(-1,3).copy()
            lo,hi=pos[:,:2].min(0),pos[:,:2].max(0)
            uv=np.asarray((pos[:,:2]-lo)/np.maximum(hi-lo,1e-6),dtype='<f4');uv[:,1]=1-uv[:,1]
            binary.extend(b'\0'*(-len(binary)%4));offset=len(binary);binary.extend(uv.tobytes())
            doc['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':uv.nbytes,'target':34962})
            doc['accessors'].append({'bufferView':len(doc['bufferViews'])-1,'componentType':5126,'count':len(uv),'type':'VEC2'})
            primitive['attributes']['TEXCOORD_0']=len(doc['accessors'])-1
    binary.extend(b'\0'*(-len(binary)%4));doc['buffers'][0]['byteLength']=len(binary)
    report={'replaced_legacy_groups':sorted(set(cleared)),'product_label_textures':len(label_materials),
            'clickable_items':len(ITEMS),'categories':dict(Counter(v['category'] for v in ITEMS.values())),
            'vending_soft_drinks':vending,
            'products':[{'assetPath':p,**v} for p,v in ITEMS.items()]}
    doc.setdefault('extras',{})['beverage_shop']=report
    return report,binary
