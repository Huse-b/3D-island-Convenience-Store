"""Photographic presentation of the refined RAIN 24 asset; Blender 4.5 LTS."""
from pathlib import Path
from random import Random
from math import radians
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'outputs' / 'v2'
WORK = ROOT / 'work' / 'v2'
DRAFT = 'draft' in sys.argv
ONLY = 'exterior' if 'exterior' in sys.argv else 'interior' if 'interior' in sys.argv else None

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'RAIN 24 / A warm place in the rain'
scene.unit_settings.system = 'METRIC'
bpy.ops.import_scene.gltf(filepath=str(OUT / 'Rain24-Cozy.glb'), import_pack_images=True)
asset = bpy.data.collections.new('01 | Editable modular store')
stage = bpy.data.collections.new('02 | Photographic lighting and street')
weather = bpy.data.collections.new('03 | Render-only rain and steam')
for collection in (asset, stage, weather):
    scene.collection.children.link(collection)
for obj in tuple(scene.objects):
    for collection in tuple(obj.users_collection):
        collection.objects.unlink(obj)
    asset.objects.link(obj)
    if obj.type == 'MESH':
        opaque = all(not any(term in mat.name.lower() for term in ('glass', 'puddle', 'water')) for mat in obj.data.materials)
        if opaque and any(p.area > .001 for p in obj.data.polygons):
            bevel = obj.modifiers.new('Render only | 6 mm manufactured edge', 'BEVEL')
            bevel.width = .006
            bevel.segments = 2
            bevel.limit_method = 'ANGLE'
            bevel.angle_limit = radians(27)
            bevel.use_clamp_overlap = True
            normal = obj.modifiers.new('Render only | Weighted corner normals', 'WEIGHTED_NORMAL')
            normal.keep_sharp = True
            normal.weight = 50


