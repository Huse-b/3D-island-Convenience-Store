import * as THREE from 'three';
import { GLTFLoader } from 'rain-gltf';
import { OrbitControls } from 'rain-orbit';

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
const camera=new THREE.PerspectiveCamera(43,1,.035,650);
const heroPosition=new THREE.Vector3(46,33,39),heroTarget=new THREE.Vector3(0,-.7,2);
camera.position.copy(heroPosition);
const controls=new OrbitControls(camera,canvas);
controls.target.copy(heroTarget);controls.enableDamping=true;controls.dampingFactor=.075;controls.panSpeed=.55;
controls.minDistance=3;controls.maxDistance=innerWidth<720?200:82;controls.maxPolarAngle=Math.PI*.49;
// The procedural daylight environment is created below for the whole scene.
const hemi=new THREE.HemisphereLight(0xc7bfa8,0x16141a,.38);scene.add(hemi);
const key=new THREE.DirectionalLight(0xadc0d7,.65);key.position.set(-12,23,14);key.castShadow=true;
key.shadow.mapSize.set(4096,4096);Object.assign(key.shadow.camera,{left:-26,right:26,top:26,bottom:-26,near:.2,far:75});
key.shadow.normalBias=.035;key.shadow.bias=-.0002;key.target.position.set(0,0,-1);scene.add(key,key.target);
const fill=new THREE.DirectionalLight(0x688caa,.3);fill.position.set(9,6,-5);scene.add(fill);
// The GLB carries the actual lights, so DCC imports and the viewer share them.
const practicals=[];
const street={intensity:0};
function collectStoreLights(root){
 root.traverse(o=>{if(!o.isLight)return;o.castShadow=false;o.userData.designIntensity=o.intensity;practicals.push(o);});
}

// One daylight environment lights the land, store and finite surrounding ocean.
const daylightDirection=key.position.clone().sub(key.target.position).normalize();
const skyMaterial=new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,
 uniforms:{sunDirection:{value:daylightDirection},uHorizon:{value:new THREE.Color(0xe6efeb)},uZenith:{value:new THREE.Color(0x92bed2)}},
 vertexShader:`varying vec3 vDirection;void main(){vDirection=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}`,
 fragmentShader:`varying vec3 vDirection;uniform vec3 sunDirection;uniform vec3 uHorizon;uniform vec3 uZenith;
 void main(){vec3 d=normalize(vDirection);float h=clamp(d.y,0.,1.);vec3 col=mix(uHorizon,uZenith,pow(h,.6));
 col+=vec3(.10,.085,.06)*pow(max(0.,dot(d,sunDirection)),12.);
 gl_FragColor=vec4(col,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }`});
// Capture this sky for PBR reflections, with a quiet presentation background.
const tropicalSky=new THREE.Mesh(new THREE.SphereGeometry(80,32,16),skyMaterial);
tropicalSky.name='Shared sunny daylight environment';
const daylightScene=new THREE.Scene();daylightScene.add(tropicalSky);
const daylightPMREM=new THREE.PMREMGenerator(renderer);
const daylightMap=daylightPMREM.fromScene(daylightScene,.12,.1,150);
scene.environment=daylightMap.texture;daylightPMREM.dispose();

const oceanUniforms={uTime:{value:0},uMotion:{value:1},uSun:{value:daylightDirection},
 uShallow:{value:new THREE.Color(0x9ed8c8)},uDeep:{value:new THREE.Color(0x287f96)}};
const oceanMaterial=new THREE.MeshStandardMaterial({color:0xffffff,roughness:.32,metalness:0,envMapIntensity:.65,transparent:true,opacity:.49,depthWrite:false});
oceanMaterial.name='Daylit turquoise water / shared PBR lighting';
oceanMaterial.onBeforeCompile=shader=>{
 Object.assign(shader.uniforms,oceanUniforms);
 shader.vertexShader=shader.vertexShader.replace('#include <common>',`#include <common>
 uniform float uTime;uniform float uMotion;varying vec3 vOceanWorld;`);
 shader.vertexShader=shader.vertexShader.replace('#include <beginnormal_vertex>',`#include <beginnormal_vertex>
 float t=uTime;float ax=position.x*.73+position.z*.43+t*.83;float bx=position.x*1.4-position.z*.61+t*1.1;
 vec2 edgeQ=abs(position.xz-vec2(0.,2.))-vec2(14.35,16.35);
 float edgeDistance=length(max(edgeQ,0.))+min(max(edgeQ.x,edgeQ.y),0.)-.65;
 float waveEdge=1.-smoothstep(-.8,0.,edgeDistance);
 objectNormal=normalize(vec3(uMotion*waveEdge*(-cos(ax)*.01168-cos(bx)*.0112),1.,uMotion*waveEdge*(-cos(ax)*.00688+cos(bx)*.00488)));`);
 shader.vertexShader=shader.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
 transformed.y+=uMotion*waveEdge*(sin(position.x*.73+position.z*.43+uTime*.83)*.016+sin(position.x*1.4-position.z*.61+uTime*1.1)*.008);
 vOceanWorld=(modelMatrix*vec4(transformed,1.)).xyz;`);
 shader.fragmentShader=shader.fragmentShader.replace('#include <common>',`#include <common>
 uniform float uTime;uniform vec3 uShallow;uniform vec3 uDeep;varying vec3 vOceanWorld;
 float oceanHash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
 float oceanNoise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(oceanHash(i),oceanHash(i+vec2(1,0)),f.x),mix(oceanHash(i+vec2(0,1)),oceanHash(i+vec2(1,1)),f.x),f.y);}
`);
 shader.fragmentShader=shader.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
 vec2 p=vOceanWorld.xz;float shore=length(p-vec2(0.,2.))-12.65;float angle=atan(p.x,p.y-2.);
 float depth=smoothstep(.1,4.6,shore);depth=clamp(depth+oceanNoise(p*.29)*.10-.05,0.,1.);vec3 water=mix(uShallow,uDeep,depth);
 vec2 warp=p+vec2(oceanNoise(p*.62+uTime*.04),oceanNoise(p*.57-uTime*.03))*.7;
 float ripple=sin(warp.x*2.5+warp.y*2.2+sin(warp.y*1.8-uTime*.6)*1.2+uTime*.8);
 float ripple2=sin(warp.x*2.7-warp.y*2.4+sin(warp.x*1.7+uTime*.3));
 float caustic=pow(1.-abs(ripple*ripple2),26.);water+=vec3(.035,.05,.04)*caustic*(1.-depth)*.25;
 float phase=shore*3.2-uTime*.85+oceanNoise(p*1.5)*.6;
 float foam=pow(max(0.,sin(phase)),20.)*(1.-smoothstep(.1,1.3,shore))*smoothstep(-.1,.12,shore);
 float wash=(1.-smoothstep(.03,.17,abs(shore-.14-sin(uTime*.7+a*4.)*.06)))*.20;
 float surfPhase=shore*2.4-uTime*.72+oceanNoise(p*1.35+uTime*.05)*.65;
 float breaks=smoothstep(.25,.74,oceanNoise(vec2(p.x*.95+uTime*.06,p.y*.47)));
 float crest=pow(max(0.,sin(surfPhase)),36.)*(1.-smoothstep(.05,1.25,shore))*smoothstep(-.12,.10,shore)*breaks;
 water=mix(water,vec3(.69,.82,.78),clamp(foam*.35+wash+crest*.17,0.,.5));
 diffuseColor.rgb=water;`);
};
oceanMaterial.customProgramCacheKey=()=> 'framed-daylit-ocean-v3-depth';

