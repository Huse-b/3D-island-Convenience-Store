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