def orient(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def move(obj, collection=stage):
    for old in tuple(obj.users_collection):
        old.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def box(name, loc, size, material, collection=stage):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = move(bpy.context.object, collection)
    obj.name = name
    obj.dimensions = size
    obj.data.materials.append(material)
    return obj


def principled(material):
    return next((n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)


def noise_bump(material, scale, strength, distance, stretch=None):
    nt = material.node_tree
    p = principled(material)
    if not p:
        return
    tex = nt.nodes.new('ShaderNodeTexNoise')
    tex.name = 'Render finish | microscopic surface variation'
    tex.inputs['Scale'].default_value = scale
    tex.inputs['Detail'].default_value = 2
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    vector = geo.outputs['Position']
    if stretch:
        mult = nt.nodes.new('ShaderNodeVectorMath')
        mult.operation = 'MULTIPLY'
        mult.inputs[1].default_value = stretch
        nt.links.new(vector, mult.inputs[0])
        vector = mult.outputs[0]
    nt.links.new(vector, tex.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = strength
    bump.inputs['Distance'].default_value = distance
    normal = p.inputs.get('Normal')
    if normal.is_linked:
        nt.links.new(normal.links[0].from_socket, bump.inputs['Normal'])
    nt.links.new(tex.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], normal)


def thin_glass(material, marked=False):
    # Storefront panes are single surfaces: use a thin optical reflection over
    # transparency instead of treating each pane as a solid refracting volume.
    nt = material.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    clear = nt.nodes.new('ShaderNodeBsdfTransparent')
    clear.inputs[0].default_value = (.93,.975,.975,1) if not marked else (.80,.91,.90,1)
    sheen = nt.nodes.new('ShaderNodeBsdfPrincipled')
    sheen.inputs['Base Color'].default_value = (.63,.76,.78,1)
    sheen.inputs['Metallic'].default_value = 1
    sheen.inputs['Roughness'].default_value = .08 if not marked else .22
    fresnel = nt.nodes.new('ShaderNodeFresnel')
    fresnel.inputs['IOR'].default_value = 1.45
    amount = nt.nodes.new('ShaderNodeMath')
    amount.operation = 'MULTIPLY_ADD'
    amount.inputs[1].default_value = .45
    amount.inputs[2].default_value = .025 if not marked else .075
    nt.links.new(fresnel.outputs[0],amount.inputs[0])
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(amount.outputs[0],mix.inputs[0])
    nt.links.new(clear.outputs[0],mix.inputs[1])
    nt.links.new(sheen.outputs[0],mix.inputs[2])
    nt.links.new(mix.outputs[0],out.inputs['Surface'])


for material in tuple(bpy.data.materials):
    if not material.use_nodes:
        continue
    name = material.name.lower()
    if name == 'glass' or name.startswith('glass.'):
        thin_glass(material)
        continue
    if 'glass_mark' in name:
        thin_glass(material, marked=True)
        continue
    p = principled(material)
    if not p:
        continue
    if name.startswith(('steel', 'frame')):
        p.inputs['Roughness'].default_value = .25 if name.startswith('steel') else .29
        if 'Anisotropic IOR Level' in p.inputs:
            p.inputs['Anisotropic IOR Level'].default_value = .34
        noise_bump(material, 420, .11, .0002, (1,1,8))
    elif name.startswith(('white', 'cream', 'ceramic')):
        noise_bump(material, 220, .075, .00022)
        p.inputs['Coat Weight'].default_value = .15
        p.inputs['Coat Roughness'].default_value = .23
    elif name.startswith(('oak', 'wood', 'walnut')):
        p.inputs['Coat Weight'].default_value = .13
        p.inputs['Coat Roughness'].default_value = .30
        noise_bump(material, 70, .11, .00045, (1,8,.4))
    elif name.startswith(('paper','cart','cloth')):
        noise_bump(material, 300, .12, .0003)
    elif name.startswith(('facade','tile','concrete','curb')):
        noise_bump(material, 120, .10, .0007)
    elif name.startswith(('leaf','green')):
        p.inputs['Roughness'].default_value = .44
        p.inputs['Subsurface Weight'].default_value = .025
    if name == 'asphalt':
        rough = p.inputs['Roughness']
        if rough.is_linked:
            source = rough.links[0].from_socket
            mul = material.node_tree.nodes.new('ShaderNodeMath')
            mul.operation = 'MULTIPLY'
            mul.inputs[1].default_value = .72
            material.node_tree.links.new(source,mul.inputs[0])
            material.node_tree.links.new(mul.outputs[0],rough)
        p.inputs['Coat Weight'].default_value = .44
        p.inputs['Coat Roughness'].default_value = .21
    if name == 'puddle':
        p.inputs['Base Color'].default_value = (.035,.047,.055,1)
        p.inputs['Roughness'].default_value = .14
        p.inputs['Coat Weight'].default_value = .95
        p.inputs['Coat Roughness'].default_value = .11
        nt=material.node_tree
        geo=nt.nodes.new('ShaderNodeNewGeometry')
        vor=nt.nodes.new('ShaderNodeTexVoronoi')
        vor.inputs['Scale'].default_value = 3.0
        nt.links.new(geo.outputs['Position'],vor.inputs['Vector'])
        frequency=nt.nodes.new('ShaderNodeMath')
        frequency.operation='MULTIPLY'
        frequency.inputs[1].default_value=66
        nt.links.new(vor.outputs['Distance'],frequency.inputs[0])
        wave=nt.nodes.new('ShaderNodeMath')
        wave.operation='SINE'
        nt.links.new(frequency.outputs[0],wave.inputs[0])
        falloff=nt.nodes.new('ShaderNodeMapRange')
        falloff.inputs['From Min'].default_value=.04
        falloff.inputs['From Max'].default_value=.37
        falloff.inputs['To Min'].default_value=1
        falloff.inputs['To Max'].default_value=0
        nt.links.new(vor.outputs['Distance'],falloff.inputs['Value'])
        atten=nt.nodes.new('ShaderNodeMath')
        atten.operation='MULTIPLY'
        nt.links.new(wave.outputs[0],atten.inputs[0])
        nt.links.new(falloff.outputs[0],atten.inputs[1])
        bump=nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.13
        bump.inputs['Distance'].default_value=.0018
        nt.links.new(atten.outputs[0],bump.inputs['Height'])
        nt.links.new(bump.outputs[0],p.inputs['Normal'])


def area(name, loc, target, power, color, size, shape='DISK', size_y=None):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=power
    data.color=color
    data.shape=shape
    data.size=size
    if size_y is not None:
        data.size_y=size_y
    obj=bpy.data.objects.new(name,data)
    stage.objects.link(obj)
    obj.location=loc
    orient(obj,target)
    return obj


world=bpy.data.worlds.new('A soft overcast midnight sky')
world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.11,.17,.25,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.15
scene.world=world
for x in (-2.05,2.05):
    for y in (1.62,4.26):
        area('3000 K ceiling diffusion',(x,y,3.35),(x,y,.12),77,(1,.73,.44),1.6,'RECTANGLE',.48)
area('Warm shelves fill',(.25,3.10,2.82),(.25,4.30,1.18),58,(1,.81,.60),4.8,'RECTANGLE',.5)
area('Amber window spill',(-.1,.95,2.51),(0,-3,.05),122,(1,.65,.32),4.7,'RECTANGLE',1.25)
area('Window bounce',(0,-.85,2.85),(0,2,1.13),40,(1,.77,.51),4.7,'RECTANGLE',.75)
area('Door canopy light',(-.65,-.26,2.74),(-.65,-1.1,.15),34,(1,.67,.37),3.8,'RECTANGLE',.25)
area('Coral sign reflection',(.5,-.40,3.08),(.5,-2.1,.05),34,(1,.20,.12),2.2,'RECTANGLE',.20)
area('Aqua sign reflection',(-2.00,-.40,3.01),(-2.4,-1.9,.1),13,(.25,.78,.87),.85,'RECTANGLE',.20)
area('Cool streetlamp',(4.42,-2.27,3.73),(4.10,-3.5,0),145,(.42,.62,.90),.32)
area('Gentle street bounce',(8,-4.5,5.8),(0,-2.1,.8),150,(.47,.64,.82),5.5)
area('Quiet blue roof rim',(-5.4,7.4,8.2),(1,2,1.4),300,(.44,.62,.88),7)
for y in (2.5,3.45):
    area('Pendant / pool of warm reading light',(-3.2,y,2.55),(-3.2,y,.96),20,(1,.68,.36),.22)
area('Seating soft bounce',(-2.66,3.0,1.72),(-3.70,3.25,1.2),14,(1,.75,.45),1.8,'RECTANGLE',.6)
area('Oden task light',(1.65,.98,2.42),(1.63,1.08,1.22),12,(1,.79,.53),.65)


def base_mat(name,color,roughness):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    p=principled(mat)
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=roughness
    return mat


surround=base_mat('Stage / damp asphalt',(.035,.043,.053),.34)
box('Street extends past the kit',(0,1,-.327),(140,120,.40),surround)
wall=base_mat('Stage / quiet neighboring buildings',(.047,.063,.079),.77)
edge=base_mat('Stage / unlit window recesses',(.012,.020,.029),.53)
for i,(x,y,w,d,h) in enumerate(((-11,7.9,6.1,5,5.6),(-5.9,10.6,4,5,7),(-1,12.4,6,4.8,6.1),(5.3,12.2,5.1,4.8,7.9),(11.2,11.2,5.9,5,5.1),(17.4,8.9,5.5,5,7.7))):
    box(f'Background block {i+1}',(x,y,h/2-.11),(w,d,h),wall)
    for z in (2.55,4.54,6.54):
        if z>h-.4: continue
        for xx in (x-w*.3,x,x+w*.3):
            box('Dark neighboring window',(xx,y-d/2-.018,z),(.81,.035,.88),edge)
    box('Quiet parapet',(x,y-d/2-.036,h-.22),(w+.1,.09,.20),edge)


def volume(name,density,color,noise=False):
    material=bpy.data.materials.new(name)
    material.use_nodes=True
    nt=material.node_tree
    nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial')
    v=nt.nodes.new('ShaderNodeVolumePrincipled')
    v.inputs['Density'].default_value=density
    v.inputs['Color'].default_value=(*color,1)
    v.inputs['Anisotropy'].default_value=.18
    if noise:
        tex=nt.nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value=4.8
        tex.inputs['Detail'].default_value=2.6
        tex.inputs['Roughness'].default_value=.7
        coords=nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(coords.outputs['Generated'],tex.inputs['Vector'])
        ramp=nt.nodes.new('ShaderNodeMapRange')
        for key,value in (('From Min',.47),('From Max',.77),('To Min',0),('To Max',density)):
            ramp.inputs[key].default_value=value
        nt.links.new(tex.outputs['Fac'],ramp.inputs['Value'])
        nt.links.new(ramp.outputs[0],v.inputs['Density'])
    nt.links.new(v.outputs['Volume'],out.inputs['Volume'])
    return material


box('Low, thin rain haze',(0,-6.2,.37),(28,11,.86),volume('Rain humidity',.006,(.72,.83,.95)),weather)
box('Mist in the blue lamp',(4.3,-2.2,2.45),(2.9,3.0,2.7),volume('Lamp atmosphere',.009,(.73,.84,1),True),weather)
box('Subtle oden steam',(1.63,1.08,1.47),(.38,.32,.48),volume('Wisps above warm broth',.29,(1,.96,.86),True),weather)

rain_mat=bpy.data.materials.new('Rain / fleeting silver highlights')
rain_mat.use_nodes=True
nt=rain_mat.node_tree
nt.nodes.clear()
clear=nt.nodes.new('ShaderNodeBsdfTransparent')
emit=nt.nodes.new('ShaderNodeEmission')
emit.inputs[0].default_value=(.68,.79,.89,1)
emit.inputs[1].default_value=.46
mix=nt.nodes.new('ShaderNodeMixShader')
mix.inputs[0].default_value=.19
nt.links.new(clear.outputs[0],mix.inputs[1])
nt.links.new(emit.outputs[0],mix.inputs[2])
out=nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(mix.outputs[0],out.inputs[0])
rng=Random(2751)
verts,faces=[],[]
for i in range(1900):
    x,y,z=rng.uniform(-12,13),rng.uniform(-12,-.5),rng.uniform(.08,6.3)
    length=rng.uniform(.045,.18)
    width=rng.uniform(.0006,.0017)
    j=len(verts)
    verts.extend(((x-width,y,z),(x+width,y,z),(x-.18*length,y+.06*length,z+length)))
    faces.append((j,j+1,j+2))
mesh=bpy.data.meshes.new('Fine rain streaks')
mesh.from_pydata(verts,[],faces)
mesh.materials.append(rain_mat)
rain=bpy.data.objects.new('Rain outside the store',mesh)
weather.objects.link(rain)
rain.visible_shadow=False
rain.visible_diffuse=False
rain.visible_glossy=False


def camera(name,loc,target,lens):
    data=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,data)
    stage.objects.link(obj)
    obj.location=loc
    data.lens=lens
    data.sensor_width=36
    data.clip_start=.045
    data.clip_end=200
    orient(obj,target)
    return obj


cameras={
    'exterior':camera('01 | Warm welcome from the rain',(7.90,-13.65,2.73),(.28,.45,1.53),39),
    'interior':camera('02 | Step through the open door',(-1.35,.50,1.58),(-1.20,3.20,1.29),18),
    'reading':camera('03 | A quiet seat by the window',(0,1.7,1.60),(-3.2,3.0,1.17),35),
}
scene.camera=cameras['exterior']
scene.use_nodes=True
nodes=scene.node_tree.nodes
links=scene.node_tree.links
nodes.clear()
layers=nodes.new('CompositorNodeRLayers')
glare=nodes.new('CompositorNodeGlare')
glare.glare_type='FOG_GLOW'
glare.quality='HIGH'
glare.inputs['Threshold'].default_value=2.4
glare.inputs['Strength'].default_value=.20
out=nodes.new('CompositorNodeComposite')
links.new(layers.outputs['Image'],glare.inputs['Image'])
links.new(glare.outputs['Image'],out.inputs['Image'])
scene.render.engine='CYCLES'
scene.cycles.samples=12 if DRAFT else 48
scene.cycles.use_denoising=True
scene.cycles.adaptive_threshold=.06 if DRAFT else .035
scene.cycles.max_bounces=9
scene.cycles.diffuse_bounces=5
scene.cycles.glossy_bounces=5
scene.cycles.transmission_bounces=8
scene.cycles.transparent_max_bounces=16
scene.cycles.volume_bounces=1
scene.cycles.sample_clamp_indirect=6
scene.render.threads_mode='FIXED'
scene.render.threads=6
scene.render.resolution_x=1920
scene.render.resolution_y=1080
scene.render.resolution_percentage=40 if DRAFT else 100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.image_settings.color_depth='8'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.25
scene.render.film_transparent=False
for obj in tuple(bpy.context.selected_objects): obj.select_set(False)
for screen in bpy.data.screens:
    for space in (a.spaces.active for a in screen.areas if a.type=='VIEW_3D'):
        space.region_3d.view_perspective='CAMERA'
if not DRAFT:
    scene.render.filepath='//Cozy-Exterior.png'
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Rain24-Cozy.blend'))
for shot in ('exterior','interior'):
    if ONLY and ONLY!=shot: continue
    scene.camera=cameras[shot]
    scene.view_settings.exposure=.25 if shot=='exterior' else -.05
    if DRAFT:
        scene.render.filepath=str(WORK/f'cozy-draft-{shot}.png')
    else:
        scene.render.filepath=str(OUT/f'Cozy-{shot.title()}.png')
    bpy.ops.render.render(write_still=True)
print('COZY_RENDER_COMPLETE', 'draft' if DRAFT else 'final', ONLY or 'both')
