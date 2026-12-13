"""Author the ten Civ I early-unit models in Blender (metres, forward -Y).

Run with Blender 4.5: blender -b --python Tools/Blender/generate_early_units.py --
  --root . --render --replace-generated
Only files owned by this generator are replaced, and only with the explicit flag.
The .blend retains named editable parts. Runtime exports join static parts while
preserving rigid head, leg and wheel pivots, a palette atlas and TeamColor.
"""
import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import bpy
from mathutils import Vector

P = {
    'skin': 'BA824D', 'skin_light': 'DDA46A', 'skin_shadow': '92613C',
    'hair': '25221F', 'hide': '393028', 'leather': '6B4328',
    'wood': '88552E', 'wood_light': 'B07B40', 'wood_dark': '4D321F',
    'canvas': 'E8E6DD', 'canvas_shadow': 'B7BAB6', 'canvas_light': 'F7F1DE',
    'iron': '8E969A', 'iron_light': 'C9D0CE', 'iron_dark': '505B62',
    'bronze': 'B19B52', 'gold': 'E7CD73', 'red': 'A43328',
    'blue': '304AAB', 'cyan': '54C3BC', 'horse': '29272B',
    'horse_light': '3D3737', 'black': '1B2028', 'hoof': '45423E',
    'rope': 'C4A779', 'stone': '777B76', 'white': 'EEEFE6',
    'olive': '6A7450', 'tongue': '853929', 'sand': 'CAB780',
    'team': '304AAB', 'ground': '222A31',
}
KEYS = list(P)
MATERIAL = TEAM = ROOT = OUT = None
PARTS = []


def rgba(h):
    return tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4)) + (1,)


def linear(c):
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


def reset(unit):
    global MATERIAL, TEAM, PARTS
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PARTS = []
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 8
    scene.render.resolution_x = 760
    scene.render.resolution_y = 760
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Standard'
    scene.world = bpy.data.worlds.new('StudioWorld')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.20, .25, .31, 1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .45
    atlas_path = OUT / 'Textures' / 'Civ1UnitPalette.png'
    atlas = bpy.data.images.load(str(atlas_path), check_existing=True)
    atlas.name = 'Civ1UnitPalette'
    atlas.pack()
    MATERIAL = bpy.data.materials.new('Civ1UnitPalette')
    MATERIAL.diffuse_color = (.65, .65, .65, 1)
    MATERIAL.use_nodes = True
    bsdf = MATERIAL.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = .82
    tex = MATERIAL.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image = atlas
    tex.interpolation = 'Closest'
    MATERIAL.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    TEAM = bpy.data.materials.new('TeamColor')
    TEAM.use_nodes = True
    color = rgba(P['blue'])
    color = tuple(linear(v) for v in color[:3]) + (1,)
    TEAM.diffuse_color = color
    TEAM.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = color
    TEAM.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .82


def colorize(obj,color):
    obj.data.materials.clear()
    obj.data.materials.append(TEAM if color == 'team' else MATERIAL)
    uv = obj.data.uv_layers.active or obj.data.uv_layers.new(name='PaletteUV')
    n = KEYS.index(color)
    for loop in uv.data:
        loop.uv = ((n % 8 + .5) / 8, (n // 8 + .5) / 4)


def finish(obj, name, color):
    obj.name = name
    obj.data.name = name + '_Mesh'
    colorize(obj,color)
    for f in obj.data.polygons:
        f.use_smooth = False
    PARTS.append(obj)
    return obj


def mesh(name, verts, faces, color):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return finish(obj, name, color)


def cube(name, at, size, color, bevel=.015):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    o = bpy.context.object
    o.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new('CraftedEdges', 'BEVEL')
        b.width = min(bevel, min(size) * .18)
        b.segments = 1
        bpy.ops.object.modifier_apply(modifier=b.name)
    return finish(o, name, color)


def ellipsoid(name, at, scale, color, seg=12, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=1, location=at)
    o = bpy.context.object
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, color)


def beam(name, a, b, r, color, r2=None, vertices=8):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=r,
        radius2=r if r2 is None else r2, depth=(b-a).length, location=(a+b)*.5)
    o = bpy.context.object
    o.rotation_euler = (b-a).to_track_quat('Z', 'Y').to_euler()
    return finish(o, name, color)


def strap(name, a, b, width, depth, color):
    a,b = Vector(a),Vector(b)
    o=cube(name,(a+b)*.5,(width,depth,(b-a).length),color,.008)
    o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
    return o


def ringform(name, rings, color, sides=8):
    # Ring entries: centre x,y,z and cross-section x/y radius.
    verts=[(x+rx*math.cos(2*math.pi*i/sides), y+ry*math.sin(2*math.pi*i/sides),z)
           for x,y,z,rx,ry in rings for i in range(sides)]
    faces=[tuple(range(sides-1,-1,-1))]
    for j in range(len(rings)-1):
        for i in range(sides):
            a=j*sides+i;b=j*sides+(i+1)%sides
            faces.append((a,b,b+sides,a+sides))
    faces.append(tuple((len(rings)-1)*sides+i for i in range(sides)))
    return mesh(name,verts,faces,color)


def disc(name, at, radius, depth, color, normal=(0,-1,0), sides=16):
    a=Vector(at)-Vector(normal)*depth*.5;b=Vector(at)+Vector(normal)*depth*.5
    return beam(name,a,b,radius,color,vertices=sides)


def tube(name, points, radius, color):
    for i,(a,b) in enumerate(zip(points,points[1:])):
        beam(f'{name}_{i:02}',a,b,radius,color,vertices=6)


def wheel(name, x, y, z, radius, color='wood_light'):
    # The hole is real geometry; eight spokes remain readable at game distance.
    sides=16;inner=radius*.77;width=radius*.22; verts=[]
    for xx in (x-width*.5,x+width*.5):
        for rr in (radius,inner):
            verts += [(xx,y+rr*math.sin(i*math.tau/sides),z+rr*math.cos(i*math.tau/sides)) for i in range(sides)]
    faces=[]
    for i in range(sides):
        j=(i+1)%sides
        faces += [(i,j,sides+j,sides+i),(2*sides+i,3*sides+i,3*sides+j,2*sides+j),
                  (i,2*sides+i,2*sides+j,j),(sides+i,sides+j,3*sides+j,3*sides+i)]
    mesh(name+'_Rim',verts,faces,color)
    for i in range(8):
        angle=i*math.tau/8
        beam(name+f'_Spoke{i}',(x,y,z),(x,y+inner*math.sin(angle),z+inner*math.cos(angle)),radius*.045,'wood_light',vertices=6)
    beam(name+'_Hub',(x-width,y,z),(x+width,y,z),radius*.18,'wood_dark',vertices=12)
    for sign in (-1,1):
        disc(name+'_Pin'+str(sign),(x+sign*width*1.03,y,z),radius*.075,.025,'iron',normal=(1,0,0),sides=8)


