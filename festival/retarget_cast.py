"""Bake the supplied four Mixamo characters over Gathering's original performance.
Run: Blender -b --factory-startup Gathering.blend --python-exit-code 1 -P retarget_cast.py
Use CAST_START/CAST_END, CAST_LIMIT and CAST_OUTPUT for a separate short test.
Source scene and character libraries are never overwritten.
"""
import bpy
import math
import os
import json
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion

V = Vector
I = Matrix.Identity(4)
scene = bpy.context.scene
folder = Path(__file__).resolve().parent
source = Path(bpy.data.filepath).resolve()
if not bpy.data.filepath or source.name != 'Gathering.blend':
    raise RuntimeError("Open the original Gathering.blend, not a previous cast test.")
start = int(os.getenv("CAST_START", str(scene.frame_start)))
end = int(os.getenv("CAST_END", str(scene.frame_end)))
step = int(os.getenv("CAST_STEP", "2"))
limit = int(os.getenv("CAST_LIMIT", "26"))
offset = int(os.getenv("CAST_OFFSET", "0"))
if not (scene.frame_start <= start <= end <= scene.frame_end and step in (1, 2, 3, 4, 5)
        and 0 <= offset < 26 and 1 <= limit <= 26-offset):
    raise ValueError("Invalid CAST range, step, offset or limit")
full = (start, end, offset, limit) == (scene.frame_start, scene.frame_end, 0, 26)
out = Path(os.getenv("CAST_OUTPUT", str(source.with_name(
    "Gathering_Characters.blend" if full else "Gathering_Characters_Test_v3.blend")))).resolve()
if out == source or out.exists():
    raise RuntimeError(f"Output already exists or is the source: {out}. Choose CAST_OUTPUT.")
models = sorted((folder / "assets/characters/source").glob("Ch*_nonPBR.blend"))
if [p.stem for p in models] != [f"Ch{x}_nonPBR" for x in ("01","02","13","37")]:
    raise RuntimeError("Expected Ch01, Ch02, Ch13 and Ch37 imported .blend libraries.")
sources = sorted((o for o in scene.objects if o.type=="ARMATURE" and o.name.startswith("Rig • ")),
                 key=lambda o: o.name)
if len(sources) != 26:
    raise RuntimeError(f"Expected 26 original performers; found {len(sources)}")
sources = sources[offset:offset+limit]
required_source = {"Chest","Head"} | {part+str(s) for s in (-1,1) for part in
    ("Thigh","Calf","Shoe","Arm","Forearm","Hand")}
for src in sources:
    if not src.parent or required_source - set(src.pose.bones.keys()):
        raise RuntimeError(f"Unexpected original rig: {src.name}")

# Preserve every existing camera, drum, effect, environment and soundtrack.
# Sample source rigs first so no newly animated meshes enter the evaluation loop.
frames = set(range(start,end+1,step)) | {start,end}
for src in sources:
    action = src.animation_data.action
    for curve in action.fcurves:
        for key in curve.keyframe_points:
            f=int(round(key.co.x))
            if start<=f<=end: frames.add(f)
frames=sorted(frames)
samples=[[] for _ in sources]
for i,f in enumerate(frames):
    if i%200==0: print("SAMPLING",i,"/",len(frames),flush=True)
    scene.frame_set(f)
    for src, seq in zip(sources,samples):
        local=src.parent.matrix_world.inverted() @ src.matrix_world
        seq.append({n:local@src.pose.bones[n].matrix for n in required_source})
scene.frame_set(start)
print("SOURCE MOTION",len(frames),"samples,",len(sources),"performers",flush=True)

def suffix(name):
    return name.rsplit(":",1)[-1]

def cardinal(v):
    axis=max(range(3),key=lambda i:abs(v[i]))
    q=V((0,0,0)); q[axis]=1 if v[axis]>=0 else -1
    return q

