"""Non-destructive Mixamo rig preflight for Blender 4.5."""
import bpy
from pathlib import Path
import json
required = ['Hips','Spine','Head'] + [side+part for side in ('Left','Right') for part in ('Arm','ForeArm','Hand','UpLeg','Leg','Foot')]
base = Path(__file__).resolve().parent / 'assets/characters/source'
reports = []
for path in sorted(base.glob('Ch*_nonPBR.blend')):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    if len(rigs) != 1:
        raise RuntimeError(f'{path.name}: expected one rig')
    rig = rigs[0]
    mapping = {b.name.rsplit(':',1)[-1]: b.name for b in rig.data.bones}
    missing = sorted(set(required)-mapping.keys())
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    report = dict(file=path.name, rig=rig.name, bones=mapping, missing=missing,
        rig_matrix=[list(row) for row in rig.matrix_world],
        meshes=[dict(name=o.name, vertices=len(o.data.vertices), dimensions=list(o.dimensions),
        bound=any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers)) for o in meshes],
        images=[dict(name=i.name, packed=bool(i.packed_file), size=list(i.size)) for i in bpy.data.images])
    reports.append(report)
    print('RIG PREFLIGHT', path.name, 'missing:', missing)
if len(reports)!=4:
    raise RuntimeError('Expected four character blend files')
output=base.parent/'rig_preflight.json'
output.write_text(json.dumps(reports,indent=2))
if any(r['missing'] for r in reports):
    raise RuntimeError('Missing required bones; see '+str(output))
print('PREFLIGHT COMPLETE',output)
