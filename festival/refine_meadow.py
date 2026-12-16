"""Natural meadow finishing pass. Run on the complete Gathering_Characters.blend.
Creates Gathering_Production.blend; original scenes and character assets are untouched.
"""
import bpy
from pathlib import Path
import os, math, random
from mathutils import Vector, noise

d=bpy.data
s=bpy.context.scene
src=Path(bpy.data.filepath).resolve()
out=Path(os.getenv("MEADOW_OUTPUT",str(src.with_name("Gathering_Production.blend")))).resolve()
if out==src or out.exists():raise RuntimeError(f"Choose a new output: {out}")
assert s.get("cast_bake_full_timeline") and s.get("cast_bake_count")==26, "Bake the entire cast first."
rng=random.Random(913)
col=d.collections.new("Natural meadow finishing")
s.collection.children.link(col)
def obj(n,me):
    o=d.objects.new(n,me);col.objects.link(o);return o

def rgb(c):
    return tuple((int(c[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)

def material(n,colors,scale,bump=.15,distance=.10):
    m=d.materials.new(n);m.use_nodes=True;m.diffuse_color=rgb(colors[1])
    tr=m.node_tree;ns=tr.nodes;ln=tr.links
    bs=ns.get("Principled BSDF");bs.inputs["Roughness"].default_value=.9
    bs.inputs["Specular IOR Level"].default_value=.18
    tc=ns.new("ShaderNodeTexCoord")
    tex=ns.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=scale
    tex.inputs["Detail"].default_value=4.;tex.inputs["Roughness"].default_value=.68
    ln.new(tc.outputs["Object"],tex.inputs["Vector"])
    ramp=ns.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=rgb(colors[0])
    ramp.color_ramp.elements[1].position=.83;ramp.color_ramp.elements[1].color=rgb(colors[2])
    ramp.color_ramp.elements.new(.5).color=rgb(colors[1])
    ln.new(tex.outputs["Fac"],ramp.inputs[0]);ln.new(ramp.outputs["Color"],bs.inputs["Base Color"])
    fine=ns.new("ShaderNodeTexNoise");fine.inputs["Scale"].default_value=scale*12
    fine.inputs["Detail"].default_value=2.
    ln.new(tc.outputs["Object"],fine.inputs["Vector"])
    bm=ns.new("ShaderNodeBump");bm.inputs["Strength"].default_value=bump;bm.inputs["Distance"].default_value=distance
    ln.new(fine.outputs["Fac"],bm.inputs["Height"]);ln.new(bm.outputs["Normal"],bs.inputs["Normal"])
    return m,ramp,bs

# Keep the decorative woven outer ring but turn its vast flat center into
# short, lightly trampled grassy ground, flush with the existing foot plane.
ground,_,_=material("Meadow • moss and grass",("394b25","657d36","8c9d50"),1.4,.24,.09)
short,_,_=material("Meadow • short festival grass",("515d31","79884a","a3a66c"),2.7,.16,.035)
meadow=s.objects["Meadow and channel"]
land_indices={p.material_index for p in meadow.data.polygons if abs(p.center.z+.025)<.015}
# The former terrain material is the first slot in the source meadow mesh.
if not land_indices:land_indices={0}
for i in land_indices:meadow.data.materials[i]=ground
circle=s.objects["Dance circle"]
# The large beige disk occupies the first material slot; retain all its
# patterned decorative border materials and geometry.
circle.data.materials[0]=short

# Natural leaf colours with reduced artificial self-lighting. These are
# the original detailed branching meshes, not billboard trees.
for m in d.materials:
    if not m.use_nodes or not m.name.startswith(("Natural leaf","Fir needle","Leaf","Natural bark","Blossom petal")):continue
    bs=m.node_tree.nodes.get("Principled BSDF")
    if not bs:continue
    base=bs.inputs["Base Color"]
    if not base.is_linked:
        c=list(base.default_value);mean=sum(c[:3])/3
        amount=.13 if m.name.startswith("Blossom petal") else .19
        base.default_value=tuple((x*(1-amount)+mean*amount)*.84 for x in c[:3])+(1,)
        m.diffuse_color=base.default_value
    bs.inputs["Emission Strength"].default_value=.025
    bs.inputs["Roughness"].default_value=.83

# Sculpt a continuous mountain basin with fine ridgelines and river valley.
# This replaces the giant cone silhouettes with actual graded terrain.
old=s.objects.get("Highlands")
if old:old.hide_render=True;old.hide_set(True)
def smooth(a,b,x):
    t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def bank(y):return 15+2.8*math.sin(.17*y)+.042*y
peaks=[]
for i in range(18):
    a=math.tau*i/18+rng.uniform(-.14,.14)
    radius=rng.uniform(65,104)
    peaks.append((radius*math.cos(a),radius*math.sin(a),rng.uniform(18,40),
                  rng.uniform(10,20),rng.uniform(10,21)))
def height(x,y):
    r=math.hypot(x,y)
    mask=smooth(33,57,r)
    if mask<.0001:return -.18
    # Max blend gives a chain of sharp overlapping mountain peaks.
    broad=max(h*math.exp(-(((x-px)/w)**2+((y-py)/v)**2)*.48)
              for px,py,h,w,v in peaks)
    ridges=abs(noise.fractal(Vector((x*.043,y*.043,.64)),1.1,2.1,4))
    rough=noise.fractal(Vector((x*.19,y*.19,1.73)),1.0,2.0,3)
    valley=smooth(5,17,abs(x-bank(y)-3))
    return -.18+mask*valley*(broad*(.78+.18*ridges)+4.6*ridges+1.2*rough)
n=181;extent=132
verts=[(-extent+2*extent*i/(n-1),-extent+2*extent*j/(n-1),0)
       for j in range(n) for i in range(n)]
verts=[(x,y,height(x,y)) for x,y,_ in verts]
faces=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(n-1) for i in range(n-1)]
mesh=d.meshes.new("Continuous mountainous basin");mesh.from_pydata(verts,[],faces);mesh.update()
mount=obj("Natural ridges and foothills",mesh)
for p in mesh.polygons:p.use_smooth=True
rock,ramp,bs=material("Mountain • moss, shale and distant haze",("39462f","6c745d","9b9784"),.22,.22,.6)
mesh.materials.append(rock)
tree=rock.node_tree;ns=tree.nodes;ln=tree.links
geom=ns.new("ShaderNodeNewGeometry")
sep=ns.new("ShaderNodeSeparateXYZ");ln.new(geom.outputs["Position"],sep.inputs[0])
alt=ns.new("ShaderNodeMapRange");alt.inputs["From Min"].default_value=16;alt.inputs["From Max"].default_value=35
ln.new(sep.outputs["Z"],alt.inputs["Value"])
blend=ns.new("ShaderNodeMixRGB");blend.blend_type="MIX";blend.inputs[2].default_value=rgb("a5aaa7")
ln.new(alt.outputs["Result"],blend.inputs[0]);ln.new(ramp.outputs["Color"],blend.inputs[1])
camera=ns.new("ShaderNodeCameraData")
dist=ns.new("ShaderNodeMapRange");dist.inputs["From Min"].default_value=35;dist.inputs["From Max"].default_value=150
dist.inputs["To Max"].default_value=.72;ln.new(camera.outputs["View Distance"],dist.inputs["Value"])
haze=ns.new("ShaderNodeMixRGB");haze.inputs[2].default_value=rgb("a7bccb")
ln.new(dist.outputs["Result"],haze.inputs[0]);ln.new(blend.outputs[0],haze.inputs[1]);ln.new(haze.outputs[0],bs.inputs["Base Color"])

# Deep, gently rippled river surface. Preserve the existing glint animation
# and waterfall geometry; the surface material uses animated 4D noise.
water,wramp,wbs=material("River • moving blue-green water",("123e4a","28636f","63969a"),2.6,.18,.035)
wbs.inputs["Roughness"].default_value=.24
wbs.inputs["Metallic"].default_value=.08
wbs.inputs["IOR"].default_value=1.333
wbs.inputs["Specular IOR Level"].default_value=.43
for node in water.node_tree.nodes:
    if node.type=="TEX_NOISE":
        node.noise_dimensions="4D"
        for f,v in ((1651,0),(4515,10.0)):
            node.inputs["W"].default_value=v;node.inputs["W"].keyframe_insert("default_value",frame=f)
for i in range(len(meadow.data.materials)):
    if i not in land_indices:meadow.data.materials[i]=water
waterfall=s.objects.get("Waterfall")
if waterfall:
    waterfall.data.materials[0]=rock
    for i,m in enumerate(list(waterfall.data.materials)):
        if m and m.name=="Valley.001":waterfall.data.materials[i]=water
# A second, low-cost forest layer follows the rugged foothills rather than
# floating on their slopes. Reuse the original Riverlight tree geometry.
forest_count=0
for kind,num in (("Alpine fir",350),("Orchard • 00",100)):
    prototype=next((o for o in s.objects if o.type=="MESH" and o.name.startswith(kind)),None)
    if not prototype:continue
    points=[]
    for _ in range(num*4):
        a=rng.uniform(0,math.tau);r=math.sqrt(rng.uniform(36**2,89**2))
        x,y=r*math.cos(a),r*math.sin(a);z=height(x,y)
        if z>19 or abs(x-bank(y)-3)<8:continue
        points.append((x,y,z-.16))
        if len(points)==num:break
    me=d.meshes.new("Foothill forest seed points");me.from_pydata(points,[],[])
    bed=obj(f"Foothill forest • {kind}",me)
    ng=d.node_groups.new(bed.name,"GeometryNodeTree")
    for k in ("INPUT","OUTPUT"):ng.interface.new_socket(name="Geometry",in_out=k,socket_type="NodeSocketGeometry")
    nn=ng.nodes;lk=ng.links
    inp=nn.new("NodeGroupInput");dest=nn.new("NodeGroupOutput")
    info=nn.new("GeometryNodeObjectInfo");info.transform_space="ORIGINAL";info.inputs["Object"].default_value=prototype
    ins=nn.new("GeometryNodeInstanceOnPoints")
    rot=nn.new("FunctionNodeRandomValue");rot.data_type="FLOAT_VECTOR"
    rot.inputs[0].default_value=(0,0,-math.pi);rot.inputs[1].default_value=(0,0,math.pi)
    size=nn.new("FunctionNodeRandomValue");size.data_type="FLOAT_VECTOR"
    size.inputs[0].default_value=(.38,.38,.44);size.inputs[1].default_value=(.79,.79,.82)
    lk.new(inp.outputs[0],ins.inputs["Points"]);lk.new(info.outputs["Geometry"],ins.inputs["Instance"])
    lk.new(rot.outputs["Value"],ins.inputs["Rotation"]);lk.new(size.outputs["Value"],ins.inputs["Scale"])
    lk.new(ins.outputs["Instances"],dest.inputs[0])
    bed.modifiers.new("Instanced forest","NODES").node_group=ng
    forest_count+=len(points)

# Grass tuft prototypes: bent tapering blades with real three-dimensional
# cross sections. Wind at three different phases is baked in editable shape keys.
grassmat=[]
for i,c in enumerate(("586d2e","789044","4a632b","8c9c51")):
    m=d.materials.new(f"Grass blade {i+1}");m.use_nodes=True;m.diffuse_color=rgb(c)
    p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=rgb(c)
    p.inputs["Roughness"].default_value=.92;p.inputs["Specular IOR Level"].default_value=.12
    grassmat.append(m)

def tuft(i,short):
    vertices=[];polys=[];materials=[]
    for j in range(5):
        a=rng.uniform(0,math.tau);h=rng.uniform(.026,.061) if short else rng.uniform(.075,.21)
        width=rng.uniform(.003,.006) if short else rng.uniform(.004,.012)
        root=Vector((rng.uniform(-.035,.035),rng.uniform(-.035,.035),0))
        across=Vector((math.cos(a),math.sin(a),0))*width
        bend=Vector((-math.sin(a),math.cos(a),0))*h*rng.uniform(.25,.7)
        base=len(vertices)
        for z,w in ((0,1),(.36,.82),(.72,.50),(1,0)):
            p=root+Vector((0,0,h*z))+bend*z*z
            vertices.extend((p+across*w,p-across*w))
        for k in range(3):
            polys.append((base+2*k,base+2*k+1,base+2*k+3,base+2*k+2))
            materials.append(rng.randrange(len(grassmat)))
    me=d.meshes.new(f"Tuft prototype {i}");me.from_pydata(vertices,[],polys)
    for m in grassmat:me.materials.append(m)
    me.polygons.foreach_set("material_index",materials)
    o=obj(f"Grass specimen {i}",me);o.location.z=-100
    o.shape_key_add(name="Still");wind=o.shape_key_add(name="Wind")
    for v in wind.data:
        v.co.x+=v.co.z**1.4*(.8 if short else .5);v.co.y+=v.co.z**1.4*.28
    for frame,value in ((1,0),(17+i*3,1),(40+i*3,.18),(64+i*3,0)):
        wind.value=value;wind.keyframe_insert("value",frame=frame)
    for fc in me.shape_keys.animation_data.action.fcurves:fc.modifiers.new("CYCLES")
    return o

def scatter(i,short,points):
    specimen=tuft(i,short)
    me=d.meshes.new("Meadow grass seeds");me.from_pydata(points,[],[])
    bed=obj(f"{'Short meadow' if short else 'Tall meadow'} wind grass {i}",me)
    ng=d.node_groups.new(bed.name,"GeometryNodeTree")
    for k in ("INPUT","OUTPUT"):ng.interface.new_socket(name="Geometry",in_out=k,socket_type="NodeSocketGeometry")
    nn=ng.nodes;lk=ng.links
    inp=nn.new("NodeGroupInput");dest=nn.new("NodeGroupOutput")
    info=nn.new("GeometryNodeObjectInfo");info.transform_space="ORIGINAL"
    info.inputs["Object"].default_value=specimen
    ins=nn.new("GeometryNodeInstanceOnPoints")
    random_rotation=nn.new("FunctionNodeRandomValue");random_rotation.data_type="FLOAT_VECTOR"
    random_rotation.inputs[0].default_value=(0,0,-math.pi);random_rotation.inputs[1].default_value=(0,0,math.pi)
    random_scale=nn.new("FunctionNodeRandomValue");random_scale.data_type="FLOAT_VECTOR"
    random_scale.inputs[0].default_value=(.75,.75,.75);random_scale.inputs[1].default_value=(1.25,1.25,1.3)
    lk.new(inp.outputs[0],ins.inputs["Points"]);lk.new(info.outputs["Geometry"],ins.inputs["Instance"])
    lk.new(random_rotation.outputs["Value"],ins.inputs["Rotation"]);lk.new(random_scale.outputs["Value"],ins.inputs["Scale"])
    lk.new(ins.outputs["Instances"],dest.inputs[0])
    bed.modifiers.new("Instanced meadow blades","NODES").node_group=ng
    return len(points)

count=0
for i in range(6):
    is_short=i<3
    points=[]
    for j in range(2100 if is_short else 3600):
        a=rng.uniform(0,math.tau)
        r=math.sqrt(rng.uniform(.0,4.91**2)) if is_short else math.sqrt(rng.uniform(6.15**2,29**2))
        x,y=r*math.cos(a),r*math.sin(a)
        if not is_short and bank(y)-.3<x<bank(y)+6.3:continue
        points.append((x,y,.005 if is_short else -.022))
    count+=scatter(i,is_short,points)
# Softer sun fill preserves the scene's animated sunset keyframes.
fill=s.objects.get("Sky fill")
if fill:fill.data.energy=.67
world=s.world
if world and world.use_nodes:
    bg=world.node_tree.nodes.get("Background")
    if bg:bg.inputs["Strength"].default_value=.38
# The percussion close-up was very tight on the heads; retain its movement,
# but widen its field of view a little at its two authored shot endpoints.
camera=s.camera
if camera and camera.data.animation_data:
    for fc in camera.data.animation_data.action.fcurves:
        if fc.data_path=="lens":
            for k in fc.keyframe_points:
                if round(k.co.x) in (2321,2550):k.co.y=26
            fc.update()
s["natural_meadow_finish"]=True
s["natural_meadow_grass_instances"]=count
s["natural_meadow_forest_instances"]=forest_count
s.frame_set(2570)
bpy.context.view_layer.update()
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
print("MEADOW SAVED",out,"GRASS INSTANCES",count,"FOREST INSTANCES",forest_count,flush=True)
