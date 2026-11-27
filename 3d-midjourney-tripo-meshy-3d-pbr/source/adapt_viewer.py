from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
ORIGINAL=HERE/'viewer-base.js'
js=ORIGINAL.read_text(encoding='utf-8')
js=js.replace("import { RoomEnvironment } from 'rain-room';",'')
js=js.replace('new THREE.PerspectiveCamera(43,1,.035,100)','new THREE.PerspectiveCamera(43,1,.035,650)')
js=js.replace('new THREE.Vector3(9.4,5.3,14.0),heroTarget=new THREE.Vector3(0,1.35,-.6)','new THREE.Vector3(46,33,39),heroTarget=new THREE.Vector3(0,-.7,2)')
js=js.replace('controls.maxDistance=28','controls.maxDistance=innerWidth<720?200:82')
js=js.replace('model=gltf.scene;scene.add(model);', "model=gltf.scene;for(const g of [...model.children])if(g.name.startsWith('20_'))model.remove(g);scene.add(model);")
js=js.replace("controls.maxDistance=interior ? 5 : 28", "controls.maxDistance=interior ? 5 : (innerWidth<720?200:82)")
js=js.replace('key.position.set(-5,10,6)','key.position.set(-12,23,14)')
js=js.replace('left:-10,right:10,top:10,bottom:-10,near:.2,far:35','left:-26,right:26,top:26,bottom:-26,near:.2,far:75')
js=js.replace('key.shadow.mapSize.set(2048,2048)','key.shadow.mapSize.set(4096,4096)')
js=js.replace("const pmrem=new THREE.PMREMGenerator(renderer),room=new RoomEnvironment();\nscene.environment=pmrem.fromScene(room,.04).texture;room.dispose();pmrem.dispose();",'// The procedural daylight environment is created below for the whole scene.')
start=js.index('// ---- 暖色夜空')
end=js.index('let model,doorGroup',start)
js=js[:start]+(HERE/'tropical-environment.js').read_text(encoding='utf-8')+'\n'+js[end:]
start=js.index('const practicals=[];')
end=js.index('// One daylight environment',start)
js=js[:start]+(HERE/'soft-lighting.js').read_text(encoding='utf-8')+'\n'+js[end:]
start=js.index('const assetLabels=')
end=js.index('const insideViews=',start)
js=js[:start]+'''const assetLabels={
 '01':['店面建筑','Convenience store'],'02':['自动滑门','Sliding doors'],'03':['玻璃橱窗','Glazing'],'04':['店铺招牌','Store sign'],
 '05':['门口台阶','Entry threshold'],'07':['室内灯具','Ceiling lights'],'08':['陈列货架','Shelves'],'09':['包装货品','Groceries'],
 '10':['卧式冰柜','Chest freezer'],'11':['收银台','Checkout'],'12':['关东煮机','Oden warmer'],'13':['温馨陈设','Cozy details'],'14':['零食售货机','Snack vending'],
 '15':['海湾与弧形沙滩','Bay coastline'],'16':['棕榈树林','Palm trees'],'18':['店前木平台','Store terrace'],'19':['海岸绿植与礁石','Coastal details'],'21':['夏威夷半开放木亭','Hawaiian lanai'],'22':['柔光室内灯具','Diffuse lighting'],'23':['遮阳伞与沙滩休憩','Beach lounge'],'24':['冲浪装备','Surf equipment'],'25':['微缩场景底座','Diorama base'],'26':['饮品、酒与鸡尾酒吧台','Island drinks and cocktails'],'27':['热带海鱼','Reef fish']};
const views={hero:[heroPosition.toArray(),heroTarget.toArray()],front:[[8,5.8,12],[0,1.7,-1.5]],park:[[17,11,19],[6.2,.4,6]],beach:[[25,18,19],[0,.3,5.2]],surf:[[17,13,30],[0,.25,9.5]],fish:[[-2,6.5,17],[-2,-.7,10]],cutaway:[[8.4,10.8,9],[0,.65,-2.75]],vending:[[4.85,1.05,2.85],[4.85,.98,.90]],umbrella:[[-3.78,1.48,4.12],[-2.83,.55,.85]]};
''' +js[end:]
start=js.index('function applyMode(){')
end=js.index('function setRoof(',start)
js=js[:start]+'''function applyMode(){
 document.body.dataset.light=night?'sunny':'soft';document.body.dataset.mode=mode;document.body.dataset.vending=String(vendingFocused);document.body.dataset.umbrella=String(umbrellaFocused);
 scene.background=new THREE.Color(0xe9f1ee);scene.fog=null;scene.environmentIntensity=.46;
 hemi.color.set(0xe6eff2);hemi.groundColor.set(0xc3baa6);hemi.intensity=night?.32:.48;
 key.intensity=night?2.5:1.95;key.color.set(0xfff4e5);fill.intensity=.10;fill.color.set(0xd9e8ed);street.intensity=0;
 for(const l of practicals)l.intensity=l.userData.designIntensity;
 renderer.toneMappingExposure=.85;rain.visible=false;oceanUniforms.uMotion.value=weather&&!reducedMotion?1:0;
 for(const m of materials)if(m.emissive&&m.userData.emits)m.emissiveIntensity=(m.name.startsWith('Light /')||m.name==='Island pendant soft diffuser')?1:m.name==='warm'?.65:.24;
 $('night').classList.toggle('active',night);$('studio').classList.toggle('active',!night);$('weather').classList.toggle('active',weather);
 $('night').setAttribute('aria-pressed',String(night));$('studio').setAttribute('aria-pressed',String(!night));$('weather').setAttribute('aria-pressed',String(weather));
 $('scene-mode').textContent=mode==='interior'?'店内 · 慢慢挑选':vendingFocused?'海岛 · 售货机':umbrellaFocused?'海岛 · 门口雨伞':'晴天 · 热带海岛';
 $('intro-title').textContent=mode==='interior'?'Aloha，来喝一杯':'晴天，来海岛歇一会儿';$('intro-copy').textContent=mode==='interior'?'冷饮、瓶装酒与热带鸡尾酒。':'半开放夏威夷饮品店 · 浅海鱼群';
 $('interaction-hint').textContent=mode==='interior'?'拖动环视 · 点击货品查看 · Esc 返回':vendingFocused?'点投币口投入 ¥5 · 点货道购买 · 点取货口取走 · Esc 返回':umbrellaFocused?'点击雨伞取用或展开 · 点迎宾牌归还 · Esc 返回':'拖动环绕海岛 · 滚轮拉近 · 点击店门进入';
 canvas.setAttribute('aria-label',mode==='interior'?'夏威夷半开放饮品店，可点击饮料、酒类和鸡尾酒查看。':'晴天海岛三维场景。开放冲浪海湾、弧形沙滩和夏威夷半开放饮品店，浅海中有游动鱼群。拖动旋转或点击开放门廊进入。');
 $('enter').hidden=mode==='interior';$('exit').hidden=mode!=='interior';$('outside-views').hidden=mode==='interior';$('inside-views').hidden=mode!=='interior';$('objects').hidden=mode!=='interior';
 $('rotate').disabled=mode==='interior'||transitioning;$('roof').disabled=mode==='interior'||transitioning;
}
''' +js[end:]
js=js.replace("assetLabels[i]||", "assetLabels[group.name.slice(0,2)]||")
js=js.replace("if(o.name==='Roof')o.visible=visible;", "if(o.name==='Roof'||o.name==='Island_Roof')o.visible=visible;")
js=js.replace("['01','02','03','07','08','09','10','11','12','13','14']", "['01','02','03','07','08','09','10','11','12','13','14','21','22']")
js=js.replace('if(doorLeft)doorLeftX=', 'collectStoreLights(model);if(doorLeft)doorLeftX=')
js=js.replace("'24 小时，暖光常在'", "'晴空与海风 · 欢迎光临'")
js=js.replace("'走回雨夜街边'", "'回到晴天海岛'")
js=js.replace("'画面较慢，已自动关闭光追质感（可手动重新开启）'", "'已切换流畅显示，可重新开启阴影'")
js=js.replace('if(rain.visible){', 'if(false){')
js=js.replace(' renderMain(dt);watchFrameCost();', ''' if(!reducedMotion){oceanUniforms.uTime.value+=dt;shoreWaveUniforms.uTime.value+=dt;}
 renderMain(dt);watchFrameCost();''')
