"""Meadow concert. Run inside Blender from this directory."""
import bpy as b, math, random, json, os, sys, bisect
from math import sin,cos,pi,tau,sqrt,atan2
from mathutils import Vector as V, Matrix
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene; d=b.data; r=s.render
r.engine='BLENDER_EEVEE_NEXT';r.resolution_x=3840;r.resolution_y=2160;r.resolution_percentage=100;r.fps=30
s.frame_start=1;s.frame_end=4693;s.eevee.taa_render_samples=64
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=d.worlds.new('Daybreak');s.world.use_nodes=True
bg=s.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.22,.57,.95,1);bg.inputs[1].default_value=.55
rng=random.Random(671);u=rng.uniform;pick=rng.choice
beats=json.load(open('beats.json'));grid=beats['frames']
def rhythm(f):
 i=min(len(grid)-2,max(0,bisect.bisect_right(grid,f)-1))
 return i+(f-grid[i])/(grid[i+1]-grid[i])
def group(n):
 global col
 col=d.collections.new(n);s.collection.children.link(col)
def obj(n,data=None):
 ob=d.objects.new(n,data);col.objects.link(ob);return ob
def anim(o,path,index,frames,values,cycle=False):
 if not o.animation_data:o.animation_data_create()
 if not o.animation_data.action:o.animation_data.action=d.actions.new(o.name+' • baked')
 fc=o.animation_data.action.fcurves.new(path,index=index)
 action=o.animation_data.action
 if o.animation_data.action_slot is None and len(action.slots)==1:
  o.animation_data.action_slot=action.slots[0]
 fc.keyframe_points.add(len(frames))
 fc.keyframe_points.foreach_set('co',[v for pair in zip(frames,values) for v in pair])
 for p in fc.keyframe_points:p.interpolation='LINEAR'
 fc.update()
 if cycle:fc.modifiers.new('CYCLES')
def motion(o,path,data,cycle=False):
 frames=list(data)
 for axis in range(len(data[frames[0]])):anim(o,path,axis,frames,[data[f][axis] for f in frames],cycle)
def rgb(c):return tuple((int(c[i:i+2],16)/255)**2.2 for i in [0,2,4])+(1,)
def mat(n,c,k=0):
 m=d.materials.new(n);m.diffuse_color=rgb(c);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=rgb(c);p.inputs['Roughness'].default_value=.8
 p.inputs['Specular IOR Level'].default_value=.13
 p.inputs['Emission Color'].default_value=rgb(c);p.inputs['Emission Strength'].default_value=k+.1
 return m
def palette(string,name='Textile'):return [mat(name,x) for x in string.split()]
red,gold,aqua,navy,rose,yellow,cream,orange,blue,violet,lime=palette('de2138 f5a916 00bea9 162048 ff4282 ffdf41 fff2cf f75418 1476cf 813baf a4ce28')
bright=[red,aqua,rose,yellow,orange,blue,violet,lime]
skin=palette('f2c6a5 e4ad87 d9a078 f5d4b9 c58e69 e8b99a','Skin')
hair,umber,wood,rust,tan,shadow=palette('221721 48221a 945632 bb4822 e8a755 414e25','Timber')
greens=palette('728f28 9abb33 4a811d 2b6228 124637 97b736 579536','Leaf')
mint,water,foam,mtn,far,peak=palette('51d4bd 158ca6 d2ffff 50819a 87afca e9eded','Valley')
lamp=mat('Golden paper','ffb833',2.5);sunmat=mat('Sun','ffcb69',7)
verts=[];faces=[];colors=[];groups={}
bone=None
def face(points,m):
 start=len(verts);ids=tuple(range(start,start+len(points)));verts.extend(points);faces.append(ids);colors.append(m)
 if bone:groups.setdefault(bone,[]).extend(ids)
def finish(name):
 me=d.meshes.new(name);me.from_pydata(verts,[],faces)
 ids=dict.fromkeys(colors)
 for i,m in enumerate(ids):me.materials.append(m);ids[m]=i
 me.polygons.foreach_set('material_index',[ids[m] for m in colors])
 ob=obj(name,me)
 for n,ls in groups.items():ob.vertex_groups.new(name=n).add(ls,1,'REPLACE')
 verts.clear();faces.clear();colors.clear();groups.clear()
 return ob