def head(prefix, x=0, y=0, base=1.43, hair=True, beard=False):
    ringform(prefix+'_Face',[(x,y,base,.084,.085),(x,y-.012,base+.05,.113,.10),
        (x,y,base+.15,.125,.11),(x,y+.01,base+.225,.104,.09),(x,y+.01,base+.25,.055,.05)],'skin_light')
    # Sculpted wedge nose, brow and small inset eyes, rather than a blank sphere.
    mesh(prefix+'_Nose',[(x-.025,y-.098,base+.14),(x+.025,y-.098,base+.14),
        (x,y-.158,base+.087),(x-.024,y-.104,base+.078),(x+.024,y-.104,base+.078)],
        [(0,2,1),(0,3,2),(1,2,4),(2,3,4),(0,1,4,3)],'skin')
    for side in (-1,1):
        ellipsoid(prefix+'_Ear'+str(side),(x+side*.122,y,base+.115),(.027,.035,.045),'skin',8,6)
        cube(prefix+'_Eye'+str(side),(x+side*.053,y-.102,base+.142),(.027,.009,.012),'hair',.002)
        brow=cube(prefix+'_Brow'+str(side),(x+side*.054,y-.107,base+.167),(.052,.012,.014),'hair',.003)
        brow.rotation_euler.y=side*.09
    cube(prefix+'_Mouth',(x,y-.105,base+.052),(.044,.007,.008),'skin_shadow',.002)
    if hair:
        ringform(prefix+'_Hair',[(x,y+.018,base+.19,.127,.106),(x,y+.025,base+.24,.115,.10),
            (x,y+.02,base+.275,.06,.055)],'hair')
        for side in (-1,1):
            cube(prefix+'_Sideburn'+str(side),(x+side*.106,y-.013,base+.145),(.032,.09,.13),'hair')
    if beard:
        ringform(prefix+'_Beard',[(x,y-.035,base-.035,.045,.04),(x,y-.047,base+.025,.10,.072),
            (x,y-.031,base+.074,.107,.079)],'hair')


def body(prefix, outfit='hide', arms=None, seated=False, y=0, z=0, x=0, boots=True, torso_color=None):
    def p(v):return (v[0]+x,v[1]+y,v[2]+z)
    ringform(prefix+'_Tunic',[(x,y,z+.80,.19,.13),(x,y,z+.98,.145,.12),
        (x,y,z+1.23,.225,.145),(x,y,z+1.36,.205,.135),(x,y,z+1.40,.11,.09)],torso_color or outfit)
    beam(prefix+'_Neck',p((0,0,1.35)),p((0,0,1.48)),.067,'skin')
    ringform(prefix+'_Belt',[(x,y,z+.94,.166,.128),(x,y,z+1.005,.161,.13)],'leather')
    cube(prefix+'_Buckle',p((0,-.139,.972)),(.07,.025,.052),'bronze',.007)
    for side in (-1,1):
        hip=(side*.115,0,.83)
        knee=(side*.30,-.20,.69) if seated else (side*.135,-.025 if side<0 else .03,.48)
        ankle=(side*.33,.04,.36) if seated else (side*.16,-.02 if side<0 else .055,.14)
        beam(prefix+'_Thigh'+str(side),p(hip),p(knee),.115,outfit,r2=.08)
        beam(prefix+'_Shin'+str(side),p(knee),p(ankle),.078,'leather' if boots else 'skin',r2=.052)
        foot=p((ankle[0],ankle[1]-.055,ankle[2]-.075))
        cube(prefix+'_Boot'+str(side),foot,(.14,.26,.13),'leather' if boots else 'skin_shadow',.025)
        if not boots:
            cube(prefix+'_SandalStrap'+str(side),(foot[0],foot[1]-.04,foot[2]+.07),(.142,.052,.025),'leather',.004)
    if arms is None:
        arms=[((-.215,0,1.31),(-.28,-.04,1.08),(-.26,-.12,.92)),
              ((.215,0,1.31),(.28,-.04,1.08),(.26,-.12,.92))]
    for i,(shoulder,elbow,hand) in enumerate(arms):
        sleeve=Vector(shoulder).lerp(Vector(elbow),.5)
        beam(prefix+f'_Sleeve{i}',p(shoulder),p(sleeve),.094,torso_color or outfit,r2=.082)
        beam(prefix+f'_UpperArm{i}',p(sleeve),p(elbow),.075,'skin',r2=.063)
        beam(prefix+f'_Forearm{i}',p(elbow),p(hand),.064,'skin_light',r2=.043)
        ellipsoid(prefix+f'_Hand{i}',p(hand),(.054,.046,.069),'skin_light',8,6)


def spear(prefix,x,y,start=.06,end=2.15):
    beam(prefix+'_AshShaft',(x,y,start),(x,y,end-.19),.022,'wood_dark',vertices=8)
    beam(prefix+'_Grip',(x,y,.98),(x,y,1.20),.028,'rope',vertices=8)
    beam(prefix+'_Socket',(x,y,end-.24),(x,y,end-.16),.031,'bronze')
    mesh(prefix+'_Spearhead',[(x-.055,y,end-.18),(x,y-.02,end-.18),(x+.055,y,end-.18),
        (x,y+.02,end-.18),(x,y,end+.045)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(3,2,1,0)],'gold')


def shield(prefix,at,r=.28,roman=False):
    x,y,z=at
    disc(prefix+'_ShieldRim',at,r,.065,'gold' if roman else 'iron_dark')
    disc(prefix+'_ShieldFace',(x,y-.039,z),r*.84,.025,'iron' if roman else 'iron_dark')
    disc(prefix+'_ShieldInset',(x,y-.058,z),r*.53,.015,'black' if roman else 'iron')
    ellipsoid(prefix+'_ShieldBoss',(x,y-.077,z),(r*.22,.06,r*.22),'gold' if roman else 'iron_light',12,6)
    for i in range(8):
        a=i*math.tau/8
        ellipsoid(prefix+f'_Rivet{i}',(x+math.sin(a)*r*.90,y-.041,z+math.cos(a)*r*.90),(.012,.012,.012),'gold',6,4)
    cube(prefix+'_BackGrip',(x,y+.06,z),(.065,.065,r*.65),'leather')