# Responsive all-island view. Interior and close-up cameras retain their exact paths.
js=js.replace('const heroPosition=', 'const heroPosition=')
js=js.replace("function resize(){renderer", "function resize(){renderer")
js=js.replace("camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();resizeInspector();", """camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();
 const portrait=innerWidth<720;const hp=portrait?[112,81,95]:[46,33,39];heroPosition.set(...hp);views.hero[0]=hp;
 if(!model){camera.position.copy(heroPosition);controls.target.copy(heroTarget);}
 resizeInspector();""")
js=js.replace("camera,controls,jump,enterStore", "camera,controls,ocean,oceanUniforms,practicals,jump,enterStore")
js=js.replace("camera,controls,ocean,oceanUniforms,practicals,jump", "camera,controls,key,hemi,fill,daylightDirection,ocean,oceanUniforms,shoreWave,shoreWaveUniforms,practicals,jump")
js=js.replace("const hotspot=$('door-hotspot'),p=", "const hotspot=$('door-hotspot'),p=")
js=js.replace("&&camera.position.z>.4;", "&&camera.position.z>.4&&camera.position.distanceTo(doorWorld)<24;")
# The open lanai has no sliding door geometry. Its entry is a ray/plane area.
js=js.replace("||!doorLeft||!doorRight",'')
js=js.replace("'门开了，请进'","'Aloha，欢迎进来'")
js=js.replace("点击店门进入",'点击开放门廊进入')
js=js.replace("晴天 · 热带海岛",'晴天 · 夏威夷饮品店')
js=js.replace("const insideViews=",'const insideViews=')
start=js.index('const insideViews=');end=js.index('const lastSafeCamera=',start)
js=js[:start]+'''const insideViews={welcome:[[-.75,1.62,-1.70],[1.3,1.4,-3.3]],shelves:[[-.4,1.65,-2.55],[.7,1.65,-5.55]],bar:[[.2,1.6,-.30],[2.55,1.18,-1.4]],seating:[[-2.0,1.62,-2.0],[-3.35,1.15,-3.0]]};
'''+js[end:]
start=js.index('function onDoor(x,y){');end=js.index('function onUmbrella(',start)
js=js[:start]+'''function onDoor(x,y){return onLanaiEntry(x,y);}
'''+js[end:]
js=js.replace("function inspectorTargetFor(object){", "function inspectorTargetFor(object){const drink=beverageTarget(object);if(drink)return drink;")
start=js.index('function buildObjectCatalog(){');end=js.index('function renderObjectCatalog(){',start)
js=js[:start]+'''function buildObjectCatalog(){buildBeverageCatalog();}
'''+js[end:]
js=js.replace("'14','21','22']", "'14','21','22','26']")
js=js.replace('collectStoreLights(model);', 'collectStoreLights(model);setupMarineLife(model,gltf.animations);setupHawaiianShop(model);')
js=js.replace('let model,doorGroup', (HERE/'marine-life.js').read_text(encoding='utf-8')+'\n'+(HERE/'hawaiian-viewer.js').read_text(encoding='utf-8')+'\nlet model,doorGroup')
js=js.replace(' renderMain(dt);watchFrameCost();', ' updateMarineLife(dt);renderMain(dt);watchFrameCost();')
js=js.replace('camera,controls,key,hemi,fill,daylightDirection,', 'camera,controls,getMarineState,setMarineMotion,key,hemi,fill,daylightDirection,')
js=js.replace("const VEND_PRODUCT={bottle:{name:'焙茶饮',price:5},can:{name:'柚子气泡汽水',price:6},pouch:{name:'海盐米脆',price:4},box:{name:'味噌热汤碗',price:8}};", "const VEND_PRODUCT={bottle:{name:'椰子水',price:5},can:{name:'菠萝苏打',price:6},pouch:{name:'番石榴果汁',price:4},box:{name:'热带果汁盒',price:8}};")
js=js.replace("$('night').onclick=", "$('marine').onclick=()=>{const on=!getMarineState().enabled;setMarineMotion(on);$('marine').classList.toggle('active',on);$('marine').setAttribute('aria-pressed',String(on));};$('night').onclick=")
# Empty legacy groups remain as GLB anchors but do not add empty UI rows.
js=js.replace("const row=document.createElement('label');row.className='asset';", "if(n===0)return;const row=document.createElement('label');row.className='asset';")
js=js.replace("inspectorScene.background=new THREE.Color(0x182126);inspectorScene.environment=scene.environment;", "inspectorScene.background=new THREE.Color(0xe7eee4);inspectorScene.environment=scene.environment;inspectorScene.environmentIntensity=.6;")
js=js.replace('inspectorRenderer.toneMappingExposure=1.12','inspectorRenderer.toneMappingExposure=.85')
js=js.replace('new THREE.HemisphereLight(0xfff0d4,0x273238,1.45)','new THREE.HemisphereLight(0xe6eff2,0xc3baa6,.5)')
js=js.replace('new THREE.DirectionalLight(0x91b7c8,.85)','new THREE.DirectionalLight(0xd9e8ed,.15)')
# Remove the retired entry-rain-umbrella feature inherited from viewer-base.js.
# The beach parasols and cocktail paper umbrellas remain ordinary model assets.
start=js.index('let umbrellaRack=')
end=js.index('function drawLed(',start)
js=js[:start]+js[end:]
start=js.index('function onUmbrella(')
end=js.index('function pickInterior(',start)
js=js[:start]+js[end:]
start=js.index(',umbrella:{states:')
end=js.index(',setRT,',start)
js=js[:start]+js[end:]
js=re.sub(r'^.*if\(/\^Umbrella 0\[1-3\].*\n','',js,flags=re.MULTILINE)
js=re.sub(r"^.*if\(target\?\.type==='umbrella'\).*\n",'',js,flags=re.MULTILINE)
for old,new in (
    (",umbrella:[[-3.78,1.48,4.12],[-2.83,.55,.85]]",''),
    (',umbrellaFocused=false',''),
    ('document.body.dataset.umbrella=String(umbrellaFocused);',''),
    (":umbrellaFocused?'海岛 · 门口雨伞'",''),
    (":umbrellaFocused?'点击雨伞取用或展开 · 点迎宾牌归还 · Esc 返回'",''),
    ('||umbrellaFocused',''),
    ("umbrellaFocused=name==='umbrella';",''),
    ('||umbrellaBusy',''),
    ('umbrellaFocused=false;',''),
    (":nextView==='umbrella'?58",''),
    (":view==='umbrella'?58",''),
    ('&&!umbrellaBusy',''),
    (':umbrellaFocused?!!umbrellaActionAt(e.clientX,e.clientY)',''),
    ('||onUmbrella(e.clientX,e.clientY)',''),
    ("else if(umbrellaFocused){const action=umbrellaActionAt(e.clientX,e.clientY);if(action)action();}",''),
    ("else if(onUmbrella(e.clientX,e.clientY))jump('umbrella');",''),
    ('setupVending();setupUmbrellas();','setupVending();'),
):
    js=js.replace(old,new)
