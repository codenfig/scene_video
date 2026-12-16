"""Prototype direction retargeting, preserving source scene. Run on Gathering.blend."""
import bpy, math, os
from pathlib import Path
from mathutils import Vector, Matrix
scene=bpy.context.scene
base=Path(__file__).resolve().parent/'assets/characters/source'
sources=sorted([o for o in scene.objects if o.type=='ARMATURE' and o.name.startswith('Rig')],key=lambda o:o.name)
if len(sources)!=26: raise RuntimeError(f'Expected 26 procedural rigs, found {len(sources)}')
files=sorted(base.glob('Ch*_nonPBR.blend'))
if len(files)!=4: raise RuntimeError('Expected four imported character files')
limit=int(os.environ.get('CAST_LIMIT','1'))
pairs=[]
for i,src in enumerate(sources[int(os.environ.get('CAST_OFFSET','5')):int(os.environ.get('CAST_OFFSET','5'))+limit]):
    with bpy.data.libraries.load(str(files[i%4]),link=False) as (a,b):
        b.objects=a.objects
    objects=[o for o in b.objects if o]
    col=bpy.data.collections.new(f'Imported performer {i:02d}')
    scene.collection.children.link(col)
    for o in objects: col.objects.link(o)
    rig=next(o for o in objects if o.type=='ARMATURE')
    rig.animation_data_clear()
    for p in rig.pose.bones: p.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    meshes=[o for o in objects if o.type=='MESH']
    bounds=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
    spans=[max(v[j] for v in bounds)-min(v[j] for v in bounds) for j in range(3)]
    correction=Matrix.Identity(4)
    if spans[1]>spans[2]*1.3:
        correction=Matrix.Rotation(math.pi/2,4,'X')
        if (correction @ (rig.matrix_world @ rig.pose.bones[next(p.name for p in rig.pose.bones if p.name.rsplit(':',1)[-1]=='Head')].head)).z < (correction @ (rig.matrix_world @ rig.pose.bones[next(p.name for p in rig.pose.bones if p.name.rsplit(':',1)[-1]=='Hips')].head)).z:
            correction=Matrix.Rotation(-math.pi/2,4,'X')
    bounds=[correction@v for v in bounds]
    lo=min(v.z for v in bounds); hi=max(v.z for v in bounds)
    if hi-lo<1e-5: raise RuntimeError('Invalid character height')
    center=Vector(((min(v.x for v in bounds)+max(v.x for v in bounds))/2,(min(v.y for v in bounds)+max(v.y for v in bounds))/2,lo))
    wrapper=bpy.data.objects.new(f'Cast placement {i}',None);col.objects.link(wrapper)
    wrapper.parent=src.parent
    factor=1.84/(hi-lo)
    wrapper.matrix_parent_inverse=Matrix.Identity(4)
    wrapper.scale=(factor,)*3
    wrapper.location=-center*factor
    for o in objects:
        if o.parent not in objects:
            m=correction@o.matrix_world.copy();o.parent=wrapper;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=m
    mapping={p.name.rsplit(':',1)[-1]:p for p in rig.pose.bones}
    for o in src.parent.children:
        if o.type=='MESH' and o not in objects:o.hide_render=True
    bpy.context.view_layer.update()
    print('CAST ORIENTATION', i, spans, 'height',hi-lo)
    pairs.append((src,rig,mapping))
start=max(scene.frame_start,int(os.environ.get('TEST_START','2550')))
end=min(scene.frame_end,int(os.environ.get('TEST_END','2590')))
if end<start: raise RuntimeError('Invalid test frame range')
for f in range(start,end+1):
    scene.frame_set(f)
    for src,rig,mapping in pairs:
        for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
        for side,sign in [('Left',1),('Right',-1)]:
            for target,old in [('UpLeg','Thigh'),('Leg','Calf'),('Arm','Arm'),('ForeArm','Forearm')]:
                p=mapping[side+target]; q=src.pose.bones[old+str(sign)]
                direction=(rig.matrix_world.inverted().to_3x3() @ src.matrix_world.to_3x3() @ q.matrix.to_3x3() @ Vector((0,1,0))).normalized()
                current=(p.tail-p.head).normalized()
                rot=current.rotation_difference(direction)
                m=p.matrix.copy(); translation=m.translation.copy()
                m=rot.to_matrix().to_4x4()@m;m.translation=translation
                p.matrix=m;p.rotation_mode='QUATERNION'
                p.keyframe_insert(data_path='rotation_quaternion',frame=f)
                bpy.context.view_layer.update()
scene.frame_set(start)
out=Path(bpy.data.filepath).with_name('Gathering_Characters_Test.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(out))
print('CAST TEST SAVED',out)