// A finite rectangle of sea sits inside the model's raised diorama frame.
const oceanRadii=new THREE.Vector2(15.,17.),waterY=-.455,segments=160,rings=30;
function roundedWaterPerimeter(hx,hz,r){
 const result=[];
 for(const [x,z,start] of [[hx-r,hz-r,0],[-hx+r,hz-r,Math.PI/2],[-hx+r,-hz+r,Math.PI],[hx-r,-hz+r,Math.PI*1.5]])
  for(let j=0;j<40;j++){const a=start+j*Math.PI/(2*39);result.push([x+r*Math.cos(a),2+z+r*Math.sin(a)]);}
 return result;
}
const waterPerimeter=roundedWaterPerimeter(oceanRadii.x,oceanRadii.y,.65);
const oceanPositions=[0,waterY,2],oceanNormals=[0,1,0],oceanIndices=[];
for(let r=1;r<=rings;r++)for(let i=0;i<segments;i++){
 const [x,z]=waterPerimeter[i],f=r/rings;
 oceanPositions.push(x*f,waterY,2+(z-2)*f);oceanNormals.push(0,1,0);
}
for(let i=0;i<segments;i++)oceanIndices.push(0,1+(i+1)%segments,1+i);
for(let r=1;r<rings;r++)for(let i=0;i<segments;i++){
 const a=1+(r-1)*segments+i,b=1+(r-1)*segments+(i+1)%segments,c=a+segments,d=b+segments;
 oceanIndices.push(a,b,c,b,d,c);
}
const oceanGeometry=new THREE.BufferGeometry();oceanGeometry.setAttribute('position',new THREE.Float32BufferAttribute(oceanPositions,3));oceanGeometry.setAttribute('normal',new THREE.Float32BufferAttribute(oceanNormals,3));oceanGeometry.setIndex(oceanIndices);oceanGeometry.computeBoundingSphere();
const ocean=new THREE.Mesh(oceanGeometry,oceanMaterial);ocean.name='Finite animated surrounding ocean';ocean.receiveShadow=true;ocean.renderOrder=2;
ocean.userData.bounds={shape:'rounded rectangle',centerXZ:[0,2],halfSizeXZ:[15.,17.],cornerRadius:.65,y:waterY};scene.add(ocean);

// A thin conforming swash strip rides over the sunny +Z beach. Its foam line
// advances up the sand and retreats toward the sea on an irregular rhythm.
const shoreWaveUniforms={uTime:{value:0},uMotion:{value:1}};
const shoreWaveVertices=[],shoreWaveIndices=[];
const shoreWaveAngles=220,shoreWaveRows=24,shoreRadius=12.65,shoreCenterZ=2,shoreHalfArc=70*Math.PI/180;
function swashGround(d){
 if(d<0)return -.443;
 if(d<.2)return -.455+d/.2*.255;
 if(d<.55)return -.20+(d-.2)/.35*.145;
 if(d<.95)return -.055+(d-.55)/.40*.059;
 return .004;
}
for(let i=0;i<=shoreWaveAngles;i++){
 const angle=-shoreHalfArc+2*shoreHalfArc*i/shoreWaveAngles;
 for(let j=0;j<=shoreWaveRows;j++){
  const d=-.23+1.42*j/shoreWaveRows,r=shoreRadius-d;
  shoreWaveVertices.push(r*Math.sin(angle),swashGround(d)+.012,shoreCenterZ+r*Math.cos(angle));
 }
}
for(let i=0;i<shoreWaveAngles;i++)for(let j=0;j<shoreWaveRows;j++){
 const a=i*(shoreWaveRows+1)+j,b=a+shoreWaveRows+1;
 shoreWaveIndices.push(a,a+1,b,b,a+1,b+1);
}
const shoreWaveGeometry=new THREE.BufferGeometry();
shoreWaveGeometry.setAttribute('position',new THREE.Float32BufferAttribute(shoreWaveVertices,3));
shoreWaveGeometry.setIndex(shoreWaveIndices);shoreWaveGeometry.computeVertexNormals();
const shoreWaveMaterial=new THREE.ShaderMaterial({transparent:true,depthWrite:false,depthTest:true,
 side:THREE.DoubleSide,uniforms:shoreWaveUniforms,
 vertexShader:`uniform float uTime;uniform float uMotion;varying float vDistance;varying float vAngle;varying vec2 vCoord;
 void main(){vec3 p=position;vDistance=12.65-length(vec2(p.x,p.z-2.));vAngle=atan(p.x,p.z-2.);vCoord=p.xz;
 gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}`,
 fragmentShader:`uniform float uTime;uniform float uMotion;varying float vDistance;varying float vAngle;varying vec2 vCoord;
 float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
 float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
 void main(){float phase=uTime*1.12+1.65*cos(vAngle)+.42*sin(vAngle*4.1);float front=.07+uMotion*(.54+.24*sin(phase));
 float breakup=smoothstep(.18,.78,noise(vec2(vAngle*18.0+uTime*.16,vDistance*8.0)));
 float crest=exp(-pow((vDistance-front)/.044,2.));float lace=exp(-pow((vDistance-front+.105)/.064,2.));
 float wet=(1.-smoothstep(front-.16,front+.02,vDistance))*smoothstep(front-.40,front-.16,vDistance);
 float alpha=clamp((crest*.78+lace*.22)*breakup+wet*.18,0.,.82);
 vec3 col=mix(vec3(.44,.73,.68),vec3(.91,.96,.87),smoothstep(.05,.72,crest)*breakup);
 gl_FragColor=vec4(col,alpha);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }`});
