"""Civ I terrain library. Run with Blender 4.5 in background mode.

Only ArtSource/{Blender,Exports}/Terrain is written. Never changes the game.
Blender north is -Y; FBX conversion gives Unity north +Z. One unit = one metre.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ArtSource/Blender/Terrain"
EXPORT = ROOT / "ArtSource/Exports/Terrain"
REFERENCES = ROOT / "references/civ1-original/sprites/terrain"
SIZE, HALF, N = 24.0, 12.0, 33
WATER, BED = -2.65, -6.1
STEP = SIZE / (N - 1)
# These are actual RGB values in the saved DOS sprites; no guessed biome colors.
COLORS = {
    "land": "709030", "land_mid": "6C983C", "grass": "6CA444",
    "grass_light": "6CB054", "meadow": "9CBC60", "shoot": "A4F4A4",
    "forest": "248000", "forest_light": "189018", "forest_dark": "205800",
    "hill": "587020", "hill_light": "84B854", "hill_mid": "609830",
    "bark": "8C5828", "straw": "BCB454", "sand": "D0D888",
    "sand_light": "ECE8A8", "sand_mid": "E0E098", "sand_low": "C0CC78",
    "sand_edge": "ACC46C", "rock": "88888C", "rock_dark": "4C4C4C",
    "rock_deep": "202020", "rock_light": "A4A4A4", "snow": "E8E8E8",
    "tundra": "A8A8A8", "tundra_light": "B8B8B8", "ice_dark": "00A8A8",
    "ice": "88ECE8", "ice_bright": "0CE0E8", "ocean": "5448A0",
    "ocean_mid": "544CA8", "ocean_light": "5454B4", "water": "5860C0",
    "water_mid": "606CC8", "water_light": "647CD4", "shallows": "6C8CE0",
    "pool_light": "749CEC",
}
BASES = ["desert", "plains", "grassland", "forest", "hills", "mountains",
         "tundra", "arctic", "swamp", "jungle", "ocean"]
LABELS = ["Пустыня", "Равнины", "Луга", "Лес", "Холмы", "Горы",
          "Тундра", "Арктика", "Болото", "Джунгли", "Океан", "Река"]
DIRECTIONS = [(0, -1), (1, 0), (0, 1), (-1, 0)]
MATERIALS, ASSETS, MODELS, SURFACES = {}, {}, {}, {}


def linear(v):
    return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4


def make_material(name, color, emission=False):
    rgb = tuple(linear(int(color[i:i + 2], 16) / 255) for i in (0, 2, 4))
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = 1
    bsdf.inputs["Specular IOR Level"].default_value = 0
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
        bsdf.inputs["Emission Strength"].default_value = 1
        bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    m["srgb_hex"] = "#" + color
    return m


class Geometry:
    def __init__(self):
        self.verts, self.faces, self.colors = [], [], []
        self.instances = []

    def polygon(self, points, color):
        start = len(self.verts)
        self.verts.extend(points)
        self.faces.append(tuple(range(start, start + len(points))))
        self.colors.append(color)

    def build(self, name, smooth=False):
        if not self.faces:
            return None
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        used = list(dict.fromkeys(self.colors))
        for color in used:
            mesh.materials.append(MATERIALS[color])
        indices = {k: i for i, k in enumerate(used)}
        for poly, color in zip(mesh.polygons, self.colors):
            poly.material_index = indices[color]
            poly.use_smooth = smooth
        return obj


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def edge_fade(x, y):
    return smooth(0, 3.2, HALF - max(abs(x), abs(y)))


def noise(x, y):
    return (math.sin(x * .43 + y * .21) + .55 * math.sin(y * .67 - x * .17)
            + .28 * math.cos(x * .96 + y * .79)) / 1.83


def pond(x, y):
    # Broad, connected wet hollows rather than dozens of decorative blue disks.
    return max(math.exp(-((x + 4.5) ** 2 / 19 + (y + 3) ** 2 / 48)),
               math.exp(-((x - 5) ** 2 / 16 + (y - 2) ** 2 / 36)),
               .8 * math.exp(-((x + .4) ** 2 / 46 + (y - 4.8) ** 2 / 8)))


def river_path(mask):
    points = []
    for bit, (dx, dy) in enumerate(DIRECTIONS):
        if not mask & (1 << bit):
            continue
        branch = []
        for i in range(17):
            t = i / 16
            # A straight last 3 m keeps the distance field exactly symmetric
            # at the shared edge, including the finite polyline approximation.
            bend = .8 * math.sin(math.pi * min(t / .75, 1)) ** 2 * (1 if bit % 2 else -1)
            branch.append((dx * HALF * t - dy * bend, dy * HALF * t + dx * bend))
        points.extend(zip(branch, branch[1:]))
    return points


PATHS = {mask: river_path(mask) for mask in range(16)}


def distance_segment(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = min(1, max(0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy)


def river_height(mask, x, y):
    d = min((distance_segment(x, y, a, b) for a, b in PATHS[mask]), default=math.hypot(x, y))
    return BED * (1 - smooth(2.2, 4.8, d))


def coast_height(mask, x, y, connected_water=False):
    # Four corner samples: NW=1, NE=2, SE=4, SW=8. Shared edges depend only
    # on their two shared corners, so adjacent patches have identical profiles.
    u, v = (x + HALF) / SIZE, (y + HALF) / SIZE
    c = [int(bool(mask & (1 << i))) for i in range(4)]
    wet = ((1 - u) * (1 - v) * c[0] + u * (1 - v) * c[1]
           + u * v * c[2] + (1 - u) * v * c[3])
    if mask in (5, 10):
        interior = math.sin(math.pi * u) ** 2 * math.sin(math.pi * v) ** 2
        wet += (.20 if connected_water else -.20) * interior
    return BED * smooth(.28, .72, wet)


def sample(kind, x, y, mask=0, variant=False):
    f = edge_fade(x, y)
    n = noise(x, y)
    if kind == "coast":
        return coast_height(mask, x, y, variant)
    if kind == "river":
        return river_height(mask, x, y)
    if kind == "mouth":
        # A north-facing mouth: full ocean N, standard river port S.
        angle = -mask * math.pi / 2
        a = x * math.cos(angle) - y * math.sin(angle)
        b = x * math.sin(angle) + y * math.cos(angle)
        return min(coast_height(3, a, b), river_height(5, a, b))
    if kind == "ocean":
        return BED
    if kind == "desert":
        dunes = max(0, math.cos(y * .59 + .65 * math.sin(x * .24))) ** 2
        return f * (dunes * (1.3 + .7 * math.cos(x * .2)) + .07 * (n + 1))
    if kind == "hills":
        return f * (3.4 * math.exp(-((x + 3) ** 2 / 33 + (y + 2) ** 2 / 48))
                    + 2.6 * math.exp(-((x - 4) ** 2 / 23 + (y - 4) ** 2 / 30)))
    if kind == "mountains":
        u, v = .78 * x + .62 * y, -.62 * x + .78 * y
        ridge = max(0, 1 - abs(v) / 5.5)
        peaks = 3.8 + 4.0 * math.exp(-((u + 2.6) / 2.8) ** 2) + 2.8 * math.exp(-((u - 4.8) / 2.1) ** 2)
        return max(0, f * (ridge ** 1.25 * peaks + .32 * math.sin(x * 1.3 + y * .7) * ridge))
    if kind in ("swamp", "jungle"):
        return f * (BED * smooth(.36, .72, pond(x, y)) + .12 * (n + 1))
    if kind == "arctic":
        frost = noise(x * 2.7, y * 2.7)
        return f * (.06 * (n + 1) + .75 * smooth(.28, .65, frost))
    if kind == "tundra":
        frost = noise(x * 2.7, y * 2.7)
        return f * (.04 * (n + 1) + .3 * smooth(.35, .7, frost))
    return f * .16 * (n + 1)


def ground_color(kind, x, y, h, normal):
    n = noise(x, y)
    if kind == "desert":
        if h > 1.25: return "sand_light"
        if h > .8: return "sand_mid"
        if h > .36: return "sand"
        if h > .13: return "sand_low"
        return "sand_edge" if n > -.35 else "land"
    if kind == "plains":
        return "straw" if n > .57 else "land_mid" if n > .12 else "land"
    if kind == "hills":
        return "hill_light" if h > 2.2 else "hill_mid" if h > .8 else "hill"
    if kind == "mountains":
        if h < .7: return "hill"
        if h > 5.4: return "snow"
        return "rock_dark" if normal.x > .25 else "rock_light" if normal.x < -.25 else "rock"
    if kind == "tundra":
        frost = noise(x * 2.7, y * 2.7)
        if frost > .66: return "ice_dark"
        if frost > .58: return "ice"
        if frost > .42: return "tundra"
        if frost > .36: return "tundra_light"
        if frost < -.75: return "forest_dark"
        return "land_mid" if n > .4 else "land"
    if kind == "arctic":
        frost = noise(x * 2.7, y * 2.7)
        if frost > .58: return "snow"
        if frost > .42: return "tundra"
        if frost < -.82: return "ice_bright"
        if frost < -.758: return "ice"
        return "land_mid" if n > .4 else "land"
    if kind in ("swamp", "jungle", "coast", "river", "mouth", "ocean"):
        if h < WATER: return "ocean" if kind in ("coast", "ocean", "mouth") else "water"
        if h < -1: return "grass_light"
        return "meadow" if n > .35 else "hill" if n < -.4 else "land"
    return "grass_light" if n > .4 else "grass" if n > -.2 else "land"


def water_color(h, x, y, kind, mask=0):
    depth = WATER - h
    if depth < .42: return "shallows"
    if depth < 1.0: return "water_light"
    if depth < 1.85: return "water_mid"
    if kind in ("river", "swamp", "jungle"): return "water"
    if kind == "mouth":
        angle = -mask * math.pi / 2
        a = x * math.cos(angle) - y * math.sin(angle)
        b = x * math.sin(angle) + y * math.cos(angle)
        if b >= 0: return "water"
        # A short widening plume fades before the ocean edge. Deep water at
        # the outer boundary uses precisely the neighboring ocean's palette.
        plume = 1 - smooth(0, 8, -b)
        if abs(a) < 3 - b * .24 and plume > .02:
            return "water" if plume > .66 else "ocean_light" if plume > .3 else "ocean_mid"
    # Same phase on both ends of a 24 m tile. The small bands use ocean RGBs.
    wave = (math.sin(y * math.tau / SIZE * 7 + .25 * math.sin(x * math.tau / SIZE * 3))
            * math.cos(x * math.tau / SIZE * 3))
    return "ocean_light" if wave > .90 else "ocean_mid" if wave > .67 else "ocean"


def clipped_water(points):
    """Intersect a linear ground triangle with the horizontal water plane."""
    polygon = []
    for a, b in zip(points, points[1:] + points[:1]):
        inside_a, inside_b = a[2] < WATER, b[2] < WATER
        if inside_a:
            polygon.append((a[0], a[1], WATER))
        if inside_a != inside_b:
            t = (WATER - a[2]) / (b[2] - a[2])
            polygon.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), WATER))
    return polygon


def build_surface(name, kind, mask, variant):
    verts = [(i * STEP - HALF, j * STEP - HALF,
              sample(kind, i * STEP - HALF, j * STEP - HALF, mask, variant))
             for j in range(N) for i in range(N)]
    data = bpy.data.meshes.new(name + "_ground")
    faces, color_keys = [], []
    for j in range(N - 1):
        for i in range(N - 1):
            a = j * N + i
            pairs = [(a, a + 1, a + N + 1), (a, a + N + 1, a + N)]
            for f in pairs:
                xyz = [verts[k] for k in f]
                normal = (Vector(xyz[1]) - Vector(xyz[0])).cross(Vector(xyz[2]) - Vector(xyz[0])).normalized()
                x, y, h = [sum(v[k] for v in xyz) / 3 for k in range(3)]
                faces.append(f)
                color_keys.append(ground_color(kind, x, y, h, normal))
    data.from_pydata(verts, [], faces)
    data.update()
    ground = bpy.data.objects.new(name + "_ground", data)
    bpy.context.scene.collection.objects.link(ground)
    colors = list(dict.fromkeys(color_keys))
    for k in colors: data.materials.append(MATERIALS[k])
    for p, k in zip(data.polygons, color_keys):
        p.material_index = colors.index(k)
        p.use_smooth = kind != "mountains"
    parts = [ground]
    if kind in ("ocean", "coast", "river", "mouth", "swamp", "jungle"):
        water = Geometry()
        for f in faces:
            points = [verts[i] for i in f]
            polygon = clipped_water(points)
            if len(polygon) < 3: continue
            x, y = [sum(v[k] for v in polygon) / len(polygon) for k in (0, 1)]
            color = water_color(sample(kind, x, y, mask, variant), x, y, kind, mask)
            water.polygon(polygon, color)
        obj = water.build(name + "_water")
        if obj: parts.append(obj)
    SURFACES[name] = {"kind": kind, "mask": mask, "connected_water": variant,
                      "height_rows_north_to_south": [[round(verts[j * N + i][2], 6) for i in range(N)] for j in range(N)],
                      "triangle_palette_keys": color_keys}
    return parts


def load_models():
    for name in ("tree_oak", "tree_pine", "bush", "rock_small"):
        path = ROOT / "ArtSource/Blender/Environment" / (name + ".blend")
        with bpy.data.libraries.load(str(path), link=False) as (src, dst):
            dst.objects = [n for n in src.objects if n.endswith("_mesh")]
        obj = dst.objects[0]
        MODELS[name] = obj


def add_model(geo, name, x, y, z, scale, angle, tint=None, width=1):
    geo.instances.append({"environment_model": name, "local_blender_xyz_m": [x, y, z],
                          "uniform_scale": scale, "width_scale": width,
                          "blender_yaw_radians": angle, "palette_override": tint})
    obj = MODELS[name]
    mat = Matrix.Translation(Vector((x, y, z))) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Diagonal((scale * width, scale * width, scale, 1))
    vertices = [tuple(mat @ v.co) for v in obj.data.vertices]
    inverse = {v: k for k, v in COLORS.items()}
    for poly in obj.data.polygons:
        color = obj.data.materials[poly.material_index].get("srgb_hex", "#248000")[1:]
        key = tint or inverse[color]
        geo.polygon([vertices[i] for i in poly.vertices], key)


def tuft(geo, x, y, z, height, color, angle):
    for i in range(3):
        a = angle + i * math.pi / 3
        dx, dy = math.cos(a), math.sin(a)
        points = [(x - dx * .14, y - dy * .14, z),
                  (x + dx * .14, y + dy * .14, z),
                  (x + dx * height * .32, y + dy * height * .32, z + height)]
        geo.polygon(points, color)
        geo.polygon(list(reversed(points)), color)


def ice_chunk(geo, x, y, z, radius, height, angle):
    bottom = [(x + radius * math.cos(angle + i * math.tau / 5),
               y + radius * math.sin(angle + i * math.tau / 5), z) for i in range(5)]
    top = (x + radius * .15, y - radius * .22, z + height)
    for i in range(5):
        geo.polygon([bottom[i], bottom[(i + 1) % 5], top], ["ice", "tundra", "snow", "snow", "ice"][i])


def make_details(name, kind):
    geo = Geometry()
    rng = random.Random("civ1991:" + name)
    def h(x, y): return sample(kind, x, y)
    if kind in ("forest", "jungle"):
        for j in range(5):
            for i in range(5):
                x, y = -8.8 + i * 4.4 + rng.uniform(-.45, .45), -8.8 + j * 4.4 + rng.uniform(-.45, .45)
                z = h(x, y)
                if z < -.6: continue
                # Original forest is a dark, dense canopy. Jungle has broad crowns
                # over violet wet openings, not a completely different green.
                model = "tree_pine" if kind == "forest" and rng.random() < .25 else "tree_oak"
                scale = rng.uniform(.72, .98) if kind == "forest" else rng.uniform(.95, 1.24)
                add_model(geo, model, x, y, z, scale, rng.random() * math.tau,
                          width=1.28 if kind == "jungle" else 1.12)
        for i in range(16 if kind == "jungle" else 9):
            x, y = rng.uniform(-9.7, 9.7), rng.uniform(-9.7, 9.7)
            if h(x, y) > -.6:
                add_model(geo, "bush", x, y, h(x, y), rng.uniform(.55, 1), rng.random() * math.tau)
    if kind in ("plains", "grassland", "swamp", "tundra", "jungle"):
        count = {"plains": 85, "grassland": 40, "swamp": 110, "tundra": 22, "jungle": 35}[kind]
        for i in range(count):
            x, y = rng.uniform(-10.8, 10.8), rng.uniform(-10.8, 10.8)
            z = h(x, y)
            if z < -1.6: continue
            color = "sand_light" if kind == "plains" and i % 3 else "straw" if kind == "plains" else "forest_dark" if kind == "tundra" else "meadow" if kind == "swamp" else "grass_light"
            height = rng.uniform(.65, 1.1) if kind == "swamp" else rng.uniform(.24, .6)
            tuft(geo, x, y, z + .015, height, color, rng.random() * math.tau)
    if kind in ("arctic", "tundra"):
        for i in range(14 if kind == "arctic" else 6):
            x, y = rng.uniform(-10, 10), rng.uniform(-10, 10)
            if kind == "arctic":
                ice_chunk(geo, x, y, h(x, y), rng.uniform(.4, 1.0), rng.uniform(.25, .75), rng.random() * math.tau)
            else:
                add_model(geo, "rock_small", x, y, h(x, y), rng.uniform(.45, .8), rng.random() * math.tau, "tundra")
    SURFACES[name]["environment_instances"] = geo.instances
    return geo.build(name + "_details")


def suffix(mask):
    return "".join(c for i, c in enumerate("nesw") if mask & (1 << i)) or "isolated"


def create_asset(name, kind, mask=0, variant=False):
    parts = build_surface(name, kind, mask, variant)
    if kind in BASES:
        detail = make_details(name, kind)
        if detail: parts.append(detail)
    root = bpy.data.objects.new(name, None)
    root["local_land_height"] = 0
    root["local_water_height"] = WATER
    root["tile_size_m"] = SIZE
    bpy.context.scene.collection.objects.link(root)
    for obj in parts: obj.parent = root
    ASSETS[name] = root, parts
    return export(name, kind, mask, variant)


def export(name, kind, mask, variant):
    root, parts = ASSETS[name]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in [root, *parts]: obj.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.context.view_layer.update()
    fbx, blend = EXPORT / (name + ".fbx"), SOURCE / (name + ".blend")
    bpy.ops.export_scene.fbx(filepath=str(fbx), use_selection=True,
        object_types={"MESH", "EMPTY"}, axis_forward="-Z", axis_up="Y",
        apply_unit_scale=True, global_scale=1, apply_scale_options="FBX_SCALE_UNITS",
        bake_anim=False, add_leaf_bones=False, mesh_smooth_type="FACE")
    scene = bpy.data.scenes.new(name)
    scene.unit_settings.system = "METRIC"
    for obj in [root, *parts]: scene.collection.objects.link(obj)
    bpy.data.libraries.write(str(blend), {scene}, fake_user=True, compress=True)
    bpy.data.scenes.remove(scene)
    entry = {"name": name, "kind": kind, "mask": mask, "connected_water": variant,
             "fbx": str(fbx.relative_to(ROOT)), "blend": str(blend.relative_to(ROOT)),
             "fbx_sha256": hashlib.sha256(fbx.read_bytes()).hexdigest(),
             "triangles": sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons),
             "parts": {o.name.rsplit("_", 1)[-1]: o.name for o in parts},
             "materials": sorted({m.name for o in parts for m in o.data.materials})}
    print("READY", name, entry["triangles"], flush=True)
    return entry


def instance(name, position):
    root, parts = ASSETS[name]
    parent = bpy.data.objects.new(name + "_instance", None)
    bpy.context.scene.collection.objects.link(parent)
    parent.location = position
    for obj in parts:
        new = obj.copy()
        bpy.context.scene.collection.objects.link(new)
        new.parent = parent
    return parent


def label(text, pos, size=1.25, color="label"):
    data = bpy.data.curves.new("caption", "FONT")
    data.body = text
    data.size = size
    data.align_x = "CENTER"
    font = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    if font.exists():
        data.font = bpy.data.fonts.get("DejaVuSans") or bpy.data.fonts.load(str(font))
    data.materials.append(MATERIALS[color])
    obj = bpy.data.objects.new("caption", data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = pos


def original_swatch(kind, pos, size=4.8):
    # A reference card in the Blender scene, using unmodified original PNGs.
    # Black sprite pixels are masks and reveal the original land texture.
    images = [bpy.data.images.load(str(REFERENCES / (n + ".png")), check_existing=True)
              for n in ("land", kind)]
    m = bpy.data.materials.new("Original_" + kind)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    texture = []
    for im in images:
        im.pack()
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = im
        tex.interpolation = "Closest"
        texture.append(tex)
    bright = nodes.new("ShaderNodeRGBToBW")
    links.new(texture[1].outputs["Color"], bright.inputs["Color"])
    gt = nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = .00001
    links.new(bright.outputs[0], gt.inputs[0])
    mix = nodes.new("ShaderNodeMixRGB")
    links.new(gt.outputs[0], mix.inputs[0])
    links.new(texture[0].outputs["Color"], mix.inputs[1])
    links.new(texture[1].outputs["Color"], mix.inputs[2])
    links.new(mix.outputs[0], emission.inputs["Color"])
    links.new(emission.outputs[0], out.inputs["Surface"])
    bpy.ops.mesh.primitive_plane_add(size=size, location=pos)
    bpy.context.object.name = "Original reference " + kind
    bpy.context.object.data.materials.append(m)


def preview_setup(name, width, height, scale, target=(0, 0, 0), resolution=(1440, 1280)):
    scene = bpy.data.scenes.new(name)
    bpy.context.window.scene = scene
    scene.unit_settings.system = "METRIC"
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 0
    scene.cycles.transmission_bounces = 0
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new(name + " world")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.20, .22, .25, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .65
    # Use a true dark background in the rendered image while retaining fill light.
    nodes, links = scene.world.node_tree.nodes, scene.world.node_tree.links
    camera_bg = nodes.new("ShaderNodeBackground")
    camera_bg.inputs[0].default_value = (.012, .015, .020, 1)
    ray = nodes.new("ShaderNodeLightPath")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(ray.outputs["Is Camera Ray"], mix.inputs[0])
    links.new(nodes["Background"].outputs[0], mix.inputs[1])
    links.new(camera_bg.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["World Output"].inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, -6.5))
    board = bpy.context.object; board.name = "Dark preview board"
    board.scale = (width, height, 1); board.data.materials.append(MATERIALS["board"])
    light = bpy.data.lights.new("Neutral daylight", "SUN")
    light.energy = 1.65; light.angle = math.radians(14)
    sun = bpy.data.objects.new("Neutral daylight", light)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(22), math.radians(-28), math.radians(-25))
    camera = bpy.data.objects.new("Overview", bpy.data.cameras.new("Overview"))
    scene.collection.objects.link(camera); scene.camera = camera
    camera.location = (target[0], target[1] - 100, 185)
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"; camera.data.ortho_scale = scale
    return scene


def render_scene(scene, stem, skip_render):
    scene.render.filepath = str(SOURCE / (stem + ".png"))
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE / (stem + ".blend")), compress=True)
    if not skip_render: bpy.ops.render.render(write_still=True)


def previews(skip_render):
    # Export masters are in another scene; only explicit instances are visible.
    gallery = preview_setup("Civ I / twelve terrains", 146, 140, 157)
    names = ["terrain_" + k for k in BASES] + ["river_ns"]
    for i, (name, title) in enumerate(zip(names, LABELS)):
        x, y = (i % 4 - 1.5) * 34, 41 - (i // 4) * 39
        instance(name, (x, y, 0))
        original_swatch(BASES[i] if i < 11 else "river", (x - 10.0, y - 16.8, .03))
        label(title, (x + 3, y - 16.5, .04), 2.0)
        label(BASES[i] if i < 11 else "river", (x + 3, y - 19, .04), 1.15, "muted")
    label("CIVILIZATION I  /  12 ТИПОВ МЕСТНОСТИ", (0, 63, 0), 2.8)
    label("Оригинальный спрайт рядом с каждой 3D-моделью · масштаб клетки 24 м", (0, 59, 0), 1.4, "muted")
    label("BLENDER · РЕАЛЬНАЯ ГЕОМЕТРИЯ · ЦВЕТА ИЗ DOS-ПАЛИТРЫ", (0, -64, 0), 1.4, "muted")
    render_scene(gallery, "terrain-overview", skip_render)

    layout = [
        ["terrain_arctic", "terrain_tundra", "river_ns", "terrain_hills", "terrain_mountains", "terrain_mountains"],
        ["terrain_tundra", "terrain_forest", "river_nes", "river_w", "terrain_grassland", "terrain_hills"],
        ["terrain_plains", "terrain_forest", "river_ns", "terrain_swamp", "terrain_jungle", "terrain_desert"],
        ["coast_12", "coast_12", "river_mouth_s", "coast_12", "coast_08", "terrain_desert"],
        ["terrain_ocean"] * 4 + ["coast_13", "coast_12"],
    ]
    scene = preview_setup("Civ I / joined terrain sample", 158, 148, 177, resolution=(1440, 1280))
    # Show the sea in the foreground: screen north corresponds to Blender -Y.
    scene.camera.location = (0, 100, 185)
    scene.camera.rotation_euler = (Vector((0, 0, 0)) - scene.camera.location).to_track_quat("-Z", "Y").to_euler()
    for j, row in enumerate(layout):
        for i, name in enumerate(row):
            instance(name, ((i - 2.5) * SIZE, (j - 2) * SIZE, 0))
    # Labels face the camera on the other side of the sample.
    before = set(scene.objects)
    label("СУША → РЕКА → УСТЬЕ → ОКЕАН", (0, -66, 0), 2.0)
    label("30 соседних клеток · единый уровень воды · совпадающие граничные вершины", (0, 67, 0), 1.05, "muted")
    for obj in set(scene.objects) - before: obj.rotation_euler[2] = math.pi
    render_scene(scene, "terrain-connected", skip_render)
    (SOURCE / "preview-layout.json").write_text(json.dumps({"tile_size_m": SIZE, "rows_north_to_south": layout}, indent=2) + "\n")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--replace-generated", action="store_true")
    p.add_argument("--skip-render", action="store_true")
    args = p.parse_args(argv)
    if (SOURCE / "manifest.json").exists() and not args.replace_generated:
        raise SystemExit("Generated terrain protected; pass --replace-generated deliberately")
    SOURCE.mkdir(parents=True, exist_ok=True); EXPORT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.scene.name = "Export masters"
    bpy.context.scene.unit_settings.system = "METRIC"
    for k, v in COLORS.items(): MATERIALS[k] = make_material("Terrain_" + k, v)
    MATERIALS["board"] = make_material("Preview_board", "20252C")
    MATERIALS["label"] = make_material("Preview_label", "DCE2E9", True)
    MATERIALS["muted"] = make_material("Preview_muted", "9BA6B5", True)
    load_models()
    entries = [create_asset("terrain_" + k, k) for k in BASES]
    for mask in range(16): entries.append(create_asset("river_" + suffix(mask), "river", mask))
    for mask in range(16): entries.append(create_asset("coast_%02d" % mask, "coast", mask))
    for mask in (5, 10): entries.append(create_asset("coast_%02d_water" % mask, "coast", mask, True))
    for i, d in enumerate("nesw"): entries.append(create_asset("river_mouth_" + d, "mouth", i))
    manifest = {"schema": 1, "units": "meters", "tile_size_m": SIZE,
                "grid_resolution": N, "grid_step_m": STEP, "local_land_height_m": 0,
                "local_water_height_m": WATER, "local_bed_height_m": BED,
                "unity_placement_base_y_m": 3.1, "source_axes": "X east, -Y north, Z up",
                "fbx_axes": "X east, Y up, Z north", "river_bits": {"N": 1, "E": 2, "S": 4, "W": 8},
                "coast_water_corner_bits": {"NW": 1, "NE": 2, "SE": 4, "SW": 8},
                "palette_srgb": {k: "#" + v for k, v in COLORS.items()},
                "base_terrain_ids": {k: i for i, k in enumerate(BASES + ["river"])},
                "source_edition": "Civilization DOS 474.01 / saved original sprites",
                "vegetation_source": "Kenney Nature Kit 2.1 / CC0; previously adapted Environment models",
                "vegetation_license": "ArtSource/Blender/Environment/Source/Kenney/License.txt",
                "assets": entries}
    (SOURCE / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (SOURCE / "surface-library.json").write_text(json.dumps({"schema": 1, "grid_resolution": N,
        "grid_step_m": STEP, "local_water_height_m": WATER, "tiles": SURFACES}, separators=(",", ":")) + "\n")
    previews(args.skip_render)
    print("TERRAIN_COMPLETE", len(entries), flush=True)


if __name__ == "__main__":
    main()
