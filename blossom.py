import bpy as b,random as R,os,glob,sys
from math import *
from mathutils import Vector
R.seed(22);u=R.uniform;c=R.choice
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;d=b.data;r=s.render
r.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=False;s.cycles.max_bounces=2;s.cycles.diffuse_bounces=0;r.use_persistent_data=True
r.resolution_x=3840;r.resolution_y=2160;r.fps=30;s.frame_end=2460
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=d.worlds.new('Apricot sky');s.world.use_nodes=True
def setup(m):
 global n,l
 n=m.node_tree.nodes;l=m.node_tree.links.new
def node(t,x,y):
 a=n.new('ShaderNode'+t);a.location=x,y;return a
def mathn(op,v,k,x,y):
 a=node('Math',x,y);a.operation=op;l(v,a.inputs[0]);a.inputs[1].default_value=k;return a.outputs[0]
def ramp(v,cols,x,y):
 a=node('ValToRGB',x,y);l(v,a.inputs[0]);q=a.color_ramp;q.elements.remove(q.elements[1])
 for i,(p,col) in enumerate(cols):
  e=q.elements.new(p) if i else q.elements[0];e.position=p;e.color=(*col,1)
 return a.outputs[0]
setup(s.world)
sun=Vector((.35,1,.235)).normalized()
a=node('TexCoord',-1300,0).outputs['Generated'];z=node('SeparateXYZ',-1080,0);l(a,z.inputs[0])
sky=ramp(z.outputs[2],[(0,(2.6,1.25,.65)),(.09,(1.6,1.12,.9)),(.28,(.12,.55,1.35)),(.72,(.045,.19,.46))],-800,100)
dot=node('VectorMath',-1080,-300);dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=sun;l(a,dot.inputs[0])
halo=mathn('SUBTRACT',dot.outputs[1],.96,-880,-300);halo=mathn('MULTIPLY',halo,25,-680,-300)
for f,colors in [(1,[(2.6,1.25,.65),(1.6,1.12,.9),(.12,.55,1.35),(.045,.19,.46)]),(1861,[(2.6,1.25,.65),(1.6,1.12,.9),(.12,.55,1.35),(.045,.19,.46)]),(2460,[(5,.65,.14),(3,.58,.29),(.54,.2,.59),(.085,.07,.32)])]:
 for el,col in zip(sky.node.color_ramp.elements,colors):el.color=(*col,1);el.keyframe_insert("color",frame=f)
glow=ramp(halo,[(0,(0,0,0)),(.92,(1,.45,.08)),(.993,(5,2,.35)),(.994,(70,44,16))],-470,-300)
mix=node('MixRGB',-180,50);mix.blend_type='ADD';mix.inputs[0].default_value=1;l(sky,mix.inputs[1]);l(glow,mix.inputs[2]);l(mix.outputs[0],n['Background'].inputs[0])
b.ops.object.light_add(type='SUN');o=b.context.object;o.rotation_euler=sun.to_track_quat('Z','Y').to_euler();o.data.energy=6;o.data.color=(1,.69,.4);o.data.angle=.001
def mat(name,col,k=.43,glass=False):
 m=d.materials.new(name);m.use_nodes=True;setup(m);n.clear();out=node('OutputMaterial',600,0)
 em=node('Emission',-590,0);em.inputs[0].default_value=(*col,1);em.inputs[1].default_value=k
 diff=node('BsdfDiffuse',-590,190);diff.inputs[0].default_value=(*col,1)
 add=node('AddShader',-340,140);l(em.outputs[0],add.inputs[0]);l(diff.outputs[0],add.inputs[1]);shader=add.outputs[0]
 if glass:
  g=node('BsdfAnisotropic',-380,400);g.inputs['Roughness'].default_value=.002;g.inputs[0].default_value=(.65,.83,1,1)
  if name=='Estuary':
   tex=node('TexCoord',-1550,400);v=node('VectorMath',-1350,400);v.operation='MULTIPLY';v.inputs[1].default_value=(.44,1.7,1);l(tex.outputs['Object'],v.inputs[0])
   noise=node('TexNoise',-1140,400);noise.noise_dimensions='4D';noise.inputs['Scale'].default_value=1;noise.inputs['Detail'].default_value=2;l(v.outputs[0],noise.inputs[0])
   for f,w in [(1,0),(2460,26)]:noise.inputs['W'].default_value=w;noise.inputs['W'].keyframe_insert('default_value',frame=f)
   bump=node('Bump',-790,500);bump.inputs['Distance'].default_value=.065;l(noise.outputs[0],bump.inputs['Height']);l(bump.outputs[0],g.inputs['Normal'])
  mix=node('MixShader',-110,250);mix.inputs[0].default_value=glass;l(shader,mix.inputs[1]);l(g.outputs[0],mix.inputs[2]);shader=mix.outputs[0]
 cam=node('CameraData',-520,-300);v=mathn('MULTIPLY',cam.outputs[2],.00039,-310,-300)
 mist=node('Emission',-65,-120);mist.inputs[0].default_value=(.96,1.08,1.35,1)
 mix=node('MixShader',310,0);l(v,mix.inputs[0]);l(shader,mix.inputs[1]);l(mist.outputs[0],mix.inputs[2]);l(mix.outputs[0],out.inputs[0]);return m