shoreWaveMaterial.name='Shore swash / wet sand and broken foam';
const shoreWave=new THREE.Mesh(shoreWaveGeometry,shoreWaveMaterial);shoreWave.name='Animated beach wash and retreating foam';
shoreWave.renderOrder=3;shoreWave.frustumCulled=false;scene.add(shoreWave);
const seaContact=new THREE.Mesh(new THREE.PlaneGeometry(140,140),new THREE.ShadowMaterial({opacity:.16}));seaContact.rotation.x=-Math.PI/2;seaContact.position.y=-2.16;seaContact.receiveShadow=true;scene.add(seaContact);
const hashFlags=new URLSearchParams(location.hash.replace(/^#/,''));
let rtOn=hashFlags.get('rt')!=='off';const rtForce=hashFlags.get('rt')==='force';
let composer=null,gtaoPass=null,bloomPass=null,gradePass=null,reflector=null;
function setRT(on,note){rtOn=on;renderer.shadowMap.enabled=on;renderer.shadowMap.needsUpdate=true;const b=$('rt');if(b){b.classList.toggle('active',on);b.setAttribute('aria-pressed',String(on));}if(note)$('status').textContent=note;}
function renderMain(dt){renderer.render(scene,camera);}
const rain={visible:false,material:{opacity:0}};

// The same embedded glTF clips play in the browser and remain editable in DCC apps.
let marineMixer=null,marineTime=0,marineMotion=true;
const marineFishNodes=[];
let marineClips=[];
function setupMarineLife(root,clips){
 marineFishNodes.length=0;
 root.traverse(node=>{
  if(node.userData.marineFish)marineFishNodes.push(node);
  if((node.userData.assetPath||'').startsWith('27_Marine_Life')){
   node.renderOrder=1;
   if(node.isMesh){node.castShadow=false;node.receiveShadow=false;}
  }
 });
 marineClips=clips.filter(clip=>clip.name.startsWith('Island reef fish'));
 marineMixer=new THREE.AnimationMixer(root);
 for(const clip of marineClips)marineMixer.clipAction(clip).play();
 marineMixer.update(0);
}
function updateMarineLife(dt){
 if(!marineMixer||!marineMotion||reducedMotion)return;
 const step=Math.max(0,Math.min(dt,.1));marineTime+=step;marineMixer.update(step);
}
function setMarineMotion(on){marineMotion=!!on;return marineMotion;}
function getMarineState(){
 const zones={};
 for(const node of marineFishNodes){const zone=node.userData.marineFish.zone||'Open bay';zones[zone]=(zones[zone]||0)+1;}
 return {fishCount:marineFishNodes.length,smallFishCount:marineFishNodes.filter(node=>node.userData.marineFish.small).length,
  distributionZones:zones,clipCount:marineClips.length,time:marineTime,
  enabled:marineMotion,playing:marineMotion&&!reducedMotion,duration:marineClips[0]?.duration||0,
  fish:marineFishNodes.map(node=>({name:node.name,species:node.userData.marineFish.species,
   school:node.userData.marineFish.school,small:!!node.userData.marineFish.small,
   zone:node.userData.marineFish.zone,length:node.userData.marineFish.length_m,
   position:node.position.toArray(),quaternion:node.quaternion.toArray()}))};
}

// Open lanai entry and the drink shop's native, editable product metadata.
function beverageTarget(object){
 for(let n=object;n&&n!==model;n=n.parent){
  const item=n.userData.beverageItem;if(!item)continue;
  return {object:n,type:'beverage',title:item.title||n.name,kicker:item.category||'海岛饮品',
   subtitle:item.label||item.subtitle||item.category||'',description:item.description||'拖动查看饮品造型、标签与陈列细节。'};
 }
 return null;
}
function buildBeverageCatalog(){
 objectCatalog=[];if(!model)return;
 model.traverse(n=>{const item=n.userData.beverageItem;if(!item)return;const target=beverageTarget(n);
  objectCatalog.push({node:n,target,group:item.category||'吧台设备',label:target.title,detail:target.subtitle,type:'beverage'});
 });
 const order=['清凉饮料','酒类','现调鸡尾酒','吧台设备'];
 objectCatalog.sort((a,b)=>{const ai=order.indexOf(a.group),bi=order.indexOf(b.group);return (ai<0?9:ai)-(bi<0?9:bi);});
 renderObjectCatalog();$('object-count').textContent=`${objectCatalog.length} 件饮品与吧台陈设`;
}
function onLanaiEntry(x,y){
 if(!model||mode!=='exterior'||transitioning||vendingFocused)return false;
 const rect=canvas.getBoundingClientRect();pointer.set((x-rect.left)/rect.width*2-1,-(y-rect.top)/rect.height*2+1);raycaster.setFromCamera(pointer,camera);
 // A mathematical plane keeps the open entry clickable without an invisible door mesh.
 const point=raycaster.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0,0,1),-.72),new THREE.Vector3());
 return !!point&&camera.position.z>.72&&point.x>-2.1&&point.x<.55&&point.y>.37&&point.y<2.92;
}
function setupHawaiianShop(root){
 const subtitle=canvasPlane(2.5,.10,1200,64,(g,w,h)=>{
  g.fillStyle='#684b35';g.fillRect(0,0,w,h);g.fillStyle='#f0dab1';g.textAlign='center';g.textBaseline='middle';
  g.font='500 40px Georgia';g.fillText('ISLAND DRINKS · COCKTAILS',w/2,h/2);
 },.78);subtitle.name='Aloha sign subtitle';subtitle.position.set(0,3.11,.924);root.add(subtitle);
}


