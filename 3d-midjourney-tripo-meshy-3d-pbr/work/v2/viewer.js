import * as THREE from 'three';
import { GLTFLoader } from 'rain-gltf';
import { OrbitControls } from 'rain-orbit';
import { RoomEnvironment } from 'rain-room';
import { EffectComposer } from 'rain-composer';
import { RenderPass } from 'rain-renderpass';
import { GTAOPass } from 'rain-gtaopass';
import { UnrealBloomPass } from 'rain-bloompass';
import { ShaderPass } from 'rain-shaderpass';
import { OutputPass } from 'rain-outputpass';
import { Reflector } from 'rain-reflector';

const $ = id => document.getElementById(id);
const canvas = $('view');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
const renderer = new THREE.WebGLRenderer({canvas, antialias:true, alpha:false, powerPreference:'high-performance'});
renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 1.5));
renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.outputColorSpace=THREE.SRGBColorSpace;
const scene=new THREE.Scene();
const camera=new THREE.PerspectiveCamera(43,1,.035,100);
const heroPosition=new THREE.Vector3(9.4,5.3,14.0),heroTarget=new THREE.Vector3(0,1.35,-.6);
camera.position.copy(heroPosition);
const controls=new OrbitControls(camera,canvas);
controls.target.copy(heroTarget);controls.enableDamping=true;controls.dampingFactor=.075;controls.panSpeed=.55;
controls.minDistance=3;controls.maxDistance=28;controls.maxPolarAngle=Math.PI*.49;
const pmrem=new THREE.PMREMGenerator(renderer),room=new RoomEnvironment();
scene.environment=pmrem.fromScene(room,.04).texture;room.dispose();pmrem.dispose();
const hemi=new THREE.HemisphereLight(0xc7bfa8,0x16141a,.38);scene.add(hemi);
const key=new THREE.DirectionalLight(0xadc0d7,.65);key.position.set(-5,10,6);key.castShadow=true;
key.shadow.mapSize.set(2048,2048);Object.assign(key.shadow.camera,{left:-10,right:10,top:10,bottom:-10,near:.2,far:35});
key.shadow.normalBias=.035;key.shadow.bias=-.0002;key.target.position.set(0,0,-1);scene.add(key,key.target);
const fill=new THREE.DirectionalLight(0x688caa,.3);fill.position.set(9,6,-5);scene.add(fill);
const practicals=[];
function point(color,intensity,x,y,z,distance=9){const l=new THREE.PointLight(color,intensity,distance,2);l.position.set(x,y,z);l.userData.nightIntensity=intensity;scene.add(l);practicals.push(l);return l;}
for(const x of [-2.05,2.05])for(const z of [-1.62,-4.26]){
 const light=point(0xffcb85,18,x,2.82,z);
 if((x<0&&z>-2)||(x>0&&z<-2)){light.castShadow=true;light.shadow.mapSize.set(512,512);light.shadow.bias=-.0003;light.shadow.normalBias=.018;light.shadow.camera.near=.08;}
}
point(0xffb969,12,-.7,2.35,-.8,7);point(0xffac72,5.5,1.63,1.7,-1.08,3.5);point(0xffc78e,7,-2.8,2.0,-3.1,4);
point(0xff6660,5,-.8,3.0,.4,5);point(0x5accdf,3,1.7,3.0,.4,4);
const street=new THREE.SpotLight(0x80b7e2,44,15,1.0,.7,2);street.position.set(6.40,3.73,2.27);street.target.position.set(5.63,-.08,3.6);street.castShadow=true;
street.shadow.mapSize.set(1024,1024);street.shadow.bias=-.0002;street.shadow.normalBias=.04;scene.add(street,street.target);

// ---- 灯光：更暖的室内吊灯、窗光外溢到人行道、售货机的暖光 ----
for(const l of practicals)if(l.color.getHex()===0xffcb85)l.color.set(0xffc47c);
for(const x of [-2.6,.2,2.7]){const spill=new THREE.SpotLight(0xffbc78,30,10,.95,1,2);spill.position.set(x,2.3,.18);spill.target.position.set(x,.03,2.7);spill.userData.nightIntensity=30;scene.add(spill,spill.target);practicals.push(spill);}
point(0xffd9a8,2.2,4.85,1.5,1.7,4.5);

// ---- 暖色夜空：顶部靛蓝、地平线带一层路灯映出的暖雾 ----
function skyTexture(){const cv=document.createElement('canvas');cv.width=4;cv.height=512;const g=cv.getContext('2d'),gr=g.createLinearGradient(0,0,0,512);gr.addColorStop(0,'#141a2b');gr.addColorStop(.55,'#241d2c');gr.addColorStop(.82,'#3a2a2b');gr.addColorStop(1,'#4a352c');g.fillStyle=gr;g.fillRect(0,0,4,512);const t=new THREE.CanvasTexture(cv);t.colorSpace=THREE.SRGBColorSpace;return t;}
const nightSky=skyTexture();