def ring(p,a,b,t):return V(p)+V((a*cos(t),b*sin(t),0))
def tube(p,q,a,h,m,N=9):
 p=V(p);q=V(q);v=(q-p).normalized()
 if v.length<.01:v=V((0,0,1))
 x=v.orthogonal().normalized();y=v.cross(x)
 vs=[x*cos(tau*i/N)+y*sin(tau*i/N) for i in range(N)]
 for i,k in enumerate(vs):face([p+a*vs[i-1],p+a*k,q+h*k,q+h*vs[i-1]],m)
 face([q+h*k for k in vs],m)
 face([p+a*k for k in reversed(vs)],m)
def orb(p,a,b,c,m,N=8,L=5):
 rings=[[ring(V(p)+V((0,0,c*sin(t))),a*cos(t),b*cos(t),tau*i/N) for i in range(N)] for t in [pi*(j/L-.5) for j in range(L+1)]]
 for r1,r2 in zip(rings,rings[1:]):
  for i in range(N):face([r1[i-1],r1[i],r2[i],r2[i-1]],m)
def skirt(p,rows,N=16):
 for (z,a,h,m),(zz,aa,hh,_) in zip(rows,rows[1:]):
  for i in range(N):
   t=tau*i/N;v=t+tau/N
   face([ring(V(p)+V((0,0,z)),a,h,t),ring(V(p)+V((0,0,z)),a,h,v),ring(V(p)+V((0,0,zz)),aa,hh,v),ring(V(p)+V((0,0,zz)),aa,hh,t)],m)
def band(p,z,a,h,m,n=14,w=.054):
 for i in range(n):
  t=tau*i/n
  face([ring(V(p)+V((0,0,z)),a,h,t-.18),ring(V(p)+V((0,0,z-w)),a,h,t),ring(V(p)+V((0,0,z)),a,h,t+.18),ring(V(p)+V((0,0,z+w)),a,h,t)],m)
def pillar(p,z,a,m):tube(p,V(p)+V((0,0,z)),a,a,m)
group('01 • Valley')
def light(n,kind,p,power,color):
 ob=obj(n,d.lights.new(n,kind));ob.location=p;ob.data.energy=power;ob.data.color=color;return ob
sun=light('Afternoon','SUN',(6,-9,12),3.3,(1,.83,.62))
sun.rotation_euler=V((.52,.43,-.87)).to_track_quat('-Z','Y').to_euler();sun.data.angle=.14
fill=light('Sky fill','SUN',(0,0,9),1.15,(.66,.8,1))
fill.rotation_euler=V((-.38,-.2,-1)).to_track_quat('-Z','Y').to_euler();fill.data.use_shadow=False
for f,color,en in [(1651,(1,.86,.69),3.5),(3950,(1,.81,.58),3.5),(4515,(1,.45,.2),2.6)]:
 sun.data.color=color;sun.data.energy=en
 for path in ['color','energy']:sun.data.keyframe_insert(path,frame=f)
for f,color in [(1651,(.28,.77,1.45,1)),(4020,(.28,.77,1.45,1)),(4515,(2,.57,.32,1))]:
 bg.inputs[0].default_value=color;bg.inputs[0].keyframe_insert('default_value',frame=f)
# Smooth river banks with a gap for water.
def bank(y):return 15+2.8*sin(.17*y)+.042*y
for y in range(-120,160,2):
 for x1,x2 in [(-200,0),(6,200)]:
  face([((bank(v) if abs(x)<10 else 0)+x,v,-.025) for x,v in [(x1,y),(x2,y),(x2,y+2),(x1,y+2)]],greens[0])
 face([(bank(v)+x,v,-.09) for x,v in [(0,y),(6,y),(6,y+2),(0,y+2)]],water)
finish('Meadow and channel')
for i in range(240):
 y=u(-45,75);x=bank(y)+u(.3,5.4)
 orb((x,y,-.075),u(.025,.11),u(.08,.7),.012,pick([mint,foam]),5,2)
rip=finish('River glints')
motion(rip,'location',{1:(0,0,0),24:(.2,.84,0),48:(0,0,0)},True)
for i in range(75):
 a=u(0,tau);rr=u(55,110);h=u(12,41);x,y=rr*cos(a),rr*sin(a)
 tube((x,y,-6),(x+2,y,h),u(15,35),.65,far if rr>77 else mtn,10)
 if h>30:tube((x+1.6,y,h*.79),(x+2,y,h+.35),5,.1,peak,9)
for i in range(32):
 a=u(0,tau);rr=u(26,59);x,y=rr*cos(a),rr*sin(a)
 orb((x,y,-1),u(7,21),u(8,18),u(3,12),pick(greens[2:5]),11,6)
finish('Highlands')
for i in range(24):
 x=u(-85,85);y=u(50,84);z=u(15,37)
 for j in range(8):orb((x+u(-10,10),y+u(-2,2),z+u(-1,1)),u(3,8),4,u(1,3.2),peak,8,4)
