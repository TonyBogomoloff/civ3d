"""Build the Civ I inspired environment library with Blender 4.5+.

Run with blender --background --python Tools/Blender/generate_environment.py --
Sources and exports are protected unless --replace-generated is supplied.
Only this script's Environment directories are written. No Unity project edits.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import shutil
import sys

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ArtSource/Blender/Environment"
EXPORT = ROOT / "ArtSource/Exports/Environment"
UPSTREAM = ROOT / ".tooling/kenney-nature"
VENDOR = SOURCE / "Source/Kenney"
PALETTE = {
    "forest": "248000", "forest_light": "189018", "forest_dark": "205800",
    "land": "709030", "grass": "6CA444", "hill": "587020", "hill_light": "84B854",
    "rock": "88888C", "rock_dark": "4C4C4C", "rock_light": "A4A4A4",
    "crest": "E8E8E8", "bark": "8C5828", "wood": "A87840",
    "wall": "D0C49C", "wall_light": "ECE8A8", "roof": "8C5828",
    "roof_dark": "704020", "door": "382C20", "ocean": "5448A0",
    "water_light": "5860C0", "sand": "D0D888",
}
IMPORTED = {
    "tree_oak": "tree_oak", "tree_pine": "tree_pineTallA_detailed",
    "tree_birch": "tree_detailed", "rock_large": "stone_largeD",
    "rock_small": "stone_smallA", "bush": "plant_bush",
}
NAMES = [*IMPORTED, "house_a", "house_b", "house_c", "settlement_center",
         "warehouse", "fence", "mountain_ridge", "hill_cluster"]
MATERIALS = {}
ASSETS = {}


def linear(v):
    return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4


def material(name, color):
    rgb = tuple(linear(int(color[i:i+2], 16) / 255) for i in (0, 2, 4))
    m = bpy.data.materials.new("Env_" + name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = .95
    bsdf.inputs["Metallic"].default_value = 0
    bsdf.inputs["Specular IOR Level"].default_value = .1
    m["srgb_hex"] = "#" + color
    return m


def mesh(name, verts, faces, mats, indices=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    for k in mats:
        data.materials.append(MATERIALS[k])
    if indices:
        for p, idx in zip(data.polygons, indices):
            p.material_index = idx
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    return obj


def box(name, pos, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(MATERIALS[mat])
    return obj


def cylinder(name, pos, radius, depth, mat, vertices=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius,
                                      depth=depth, location=pos)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(MATERIALS[mat])
    return obj


def asset(name, objects):
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root["asset_name"] = name
    root["units"] = "meters"
    for obj in objects:
        obj.parent = root
    ASSETS[name] = (root, objects)
    return root


def import_kenney(name, original):
    verts, faces, face_mats = [], [], []
    current = ""
    for l in (VENDOR / (original + ".obj")).read_text().splitlines():
        if l.startswith("v "):
            x, y, z = map(float, l[2:].split())
            verts.append((x, -z, y))
        elif l.startswith("usemtl "):
            current = l.split()[1].lower()
        elif l.startswith("f "):
            faces.append(tuple(int(v.split("/")[0]) - 1 for v in l.split()[1:]))
            face_mats.append(current)
    lo = [min(v[a] for v in verts) for a in range(3)]
    hi = [max(v[a] for v in verts) for a in range(3)]
    height = hi[2] - lo[2]
    if name.startswith("tree"):
        target = {"tree_oak": 6.4, "tree_pine": 7.6, "tree_birch": 7.0}[name]
        scale = target / height
    else:
        target = {"rock_large": 3.4, "rock_small": 1.25, "bush": 1.9}[name]
        scale = target / max(hi[a] - lo[a] for a in (0, 1))
    verts = [((v[0] - (lo[0]+hi[0])/2)*scale,
              (v[1] - (lo[1]+hi[1])/2)*scale, (v[2]-lo[2])*scale) for v in verts]
    mats = ["forest", "forest_light", "forest_dark", "bark", "crest",
            "rock", "rock_dark", "rock_light"]
    rng = random.Random(name)
    indices = []
    for f, m in zip(faces, face_mats):
        if "wood" in m:
            indices.append(4 if name == "tree_birch" else 3)
        elif name.startswith("rock"):
            z = sum(verts[i][2] for i in f)/len(f)
            indices.append(7 if z > target*.38 else (5 if rng.random()>.25 else 6))
        else:
            indices.append(rng.choices([0, 1, 2], [6, 2, 2])[0])
    obj = mesh(name + "_mesh", verts, faces, mats, indices)
    return asset(name, [obj])


def roof(name, width, depth, wall_h, peak, mat="roof"):
    w, d = width/2+.24, depth/2+.24
    verts = [(-w,-d,wall_h),(w,-d,wall_h),(w,d,wall_h),(-w,d,wall_h),
             (0,-d,peak),(0,d,peak)]
    return mesh(name, verts, [(0,1,4),(3,5,2),(0,4,5,3),(4,1,2,5),(0,3,2,1)],
                [mat,"roof_dark"], [0,0,0,1,1])


def house(name, width=4.8, depth=3.8, wall_h=2.5, peak=3.9, variant=0):
    objects = [box(name+"_plinth",(0,0,.13),(width+.15,depth+.15,.26),"rock_dark"),
               box(name+"_walls",(0,0,wall_h/2),(width,depth,wall_h),
                   "wall_light" if variant==1 else "wall"),
               roof(name+"_roof",width,depth,wall_h,peak)]
    # Opaque recessed door and shutters: exterior-only buildings at human scale.
    objects += [box(name+"_door",(0,-depth/2-.012,1.04),(1.05,.05,2.08),"door"),
                box(name+"_lintel",(0,-depth/2-.05,2.15),(1.34,.16,.15),"bark"),
                box(name+"_step",(0,-depth/2-.33,.12),(1.38,.68,.24),"rock")]
    for x in (-width*.31,width*.31):
        objects.append(box(name+"_shutter",(x,-depth/2-.025,1.5),(.68,.08,.82),"bark"))
        objects.append(box(name+"_sill",(x,-depth/2-.10,1.05),(.83,.23,.12),"wood"))
    for x in (-width/2-.01,width/2+.01):
        objects.append(box(name+"_side_shutter",(x,0,1.5),(.06,.68,.82),"bark"))
    if variant == 1:
        objects.append(box(name+"_chimney",(width*.3,depth*.23,peak-.23),(.5,.5,1.25),"rock"))
    if variant == 2:
        for x in (-width*.42,width*.42):
            objects.append(box(name+"_porch_post",(x,-depth/2-1.1,1.05),(.16,.16,2.1),"bark"))
        objects.append(box(name+"_porch_roof",(0,-depth/2-.65,2.17),(width,.0+1.6,.15),"roof_dark"))
    return asset(name,objects)


def settlement():
    house("settlement_center",5.6,4.4,2.8,4.5,1)
    root, objects = ASSETS["settlement_center"]
    # Small meeting porch; doorway remains unobstructed.
    for x in (-1.9,1.9):
        p=box("meeting_porch_post",(x,-3.3,1.25),(.22,.22,2.5),"wall_light")
        p.parent=root;objects.append(p)
    p=box("meeting_porch_cover",(0,-2.85,2.58),(4.5,1.8,.22),"roof")
    p.parent=root;objects.append(p)


def fence():
    objs=[]
    for x in (-2,0,2):
        objs.append(box("fence_post",(x,0,.7),(.2,.2,1.4),"bark"))
    for h in (.48,1.06):
        objs.append(box("fence_rail",(0,-.015,h),(4.2,.15,.13),"wood"))
    asset("fence",objs)


def terrain(name, mountain):
    n=21 if mountain else 17
    extent=10.5
    verts=[]
    for j in range(n):
        y=-extent+2*extent*j/(n-1)
        for i in range(n):
            x=-extent+2*extent*i/(n-1)
            if mountain:
                u=.78*x+.62*y;v=-.62*x+.78*y
                ridge=max(0,1-abs(v)/5.5)
                peaks=3.8+4.0*math.exp(-((u+2.6)/2.8)**2)+2.8*math.exp(-((u-4.8)/2.1)**2)
                h=ridge**1.25*peaks+.32*math.sin(x*1.3+y*.7)*ridge
            else:
                h=3.6*math.exp(-((x+3.0)**2/33+(y+1.8)**2/48))
                h+=2.6*math.exp(-((x-4)**2/23+(y-4)**2/30))
            edge=max(0,min(1,(extent-abs(x))/2,(extent-abs(y))/2))
            verts.append((x,y,max(0,h*edge)))
    faces=[]
    indices=[]
    rng=random.Random(name)
    for j in range(n-1):
        for i in range(n-1):
            a=j*n+i;b=a+1;c=a+n;d=c+1
            pair=[(a,b,d),(a,d,c)] if (i+j)%2 else [(a,b,c),(b,d,c)]
            for f in pair:
                # The ground belongs to the terrain system: omit flat padding
                # that would overlap its surface and cause z-fighting.
                if max(verts[k][2] for k in f)<.0001:continue
                faces.append(f)
                z=sum(verts[k][2] for k in f)/3
                normal=(Vector(verts[f[1]])-Vector(verts[f[0]])).cross(Vector(verts[f[2]])-Vector(verts[f[0]])).normalized()
                if mountain:
                    idx=4 if z<.8 else (3 if z>5.2 else (2 if normal.x<-.2 else (1 if normal.x>.35 else 0)))
                else:
                    idx=1 if z>2.15 else (2 if z>.65 else 0)
                indices.append(idx)
    mats=["rock","rock_dark","rock_light","crest","hill"] if mountain else ["hill","hill_light","grass"]
    obj=mesh(name+"_mesh",verts,faces,mats,indices)
    if not mountain:
        for p in obj.data.polygons:p.use_smooth=True
    return asset(name,[obj])


def dimensions(objects):
    pts=[obj.matrix_world @ Vector(v) for obj in objects for v in obj.bound_box]
    return [round(max(v[a] for v in pts)-min(v[a] for v in pts),4) for a in range(3)]


def export_asset(name):
    root,objects=ASSETS[name]
    # Keep one mesh and at most three materials per prop (four for the ridge).
    if name.startswith("tree") or name == "bush":
        allowed=["forest","forest_light","crest" if name=="tree_birch" else "bark"]
        replacement={"forest_dark":"forest"}
    elif name.startswith("rock"):
        allowed=["rock","rock_dark","rock_light"];replacement={}
    elif name in ("mountain_ridge","hill_cluster"):
        allowed=["rock","rock_dark","crest","hill"] if name=="mountain_ridge" else ["hill","hill_light","grass"]
        replacement={"rock_light":"rock"}
    elif name=="fence":
        allowed=["bark","wood"];replacement={}
    else:
        allowed=["wall","roof","door"]
        replacement={"wall_light":"wall","rock":"door","rock_dark":"door",
                     "bark":"roof","wood":"roof","roof_dark":"roof"}
    for obj in objects:
        keys=[]
        for poly in obj.data.polygons:
            key=obj.data.materials[poly.material_index].name.removeprefix("Env_")
            key=replacement.get(key,key)
            keys.append(allowed.index(key))
        obj.data.materials.clear()
        for key in allowed:obj.data.materials.append(MATERIALS[key])
        for poly,key in zip(obj.data.polygons,keys):poly.material_index=key
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:obj.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    if len(objects)>1:bpy.ops.object.join()
    merged=bpy.context.object
    merged.name=name+"_mesh"
    # Joining keeps the active object's transform: bake its translation into mesh.
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    merged.parent=root
    ASSETS[name]=(root,[merged]);objects=[merged]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in [root,*objects]:obj.select_set(True)
    bpy.context.view_layer.objects.active=root
    bpy.context.view_layer.update()
    bounds=dimensions(objects)
    assert all(v>0 for v in bounds), (name,bounds)
    for obj in objects:
        assert all(abs(v-1)<1e-6 for v in obj.scale), (name,"unapplied scale")
        assert len(obj.data.materials)>0, (name,"no materials")
    bpy.ops.export_scene.fbx(filepath=str(EXPORT/(name+".fbx")),use_selection=True,
        object_types={"MESH","EMPTY"}, axis_forward="-Z",axis_up="Y",
        apply_unit_scale=True,global_scale=1,apply_scale_options="FBX_SCALE_UNITS",
        bake_anim=False,add_leaf_bones=False,mesh_smooth_type="FACE",path_mode="AUTO")
    source_scene=bpy.data.scenes.new(name)
    source_scene.unit_settings.system="METRIC"
    for obj in [root,*objects]:source_scene.collection.objects.link(obj)
    bpy.data.libraries.write(str(SOURCE/(name+".blend")),{source_scene},fake_user=True)
    bpy.data.scenes.remove(source_scene)
    triangles=sum(len(p.vertices)-2 for obj in objects for p in obj.data.polygons)
    return {"name":name,"dimensions_blender_xyz_m":bounds,"triangles":triangles,
            "parts":len(objects),"fbx":str((EXPORT/(name+".fbx")).relative_to(ROOT)),
            "blend":str((SOURCE/(name+".blend")).relative_to(ROOT)),
            "materials":sorted({m.name for o in objects for m in o.data.materials}),
            "origin":"Kenney Nature Kit 2.1; recolored and scaled" if name in IMPORTED else "Original procedural geometry",
            "upstream_model":IMPORTED.get(name)}


def instance(name,pos,scale=1,rotation=0):
    root,objects=ASSETS[name]
    copy_root=bpy.data.objects.new(name+"_instance",None)
    bpy.context.collection.objects.link(copy_root)
    copy_root.location=pos;copy_root.scale=(scale,)*3;copy_root.rotation_euler[2]=rotation
    for obj in objects:
        copy=obj.copy();copy.data=obj.data
        bpy.context.collection.objects.link(copy);copy.parent=copy_root
        copy.matrix_basis=obj.matrix_basis.copy()
    return copy_root


def text(label,pos,size=.5):
    data=bpy.data.curves.new("label","FONT");data.body=label;data.size=size
    data.align_x="CENTER";data.materials.append(MATERIALS["crest"])
    font=Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    if font.exists():
        loaded=bpy.data.fonts.get("DejaVuSans") or bpy.data.fonts.load(str(font))
        data.font=loaded
    obj=bpy.data.objects.new("label",data);bpy.context.collection.objects.link(obj)
    obj.location=pos


def preview_scene():
    # Asset originals stay at origin for exports, in a hidden source collection.
    source_collection=bpy.data.collections.new("Source assets (origin grounded)")
    bpy.context.scene.collection.children.link(source_collection)
    for root,objs in ASSETS.values():
        for obj in [root,*objs]:
            for c in list(obj.users_collection):c.objects.unlink(obj)
            source_collection.objects.link(obj)
    source_collection.hide_render=True
    source_collection.hide_viewport=True
    scene=bpy.context.scene
    scene.render.engine="CYCLES"
    scene.cycles.samples=8
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=3
    scene.cycles.diffuse_bounces=2
    scene.cycles.glossy_bounces=0
    scene.cycles.transmission_bounces=0
    scene.render.resolution_x=1120;scene.render.resolution_y=840
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="Standard"
    if scene.world is None:scene.world=bpy.data.worlds.new("Environment world")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.24,.27,.31,1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value=.7
    MATERIALS["backdrop"]=material("backdrop","252A30")
    box("display_base",(0,0,-.22),(79,56,.4),"backdrop")
    # Six adjacent cells, continuous ground, no raised tile bases.
    box("green_ground",(0,4,-.08),(72,32,.16),"land")
    box("sea",(0,-14,-.07),(72,4,.12),"ocean")
    box("coastal_band",(0,-11.65,-.04),(72,.7,.08),"sand")
    rng=random.Random(1991)
    for ix in range(7):
        for iy in range(6):
            x=-31+ix*3.1+rng.uniform(-.6,.6)
            y=-7+iy*3.2+rng.uniform(-.6,.6)
            name=rng.choices(["tree_oak","tree_birch","tree_pine"],[6,2,2])[0]
            instance(name,(x,y,0),rng.uniform(.8,1.08),rng.uniform(0,math.tau))
    for i in range(12):
        instance("bush",(-32+rng.random()*19,-8+rng.random()*18,0),rng.uniform(.6,.9))
    instance("mountain_ridge",(24,7,.025))
    instance("hill_cluster",(0,7,.025))
    # Town on the front half of the center cell, with a 2.2 m clear main passage.
    instance("house_a",(-8.5,-5,0))
    instance("house_b",(8.5,-5,0),1,math.pi*.07)
    instance("settlement_center",(0,-3,0))
    instance("warehouse",(25,-6,0))
    for x in (20,24,28):instance("fence",(x,-9,0))
    for i in range(7):instance("rock_small",(15+rng.random()*18,-1+rng.random()*6,0),rng.uniform(.7,1.2))
    # Library silhouettes along the front; this is a Blender comparison, not a Unity frame.
    for name,x in [("tree_oak",-30),("tree_pine",-22),("tree_birch",-14),("rock_large",-6),
                   ("rock_small",0),("bush",5),("house_c",15),("fence",28)]:
        instance(name,(x,-22,0));text(name,(x,-26,.015),.58)
    text("CIV I / ENVIRONMENT STUDY",(0,25,.03),1.25)
    text("BLENDER PREVIEW  /  REAL MODEL GEOMETRY",(0,22.7,.03),.65)
    light=bpy.data.lights.new("soft_sun","SUN");light.energy=2.1;light.angle=math.radians(15)
    obj=bpy.data.objects.new("soft_sun",light);scene.collection.objects.link(obj)
    obj.rotation_euler=(math.radians(23),math.radians(-28),math.radians(-30))
    cam_data=bpy.data.cameras.new("overview");cam=bpy.data.objects.new("overview",cam_data)
    scene.collection.objects.link(cam);scene.camera=cam
    cam.location=(38,-78,105);target=Vector((0,-1,0))
    cam.rotation_euler=(target-Vector(cam.location)).to_track_quat("-Z","Y").to_euler()
    cam_data.type="ORTHO";cam_data.ortho_scale=99
    scene.render.filepath=str(SOURCE/"environment-overview.png")
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/"environment-preview.blend"))
    bpy.ops.render.render(write_still=True)


def main():
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    p=argparse.ArgumentParser();p.add_argument("--replace-generated",action="store_true")
    p.add_argument("--skip-render",action="store_true");args=p.parse_args(argv)
    existing=[p for name in NAMES for p in (SOURCE/(name+".blend"),EXPORT/(name+".fbx")) if p.exists()]
    if existing and not args.replace_generated:
        raise SystemExit("Existing assets protected; use --replace-generated deliberately")
    SOURCE.mkdir(parents=True,exist_ok=True);EXPORT.mkdir(parents=True,exist_ok=True)
    VENDOR.mkdir(parents=True,exist_ok=True)
    for original in IMPORTED.values():
        for ext in (".obj",".mtl"):
            target=VENDOR/(original+ext)
            if not target.exists():shutil.copy2(UPSTREAM/"Models/OBJ format"/(original+ext),target)
    license_path=VENDOR/"License.txt"
    if not license_path.exists():shutil.copy2(UPSTREAM/"License.txt",license_path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    bpy.context.scene.unit_settings.scale_length=1
    for k,v in PALETTE.items():MATERIALS[k]=material(k,v)
    for name,original in IMPORTED.items():import_kenney(name,original)
    house("house_a");house("house_b",4.4,3.8,2.65,4.2,1)
    house("house_c",5.0,4.0,2.45,3.8,2)
    settlement();house("warehouse",6.0,4.5,2.9,4.0,0);fence()
    terrain("mountain_ridge",True);terrain("hill_cluster",False)
    entries=[]
    for name in NAMES:
        entry=export_asset(name);entries.append(entry)
        print("READY",name,entry["dimensions_blender_xyz_m"],entry["triangles"],flush=True)
    manifest={"schema":1,"units":"meters","source_up_axis":"Z","fbx_up_axis":"Y",
              "fbx_forward_axis":"-Z","palette_srgb":{k:"#"+v for k,v in PALETTE.items()},
              "upstream":{"name":"Kenney Nature Kit 2.1","license":"CC0-1.0",
              "url":"https://kenney.nl/assets/nature-kit",
              "download":"https://opengameart.org/sites/default/files/Nature%20Kit%20%282.1%29.zip",
              "archive_sha256":"fa7974a0d342bfe63c38664ba9f8ec1a4aab8ea25f099bdc56870e33588c4d9d"},
              "assets":entries}
    for entry in entries:
        entry["fbx_sha256"]=hashlib.sha256((ROOT/entry["fbx"]).read_bytes()).hexdigest()
    (SOURCE/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    if not args.skip_render:preview_scene()
    print("ENVIRONMENT_COMPLETE",len(entries),flush=True)


if __name__=="__main__":main()