// ---- 光追质感：屏幕空间光线步进 AO（GTAO）+ 湿地平面光线反射 + 泛光 + 暖色调色 ----
// 说明：浏览器里没有硬件光线追踪，这里用实时可运行的近似；可用「光追」按钮开关。
const hashFlags=new URLSearchParams(location.hash.replace(/^#/,''));
let rtOn=hashFlags.get('rt')!=='off';const rtForce=hashFlags.get('rt')==='force';
let composer=null,gtaoPass=null,bloomPass=null,gradePass=null,reflector=null;
const GradeShader={uniforms:{tDiffuse:{value:null},uWarm:{value:1},uVignette:{value:.3},uLift:{value:new THREE.Vector3(.0045,.0028,.0012)}},
 vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',
 fragmentShader:`uniform sampler2D tDiffuse;uniform float uWarm;uniform float uVignette;uniform vec3 uLift;varying vec2 vUv;
 void main(){vec4 c=texture2D(tDiffuse,vUv);vec3 col=c.rgb;float l=dot(col,vec3(.2126,.7152,.0722));
  col*=mix(vec3(1.0),vec3(1.07,1.0,.86),uWarm*smoothstep(.0,.9,l));
  col+=uLift*uWarm*(1.0-smoothstep(.0,.25,l));
  vec2 q=vUv-.5;col*=1.0-uVignette*smoothstep(.25,.88,length(q*vec2(1.0,.92)));
  gl_FragColor=vec4(col,c.a);}`};
const WetShader={name:'RainWetReflector',uniforms:{color:{value:null},tDiffuse:{value:null},textureMatrix:{value:null},uTime:{value:0},uOpacity:{value:.55}},
 vertexShader:'uniform mat4 textureMatrix;varying vec4 vUv;varying vec3 vWorld;void main(){vUv=textureMatrix*vec4(position,1.0);vec4 w=modelMatrix*vec4(position,1.0);vWorld=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}',
 fragmentShader:`uniform vec3 color;uniform sampler2D tDiffuse;uniform float uTime;uniform float uOpacity;varying vec4 vUv;varying vec3 vWorld;
 float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
 float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash(i),hash(i+vec2(1.0,0.0)),f.x),mix(hash(i+vec2(0.0,1.0)),hash(i+vec2(1.0,1.0)),f.x),f.y);}
 void main(){vec2 w=vWorld.xz;
  vec2 d=vec2(noise(w*3.1+uTime*.35),noise(w*3.7-uTime*.3))-.5;
  vec4 uv=vUv;uv.xy+=d*.03*uv.w;
  vec3 refl=texture2DProj(tDiffuse,uv).rgb;
  vec3 V=normalize(cameraPosition-vWorld);float fres=pow(1.0-clamp(V.y,0.0,1.0),3.0);
  float wet=.55+.45*noise(w*.45);
  float a=clamp(uOpacity*wet*(.55+.95*fres),0.0,.86);
  gl_FragColor=vec4(refl*color,a);}`};
function setupRT(){
 const w=innerWidth,h=innerHeight,pr=renderer.getPixelRatio();
 composer=new EffectComposer(renderer,new THREE.WebGLRenderTarget(Math.round(w*pr),Math.round(h*pr),{type:THREE.HalfFloatType,samples:4}));
 composer.setPixelRatio(pr);composer.setSize(w,h);
 composer.addPass(new RenderPass(scene,camera));
 gtaoPass=new GTAOPass(scene,camera,w,h);gtaoPass.output=GTAOPass.OUTPUT.Default;gtaoPass.blendIntensity=1;
 gtaoPass.updateGtaoMaterial({radius:.3,distanceExponent:1.3,thickness:1,scale:.9,samples:16,distanceFallOff:1,screenSpaceRadius:false});
 gtaoPass.updatePdMaterial({lumaPhi:14,depthPhi:2.5,normalPhi:4,radius:7,radiusExponent:1,rings:3,samples:16});
 const gtaoRender=gtaoPass.render.bind(gtaoPass);   // AO 的法线/深度通道里不需要再画一遍反射
 gtaoPass.render=(...a)=>{const v=reflector?reflector.visible:false;if(reflector)reflector.visible=false;gtaoRender(...a);if(reflector)reflector.visible=v;};
 composer.addPass(gtaoPass);
 bloomPass=new UnrealBloomPass(new THREE.Vector2(w,h),.5,.7,.9);composer.addPass(bloomPass);
 gradePass=new ShaderPass(GradeShader);composer.addPass(gradePass);
 composer.addPass(new OutputPass());
 reflector=new Reflector(new THREE.PlaneGeometry(18.6,8.1),{clipBias:.003,textureWidth:Math.max(256,Math.round(w*pr*.5)),textureHeight:Math.max(256,Math.round(h*pr*.5)),color:0xe6d3bc,shader:WetShader});
 reflector.rotation.x=-Math.PI/2;reflector.position.set(0,-.0945,6.55);reflector.renderOrder=1;
 Object.assign(reflector.material,{transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2});
 scene.add(reflector);
}
function setRT(on,note){
 rtOn=on;if(on&&!composer)setupRT();if(reflector)reflector.visible=on;
 const b=$('rt');if(b){b.classList.toggle('active',on);b.setAttribute('aria-pressed',String(on));}
 if(note)$('status').textContent=note;if(typeof applyMode==='function'&&model)applyMode();
}
function renderMain(dt){if(rtOn&&composer){if(reflector)reflector.material.uniforms.uTime.value=performance.now()/1000;composer.render(dt);}else renderer.render(scene,camera);}
const rainCount=320,rainVertices=new Float32Array(rainCount*6),drops=[];
let randomSeed=531;
function rnd(){randomSeed=(randomSeed*1664525+1013904223)>>>0;return randomSeed/4294967296;}
for(let i=0;i<rainCount;i++)drops.push({x:(rnd()-.5)*18,y:rnd()*7,z:.48+rnd()*9,length:.06+rnd()*.14});
const rainGeo=new THREE.BufferGeometry();rainGeo.setAttribute('position',new THREE.BufferAttribute(rainVertices,3));
const rain=new THREE.LineSegments(rainGeo,new THREE.LineBasicMaterial({color:0xa1bfd5,transparent:true,opacity:.13,depthWrite:false}));rain.frustumCulled=false;scene.add(rain);
let model,doorGroup,doorLeft,doorRight,doorLeftX=0,doorRightX=0;
let night=true,weather=true,roofVisible=true,mode='exterior',transitioning=false,vendingFocused=false,umbrellaFocused=false,doorAmount=0,doorGoal=0,transition=null,fovGoal=43;
const materials=[],assetInputs=new Map(),doorWorld=new THREE.Vector3(-.75,1.28,.025),raycaster=new THREE.Raycaster(),pointer=new THREE.Vector2();
let lookYaw=0,lookPitch=0;
let inspectorRenderer=null,inspectorScene=null,inspectorCamera=null,inspectorControls=null,inspectorRoot=null,inspectorClone=null,inspectorSource=null,inspectorCenter=new THREE.Vector3(),inspectorRadius=.5,inspectorActionType=null,inspectorActionOpen=false;
const inspectorDialog=$('inspect-dialog'),inspectCanvas=$('inspect-view');const objectDialog=$('object-dialog');let objectCatalog=[];
// GLTFLoader 会把节点名中的空格替换为下划线，并给重名节点追加 _1、_2 后缀：查找时转成下划线，正则匹配时还原成空格
function byName(root,name){if(!root)return null;const key=name.replace(/ /g,'_'),exact=root.getObjectByName(key);if(exact)return exact;let found=null;root.traverse(o=>{if(!found&&o.name.startsWith(key+'_')&&/^\d+$/.test(o.name.slice(key.length+1)))found=o;});return found;}const nmOf=o=>(o?.name||'').replace(/_/g,' ');
const assetLabels=[['店面建筑','Building'],['自动滑门','Sliding doors'],['玻璃橱窗','Glazing'],['霓虹招牌','Neon sign'],['湿润街面','Wet pavement'],['街边路灯','Streetlight'],['室内灯具','Ceiling lights'],['陈列货架','Shelves'],['包装货品','Groceries'],['卧式冰柜','Chest freezer'],['收银台','Checkout'],['关东煮机','Oden warmer'],['温馨陈设','Cozy details'],['零食售货机','Snack vending']];
const views={hero:[heroPosition.toArray(),heroTarget.toArray()],front:[[-.75,2.15,13.4],[-.5,1.45,-.8]],cutaway:[[8.4,10.8,9],[0,.65,-2.75]],vending:[[4.85,1.05,2.85],[4.85,.98,.90]],umbrella:[[-3.78,1.48,4.12],[-2.83,.55,.85]]};
const insideViews={welcome:[[-.75,1.62,-1.65],[.2,1.3,-4]],shelves:[[-.15,1.62,-2.20],[.1,1.4,-4.4]],oden:[[.10,1.6,-1.50],[1.63,1.22,-1.08]],seating:[[-2.0,1.62,-2.0],[-3.35,1.15,-3.0]]};
const lastSafeCamera=new THREE.Vector3();
const obstacles=[[-3.47,-1.93,-1.45,-.65,1.05],[.37,2.11,-1.53,-.79,1.45],[-2.70,-1.04,-4.6,-4.0,2.35],[-.73,.93,-4.6,-4.0,2.35],[1.24,2.9,-4.6,-4.0,2.35],[-3.83,-3.18,-3.91,-1.99,1.1],[-3.12,-2.62,-2.63,-2.13,.9],[-3.12,-2.62,-3.59,-3.09,.9]];
function collides(position){return obstacles.some(([x0,x1,z0,z1,h])=>position.x>x0-.10&&position.x<x1+.10&&position.z>z0-.10&&position.z<z1+.10&&position.y<h+.10);}
function setVisibleGroup(prefix,visible){if(!model)return;for(const g of model.children)if(g.name.startsWith(prefix)){g.visible=visible;const input=assetInputs.get(g);if(input){input.checked=visible;input.closest('label').classList.toggle('off',!visible);}}}
function applyMode(){
 document.body.dataset.light=night?'night':'studio';document.body.dataset.mode=mode;document.body.dataset.vending=String(vendingFocused);document.body.dataset.umbrella=String(umbrellaFocused);
 scene.background=night?nightSky:new THREE.Color(0xcfc3b0);scene.backgroundIntensity=night&&rtOn?1.9:1;scene.fog=night&&weather&&mode==='exterior'?new THREE.FogExp2(0x30252a,.0125):null;
 scene.environmentIntensity=night?(mode==='interior'?.16:.24):.85;
 hemi.color.set(night?0xffd7a6:0xc7bfa8);hemi.groundColor.set(night?0x38241a:0x16141a);hemi.intensity=night?.42:1.45;
 key.intensity=night?.7:2.6;key.color.set(night?0xbfa9c4:0xffecce);fill.intensity=night?.24:.75;fill.color.set(night?0x9a7889:0x688caa);
 street.color.set(0xffc888);street.intensity=night?44:0;for(const l of practicals)l.intensity=night?l.userData.nightIntensity:l.userData.nightIntensity*.2;
 renderer.toneMappingExposure=night?(mode==='interior'?(rtOn?.98:.92):(rtOn?1.14:1.1)):.88;rain.visible=night&&weather;
 if(gradePass){gradePass.uniforms.uWarm.value=night?1:.35;gradePass.uniforms.uVignette.value=night?(mode==='interior'?.36:.3):.18;}
 if(bloomPass){bloomPass.strength=night?(mode==='interior'?.3:.36):.1;bloomPass.radius=.6;bloomPass.threshold=night?1.0:1.2;}
 if(reflector){reflector.visible=rtOn&&mode==='exterior';reflector.material.uniforms.uOpacity.value=night?(weather?.62:.4):.16;}
 for(const m of materials)if(m.emissive&&m.userData.emits)m.emissiveIntensity=night?(m.name==='warm'?1.35:2.2):.55;
 $('night').classList.toggle('active',night);$('studio').classList.toggle('active',!night);$('weather').classList.toggle('active',weather);
  $('scene-mode').textContent=mode==='interior'?'店内 · 在暖光里停留':vendingFocused?'雨夜 · 售货机近景':umbrellaFocused?'雨夜 · 门口雨伞':night?'雨夜 · 街角':'日间 · 材质查看';
 $('intro-title').textContent=mode==='interior'?'雨声在门外':'为晚归的人，留一盏灯';$('intro-copy').textContent=mode==='interior'?'看看货架，或靠近一份热腾腾的关东煮。':'雨夜便利店 · RAIN 24';
 $('interaction-hint').textContent=mode==='interior'?'拖动环视 360° · 点击货品查看 · Esc 返回':vendingFocused?'投币口 ¥5 · 点货道出货 · 点翻板取货 · 退币钮/橙色键可操作 · Esc 返回':umbrellaFocused?'点击雨伞取用或展开 · 点迎宾牌归还 · Esc 返回':'点击店门进入 · 点击售货机或门口雨伞靠近并操作 · 拖动旋转';canvas.setAttribute('aria-label',mode==='interior'?'便利店室内 360 度环视。点击商品查看独立 3D 特写。':vendingFocused?'售货机近景。点击投币口、货道按钮、退币区、取货口或橙色补货按钮直接操作。':umbrellaFocused?'门口雨伞近景。点击雨伞取用、展开或收拢，点击迎宾牌归还。':'雨夜便利店三维场景。拖动查看，点击玻璃滑门进入店内或点击售货机、门口雨伞靠近操作。');
 $('enter').hidden=mode==='interior';$('exit').hidden=mode!=='interior';$('outside-views').hidden=mode==='interior';$('inside-views').hidden=mode!=='interior';$('objects').hidden=mode!=='interior';
 $('rotate').disabled=mode==='interior'||transitioning;$('roof').disabled=mode==='interior'||transitioning;
}
function setRoof(visible){roofVisible=visible;if(model)model.traverse(o=>{if(o.name==='Roof')o.visible=visible;});$('roof').classList.toggle('active',!visible);$('roof').setAttribute('aria-pressed',String(!visible));}
function setInteriorLook(){camera.rotation.order='YXZ';camera.rotation.set(lookPitch,lookYaw,0,'YXZ');}
function syncInteriorLookFromCamera(){const d=camera.getWorldDirection(new THREE.Vector3());lookYaw=Math.atan2(-d.x,-d.z);lookPitch=Math.asin(THREE.MathUtils.clamp(d.y,-1,1));setInteriorLook();}
function currentInteriorAim(distance=2){return camera.position.clone().addScaledVector(camera.getWorldDirection(new THREE.Vector3()),distance);}
function configControls(interior){controls.enabled=!interior;controls.enablePan=!interior;controls.enableZoom=!interior;controls.minDistance=interior ? .8 : vendingFocused||umbrellaFocused ? 1.4 : 3;controls.maxDistance=interior ? 5 : 28;controls.minPolarAngle=interior ? .1 : 0;controls.maxPolarAngle=interior ? Math.PI-.1 : Math.PI*.49;controls.minAzimuthAngle=-Infinity;controls.maxAzimuthAngle=Infinity;if(interior)syncInteriorLookFromCamera();controls.autoRotate=false;$('rotate').classList.remove('active');$('rotate').disabled=interior||transitioning;$('roof').disabled=interior||transitioning;}
function activateView(name,interior=false){document.querySelectorAll(interior?'[data-inside]':'[data-view]').forEach(el=>el.classList.toggle('chosen',(interior?el.dataset.inside:el.dataset.view)===name));if(!interior){vendingFocused=name==='vending';umbrellaFocused=name==='umbrella';}}
function startPath(points,targets,durations,onEnd){transitioning=true;controls.enabled=false;controls.autoRotate=false;$('rotate').classList.remove('active');canvas.style.cursor='';transition={points:[camera.position.clone(),...points.map(p=>new THREE.Vector3(...p))],targets:[controls.target.clone(),...targets.map(p=>new THREE.Vector3(...p))],durations:durations.map(t=>reducedMotion?100:t),step:0,elapsed:0,onEnd};$('door-hotspot').hidden=true;$('enter').disabled=true;$('exit').disabled=true;applyMode();}
function finishPath(){const end=transition.onEnd;transition=null;transitioning=false;$('enter').disabled=false;$('exit').disabled=false;end();if(controls.enabled)controls.update();applyMode();}
function ensureStore(){for(const prefix of ['01','02','03','07','08','09','10','11','12','13','14'])setVisibleGroup(prefix,true);setRoof(true);}
function enterStore(){
 if(!model||transitioning||umbrellaBusy||mode==='interior'||!doorLeft||!doorRight)return false;
 vendingFocused=false;umbrellaFocused=false;ensureStore();doorGoal=1;fovGoal=64;configControls(false);controls.update();$('status').textContent='门开了，请进';
 startPath([[-.75,1.6,2.4],[-.75,1.62,.48],insideViews.welcome[0]],[[-.75,1.35,-.12],[-.75,1.36,-2.4],insideViews.welcome[1]],[1450,650,850],()=>{mode='interior';configControls(true);activateView('welcome',true);$('status').textContent='欢迎光临 · 请慢慢看';});return true;
}
function exitStore(nextView='hero'){
 if(!model||transitioning||mode!=='interior')return false;
 controls.target.copy(currentInteriorAim());ensureStore();doorGoal=1;fovGoal=nextView==='vending'?63:nextView==='umbrella'?58:43;scene.fog=null;$('status').textContent='走回雨夜街边';const v=views[nextView]||views.hero;
 startPath([[-.75,1.62,.48],[-.75,1.6,2.4],v[0]],[[-.75,1.35,3],[-.75,1.4,-.1],v[1]],[800,650,1350],()=>{mode='exterior';activateView(nextView);configControls(false);doorGoal=0;setRoof(nextView!=='cutaway');$('status').textContent='24 小时，暖光常在';});return true;
}
function jump(view){if(transitioning||vend?.busy||umbrellaBusy)return;if(view==='interior'){enterStore();return;}if(mode==='interior'){exitStore(view);return;}const v=views[view];if(!v)return;fovGoal=view==='vending'?63:view==='umbrella'?58:43;activateView(view);configControls(false);setRoof(view!=='cutaway');startPath([v[0]],[v[1]],[700],()=>{configControls(false);if(vendingFocused){if(vend.tray)setLed('请取货','▼ 取货口','#9fe0b0');else if(vend.balance>0)setLed('请选择商品',fmt(vend.balance),'#ffd28a');else setLed('请投币','INSERT COIN','#ffd28a');}applyMode();});}
function insideJump(view){if(mode!=='interior'||transitioning)return;const v=insideViews[view];if(!v)return;controls.target.copy(currentInteriorAim());fovGoal=view==='welcome'?64:view==='shelves'?52:56;activateView(view,true);startPath([v[0]],[v[1]],[650],()=>configControls(true));}
$('night').onclick=()=>{night=true;applyMode();};$('studio').onclick=()=>{night=false;applyMode();};$('weather').onclick=()=>{weather=!weather;applyMode();};$('roof').onclick=()=>{if(!transitioning&&mode==='exterior')setRoof(!roofVisible);};
$('rt').onclick=()=>setRT(!rtOn);$('enter').onclick=enterStore;$('exit').onclick=()=>exitStore();$('door-hotspot').onclick=enterStore;$('reset').onclick=()=>{if(mode==='interior')exitStore();else jump('hero');};$('objects').onclick=openObjectCatalog;$('object-close').onclick=()=>objectDialog.close();$('object-search').addEventListener('input',renderObjectCatalog);objectDialog.addEventListener('cancel',e=>{e.preventDefault();objectDialog.close();});objectDialog.addEventListener('click',e=>{if(e.target===objectDialog)objectDialog.close();});
$('rotate').onclick=()=>{if(transitioning||mode==='interior')return;controls.autoRotate=!controls.autoRotate;controls.autoRotateSpeed=.35;$('rotate').classList.toggle('active',controls.autoRotate);};
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>jump(b.dataset.view));document.querySelectorAll('[data-inside]').forEach(b=>b.onclick=()=>insideJump(b.dataset.inside));
function ensureInspector(){
 if(inspectorRenderer)return;
 inspectorScene=new THREE.Scene();inspectorScene.background=new THREE.Color(0x182126);inspectorScene.environment=scene.environment;
 inspectorCamera=new THREE.PerspectiveCamera(34,1,.002,80);
 inspectorRenderer=new THREE.WebGLRenderer({canvas:inspectCanvas,antialias:true,alpha:false,powerPreference:'high-performance'});
 inspectorRenderer.setPixelRatio(Math.min(devicePixelRatio||1,1.5));inspectorRenderer.shadowMap.enabled=true;inspectorRenderer.shadowMap.type=THREE.PCFSoftShadowMap;inspectorRenderer.toneMapping=THREE.ACESFilmicToneMapping;inspectorRenderer.outputColorSpace=THREE.SRGBColorSpace;inspectorRenderer.toneMappingExposure=1.12;
 inspectorScene.add(new THREE.HemisphereLight(0xfff0d4,0x273238,1.45));
 const key=new THREE.DirectionalLight(0xffdfb4,2.25);key.position.set(-3,5,6);key.castShadow=true;inspectorScene.add(key);
 const fill=new THREE.DirectionalLight(0x91b7c8,.85);fill.position.set(4,2,-3);inspectorScene.add(fill);
 inspectorControls=new OrbitControls(inspectorCamera,inspectCanvas);inspectorControls.enableDamping=true;inspectorControls.dampingFactor=.075;inspectorControls.enablePan=false;inspectorControls.minPolarAngle=.08;inspectorControls.maxPolarAngle=Math.PI-.08;
}
function resizeInspector(){if(!inspectorRenderer||!inspectorDialog.open)return;const r=inspectCanvas.getBoundingClientRect();if(r.width<2||r.height<2)return;inspectorRenderer.setSize(r.width,r.height,false);inspectorCamera.aspect=r.width/r.height;inspectorCamera.updateProjectionMatrix();}
function setInspectorView(view){
 if(!inspectorControls||!inspectorCamera)return;
 const radius=Math.max(.08,inspectorRadius),distance=Math.max(.34,radius/Math.sin(34*Math.PI/360)*1.30*(inspectorActionType==='vending'?.8:1)),target=new THREE.Vector3();
 inspectorControls.target.copy(target);inspectorControls.minDistance=Math.max(.06,radius*.48);inspectorControls.maxDistance=Math.max(4,radius*12);inspectorCamera.up.set(0,1,0);
 if(view==='label'){
  let label=null;if(inspectorSource)label=inspectorActionType==='vending'?byName(inspectorSource,'Control'):inspectorSource.getObjectByName('Graphic')||inspectorSource.getObjectByName('Label');
  if(label){const b=new THREE.Box3().setFromObject(label),c=b.getCenter(new THREE.Vector3()).sub(inspectorCenter),size=b.getSize(new THREE.Vector3()),d=Math.max(.16,Math.max(size.x,size.y,size.z)*2.25);inspectorControls.target.copy(c);inspectorCamera.position.set(c.x,c.y,c.z+d);inspectorControls.minDistance=Math.max(.035,d*.25);inspectorControls.maxDistance=Math.max(3,d*12);}
  else inspectorCamera.position.set(0,radius*.18,distance);
 }else if(view==='side')inspectorCamera.position.set(distance,radius*.12,0);
 else if(view==='back')inspectorCamera.position.set(0,radius*.12,-distance);
 else if(view==='top'){inspectorCamera.up.set(0,0,-1);inspectorCamera.position.set(0,distance,0);}
 else inspectorCamera.position.set(0,radius*.12,distance);
 inspectorCamera.near=Math.max(.001,radius/500);inspectorCamera.far=Math.max(80,radius*60);inspectorCamera.updateProjectionMatrix();inspectorControls.update();
 document.querySelectorAll('[data-inspect-view]').forEach(b=>b.classList.toggle('chosen',b.dataset.inspectView===view));
}
function resetInspectorAction(){
 if(!inspectorClone)return;
 if(inspectorActionType==='freezer'){
  for(const [name,offset] of [['Left Glass Lid',-.31],['Right Glass Lid',.31]]){const lid=byName(inspectorClone,name);if(lid){if(lid.userData.closedX===undefined)lid.userData.closedX=lid.position.x;lid.position.x=lid.userData.closedX;}}
 }else if(inspectorActionType==='oden'){const lid=byName(inspectorClone,'Removable Lid');if(lid)lid.visible=true;}
 inspectorActionOpen=false;const b=$('inspect-action');if(inspectorActionType==='freezer')b.textContent='滑开冷柜玻璃盖';else if(inspectorActionType==='oden')b.textContent='掀开保温台上盖';
}
function toggleInspectorAction(){
 if(!inspectorClone)return;
 if(inspectorActionType==='freezer'){
  inspectorActionOpen=!inspectorActionOpen;
  for(const [name,offset] of [['Left Glass Lid',-.31],['Right Glass Lid',.31]]){const lid=byName(inspectorClone,name);if(lid){if(lid.userData.closedX===undefined)lid.userData.closedX=lid.position.x;lid.position.x=lid.userData.closedX+(inspectorActionOpen?offset:0);}}
  $('inspect-action').textContent=inspectorActionOpen?'合上冷柜玻璃盖':'滑开冷柜玻璃盖';
 }else if(inspectorActionType==='oden'){
  inspectorActionOpen=!inspectorActionOpen;const lid=byName(inspectorClone,'Removable Lid');if(lid)lid.visible=!inspectorActionOpen;
  $('inspect-action').textContent=inspectorActionOpen?'盖回保温台上盖':'掀开保温台上盖';
 }
}
function inspectorTargetFor(object){
 const findRoot=name=>byName(model,name);
 for(let n=object;n&&n!==model;n=n.parent){
  const product=nmOf(n).match(/^(\d{2}) (Box|Pouch|Can|Bottle)(?: \d+)?$/);
  if(product){const item=Number(product[1]),tier=Number((nmOf(n.parent).match(/Tier (\d+)/)||[])[1]||1),set=Number((nmOf(n.parent?.parent).match(/Grocery Set (\d+)/)||[])[1]||1),type=product[2];
   // 标题与贴图印刷内容一一对应：每种包装只印一种口味（见 asset_core.py 的 label_* 定义）
   const printed={Box:{name:'味噌热汤碗',print:'MISO BOWL · WARM NOODLES · 85 G'},Pouch:{name:'海盐米脆',print:'RICE CRISP · SEA SALT · 45 G'},Can:{name:'柚子气泡汽水',print:'YUZU FIZZ · CITRUS SODA · 330 ML'},Bottle:{name:'焙茶饮',print:'KOHARU · ROASTED TEA · 500 ML'}}[type];
   const pack={Box:'折边纸盒 · 正反彩印与成分栏',Pouch:'立袋软包装 · 顶部热封与背标',Can:'铝罐 · 环绕色签与背面信息',Bottle:'PET 瓶 · 瓶颈、旋盖与双面标签'}[type];
   const material={Box:'哑光纸板、折边封口和大字风味标签；背面有配料、营养栏与条码。',Pouch:'立体锥肩袋身、热封边与正反印刷；可转动查看袋背配料和批次区。',Can:'八边形低模罐身、独立罐顶与色彩标签；旋转查看罐身背标。',Bottle:'独立瓶身、收肩瓶颈和旋盖；正面茶标与背面说明可分别放大。'}[type];
   return {object:n,type:'product',title:printed.name,kicker:`货架包装 / ${type.toUpperCase()} · TIER ${tier}`,subtitle:`${printed.print} · ${pack}`,description:material};
  }
  if(/^Umbrella 0[1-3]$/.test(nmOf(n))||nmOf(n)==='Entry Umbrella Stand')return {object:umbrellaRack||n,type:'umbrella',title:'门口雨伞架',kicker:'入口陈设 / UMBRELLA STAND',subtitle:'3 把雨伞 · 取用、展开与归还',description:'点击一把雨伞取用，再点伞切换展开或收拢；点击伞架归还。状态会显示在迎宾牌上。'};
  if(nmOf(n)==='14 Vending Machine')return vendTarget();
  if(/^Shelf \d{2}$/.test(nmOf(n)))return {object:n,type:'shelf',title:`陈列架 ${nmOf(n).slice(-2)}`,kicker:'货架细节 / RETAIL DISPLAY',subtitle:'四层烤漆钢架 · 独立价签卡',description:'查看层板、立柱、价签与不同包装组合。点击单件商品可打开独立特写，再拖动旋转或切换包装正反面。'};
  if(nmOf(n)==='Chest Freezer'||nmOf(n)==='Left Glass Lid'||nmOf(n)==='Right Glass Lid')return {object:findRoot('10 Chest Freezer'),type:'freezer',action:'freezer',title:'双层玻璃卧式冷柜',kicker:'冷冻柜 / COLD CASE',subtitle:'搪瓷柜体 · 双扇滑动玻璃盖',description:'检查金属包边、透明盖板和冷冻商品。使用下方按钮滑开两扇玻璃盖，查看柜内陈列。'};
  if(nmOf(n)==='Oden Warmer'||nmOf(n)==='Removable Lid')return {object:findRoot('12 Oden Warmer'),type:'oden',action:'oden',title:'关东煮保温台',kicker:'热食台 / WARM FOOD',subtitle:'不锈钢锅体 · 分格汤盘 · 可掀上盖',description:'分隔汤格里摆有萝卜、鱼板、鸡蛋和竹签。掀开上盖后可旋转查看食材、锅沿与控制旋钮。'};
  if(nmOf(n)==='POS')return {object:n,type:'pos',title:'收银终端',kicker:'收银台 / POINT OF SALE',subtitle:'顾客显示屏 · 触控屏 · 独立按键',description:'检查双屏、底座和键盘细节。鼠标拖动可环视，视角按钮可切换正面、侧面与顶部。'};
  if(nmOf(n)==='Checkout Counter')return {object:n,type:'checkout',title:'木质收银台',kicker:'收银区 / CHECKOUT',subtitle:'橡木台面 · 竖向饰板 · POS 终端',description:'观察圆角台面、黄铜收边、踢脚和收银设备。模型各部分保持独立，方便在 3D 特写里查看。'};
  if(/^Mug and Saucer \d{2}$/.test(nmOf(n)))return {object:n,type:'mug',title:'热茶与陶杯',kicker:'窗边休息区 / TEA BREAK',subtitle:'釉面陶杯 · 杯耳 · 杯碟',description:'空心杯壁、独立茶液、杯耳和浅口碟可从不同方向查看。'};
  if(/^Magazine \d{2}$/.test(nmOf(n)))return {object:n,type:'magazine',title:'雨夜杂志',kicker:'窗边休息区 / QUIET CORNER',subtitle:'硬纸封面 · 印刷封面图 · 分层书页',description:'查看封面、书脊、背封与纸页块；特写模式可旋转和放大。'};
  if(/^Stool \d{2}$/.test(nmOf(n)))return {object:n,type:'stool',title:'窗边高脚凳',kicker:'窗边休息区 / SEATING',subtitle:'胡桃木座面 · 黄铜脚踏',description:'查看弧形木座、锥形椅腿、橡胶脚垫与黄铜脚踏圈。'};
  if(/^Lamp \d{2}$/.test(nmOf(n)))return {object:n,type:'lamp',title:'亚麻吊灯',kicker:'室内照明 / WARM LIGHT',subtitle:'亚麻灯罩 · 黄铜滚边 · 暖色扩散罩',description:'可旋转查看灯罩内壁、金属压边与柔和暖光扩散片。'};
  if(nmOf(n)==='Counter Herb'||nmOf(n)==='Front Window Plant')return {object:n,type:'plant',title:'窗边绿植',kicker:'室内陈设 / SMALL DETAILS',subtitle:'釉面陶盆 · 叶片与石粒',description:'检查花盆口沿、土壤、枝条、叶面和盆面小石粒。'};
  if(nmOf(n)==='Entry Welcome Plaque')return {object:n,type:'plaque',title:'门口迎宾牌',kicker:'入口陈设 / WELCOME',subtitle:'胡桃木背板 · 黄铜边框 · 手绘杯记',description:'查看木纹底板、金属细边和蒸汽杯图案。'};
 }
 return null;
}
function buildObjectCatalog(){
 objectCatalog=[];if(!model)return;
 const productPattern=/^(\d{2}) (Box|Pouch|Can|Bottle)(?: \d+)?$/;
 const fixturePattern=/^14 Vending Machine$|^Shelf \d{2}$|^Chest Freezer$|^Oden Warmer$|^Checkout Counter$|^POS$|^Mug and Saucer \d{2}$|^Magazine \d{2}$|^Stool \d{2}$|^Lamp \d{2}$|^Counter Herb$|^Front Window Plant$|^Entry Welcome Plaque$|^Entry Umbrella Stand$/;
 model.traverse(n=>{
  const product=nmOf(n).match(productPattern);let target=null,group='',label='',detail='';
  if(product){
   target=inspectorTargetFor(n);if(!target)return;
   const tier=Number((nmOf(n.parent).match(/Tier (\d+)/)||[])[1]||1),set=Number((nmOf(n.parent?.parent).match(/Grocery Set (\d+)/)||[])[1]||1);
   group='货架商品 / GROCERY';label=target.title;detail=`${set}号货架 · 第${tier}层 · ${({Box:'纸盒',Pouch:'立袋',Can:'铝罐',Bottle:'茶饮瓶'})[product[2]]} ${product[1]}`;
  }else if(fixturePattern.test(nmOf(n))){
   target=inspectorTargetFor(n);if(!target)return;
   group=target.type==='shelf'?'货架与设备 / FIXTURES':target.type==='vending'?'街边设备 / OUTDOOR':'店内陈设 / PROPS';label=target.title;detail=target.subtitle||nmOf(n);
  }else return;
  objectCatalog.push({node:n,target,group,label,detail,type:target.type});
 });
 const order=['货架商品 / GROCERY','货架与设备 / FIXTURES','街边设备 / OUTDOOR','店内陈设 / PROPS'];objectCatalog.sort((a,b)=>order.indexOf(a.group)-order.indexOf(b.group));
 renderObjectCatalog();$('object-count').textContent=`${objectCatalog.length} 件可查看商品与陈设`;
}
function renderObjectCatalog(){
 const list=$('object-list');if(!list)return;list.replaceChildren();
 const query=$('object-search').value.trim().toLocaleLowerCase();const groups=new Map();
 for(const entry of objectCatalog){const text=`${entry.label} ${entry.detail} ${nmOf(entry.node)}`.toLocaleLowerCase();if(query&&!text.includes(query))continue;if(!groups.has(entry.group))groups.set(entry.group,[]);groups.get(entry.group).push(entry);}
 for(const [name,entries] of groups){
  const section=document.createElement('section');section.className='object-group';const heading=document.createElement('h3');heading.textContent=`${name} · ${entries.length}`;section.append(heading);
  const items=document.createElement('div');items.className='object-items';
  for(const entry of entries){const button=document.createElement('button');button.type='button';button.className='object-item';button.textContent=entry.label;const small=document.createElement('small');small.textContent=entry.detail;button.append(small);button.onclick=()=>{objectDialog.close();openInspector(entry.target);};items.append(button);}
  section.append(items);list.append(section);
 }
 if(!list.childElementCount){const empty=document.createElement('p');empty.className='object-empty';empty.textContent='没有找到匹配的物件';list.append(empty);}
}
function openObjectCatalog(){if(mode!=='interior'||!objectCatalog.length)return;objectDialog.showModal();$('object-search').value='';renderObjectCatalog();requestAnimationFrame(()=>$('object-search').focus({preventScroll:true}));}
function openInspector(target){
 if(target?.type==='vending'){jump('vending');return;}
 if(target?.type==='umbrella'){jump('umbrella');return;}
 if(!target?.object||transitioning||inspectorDialog.open)return;
 for(let n=target.object;n&&n!==model;n=n.parent){n.visible=true;const input=assetInputs.get(n);if(input){input.checked=true;input.closest('label').classList.remove('off');}}
 ensureInspector();inspectorSource=target.object;inspectorActionType=target.action||null;inspectorActionOpen=false;
 $('inspect-kicker').textContent=target.kicker||'RAIN 24 / ITEM DETAIL';$('inspect-title').textContent=target.title;$('inspect-subtitle').textContent=target.subtitle||'';$('inspect-copy').textContent=target.description||'';
 const action=$('inspect-action');action.hidden=!inspectorActionType;action.textContent=inspectorActionType==='freezer'?'滑开冷柜玻璃盖':'掀开保温台上盖';
 const bounds=new THREE.Box3().setFromObject(inspectorSource);inspectorCenter.copy(bounds.getCenter(new THREE.Vector3()));const sphere=bounds.getBoundingSphere(new THREE.Sphere());inspectorRadius=Math.max(.06,sphere.radius);
 inspectorRoot=new THREE.Group();inspectorRoot.position.copy(inspectorCenter).multiplyScalar(-1);inspectorScene.add(inspectorRoot);
 inspectorClone=inspectorSource.clone(true);inspectorSource.updateWorldMatrix(true,true);inspectorClone.matrix.copy(inspectorSource.matrixWorld);inspectorClone.matrix.decompose(inspectorClone.position,inspectorClone.quaternion,inspectorClone.scale);inspectorClone.matrixAutoUpdate=true;inspectorRoot.add(inspectorClone);inspectorRoot.updateMatrixWorld(true);
 inspectorDialog.showModal();setInspectorView('front');requestAnimationFrame(()=>{resizeInspector();$('inspect-close').focus({preventScroll:true});});
}
function clearInspector(){inspectCanvas.style.cursor='';if(inspectorRoot&&inspectorScene)inspectorScene.remove(inspectorRoot);inspectorRoot=null;inspectorClone=null;inspectorSource=null;inspectorActionType=null;inspectorActionOpen=false;canvas.focus({preventScroll:true});}
function closeInspector(){if(inspectorDialog.open)inspectorDialog.close();else clearInspector();}
$('inspect-close').onclick=closeInspector;$('inspect-action').onclick=toggleInspectorAction;$('inspect-reset').onclick=()=>{resetInspectorAction();setInspectorView('front');};
document.querySelectorAll('[data-inspect-view]').forEach(b=>b.onclick=()=>setInspectorView(b.dataset.inspectView));
inspectorDialog.addEventListener('close',clearInspector);inspectorDialog.addEventListener('click',e=>{if(e.target===inspectorDialog)closeInspector();});
inspectorDialog.addEventListener('cancel',e=>{e.preventDefault();closeInspector();});
$('assets-toggle').onclick=()=>{const collapsed=$('asset-panel').classList.toggle('collapsed');$('assets-toggle').setAttribute('aria-expanded',String(!collapsed));};
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&inspectorDialog.open){e.preventDefault();e.stopPropagation();closeInspector();return;}if(e.key==='Escape'&&objectDialog.open){e.preventDefault();e.stopPropagation();objectDialog.close();$('objects').focus({preventScroll:true});return;}if(e.key==='Escape'&&mode==='interior'&&!transitioning)exitStore();else if(e.key==='Escape'&&mode==='exterior'&&(vendingFocused||umbrellaFocused)&&!transitioning&&!umbrellaBusy)jump('hero');});
function isVisible(object){for(let n=object;n;n=n.parent)if(!n.visible)return false;return true;}
function isTransparent(object){const materials=Array.isArray(object.material)?object.material:[object.material];return materials.length>0&&materials.every(m=>m?.transparent&&m.opacity<.85);}
function hitAt(x,y){if(!model||transitioning)return null;const rect=canvas.getBoundingClientRect();pointer.set((x-rect.left)/rect.width*2-1,-(y-rect.top)/rect.height*2+1);raycaster.setFromCamera(pointer,camera);const hits=raycaster.intersectObjects(model.children,true);for(const hit of hits){if(!isVisible(hit.object)||isTransparent(hit.object))continue;return hit.object;}return null;}
function onDoor(x,y){if(mode!=='exterior'||!doorGroup?.visible)return false;const hit=hitAt(x,y);for(let n=hit;n&&n!==model;n=n.parent)if(n===doorGroup)return true;return false;}
function onUmbrella(x,y){if(mode!=='exterior'||!umbrellaRack)return false;const hit=hitAt(x,y);for(let n=hit;n&&n!==model;n=n.parent)if(n===umbrellaRack)return true;return false;}
function pickInterior(x,y){
 if(mode!=='interior'||!model||transitioning)return null;
 const rect=canvas.getBoundingClientRect();pointer.set((x-rect.left)/rect.width*2-1,-(y-rect.top)/rect.height*2+1);raycaster.setFromCamera(pointer,camera);
 const hits=raycaster.intersectObjects(model.children,true);let first=null;
 for(const hit of hits){
  if(!isVisible(hit.object)||isTransparent(hit.object))continue;
  const target=inspectorTargetFor(hit.object);
  if(!target)return first?.target||null;
  if(!first){first={target,distance:hit.distance};if(target.type!=='shelf')return target;continue;}
  if(hit.distance-first.distance>.24)return first.target;
  if(first.target.type==='shelf'&&target.type==='product')return target;
 }
 return first?.target||null;
}
let pointerDown=null;
canvas.addEventListener('pointerdown',e=>{pointerDown={x:e.clientX,y:e.clientY,lastX:e.clientX,lastY:e.clientY,id:e.pointerId,max:0,mode};try{canvas.setPointerCapture(e.pointerId);}catch{}});
canvas.addEventListener('pointermove',e=>{
 if(pointerDown){const p=pointerDown;p.max=Math.max(p.max,Math.hypot(e.clientX-p.x,e.clientY-p.y));if(p.mode==='interior'&&!transitioning&&p.max>=3){lookYaw-=(e.clientX-p.lastX)*.0065;lookPitch=THREE.MathUtils.clamp(lookPitch-(e.clientY-p.lastY)*.0055,-1.32,1.32);setInteriorLook();}p.lastX=e.clientX;p.lastY=e.clientY;}
 else{const target=mode==='exterior'?(vendingFocused?!!vendingActionAt(e.clientX,e.clientY):umbrellaFocused?!!umbrellaActionAt(e.clientX,e.clientY):onDoor(e.clientX,e.clientY)||onVending(e.clientX,e.clientY)||onUmbrella(e.clientX,e.clientY)):mode==='interior'&&!!pickInterior(e.clientX,e.clientY);canvas.style.cursor=target?'pointer':'';}
});
canvas.addEventListener('pointerup',e=>{const p=pointerDown;pointerDown=null;try{if(canvas.hasPointerCapture(e.pointerId))canvas.releasePointerCapture(e.pointerId);}catch{}if(!p||p.id!==e.pointerId||p.max>=6||Math.hypot(e.clientX-p.x,e.clientY-p.y)>=6||transitioning)return;if(p.mode==='exterior'){if(vendingFocused){const action=vendingActionAt(e.clientX,e.clientY);if(action)action();}else if(umbrellaFocused){const action=umbrellaActionAt(e.clientX,e.clientY);if(action)action();}else if(onDoor(e.clientX,e.clientY))enterStore();else if(onVending(e.clientX,e.clientY))jump('vending');else if(onUmbrella(e.clientX,e.clientY))jump('umbrella');}else if(p.mode==='interior'){const target=pickInterior(e.clientX,e.clientY);if(target)openInspector(target);}});canvas.addEventListener('pointercancel',()=>{pointerDown=null;});
canvas.addEventListener('wheel',e=>{if(mode!=='interior'||transitioning)return;e.preventDefault();fovGoal=THREE.MathUtils.clamp(fovGoal+e.deltaY*.025,38,78);},{passive:false});
const raw=atob($('model-data').textContent.trim()),data=new Uint8Array(raw.length);for(let i=0;i<raw.length;i++)data[i]=raw.charCodeAt(i);
new GLTFLoader().parse(data.buffer,'',gltf=>{
 model=gltf.scene;scene.add(model);const found=new Set();let tris=0,meshCount=0;
 model.traverse(o=>{if(o.name==='02_Sliding_Doors')doorGroup=o;if(o.name==='Leaf_L')doorLeft=o;if(o.name==='Leaf_R')doorRight=o;if(!o.isMesh)return;meshCount++;tris+=(o.geometry.index?o.geometry.index.count:o.geometry.attributes.position.count)/3;o.castShadow=true;o.receiveShadow=true;for(const m of Array.isArray(o.material)?o.material:[o.material]){if(!found.has(m.uuid)){found.add(m.uuid);materials.push(m);m.userData.emits=!!m.emissive&&!m.emissive.equals(new THREE.Color(0));}if(m.transparent){o.castShadow=false;m.depthWrite=false;}if(m.name==='glass'){m.opacity=.17;m.roughness=.13;}}});
 if(doorLeft)doorLeftX=doorLeft.position.x;if(doorRight)doorRightX=doorRight.position.x;
 $('triangles').textContent=tris.toLocaleString('en-US');$('materials').textContent=materials.length;$('asset-count').textContent=`${model.children.length} 组可编辑资产`;
 model.children.forEach((group,i)=>{const label=assetLabels[i]||[group.name.replace(/^\d+[_ ]*/,''),'Detail'];let n=0;group.traverse(o=>{if(o.isMesh)n+=(o.geometry.index?o.geometry.index.count:o.geometry.attributes.position.count)/3;});const row=document.createElement('label');row.className='asset';const input=document.createElement('input');input.type='checkbox';input.checked=true;input.setAttribute('aria-label',label[0]);input.onchange=()=>{if(transitioning||(mode==='interior'&&group===doorGroup)){input.checked=group.visible;return;}group.visible=input.checked;row.classList.toggle('off',!input.checked);};assetInputs.set(group,input);const text=document.createElement('span');text.className='asset-text';const b=document.createElement('b');b.textContent=label[0];const small=document.createElement('small');small.textContent=label[1];text.append(b,small);const num=document.createElement('span');num.className='asset-number';num.textContent=n.toLocaleString('en-US');row.append(input,text,num);$('asset-list').append(row);});
 setupVending();setupUmbrellas();if(rtOn)setRT(true);
 buildObjectCatalog();
 $('loading').classList.add('loaded');$('status').textContent='24 小时，暖光常在';applyMode();
  window.__rain24={ready:true,inspectProject(name){if(!inspectorClone)return null;const n=byName(inspectorClone,name);if(!n)return null;const c=new THREE.Box3().setFromObject(n).getCenter(new THREE.Vector3()).project(inspectorCamera),r=inspectCanvas.getBoundingClientRect();return {x:r.left+(c.x+1)/2*r.width,y:r.top+(1-c.y)/2*r.height};},
 vendScreen(){if(!vendRoot)return null;const c=new THREE.Box3().setFromObject(vendRoot).getCenter(new THREE.Vector3()).project(camera);return {x:(c.x+1)*innerWidth/2,y:(1-c.y)*innerHeight/2};},
  vend:{state:vend,slots:VEND_SLOTS,open:()=>jump('vending'),insertCoin:vendInsertCoin,select:vendSelect,take:vendTake,refund:vendRefund,restock:vendRestock,screen:()=>vendScreen()},umbrella:{states:umbrellaStates,metrics:umbrellaMetrics,use:useUmbrella,returnToRack:returnUmbrella,get active(){return activeUmbrella?.index||null;},project(index){const item=umbrellaStates.find(s=>s.index===index);if(!item)return null;const p=(item.open?item.canopy.localToWorld(item.canopy.userData.pickPoint.clone()):umbrellaBounds(item.fabric).getCenter(new THREE.Vector3())).project(camera);return {x:(p.x+1)*innerWidth/2,y:(1-p.y)*innerHeight/2,z:p.z};},rack(){if(!umbrellaRack)return null;const p=new THREE.Box3().setFromObject(umbrellaRack).getCenter(new THREE.Vector3()).project(camera);return {x:(p.x+1)*innerWidth/2,y:(1-p.y)*innerHeight/2,z:p.z};}},setRT,get rtOn(){return rtOn;},get vendingFocused(){return vendingFocused;},get composer(){return composer;},get reflector(){return reflector;},triangles:tris,meshes:meshCount,materials:materials.length,model,scene,renderer,camera,controls,jump,enterStore,exitStore,insideJump,doorLeft,doorRight,get mode(){return mode;},get transitioning(){return transitioning;},get doorAmount(){return doorAmount;},get roofVisible(){return roofVisible;},projectDoor(){const p=doorWorld.clone().project(camera);return {x:(p.x+1)*innerWidth/2,y:(1-p.y)*innerHeight/2,z:p.z};},onDoor};
},error=>{$('loading-title').textContent='暂时无法打开场景';$('loading-detail').textContent='请用支持 WebGL 2 的现代浏览器打开。';console.error(error);window.__rain24={error:String(error)};});
// ================= 零食售货机：投币 → 选货道 → 弹簧转动 → 商品落入取货口 → 开翻板取货 =================
const VEND_KINDS=[['bottle','bottle','bottle'],['can','can','can'],['pouch','pouch','pouch'],['box','box','box'],['pouch','box','pouch']];
const VEND_PRODUCT={bottle:{name:'焙茶饮',price:5},can:{name:'柚子气泡汽水',price:6},pouch:{name:'海盐米脆',price:4},box:{name:'味噌热汤碗',price:8}};
const VEND_SLOTS=[];'ABCDE'.split('').forEach((L,r)=>[0,1,2].forEach(c=>{const kind=VEND_KINDS[r][c];VEND_SLOTS.push({id:`${L}${c+1}`,kind,...VEND_PRODUCT[kind]});}));
const vend={balance:0,stock:Object.fromEntries(VEND_SLOTS.map(s=>[s.id,1])),tray:null,busy:false,taken:[],chosen:null,top:'请投币',bottom:'INSERT COIN',ledColor:'#ffd28a'};
const MAX_BALANCE=20;
let vendRoot=null,vendLed=null,vendSign=null,vendAnims=[];const vendItems=new Map();
const slotById=id=>VEND_SLOTS.find(s=>s.id===id);
const vendAlive=()=>!!vendRoot&&mode==='exterior'&&vendingFocused;
const cn=name=>byName(vendRoot,name);
const fmt=v=>`¥${Number.isInteger(v)?v:v.toFixed(1)}`;