cloud=finish('Trade wind clouds')
motion(cloud,'location',{1651:(-8,0,0),4515:(10,0,0)})
orb((24,82,24),5,5,5,sunmat,18,10);disc=finish('Setting sun')
motion(disc,'location',{1651:(0,0,9),3920:(0,0,5),4515:(0,0,-7)})
for i,m in enumerate([rose,orange,yellow,lime,aqua,blue,violet]):
 for j in range(65):
  def arc(k,q):
   t=pi*k/65;rr=31-i*.55-q
   return (-18+rr*cos(t),73,rr*sin(t)-.4)
  face([arc(j,0),arc(j+1,0),arc(j+1,.58),arc(j,.58)],m)
finish('Rainbow').hide_render=True
group('02 • Orchard')
# Detailed branching vegetation adapted from the original Riverlight nature.py.
def radial(a,r,z):return V((r*cos(a),r*sin(a),z))
bark=mat('Natural bark','59412b')
leaves=palette('24451b 396324 56812c 789a39 9ab34e','Natural leaf')
petals=palette('bd496b e57d98 f4b4c2 ffe1d9','Blossom petal')
needles=palette('193d2a 28563a 3b7040 65894a','Fir needle')
def branch(a,b,r,t,m=bark,n=6):tube(a,b,r,t,m,n)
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
                    face([p-axis,p+side,p+axis,p-side],col)
    return finish('Orchard • %02d'%index)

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
                face([p,v,q+V((0,0,.28))],pick(needles[:3]))
                face([v,q+V((0,0,.28)),q+radial(a+side*.42,.28,-.25)],pick(needles[1:]))
    return finish('Alpine fir %02d'%i)


for i in range(8):
 tree=crown(i,i>=6) if i<7 else fir(i)
 for j in range(20):
  a=u(0,tau);radius=u(14,48)
  x=radius*cos(a);y=radius*sin(a)
  if bank(y)-1<x<bank(y)+7:x+=10
  if y< -8 and abs(x)<16:x+=24 if x>0 else -24
  if y>10 and abs(x)<12 and j%3:x+=17 if x>0 else -17
  o=tree if j==0 else obj('Orchard',tree.data)
  o.location=(x,y,0);q=u(.65,1.45);o.scale=(q,q,q);o.rotation_euler.z=u(0,tau)
# Flower clumps scattered along the edge of the dance ground.
for i in range(18000):
 a=u(0,tau);rr=sqrt(u(6.7**2,25**2));x=rr*cos(a);y=rr*sin(a)
 if x>bank(y)-.3:continue
 z=u(.08,.32)
 for j in range(3):
  dx=u(-.075,.075)
  face([(x+dx-.012,y,0),(x+dx+.012,y,0),(x+dx+.1,y+.1,z)],pick(greens[:3]))
 if i%24==0:
  m=pick([yellow,cream,rose,orange])
  for j in range(5):orb((x+.12+.085*cos(tau*j/5),y+.1+.085*sin(tau*j/5),z),.075,.073,.05,m,4,2)
  orb((x+.12,y+.1,z+.05),.064,.06,.04,gold,5,3)
grass=finish('Wildflower bank')
grass.shape_key_add(name='Calm');wind=grass.shape_key_add(name='Breeze')
for p in wind.data:p.co.x+=p.co.z*.27*sin(p.co.y*.86+p.co.x*.42)
anim(grass.data.shape_keys,'key_blocks["Breeze"].value',0,[1,23,60,82],[0,1,.24,0],True)
group('03 • The gathering')
for i in range(12):
 if i in [8,9,10]:continue
 a=tau*i/12
 x,y=9.3*cos(a),9.3*sin(a)
 pillar((x,y,0),5.2,.074,wood)
 for j in range(3):pillar((x,y,4.65+j*.18),.08,.082,pick(bright))
 orb((x,y,5.24),.14,.14,.2,gold)
for i in range(12):
 if i in [7,8,9,10]:continue
 def post(t):return V((9.3*cos(tau*t/12),9.3*sin(tau*t/12),5.1))
 def line(t):return post(i).lerp(post(i+1),t)-V((0,0,.62*sin(t*pi)))
 for j in range(10):
  p=line(j/10);q=line((j+1)/10)
  tube(p,q,.014,.014,umber,4)
  if j==5:
   tube(p,p-V((0,0,.86)),.012,.012,wood)
   orb(p-V((0,0,1.07)),.25,.25,.34,lamp)
   continue
  face([p,q,(p+q)*.5-V((0,0,u(.35,.68)))],pick(bright))
