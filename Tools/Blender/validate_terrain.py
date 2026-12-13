"""Targeted terrain checks. Run with system Python, then with Blender --python.

System Python: original palette provenance and all compatible seam profiles.
Blender: openable source scenes and actual FBX round trips, not just metadata.
"""
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ArtSource/Blender/Terrain"
manifest = json.loads((SOURCE / "manifest.json").read_text())
surface = json.loads((SOURCE / "surface-library.json").read_text())
tiles = surface["tiles"]
N = 33
EPS = 2e-5


def equal(a, b, description):
    assert len(a) == len(b), description
    error = max(abs(x - y) for x, y in zip(a, b))
    assert error < EPS, (description, error)


def edge(name, direction):
    h = tiles[name]["height_rows_north_to_south"]
    return {"N": h[0], "E": [r[-1] for r in h], "S": h[-1], "W": [r[0] for r in h]}[direction]


def validate_data():
    from PIL import Image
    assert len(manifest["assets"]) == 49
    assert len(tiles) == 49
    assert set(manifest["base_terrain_ids"].values()) == set(range(12))
    rules = json.loads((ROOT / "references/civ1-original/data/rules/terrain.json").read_text())
    for r in rules["records"][:12]:
        assert manifest["base_terrain_ids"][r["name"].lower()] == r["id"]
    for a in manifest["assets"]:
        path = ROOT / a["fbx"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == a["fbx_sha256"], a["name"]
    for name in tiles:
        h = tiles[name]["height_rows_north_to_south"]
        assert len(h) == N and all(len(r) == N for r in h), name
        assert all(math.isfinite(v) for row in h for v in row), name
    # Derive color provenance from the original files, independently of generator.
    wanted = {v[1:] for v in manifest["palette_srgb"].values()}
    evidence = {c: [] for c in wanted}
    for path in sorted((ROOT / "references/civ1-original/sprites/terrain").glob("*.png")):
        colors = {"%02X%02X%02X" % c for c in Image.open(path).convert("RGB").get_flattened_data()}
        for color in wanted & colors:
            if len(evidence[color]) < 3: evidence[color].append(str(path.relative_to(ROOT)))
    assert all(evidence.values()), {c: v for c, v in evidence.items() if not v}
    (SOURCE / "palette-provenance.json").write_text(json.dumps({
        "source": "Saved Civilization DOS 474.01 terrain sprites",
        "rgb_samples": {k: {"hex": v, "found_in": evidence[v[1:]]} for k, v in manifest["palette_srgb"].items()},
    }, indent=2) + "\n")
    coast = [a for a in manifest["assets"] if a["kind"] == "coast"]
    matches = 0
    for a in coast:
        for b in coast:
            ca = [(a["mask"] >> i) & 1 for i in range(4)]
            cb = [(b["mask"] >> i) & 1 for i in range(4)]
            if ca[1] == cb[0] and ca[2] == cb[3]:
                equal(edge(a["name"], "E"), edge(b["name"], "W"), (a["name"], b["name"], "E/W")); matches += 1
            if ca[3] == cb[0] and ca[2] == cb[1]:
                equal(edge(a["name"], "S"), edge(b["name"], "N"), (a["name"], b["name"], "S/N")); matches += 1
    rivers = [a for a in manifest["assets"] if a["kind"] == "river"]
    river_matches = 0
    for a in rivers:
        for b in rivers:
            if bool(a["mask"] & 2) == bool(b["mask"] & 8):
                equal(edge(a["name"], "E"), edge(b["name"], "W"), (a["name"], b["name"], "river E/W")); river_matches += 1
            if bool(a["mask"] & 4) == bool(b["mask"] & 1):
                equal(edge(a["name"], "S"), edge(b["name"], "N"), (a["name"], b["name"], "river S/N")); river_matches += 1
    for i, d in enumerate("NESW"):
        mouth = "river_mouth_" + d.lower()
        opposite = "NESW"[(i + 2) % 4]
        equal(edge(mouth, d), [-6.1] * N, mouth + " ocean port")
        equal(edge(mouth, opposite), edge("river_nesw", opposite), mouth + " inland port")
        shore = "coast_%02d" % [3, 6, 12, 9][i]
        for side in "NESW":
            if side not in (d, opposite):
                equal(edge(mouth, side), edge(shore, side), (mouth, shore, side))
    for mask in (5, 10):
        land, water = "coast_%02d" % mask, "coast_%02d_water" % mask
        assert tiles[land]["height_rows_north_to_south"][16][16] > -2.65
        assert tiles[water]["height_rows_north_to_south"][16][16] < -2.65
    for name, tile in tiles.items():
        if tile["kind"] in manifest["base_terrain_ids"] and tile["kind"] not in ("ocean", "river"):
            for d in "NESW": equal(edge(name, d), [0] * N, (name, d, "dry edge"))
    layout = json.loads((SOURCE / "preview-layout.json").read_text())["rows_north_to_south"]
    layout_matches = 0
    for j, row in enumerate(layout):
        for i, name in enumerate(row):
            if i + 1 < len(row):
                equal(edge(name, "E"), edge(row[i + 1], "W"), (j, i, "preview E/W")); layout_matches += 1
            if j + 1 < len(layout):
                equal(edge(name, "S"), edge(layout[j + 1][i], "N"), (j, i, "preview S/N")); layout_matches += 1
    return {"passed": True, "base_terrain_types": 12, "assets": 49,
            "original_palette_colors": len(wanted), "compatible_coast_pairs": matches,
            "compatible_river_pairs": river_matches, "mouth_orientations": 4,
            "joined_preview_edges": layout_matches, "edge_tolerance_m": EPS}


def validate_fbx():
    import bpy
    entries = []
    for a in manifest["assets"]:
        name = a["name"]
        with bpy.data.libraries.load(str(ROOT / a["blend"]), link=False) as (src, dst):
            assert name in src.scenes, (name, "missing source scene")
            dst.scenes = [name]
        loaded = dst.scenes[0]
        assert set(a["parts"].values()).issubset({o.name for o in loaded.objects}), name
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(ROOT / a["fbx"]))
        meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        assert {o.name for o in meshes} == set(a["parts"].values()), name
        ground = next(o for o in meshes if o.name.endswith("_ground"))
        h = tiles[name]["height_rows_north_to_south"]
        positions = [ground.matrix_world @ v.co for v in ground.data.vertices]
        seen = set()
        for v in positions:
            i, j = round((v.x + 12) / .75), round((v.y + 12) / .75)
            assert 0 <= i < N and 0 <= j < N, (name, tuple(v))
            assert abs(v.x - (i * .75 - 12)) < EPS and abs(v.y - (j * .75 - 12)) < EPS, name
            assert abs(v.z - h[j][i]) < EPS, (name, i, j, v.z, h[j][i])
            seen.add((i, j))
        assert len(seen) == N * N, (name, "missing surface samples")
        assert all(p.normal.z > 0 for p in ground.data.polygons), (name, "inverted ground")
        for o in meshes:
            assert all(math.isfinite(c) for v in o.data.vertices for c in v.co), name
            assert all(abs(v - 1) < EPS for v in o.scale), (name, "scale")
            assert all(m.name in a["materials"] for m in o.data.materials), (name, "unexpected materials")
            if o.name.endswith("_water"):
                assert all(abs((o.matrix_world @ v.co).z + 2.65) < EPS for v in o.data.vertices), (name, "water level")
                assert all(p.normal.z > .99 for p in o.data.polygons), (name, "inverted or degenerate water")
                if a['kind'] == 'mouth':
                    axis, boundary = [(1, -12), (0, 12), (1, 12), (0, -12)][a['mask']]
                    ocean_faces = [p for p in o.data.polygons if any(
                        abs((o.matrix_world @ o.data.vertices[i].co)[axis] - boundary) < EPS for i in p.vertices)]
                    assert ocean_faces, (name, 'missing ocean boundary')
                    assert all(o.data.materials[p.material_index].name in {
                        'Terrain_ocean', 'Terrain_ocean_mid', 'Terrain_ocean_light'} for p in ocean_faces), (name, 'rectangular mouth color seam')
        entries.append({"name": name, "source_scene": True, "fbx_round_trip": True,
                        "surface_samples": len(seen), "mesh_parts": len(meshes)})
        print("VALIDATED", name, flush=True)
    return {"passed": True, "blender_version": bpy.app.version_string, "assets": entries}


if __name__ == "__main__":
    try:
        import bpy
    except ImportError:
        result = {"data_and_seams": validate_data()}
    else:
        result = {"fbx_and_sources": validate_fbx()}
    path = SOURCE / "validation.json"
    previous = json.loads(path.read_text()) if path.exists() else {}
    previous.update(result)
    path.write_text(json.dumps(previous, indent=2) + "\n")
    print(json.dumps({k: {x: y for x, y in v.items() if x != "assets"} for k, v in result.items()}))