// Seven individually articulated shore crabs. All movement stays on dry sand.
let beachLifeTime=0,beachMotion=true,beachBubbleRoot=null;
const beachCrabs=[],beachBubbles=[];
const beachNav={rx:11.44,rz:13.97,cz:2};
function crabCoast(x){return 13.8-10.3*Math.exp(-((x/7.7)**2))+.55*Math.sin(x*.65)*Math.exp(-((x/9)**2));}
function crabSlope(x){return 20.6*x/(7.7**2)*Math.exp(-((x/7.7)**2))+.55*Math.exp(-((x/9)**2))*(.65*Math.cos(x*.65)-2*x/81*Math.sin(x*.65));}
function crabShore(x,z){
 const a=Math.atan2((z-beachNav.cz)/beachNav.rz,x/beachNav.rx);
 const edge=1+.045*Math.sin(3*a+.35)+.025*Math.cos(5*a-.5)+.018*Math.sin(8*a+1.1);
 return [(1-Math.hypot(x/beachNav.rx,(z-beachNav.cz)/beachNav.rz)/edge)*beachNav.rx,(crabCoast(x)-z)/Math.sqrt(1+crabSlope(x)**2)];
}
function crabGround(x,z){
 const d=Math.min(...crabShore(x,z)),xs=[-1,-.4,0,.2,.55,.95],ys=[-1.05,-.75,-.455,-.20,-.055,.004];
 for(let i=1;i<xs.length;i++)if(d<xs[i])return THREE.MathUtils.lerp(ys[i-1],ys[i],THREE.MathUtils.clamp((d-xs[i-1])/(xs[i]-xs[i-1]),0,1));
 return .004;
}
function crabDryPoint(x,z,actor,others=true){
 const [outer,bay]=crabShore(x,z),margin=.25*actor.scale;
 if(Math.min(outer,bay)<.36+margin*.3||bay<.40+margin*.3||bay>3.72-margin||Math.abs(x)>10.55)return false;
 // Keep clear of the raised lanai, its exposed posts and both stair flights.
 const structures=[[-4.62,5.62,-.15,2.35],[-5.58,-4.51,.48,1.76],[5.51,6.58,.48,1.76]];
 if(structures.some(([x0,x1,z0,z1])=>x>x0-margin&&x<x1+margin&&z>z0-margin&&z<z1+margin))return false;
 for(const fx of [-6.2,6.2])if(Math.hypot(x-fx,z-(crabCoast(fx)-2.2))<2.4+margin)return false;
 if(Math.hypot(x+2.8,z-(crabCoast(-2.8)-1.5))<1.75+margin)return false;
 if(Math.hypot(x-actor.home.x,z-actor.home.z)>2.15)return false;
 if(others)for(const other of beachCrabs)if(other!==actor&&Math.hypot(x-other.node.position.x,z-other.node.position.z)<.30*(actor.scale+other.scale))return false;
 return true;
}
function crabSafeSegment(actor,from,to){
 const length=Math.hypot(to.x-from.x,to.z-from.z),steps=Math.max(1,Math.ceil(length/.065));
 for(let i=1;i<=steps;i++){const t=i/steps;if(!crabDryPoint(THREE.MathUtils.lerp(from.x,to.x,t),THREE.MathUtils.lerp(from.z,to.z,t),actor))return false;}
 return true;
}
function crabRandom(actor){actor.seed=(Math.imul(actor.seed,1664525)+1013904223)>>>0;return actor.seed/4294967296;}
function setupBeachLife(root){
 beachCrabs.length=0;beachBubbles.length=0;beachLifeTime=0;
 root.traverse(node=>{
  const info=node.userData.beachCrab;if(!info)return;
  const parts=[];node.traverse(child=>{if(child.userData.crabPart)parts.push({node:child,info:child.userData.crabPart});});
  const actor={node,id:info.id,scale:info.scale||1,home:new THREE.Vector3(...info.home),homeYaw:info.homeYaw||0,
   yaw:info.homeYaw||0,parts,state:'idle',seed:(info.id*19777+431)>>>0,phase:info.id*1.79,age:0,
   from:node.position.clone(),to:node.position.clone(),elapsed:0,duration:1,stepPhase:0,clicks:0,
   bubblesEmitted:0,maxTravel:0,totalDistance:0,nextBubble:1.0+info.id*.77,burstLeft:0,nextPuff:0,
   nextWave:2+info.id*.61,waveEnd:0,recoverAt:0};
  beachCrabs.push(actor);
 });
 beachCrabs.sort((a,b)=>a.id-b.id);
 beachBubbleRoot=new THREE.Group();beachBubbleRoot.name='Crab_bubbles';
 (root.getObjectByName('28_Beach_Fauna')||root).add(beachBubbleRoot);
 const geometry=new THREE.SphereGeometry(1,12,8);
 // A thin translucent shell and a tiny bright reflection read as soap bubbles.
 for(let i=0;i<35;i++){
  const material=new THREE.MeshPhysicalMaterial({color:0xb8e4dc,roughness:.12,metalness:0,transparent:true,opacity:.26,
   clearcoat:1,clearcoatRoughness:.05,side:THREE.FrontSide,depthWrite:false});
  const mesh=new THREE.Mesh(geometry,material);mesh.visible=false;mesh.castShadow=false;mesh.renderOrder=3;
  const glint=new THREE.Mesh(geometry,new THREE.MeshBasicMaterial({color:0xf5ffef,transparent:true,opacity:.72,depthWrite:false}));
  glint.position.set(-.30,.39,.62);glint.scale.set(.18,.24,.12);mesh.add(glint);beachBubbleRoot.add(mesh);
  beachBubbles.push({mesh,life:0,duration:1,owner:0,radius:.02,origin:new THREE.Vector3(),driftX:0,driftZ:0});
 }
 const focus=[...beachCrabs].sort((a,b)=>Math.abs(a.home.x)-Math.abs(b.home.x))[0];
 if(focus&&typeof views!=='undefined')views.crabs=[[focus.home.x+1.0,2.05,focus.home.z+2.35],[focus.home.x,.10,focus.home.z]];
}
function crabAt(x,y){
 if(!model||mode!=='exterior'||transitioning||vendingFocused||!beachCrabs.length)return null;
 const rect=canvas.getBoundingClientRect();pointer.set((x-rect.left)/rect.width*2-1,-(y-rect.top)/rect.height*2+1);raycaster.setFromCamera(pointer,camera);
 let selected=null,best=Infinity;
 for(const actor of beachCrabs){
  if(!isVisible(actor.node))continue;
  const point=actor.node.getWorldPosition(new THREE.Vector3());point.y+=.07*actor.scale;
  const projected=point.clone().project(camera);if(projected.z<0||projected.z>1)continue;
  const edge=point.clone().addScaledVector(new THREE.Vector3(1,0,0),.25*actor.scale).project(camera);
  const radius=THREE.MathUtils.clamp(Math.abs(edge.x-projected.x)*rect.width/2,11,34);
  const px=rect.left+(projected.x+1)*rect.width/2,py=rect.top+(1-projected.y)*rect.height/2;
  const dist=Math.hypot(x-px,y-py);if(dist>radius||dist>=best)continue;
  const hits=raycaster.intersectObjects(model.children,true);
  const hit=hits.find(h=>!h.object.parent?.name?.includes('bubbles')&&isVisible(h.object)&&!isTransparent(h.object));
  // A nearby patch of sand may be hit by the comfortable touch target. Solid
  // buildings, furniture and palms still occlude animals behind them.
  if(hit&&hit.distance<raycaster.ray.origin.distanceTo(point)-.50)continue;
  selected=actor;best=dist;
 }
 return selected;
}
function crabDestination(actor,away){
 const start=actor.node.position,best=[];
 for(let i=0;i<28;i++){
  const angle=Math.atan2(away.x,away.z)+(i===0?0:(i%2?1:-1)*Math.ceil(i/2)*.245);
  const length=.55+crabRandom(actor)*.86;
  const to=new THREE.Vector3(start.x+Math.sin(angle)*length,start.y,start.z+Math.cos(angle)*length);
  if(!crabSafeSegment(actor,start,to))continue;
  const distance=start.distanceTo(to),direction=new THREE.Vector3().subVectors(to,start).normalize();
  best.push({to,score:distance+.65*direction.dot(away)});
 }
 best.sort((a,b)=>b.score-a.score);
 if(best.length)return best[0].to;
 // A shorter escape is still possible near the narrow end of a sand strip.
 for(let i=0;i<48;i++){
  const angle=i*Math.PI/24,length=.20+Math.floor(i/24)*.10;
  const to=new THREE.Vector3(start.x+Math.sin(angle)*length,start.y,start.z+Math.cos(angle)*length);
  if(crabSafeSegment(actor,start,to))return to;
 }
 return null;
}
function startCrabMove(actor,to,state){
 actor.from.copy(actor.node.position);actor.to.copy(to);actor.elapsed=0;
 actor.duration=actor.from.distanceTo(to)/(state==='escaping'?.77:.15);actor.state=state;
 // Forward points perpendicular to travel, producing a crab's sideways run.
 actor.yaw=Math.atan2(to.x-actor.from.x,to.z-actor.from.z)+Math.PI/2;
 actor.node.rotation.set(0,actor.yaw,0);actor.burstLeft=0;
 for(const bubble of beachBubbles)if(bubble.owner===actor.id){bubble.life=0;bubble.mesh.visible=false;}
}
function onCrabClick(x,y){
 const actor=crabAt(x,y);if(!actor)return false;
 const pos=actor.node.position,click=new THREE.Vector3();
 raycaster.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0,1,0),-pos.y),click);
 const away=new THREE.Vector3(pos.x-click.x,0,pos.z-click.z);
 if(away.length()<.12)away.set(pos.x-camera.position.x,0,pos.z-camera.position.z);
 if(away.lengthSq()<1e-5)away.set(1,0,0);away.normalize();
 const to=crabDestination(actor,away);actor.clicks++;
 actor.waveEnd=beachLifeTime+.65;actor.nextBubble=beachLifeTime+5+crabRandom(actor)*4;
 if(to){
  startCrabMove(actor,to,'escaping');
  if(reducedMotion||!beachMotion){
   actor.totalDistance+=actor.from.distanceTo(to);actor.node.position.copy(to);actor.node.position.y=crabGround(to.x,to.z)+.012;
   actor.maxTravel=Math.max(actor.maxTravel,Math.hypot(actor.node.position.x-actor.home.x,actor.node.position.z-actor.home.z));actor.state='idle';
  }
 }
 return true;
}
function emitCrabBubble(actor){
 const bubble=beachBubbles.find(b=>b.life<=0);if(!bubble)return;
 const mouth=new THREE.Vector3(0,.055*actor.scale,.11*actor.scale);actor.node.localToWorld(mouth);beachBubbleRoot.worldToLocal(mouth);
 bubble.origin.copy(mouth);bubble.life=.001;bubble.duration=1.4+crabRandom(actor)*1.5;bubble.owner=actor.id;
 bubble.radius=(.013+crabRandom(actor)*.013)*actor.scale;bubble.driftX=(crabRandom(actor)-.5)*.05;bubble.driftZ=(crabRandom(actor)-.5)*.05;
 bubble.mesh.position.copy(mouth);bubble.mesh.visible=true;actor.bubblesEmitted++;
}
function updateBeachLife(dt){
 if(!beachCrabs.length||!beachMotion||reducedMotion)return;
 dt=Math.min(.05,Math.max(0,dt));beachLifeTime+=dt;
 for(const actor of beachCrabs){
  actor.age+=dt;const moving=actor.state==='escaping'||actor.state==='returning';
  if(moving){
   actor.elapsed+=dt;const t=Math.min(1,actor.elapsed/Math.max(.15,actor.duration));
   const next=actor.from.clone().lerp(actor.to,t);
   if(crabDryPoint(next.x,next.z,actor)){
    const previous=actor.node.position.clone();actor.node.position.copy(next);actor.node.position.y=crabGround(next.x,next.z)+.012;
    actor.totalDistance+=Math.hypot(next.x-previous.x,next.z-previous.z);
    actor.maxTravel=Math.max(actor.maxTravel,Math.hypot(next.x-actor.home.x,next.z-actor.home.z));
   }else{actor.elapsed=actor.duration;}
   actor.stepPhase+=dt*(actor.state==='escaping'?29:10);
   actor.node.position.y+=Math.abs(Math.sin(actor.stepPhase))*(actor.state==='escaping'?.007:.003);
   if(t>=1||actor.elapsed>=actor.duration){
    actor.node.position.y=crabGround(actor.node.position.x,actor.node.position.z)+.012;
    actor.state='idle';actor.recoverAt=beachLifeTime+12+crabRandom(actor)*15;
    actor.nextBubble=beachLifeTime+2.7+crabRandom(actor)*3.5;
   }
  }else{
   if(actor.recoverAt>0&&beachLifeTime>actor.recoverAt){
    actor.recoverAt=0;
    if(actor.node.position.distanceTo(actor.home)>.35&&crabSafeSegment(actor,actor.node.position,actor.home))startCrabMove(actor,actor.home.clone(),'returning');
   }
   if(beachLifeTime>actor.nextWave){actor.waveEnd=beachLifeTime+1.35;actor.nextWave=beachLifeTime+7+crabRandom(actor)*12;}
   if(beachLifeTime>actor.nextBubble&&actor.burstLeft===0){actor.burstLeft=2+Math.floor(crabRandom(actor)*3);actor.nextPuff=beachLifeTime;actor.nextBubble=beachLifeTime+7+crabRandom(actor)*10;}
   if(actor.burstLeft>0&&beachLifeTime>=actor.nextPuff){emitCrabBubble(actor);actor.burstLeft--;actor.nextPuff=beachLifeTime+.23+crabRandom(actor)*.21;}
  }
  const wave=actor.waveEnd>beachLifeTime?Math.sin(Math.PI*Math.min(1,(actor.waveEnd-beachLifeTime)/1.35)):0;
  for(const part of actor.parts){
   const {role,side,index=0}=part.info,phase=actor.stepPhase+index*2.05+(side>0?Math.PI:0);
   if(role==='leg'){part.node.rotation.y=moving?Math.sin(phase)*.23:Math.sin(actor.age*.8+index+actor.phase)*.018;
    part.node.rotation.z=moving?side*Math.max(0,Math.cos(phase))*.24:0;}
   else if(role==='claw'){part.node.rotation.x=moving?-.24+Math.sin(actor.stepPhase+side)*.10:-wave*(side>0?.58:.25);
    part.node.rotation.z=side*(moving?.14:wave*.18);}
   else if(role==='eye'){part.node.rotation.y=Math.sin(actor.age*.51+actor.phase+side*.24)*.22;
    part.node.rotation.x=Math.sin(actor.age*.79+actor.phase)*.10;}
  }
 }
 for(const bubble of beachBubbles){
  if(bubble.life<=0)continue;bubble.life+=dt;const t=bubble.life/bubble.duration;
  if(t>=1){bubble.life=0;bubble.mesh.visible=false;continue;}
  bubble.mesh.position.copy(bubble.origin).add(new THREE.Vector3(bubble.driftX*t+Math.sin(t*7+bubble.owner)*.012,t*.26,bubble.driftZ*t));
  bubble.mesh.scale.setScalar(bubble.radius*(.45+Math.sin(Math.min(1,t*2)*Math.PI/2)*.80));
  bubble.mesh.material.opacity=.32*Math.min(1,t*6)*Math.min(1,(1-t)*5);
 }
}
function setBeachMotion(on){beachMotion=!!on;return beachMotion;}
function getBeachLifeState(){
 return {time:beachLifeTime,enabled:beachMotion,playing:beachMotion&&!reducedMotion,reducedMotion,
  crabCount:beachCrabs.length,bubblePoolSize:beachBubbles.length,activeBubbles:beachBubbles.filter(b=>b.life>0).length,
  crabs:beachCrabs.map(a=>({id:a.id,state:a.state,position:a.node.position.toArray(),home:a.home.toArray(),
   distance:Math.hypot(a.node.position.x-a.home.x,a.node.position.z-a.home.z),maxTravel:a.maxTravel,
   totalDistance:a.totalDistance,clicks:a.clicks,bubblesEmitted:a.bubblesEmitted,
   onDrySand:crabDryPoint(a.node.position.x,a.node.position.z,a,false),parts:a.parts.length}))};
}