function canvasPlane(w,h,cw,ch,draw,glow){
 const cv=document.createElement('canvas');cv.width=cw;cv.height=ch;const tex=new THREE.CanvasTexture(cv);tex.colorSpace=THREE.SRGBColorSpace;tex.anisotropy=4;
 const mat=new THREE.MeshBasicMaterial({map:tex,toneMapped:false});mat.color.setScalar(glow);
 const mesh=new THREE.Mesh(new THREE.PlaneGeometry(w,h),mat);mesh.name='Overlay';
 mesh.userData.redraw=()=>{draw(cv.getContext('2d'),cw,ch);tex.needsUpdate=true;};mesh.userData.redraw();return mesh;
}
let umbrellaRack=null,umbrellaStatusPlane=null,umbrellaBusy=false,activeUmbrella=null;
const umbrellaStates=[];let umbrellaStatus={top:'门口雨伞',bottom:'3/3 · 点击取用',color:'#ffd28a'};
function drawUmbrellaStatus(g,w,h){
 g.fillStyle='#10201d';g.fillRect(0,0,w,h);g.strokeStyle='#d4b27b';g.lineWidth=6;g.strokeRect(10,10,w-20,h-20);
 g.textAlign='center';g.textBaseline='middle';g.fillStyle='#f0d29b';g.shadowColor='#f0d29b';g.shadowBlur=12;
 g.font='700 52px "Microsoft YaHei","Noto Sans CJK SC",sans-serif';g.fillText(umbrellaStatus.top,w/2,h*.36);
 g.fillStyle=umbrellaStatus.color;g.shadowColor=umbrellaStatus.color;g.font='600 34px "Microsoft YaHei","Noto Sans CJK SC",sans-serif';
 let s=umbrellaStatus.bottom;while(g.measureText(s).width>w-36&&parseInt(g.font,10)>20)g.font=`600 ${parseInt(g.font,10)-2}px "Microsoft YaHei","Noto Sans CJK SC",sans-serif`;
 g.fillText(s,w/2,h*.70);
}
function umbrellaBounds(root){
 root.updateWorldMatrix(true,true);const box=new THREE.Box3();
 root.traverseVisible(n=>{if(!n.isMesh||!n.geometry)return;if(!n.geometry.boundingBox)n.geometry.computeBoundingBox();box.union(n.geometry.boundingBox.clone().applyMatrix4(n.matrixWorld));});return box;
}
function moveUmbrellaWorld(root,delta){const p=root.getWorldPosition(new THREE.Vector3()).add(delta);root.position.copy(root.parent.worldToLocal(p));root.updateWorldMatrix(true,true);}
let umbrellaGroundY=.029,umbrellaSupportY=.074;
function umbrellaCanopy(root,fabric,axis){
 // A complete, handle-down umbrella. Only the fabric, ribs and telescopic shaft
 // change shape; the grounded J handle never shrinks or detaches during a fold.
 const canopy=new THREE.Group();canopy.name='Open Canopy';canopy.position.set(axis.x,0,axis.z);
 const color=fabric?.material?.color?.clone()||new THREE.Color(0x467d7b);
 const cloth=new THREE.MeshStandardMaterial({color,roughness:.82,side:THREE.DoubleSide});
 const clothAlt=cloth.clone();clothAlt.color.multiplyScalar(.95);
 const steel=new THREE.MeshStandardMaterial({color:0x9ca8ab,metalness:.72,roughness:.35});
 const ribMaterial=new THREE.MeshStandardMaterial({color:0x303d3e,metalness:.48,roughness:.5});
 const handleMaterial=new THREE.MeshStandardMaterial({color:0x624831,roughness:.55});
 const rods=[],panels=[],mainRibs=[],braces=[],seams=[];
 function rod(name,radius,material){const m=new THREE.Mesh(new THREE.CylinderGeometry(radius,radius,1,6),material);m.name=name;m.castShadow=true;m.receiveShadow=true;canopy.add(m);return m;}
 function link(mesh,a,b){const d=b.clone().sub(a);mesh.position.copy(a).add(b).multiplyScalar(.5);mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.clone().normalize());mesh.scale.y=d.length();}
 const shaft=rod('Open Shaft',.006,steel),tip=rod('Crown Finial',.008,steel),runner=rod('Sliding Runner',.015,ribMaterial);
 const gripPoints=[[0,.235,0],[0,.09,0],[.006,.043,0],[.029,.021,0],[.059,.025,0],[.076,.049,0],[.074,.087,0]].map(p=>new THREE.Vector3(...p));
 const handle=new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(gripPoints),28,.012,8,false),handleMaterial);handle.name='Open Hook Handle';handle.castShadow=true;canopy.add(handle);
 const collar=rod('Handle Ferrule',.010,steel);link(collar,new THREE.Vector3(0,.218,0),new THREE.Vector3(0,.248,0));
 const cap=new THREE.Mesh(new THREE.SphereGeometry(.012,8,6),ribMaterial);cap.name='Crown Cap';canopy.add(cap);
 const radial=6,angular=6;
 for(let panel=0;panel<8;panel++){
  const positions=new Float32Array((1+radial*(angular+1))*3),indices=[];
  for(let j=0;j<angular;j++)indices.push(0,1+j+1,1+j);
  for(let ring=1;ring<radial;ring++)for(let j=0;j<angular;j++){const a=1+(ring-1)*(angular+1)+j,b=a+1,c=a+angular+1,d=c+1;indices.push(a,b,c,b,d,c);}
  const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(positions,3));geo.setIndex(indices);
  const mesh=new THREE.Mesh(geo,panel%2?clothAlt:cloth);mesh.name=`Canopy Panel ${String(panel+1).padStart(2,'0')}`;mesh.castShadow=true;mesh.receiveShadow=true;canopy.add(mesh);panels.push(mesh);
  const rib=[];for(let k=0;k<4;k++)rib.push(rod(`Main Rib ${panel+1}.${k+1}`,.0021,ribMaterial));mainRibs.push(rib);
  braces.push(rod(`Stretcher ${panel+1}`,.0025,steel));
  const line=new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(),new THREE.Vector3()]),new THREE.LineBasicMaterial({color:color.clone().multiplyScalar(.63)}));line.name=`Panel Seam ${panel+1}`;line.raycast=()=>{};canopy.add(line);seams.push(line);
 }
 const handleBox=new THREE.Box3().setFromObject(handle);canopy.position.y=-handleBox.min.y;
 Object.assign(canopy.userData,{radius:.47,panelCount:8,ribCount:8,braceCount:8,groundOffset:canopy.position.y,pickPoint:new THREE.Vector3()});
 canopy.userData.setOpenAmount=amount=>{
  const k=THREE.MathUtils.clamp(amount,0,1),radius=.025+.445*k,apex=.69+.27*k,drop=.39-.17*k,runnerY=.27+.26*k;
  const point=(s,a)=>{const between=Math.sin(a*4)**2,r=radius*s*(1-.035*between*s**6);return new THREE.Vector3(r*Math.cos(a),apex-drop*(.28*s+.72*s*s)+.009*between*Math.sin(Math.PI*s),r*Math.sin(a));};
  link(shaft,new THREE.Vector3(0,.225,0),new THREE.Vector3(0,apex+.012,0));link(tip,new THREE.Vector3(0,apex+.008,0),new THREE.Vector3(0,apex+.046,0));link(runner,new THREE.Vector3(0,runnerY-.021,0),new THREE.Vector3(0,runnerY+.021,0));cap.position.set(0,apex+.009,0);
  for(let panel=0;panel<8;panel++){
   const attr=panels[panel].geometry.attributes.position;attr.setXYZ(0,0,apex,0);let index=1;
   for(let ring=1;ring<=radial;ring++)for(let j=0;j<=angular;j++){const p=point(ring/radial,(panel+j/angular)*Math.PI/4);attr.setXYZ(index++,p.x,p.y,p.z);}
   attr.needsUpdate=true;panels[panel].geometry.computeVertexNormals();panels[panel].geometry.computeBoundingBox();panels[panel].geometry.computeBoundingSphere();
   const a=panel*Math.PI/4;
   for(let part=0;part<4;part++){const p=point(part/4,a),q=point((part+1)/4,a);p.y-=.004;q.y-=.004;link(mainRibs[panel][part],p,q);}
   const joint=point(.57,a);joint.y-=.006;link(braces[panel],new THREE.Vector3(0,runnerY,0),joint);
   const stitch=[];for(let j=0;j<=8;j++){const p=point(j/8,a);p.y+=.0015;stitch.push(p);}seams[panel].geometry.dispose();seams[panel].geometry=new THREE.BufferGeometry().setFromPoints(stitch);
  }
  canopy.userData.pickPoint.copy(point(.65,Math.PI/2));canopy.userData.openAmount=k;
 };
 canopy.userData.setOpenAmount(0);canopy.visible=false;root.add(canopy);return canopy;
}
function makeUmbrellaContactShadow(parent){
 const cv=document.createElement('canvas');cv.width=cv.height=128;const g=cv.getContext('2d'),fade=g.createRadialGradient(64,64,2,64,64,63);
 fade.addColorStop(0,'rgba(10,20,18,.62)');fade.addColorStop(.32,'rgba(10,20,18,.32)');fade.addColorStop(1,'rgba(10,20,18,0)');g.fillStyle=fade;g.fillRect(0,0,128,128);
 const texture=new THREE.CanvasTexture(cv),shadow=new THREE.Mesh(new THREE.PlaneGeometry(.17,.14),new THREE.MeshBasicMaterial({map:texture,transparent:true,opacity:.62,depthWrite:false,toneMapped:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1}));
 shadow.name='Umbrella Contact Shadow';shadow.rotation.x=-Math.PI/2;shadow.visible=false;parent.add(shadow);return shadow;
}
function updateUmbrellaContactShadow(state){
 const shadow=state.contactShadow;if(!shadow)return;shadow.visible=state.taken;if(!state.taken)return;
 const box=umbrellaBounds(state.root),contact=new THREE.Vector3();let count=0;
 state.root.traverseVisible(n=>{if(!n.isMesh)return;const positions=n.geometry?.attributes.position;if(!positions)return;for(let i=0;i<positions.count;i++){const p=new THREE.Vector3().fromBufferAttribute(positions,i).applyMatrix4(n.matrixWorld);if(p.y<=box.min.y+.004){contact.add(p);count++;}}});
 if(!count)contact.copy(box.getCenter(new THREE.Vector3()));else contact.multiplyScalar(1/count);contact.y=umbrellaGroundY+.0006;
 shadow.position.copy(shadow.parent.worldToLocal(contact));shadow.scale.setScalar(state.canopy.visible?1:.6);
}
function setupUmbrellas(){
 const cozy=byName(model,'13 Cozy Details');umbrellaRack=byName(cozy,'Entry Umbrella Stand');if(!umbrellaRack)return;
 const sidewalk=byName(byName(model,'05_Pavement'),'Sidewalk'),slab=byName(sidewalk,'Slab'),base=byName(umbrellaRack,'Weighted Base');
 if(slab)umbrellaGroundY=new THREE.Box3().setFromObject(slab).max.y;
 if(base){let box=new THREE.Box3().setFromObject(base);moveUmbrellaWorld(umbrellaRack,new THREE.Vector3(0,umbrellaGroundY-box.min.y,0));umbrellaSupportY=new THREE.Box3().setFromObject(base).max.y;}
 const rackCenter=umbrellaRack.getWorldPosition(new THREE.Vector3());
 for(let i=1;i<=3;i++){
  const root=byName(umbrellaRack,`Umbrella ${String(i).padStart(2,'0')}`);if(!root)continue;
  const fabric=byName(root,'Folded Fabric'),shaft=byName(root,'Shaft');
  moveUmbrellaWorld(root,new THREE.Vector3(0,umbrellaSupportY-umbrellaBounds(root).min.y,0));
  root.updateWorldMatrix(true,true);const inverse=root.matrixWorld.clone().invert(),shaftBox=new THREE.Box3().setFromObject(shaft||fabric).applyMatrix4(inverse),axis=shaftBox.getCenter(new THREE.Vector3());
  const folded=new THREE.Group();folded.name='Folded Umbrella';for(const child of [...root.children])folded.add(child);root.add(folded);
  const home=root.position.clone(),canopy=umbrellaCanopy(root,fabric,axis),rootWorld=root.getWorldPosition(new THREE.Vector3()),footOffset=rootWorld.y-umbrellaBounds(folded).min.y;
  const displayWorld=new THREE.Vector3(rackCenter.x-.85,umbrellaGroundY+.001+footOffset,rackCenter.z+.45),displayPosition=root.parent.worldToLocal(displayWorld);
  umbrellaStates.push({index:i,root,fabric,folded,canopy,home,displayPosition,contactShadow:makeUmbrellaContactShadow(cozy),taken:false,open:false});
 }
 const face=byName(byName(cozy,'Entry Welcome Plaque'),'Face');
 if(face&&umbrellaStates.length){face.updateWorldMatrix(true,true);cozy.updateWorldMatrix(true,true);const box=new THREE.Box3().setFromObject(face),center=box.getCenter(new THREE.Vector3()),size=box.getSize(new THREE.Vector3());umbrellaStatusPlane=canvasPlane(size.x*.90,size.y*.84,640,320,drawUmbrellaStatus,1);umbrellaStatusPlane.name='Umbrella Status';umbrellaStatusPlane.position.copy(cozy.worldToLocal(new THREE.Vector3(center.x,center.y,box.max.z+.006)));umbrellaStatusPlane.renderOrder=3;cozy.add(umbrellaStatusPlane);}
 updateUmbrellaStatus('点击雨伞取用');
}
function updateUmbrellaStatus(note,color='#ffd28a'){
 const remaining=umbrellaStates.filter(s=>!s.taken).length;
 umbrellaStatus={top:`门口雨伞 ${remaining}/${umbrellaStates.length||3}`,bottom:note,color};umbrellaStatusPlane?.userData.redraw();
 if(umbrellaFocused&&mode==='exterior')$('status').textContent=`${umbrellaStatus.top} · ${note}`;
}
function settleUmbrella(state){moveUmbrellaWorld(state.root,new THREE.Vector3(0,umbrellaGroundY+.001-umbrellaBounds(state.root).min.y,0));updateUmbrellaContactShadow(state);}
async function useUmbrella(index){
 if(umbrellaBusy)return;const state=umbrellaStates.find(s=>s.index===index);if(!state)return;
 if(state.taken){if(activeUmbrella!==state)return;umbrellaBusy=true;
  try{
   if(!state.open){state.canopy.userData.setOpenAmount(0);state.canopy.visible=true;state.folded.visible=false;settleUmbrella(state);await tween(420,k=>state.canopy.userData.setOpenAmount(k));state.open=true;updateUmbrellaStatus('已展开 · 伞杆与撑骨完整 · 再点收拢','#bce6d0');}
   else{await tween(340,k=>state.canopy.userData.setOpenAmount(1-k));state.canopy.visible=false;state.folded.visible=true;state.open=false;settleUmbrella(state);updateUmbrellaStatus('已收拢 · 点伞架归还');}
  }finally{umbrellaBusy=false;}return;
 }
 if(activeUmbrella){await returnUmbrella();if(activeUmbrella)return;}
 umbrellaBusy=true;state.taken=true;activeUmbrella=state;
 try{const from=state.root.position.clone(),to=state.displayPosition.clone();await tween(420,k=>{state.root.position.lerpVectors(from,to,k);state.root.position.y+=Math.sin(Math.PI*k)*.11;});settleUmbrella(state);updateUmbrellaStatus('已取用并落地 · 再点雨伞展开','#bce6d0');}finally{umbrellaBusy=false;}
}
async function returnUmbrella(){
 if(umbrellaBusy)return;if(!activeUmbrella){updateUmbrellaStatus('当前没有已取用的雨伞','#ffb0a0');return;}
 umbrellaBusy=true;const state=activeUmbrella;
 try{
  if(state.open){await tween(300,k=>state.canopy.userData.setOpenAmount(1-k));state.canopy.visible=false;state.folded.visible=true;state.open=false;settleUmbrella(state);}
  state.contactShadow.visible=false;const from=state.root.position.clone();await tween(420,k=>{state.root.position.lerpVectors(from,state.home,k);state.root.position.y+=Math.sin(Math.PI*k)*.11;});state.root.position.copy(state.home);
  state.taken=false;activeUmbrella=null;updateUmbrellaStatus('已归还 · 点击雨伞取用');
 }finally{umbrellaBusy=false;}
}
function umbrellaMetrics(){return umbrellaStates.map(s=>{const box=umbrellaBounds(s.root);let canopyMeshes=0;s.canopy.traverse(n=>{if(n.isMesh)canopyMeshes++;});const supportY=s.taken?umbrellaGroundY:umbrellaSupportY;return {index:s.index,taken:s.taken,open:s.open,bottom:box.min.y,groundY:umbrellaGroundY,supportY,restGap:box.min.y-supportY,canopyMeshes,panelCount:s.canopy.userData.panelCount,ribCount:s.canopy.userData.ribCount,braceCount:s.canopy.userData.braceCount,hasShaft:!!s.canopy.getObjectByName('Open Shaft'),hasHandle:!!s.canopy.getObjectByName('Open Hook Handle'),homeError:s.taken?null:s.root.position.distanceTo(s.home)};});}