flags=finish('Garlands')
flags.shape_key_add(name='Rest');flag=flags.shape_key_add(name='Flutter')
for p in flag.data:
 if p.co.z>3.77 and p.co.z<4.78:p.co.y+=.13*sin(p.co.x*4)
anim(flags.data.shape_keys,'key_blocks["Flutter"].value',0,[1,13,23,37],[0,1,.7,0],True)
# Woven rug
for i in range(96):
 a=tau*i/96;q=tau*(i+1)/96
 for j,(start,end,m) in enumerate([(0,4.95,tan),(4.95,5.12,cream),(5.12,5.25,navy),(5.25,5.81,red if i%2 else orange),(5.81,5.92,navy),(5.92,6,cream)]):
  face([rad for rad in [ring((0,0,0),start,start,a),ring((0,0,0),end,end,a),ring((0,0,0),end,end,q),ring((0,0,0),start,start,q)]],m)
 if i%2==0:face([ring((0,0,.006),rr,rr,t) for rr,t in [(5.53,a-.055),(5.31,a),(5.53,a+.055),(5.75,a)]],yellow)
finish('Dance circle')
for i in range(19):
 x,y=pick([-1,1])*u(5.6,8),u(1,7)
 z=u(3.3,7)
 tube((0,0,0),(.25,0,z),.009,.009,cream,4)
 orb((.25,0,z),.31,.31,.42,pick(bright))
 o=finish('Balloon');o.location=(x,y,0)
 motion(o,'rotation_euler',{1:(0,-.11,0),45+i:(.06,.09,0),90+2*i:(0,-.11,0)},True)
def drum(x,y,q,style):
 p=(0,0,0)
 rows=[(0,.26,.26,navy),(.05,.26,.26,wood),(.15,.24,.24,rust),(.34,.14 if style else .27,.14 if style else .27,wood),(.49,.21 if style else .29,.21 if style else .29,umber),(.58,.3,.3,rust),(.85,.34,.34,gold),(.88,.35,.35,navy),(.915,.35,.35,cream)]
 skirt(p,rows,20)
 for j in range(16):
  a=tau*j/16;t=ring((0,0,.52),.27,.27,a)
  for sign in [-1,1]:
   tube(t,ring((0,0,.888),.352,.352,a+sign*pi/16),.009,.009,cream,4)
 pillar((0,0,.905),.015,.337,cream)
 pillar((0,0,.09),.04,.255,gold)
 body=finish('Djembe' if style else 'Ngoma');body.location=(x,y,0);body.scale=(q,)*3
 for j in range(22):face([(0,0,.93),ring((0,0,.928),.331,.331,tau*j/22),ring((0,0,.928),.331,.331,tau*(j+1)/22)],cream)
 head=finish('Hide');head.location=(x,y,0);head.scale=(q,)*3
 head.shape_key_add(name='Rest');key=head.shape_key_add(name='Resonance')
 for p in key.data:
  if p.co.xy.length<.02:p.co.z-=.024
 times=[];values=[]
 for f in grid:
  times.extend([f-2,f,f+2,f+4]);values.extend([0,1,.18,0])
 anim(head.data.shape_keys,'key_blocks["Resonance"].value',0,times,values)
def solve(a,b,normal,L):
 axis=b-a;mid=(a+b)/2
 v=axis.normalized();bend=normal-v*v.dot(normal)
 return mid+bend.normalized()*sqrt(max(.0002,L*L-(axis.length*.5)**2))
