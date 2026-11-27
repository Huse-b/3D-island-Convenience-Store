"""Build a self-contained, offline island scene from local assets."""
from pathlib import Path
import base64,json,re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=HERE.parent
THREE=HERE/'vendor/three'
J=THREE/'examples/jsm'
modules={
 'island-core':THREE/'build/three.core.min.js', 'three':THREE/'build/three.module.min.js',
 'rain-utils':J/'utils/BufferGeometryUtils.js','rain-gltf':J/'loaders/GLTFLoader.js',
 'rain-orbit':J/'controls/OrbitControls.js','rain-room':J/'environments/RoomEnvironment.js',
 'rain-composer':J/'postprocessing/EffectComposer.js','rain-renderpass':J/'postprocessing/RenderPass.js',
 'rain-outputpass':J/'postprocessing/OutputPass.js','rain-bloompass':J/'postprocessing/UnrealBloomPass.js',
 'rain-gtaopass':J/'postprocessing/GTAOPass.js','rain-shaderpass':J/'postprocessing/ShaderPass.js',
 'rain-pass':J/'postprocessing/Pass.js','rain-maskpass':J/'postprocessing/MaskPass.js',
 'rain-sh-copy':J/'shaders/CopyShader.js','rain-sh-output':J/'shaders/OutputShader.js',
 'rain-sh-luma':J/'shaders/LuminosityHighPassShader.js','rain-sh-gtao':J/'shaders/GTAOShader.js',
 'rain-sh-poisson':J/'shaders/PoissonDenoiseShader.js','rain-simplex':J/'math/SimplexNoise.js',
 'rain-reflector':J/'objects/Reflector.js'}
names={p.resolve():n for n,p in modules.items()}
imports={}
pat=re.compile(r"""from\s+(['"])(\.{1,2}/[^'"]+)\1""")
for name,path in modules.items():
 code=path.read_text(encoding='utf-8').replace("'./three.core.js'","'island-core'").replace("'./three.core.min.js'","'island-core'")
 code=code.replace('"./three.core.js"','"island-core"').replace('"./three.core.min.js"','"island-core"')
 code=pat.sub(lambda m:f"from {m[1]}{names[(path.parent/m[2]).resolve()]}{m[1]}",code)
 imports[name]='data:text/javascript;base64,'+base64.b64encode(code.encode()).decode()
html=(HERE/'viewer-template.html').read_text(encoding='utf-8')
html=html.replace('__IMPORT_MAP__',json.dumps({'imports':imports}))
html=html.replace('__VIEWER_JS__',(HERE/'viewer.js').read_text(encoding='utf-8'))
html=html.replace('__GLB_BASE64__',base64.b64encode((OUT/'Island24.glb').read_bytes()).decode())
out=OUT/'打开海岛便利店.html'
out.write_text(html,encoding='utf-8')
print(out, out.stat().st_size)