function umbrellaActionFor(hit){
 for(let n=hit;n&&n!==model;n=n.parent){const name=nmOf(n),match=name.match(/^Umbrella 0([1-3])$/);if(match)return ()=>activeUmbrella&&activeUmbrella.index!==Number(match[1])?returnUmbrella().then(()=>useUmbrella(Number(match[1]))):useUmbrella(Number(match[1]));if(name==='Umbrella Status'||n===umbrellaRack)return ()=>returnUmbrella();}
 return null;
}
function umbrellaActionAt(x,y){if(mode!=='exterior'||!umbrellaFocused||!umbrellaRack)return null;const hit=hitAt(x,y);return hit?umbrellaActionFor(hit):null;}
function drawLed(g,w,h){
 g.fillStyle='#06100c';g.fillRect(0,0,w,h);const gr=g.createLinearGradient(0,0,0,h);gr.addColorStop(0,'#ffffff14');gr.addColorStop(1,'#00000000');g.fillStyle=gr;g.fillRect(0,0,w,h);
 g.fillStyle=vend.ledColor;g.textAlign='center';g.textBaseline='middle';g.shadowColor=vend.ledColor;g.shadowBlur=10;
 const fit=(text,size,family)=>{let s=size;g.font=`${family.replace('$',s)}`;while(s>12&&g.measureText(text).width>w-20){s-=2;g.font=family.replace('$',s);}};
 const cjk='600 $px "PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif',mono='700 $px "SF Mono",Menlo,Consolas,monospace';
 fit(vend.top,34,cjk);g.fillText(vend.top,w/2,h*.31);
 fit(vend.bottom,50,mono);g.fillText(vend.bottom,w/2,h*.74);
}
function drawSign(g,w,h){
 const gr=g.createLinearGradient(0,0,0,h);gr.addColorStop(0,'#46291a');gr.addColorStop(1,'#241409');g.fillStyle=gr;g.fillRect(0,0,w,h);
 g.strokeStyle='#e2b884';g.lineWidth=5;g.strokeRect(14,14,w-28,h-28);g.strokeStyle='#e2b88455';g.lineWidth=2;g.strokeRect(26,26,w-52,h-52);
 g.shadowColor='#ffb25a';g.shadowBlur=26;g.fillStyle='#ffe2ae';g.textBaseline='middle';
 g.textAlign='left';g.font='700 100px "Songti SC","Noto Serif CJK SC","STSong","SimSun",serif';g.fillText('零食售货机',60,h*.52);
 g.textAlign='right';g.font='700 50px Georgia,serif';g.fillStyle='#ffc978';g.fillText('SNACK 24',w-60,h*.38);
 g.shadowBlur=8;g.font='600 24px Georgia,serif';g.fillStyle='#f4d9ae';g.fillText('OPEN ALL NIGHT',w-60,h*.70);
}
function placeOverlay(node,mesh,sizeBox){
 node.updateWorldMatrix(true,true);const b=new THREE.Box3().setFromObject(node),c=b.getCenter(new THREE.Vector3()),sz=b.getSize(new THREE.Vector3());
 mesh.geometry.dispose();mesh.geometry=new THREE.PlaneGeometry(sz.x*sizeBox,sz.y*sizeBox);
 mesh.position.copy(vendRoot.worldToLocal(new THREE.Vector3(c.x,c.y,b.max.z+.0015)));vendRoot.add(mesh);
}
function setupVending(){
  vendRoot=byName(model,'14 Vending Machine');if(!vendRoot)return;
 vendRoot.updateWorldMatrix(true,true);
 const windowGlass=byName(byName(vendRoot,'Window'),'Glass');
 if(windowGlass?.isMesh){windowGlass.material=windowGlass.material.clone();windowGlass.material.envMapIntensity=.2;windowGlass.material.roughness=.25;}
 vendSign=canvasPlane(1,1,1024,230,drawSign,1.1);vendLed=canvasPlane(1,1,256,112,drawLed,1.0);
 const signNode=byName(vendRoot,'Sign Panel'),ledNode=byName(vendRoot,'LED Screen');
 if(signNode)placeOverlay(signNode,vendSign,.97);if(ledNode)placeOverlay(ledNode,vendLed,.96);
  for(const s of VEND_SLOTS){const n=byName(vendRoot,`Item ${s.id}`);if(n)vendItems.set(s.id,n);}
  initVendMachine();syncVendScene();setLed('请投币','INSERT COIN','#ffd28a');
}
function setLed(top,bottom,color='#ffd28a'){
 vend.top=top;vend.bottom=bottom;vend.ledColor=color;vendLed?.userData.redraw();refreshVendUi();
}
// 主场景里：已售出的商品从货道消失；补货后恢复
function syncVendScene(){for(const [id,n] of vendItems)n.visible=vend.stock[id]>0||vend.tray===id;}