# Bake inverse-kinematic two-link chains into named bones.
def performer(idx,x,y,size,role,heading):
 global bone
 skincol=skin[idx%len(skin)];main=bright[idx%8];accent=[yellow,navy,aqua,cream,blue,rose,red,gold][idx%8]
 music=role=='drums';dress=idx%2 and not music
 haircol=[hair,umber,wood,tan][idx%4]
 root=obj(role+' • '+str(idx))
 root.location=(x,y,0);root.scale=(size,)*3;root.rotation_euler.z=heading
 if music:drum(x+.53*size*sin(heading),y-.53*size*cos(heading),size,idx%2)
 # All unposed parts use the same local origin and are attached to a bone.
 # Reference-inspired casual animated-film character, using existing baked rig.
 hoodie=idx%4 in (1,2)
 shorts=idx%4==0
 main=[yellow,cream,orange,rose,blue,aqua,red,violet][idx%8]
 pants=[tan,navy,shadow,navy][idx%4]
 bone='Chest'
 skirt((0,0,0),[(-.12,.20,.145,main),(-.08,.215,.155,main),(.08,.185,.135,main),(.23,.19,.14,main),(.36,.23,.145,main),(.43,.205,.13,main),(.48,.105,.095,main),(.49,.085,.08,main)],24)
 pillar((0,0,.44),.12,.078,skincol)
 if hoodie:
  orb((0,.085,.43),.16,.12,.12,main,20,12)
  for h in [-1,1]:
   tube((h*.055,-.145,.43),(h*.07,-.151,.22),.008,.008,cream,8)
   tube((h*.11,-.13,.09),(h*.17,-.11,.16),.012,.012,main,8)
 for h in [-1,1]:
  orb((h*.205,0,.385),.105,.115,.105,main,20,12)
 bone='Head'
 orb((0,0,0),.224,.205,.249,skincol,32,20)
 for k in [-1,1]:
  orb((k*.215,0,-.012),.047,.038,.069,skincol,20,12)
  orb((k*.086,-.181,.027),.059,.037,.052,cream,24,16)
  orb((k*.084,-.212,.027),.034,.013,.037,umber,20,12)
  orb((k*.084,-.224,.027),.021,.008,.026,hair,20,12)
  orb((k*.076,-.232,.043),.009,.004,.009,cream,12,8)
  tube((k*.047,-.183,.103),(k*.125,-.158,.105),.012,.01,haircol,12)
 orb((0,-.202,-.028),.036,.043,.029,skincol,24,16)
 for j in range(12):
  def smile(j):
   t=j/6-1
   return (.076*t,-.188+.013*t*t,-.105+.027*t*t)
  tube(smile(j),smile(j+1),.008,.008,umber,10)
 orb((0,.025,.145),.229,.21,.143,haircol,28,16)
 for j in range(5):
  orb((-.145+j*.065,-.09,.17+.025*sin(j)),.079,.13,.085,haircol,20,12)
 if idx%4 in (0,3):
  for h in [-1,1]:
   for j in range(3):
    orb((h*(.19+.014*j),.065,-.035-.067*j),.075,.105,.095,haircol,20,12)
 if idx%4==0:
  orb((0,.02,.20),.235,.218,.13,yellow,28,16)
  orb((0,.035,.32),.052,.05,.05,yellow,16,10)
 bone='Fabric'
 orb((0,0,-.025),.21,.151,.13,pants,24,14)
 for h in [-1,1]:
  for name,length,width,colr in [('Thigh',.46,.099,pants),('Calf',.46,.078,skincol if shorts else pants),('Arm',.326,.071,main if hoodie else skincol),('Forearm',.326,.058,main if hoodie else skincol)]:
   bone=name+str(h)
   tube((0,0,0),(0,length,0),width,width*.86,colr,20)
   orb((0,0,0),width,width,width,colr,20,12)
   if name=='Arm' and not hoodie:tube((0,0,0),(0,.14,0),.091,.083,main,20)
   if name=='Calf' and shorts:tube((0,.22,0),(0,.46,0),.078,.068,cream,20)
  bone='Hand'+str(h)
  orb((0,0,0),.062,.086,.042,skincol,24,14)
  bone='Shoe'+str(h)
  orb((0,-.052,-.038),.095,.155,.045,cream,24,14)
  orb((0,-.057,-.005),.09,.145,.057,accent,24,14)
  for j in range(3):tube((-.045,-.07-j*.023,.043),(.045,-.07-j*.023,.043),.005,.005,cream,8)
 bone=None
 names=list(groups)
 mesh=finish('Festival casual • %02d'%idx)
 # Weld coincident vertices within each weighted part for continuous normals.
 import bmesh
 bm=bmesh.new();bm.from_mesh(mesh.data)
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00001)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 bm.to_mesh(mesh.data);bm.free()
 for poly in mesh.data.polygons:poly.use_smooth=True
 rig=obj('Rig • %02d'%idx,d.armatures.new('Dance skeleton'))
 mesh.parent=root;rig.parent=root
 b.context.view_layer.objects.active=rig;rig.select_set(True)
 b.ops.object.mode_set(mode='EDIT')
 for name in names:
  bn=rig.data.edit_bones.new(name);bn.head=(0,0,0);bn.tail=(0,.15,0)
 b.ops.object.mode_set(mode='OBJECT');rig.select_set(False)
 for pb in rig.pose.bones:pb.rotation_mode='QUATERNION'
 mod=mesh.modifiers.new('Articulation','ARMATURE');mod.object=rig
 # Contact shadows for the software pass.
 pass # EEVEE contact shadows replace the artificial ground discs
 phase=idx*1.94
 times=sorted(set(list(range(1651,4516,5))+[f for f in grid if 1651<=f<=4515]+[4515]))
 samples={name:[] for name in names}
 def pose(name,p,rot=None,stretch=1):
  if rot is None:rot=Matrix.Identity(3).to_quaternion()
  if samples[name] and sum(a*b for a,b in zip(samples[name][-1][3:7],rot))<0:rot.negate()
  samples[name].append((*p,*rot,stretch))
 def link(name,p,q,l):
  v=q-p;pose(name,p,V((0,1,0)).rotation_difference(v.normalized()),v.length/l)
 for f in times:
  beat=rhythm(f);t=pi*beat;turn=t+phase
  high=0 if music else max(0,sin(t*.5+phase))**6*(.21 if role=='dance' else .07)
  hips=V((.058*sin(t+phase),.006,.887+.057*sin(t*2-.83)+high))
  roll=.105*sin(turn)
  pose('Chest',hips,Matrix.Rotation(roll,3,'Y').to_quaternion())
  pose('Fabric',hips,Matrix.Rotation(.11*sin(turn-.55),3,'Y').to_quaternion())
  pose('Head',hips+V((roll*.55,0,.718+.023*sin(2*t))), (Matrix.Rotation(.21*sin(turn*.53),3,'Z')@Matrix.Rotation(.126*cos(t*2),3,'X')).to_quaternion())
  for h in [-1,1]:
   step=max(0,h*sin(turn))**3*(.03 if music else .175)
   ankle=V((h*(.155+.29*step),-.45*step,.096+high+step))
   hip=hips+V((h*.115,0,0));knee=solve(hip,ankle,V((h*.24,-1,0)),.457)
   link('Thigh'+str(h),hip,knee,.46);link('Calf'+str(h),knee,ankle,.46);pose('Shoe'+str(h),ankle)
   shoulder=hips+V((h*.231+roll*.392,0,.395-h*roll*.21))
   if music:
    lift=(1-h*cos(t))*.5
    hand=V((h*(.124+.06*lift),-.452+.112*lift,.971+.47*lift))
   elif role=='clap' or (idx%3==0 and sin(t*.125)>0):
    hand=hips+V((h*(.067+.468*sin(t)**2),-.443+.145*sin(t)**2,.442+.23*sin(t*.5+phase)))
   else:
    hand=hips+V((h*(.61+.122*cos(turn)),-.21+.16*h*sin(turn),.57+.338*sin(turn+h*.76)))
   elbow=solve(shoulder,hand,V((h*.7,.17,-1)),.325)
   link('Arm'+str(h),shoulder,elbow,.326);link('Forearm'+str(h),elbow,hand,.326);pose('Hand'+str(h),hand)
 for name,rows in samples.items():
  prefix='pose.bones["'+name+'"].'
  for prop,count,start in [('location',3,0),('rotation_quaternion',4,3),('scale',1,7)]:
   for axis in range(count):
    values=[r[start+axis] for r in rows]
    anim(rig,prefix+prop,1 if prop=='scale' else axis,times,values)
 if role=='dance':
  times2=[1651,2560+idx*4,2620+idx*4,3060+idx*4,3110+idx*4,3920+idx*4,3988+idx*4,4515]
  anim(root,'rotation_euler',2,times2,[heading+tau*k for k in (0,0,1,1,2,2,3,3)])