def load_model(path):
    # Import each unique model only once. Copies share the original mesh,
    # material, image and armature datablocks; object-level poses stay independent.
    with bpy.data.libraries.load(str(path),link=False) as (a,b):
        b.objects=a.objects
    objects=[o for o in b.objects if o]
    temp=bpy.data.collections.new("Cast asset preparation")
    scene.collection.children.link(temp)
    for o in objects: temp.objects.link(o)
    rigs=[o for o in objects if o.type=="ARMATURE"]
    if len(rigs)!=1: raise RuntimeError(f"{path.name}: expected one rig")
    rig=rigs[0]
    for o in objects: o.animation_data_clear()
    for p in rig.pose.bones: p.matrix_basis=I
    bpy.context.view_layer.update()
    bones={suffix(p.name):p for p in rig.pose.bones}
    needed={"Hips","Head","Spine","Spine1","Spine2","Neck"} | {
        side+part for side in ("Left","Right") for part in
        ("Arm","ForeArm","Hand","UpLeg","Leg","Foot","ToeBase")}
    if needed - bones.keys(): raise RuntimeError(f"{path.name}: missing {needed-bones.keys()}")
    def head(n): return rig.matrix_world @ bones[n].bone.head_local
    up=cardinal(head("Head")-head("Hips"))
    left=cardinal(head("LeftArm")-head("RightArm"))
    if abs(up.dot(left))>.1: raise RuntimeError(f"Ambiguous orientation: {path.name}")
    back=up.cross(left)
    orient=Matrix((left,back,up)).to_4x4()
    meshes=[o for o in objects if o.type=="MESH"]
    if not meshes: raise RuntimeError(f"No skin meshes in {path.name}")
    bounds=[orient @ o.matrix_world @ V(c) for o in meshes for c in o.bound_box]
    lo=min(p.z for p in bounds); hi=max(p.z for p in bounds)
    if not 0.01<hi-lo<1000: raise RuntimeError(f"Invalid model height: {path.name}")
    scale=1.84/(hi-lo)
    hip=orient@head("Hips")
    normalize=Matrix.Scale(scale,4) @ Matrix.Translation(V((-hip.x,-hip.y,-lo))) @ orient
    transforms={o:normalize@o.matrix_world for o in [rig]+meshes}
    rest={n:transforms[rig]@p.bone.matrix_local for n,p in bones.items()}
    parents={n:suffix(p.parent.name) if p.parent else None for n,p in bones.items()}
    # Validate that the anatomical forward direction is the same as the dance rig.
    for side in ("Left","Right"):
        if rest[side+"ToeBase"].translation.y >= rest[side+"Foot"].translation.y:
            raise RuntimeError(f"{path.name}: feet do not face forward")
    if not rest["Head"].translation.z > rest["Hips"].translation.z:
        raise RuntimeError(f"{path.name}: reversed vertical axis")
    for o in meshes:
        if not any(m.type=="ARMATURE" and m.object==rig for m in o.modifiers):
            raise RuntimeError(f"{o.name}: no matching armature modifier")
    # The supplied non-PBR FBX files import with metallic=0.5, which makes
    # skin, hair and ordinary fabric appear unnaturally reflective. Retain
    # all diffuse/normal and alpha maps; use a non-metallic surface and a
    # sensible roughness range for their shared atlas materials.
    materials={m for o in meshes for m in o.data.materials if m and m.use_nodes}
    for material in materials:
        tree=material.node_tree
        for node in list(tree.nodes):
            if node.type!="BSDF_PRINCIPLED": continue
            metallic=node.inputs["Metallic"]
            for link in list(metallic.links): tree.links.remove(link)
            metallic.default_value=0.0
            rough=node.inputs["Roughness"]
            if rough.is_linked:
                link=rough.links[0]; origin=link.from_socket
                tree.links.remove(link)
                remap=tree.nodes.new("ShaderNodeMapRange")
                remap.label="Natural skin and cloth roughness"
                remap.clamp=True
                remap.inputs["To Min"].default_value=.40
                remap.inputs["To Max"].default_value=.82
                tree.links.new(origin,remap.inputs["Value"])
                tree.links.new(remap.outputs["Result"],rough)
            else: rough.default_value=.62
            spec=node.inputs.get("Specular IOR Level")
            if spec and not spec.is_linked:spec.default_value=.30
    # No temporary imported objects may appear in the movie.
    for o in objects: temp.objects.unlink(o)
    bpy.data.collections.remove(temp)
    print("MODEL",path.name,"height",round(hi-lo,3),"meshes",len(meshes),
          "tri/quad faces",sum(len(o.data.polygons) for o in meshes),flush=True)
    return dict(objects=objects,rig=rig,meshes=meshes,transforms=transforms,
                rest=rest,parents=parents)

def spawn(asset,src,index):
    col=bpy.data.collections.new(f"Human cast • {index:02d}")
    scene.collection.children.link(col)
    clones={}
    for old in [asset["rig"]]+asset["meshes"]:
        new=old.copy()
        new.animation_data_clear()
        new.name=f"Cast {index:02d} • {old.name}"
        col.objects.link(new)
        new.parent=src.parent
        new.parent_type="OBJECT"
        new.matrix_parent_inverse=I
        new.matrix_basis=asset["transforms"][old]
        new.hide_render=False; new.hide_viewport=False
        new.hide_set(False)
        clones[old]=new
    rig=clones[asset["rig"]]
    for old in asset["meshes"]:
        for mod in clones[old].modifiers:
            if mod.type=="ARMATURE": mod.object=rig
    for o in src.parent.children:
        if o.type=="MESH" and o not in clones.values():
            if any(m.type=="ARMATURE" and m.object==src for m in o.modifiers):
                o.hide_render=True
                o.hide_set(True)
    return rig,clones

