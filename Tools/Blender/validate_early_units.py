"""Focused delivery checks: source/export parity, pivots, geometry and textures.

Run inside Blender: blender -b --python Tools/Blender/validate_early_units.py -- --root .
Writes docs/evidence/units/export-validation.json. Does not modify model assets.
"""
import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

import bpy

EXPECTED = {'Settlers':0,'Militia':1,'Phalanx':2,'Legion':3,'Cavalry':6,
            'Chariot':10,'Catapult':8,'Diplomat':26,'Caravan':27,'Trireme':16}


def fail_if(value, message):
    if value:raise AssertionError(message)


def box(objects):
    pts=[o.matrix_world @ v.co for o in objects for v in o.data.vertices]
    fail_if(not pts,'Empty geometry')
    fail_if(any(not math.isfinite(c) for p in pts for c in p),'Nonfinite position')
    return {'min':[min(p[i] for p in pts) for i in range(3)],
            'max':[max(p[i] for p in pts) for i in range(3)]}


def compare_bounds(actual,expected,label):
    error=max(abs(actual[end][i]-expected[end][i]) for end in ('min','max') for i in range(3))
    fail_if(error>.002,f'{label} bounds differ by {error:.6f} m')
    return error


def glb_check(path,record):
    data=path.read_bytes()
    magic,version,length=struct.unpack_from('<4sII',data)
    fail_if(magic!=b'glTF' or version!=2 or length!=len(data),'Invalid GLB header')
    json_len,json_kind=struct.unpack_from('<II',data,12)
    fail_if(json_kind!=0x4e4f534a,'GLB missing JSON chunk')
    doc=json.loads(data[20:20+json_len])
    fail_if('animations' in doc or 'skins' in doc,'Unexpected animation/skin')
    fail_if(any('uri' in im for im in doc.get('images',[])),'GLB image is not embedded')
    fail_if(not doc.get('images'),'GLB missing atlas')
    materials={m['name'] for m in doc['materials']}
    fail_if(materials!={'Civ1UnitPalette','TeamColor'},f'Unexpected GLB materials {materials}')
    names={n.get('name') for n in doc['nodes']}
    expected_names={record['name']}|{n['name'] for n in record['motion_nodes']}
    fail_if(names!=expected_names,f'Wrong GLB nodes: {names ^ expected_names}')
    fail_if(any('STUDIO' in (n or '') or 'REFERENCE' in (n or '') for n in names),'Studio leaked into runtime')
    fail_if(any(p.get('mode',4)!=4 for m in doc['meshes'] for p in m['primitives']),'Non-triangle glTF mesh')
    return {'bytes':len(data),'mesh_count':len(doc['meshes']),'embedded_images':len(doc['images'])}


def import_check(root,record,ext):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path=root/record[ext]
    if ext=='fbx':bpy.ops.import_scene.fbx(filepath=str(path),use_anim=False)
    else:bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
    fail_if(not objects,f'{ext}: no mesh')
    error=compare_bounds(box(objects),record['bounds_blender_m'],ext)
    fail_if(len(objects)!=record['runtime_meshes'],f'{ext}: wrong mesh count')
    names={o.name for o in objects}
    fail_if(names!={n['name'] for n in record['motion_nodes']},f'{ext}: wrong names {names}')
    expected_nodes={n['name']:n['pivot_blender_m'] for n in record['motion_nodes']}
    pivot_error=max(abs(o.matrix_world.translation[i]-expected_nodes[o.name][i])
                    for o in objects for i in range(3))
    fail_if(pivot_error>.002,f'{ext}: rigid animation pivot drift {pivot_error:.6f} m')
    fail_if(any(o.type in ('LIGHT','CAMERA','ARMATURE') for o in bpy.context.scene.objects),f'{ext}: unwanted object')
    triangles=0
    for obj in objects:
        fail_if(not obj.data.uv_layers,f'{ext}: missing UVs {obj.name}')
        fail_if(not obj.data.materials,f'{ext}: missing material {obj.name}')
        fail_if(any(not all(math.isfinite(v) for v in uv.uv) for uv in obj.data.uv_layers.active.data),f'{ext}: nonfinite UVs')
        obj.data.calc_loop_triangles();triangles+=len(obj.data.loop_triangles)
        fail_if(any(poly.area<1e-10 for poly in obj.data.polygons),f'{ext}: zero-area face {obj.name}')
    fail_if(triangles!=record['triangles'],f'{ext}: triangle mismatch {triangles}/{record["triangles"]}')
    fail_if(triangles>16000,f'{ext}: exceeds per-unit 16k triangle budget')
    missing=[]
    for mat in bpy.data.materials:
        if mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type=='TEX_IMAGE':
                    if node.image is None or node.image.size[0]==0:missing.append(mat.name)
    fail_if(bool(missing),f'{ext}: missing images {missing}')
    return {'meshes':len(objects),'triangles':triangles,'bounds_error_m':error,
            'max_pivot_error_m':pivot_error,'missing_textures':missing}


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',default='.')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    root=Path(args.root).resolve()
    manifest=json.loads((root/'ArtSource/Exports/Units/manifest.json').read_text())
    fail_if({r['name']:r['civ1_type_id'] for r in manifest['units']}!=EXPECTED,'Wrong ten original unit types')
    original=json.loads((root/'references/civ1-original/data/rules/units.json').read_text())
    rules={r['id']:r for r in original['records']}
    checks=[]
    for record in manifest['units']:
        name=record['name']
        fail_if(not record['sprite'].endswith(rules[record['civ1_type_id']]['sprite']),f'{name}: wrong reference')
        bpy.ops.wm.open_mainfile(filepath=str(root/record['source']))
        bpy.context.view_layer.update()
        parent=bpy.data.objects.get(name+'_Source')
        fail_if(parent is None,f'{name}: source root missing')
        parts=[o for o in parent.children if o.type=='MESH']
        fail_if(len(parts)!=record['authored_parts'],f'{name}: source parts missing')
        source_error=compare_bounds(box(parts),record['bounds_blender_m'],'source')
        fail_if(not bpy.data.images.get(name+'_Original2D'),f'{name}: missing packed reference')
        if name!='Trireme':fail_if(abs(record['bounds_blender_m']['min'][2])>.002,f'{name}: floating ground pivot')
        checks.append({'name':name,'source_bounds_error_m':source_error})
        for ext in ('fbx','glb'):
            path=root/record[ext]
            fail_if(hashlib.sha256(path.read_bytes()).hexdigest()!=record['sha256'][ext],f'{name}: checksum {ext}')
            checks[-1][ext]=import_check(root,record,ext)
        checks[-1]['glb_structure']=glb_check(root/record['glb'],record)
        for suffix in ('','-rear'):
            fail_if(not (root/f'ArtSource/Previews/Units/{name}{suffix}.png').is_file(),f'{name}: missing render {suffix}')
        print('VALIDATED',name,flush=True)
    result={'status':'passed','blender':bpy.app.version_string,'unit_count':len(checks),
            'scope':'Blender reopen, FBX/glTF round trip, geometry, pivots, texture presence and file hashes; Unity validation is separate',
            'checks':checks}
    (root/'docs/evidence/units/export-validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print('EARLY_UNITS_VALIDATED',len(checks),flush=True)


if __name__=='__main__':main()