group('04 • Percussion')
for i in range(5):
 x=(i-2)*1.76
 performer(i,x,2.85-.098*x*x,1+.04*cos(i),'drums',-.11*x)
group('05 • Dancers')
for i,(x,y,size) in enumerate([(-2.95,-.38,1),(-1.41,-1.42,.73),(0,-.32,1.05),(1.51,-1.48,.76),(3,-.36,.98),(-3.54,-2.32,.85),(3.64,-2.28,1),(-.06,-3.01,.91)]):
 performer(i+5,x,y,size,'dance',-.09*x)
group('06 • Chorus')
for i in range(13):
 a=pi*(i-1)/10
 performer(i+13,5.6*cos(a),5.55*sin(a),pick([.75,.93,1,1.12]),'clap',a-pi/2)
group('07 • Flower shower')
# Bake one parabolic path per colored fragment using a linear velocity
# shape key and a quadratic gravity key. Drift the entire cloud in wind.
cues=[85,94,100,106,112,130,134,140,144,149]
for index,sec in enumerate(cues):
 cue=min(grid,key=lambda x:abs(x-sec*30))
 speeds=[]
 for j in range(280):
  x=pick([-1,1])*u(3.8,5.6);y=u(-2,3);p=V((x,y,.06))
  vel=V((-x*u(.07,.54),u(-1.4,1.4),u(5.3,10.5)))
  z=u(.02,.071);a=u(0,tau)
  face([p+V((dx*cos(a),dx*sin(a),dy)) for dx,dy in [(-z,-z),(z,-z),(z,z),(-z,z)]],pick(bright+[cream]))
  speeds.extend([vel]*4)
 ob=finish('Confetti %02d'%index)
 ob.shape_key_add(name='Launch');rise=ob.shape_key_add(name='Impulse');fall=ob.shape_key_add(name='Gravity')
 for p,q,v in zip(rise.data,fall.data,speeds):
  p.co+=v*2.4;q.co.z-=4.905*2.4**2
 frames=list(range(cue,cue+73,2))
 for name,power in [('Impulse',1),('Gravity',2)]:
  anim(ob.data.shape_keys,'key_blocks["'+name+'"].value',0,frames,[((f-cue)/72)**power for f in frames])
 motion(ob,'location',{cue:(0,0,0),cue+35:(.6,.3,0),cue+72:(1.65,-.2,0)})
 for f,flag in [(cue-1,True),(cue,False),(cue+72,False),(cue+73,True)]:
  ob.hide_render=flag;ob.keyframe_insert('hide_render',frame=f)
 for j in [-1,1]:
  m=pick([rose,orange,aqua,blue,violet])
  for k in range(22):
   h=u(.25,1.46);v=u(.13,.43)
   orb((u(-.4,.4),u(-.3,.3),h),v,v,v*1.23,m,6,4)
  o=finish('Color plume')
  motion(o,'scale',{cue-1:(0,0,0),cue+12:(.89,.77,1.83),cue+23:(1.12,.92,1.24),cue+40:(0,0,0)})
  motion(o,'location',{cue:(j*5.7,3,.01),cue+40:(j*5.5+.5,3.3,3)})
