// The GLB carries the actual lights, so DCC imports and the viewer share them.
const practicals=[];
const street={intensity:0};
function collectStoreLights(root){
 root.traverse(o=>{if(!o.isLight)return;o.castShadow=false;o.userData.designIntensity=o.intensity;practicals.push(o);});
}