// ---- 简易补间 ----
function tween(dur,fn,ease=t=>t*t*(3-2*t)){return new Promise(res=>{vendAnims.push({t:0,dur:Math.max(16,reducedMotion?Math.min(dur,60):dur),fn,ease,res});});}
function updateVendAnims(ms){
 if(!vendAnims.length)return;const done=[];
 for(const a of vendAnims){a.t+=ms;const k=Math.min(1,a.t/a.dur);a.fn(a.ease(k));if(k>=1)done.push(a);}
 if(done.length){vendAnims=vendAnims.filter(a=>!done.includes(a));for(const a of done)a.res();}
}
function flushVendAnims(){const list=vendAnims;vendAnims=[];for(const a of list){try{a.fn(1);}catch{}a.res();}}

// ---- 状态仅显示在模型 LED 和页面状态栏 ----
function refreshVendUi(){
 if(!vendAlive())return;
 $('status').textContent=`余额 ${fmt(vend.balance)} · ${vend.top} ${vend.bottom}`.trim();
}
// 初始化主场景里的售货机节点，后续动作直接作用于这些模型
function initVendMachine(){
 for(const s of VEND_SLOTS){const it=cn(`Item ${s.id}`);if(!it)continue;it.userData.home=it.position.clone();it.visible=vend.stock[s.id]>0;}
 for(const s of VEND_SLOTS){const c=cn(`Coil ${s.id}`);if(c){c.userData.home=c.position.clone();const b=new THREE.Box3().setFromObject(c);c.userData.pivotY=(b.min.y+b.max.y)/2-c.getWorldPosition(new THREE.Vector3()).y;}}
 const flap=cn('Pickup Flap');if(flap)flap.rotation.x=0;
}
function trayMetrics(item){
 const tb=new THREE.Box3().setFromObject(cn('Tray')),ib=new THREE.Box3().setFromObject(item),ic=ib.getCenter(new THREE.Vector3());
 return {drop:ib.min.y-tb.max.y-.002,back:-.24,forward:.28,tbMinZ:tb.min.z,ic};   // drop：商品底到托盘面的下落距离（正值）
}
function placeInTray(item){const home=item.userData.home||item.position.clone(),m=trayMetrics(item);item.position.set(home.x,home.y-m.drop+.0,home.z+m.back+m.forward);}