def militia():
    arms=[((-.21,0,1.32),(-.36,-.015,1.52),(-.43,-.035,1.74)),
          ((.21,0,1.32),(.39,-.06,1.20),(.44,-.13,1.05))]
    body('Warrior',arms=arms,boots=False)
    head('Warrior',hair=True,beard=True)
    ringform('RedHeadband',[(0,0,1.632,.13,.115),(0,0,1.675,.127,.112)],'red')
    for i in range(3):
        cube('BoneClasp'+str(i),(0,-.144,1.12+i*.09),(.045,.018,.052),'skin_light',.007)
    # A heavy knotted wooden club held above the head, matching warrior.png.
    beam('RaisedClubHandle',(-.50,-.04,1.76),(.16,-.04,1.95),.038,'wood_dark',r2=.068)
    beam('RaisedClubHead',(.13,-.04,1.94),(.55,-.04,1.98),.085,'sand',r2=.06)
    for i in range(3):
        beam('ClubGrip'+str(i),(-.44+i*.04,-.04,1.78+i*.011),(-.425+i*.04,-.04,1.784+i*.011),.043,'rope')
    for side in (-1,1):
        mesh('HideHem'+str(side),[(side*.18,-.12,.85),(side*.03,-.14,.85),(side*.11,-.11,.70),
             (side*.18,-.08,.85),(side*.03,-.10,.85),(side*.11,-.07,.70)],
             [(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],'hide')
    strap('TeamSash',(-.16,-.145,1.32),(.12,-.15,1.02),.046,.018,'team')


def phalanx():
    arms=[((-.21,0,1.32),(-.29,-.16,1.10),(-.24,-.25,1.02)),
          ((.21,0,1.32),(.37,-.07,1.12),(.47,-.07,1.22))]
    body('Hoplite','iron',arms=arms,boots=False)
    head('Hoplite',hair=False)
    # The sprite has a dark low helmet, cyan neckcloth and a long gold spear.
    ringform('BronzeHelmet',[(0,.015,1.60,.14,.12),(0,.015,1.72,.126,.112),(0,.02,1.78,.045,.055)],'olive')
    cube('HelmetBrow',(0,-.105,1.62),(.255,.055,.06),'bronze')
    for side in (-1,1):
        cube('HelmetCheek'+str(side),(side*.107,-.048,1.56),(.035,.12,.16),'bronze')
    cube('CyanNeckcloth',(0,-.145,1.34),(.14,.035,.16),'cyan')
    cube('TeamTunicHem',(0,-.126,.855),(.27,.025,.07),'team')
    spear('Hoplite',.47,-.07)
    shield('Hoplite',(-.255,-.30,1.00),.245)


def legion():
    arms=[((-.21,0,1.31),(-.33,-.12,1.10),(-.30,-.25,1.04)),
          ((.21,0,1.31),(.35,-.10,1.12),(.49,-.13,1.16))]
    body('Legionary','iron',arms=arms,boots=False)
    head('Legionary',hair=False)
    for z in (1.07,1.14,1.21,1.28):
        ringform('CuirassBand'+str(z),[(0,0,z,.199+(z-1.07)*.09,.147),(0,0,z+.022,.2+(z-1.07)*.09,.148)],'iron_light')
    ringform('RomanHelmet',[(0,0,1.61,.14,.124),(0,.012,1.73,.125,.11),(0,.02,1.79,.04,.06)],'iron')
    cube('HelmetVisor',(0,-.118,1.63),(.25,.055,.035),'iron_light')
    for side in (-1,1):
        cube('RomanCheek'+str(side),(side*.11,-.035,1.54),(.035,.12,.17),'iron')
    cube('CrestSupport',(0,.015,1.78),(.065,.29,.08),'bronze')
    # Segmented red brush crest follows the long red band in swordman.png.
    for i in range(8):
        y=-.18+i*.052
        cube('RedCrest'+str(i),(0,y,1.865-.06*(abs(y)/.23)**2),(.073,.057,.12),'red',.008)
    for i in range(5):
        x=-.16+i*.08
        cube('Pteruges'+str(i),(x,-.118,.84),(.063,.042,.20),'leather')
    shield('Legion',(-.32,-.31,1.025),.265,True)
    beam('SwordGrip',(.49,-.13,1.08),(.49,-.13,1.23),.033,'black')
    cube('SwordGuard',(.49,-.13,1.25),(.19,.055,.035),'bronze')
    mesh('UprightGladius',[(.455,-.15,1.27),(.525,-.15,1.27),(.525,-.11,1.27),(.455,-.11,1.27),
        (.455,-.15,1.78),(.525,-.15,1.78),(.525,-.11,1.78),(.455,-.11,1.78),(.49,-.13,1.91)],
        [(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,8),(5,6,8),(6,7,8),(7,4,8),(3,2,1,0)],'iron_light')
    strap('TeamSwordBaldric',(.17,.14,1.32),(-.1,.139,1.02),.045,.019,'team')


def diplomat():
    body('Diplomat','black',arms=[((-.21,0,1.32),(-.24,-.04,1.08),(-.22,-.09,.88)),
         ((.21,0,1.32),(.28,-.10,1.12),(.29,-.14,.91))])
    for obj in PARTS:
        if obj.name.startswith('Diplomat_') and any(part in obj.name for part in
            ('_UpperArm','_Forearm','_Shin','_Boot','_Belt','_Buckle')):
            colorize(obj,'black')
    head('Diplomat',hair=True)
    ringform('BlueWaistcoat',[(0,-.145,1.01,.102,.016),(0,-.151,1.29,.115,.016)],'team')
    cube('WhiteShirt',(0,-.17,1.31),(.072,.027,.17),'white')
    for s in (-1,1):
        o=cube('WhiteCollar'+str(s),(s*.047,-.163,1.37),(.057,.025,.055),'white',.003)
        o.rotation_euler.y=s*.35
        strap('Lapel'+str(s),(s*.13,-.15,1.36),(s*.07,-.18,1.14),.055,.019,'iron_dark')
        cube('CoatTail'+str(s),(s*.10,.11,.84),(.17,.09,.29),'black')
    cube('Cravat',(0,-.187,1.27),(.028,.018,.10),'iron_dark',.004)
    for z in (1.07,1.14,1.21):
        ellipsoid('VestButton'+str(z),(0,-.176,z),(.012,.01,.012),'gold',6,4)
    disc('TopHatBrim',(0,0,1.72),.205,.038,'black',normal=(0,0,1))
    beam('TopHatCrown',(0,0,1.73),(0,0,1.99),.128,'black',r2=.137,vertices=12)
    beam('TopHatBlueBand',(0,0,1.745),(0,0,1.80),.132,'team',vertices=12)
    beam('WalkingCane',(.29,-.14,.06),(.29,-.14,.94),.018,'wood_dark')
    ellipsoid('CaneGoldHandle',(.29,-.14,.96),(.038,.033,.026),'gold',10,6)


def horse(prefix='Horse',x=0,y=0,z=0,scale=1,camel=False):
    first=len(PARTS)
    coat='horse' if not camel else 'horse_light'
    ellipsoid(prefix+'_Body',(0,.04,1.10),(.32,.68,.38),coat,16,10)
    ellipsoid(prefix+'_Rump',(0,.43,1.12),(.31,.33,.32),coat,12,8)
    ellipsoid(prefix+'_Chest',(0,-.44,1.14),(.28,.29,.34),coat,12,8)
    if camel:
        ellipsoid(prefix+'_Hump',(0,.12,1.48),(.26,.35,.30),coat,12,8)
        beam(prefix+'_LowerNeck',(0,-.48,1.19),(0,-.84,1.56),.17,coat,r2=.13,vertices=10)
        beam(prefix+'_UpperNeck',(0,-.84,1.56),(0,-.95,2.01),.13,coat,r2=.10,vertices=10)
        ellipsoid(prefix+'_Head',(0,-1.03,2.06),(.15,.23,.15),coat,12,8)
        muzzle=(0,-1.23,2.02)
    else:
        ringform(prefix+'_Neck',[(0,-.43,1.08,.245,.22),(0,-.60,1.43,.18,.21),
            (0,-.74,1.74,.12,.16)],coat,10)
        ellipsoid(prefix+'_Head',(0,-.83,1.76),(.155,.255,.19),coat,12,8)
        muzzle=(0,-1.045,1.65)
    ellipsoid(prefix+'_Muzzle',muzzle,(.133,.175,.112),'horse_light',12,8)
    for side in (-1,1):
        hz=2.06 if camel else 1.79;hy=-1.03 if camel else -.86
        ellipsoid(prefix+'_Eye'+str(side),(side*.144,hy,hz+.034),(.019,.028,.021),'black',8,6)
        ellipsoid(prefix+'_EyeGlint'+str(side),(side*.158,hy-.008,hz+.039),(.006,.009,.006),'canvas',6,4)
        ellipsoid(prefix+'_Nostril'+str(side),(side*.11,muzzle[1]-.10,muzzle[2]+.02),(.018,.012,.013),'black',8,6)
        beam(prefix+'_Ear'+str(side),(side*.095,hy+.09,hz+.10),
            (side*.14,hy+.12,hz+(.24 if camel else .31)),.06,coat,r2=.012)
        for fore in (-1,1):
            yy=fore*.43; xx=side*.23
            knee=(xx,yy+(.05 if fore>0 else -.04),.53)
            hoof=(xx+.015*side,yy+(.14 if fore>0 else -.09),.075)
            beam(prefix+f'_UpperLeg{side}_{fore}',(xx,yy,1.08),knee,.10,coat,r2=.067)
            ellipsoid(prefix+f'_Knee{side}_{fore}',knee,(.075,.09,.083),coat,8,6)
            beam(prefix+f'_LowerLeg{side}_{fore}',knee,hoof,.053,coat,r2=.037)
            cube(prefix+f'_Hoof{side}_{fore}',(hoof[0],hoof[1]-.02,.055),(.12,.17,.11),'hoof',.02)
    tube(prefix+'_Tail',[(0,.65,1.20),(0,.86,1.00),(.025,.91,.60),(.03,.94,.46)],.045,'black')
    if not camel:
        for i in range(7):
            t=i/6
            ellipsoid(prefix+f'_Mane{i}',(0,-.28-.39*t,1.32+.52*t),(.055,.105,.15),'black',8,6)
    # Bridle side straps and a red nose band make the original black mount legible.
    for side in (-1,1):
        tube(prefix+'_Bridle'+str(side),[(side*.15,muzzle[1]-.04,muzzle[2]),
            (side*.16,hy,hz+.08),(side*.12,hy+.13,hz+.16)],.016,'red')
    beam(prefix+'_NoseBand',(-.127,muzzle[1]-.07,muzzle[2]+.03),(.127,muzzle[1]-.07,muzzle[2]+.03),.018,'red')
    for o in PARTS[first:]:
        o.location=Vector((x,y,z))+o.location*scale
        o.scale*=scale
    return first


def cavalry():
    horse()
    ellipsoid('BlueSaddlecloth',(0,.06,1.40),(.37,.40,.10),'team',12,6)
    cube('LeatherSaddle',(0,.07,1.49),(.35,.37,.075),'leather')
    # Rider proportions match the standing figures; seated legs straddle the mount.
    body('CavalryRider','team',arms=[((-.21,0,1.31),(-.29,-.20,1.16),(-.14,-.38,1.13)),
        ((.21,0,1.31),(.34,-.03,1.52),(.42,-.06,1.70))],seated=True,y=.02,z=.72)
    for obj in PARTS:
        if obj.name.startswith('CavalryRider_') and any(part in obj.name for part in ('_UpperArm','_Forearm')):
            colorize(obj,'team')
    head('CavalryRider',y=.02,base=2.15,hair=True)
    cube('CyanNeckerchief',(0,-.132,2.06),(.13,.035,.14),'cyan')
    disc('CavalryHatBrim',(0,.02,2.40),.20,.035,'black',normal=(0,0,1))
    beam('CavalryHatCrown',(0,.02,2.405),(0,.02,2.56),.12,'team',vertices=10)
    beam('CavalryHatBand',(0,.02,2.41),(0,.02,2.45),.123,'cyan',vertices=10)
    tube('ReinsLeft',[(-.13,-1.07,1.70),(-.17,-.55,1.61),(-.14,-.36,1.85)],.012,'leather')
    tube('ReinsRight',[(.13,-1.07,1.70),(.17,-.55,1.61),(-.14,-.36,1.85)],.012,'leather')
    beam('SabreGrip',(.42,-.04,2.35),(.42,-.04,2.49),.026,'black')
    cube('SabreGuard',(.42,-.04,2.48),(.15,.05,.028),'gold')
    tube('RaisedSabre',[(.42,-.04,2.49),(.46,-.04,2.74),(.55,-.04,2.96)],.022,'iron_light')
    for side in (-1,1):
        tube('Stirrup'+str(side),[(side*.32,.08,1.41),(side*.37,.04,1.09),(side*.24,-.07,1.09)],.015,'iron')


def settlers():
    for y in (-.68,.68):
        beam('WagonAxle'+str(y),(-.85,y,.38),(.85,y,.38),.052,'iron_dark')
        for side in (-1,1): wheel('WagonWheel'+str(side)+str(y),side*.72,y,.38,.38)
    for i in range(7):
        cube('WagonFloorPlank'+str(i),(-.51+i*.17,0,.60),(.165,1.85,.10),'wood')
    for side in (-1,1):
        for row in range(3):
            cube('SideBoard'+str(side)+str(row),(side*.59,0,.72+row*.115),(.075,1.86,.107),'wood_light')
        for y in (-.87,0,.87):
            cube('SideBrace'+str(side)+str(y),(side*.635,y,.82),(.04,.075,.49),'wood_dark')
    for y in (-.91,.91):
        cube('Tailgate'+str(y),(0,y,.77),(1.2,.075,.29),'wood')
    # Open, double-sided arched canvas, with actual thickness and visible interior.
    steps=12;ys=[-.94,-.70,-.35,0,.35,.70,.94];verts=[]
    for inner in (False,True):
        for y in ys:
            for i in range(steps+1):
                a=i*math.pi/steps
                rx=.655-(.022 if inner else 0)
                rz=.61-(.022 if inner else 0)
                ripple=.008*math.cos(y*18)*math.sin(a)
                verts.append((rx*math.cos(a),y,1.02+rz*math.sin(a)+ripple))
    n=(steps+1)*len(ys);faces=[]
    for j in range(len(ys)-1):
        for i in range(steps):
            a=j*(steps+1)+i
            faces.append((a,a+steps+1,a+steps+2,a+1))
            faces.append((n+a+1,n+a+steps+2,n+a+steps+1,n+a))
    for row in (0,len(ys)-1):
        for i in range(steps):
            a=row*(steps+1)+i;faces.append((a,a+1,n+a+1,n+a))
    for i in (0,steps):
        for j in range(len(ys)-1):
            a=j*(steps+1)+i;faces.append((a,n+a,n+a+steps+1,a+steps+1))
    mesh('IvoryCanvasCanopy',verts,faces,'canvas')
    for y in (-.945,-.35,.35,.945):
        tube('CanvasHoop'+str(y),[(.66*math.cos(i*math.pi/12),y,1.02+.615*math.sin(i*math.pi/12)) for i in range(13)],.018,'canvas_shadow')
    for side in (-1,1):
        for y in (-.7,0,.7):
            tube('CanvasLashing'+str(side)+str(y),[(side*.65,y,1.025),(side*.65,y,.91),(side*.60,y,.86)],.012,'rope')
    cube('RearBench',(0,.60,.81),(1.04,.23,.11),'wood_dark')
    cube('TravelChest',(0,.44,.99),(.57,.45,.29),'wood_dark')
    for x in (-.18,.18):cube('ChestBand'+str(x),(x,.44,1.143),(.04,.46,.017),'iron_dark')
    beam('WagonDrawbar',(0,-.83,.48),(0,-1.65,.43),.055,'wood')
    cube('TeamTravelCloth',(0,-.953,.82),(.42,.018,.18),'team')


def catapult():
    for x in (-.50,.50):
        cube('LongitudinalFrame'+str(x),(x,0,.48),(.15,1.62,.17),'iron')
    for y in (-.63,.63):
        cube('FrameCrossMember'+str(y),(0,y,.50),(1.16,.16,.15),'iron')
        beam('CatapultAxle'+str(y),(-.82,y,.29),(.82,y,.29),.055,'iron_dark')
        for x in (-.69,.69):wheel('CatapultWheel'+str(x)+str(y),x,y,.29,.29,'iron')
    for side in (-1,1):
        strap('AFrameFront'+str(side),(side*.43,-.61,.55),(side*.43,.01,1.26),.11,.12,'iron')
        strap('AFrameRear'+str(side),(side*.43,.60,.55),(side*.43,.01,1.26),.11,.12,'iron')
    beam('TorsionAxle',(-.57,0,.75),(.57,0,.75),.092,'wood_dark',vertices=12)
    for x in (-.30,-.20,-.10,0,.10,.20,.30):
        disc('TorsionCord'+str(x),(x,0,.75),.12,.05,'rope',normal=(1,0,0),sides=10)
    cube('StopCrossbar',(0,0,1.23),(1.02,.16,.16),'wood_dark')
    strap('ThrowingArm',(0,-.40,.67),(0,.41,1.69),.15,.14,'wood_dark')
    # Raised bowl with a stone and dark red lining recalls catapult.png.
    ellipsoid('SpoonBowl',(0,.43,1.69),(.225,.23,.09),'red',12,6)
    ellipsoid('Projectile',(0,.43,1.76),(.15,.15,.13),'stone',10,6)
    cube('WinchBlock',(0,-.61,.67),(.35,.16,.13),'wood_dark')
    tube('WinchRope',[(0,-.61,.74),(0,-.20,1.02),(0,.20,1.43)],.015,'rope')
    for side in (-1,1):
        cube('TeamFrameMark'+str(side),(side*.586,-.21,.49),(.018,.19,.10),'team',.003)


def chariot():
    # Frontal bowman and rectangular grey rail are the identifying sprite shapes.
    cube('ChariotPlatform',(0,.45,.44),(1.18,.94,.13),'wood')
    beam('ChariotAxle',(-.85,.53,.45),(.85,.53,.45),.055,'iron_dark')
    for side in (-1,1):
        wheel('ChariotWheel'+str(side),side*.72,.53,.45,.45)
        cube('SideGuard'+str(side),(side*.56,.45,.77),(.07,.90,.48),'wood_dark')
        beam('ReinRail'+str(side),(side*.54,.06,1.0),(side*.54,.84,1.0),.035,'gold')
    cube('GreyFrontPanel',(0,.01,.77),(1.19,.10,.48),'iron')
    for x in (-.36,0,.36):cube('FrontDarkInset'+str(x),(x,-.047,.75),(.14,.012,.13),'black',.006)
    cube('FrontUpperRail',(0,-.01,1.02),(1.20,.13,.06),'iron_light')
    body('Charioteer','leather',arms=[((-.21,0,1.31),(-.31,-.14,1.22),(-.39,-.31,1.32)),
          ((.21,0,1.31),(.34,-.11,1.43),(.43,-.24,1.55))],y=.46,z=.48,boots=False,torso_color='skin')
    head('Charioteer',y=.46,base=1.91,hair=True,beard=True)
    # Bronze headband, bare chest front, and the raised curved bow in the original.
    ringform('CharioteerWaistWrap',[(0,.46,1.27,.20,.14),(0,.46,1.44,.166,.137)],'leather')
    ringform('CharioteerHeadband',[(0,.46,2.10,.132,.115),(0,.46,2.145,.128,.112)],'bronze')
    tube('RaisedBow',[(.46,.17,1.70),(.65,.17,1.79),(.74,.17,2.04),(.65,.17,2.32),(.46,.17,2.42)],.025,'wood_dark')
    beam('Bowstring',(.46,.17,1.70),(.46,.17,2.42),.006,'rope',vertices=6)
    cube('TeamFrontCloth',(0,-.06,.53),(.47,.02,.15),'team')
    horse('ChariotHorse',x=0,y=-1.68,scale=.88)
    for side in (-1,1):
        beam('HarnessShaft'+str(side),(side*.47,.11,.58),(side*.47,-1.85,.77),.036,'wood')
        tube('DriverReins'+str(side),[(side*.13,-2.62,1.50),(side*.46,-1.4,1.13),(-.39,.15,1.80)],.011,'leather')
    beam('Yoke',(-.48,-1.63,.91),(.48,-1.63,.91),.045,'wood_dark')


def caravan():
    horse('Camel',camel=True)
    # White hooded rider and cloth are conspicuous in caravan.png.
    ellipsoid('SaddleBlanket',(0,.10,1.49),(.40,.48,.13),'canvas_shadow',12,6)
    ringform('WhiteTravelRobe',[(0,.10,1.30,.37,.37),(0,.10,1.69,.33,.36),
        (0,.10,2.00,.20,.16),(0,.10,2.07,.12,.11)],'canvas',10)
    for side in (-1,1):
        cube('SidePack'+str(side),(side*.38,.30,1.21),(.25,.47,.38),'canvas_shadow',.045)
        strap('PackRope'+str(side),(side*.49,.10,1.07),(side*.49,.48,1.36),.033,.025,'rope')
        cube('CaravanBoot'+str(side),(side*.33,-.06,1.02),(.12,.24,.14),'leather')
    head('Caravaneer',y=.1,base=2.05,hair=False)
    ringform('WhiteHood',[(0,.14,2.12,.145,.125),(0,.14,2.29,.158,.134),
        (0,.14,2.38,.10,.095)],'canvas_light',10)
    # Front stays open around the face. The headscarf is a separate narrow wrap.
    for s in (-1,1):cube('HoodSideFold'+str(s),(s*.116,-.002,2.20),(.045,.045,.22),'canvas')
    cube('RedFaceScarf',(0,-.02,2.115),(.20,.025,.067),'red')
    beam('RobeSleeve',(-.18,.10,1.99),(-.25,-.20,1.85),.09,'canvas',r2=.065)
    ellipsoid('ReinHand',(-.24,-.26,1.84),(.05,.06,.05),'skin_light',8,6)
    tube('CamelReins',[(-.14,-1.27,2.04),(-.20,-.65,1.70),(-.24,-.26,1.84)],.012,'red')
    cube('TeamSaddleMark',(.518,.30,1.26),(.018,.14,.13),'team',.003)


def trireme():
    # Low brown open galley and bare mast: deliberately no invented white sail.
    stations=[(-3.9,.05,.80),(-3.25,.62,.75),(-2.1,.88,.69),
              (0,1.0,.67),(2.0,.86,.72),(3.1,.50,.92),(3.65,.045,1.40)]
    verts=[]
    for y,width,rail in stations:
        verts += [(-width,y,rail),(-width*.94,y,.20),(-width*.35,y,-.37),
                  (width*.35,y,-.37),(width*.94,y,.20),(width,y,rail)]
    faces=[]
    for j in range(len(stations)-1):
        for i in range(5):
            a=j*6+i;faces.append((a,a+6,a+7,a+1))
    faces += [tuple(range(5,-1,-1)),tuple((len(stations)-1)*6+i for i in range(6))]
    mesh('GalleyHull',verts,faces,'wood')
    # Interior follows the hull instead of using a solid rectangular boat block.
    for j,(y,w,rail) in enumerate(stations[1:-1]):
        for side in (-1,1):
            tube('HullRib'+str(j)+str(side),[(0,y,-.22),(side*w*.82,y,.15),(side*w*.94,y,rail-.04)],.045,'wood_dark')
    for i in range(9):
        xx=-.72+i*.18
        cube('DeckPlank'+str(i),(xx,0,.19),(.17,4.90,.075),'wood_light')
    for side in (-1,1):
        tube('Gunwale'+str(side),[(side*w,y,z) for y,w,z in stations],.055,'wood_light')
        tube('WaterlineWale'+str(side),[(side*w*.94,y,.20) for y,w,z in stations],.038,'wood_dark')
        for row in range(3):
            for i in range(6):
                yy=-1.85+i*.70;zz=.34+row*.16
                start=(side*.43,yy+.17,zz+.05)
                end=(side*(2.08+row*.18),yy-.49,zz-.32)
                beam(f'Oar_{side}_{row}_{i}_Shaft',start,end,.029,'wood_light',vertices=6)
                a=Vector(end);b=a+Vector((side*.38,-.16,-.02))
                blade=cube(f'Oar_{side}_{row}_{i}_Blade',(a+b)*.5,(.10,.055,(b-a).length+.12),'wood_light',.007)
                blade.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
        for i in range(6):
            cube('Bench'+str(side)+str(i),(side*.46,-1.85+i*.70,.56),(.75,.20,.08),'wood_dark')
        cube('TeamHullStripe'+str(side),(side*1.012,0,.50),(.021,1.5,.15),'team',.004)
    beam('BareMast',(0,.8,.2),(0,.8,4.25),.095,'wood_light',r2=.052,vertices=10)
    beam('LowerMastCollar',(0,.8,.2),(0,.8,.52),.14,'wood_dark',vertices=10)
    beam('FurledYard',(-1.28,.8,3.83),(1.28,.8,3.83),.038,'wood_dark')
    for side in (-1,1):
        tube('MastStay'+str(side),[(side*.88,.8,.73),(0,.8,3.96)],.012,'rope')
    tube('Forestay',[(0,-3.15,.82),(0,.8,4.15)],.013,'rope')
    tube('SternStay',[(0,3.27,1.08),(0,.8,4.15)],.013,'rope')
    strap('BronzeRam',(0,-3.30,.10),(0,-4.45,.09),.24,.21,'bronze')
    for side in (-1,1):
        beam('SteeringOar'+str(side),(side*.42,2.50,.90),(side*1.12,3.36,-.10),.045,'wood_dark')
        blade=cube('SteeringBlade'+str(side),(side*1.13,3.40,-.12),(.25,.07,.50),'wood',.018)
        blade.rotation_euler.x=-.5


UNITS = [
    ('Settlers','settlers',0,settlers,'Поселенцы'),
    ('Militia','warrior',1,militia,'Ополчение'),
    ('Phalanx','spearman',2,phalanx,'Фаланга'),
    ('Legion','swordman',3,legion,'Легион'),
    ('Cavalry','horseman',6,cavalry,'Конница'),
    ('Chariot','chariot',10,chariot,'Колесница'),
    ('Catapult','catapult',8,catapult,'Катапульта'),
    ('Diplomat','diplomat',26,diplomat,'Дипломат'),
    ('Caravan','caravan',27,caravan,'Караван'),
    ('Trireme','trireme',16,trireme,'Трирема'),
]


def bounds(objects):
    coords=[o.matrix_world @ v.co for o in objects for v in o.data.vertices]
    lo=Vector(tuple(min(v[i] for v in coords) for i in range(3)))
    hi=Vector(tuple(max(v[i] for v in coords) for i in range(3)))
    return lo,hi


def frame_camera(camera,objects,center):
    rotation=camera.rotation_euler.to_quaternion().inverted()
    projected=[rotation @ (o.matrix_world @ v.co-center) for o in objects for v in o.data.vertices]
    camera.data.ortho_scale=max(max(abs(p.x),abs(p.y))*2 for p in projected)*1.14


def studio(objects):
    scene=bpy.context.scene
    lo,hi=bounds(objects);center=(hi+lo)/2;span=max(hi.x-lo.x,hi.y-lo.y,hi.z-lo.z)
    ground=bpy.data.materials.new('StudioCharcoal');ground.use_nodes=True
    ground.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.006,.009,.014,1)
    ground.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.94
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-.015))
    floor=bpy.context.object;floor.name='STUDIO_Ground_NotExported';floor.data.materials.append(ground)
    bpy.ops.object.camera_add(location=center+Vector((3.7,-5.7,3.0))*span)
    camera=bpy.context.object;camera.name='STUDIO_Camera';scene.camera=camera
    camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type='ORTHO';camera.data.ortho_scale=span*1.30;camera.data.lens=50
    frame_camera(camera,objects,center)
    def light(name,at,power,size,color):
        bpy.ops.object.light_add(type='AREA',location=center+Vector(at)*span)
        o=bpy.context.object;o.name=name;o.data.energy=power*span*span;o.data.shape='DISK';o.data.size=size*span
        o.data.color=color;o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
    light('STUDIO_WarmKey',(-2.2,-3.3,4.0),300,3.0,(1.0,.90,.76))
    light('STUDIO_CoolFill',(3,-1,2),140,3.0,(.72,.85,1.0))
    light('STUDIO_Rim',(-1,3,3),350,2.4,(1.0,.92,.78))
    return camera,center,span