water=mat('Estuary',(.012,.42,.62),.66,.32);glass=mat('Curtain glass',(.025,.27,.49),.68,.19)
iv=mat('Travertine',(.86,.78,.63));dark=mat('Basalt',(.049,.072,.092));gold=mat('Brass',(1,.39,.045));light=mat('Lantern',(1,.5,.15),4);white=mat('Porcelain',(.96,.97,.96));red=mat('Coral',(.87,.07,.025))
greens=[mat('Canopy',v) for v in [(.028,.15,.095),(.13,.48,.035),(.55,.76,.045),(.012,.094,.072),(.65,.22,.038)]]
def obj(name,data):
 o=d.objects.new(name,data);s.collection.objects.link(o);return o
V=[];F=[];M=[]
def face(points,m):
 F.append(tuple(range(len(V),len(V)+len(points))));V.extend(points);M.append(m)
def finish(name):
 mesh=d.meshes.new(name);mesh.from_pydata(V,[],F);ms=list(dict.fromkeys(M))
 for m in ms:mesh.materials.append(m)
 mesh.polygons.foreach_set('material_index',[ms.index(m) for m in M]);V.clear();F.clear();M.clear();return obj(name,mesh)
def box(x,y,z,w,h,t,m):
 p=[(x+i*w/2,y+j*h/2,z+k*t) for k in (0,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
 for a in [(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]:face([p[i] for i in a],m)
def cone(x,y,z,w,h,m,N=7):
 p=[(x+w*cos(i*tau/N),y+w*sin(i*tau/N),z) for i in range(N)]
 for i in range(N):face([p[i-1],p[i],(x,y,z+h)],m)
 face(p[::-1],m)
def move(o,a,b,f=1,e=2460):
 for k,p in [(f,a),(e,b)]:o.location=p;o.keyframe_insert('location',frame=k)
 for fc in o.animation_data.action.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
def bank(y):return 28+max(0,-y-30)*.028+max(0,y-270)*.8
def height(x,y):
 q=max(0,abs(x)-bank(y));return -2+min(4,q*1.5)+max(0,q-10)*(.51+.21*sin(x*.06+y*.034)+.15*cos(x*.09-y*.044)+.1*cos(y*.12))*min(1,max(0,(-y-15)/90,(abs(x)-205)/100))
box(0,0,-1,3000,3000,1,water);finish('Tidal basin')
for sign in [-1,1]:
 for y in range(-624,336,8):
  for x in range(0,448,8):
   p=[(sign*(bank(j)+i),j) for i,j in [(x,y),(x+8,y),(x+8,y+8),(x,y+8)]]
   pts=[(a,b,height(a,b)) for a,b in p][::sign]
   for ids in [(0,1,2),(2,3,0)]:face([pts[i] for i in ids],c(greens[:2]) if pts[0][2]<65 else dark if pts[0][2]<140 else iv)
 finish('Foothills')
 for i in range(4300):
  y=u(-580,275);x=sign*(bank(y)+u(6,206))
  if y>-55 and abs(x)>46:continue
  z=height(x,y)-2;h=u(6,19);m=c(greens[:4]);cone(x,y,z,h*.22,h*.76,m);cone(x,y,z+h*.34,h*.16,h*.66,m)
 finish('Cedar forest')
for i in range(44):
 x=u(-750,750);y=u(560,790);h=u(48,136);cone(x,y,-2,195,h,dark);cone(x,y,h*.74,53,h*.26,iv)
finish('Distant range')
for sign in [-1,1]:
 box(sign*128,110,.1,198,330,2,greens[1])
 for j in range(7):
  y=j*44-24
  box(sign*128,y-21,2.1,196,9,.09,dark)
  for k in range(5):
   x=sign*(48+k*36);h=u(19,97) if k<4 else u(10,35)
   if k==0 and j in [0,3,5] or j==3:continue
   if k==1 and j==4:h=149
   w=c([19,22,24]);m=c([iv,white,dark,gold]);box(x,y,2,w,26,h,glass)
   for a in range(3,int(h),4):
    box(x,y,a,w+.7,26.7,.48,m)
    for side in [-1,1]:
     if R.random()<.6:box(x+side*(w/2+.04),y+u(-10,10),a+.65,.12,3,1.85,light)
   for side in [-1,1]:
    for a in range(-12,13,4):box(x+side*w/2,y+a,2,.5,.48,h+1,m)
    for a in range(-8,9,4):box(x+a,y+side*13,2,.45,.5,h,m)
   box(x,y,h+2,w+.6,26.6,1,m);box(x,y,h+3,w*.62,14,3,dark)
   if h>85:box(x,y,h+5,.37,.37,14,iv);box(x,y,h+19,.6,.6,.8,light)
 for k in range(5):box(sign*(66+36*k),110,2.11,10,330,.12,dark)
 for y in range(-50,270,6):box(sign*66,y,2.235,.15,3,.02,iv)
 finish('Quayside district')
for y in (87,219):
 box(0,y,3,70,10,1,dark)
 for a in [-1,1]:
  box(0,y+4.9*a,4,70,.28,.65,iv)
  for x in [-19,19]:
   box(x,y+a*4.6,-1,1.1,1.1,27,iv)
   for j in range(-15,16,3):
    if j:
     p=Vector((x,y+a*4.6,25));q=Vector((x+j,y+a*4.6,4));v=Vector((.09,0,0));face([p-v,q-v,q+v,p+v],iv)
finish('Harp bridges')
for i in range(10):
 box(0,0,0,.35,.36,3,dark)
 for j in range(13):
  x,y,z=u(-1,1),u(-1,1),u(2.5,4.5);w=u(.8,1.6);m=c(greens[1:3] if i<8 else greens[4:]);cone(x,y,z,w,w,m);cone(x,y,z,w,-w,m)
 tree=finish('Plane tree')
 for j in range(31):
  o=tree if j==0 else obj('Plane tree',tree.data);x=c([33,60.8,71.2,106,141,179])*c([-1,1]);y=u(-43,253)
  if x>0 and x<80 and 75<y<95:y+=25
  o.location=(x,y,2.2);o.scale=(1,1,u(.75,1.5))
  for f,t in [(1,-.035),(48,.035),(96,-.035)]:o.rotation_euler.x=t;o.keyframe_insert('rotation_euler',index=0,frame=f+i*4)
  o.animation_data.action.fcurves[0].modifiers.new('CYCLES')
for i in range(36):
 a=(-1)**i;x=66+a*2.4;y=-60+18*(i//2);m=c([red,white,iv,dark,gold])
 box(0,0,.26,1.88,4.4,.72,m);box(0,-.2,1,1.68,2.56,.63,glass);box(0,-.2,1.63,1.74,2.6,.09,m)
 for j in [-1,1]:
  box(j*.7,a*2.21,.71,.41,.05,.2,light);box(j*.7,-a*2.21,.7,.41,.05,.18,red)
  for k in [-1,1]:box(j*.87,k*1.42,0,.3,.66,.59,dark)
 o=finish("Traffic");move(o,(x,y-a*432,2.24),(x,y+a*224,2.24))
 for lim,sz in [(-54,0),(-51,1),(270,1),(274,0)]:
  f=1+(432+a*(lim-y))*2459/656;o.scale=(sz,)*3;o.keyframe_insert("scale",frame=f)
 for fc in o.animation_data.action.fcurves:
  for kp in fc.keyframe_points:kp.interpolation="LINEAR"
for i in range(28):
 a=(-1)**i;x=c([60,72]);y=u(-38,200);m=c([red,white,gold,dark]);box(0,0,.78,.45,.28,.67,m);cone(0,0,1.43,.18,.34,gold);cone(0,0,1.64,.19,.18,dark)
 o=finish('Walker');move(o,(x,y,2.23),(x,y+a*72,2.23))
 for j in [-1,1]:
  box(j*.12,0,-.78,.16,.2,.8,dark);box(-j*.27,0,.05,.1,.14,.56,m);leg=finish('Stride');leg.parent=o;leg.location.z=.78
  for f,t in [(1,-.44),(15,.44),(29,-.44)]:leg.rotation_euler.x=t*j;leg.keyframe_insert('rotation_euler',index=0,frame=f+i)
  leg.animation_data.action.fcurves[0].modifiers.new('CYCLES')
for i in range(26):
 for j in [-1,1]:face([(0,0,0),(j*1.2,.12,.4),(0,.33,0)],dark)
 o=finish('Swifts');y=u(-430,-295);z=u(39,65);x=u(-60,25);move(o,(x,y,z),(x+470,y+280,z+32))
 for f,t in [(1,1),(8,-.7),(15,1)]:o.scale.z=t;o.keyframe_insert('scale',index=2,frame=f+i)
 o.animation_data.action.fcurves[0].modifiers.new('CYCLES')
# Promenade
def rod(a,b,w,m):
 a,b=Vector(a),Vector(b);axis=(b-a).normalized();v=axis.orthogonal().normalized()*w;q=axis.cross(v);p=[v,q,-v,-q]
 for i in range(4):face([a+p[i-1],a+p[i],b+p[i],b+p[i-1]],m)
pink=mat('Rose', (1,.074,.25),.92);blush=mat('Peach blossom',(1,.38,.42),.94);lemon=mat('Lemon',(1,.68,.022),.75)
bark=mat('Chestnut',(.21,.067,.025));cloud=mat('Pearl',(1,.88,.84),1.7)
def puff(x,y,z,w,h,m,N=8):
 def p(i,j):
  a=tau*i/N;t=pi*(j/5-.5)
  return (x+w*cos(a)*cos(t),y+w*sin(a)*cos(t),z+h*sin(t))
 for i in range(N):
  for j in range(5):face([p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1)],m)
for i in range(5):
 box(0,0,0,.39,.39,3.3,bark)
 for j in range(11):
  a=j*2.4;w=u(.9,2.55);x=w*cos(a);y=w*sin(a);z=6.6-w*.85+u(-.44,.44)
  rod((0,0,2.2),(x,y,z),.155,bark)
  puff(x,y,z,1.65,1.43,c([pink,blush,blush]) if i<4 else greens[2])
  for k in range(8):
   t=u(0,tau);puff(x+1.45*cos(t),y+1.45*sin(t),z+u(-.68,.68),u(.22,.54),.39,c([pink,blush,white]) if i<4 else lemon,5)
 tree=finish('Sakura')
 for j in range(40):
  o=tree if not j else obj('Sakura',tree.data)
  y=-306+(j%20)*30+i*4.6;x=(-1 if j<20 else 1)*(bank(y)+u(4,8))
  if -190<y<-160 and x>0:y+=37
  if i in [1,3] and y>-40:x=59 if j<20 else 73
  if y>-45 and abs(x)<45 and min(abs(y-87),abs(y-219))<7:y+=14
  o.location=(x,y,height(x,y)-.2);o.scale=(1,1,u(.9,1.23))
  for f,t in [(1,-.032),(62,.032),(123,-.032)]:o.rotation_euler.y=t;o.keyframe_insert('rotation_euler',index=1,frame=f+j)
  o.animation_data.action.fcurves[0].modifiers.new('CYCLES')
for i in range(14):
 x=u(-690,670);y=u(620,830);z=u(163,340)
 for j in range(12):puff(x+u(-84,84),y+u(-24,24),z+u(-12,12),u(23,57),u(11,28),cloud)
o=finish('Pearl clouds');move(o,(0,0,0),(98,0,0))
for y in [87,219]:
 for x in [-24,-12,0,12,24]:
  for j in range(18):
   a=pi*j/18;t=a+pi/18
   for v in [-1,1]:
    def arch(angle,rad):return (x+rad*cos(angle),y+v*5.1,-.35+rad*.57*sin(angle))
    face([arch(a,5.24),arch(t,5.24),arch(t,6.02),arch(a,6.02)],c([iv,white,gold]))
   face([(x+5.24*cos(ang),y+v*5.1,-.35+2.99*sin(ang)) for ang,v in [(a,-1),(a,1),(t,1),(t,-1)]],iv)
  box(x-6,y,-1,1.5,10,2,iv)
finish('Stone arcade')

for x in [59,73]:
 box(x,111,2.13,4,328,.07,iv)
 for y in range(-39,272,15):
  a=1 if x<65 else -1
  box(x+a*1.8,y,2.19,.13,.13,5.8,dark);box(x+a*1.1,y,7.96,1.6,.14,.14,dark);box(x+a*.51,y,7.77,.61,.37,.19,light)
  for j in range(3):box(x-a*1.34,y+4,2.59+j*.17,.14,2.1,.09,gold)
  box(x-a*1.06,y+4,2.55,.65,2.1,.11,gold)
  for j in [-1,1]:box(x-a*1.06,y+4+j*.84,2.19,.4,.13,.36,dark)
  box(x-a*1.22,y+9,2.19,.99,5,.31,iv)
  for j in range(54):
   xx=x-a*1.22+u(-.4,.4);yy=y+u(6.65,11.35);z=u(.25,.58);cone(xx,yy,2.5,.115,z,c(greens[:3]),4)
   if j%3==0:cone(xx,yy,2.45+z,.103,.12,c([pink,lemon,blush]),5)
finish('Gardens and lamps')
for i in range(7):
 for y in [-.56,.56]:
  for k in range(16):
   def rim(t):return (0,y+.34*sin(t),.35+.34*cos(t))
   rod(rim(tau*k/16),rim(tau*(k+1)/16),.035,dark)
  rod((0,y,.35),(0,0,.85),.047,red);rod((0,y,.35),(0,0,.34),.04,red)
 rod((0,.56,.35),(0,.39,1.1),.036,dark);rod((0,0,.85),(0,.27,1.41),.22,c([red,gold,white]))
 for j in [-1,1]:
  rod((j*.14,.22,1.37),(j*.23,.4,1.12),.061,dark)
  rod((j*.1,0,.9),(j*.13,.22,.63+j*.12),.093,dark);rod((j*.13,.22,.63+j*.12),(j*.13,0,.36+j*.12),.066,dark)
 cone(0,.27,1.38,.177,.36,gold);cone(0,.27,1.6,.2,.16,red)
 o=finish('Cycle lane');move(o,(69.95,-320-i*24,2.25),(69.95,172-i*24,2.25))
 for f,v in [(1,0),(int((266+i*24)*5),0),(int((270+i*24)*5),1)]:
  o.scale=(v,)*3;o.keyframe_insert('scale',frame=f)
for i in range(90):
 x=c([61,71])+u(-1,1);y=u(90,220);face([(0,0,0),(.16,.06,.03),(.22,0,0),(.11,-.07,.03)],c([pink,blush,lemon]));o=finish('Leaf')
 for j in range(9):
  f=1420+i*4+j*19;o.location=(x+sin(j*1.5)*.7,y+j*.29,6.6-j*.57);o.rotation_euler=(j,.6,j*2)
  for prop in ['location','rotation_euler']:o.keyframe_insert(prop,frame=f)
# Spring at the eastern bend
for j in range(6):
 box(42+j*2,-176,-.5,7,23-j,5+j*3,dark)
for j in range(29):
 y=-182+j*.43;w=u(.32,.57);m=c([white,white,water]);x=50
 for k in range(14):
  z=19-.1*k*k;zz=19-.1*(k+1)**2
  face([(x-k,y,z),(x-k,y+w,z),(x-k-1,y+w,zz),(x-k-1,y,zz)],m)
 for k in range(3):
  cone(u(33,37),y,.08,u(.37,1.2),u(.27,1),white)
finish('Spring cascade')
for i in range(65):
 cone(0,0,0,.14,.43,white,4);o=finish('Spray');y=u(-182,-170)
 for j in range(7):
  o.location=(49-j*2.5,y,19.4-.52*j*j);o.keyframe_insert('location',frame=i+j*7)
 for fc in o.animation_data.action.fcurves:fc.modifiers.new('CYCLES')
cam=obj('Flight',d.cameras.new('Vista'));s.camera=cam;cam.data.lens=23;cam.data.clip_end=2400
shots=[(0,14,(-126,-514,161),(12,-316,56),(30,-286,22),(0,-94,12)),(14,28,(-24,-290,19),(9,-94,6),(6,-181,8),(0,60,21)),(28,40,(4,-83,9),(-6,62,23),(0,85,35),(9,210,36)),(40,53,(66,-42,79),(66,79,18),(66,47,42),(66,168,15)),(53,62,(65,97,5),(66,183,3.9),(66,161,11),(66,261,12)),(62,82,(8,-79,52),(-123,-173,159),(12,145,85),(42,134,152))]
for start,end,p,q,a,h in shots:
 s.timeline_markers.new('Flight %02d'%start,frame=start*30+1)
 for f,loc,target in [(start*30+1,p,a),(end*30,q,h)]:
  cam.location=loc;cam.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
  for prop in ['location','rotation_euler']:cam.keyframe_insert(prop,frame=f)
for fc in cam.animation_data.action.fcurves:
 for kp in fc.keyframe_points:kp.interpolation='LINEAR'
if glob.glob("upload/*mp3"):
 seq=s.sequence_editor_create();song=seq.sequences.new_sound('The World Is Ours Today',os.path.abspath(glob.glob('upload/*mp3')[0]),1,1);song.frame_final_duration=2460
 for f,v in [(2370,1),(2460,0)]:song.volume=v;song.keyframe_insert('volume',frame=f)
r.use_sequencer=False;r.image_settings.file_format='FFMPEG';r.ffmpeg.format='MPEG4';r.ffmpeg.codec='H264';r.ffmpeg.audio_codec='AAC';r.filepath='//Estuary'
s.world.cycles.sampling_method='NONE';s.cycles.use_adaptive_sampling=False;s.cycles.use_light_tree=False
r.use_motion_blur=True;r.motion_blur_shutter=.25;b.ops.file.pack_all()
import bpy as b,os
s=b.context.scene
for fc in s.camera.animation_data.action.fcurves:
 for k in fc.keyframe_points:
  if k.co.x in [420,840,1200,1590,1860]: k.interpolation='CONSTANT'
for m,name in zip(sorted(s.timeline_markers,key=lambda m:m.frame),['01   •   Headwaters','02   •   The spring','03   •   Spans','04   •   Glass canyon','05   •   Boulevard','06   •   Sundown']):m.name=name
for name,labels in [('01   Landscape',('Cedar','Foothills','Distant','Plane','Sakura','Pearl')),('02   Water',('Spring','Spray','Tidal')),('03   City',('Quay','Harp','Stone','Gardens')),('04   Street life',('Traffic','Walker','Stride','Cycle')),('05   Wind and wildlife',('Leaf','Swifts'))]:
 col=b.data.collections.new(name);s.collection.children.link(col)
 for o in list(s.collection.objects):
  if o.name.startswith(labels):col.objects.link(o);s.collection.objects.unlink(o)
for scr in b.data.screens:
 for a in scr.areas:
  if a.type=='VIEW_3D':
   sp=a.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.clip_end=3000;sp.overlay.show_overlays=False;sp.shading.color_type='RANDOM'
s.cycles.use_light_tree=False
s.camera.data.dof.use_dof=True;s.camera.data.dof.aperture_fstop=5.6
for f,z in [(1,140),(420,85),(421,60),(840,60),(841,55),(1200,80),(1201,36),(1590,40),(1591,17),(1860,24),(1861,150),(2460,260)]:
 s.camera.data.dof.focus_distance=z;s.camera.data.dof.keyframe_insert('focus_distance',frame=f)
s.frame_set(1)
if len(b.data.sounds):print('PACKED',b.data.sounds[0].packed_file.size)
b.data.texts.load(os.path.abspath('blossom.py'),internal=True)
s.render.filepath='//Blossom-UHD'
s.render.ffmpeg.constant_rate_factor='HIGH'
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Blossom.blend'),compress=True)