// ---- 动作 ----
async function vendInsertCoin(v){
 if(!vendAlive()||vend.busy)return;
 if(vend.balance+v>MAX_BALANCE){setLed('余额已满',fmt(vend.balance),'#ffb0a0');return;}
 vend.busy=true;refreshVendUi();
 const slot=cn('Coin Slot');
 if(slot){const b=new THREE.Box3().setFromObject(slot),c=b.getCenter(new THREE.Vector3());
  const coin=new THREE.Mesh(new THREE.CylinderGeometry(.02,.02,.004,20),new THREE.MeshStandardMaterial({color:0xd8b25f,metalness:.9,roughness:.28}));
  coin.rotation.x=Math.PI/2;vendRoot.updateWorldMatrix(true,true);vendRoot.add(coin);
  const from=vendRoot.worldToLocal(new THREE.Vector3(c.x,c.y,b.max.z+.16)),to=vendRoot.worldToLocal(new THREE.Vector3(c.x,c.y,b.max.z+.004));coin.position.copy(from);
  await tween(380,k=>{coin.position.lerpVectors(from,to,k);});
  coin.parent?.remove(coin);coin.geometry.dispose();coin.material.dispose();
 }else await tween(200,()=>{});
 if(!vendAlive()){vend.busy=false;return;}
 vend.balance+=v;vend.busy=false;setLed('请选择商品',fmt(vend.balance),'#ffd28a');refreshVendUi();
}
async function pressButton(id){const b=cn(`Button ${id}`);if(!b)return;const z0=b.position.z;await tween(110,k=>{b.position.z=z0-.008*k;});await tween(140,k=>{b.position.z=z0-.008*(1-k);});}
async function vendSelect(id){
 if(!vendAlive()||vend.busy)return;
 const slot=slotById(id);if(!slot)return;
 void pressButton(id);
 if(vend.stock[id]<=0){setLed('已售出',id,'#ffb0a0');return;}
 if(vend.tray){setLed('请先取货','▼ 取货口','#ffb0a0');return;}
 if(vend.balance<slot.price){setLed(`余额不足 ${fmt(slot.price)}`,fmt(vend.balance),'#ffb0a0');vend.chosen=id;refreshVendUi();return;}
 // 出货
 vend.busy=true;vend.chosen=id;vend.balance-=slot.price;vend.tray=id;
 setLed('出货中',id,'#ffd28a');refreshVendUi();
 const item=cn(`Item ${id}`),coil=cn(`Coil ${id}`);
 if(item&&coil){
  const home=item.userData.home||item.position.clone(),cHome=coil.userData.home||coil.position.clone(),pv=coil.userData.pivotY||.049,m=trayMetrics(item);
  const turn=tween(820,k=>{const th=k*Math.PI*2;coil.rotation.z=th;coil.position.set(cHome.x+pv*Math.sin(th),cHome.y+pv*(1-Math.cos(th)),cHome.z);},t=>t);
  await tween(480,()=>{});                                      // 弹簧先转半圈
  await tween(220,k=>{item.position.z=home.z+m.back*k;});       // 商品被推出货道，掉向后方落货口
  const fall=tween(480,k=>{item.position.y=home.y-m.drop*k*k;},t=>t);
  await Promise.all([turn,fall]);
  coil.rotation.z=0;coil.position.copy(cHome);
  await tween(110,k=>{item.position.y=home.y-m.drop+.014*Math.sin(Math.PI*k);});   // 落地小弹跳
  await tween(300,k=>{item.position.z=home.z+m.back+m.forward*k;});                 // 滑到取货口前部
 }else await tween(400,()=>{});
 vend.stock[id]=0;syncVendScene();vend.busy=false;
 if(vendAlive()){setLed('请取货','▼ 取货口','#9fe0b0');refreshVendUi();}
}
async function vendTake(){
 if(!vendAlive()||vend.busy)return;
 if(!vend.tray){setLed('取货口为空','','#ffb0a0');return;}
 vend.busy=true;refreshVendUi();
 const id=vend.tray,slot=slotById(id),flap=cn('Pickup Flap'),item=cn(`Item ${id}`);
 if(flap)await tween(340,k=>{flap.rotation.x=1.3*k;});
 if(item){const p0=item.position.clone();await tween(420,k=>{item.position.y=p0.y+.10*k;item.position.z=p0.z+.20*k;item.scale.setScalar(1-.15*k);});item.visible=false;item.scale.setScalar(1);}
 if(flap)await tween(280,k=>{flap.rotation.x=1.3*(1-k);});
 vend.taken.push(slot.name);vend.tray=null;syncVendScene();vend.busy=false;
 if(vendAlive()){setLed('谢谢惠顾',fmt(vend.balance),'#9fe0b0');refreshVendUi();}
}
async function vendRefund(){
 if(!vendAlive()||vend.busy)return;
 if(vend.balance<=0){setLed('没有余额','¥0','#ffb0a0');return;}
 const v=vend.balance;vend.busy=true;refreshVendUi();await tween(300,()=>{});vend.balance=0;vend.busy=false;
 if(vendAlive()){setLed('已退币',fmt(v),'#9fe0b0');refreshVendUi();}
}
async function vendRestock(){
 if(!vendAlive()||vend.busy)return;
 vend.busy=true;refreshVendUi();
 vend.tray=null;
 for(const s of VEND_SLOTS){vend.stock[s.id]=1;const it=cn(`Item ${s.id}`);if(it){it.position.copy(it.userData.home||it.position);it.visible=true;}}
 vend.taken=[];vend.chosen=null;syncVendScene();await tween(220,()=>{});vend.busy=false;
 if(vendAlive()){setLed('已补货','15/15','#9fe0b0');refreshVendUi();}
}
// ---- 主场景售货机射线命中 ----
function vendingActionFor(hit){
 for(let n=hit;n&&n!==vendRoot;n=n.parent){
  const name=nmOf(n);let m;
  if((m=name.match(/^Button ([A-E][1-3])(?: \d+)?$/)))return ()=>vendSelect(m[1]);
  if((m=name.match(/^Item ([A-E][1-3])(?: \d+)?$/)))return ()=>vendSelect(m[1]);
  if(name==='Coin Slot')return ()=>vendInsertCoin(5);
  if(name==='Coin Return')return ()=>vendRefund();
  if(name==='Restock Button')return ()=>vendRestock();
  if(name==='Pickup Flap'||name==='Bay')return ()=>vendTake();
 }
 return null;
}
function vendingActionAt(x,y){if(!vendAlive())return null;const hit=hitAt(x,y);return hit?vendingActionFor(hit):null;}