let model,doorGroup,doorLeft,doorRight,doorLeftX=0,doorRightX=0;
let night=true,weather=true,roofVisible=true,mode='exterior',transitioning=false,vendingFocused=false,doorAmount=0,doorGoal=0,transition=null,fovGoal=43;
const materials=[],assetInputs=new Map(),doorWorld=new THREE.Vector3(-.75,1.60,.025),raycaster=new THREE.Raycaster(),pointer=new THREE.Vector2();
let lookYaw=0,lookPitch=0;
let inspectorRenderer=null,inspectorScene=null,inspectorCamera=null,inspectorControls=null,inspectorRoot=null,inspectorClone=null,inspectorSource=null,inspectorCenter=new THREE.Vector3(),inspectorRadius=.5,inspectorActionType=null,inspectorActionOpen=false;
const inspectorDialog=$('inspect-dialog'),inspectCanvas=$('inspect-view');const objectDialog=$('object-dialog');let objectCatalog=[];
// GLTFLoader 会把节点名中的空格替换为下划线，并给重名节点追加 _1、_2 后缀：查找时转成下划线，正则匹配时还原成空格
function byName(root,name){if(!root)return null;const key=name.replace(/ /g,'_'),exact=root.getObjectByName(key);if(exact)return exact;let found=null;root.traverse(o=>{if(!found&&o.name.startsWith(key+'_')&&/^\d+$/.test(o.name.slice(key.length+1)))found=o;});return found;}const nmOf=o=>(o?.name||'').replace(/_/g,' ');
const assetLabels={
 '01':['店面建筑','Convenience store'],'02':['自动滑门','Sliding doors'],'03':['玻璃橱窗','Glazing'],'04':['店铺招牌','Store sign'],
 '05':['门口台阶','Entry threshold'],'07':['室内灯具','Ceiling lights'],'08':['陈列货架','Shelves'],'09':['包装货品','Groceries'],
 '10':['卧式冰柜','Chest freezer'],'11':['收银台','Checkout'],'12':['关东煮机','Oden warmer'],'13':['温馨陈设','Cozy details'],'14':['零食售货机','Snack vending'],
 '15':['海湾与弧形沙滩','Bay coastline'],'16':['棕榈树林','Palm trees'],'18':['店前木平台','Store terrace'],'19':['海岸绿植与礁石','Coastal details'],'21':['夏威夷半开放木亭','Hawaiian lanai'],'22':['柔光室内灯具','Diffuse lighting'],'23':['遮阳伞与沙滩休憩','Beach lounge'],'24':['冲浪装备','Surf equipment'],'25':['微缩场景底座','Diorama base'],'26':['饮品、酒与鸡尾酒吧台','Island drinks and cocktails'],'27':['热带海鱼与沙滩','Reef fish and beach'],'28':['沙滩贝壳与螃蟹','Shells and crabs'],'29':['悬挂营业牌','Hanging OPEN sign'],'30':['低矮立体草丛','Low meadow grass'],'31':['架空店体木基础','Timber substructure']};
