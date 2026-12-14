"""Run with blender -b Blossom.blend --python-exit-code 1 -P nature.py."""
import bpy as b, random as R, os
from math import *
from mathutils import Vector as V
import numpy as np

R.seed(710)
u, pick = R.uniform, R.choice
d, scene = b.data, b.context.scene
scene.frame_set(1)
land, river, wildlife = [next(c for c in d.collections if c.name.startswith(k)) for k in ['01','02','05']]

def obj(name, mesh, group):
    o = d.objects.new(name,mesh)
    group.objects.link(o)
    return o

def linear(block, cycle=False):
    for fc in block.animation_data.action.fcurves:
        for key in fc.keyframe_points:
            key.interpolation='LINEAR'
        if cycle:
            fc.modifiers.new('CYCLES')

def material(name,color,ambient=.39):
    m=d.materials.new(name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    tree=m.node_tree
    tree.nodes.clear()
    new=tree.nodes.new
    link=tree.links.new
    diff=new('ShaderNodeBsdfDiffuse')
    diff.inputs[0].default_value=(*color,1)
    em=new('ShaderNodeEmission')
    em.inputs[0].default_value=(*color,1)
    em.inputs[1].default_value=ambient
    add=new('ShaderNodeAddShader')
    out=new('ShaderNodeOutputMaterial')
    diff.location=(-420,160); em.location=(-420,-60); add.location=(-180,80)
    link(diff.outputs[0],add.inputs[0]);link(em.outputs[0],add.inputs[1])
    link(add.outputs[0],out.inputs[0])
    return m

bark=material('Walnut bark',(.13,.056,.021))
leaves=[material('Spring leaf',col,.56) for col in [(.026,.105,.021),(.06,.23,.027),(.19,.39,.028),(.39,.56,.058),(.49,.69,.084)]]
petals=[material('Cherry flower',col,.78) for col in [(.56,.045,.105),(.97,.145,.27),(1,.37,.48),(1,.68,.62)]]
needles=[material('Fir needles',col,.52) for col in [(.014,.066,.039),(.035,.135,.048),(.081,.24,.063),(.21,.36,.048)]]
verts,faces,mats=[],[],[]
def poly(points,m):
    faces.append(tuple(range(len(verts),len(verts)+len(points))))
    verts.extend(points)
    mats.append(m)
def mesh(name):
    data=d.meshes.new(name)
    data.from_pydata(verts,[],faces)
    ids=dict.fromkeys(mats)
    for i,m in enumerate(ids):
        data.materials.append(m);ids[m]=i
    data.polygons.foreach_set('material_index',[ids[m] for m in mats])
    verts.clear();faces.clear();mats.clear()
    return data
def radial(a,r,z):
    return V((r*cos(a),r*sin(a),z))
def branch(a,b,r,t,m=bark,n=6):
    axis=(b-a).normalized()
    side=axis.orthogonal().normalized()
    front=axis.cross(side)
    ring=[side*cos(tau*i/n)+front*sin(tau*i/n) for i in range(n)]
    for i,v in enumerate(ring):
        w=ring[i-1]
        poly([a+w*r,a+v*r,b+v*t,b+w*t],m)

def crown(index,flower):
    base=V((0,0,-.38))
    joint=V((u(-.17,.17),u(-.17,.17),1.95))
    branch(base,joint,.29,.16,n=10)
    for k in range(9):
        a=k*2.4+u(-.19,.19)
        bend=joint+radial(a,u(.38,1.18),u(.38,1.48))
        branch(joint,bend,.125,.079)
        for j in range(4):
            phi=a+u(-1.35,1.35)
            tip=bend+radial(phi,u(.55,1.51),u(.63,2.23))
            branch(bend,tip,.068,.019)
            for l in range(4):
                end=tip+radial(phi+l*1.8,u(.27,.87),u(-.21,.91))
                branch(tip,end,.022,.004,n=4)
                palette=petals if flower and u(0,1)<.77 else leaves
                for z in range(48):
                    ang=u(0,tau); h=u(-1,1)
                    p=end+radial(ang,sqrt(1-h*h)*u(.18,.74),h*.55)
                    width=u(.07,.18)
                    side=radial(ang+pi/2,width,u(-.06,.06))
                    axis=radial(ang,width*1.65,u(-.18,.18))
                    col=palette[max(0,min(len(palette)-1,int((h+1)*1.85+u(-.7,.7))))]
                    poly([p-axis,p+side,p+axis,p-side],col)
    return mesh('Orchard • %02d'%index)

def fir(i):
    branch(V((0,0,-1)),V((0,0,10)),.22,.028)
    for k in range(50):
        z=1.55+k*.165; a=2.4*k; length=(10.2-z)*u(.19,.32)
        root=V((0,0,z))
        tip=root+radial(a,length,-.28*length+.12)
        for j in range(6):
            p=root.lerp(tip,j/6)
            q=root.lerp(tip,(j+1)/6)
            for side in [-1,1]:
                v=p+radial(a+side*.88,length*(1-j/6)*u(.38,.68),-.38)
                poly([p,v,q+V((0,0,.28))],pick(needles[:3]))
                poly([v,q+V((0,0,.28)),q+radial(a+side*.42,.28,-.25)],pick(needles[1:]))
    return mesh('Alpine fir %02d'%i)

orchard=[crown(i,i>=4) for i in range(8)]
firs=[fir(i) for i in range(5)]
for o in list(scene.objects):
    if o.name.startswith(('Plane tree','Sakura')):
        o.data=pick(orchard[4:] if o.name.startswith('Sakura') else orchard[:4])
        o.rotation_euler.z=u(0,tau)
        if 56<o.location.x<76:
            o.scale.x=o.scale.y=.74
    elif o.name.startswith(('Swifts','Pearl clouds')):
        d.objects.remove(o,do_unlink=True)
    elif o.name.startswith('Cedar forest'):
        # Each old pair of seven-sided cones occupies 56 vertices.
        points=o.data.vertices
        for j in range(0,len(points),56):
            tip=points[j+30].co.copy()
            base=points[j].co.z
            height=tip.z-base
            if abs(tip.x)>144 and u(0,1)<.56:continue
            tree=obj('Fir',pick(firs),land)
            tree.location=(tip.x,tip.y,base)
            tree.rotation_euler.z=u(0,tau)
            tree.scale=(height*.108,height*.108,height*.1)
        d.objects.remove(o,do_unlink=True)

# Sky. Sample wind-advected fractal noise along sky rays on two layers.
tree=scene.world.node_tree
new=tree.nodes.new
link=tree.links.new
bg=tree.nodes['Background']
mix=bg.inputs[0].links[0].from_node
sky=mix.inputs[1].links[0].from_socket
direction=next(x for x in tree.nodes if x.type=='TEX_COORD').outputs['Generated']
for layer,scale in enumerate([4.6,9.2]):
    y=680+layer*510
    coord=new('ShaderNodeVectorMath');coord.operation='MULTIPLY';coord.location=(-1600,y)
    coord.inputs[1].default_value=(1,1,2.55 if layer==0 else 4)
    link(direction,coord.inputs[0])
    wind=new('ShaderNodeVectorMath');wind.operation='ADD';wind.location=(-1390,y)
    link(coord.outputs[0],wind.inputs[0])
    for f,t in [(1,0),(2460,-.42-layer*.34)]:
        wind.inputs[1].default_value=(t,0,0);wind.inputs[1].keyframe_insert('default_value',frame=f)
    noise=new('ShaderNodeTexNoise');noise.location=(-1170,y)
    link(wind.outputs[0],noise.inputs[0])
    for key,v in zip(['Scale','Detail','Roughness','Distortion'],[scale,7,.57,.24]):
        noise.inputs[key].default_value=v
    ramp=new('ShaderNodeValToRGB');ramp.location=(-920,y)
    link(noise.outputs[0],ramp.inputs[0])
    cr=ramp.color_ramp
    cr.elements[0].position=.482+layer*.06;cr.elements[1].position=.586+layer*.06
    cr.elements[1].color=(1,1,1,1) if layer==0 else (.48,.48,.48,1)
    shade=new('ShaderNodeValToRGB');shade.location=(-920,y+240)
    link(noise.outputs[0],shade.inputs[0])
    shade.color_ramp.elements[0].position=.49
    shade.color_ramp.elements[0].color=(.43,.58,.82,1)
    shade.color_ramp.elements[1].position=.638
    shade.color_ramp.elements[1].color=(3.75,3.37,2.91,1)
    cloud=new('ShaderNodeMixRGB');cloud.location=(-555,y)
    link(ramp.outputs[0],cloud.inputs[0]);link(sky,cloud.inputs[1]);link(shade.outputs[0],cloud.inputs[2])
    sky=cloud.outputs[0]
link(sky,mix.inputs[1])

# Finite moving wave patch over the deeper basin.
basin=d.objects['Tidal basin']
basin.location.z=-.28
water=d.materials['Estuary']
tree=water.node_tree
new=tree.nodes.new;link=tree.links.new
noise=next(n for n in tree.nodes if n.type=='TEX_NOISE')
mapping=noise.inputs['Vector'].links[0].from_node
mapping.inputs[1].default_value=(.86,3.7,1)
flow=new('ShaderNodeVectorMath');flow.operation='ADD';flow.location=(-1600,700)
link(mapping.inputs[0].links[0].from_socket,flow.inputs[0])
link(flow.outputs[0],mapping.inputs[0])
for f,y in [(1,0),(2460,-43)]:
    flow.inputs[1].default_value=(0,y,0);flow.inputs[1].keyframe_insert('default_value',frame=f)
linear(tree)
next(n for n in tree.nodes if n.type=='BUMP').inputs['Distance'].default_value= .019
reflect=next(n for n in tree.nodes if n.bl_idname in ['ShaderNodeBsdfAnisotropic','ShaderNodeBsdfGlossy'])
reflect.inputs[0].default_value=(.36,.49,.57,1)
em=next(n for n in tree.nodes if n.type=='EMISSION' and n.location.x < -200)
em.inputs[0].default_value=(.008,.205,.215,1)
em.inputs[1].default_value=.72
summed=new('ShaderNodeAddShader');summed.location=(260,510)
link(em.outputs[0],summed.inputs[0]);link(reflect.outputs[0],summed.inputs[1])
link(summed.outputs[0],next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
nx,ny=143,1151
x,y=np.meshgrid(np.linspace(-58,58,nx),np.linspace(-608,312,ny))
wave=d.meshes.new('River wave field')
points=np.stack([x.ravel(),y.ravel(),np.zeros(x.size)],axis=1).astype('f')
wave.from_pydata(points.tolist(),[],[(i,i+1,i+nx+1,i+nx) for i in range(nx*(ny-1)) if (i+1)%nx])
wave.materials.append(water)
wave.polygons.foreach_set('use_smooth',np.ones(len(wave.polygons),dtype=bool))
surface=obj('Running current',wave,river)
surface.shape_key_add(name='Rest')
for j in range(4):
    key=surface.shape_key_add(name='Current %d'%j)
    p=tau*j/4
    points[:,2]=(.042*np.sin(.59*x+.94*y-p+1.7*np.sin(.21*x+.22*y))+.035*np.cos(.87*x-1.6*y+p+1.4*np.sin(.16*y))+.038*np.sin(.26*x+.47*y-p+.84*np.sin(.63*x-.39*y))).ravel()
    key.data.foreach_set('co',points.ravel())
    for k in range(5):
        key.value=float(j==k%4);key.keyframe_insert('value',frame=1+k*17)
linear(wave.shape_keys,True)

# River gulls have a shaped body, forked tail and independent wing joints.
snow=material('Ivory feathers',(.99,.96,.83),.89)
slate=material('Silver mantle',(.31,.39,.48),.75)
ink=material('Flight feathers',(.022,.028,.054))
beak=material('Amber beak',(.96,.39,.026))
def gull_part():
    for y,r,y2,t in [(-.39,.013,-.16,.092),(-.16,.092,.11,.098),(.11,.098,.22,.069),(.22,.069,.31,.012)]:
        branch(V((0,y,.035+y*.12)),V((0,y2,.035+y2*.12)),r,t,snow,10)
    branch(V((0,.29,.077)),V((0,.414,.06)),.028,.001,beak)
    for side in [-1,1]:
        poly([(0,-.17,0),(side*.18,-.49,.05),(0,-.405,.04)],snow)
    return mesh('Gull body')
body=gull_part()
parts=[]
for side in [-1,1]:
    for j in range(11):
        a=j/11;b1=(j+1)/11
        def wing(t,v):
            return (side*(.045+t*.85),.126-.31*t*t-v*.305*(1-t**3),.058+.145*sin(pi*t)-v*.046)
        poly([wing(a,0),wing(b1,0),wing(b1,1),wing(a,1.08)],slate if j<8 else ink)
        poly([wing(a,.45),wing(b1,.45),wing((a+b1)/2,1.29)],snow if j<8 else ink)
    parts.append(mesh('Pinions'))
for start,end,begin,finish,count in [
 (1,420,(-68,-433,107),(23,-266,45),8),
 (421,840,(-22,-273,17.7),(15,-72,7.1),7),
 (841,1200,(-1,-62,10),(7,87,25),6),
 (1861,2460,(-40,18,54),(88,9,167),9)]:
    for i in range(count):
        bird=obj('River gull',body,wildlife)
        offset=V(((-1)**i*i*1.36,u(-2,5),u(-1.25,1.25)))
        bird.scale=(1.18,)*3
        for k in range(9):
            t=k/8
            bird.location=V(begin).lerp(V(finish),t)+offset+V((3*sin(t*tau),0,.89*sin(t*tau+i)))
            bird.rotation_euler=(.07*sin(t*tau),.21*cos(t*tau),-.34-.21*cos(t*tau))
            for prop in ['location','rotation_euler']:
                bird.keyframe_insert(prop,frame=round(start+t*(end-start)))
        for f,v in [(start-1,True),(start,False),(end,False),(end+1,True)]:
            bird.hide_render=v;bird.keyframe_insert('hide_render',frame=f)
        for side,part in zip([-1,1],parts):
            w=obj('Wing',part,wildlife);w.parent=bird
            for f,v in [(start-1,True),(start,False),(end,False),(end+1,True)]:
                w.hide_render=v;w.keyframe_insert('hide_render',frame=f)
            for j,angle in enumerate([.12,.89,-.51,.78,-.48,.16,.14,.13,.12]):
                w.rotation_euler.y=-side*angle
                w.keyframe_insert('rotation_euler',index=1,frame=start+i*4+j*6)
            for fc in w.animation_data.action.fcurves:
                if fc.data_path=='rotation_euler':fc.modifiers.new('CYCLES')

scene.render.filepath='//Riverlight'
scene.cycles.samples=32
scene.render.use_motion_blur=False
scene.cycles.max_bounces=2
scene.frame_set(1)
d.texts.load(os.path.abspath('nature.py'),internal=True)
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Riverlight.blend'),compress=True)