// ---- 街边：点击售货机进入可直接操作的近景 ----
function vendTarget(){return {object:vendRoot,type:'vending',action:'vending',title:'零食售货机',kicker:'街边设备 / SNACK VENDING',subtitle:'3 列 × 5 排 · 15 个货道 · 模型内直接操作',description:'在场景里点击投币口、货道按钮、退币钮、取货翻板和补货钮，售货机 LED 会显示余额与操作状态。'};}
function onVending(x,y){if(mode!=='exterior'||!vendRoot)return false;const hit=hitAt(x,y);for(let n=hit;n&&n!==model;n=n.parent)if(n===vendRoot)return true;return false;}
function vendScreen(){if(!vendRoot)return null;const c=new THREE.Box3().setFromObject(vendRoot).getCenter(new THREE.Vector3()).project(camera);return {x:(c.x+1)*innerWidth/2,y:(1-c.y)*innerHeight/2};}

let slowFrames=0,lastFrameAt=performance.now();
function watchFrameCost(){const now=performance.now(),cost=now-lastFrameAt;lastFrameAt=now;if(!rtOn||rtForce||document.hidden){slowFrames=0;return;}slowFrames=cost>95?slowFrames+1:Math.max(0,slowFrames-2);if(slowFrames>40){slowFrames=0;setRT(false,'画面较慢，已自动关闭光追质感（可手动重新开启）');}}
function resize(){renderer.setSize(innerWidth,innerHeight,false);if(composer){composer.setPixelRatio(renderer.getPixelRatio());composer.setSize(innerWidth,innerHeight);}if(gtaoPass)gtaoPass.setSize(innerWidth,innerHeight);if(bloomPass)bloomPass.resolution.set(innerWidth,innerHeight);camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();resizeInspector();}
addEventListener('resize',resize);resize();applyMode();const clock=new THREE.Clock();
renderer.setAnimationLoop(()=>{
 const dt=Math.min(clock.getDelta(),.05);if(Math.abs(camera.fov-fovGoal)>.01){camera.fov=THREE.MathUtils.damp(camera.fov,fovGoal,reducedMotion?24:5,dt);camera.updateProjectionMatrix();}doorAmount=THREE.MathUtils.damp(doorAmount,doorGoal,reducedMotion?26:7,dt);if(Math.abs(doorAmount-doorGoal)<.0003)doorAmount=doorGoal;if(doorLeft)doorLeft.position.x=doorLeftX-doorAmount*1.02;if(doorRight)doorRight.position.x=doorRightX+doorAmount*1.02;
 if(transition){transition.elapsed+=dt*1000;const i=transition.step,t=Math.min(1,transition.elapsed/transition.durations[i]),e=t*t*(3-2*t);camera.position.lerpVectors(transition.points[i],transition.points[i+1],e);controls.target.lerpVectors(transition.targets[i],transition.targets[i+1],e);camera.lookAt(controls.target);if(t>=1){transition.step++;transition.elapsed=0;if(transition.step>=transition.durations.length)finishPath();}}
 else if(mode==='interior'){setInteriorLook();}else{controls.update();}
 const hotspot=$('door-hotspot'),p=doorWorld.clone().project(camera),canShow=!!model&&mode==='exterior'&&!transitioning&&doorGroup?.visible&&p.z<1&&p.z>-1&&Math.abs(p.x)<.92&&Math.abs(p.y)<.78&&camera.position.z>.4;
 hotspot.hidden=!canShow;if(canShow){hotspot.style.left=`${(p.x+1)*innerWidth/2}px`;hotspot.style.top=`${(1-p.y)*innerHeight/2}px`;}
 rain.material.opacity=rtOn?.075:.13;
 if(rain.visible){for(let i=0;i<rainCount;i++){const d=drops[i];if(!reducedMotion){d.y-=dt*4.8;d.x-=dt*.12;if(d.y<.05)d.y=6.8;}let k=i*6;rainVertices[k]=d.x;rainVertices[k+1]=d.y;rainVertices[k+2]=d.z;rainVertices[k+3]=d.x+.012;rainVertices[k+4]=d.y+d.length;rainVertices[k+5]=d.z-.01;}rainGeo.attributes.position.needsUpdate=true;}
  updateVendAnims(dt*1000);
 renderMain(dt);watchFrameCost();
 if(inspectorDialog.open&&inspectorRenderer){inspectorControls.update();inspectorRenderer.render(inspectorScene,inspectorCamera);}
});
