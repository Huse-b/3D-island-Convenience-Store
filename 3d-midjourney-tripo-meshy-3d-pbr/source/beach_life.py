"""Attach editable, individually articulated shore-crab transforms to the GLB."""
import math


def decorate_crabs(doc, fauna_report):
    nodes={n.get('extras',{}).get('assetPath',''):n for n in doc['nodes']}
    actors=fauna_report['crab_actors']
    for actor in actors:
        root=nodes[actor['asset_path']]
        root['translation']=actor['center_xyz']
        yaw=actor['heading_y'];r=actor['radius_scale']
        root['rotation']=[0,math.sin(yaw/2),0,math.cos(yaw/2)]
        root.setdefault('extras',{})['beachCrab']={
            'id':actor['id'],'scale':r,'home':actor['center_xyz'],
            'homeYaw':yaw,'interactive':True,'idle':'bubble blowing, eyestalk turns and claw waves',
            'escape':'sideways scuttle on dry beach sand'}
        for side,letter in ((-1,'L'),(1,'R')):
            for j in range(3):
                n=nodes[actor['asset_path']+f'/Leg {letter}{j+1}']
                n['translation']=[side*.078*r,.034*r,.036*(j-1)*r]
                n.setdefault('extras',{})['crabPart']={'role':'leg','side':side,'index':j}
            n=nodes[actor['asset_path']+f'/Claw {letter}']
            n['translation']=[side*.074*r,.062*r,.058*r]
            n.setdefault('extras',{})['crabPart']={'role':'claw','side':side}
            n=nodes[actor['asset_path']+f'/Eye {letter}']
            n['translation']=[side*.034*r,.090*r,.064*r]
            n.setdefault('extras',{})['crabPart']={'role':'eye','side':side}
    return {'individual_crab_roots':len(actors),'articulated_legs':len(actors)*6,
            'articulated_claws':len(actors)*2,'articulated_eyestalks':len(actors)*2,
            'click_escape':True,'idle_bubble_blowing':True,
            'browser_animation':'beach-life.js','animations_respect_reduced_motion':True}
