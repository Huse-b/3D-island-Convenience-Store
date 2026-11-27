"""Pack an offline HTML using native ES module data URLs; no network or bundler."""
import base64
import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
local_three = Path(__file__).resolve().parent / 'vendor' / 'three'
parser = argparse.ArgumentParser(description=__doc__)
_defaults = [local_three, ROOT/'outputs/source/vendor/three', ROOT/'outputs/v2/source/vendor/three']
parser.add_argument('--three-dir', type=Path, default=next(p for p in _defaults if (p/'build/three.module.min.js').exists()))
THREE = parser.parse_args().three_dir
J = THREE / 'examples/jsm'
modules = {
    'rain-three-core': THREE / 'build/three.core.min.js',
    'three': THREE / 'build/three.module.min.js',
    'rain-utils': J / 'utils/BufferGeometryUtils.js',
    'rain-gltf': J / 'loaders/GLTFLoader.js',
    'rain-orbit': J / 'controls/OrbitControls.js',
    'rain-room': J / 'environments/RoomEnvironment.js',
    # 光追质感后处理：屏幕空间 AO、泛光、平面反射
    'rain-composer': J / 'postprocessing/EffectComposer.js',
    'rain-renderpass': J / 'postprocessing/RenderPass.js',
    'rain-outputpass': J / 'postprocessing/OutputPass.js',
    'rain-bloompass': J / 'postprocessing/UnrealBloomPass.js',
    'rain-gtaopass': J / 'postprocessing/GTAOPass.js',
    'rain-shaderpass': J / 'postprocessing/ShaderPass.js',
    'rain-pass': J / 'postprocessing/Pass.js',
    'rain-maskpass': J / 'postprocessing/MaskPass.js',
    'rain-sh-copy': J / 'shaders/CopyShader.js',
    'rain-sh-output': J / 'shaders/OutputShader.js',
    'rain-sh-luma': J / 'shaders/LuminosityHighPassShader.js',
    'rain-sh-gtao': J / 'shaders/GTAOShader.js',
    'rain-sh-poisson': J / 'shaders/PoissonDenoiseShader.js',
    'rain-simplex': J / 'math/SimplexNoise.js',
    'rain-reflector': J / 'objects/Reflector.js',
}
path_to_name = {p.resolve(): n for n, p in modules.items()}
REL = re.compile(r"""from\s+(['"])(\.{1,2}/[^'"]+)\1""")
imports = {}
for name, path in modules.items():
    code = path.read_text(encoding='utf-8')
    code = code.replace("'./three.core.js'", "'rain-three-core'").replace('"./three.core.js"', '"rain-three-core"')
    code = code.replace("'./three.core.min.js'", "'rain-three-core'").replace('"./three.core.min.js"', '"rain-three-core"')
    def rewrite(m, path=path):
        target = (path.parent / m.group(2)).resolve()
        if target not in path_to_name:
            raise SystemExit(f'{path.name}: 未登记的相对导入 {m.group(2)}')
        return f"from {m.group(1)}{path_to_name[target]}{m.group(1)}"
    code = REL.sub(rewrite, code)
    imports[name] = 'data:text/javascript;base64,' + base64.b64encode(code.encode()).decode()
template = (ROOT / 'work/v2/viewer-template.html').read_text(encoding='utf-8')
model = base64.b64encode((ROOT / 'outputs/v2/Rain24-Cozy.glb').read_bytes()).decode()
js = (ROOT / 'work/v2/viewer.js').read_text(encoding='utf-8')
html = template.replace('__GLB_BASE64__', model).replace('__IMPORT_MAP__', json.dumps({'imports': imports})).replace('__VIEWER_JS__', js)
out = ROOT / 'outputs/v2/Rain24-Cozy-Viewer.html'
out.write_text(html, encoding='utf-8')
shutil.copyfile(out, ROOT/'outputs/Rain24-Viewer.html')
print(out.name, out.stat().st_size, 'bytes; all GLB and scripts embedded')
