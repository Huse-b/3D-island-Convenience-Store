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