def motion_group(unit,obj):
    name=obj.name
    if 'Wheel' in name:
        return name.split('_')[0]
    if name.startswith('Oar_'):
        return 'Oars_'+('L' if name.split('_')[1]=='-1' else 'R')
    match=re.search(r'(UpperLeg|LowerLeg|Knee|Hoof)(-?1)_(-?1)$',name)
    if match:
        return 'MountLeg_'+('L' if match[2]=='-1' else 'R')+'_'+('Front' if match[3]=='-1' else 'Rear')
    match=re.search(r'_(Thigh|Shin|Boot|SandalStrap)(-?1)$',name)
    if match:
        return 'Leg_'+('L' if match[2]=='-1' else 'R')
    if unit in ('Militia','Phalanx','Legion','Diplomat') and any(v in name for v in
        ('_Face','_Nose','_Ear','_Eye','_Brow','_Mouth','_Hair','_Beard','_Sideburn',
         'Helmet','Cheek','Crest','TopHat','Headband')):
        return 'Head'
    if unit in ('Cavalry','Chariot','Caravan'):
        prefix={'Cavalry':'CavalryRider','Chariot':'Charioteer','Caravan':'Caravaneer'}[unit]
        facial=any(name.startswith(prefix+v) for v in
            ('_Face','_Nose','_Ear','_Eye','_Brow','_Mouth','_Hair','_Beard','_Sideburn'))
        headwear=name.startswith(('CavalryHat','CharioteerHeadband','WhiteHood','HoodSideFold','RedFaceScarf'))
        if facial or headwear:return 'Head'
    return 'Body'