for k in range(15):
 o=obj('Swallow')
 x=u(-33,2);y=u(18,42);z=u(7,14)
 motion(o,'location',{1651:(x,y,z),4515:(x+48,y-4,z+3)})
 for j in [-1,1]:
  face([(0,0,0),(.52*j,.18,.16),(.93*j,-.13,.02),(.44*j,-.1,.02),(0,-.13,0)],navy)
  wing=finish('Wing');wing.parent=o
  motion(wing,'rotation_euler',{1:(0,.55*j,0),9+k%3:(0,-.56*j,0),17+2*(k%3):(0,.55*j,0)},True)
for k in range(24):
 a=tau*k/24
 o=obj('Butterfly')
 data={}
 for f in range(1651,4516,19):
  t=f/29+k
  data[f]=(6.85*cos(a)+.8*sin(t*.6),6.85*sin(a)+.9*cos(t*.7),.89+.42*sin(2*t)+.19*cos(.8*t))
 motion(o,'location',data)
 m=pick(bright)
 for side in [-1,1]:
  orb((.062*side,0,0),.07,.11,.014,m,6,3)
  part=finish('Flutter');part.parent=o
  motion(part,'rotation_euler',{1:(0,-side*.14,0),4:(0,-side*1.17,0),7:(0,-side*.14,0)},True)
group('08 • Spring')
for x in range(12,28):
 h=8+u(-.6,.6)
 tube((x,25,-.2),(x,25,h),2.5,1.2,mtn,7)
for i in range(27):
 x=16+i*.21
 tube((x,23.45,8),(x,20.8,0),.14,.18,pick([water,mint,foam]),5)
 orb((x,20.8,.25),.55,.8,u(.35,.77),foam,6,4)
finish('Waterfall')
for j in range(5):
 for k in range(14):
  orb((u(16,21),u(-.1,.1),u(-.42,.42)),.054,.05,u(.13,.44),cream,4,3)
 o=finish('Falling foam')
 motion(o,'location',{1+j*5:(0,23.35,8),26+j*5:(0,20.78,.14)},True)
# Instance extra meadow plants without realizing their geometry.
group('08 • Botanical instances')
for i in range(5):
 a=tau*i/5
 orb((.06*cos(a),.06*sin(a),.23),.056,.056,.033,cream,4,2)
pillar((0,0,0),.23,.012,greens[2]);orb((0,0,.25),.05,.05,.04,yellow,5,2)
flower=finish('Daisy specimen');flower.location.z=-14
points=[]
for i in range(850):
 a=u(0,tau);radius=u(6.4,24);x=radius*cos(a);y=radius*sin(a)
 if x<bank(y)-.25:points.append((x,y,0))