const views={hero:[heroPosition.toArray(),heroTarget.toArray()],front:[[8,5.8,12],[0,1.7,-1.5]],park:[[17,11,19],[6.2,.4,6]],beach:[[25,18,19],[0,.3,5.2]],surf:[[17,13,30],[0,.25,9.5]],fish:[[-2,6.5,17],[-2,-.7,10]],crabs:[[3,2,6],[0,.08,3]],cutaway:[[8.4,10.8,9],[0,.65,-2.75]],vending:[[4.85,1.05,2.85],[4.85,.98,.90]]};
const insideViews={welcome:[[-.75,1.62,-1.70],[1.3,1.4,-3.3]],shelves:[[-.4,1.65,-2.55],[.7,1.65,-5.55]],bar:[[.2,1.6,-.30],[2.55,1.18,-1.4]],seating:[[-2.0,1.62,-2.0],[-3.35,1.15,-3.0]]};
for(const v of Object.values(insideViews)){v[0][1]+=.32;v[1][1]+=.32;}
for(const name of ['front','vending','cutaway']){views[name][0][1]+=.32;views[name][1][1]+=.32;}
const lastSafeCamera=new THREE.Vector3();
const obstacles=[[-3.47,-1.93,-1.45,-.65,1.05],[.37,2.11,-1.53,-.79,1.45],[-2.70,-1.04,-4.6,-4.0,2.35],[-.73,.93,-4.6,-4.0,2.35],[1.24,2.9,-4.6,-4.0,2.35],[-3.83,-3.18,-3.91,-1.99,1.1],[-3.12,-2.62,-2.63,-2.13,.9],[-3.12,-2.62,-3.59,-3.09,.9]];
function collides(position){return obstacles.some(([x0,x1,z0,z1,h])=>position.x>x0-.10&&position.x<x1+.10&&position.z>z0-.10&&position.z<z1+.10&&position.y<h+.42);}
function setVisibleGroup(prefix,visible){if(!model)return;for(const g of model.children)if(g.name.startsWith(prefix)){g.visible=visible;const input=assetInputs.get(g);if(input){input.checked=visible;input.closest('label').classList.toggle('off',!visible);}}}
function applyMode(){
 document.body.dataset.light=night?'sunny':'soft';document.body.dataset.mode=mode;document.body.dataset.vending=String(vendingFocused);
 scene.background=new THREE.Color(0xe9f1ee);scene.fog=null;scene.environmentIntensity=.46;
 hemi.color.set(0xe6eff2);hemi.groundColor.set(0xc3baa6);hemi.intensity=night?.32:.48;
 key.intensity=night?2.5:1.95;key.color.set(0xfff4e5);fill.intensity=.10;fill.color.set(0xd9e8ed);street.intensity=0;
 for(const l of practicals)l.intensity=l.userData.designIntensity;
 renderer.toneMappingExposure=.85;rain.visible=false;oceanUniforms.uMotion.value=weather&&!reducedMotion?1:0;
 for(const m of materials)if(m.emissive&&m.userData.emits)m.emissiveIntensity=(m.name.startsWith('Light /')||m.name==='Island pendant soft diffuser')?1:m.name==='warm'?.65:.24;
 $('night').classList.toggle('active',night);$('studio').classList.toggle('active',!night);$('weather').classList.toggle('active',weather);
 $('night').setAttribute('aria-pressed',String(night));$('studio').setAttribute('aria-pressed',String(!night));$('weather').setAttribute('aria-pressed',String(weather));
 $('scene-mode').textContent=mode==='interior'?'店内 · 慢慢挑选':vendingFocused?'海岛 · 售货机':'晴天 · 夏威夷饮品店';
 $('intro-title').textContent=mode==='interior'?'Aloha，来喝一杯':'晴天，来海岛歇一会儿';$('intro-copy').textContent=mode==='interior'?'冷饮、瓶装酒与热带鸡尾酒。':'半开放夏威夷饮品店 · 浅海鱼群';
 $('interaction-hint').textContent=mode==='interior'?'拖动环视 · 点击货品查看 · Esc 返回':vendingFocused?'点投币口投入 ¥5 · 点货道购买 · 点取货口取走 · Esc 返回':'拖动环绕 · 点击螃蟹看它逃跑 · 点击门廊进店';
 canvas.setAttribute('aria-label',mode==='interior'?'夏威夷半开放饮品店，可点击饮料、酒类和鸡尾酒查看。':'晴天海岛三维场景。开放冲浪海湾、弧形沙滩和夏威夷半开放饮品店，浅海中有游动鱼群。拖动旋转或点击开放门廊进入。');
 $('enter').hidden=mode==='interior';$('exit').hidden=mode!=='interior';$('outside-views').hidden=mode==='interior';$('inside-views').hidden=mode!=='interior';$('objects').hidden=mode!=='interior';
 $('rotate').disabled=mode==='interior'||transitioning;$('roof').disabled=mode==='interior'||transitioning;
}
function setRoof(visible){roofVisible=visible;if(model)model.traverse(o=>{if(o.name==='Roof'||o.name==='Island_Roof')o.visible=visible;});$('roof').classList.toggle('active',!visible);$('roof').setAttribute('aria-pressed',String(!visible));}
function setInteriorLook(){camera.rotation.order='YXZ';camera.rotation.set(lookPitch,lookYaw,0,'YXZ');}
function syncInteriorLookFromCamera(){const d=camera.getWorldDirection(new THREE.Vector3());lookYaw=Math.atan2(-d.x,-d.z);lookPitch=Math.asin(THREE.MathUtils.clamp(d.y,-1,1));setInteriorLook();}
function currentInteriorAim(distance=2){return camera.position.clone().addScaledVector(camera.getWorldDirection(new THREE.Vector3()),distance);}
function configControls(interior){controls.enabled=!interior;controls.enablePan=!interior;controls.enableZoom=!interior;controls.minDistance=interior ? .8 : vendingFocused ? 1.4 : 3;controls.maxDistance=interior ? 5 : (innerWidth<720?200:82);controls.minPolarAngle=interior ? .1 : 0;controls.maxPolarAngle=interior ? Math.PI-.1 : Math.PI*.49;controls.minAzimuthAngle=-Infinity;controls.maxAzimuthAngle=Infinity;if(interior)syncInteriorLookFromCamera();controls.autoRotate=false;$('rotate').classList.remove('active');$('rotate').disabled=interior||transitioning;$('roof').disabled=interior||transitioning;}
function activateView(name,interior=false){document.querySelectorAll(interior?'[data-inside]':'[data-view]').forEach(el=>el.classList.toggle('chosen',(interior?el.dataset.inside:el.dataset.view)===name));if(!interior){vendingFocused=name==='vending';}}
function startPath(points,targets,durations,onEnd){transitioning=true;controls.enabled=false;controls.autoRotate=false;$('rotate').classList.remove('active');canvas.style.cursor='';transition={points:[camera.position.clone(),...points.map(p=>new THREE.Vector3(...p))],targets:[controls.target.clone(),...targets.map(p=>new THREE.Vector3(...p))],durations:durations.map(t=>reducedMotion?100:t),step:0,elapsed:0,onEnd};$('door-hotspot').hidden=true;$('enter').disabled=true;$('exit').disabled=true;applyMode();}
function finishPath(){const end=transition.onEnd;transition=null;transitioning=false;$('enter').disabled=false;$('exit').disabled=false;end();if(controls.enabled)controls.update();applyMode();}
function ensureStore(){for(const prefix of ['01','02','03','07','08','09','10','11','12','13','14','21','22','26'])setVisibleGroup(prefix,true);setRoof(true);}
function enterStore(){
 if(!model||transitioning||mode==='interior')return false;
 vendingFocused=false;ensureStore();doorGoal=1;fovGoal=64;configControls(false);controls.update();$('status').textContent='Aloha，欢迎进来';
 startPath([[-.75,1.92,2.4],[-.75,1.94,.48],insideViews.welcome[0]],[[-.75,1.67,-.12],[-.75,1.68,-2.4],insideViews.welcome[1]],[1450,650,850],()=>{mode='interior';configControls(true);activateView('welcome',true);$('status').textContent='欢迎光临 · 请慢慢看';});return true;
}
function exitStore(nextView='hero'){
 if(!model||transitioning||mode!=='interior')return false;
 controls.target.copy(currentInteriorAim());ensureStore();doorGoal=1;fovGoal=nextView==='vending'?63:43;scene.fog=null;$('status').textContent='回到晴天海岛';const v=views[nextView]||views.hero;
 startPath([[-.75,1.94,.48],[-.75,1.92,2.4],v[0]],[[-.75,1.67,3],[-.75,1.72,-.1],v[1]],[800,650,1350],()=>{mode='exterior';activateView(nextView);configControls(false);doorGoal=0;setRoof(nextView!=='cutaway');$('status').textContent='晴空与海风 · 欢迎光临';});return true;
}
function jump(view){if(transitioning||vend?.busy)return;if(view==='interior'){enterStore();return;}if(mode==='interior'){exitStore(view);return;}const v=views[view];if(!v)return;fovGoal=view==='vending'?63:43;activateView(view);configControls(false);setRoof(view!=='cutaway');startPath([v[0]],[v[1]],[700],()=>{configControls(false);if(vendingFocused){if(vend.tray)setLed('请取货','▼ 取货口','#9fe0b0');else if(vend.balance>0)setLed('请选择商品',fmt(vend.balance),'#ffd28a');else setLed('请投币','INSERT COIN','#ffd28a');}applyMode();});}
function insideJump(view){if(mode!=='interior'||transitioning)return;const v=insideViews[view];if(!v)return;controls.target.copy(currentInteriorAim());fovGoal=view==='welcome'?64:view==='shelves'?52:56;activateView(view,true);startPath([v[0]],[v[1]],[650],()=>configControls(true));}
$('marine').onclick=()=>{const on=!getMarineState().enabled;setMarineMotion(on);$('marine').classList.toggle('active',on);$('marine').setAttribute('aria-pressed',String(on));};$('night').onclick=()=>{night=true;applyMode();};$('studio').onclick=()=>{night=false;applyMode();};$('weather').onclick=()=>{weather=!weather;applyMode();};$('roof').onclick=()=>{if(!transitioning&&mode==='exterior')setRoof(!roofVisible);};
$('rt').onclick=()=>setRT(!rtOn);$('enter').onclick=enterStore;$('exit').onclick=()=>exitStore();$('door-hotspot').onclick=enterStore;$('reset').onclick=()=>{if(mode==='interior')exitStore();else jump('hero');};$('objects').onclick=openObjectCatalog;$('object-close').onclick=()=>objectDialog.close();$('object-search').addEventListener('input',renderObjectCatalog);objectDialog.addEventListener('cancel',e=>{e.preventDefault();objectDialog.close();});objectDialog.addEventListener('click',e=>{if(e.target===objectDialog)objectDialog.close();});
$('rotate').onclick=()=>{if(transitioning||mode==='interior')return;controls.autoRotate=!controls.autoRotate;controls.autoRotateSpeed=.35;$('rotate').classList.toggle('active',controls.autoRotate);};
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>jump(b.dataset.view));document.querySelectorAll('[data-inside]').forEach(b=>b.onclick=()=>insideJump(b.dataset.inside));
function ensureInspector(){
 if(inspectorRenderer)return;
 inspectorScene=new THREE.Scene();inspectorScene.background=new THREE.Color(0xe7eee4);inspectorScene.environment=scene.environment;inspectorScene.environmentIntensity=.6;
 inspectorCamera=new THREE.PerspectiveCamera(34,1,.002,80);
 inspectorRenderer=new THREE.WebGLRenderer({canvas:inspectCanvas,antialias:true,alpha:false,powerPreference:'high-performance'});
 inspectorRenderer.setPixelRatio(Math.min(devicePixelRatio||1,1.5));inspectorRenderer.shadowMap.enabled=true;inspectorRenderer.shadowMap.type=THREE.PCFSoftShadowMap;inspectorRenderer.toneMapping=THREE.ACESFilmicToneMapping;inspectorRenderer.outputColorSpace=THREE.SRGBColorSpace;inspectorRenderer.toneMappingExposure=.85;
 inspectorScene.add(new THREE.HemisphereLight(0xe6eff2,0xc3baa6,.5));
 const key=new THREE.DirectionalLight(0xffdfb4,2.25);key.position.set(-3,5,6);key.castShadow=true;inspectorScene.add(key);
 const fill=new THREE.DirectionalLight(0xd9e8ed,.15);fill.position.set(4,2,-3);inspectorScene.add(fill);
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
function inspectorTargetFor(object){const drink=beverageTarget(object);if(drink)return drink;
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
function buildObjectCatalog(){buildBeverageCatalog();}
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
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&inspectorDialog.open){e.preventDefault();e.stopPropagation();closeInspector();return;}if(e.key==='Escape'&&objectDialog.open){e.preventDefault();e.stopPropagation();objectDialog.close();$('objects').focus({preventScroll:true});return;}if(e.key==='Escape'&&mode==='interior'&&!transitioning)exitStore();else if(e.key==='Escape'&&mode==='exterior'&&(vendingFocused)&&!transitioning)jump('hero');});
function isVisible(object){for(let n=object;n;n=n.parent)if(!n.visible)return false;return true;}
function isTransparent(object){const materials=Array.isArray(object.material)?object.material:[object.material];return materials.length>0&&materials.every(m=>m?.transparent&&m.opacity<.85);}
function hitAt(x,y){if(!model||transitioning)return null;const rect=canvas.getBoundingClientRect();pointer.set((x-rect.left)/rect.width*2-1,-(y-rect.top)/rect.height*2+1);raycaster.setFromCamera(pointer,camera);const hits=raycaster.intersectObjects(model.children,true);for(const hit of hits){if(!isVisible(hit.object)||isTransparent(hit.object))continue;return hit.object;}return null;}
function onDoor(x,y){return onLanaiEntry(x,y);}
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
 else{const target=mode==='exterior'?(vendingFocused?!!vendingActionAt(e.clientX,e.clientY):!!crabAt(e.clientX,e.clientY)||onDoor(e.clientX,e.clientY)||onVending(e.clientX,e.clientY)):mode==='interior'&&!!pickInterior(e.clientX,e.clientY);canvas.style.cursor=target?'pointer':'';}
});
canvas.addEventListener('pointerup',e=>{const p=pointerDown;pointerDown=null;try{if(canvas.hasPointerCapture(e.pointerId))canvas.releasePointerCapture(e.pointerId);}catch{}if(!p||p.id!==e.pointerId||p.max>=6||Math.hypot(e.clientX-p.x,e.clientY-p.y)>=6||transitioning)return;if(p.mode==='exterior'){if(vendingFocused){const action=vendingActionAt(e.clientX,e.clientY);if(action)action();}else if(onCrabClick(e.clientX,e.clientY)){}else if(onDoor(e.clientX,e.clientY))enterStore();else if(onVending(e.clientX,e.clientY))jump('vending');}else if(p.mode==='interior'){const target=pickInterior(e.clientX,e.clientY);if(target)openInspector(target);}});canvas.addEventListener('pointercancel',()=>{pointerDown=null;});
canvas.addEventListener('wheel',e=>{if(mode!=='interior'||transitioning)return;e.preventDefault();fovGoal=THREE.MathUtils.clamp(fovGoal+e.deltaY*.025,38,78);},{passive:false});
const raw=atob($('model-data').textContent.trim()),data=new Uint8Array(raw.length);for(let i=0;i<raw.length;i++)data[i]=raw.charCodeAt(i);
new GLTFLoader().parse(data.buffer,'',gltf=>{
 model=gltf.scene;for(const g of [...model.children])if(g.name.startsWith('20_'))model.remove(g);scene.add(model);const found=new Set();let tris=0,meshCount=0;
 model.traverse(o=>{if(o.name==='02_Sliding_Doors')doorGroup=o;if(o.name==='Leaf_L')doorLeft=o;if(o.name==='Leaf_R')doorRight=o;if(!o.isMesh)return;meshCount++;tris+=(o.geometry.index?o.geometry.index.count:o.geometry.attributes.position.count)/3;o.castShadow=true;o.receiveShadow=true;for(const m of Array.isArray(o.material)?o.material:[o.material]){if(!found.has(m.uuid)){found.add(m.uuid);materials.push(m);for(const t of [m.map,m.normalMap,m.roughnessMap])if(t)t.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());m.userData.emits=!!m.emissive&&!m.emissive.equals(new THREE.Color(0));}if(m.transparent){o.castShadow=false;m.depthWrite=false;}if(m.name==='glass'){m.opacity=.17;m.roughness=.13;}}});
 collectStoreLights(model);setupBeachLife(model);setupMarineLife(model,gltf.animations);setupHawaiianShop(model);if(doorLeft)doorLeftX=doorLeft.position.x;if(doorRight)doorRightX=doorRight.position.x;
 $('triangles').textContent=tris.toLocaleString('en-US');$('materials').textContent=materials.length;$('asset-count').textContent=`${model.children.length} 组可编辑资产`;
 model.children.forEach((group,i)=>{const label=assetLabels[group.name.slice(0,2)]||[group.name.replace(/^\d+[_ ]*/,''),'Detail'];let n=0;group.traverse(o=>{if(o.isMesh)n+=(o.geometry.index?o.geometry.index.count:o.geometry.attributes.position.count)/3;});if(n===0)return;const row=document.createElement('label');row.className='asset';const input=document.createElement('input');input.type='checkbox';input.checked=true;input.setAttribute('aria-label',label[0]);input.onchange=()=>{if(transitioning||(mode==='interior'&&group===doorGroup)){input.checked=group.visible;return;}group.visible=input.checked;row.classList.toggle('off',!input.checked);};assetInputs.set(group,input);const text=document.createElement('span');text.className='asset-text';const b=document.createElement('b');b.textContent=label[0];const small=document.createElement('small');small.textContent=label[1];text.append(b,small);const num=document.createElement('span');num.className='asset-number';num.textContent=n.toLocaleString('en-US');row.append(input,text,num);$('asset-list').append(row);});
 setupVending();if(rtOn)setRT(true);
 buildObjectCatalog();
 $('loading').classList.add('loaded');$('status').textContent='晴空与海风 · 欢迎光临';applyMode();
  window.__rain24={ready:true,inspectProject(name){if(!inspectorClone)return null;const n=byName(inspectorClone,name);if(!n)return null;const c=new THREE.Box3().setFromObject(n).getCenter(new THREE.Vector3()).project(inspectorCamera),r=inspectCanvas.getBoundingClientRect();return {x:r.left+(c.x+1)/2*r.width,y:r.top+(1-c.y)/2*r.height};},
 vendScreen(){if(!vendRoot)return null;const c=new THREE.Box3().setFromObject(vendRoot).getCenter(new THREE.Vector3()).project(camera);return {x:(c.x+1)*innerWidth/2,y:(1-c.y)*innerHeight/2};},
  vend:{state:vend,slots:VEND_SLOTS,open:()=>jump('vending'),insertCoin:vendInsertCoin,select:vendSelect,take:vendTake,refund:vendRefund,restock:vendRestock,screen:()=>vendScreen()},setRT,get rtOn(){return rtOn;},get vendingFocused(){return vendingFocused;},get composer(){return composer;},get reflector(){return reflector;},triangles:tris,meshes:meshCount,materials:materials.length,model,scene,renderer,camera,controls,getBeachLifeState,setBeachMotion,onCrabClick,crabAt,getMarineState,setMarineMotion,key,hemi,fill,daylightDirection,ocean,oceanUniforms,shoreWave,shoreWaveUniforms,practicals,jump,enterStore,exitStore,insideJump,doorLeft,doorRight,get mode(){return mode;},get transitioning(){return transitioning;},get doorAmount(){return doorAmount;},get roofVisible(){return roofVisible;},projectDoor(){const p=doorWorld.clone().project(camera);return {x:(p.x+1)*innerWidth/2,y:(1-p.y)*innerHeight/2,z:p.z};},onDoor};
},error=>{$('loading-title').textContent='暂时无法打开场景';$('loading-detail').textContent='请用支持 WebGL 2 的现代浏览器打开。';console.error(error);window.__rain24={error:String(error)};});
// ================= 零食售货机：投币 → 选货道 → 弹簧转动 → 商品落入取货口 → 开翻板取货 =================
const VEND_KINDS=[['bottle','bottle','bottle'],['can','can','can'],['pouch','pouch','pouch'],['box','box','box'],['pouch','box','pouch']];
const VEND_PRODUCT={bottle:{name:'椰子水',price:5},can:{name:'菠萝苏打',price:6},pouch:{name:'番石榴果汁',price:4},box:{name:'热带果汁盒',price:8}};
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
function watchFrameCost(){const now=performance.now(),cost=now-lastFrameAt;lastFrameAt=now;if(!rtOn||rtForce||document.hidden){slowFrames=0;return;}slowFrames=cost>95?slowFrames+1:Math.max(0,slowFrames-2);if(slowFrames>40){slowFrames=0;setRT(false,'已切换流畅显示，可重新开启阴影');}}
function resize(){renderer.setSize(innerWidth,innerHeight,false);if(composer){composer.setPixelRatio(renderer.getPixelRatio());composer.setSize(innerWidth,innerHeight);}if(gtaoPass)gtaoPass.setSize(innerWidth,innerHeight);if(bloomPass)bloomPass.resolution.set(innerWidth,innerHeight);camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();
 const portrait=innerWidth<720;const hp=portrait?[112,81,95]:[46,33,39];heroPosition.set(...hp);views.hero[0]=hp;
 if(!model){camera.position.copy(heroPosition);controls.target.copy(heroTarget);}
 resizeInspector();}