def export(unit,objects):
    # Rigid animation pivots survive export without a skeletal rig.
    bpy.ops.object.select_all(action='DESELECT')
    groups={}
    for obj in objects:
        copy=obj.copy();copy.data=obj.data.copy();copy.parent=None
        bpy.context.collection.objects.link(copy)
        groups.setdefault(motion_group(unit,obj),[]).append(copy)
    root=bpy.data.objects.new(unit,None);bpy.context.collection.objects.link(root)
    meshes=[];node_stats=[]
    for name,copies in groups.items():
        bpy.ops.object.select_all(action='DESELECT')
        for o in copies:o.select_set(True)
        bpy.context.view_layer.objects.active=copies[0];bpy.ops.object.join()
        joined=bpy.context.object;joined.name=name
        bpy.context.view_layer.update();lo,hi=bounds([joined]);pivot=(lo+hi)*.5
        if name=='Body':pivot=Vector((0,0,0))
        elif name=='Head':
            pivot=Vector({'Cavalry':(0,.02,2.15),'Chariot':(0,.46,1.91),
                          'Caravan':(0,.10,2.05)}.get(unit,(0,0,1.43)))
        elif 'Leg_' in name:pivot.z=hi.z-.07
        elif name.startswith('Oars_'):
            pivot=Vector((-.94 if name=='Oars_L' else .94,0,.50))
        bpy.context.scene.cursor.location=pivot;bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
        bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
        joined.parent=root;joined.data.calc_loop_triangles();meshes.append(joined)
        node_stats.append({'name':name,'pivot_blender_m':list(pivot),'triangles':len(joined.data.loop_triangles)})
    bpy.ops.object.select_all(action='DESELECT');root.select_set(True)
    for joined in meshes:joined.select_set(True)
    bpy.context.view_layer.objects.active=root
    bpy.ops.export_scene.fbx(filepath=str(OUT/(unit+'.fbx')),use_selection=True,
        object_types={'MESH','EMPTY'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_ALL',use_mesh_modifiers=True,mesh_smooth_type='FACE',
        bake_anim=False,add_leaf_bones=False,path_mode='COPY',embed_textures=True)
    bpy.ops.export_scene.gltf(filepath=str(OUT/(unit+'.glb')),export_format='GLB',
        use_selection=True,export_yup=True,export_apply=True,export_animations=False,
        export_materials='EXPORT',export_extras=True)
    stats={'triangles':sum(len(o.data.loop_triangles) for o in meshes),
           'vertices':sum(len(o.data.vertices) for o in meshes),'runtime_meshes':len(meshes),
           'material_slots':sorted({s.material.name for o in meshes for s in o.material_slots}),
           'motion_nodes':node_stats}
    for joined in meshes:bpy.data.objects.remove(joined,do_unlink=True)
    bpy.data.objects.remove(root,do_unlink=True)
    return stats


def write_manifest(records):
    # Checkpoint each finished model so a stopped render cannot lose the batch.
    manifest_path=OUT/'manifest.json'
    previous=json.loads(manifest_path.read_text())['units'] if manifest_path.exists() else []
    names={r['name'] for r in records};allowed={u[0] for u in UNITS}
    combined=[r for r in previous if r['name'] in allowed and r['name'] not in names]+records
    manifest={'schema_version':1,'generator':'Tools/Blender/generate_early_units.py',
        'blender_version':bpy.app.version_string,'metres_per_unit':1,'blender_forward':'-Y',
        'fbx_axes':{'forward':'-Z','up':'Y'},'gltf_up':'+Y','gltf_forward':'+Z',
        'rigged':False,'rigid_animation_nodes':True,'animations':[],
        'texture':'Textures/Civ1UnitPalette.png','units':combined}
    temporary=manifest_path.with_suffix('.tmp')
    temporary.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    temporary.replace(manifest_path)
    return len(combined)


def render_unit(unit,objects,preview,samples):
    scene=bpy.context.scene;camera=scene.camera
    lo,hi=bounds(objects);center=(lo+hi)*.5;span=max(hi.x-lo.x,hi.y-lo.y,hi.z-lo.z)
    scene.cycles.samples=max(1,samples)
    for suffix,position,percentage in [('',(3.7,-5.7,3.0),100),('-rear',(-3.5,5.2,3.1),60)]:
        camera.location=center+Vector(position)*span
        camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
        frame_camera(camera,objects,center)
        scene.render.resolution_percentage=percentage
        scene.render.filepath=str(preview/(unit+suffix+'.png'))
        bpy.ops.render.render(write_still=True)
    print('RENDER_COMPLETE '+unit,flush=True)


def main():
    global ROOT,OUT
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',default='.')
    parser.add_argument('--units',nargs='*')
    parser.add_argument('--render',action='store_true')
    parser.add_argument('--render-only',action='store_true',help='Render saved sources without changing models or exports')
    parser.add_argument('--render-samples',type=int,default=32)
    parser.add_argument('--replace-generated',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    ROOT=Path(args.root).resolve();OUT=ROOT/'ArtSource/Exports/Units'
    source=ROOT/'ArtSource/Blender/Units';preview=ROOT/'ArtSource/Previews/Units'
    for p in (OUT/'Textures',source,preview):p.mkdir(parents=True,exist_ok=True)
    selected=[u for u in UNITS if not args.units or u[0] in args.units]
    if args.units and len(selected)!=len(set(args.units)):raise SystemExit('Unknown unit name')
    if args.render_only:
        for unit,*_ in selected:
            bpy.ops.wm.open_mainfile(filepath=str(source/(unit+'.blend')))
            bpy.context.view_layer.update()
            objects=[o for o in bpy.data.objects[unit+'_Source'].children if o.type=='MESH']
            render_unit(unit,objects,preview,args.render_samples)
        return
    owned=[p for u in selected for p in (source/(u[0]+'.blend'),OUT/(u[0]+'.fbx'),OUT/(u[0]+'.glb'))]
    if any(p.exists() for p in owned) and not args.replace_generated:
        raise SystemExit('Refusing to overwrite: pass --replace-generated after preserving manual edits.')
    # Atlas is data, not painted art: 8x4 isolated flat-color swatches, 8 px each.
    atlas=bpy.data.images.new('GeneratedPalette',width=64,height=32,alpha=True)
    pixels=[]
    for y in range(32):
        for x in range(64):pixels.extend(rgba(P[KEYS[(y//8)*8+x//8]]))
    atlas.pixels=pixels;atlas.filepath_raw=str(OUT/'Textures/Civ1UnitPalette.png');atlas.file_format='PNG';atlas.save()
    records=[]
    for unit,sprite,civ_id,make,label in selected:
        reset(unit);bpy.context.scene.cycles.samples=max(1,args.render_samples)
        make();bpy.context.view_layer.update()
        objects=list(PARTS)
        # Explicit ground pivot, no display stand or ground in the model.
        lo,hi=bounds(objects)
        if unit!='Trireme' and abs(lo.z)>.001:
            for obj in objects:obj.location.z-=lo.z
        bpy.context.view_layer.update();lo,hi=bounds(objects)
        stats=export(unit,objects)
        root=bpy.data.objects.new(unit+'_Source',None);bpy.context.collection.objects.link(root)
        root['civ1_sprite']='references/civ1-original/sprites/units/'+sprite+'.png'
        root['civ1_type_id']=civ_id;root['forward']='-Y';root['units']='metres'
        for obj in objects:obj.parent=root
        camera,center,span=studio(objects)
        ref=bpy.data.images.load(str(ROOT/root['civ1_sprite']));ref.pack()
        ref.name=unit+'_Original2D'
        reference=bpy.data.objects.new('REFERENCE_OriginalSprite_NotExported',None)
        bpy.context.collection.objects.link(reference);reference.empty_display_type='IMAGE';reference.data=ref
        reference.empty_display_size=1;reference.location=(-span,0,span*.5);reference.hide_render=True
        bpy.ops.object.select_all(action='DESELECT');root.select_set(True);bpy.context.view_layer.objects.active=root
        # Camera view opens directly in Blender with material previews available.
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=='VIEW_3D':
                    area.spaces.active.region_3d.view_perspective='CAMERA'
                    area.spaces.active.shading.type='MATERIAL'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(source/(unit+'.blend')),compress=True)
        if args.render:
            render_unit(unit,objects,preview,args.render_samples)
        record={'name':unit,'label_ru':label,'civ1_type_id':civ_id,'sprite':root['civ1_sprite'],
            'pivot':'waterline' if unit=='Trireme' else 'ground',
            'source':str((source/(unit+'.blend')).relative_to(ROOT)),
            'fbx':str((OUT/(unit+'.fbx')).relative_to(ROOT)),'glb':str((OUT/(unit+'.glb')).relative_to(ROOT)),
            'bounds_blender_m':{'min':list(lo),'max':list(hi)},'authored_parts':len(objects),**stats}
        record['sha256']={ext:hashlib.sha256((OUT/(unit+'.'+ext)).read_bytes()).hexdigest() for ext in ('fbx','glb')}
        records.append(record)
        total=write_manifest(records)
        print('UNIT_COMPLETE '+json.dumps(record,ensure_ascii=False),flush=True)
    print('EARLY_UNITS_COMPLETE',total,flush=True)


if __name__=='__main__':main()
