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
