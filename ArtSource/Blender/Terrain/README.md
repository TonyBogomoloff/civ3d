# Civilization I: 3D terrain library

49 editable Blender assets and matching FBX exports. They cover all 12 base
terrain records in the saved DOS 474.01 rules: desert, plains, grassland, forest,
hills, mountains, tundra, arctic, swamp, jungle, ocean, river.

![Twelve terrain types](terrain-overview.png)

![Connected land, river and sea](terrain-connected.png)

These are actual Blender renders of the exported geometry. This pack does not
change the running Unity game or its six-type PoC ruleset.

## Contents

- 11 `terrain_*` models: all ordinary terrain types, including ocean.
- 16 `river_*` models: isolated source/pool, ends, bends, straights, junctions.
  The ordinary river preview uses `river_ns`.
- 18 `coast_*` models: all 16 corner masks, plus the alternative water-connected
  solutions for the two diagonal cases. `coast_00` is all land and `coast_15`
  all sea; they are included so the corner lookup is complete.
- Four `river_mouth_n/e/s/w` models, named by the direction of their ocean exit.
- `surface-library.json`: the actual 33 × 33 ground height samples, triangle
  palette keys, and reusable Environment tree/bush/rock placements for each tile.
- `manifest.json`: dimensions, axes, original terrain IDs, palette, part names,
  triangle counts, file locations and export SHA-256 values.
- `palette-provenance.json`: original PNG files containing every selected RGB.
- `validation.json`: seam checks, source scene checks and FBX import results.
- `terrain-overview.blend` and `terrain-connected.blend`: editable comparison
  scenes. The small reference cards use the saved original PNGs with black
  mask pixels composited over the original land sprite.

## Art direction

Large readable forms, matte surfaces and restrained geometric detail, matching
the previously accepted Environment library. The source palette is the saved
Civilization I terrain art, not a modern remake palette.

- Desert: pale yellow ridges with yellow-green low ground; curved dunes.
- Plains: olive ground and straw-colored grass. Grassland stays green.
- Forest: dense dark-green crowns, using the existing oak and pine shapes.
- Hills: rounded green ridges; mountains: angular gray ridges and white peaks.
- Tundra: small gray and turquoise patches, rocks and sparse growth over the
  original green land background.
- Arctic: scattered white drifts, gray stones and cyan ice accents over green
  land. Their area is deliberately limited to retain the source sprite's dotted
  pattern instead of turning the cell into a modern solid-white snow biome.
- Swamp: connected blue-violet hollows, green banks and short reeds.
- Jungle: broader, denser green crowns above wet blue-violet clearings.
- Ocean: the original dark violet-blue (`#5448A0`), with subtle brighter bands.
  River and coastal water use the brighter blue-violet colors from the original.
  Ordinary coastlines have green banks rather than an invented beige beach.

All 37 terrain material base colors occur in the original PNGs. Lighting changes
their rendered brightness; the material values themselves are original sRGB.
Black is a sprite mask, not a terrain material. The new meshes are interpretations
of the source shapes in 3D, not a claim of pixel-identical appearance.

Vegetation and small rocks derive from the already adapted Kenney Nature Kit
models in `ArtSource/Blender/Environment` (CC0). Their original attribution and
license are in `../Environment/Source/Kenney/License.txt`. Ground, water, dunes,
ice, reeds, channels and shore geometry are generated in this project. The small
original sprite cards are reference material and are not textures on the exports.
The comparison scenes embed DejaVu Sans for their captions; its unchanged
license notice is included in `Licenses/DejaVu.txt`.

## Coordinates and integration

Each cell is 24 × 24 m, centered at its root, with no display plinth or side walls.
Blender uses X east, **−Y north**, Z up. FBX uses X east, **+Z north**, Y up.
Transforms are applied and export scale is 1. Each FBX has separate meshes:

- `*_ground`: the terrain surface, suitable for surface assembly and collision.
- `*_water`: opaque, matte water surface when the tile needs it.
- `*_details`: vegetation, rocks or ice when present.

Unity may apply an axis-correction transform to the imported FBX root. Keep that
transform intact beneath a separate upright placement wrapper. Setting the
imported model root's world rotation directly can turn the geometry sideways.

Local dry boundary height is 0 m, water −2.65 m, bed −6.1 m. Placing the root
at Unity Y=3.1 reproduces the current game's water Y=0.45 and seabed Y=−3.
The dry tile interiors have their own modest relief; the imported hills and
mountains should **not** be stacked on top of the existing raised terrain.