addEventListener('resize',resize);resize();applyMode();const clock=new THREE.Clock();
renderer.setAnimationLoop(()=>{
 const dt=Math.min(clock.getDelta(),.05);if(Math.abs(camera.fov-fovGoal)>.01){camera.fov=THREE.MathUtils.damp(camera.fov,fovGoal,reducedMotion?24:5,dt);camera.updateProjectionMatrix();}doorAmount=THREE.MathUtils.damp(doorAmount,doorGoal,reducedMotion?26:7,dt);if(Math.abs(doorAmount-doorGoal)<.0003)doorAmount=doorGoal;if(doorLeft)doorLeft.position.x=doorLeftX-doorAmount*1.02;if(doorRight)doorRight.position.x=doorRightX+doorAmount*1.02;
 if(transition){transition.elapsed+=dt*1000;const i=transition.step,t=Math.min(1,transition.elapsed/transition.durations[i]),e=t*t*(3-2*t);camera.position.lerpVectors(transition.points[i],transition.points[i+1],e);controls.target.lerpVectors(transition.targets[i],transition.targets[i+1],e);camera.lookAt(controls.target);if(t>=1){transition.step++;transition.elapsed=0;if(transition.step>=transition.durations.length)finishPath();}}
 else if(mode==='interior'){setInteriorLook();}else{controls.update();}
 const hotspot=$('door-hotspot'),p=doorWorld.clone().project(camera),canShow=!!model&&mode==='exterior'&&!transitioning&&doorGroup?.visible&&p.z<1&&p.z>-1&&Math.abs(p.x)<.92&&Math.abs(p.y)<.78&&camera.position.z>.4&&camera.position.distanceTo(doorWorld)<24;
 hotspot.hidden=!canShow;if(canShow){hotspot.style.left=`${(p.x+1)*innerWidth/2}px`;hotspot.style.top=`${(1-p.y)*innerHeight/2}px`;}
 rain.material.opacity=rtOn?.075:.13;
 if(false){for(let i=0;i<rainCount;i++){const d=drops[i];if(!reducedMotion){d.y-=dt*4.8;d.x-=dt*.12;if(d.y<.05)d.y=6.8;}let k=i*6;rainVertices[k]=d.x;rainVertices[k+1]=d.y;rainVertices[k+2]=d.z;rainVertices[k+3]=d.x+.012;rainVertices[k+4]=d.y+d.length;rainVertices[k+5]=d.z-.01;}rainGeo.attributes.position.needsUpdate=true;}
  updateVendAnims(dt*1000);
 if(!reducedMotion){oceanUniforms.uTime.value+=dt;shoreWaveUniforms.uTime.value+=dt;}
 updateBeachLife(dt);updateMarineLife(dt);renderMain(dt);watchFrameCost();
 if(inspectorDialog.open&&inspectorRenderer){inspectorControls.update();inspectorRenderer.render(inspectorScene,inspectorCamera);}
});