me=d.meshes.new('Seed bed');me.from_pydata(points,[],[]);bed=obj('Daisies',me)
ng=d.node_groups.new('Windflower scatter','GeometryNodeTree')
for kind in ['INPUT','OUTPUT']:ng.interface.new_socket(name='Geometry',in_out=kind,socket_type='NodeSocketGeometry')
src=ng.nodes.new('NodeGroupInput');dst=ng.nodes.new('NodeGroupOutput')
ins=ng.nodes.new('GeometryNodeInstanceOnPoints');info=ng.nodes.new('GeometryNodeObjectInfo')
info.inputs['Object'].default_value=flower
src.location=(-360,110);info.location=(-350,-100);dst.location=(275,0)
ng.links.new(src.outputs[0],ins.inputs['Points']);ng.links.new(info.outputs['Geometry'],ins.inputs['Instance']);ng.links.new(ins.outputs[0],dst.inputs[0])
bed.modifiers.new('Botanical scatter','NODES').node_group=ng
group('09 • Cameras')
cam=obj('Concert',d.cameras.new('Concert lens'));s.camera=cam
cam.data.clip_end=350
shots=[
(1651,1889,'Into the valley',(8,-32,19),(-4,-19,10),(0,0,2),(0,0,2),32),
(1890,2100,'The clearing',(-6,-14,5),(0,-8.6,2.6),(0,1,1.5),(0,1,1.2),32),
(2101,2320,'Drum circle',(-3.35,.06,2.06),(3.35,.06,1.92),(-2.25,2.4,1.12),(2.25,2.4,1.12),24),
(2321,2550,'Hands',(1.13,1.16,1.66),(-.65,1.25,1.38),(0,2.4,1.06),(0,2.37,1.17),31),
(2551,2770,'Call and response',(-3,-8,2.2),(3,-8,2.1),(0,-.6,1.12),(0,-.6,1.12),30),
(2771,3000,'The ring',(1,-6,10),(-4,-5,8),(0,0,.45),(0,0,.65),30),
(3001,3220,'Festival colors',(4,-11,2.35),(-3,-10,3.5),(0,0,1.82),(0,0,1.77),28),
(3221,3450,'On the beat',(-2,-6.5,1.36),(2,-6.5,1.7),(0,-2.8,1),(0,-2.8,1.1),40),
(3451,3650,'Friends',(-2.4,-4.3,1.2),(-2,-4,1.5),(-1.9,-1.15,1),(-1.92,-1,1.21),36),
(3651,3900,'Melody',(-2.91,.27,1.65),(-1.65,.32,1.44),(-1.8,2.5,1.36),(-1.65,2.5,1.35),31),
(3901,4140,'Together',(-3,-10,4),(3,-10,2.4),(0,0,1.3),(0,0,1.18),30),
(4141,4350,'Final chorus',(3,-9,3),(-2,-9,5),(0,0,1.6),(0,0,1.3),28),
(4351,4515,'Farewell',(-2,-10,4),(-8,-28,14),(0,0,1.3),(0,0,4),27)]
for first,last,title,p,q,a,z,lens in shots:
 s.timeline_markers.new(title,frame=first)
 for f,loc,aim in [(first,p,a),(last,q,z)]:
  cam.location=loc;cam.rotation_euler=(V(aim)-V(loc)).to_track_quat('-Z','Y').to_euler()
  cam.data.lens=lens;cam.data.keyframe_insert('lens',frame=f)
  cam.data.dof.focus_distance=(V(aim)-V(loc)).length;cam.data.keyframe_insert('dof.focus_distance',frame=f)
  for prop in ('location','rotation_euler'):cam.keyframe_insert(prop,frame=f)
for block in [cam,cam.data]:
 for fc in block.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='CONSTANT' if k.co.x in [x[1] for x in shots] else 'LINEAR'
s.frame_start=1651;s.frame_end=4515;s.frame_set(2600)
r.image_settings.file_format='PNG';r.filepath='//frames/f'
r.use_sequencer=False
s.sequence_editor_create().sequences.new_sound('The World Is Ours Today',str(Path('song.mp3').resolve()),1,1)
b.ops.file.pack_all()
cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=5.6
r.use_motion_blur=True;r.motion_blur_shutter=.25
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.overlay.show_overlays=False;a.spaces.active.shading.color_type='MATERIAL'
b.ops.wm.save_as_mainfile(filepath=str(Path('Gathering.blend').resolve()),compress=True)