The current game already generates a continuous height surface. Do not overlay
these complete ground patches on it. Either assemble replacement surface patches
and weld shared boundary vertices/normals into chunks, or use the height samples
and palette as inputs to the existing terrain generator. Preserve its collision,
selection and navigation queries against the same final surface.

For the height grid, row 0 is north. Sample `(i,j)` becomes Unity local
`(i*0.75-12, height[j][i], 12-j*0.75)`. Each grid cell's triangles are
`(a,a+1,a+34)` and `(a,a+34,a+33)`, where `a=j*33+i`.
The triangle color array follows this order. Materials are named `Terrain_*`;
use `manifest.palette_srgb` to recreate them in the game's shader. Those strings
are sRGB, not linear values exported by Blender's material representation.

The `environment_instances` records allow trees/bushes/rocks to be placed
individually at the runtime `Height(x,z)`, without deforming their crowns. For
Blender `(x,y,z)` use Unity `(x,z,-y)`; Blender yaw becomes negative Unity yaw.
The optional `palette_override` applies to the tundra rocks. Grass/reed/ice
geometry remains available in the details mesh.

### River neighbors

Bits are N=1, E=2, S=4, W=8. Names spell out the set bits, e.g. `river_ne`,
`river_ns`, `river_nesw`; mask 0 is `river_isolated`. Every enabled port has the
same symmetric channel cross-section and a straight final 3 m. Disabled ports
are dry. Connect enabled ports to enabled ports and dry edges to dry edges.

### Coast neighbors

Coast bits describe **water at corners**, not land/water at cell centers:
NW=1, NE=2, SE=4, SW=8. Use one shared corner classification for the entire map;
independently guessing four corners per cell will break connectivity.

Examples: `coast_03` has water along its north edge, `coast_12` along its south
edge, `coast_06` east and `coast_09` west. Two neighboring patches match exactly
when they agree on the two shared corner bits. Masks 5 and 10 have two valid
interior topologies: the plain name connects land through the center, while
the `_water` suffix connects water through it. Their outer edges are identical.

The mouths combine a coast with a standard channel on the opposite edge. Their
two side edges match the corresponding coastal profile; their ocean edge
matches an ocean tile and their inland edge a river port. The connected example
demonstrates a T-junction, a terminating branch, a river mouth, a curved cape
and open sea.

The supplied height fields and exported geometry pass seam checks. Runtime
normal welding, water animation, collision and game rules are integration work;
they are not implied by the Blender preview.

## Reproduce and validate

From the repository root, with Blender 4.5 available:

```bash
blender --background --threads 4 --python-exit-code 1 \
  --python Tools/Blender/generate_terrain.py -- --replace-generated
python3 Tools/Blender/validate_terrain.py
blender --background --threads 2 --python-exit-code 1 \
  --python Tools/Blender/validate_terrain.py
```

Use `--skip-render` after `--` for mesh-only iteration. The generator writes only
its two Terrain directories. It refuses to overwrite an existing manifest unless
`--replace-generated` is explicitly supplied. Source Environment models and
original reference images must already be present.

Validation covers all compatible coast and river edge pairings, all four mouths,
all 49 adjacencies in the 30-cell preview, original palette membership, manifest
hashes, source scene readability, finite vertices, upward ground faces, applied
scale, ocean colors at each mouth's sea boundary, and actual FBX vertex
positions/water height after reimport.

The art pass follows Unity's `craft-game-floors` art-direction and scoped visual
verification references. Verification here is scoped to these Blender assets;
no Unity Player result is claimed by this package.

## Scoped visual review

Reviewed against the actual Blender comparison frames, using
`craft-game-floors/references/art-direction.md` and `visual-scorecard.md`:

- Palette discipline: 5/5 — all 37 material RGBs verified in the original PNGs.
- Style uniformity: 4/5 — one matte, geometric style and the established tree set.
- Lighting depth: 3/5 — neutral daylight exposes relief without a new color grade.
- Terrain silhouette: 4/5 — dunes, hills, ridges, wet forest and river channels
  have different forms at map scale.

The fix pass corrected river edge mismatch, clipped water to the actual banks,
replaced long ocean bands with short wave accents, faded river mouths into the
ocean without a rectangular color boundary, improved caption readability,
and reduced snow/ice coverage to preserve the original dotted cold-terrain look.
HUD, unit motion, gameplay feedback and runtime performance are outside this
asset-library review.