class Pose:
    """Explicit FK in normalized performer-local coordinates (no scene updates per bone)."""
    def __init__(self,asset):
        self.rest=asset["rest"]; self.parents=asset["parents"]
        self.local={n:self.rest[p].inverted()@m if p else m.copy()
                    for n,m in self.rest.items() for p in [self.parents[n]]}
        self.basis={};self.cache={}
    def at(self,n):
        if n not in self.cache:
            p=self.parents[n]
            m=self.local[n] @ self.basis.get(n,I)
            self.cache[n]=self.at(p)@m if p else m
        return self.cache[n]
    def set(self,n,m):
        p=self.parents[n]
        self.basis[n]=self.local[n].inverted() @ (self.at(p).inverted()@m if p else m)
        self.cache.clear()
    def aim(self,n,child,goal):
        m=self.at(n).copy(); p=m.translation.copy()
        old=self.at(child).translation-p; new=goal-p
        if min(old.length,new.length)<1e-6: return
        m=old.normalized().rotation_difference(new.normalized()).to_matrix().to_4x4()@m
        m.translation=p;self.set(n,m)
    def absolute(self,n,rot):
        m=rot.to_matrix().to_4x4()@self.rest[n]
        m.translation=self.at(n).translation.copy();self.set(n,m)

def ik(a,target,pole,l1,l2):
    delta=target-a
    dist=delta.length
    axis=delta.normalized() if dist>1e-7 else V((0,-1,0))
    reach=max(abs(l1-l2)+.0001,min(l1+l2-.0001,dist))
    b=a+axis*reach
    along=(l1*l1-l2*l2+reach*reach)/(2*reach)
    normal=pole-a;normal-=axis*normal.dot(axis)
    if normal.length<1e-6: normal=axis.orthogonal()
    knee=a+axis*along+normal.normalized()*math.sqrt(max(0,l1*l1-along*along))
    return knee,b,(target-b).length

