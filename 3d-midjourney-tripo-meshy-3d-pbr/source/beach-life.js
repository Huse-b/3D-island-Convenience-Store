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