assert not re.search('umbrella',js,re.IGNORECASE), 'Legacy entry umbrella interaction remains'
# Individual shore crabs keep their own articulated parts and event handlers.
js=js.replace('let model,doorGroup',(HERE/'beach-life.js').read_text(encoding='utf-8')+'\nlet model,doorGroup')
js=js.replace('collectStoreLights(model);','collectStoreLights(model);setupBeachLife(model);')
js=js.replace(' updateMarineLife(dt);',' updateBeachLife(dt);updateMarineLife(dt);')
js=js.replace('camera,controls,getMarineState,','camera,controls,getBeachLifeState,setBeachMotion,onCrabClick,crabAt,getMarineState,')
js=js.replace("onDoor(e.clientX,e.clientY)||onVending(e.clientX,e.clientY)","!!crabAt(e.clientX,e.clientY)||onDoor(e.clientX,e.clientY)||onVending(e.clientX,e.clientY)")
js=js.replace("}else if(onDoor(e.clientX,e.clientY))enterStore();","}else if(onCrabClick(e.clientX,e.clientY)){}else if(onDoor(e.clientX,e.clientY))enterStore();")
js=js.replace("cutaway:[[8.4,10.8,9]", "crabs:[[3,2,6],[0,.08,3]],cutaway:[[8.4,10.8,9]")
js=js.replace("'27':['热带海鱼','Reef fish']", "'27':['热带海鱼与沙滩','Reef fish and beach'],'28':['沙滩贝壳与螃蟹','Shells and crabs'],'29':['悬挂营业牌','Hanging OPEN sign'],'30':['立体草丛','Grass clusters']")
js=js.replace('拖动环绕海岛 · 滚轮拉近 · 点击开放门廊进入','拖动环绕 · 点击螃蟹看它逃跑 · 点击门廊进店')
js=js.replace('found.add(m.uuid);materials.push(m);', 'found.add(m.uuid);materials.push(m);for(const t of [m.map,m.normalMap,m.roughnessMap])if(t)t.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());')
# Keep every close camera and entry marker aligned with the raised floor.
js=js.replace('doorWorld=new THREE.Vector3(-.75,1.28,.025)', 'doorWorld=new THREE.Vector3(-.75,1.60,.025)')
js=js.replace("const lastSafeCamera=", "for(const v of Object.values(insideViews)){v[0][1]+=.32;v[1][1]+=.32;}\nfor(const name of ['front','vending','cutaway']){views[name][0][1]+=.32;views[name][1][1]+=.32;}\nconst lastSafeCamera=")
for old,new in (
    ('[-.75,1.6,2.4]','[-.75,1.92,2.4]'),
    ('[-.75,1.62,.48]','[-.75,1.94,.48]'),
    ('[-.75,1.35,-.12]','[-.75,1.67,-.12]'),
    ('[-.75,1.36,-2.4]','[-.75,1.68,-2.4]'),
    ('[-.75,1.35,3]','[-.75,1.67,3]'),
    ('[-.75,1.4,-.1]','[-.75,1.72,-.1]'),
    ('position.y<h+.10','position.y<h+.42'),
    ("'30':['立体草丛','Grass clusters']", "'30':['低矮立体草丛','Low meadow grass'],'31':['架空店体木基础','Timber substructure']"),
):
    js=js.replace(old,new)
(HERE/'viewer.js').write_text(js,encoding='utf-8')
print('Adapted sunny island viewer:',len(js),'characters')