def animate(asset,src,rig,seq):
    pose=Pose(asset)
    rest=asset["rest"]
    rs={n:m.translation.copy() for n,m in rest.items()}
    sides=(("Left",1),("Right",-1))
    drums=src.parent.name.startswith("drums")
    lengths={}
    for side,h in sides:
        for chain in (("UpLeg","Leg","Foot"),("Arm","ForeArm","Hand")):
            a,b,c=[side+n for n in chain]
            lengths[(side,chain[0])]=((rs[b]-rs[a]).length,(rs[c]-rs[b]).length)
    curves={};prev={};foot_err=0;hand_err=0;contact_err=0;contacts=0
    wanted={"Hips","Spine","Spine1","Spine2","Head"}|{side+part for side,h in sides for part in
        ("Arm","ForeArm","Hand","UpLeg","Leg","Foot")}
    pmap={suffix(p.name):p for p in rig.pose.bones}
    for p in rig.pose.bones: p.matrix_basis=I;p.rotation_mode="QUATERNION"
    for samples in seq:
        pose.basis.clear();pose.cache.clear()
        t={n:m.translation for n,m in samples.items()}
        chest=samples["Chest"].to_quaternion()
        rootpos=rs["Hips"]+t["Chest"]-V((0,.006,.887))
        rootpos.z-=.09 if not drums else .16
        if drums: rootpos.y-=.035
        hiprot=Quaternion().slerp(chest,.45)
        hipmat=hiprot.to_matrix().to_4x4()@rest["Hips"];hipmat.translation=rootpos
        pose.set("Hips",hipmat)
        feet={}
        # Keep the source footlift and jump, using each shoe's own rest clearance.
        for side,h in sides:
            feet[side]=rs[side+"Foot"]+t["Shoe"+str(h)]-V((h*.155,0,.096))
        # Make the stance reachable without stretching thigh/shin bones.
        # Lower the pelvis if a planted ankle is beyond reach.
        lower=0
        for side,h in sides:
            hip=pose.at(side+"UpLeg").translation
            diff=hip-feet[side]; l1,l2=lengths[(side,"UpLeg")]
            maxz=math.sqrt(max(.001,(l1+l2-.015)**2-diff.xy.length_squared))
            lower=max(lower,diff.z-maxz)
        if lower>0:
            hipmat.translation.z-=lower
            pose.set("Hips",hipmat)
        torso=chest
        if drums: torso=Quaternion((1,0,0),.20)@torso
        # Distribute torso roll; head follows the original head turn/nod.
        for n,factor in (("Spine",.60),("Spine1",.80),("Spine2",1.0)):
            pose.absolute(n,Quaternion().slerp(torso,factor))
        pose.absolute("Head",samples["Head"].to_quaternion())
        for side,h in sides:
            a,b,c=[side+n for n in ("UpLeg","Leg","Foot")]
            l1,l2=lengths[(side,"UpLeg")]
            k,ankle,err=ik(pose.at(a).translation,feet[side],t["Calf"+str(h)],l1,l2)
            foot_err=max(foot_err,err)
            pose.aim(a,b,k);pose.aim(b,c,ankle);pose.absolute(c,Quaternion())
            a,b,c=[side+n for n in ("Arm","ForeArm","Hand")]
            l1,l2=lengths[(side,"Arm")]
            target=t["Hand"+str(h)].copy()
            if drums:
                # Original target is the palm center; put the wrist behind it,
                # with fingers pointing toward the drumhead.
                target.y+=.085
                target.z-=.008
            else:
                # Keep intention of the original clap/gesture, compensating
                # for changed torso and shoulder proportions.
                shoulder=pose.at(a).translation
                source_shoulder=t["Arm"+str(h)]
                target.z+=shoulder.z-source_shoulder.z
                # Wide gestures preserve their shape at the shorter human arm
                # length. Keep near-centre gestures aimed at the clap target.
                scaled=shoulder+(t["Hand"+str(h)]-source_shoulder)*min(1.,(l1+l2)*.97/.652)
                wide=max(0.,min(1.,(abs(t["Hand"+str(h)].x)-.12)/.25))
                target=target.lerp(scaled,wide)
            elbow,wrist,err=ik(pose.at(a).translation,target,t["Forearm"+str(h)],l1,l2)
            hand_err=max(hand_err,err)
            pose.aim(a,b,elbow);pose.aim(b,c,wrist)
            rest_dir=rest[c].to_3x3()@V((0,1,0))
            if drums:
                # Rotate horizontally from the T-pose while retaining palm roll.
                xy=V((rest_dir.x,rest_dir.y,0)).normalized()
                angle=math.atan2(-1.,0.)-math.atan2(xy.y,xy.x)
                pose.absolute(c,Quaternion((0,0,1),angle))
                if t["Hand"+str(h)].z<1.015:
                    contact_err=max(contact_err,err);contacts+=1
            else:
                direction=(wrist-elbow).normalized()
                pose.absolute(c,rest_dir.normalized().rotation_difference(direction))
        for n in sorted(wanted):
            loc,q,scale=pose.basis.get(n,I).decompose()
            if n in prev and q.dot(prev[n])<0:q.negate()
            prev[n]=q.copy()
            props={"rotation_quaternion":q}
            if n=="Hips":props["location"]=loc
            for prop,values in props.items():
                path=pmap[n].path_from_id(prop)
                for i,value in enumerate(values):curves.setdefault((path,i),[]).append(float(value))
    rig.animation_data_create()
    action=bpy.data.actions.new(rig.name+" • performance")
    rig.animation_data.action=action
    for (path,index),values in curves.items():
        fc=action.fcurves.new(path,index=index)
        fc.keyframe_points.add(len(frames))
        fc.keyframe_points.foreach_set("co",[v for pair in zip(frames,values) for v in pair])
        for key in fc.keyframe_points:key.interpolation="LINEAR"
        fc.update()
    if hasattr(rig.animation_data,"action_slot") and rig.animation_data.action_slot is None:
        rig.animation_data.action_slot=action.slots[0]
    return {"name":rig.name,"role":src.parent.name,"frames":len(frames),
            "max_ankle_goal_error_m":round(foot_err,4),
            "max_wrist_goal_error_m":round(hand_err,4),
            "drum_contact_samples":contacts,"max_drum_wrist_goal_error_m":round(contact_err,4)}

assets=[load_model(p) for p in models]
report=[]
for i,(src,seq) in enumerate(zip(sources,samples),start=offset):
    asset=assets[i%len(assets)]
    rig,objects=spawn(asset,src,i)
    item=animate(asset,src,rig,seq)
    report.append(item)
    print("BAKED",json.dumps(item),flush=True)
# Remove only the temporary source objects; shared data remain in the live cast.
for asset in assets:
    for o in asset["objects"]: bpy.data.objects.remove(o,do_unlink=True)
scene.frame_set(start)
bpy.context.view_layer.update()
bpy.ops.file.pack_all()
scene["cast_bake_start"]=start
scene["cast_bake_end"]=end
scene["cast_bake_count"]=limit
scene["cast_bake_full_timeline"]=full
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
report_path=out.with_suffix(".json")
report_path.write_text(json.dumps({"source":str(source),"scene":str(out),"start":start,"end":end,
    "complete_cast_and_timeline":full,"performers":report},indent=2))
print("CAST SAVED",out,"REPORT",report_path,flush=True)
