"""Blender 4.5: blender -b --python-exit-code 1 -P utils/sutro_rtx.py -- proof|render [samples]."""
import bpy
import sys
import random
from math import cos, sin, pi, sqrt, radians
from mathutils import Vector
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sutro_hall as hall
from sutro_hall import (s, r, cy, root, new, key, material, box, rod, oval, add,
                        flush, beam, iron, trim, gold, dark, ivory, cream, wood,
                        wet, tile, navy, linen, slate, hair, straw, skin, claret)

args = sys.argv[sys.argv.index('--') + 1:]
mode = args[0]
assert mode in ('proof', 'render')
samples = int(args[1]) if len(args) > 1 else 16
out = root.parent / 'utils' / ('sutro_proofs' if mode == 'proof' else 'sutro_frames')
out.mkdir(exist_ok=True)
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.refresh_devices()
for device in prefs.devices:
    device.use = device.type == 'OPTIX' and 'RTX' in device.name
devices = [d.name for d in prefs.devices if d.use]
assert devices, 'An OptiX RTX device is required'
cy.device = 'GPU'
print('RTX ONLY:', devices, flush=True)
rng = random.Random(189603)
pick, rand = rng.choice, rng.uniform
tau = 2*pi
visitors, swimmers = list(s.collection.children)[4:6]
bpy.data.batch_remove(ids=list(visitors.objects) + list(swimmers.objects))
hall.col = visitors
wool = [navy, slate, claret, material('Bottle green wool', (.017,.076,.063),.8),
        material('Madder silk', (.33,.06,.035),.53), material('Dove', (.36,.32,.27),.72),
        material('Indigo twill',(.036,.066,.125),.78), material('Aubergine',(.09,.023,.054),.69)]
boots = material('Oiled cordovan', (.036,.014,.009),.38)
ink = material('Black felt', (.012,.009,.008),.84)
brunette = [hair, ink, material('Auburn',(.15,.048,.017),.51),material('Flax',(.29,.154,.059),.55)]
lip = material('Lips',(.27,.065,.043),.55)
blue = material('Cobalt enamel',(.016,.052,.105),.22,.12)
spray = material('Aerated salt water',(.44,.71,.65),.18)
spray.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=.34

def loft(m, rows, n=16, fold=0):
    """Loft a silhouette from successive (height, half-width, depth, center-y) sections."""
    pts=[]
    for z,a,b,y in rows:
        for j in range(n):
            t=tau*j/n
            k=1+fold*(sin(7*t+z*.82)+.5*sin(11*t-z*1.4))
            pts.append((a*cos(t)*k,y+b*sin(t)*k,z))
    sides=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)
           for i in range(len(rows)-1) for j in range(n)]
    add(m,pts,sides+[tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))],True)

def limb(m,a,b,profile,n=10):
    """Taper the section along a moving bone, including joint overlap."""
    a,b=Vector(a),Vector(b)
    d=b-a
    u=d.normalized().cross(Vector((1,0,0))).normalized()
    v=d.normalized().cross(u)
    pts=[a+d*f+rad*(cos(tau*j/n)*u+sin(tau*j/n)*v)
         for f,rad in profile for j in range(n)]
    add(m,pts,[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)
               for i in range(len(profile)-1) for j in range(n)]
        +[tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))],True)

def transform(start,origin,axis,angle):
    from mathutils import Matrix
    rot=Matrix.Rotation(angle,3,axis)
    p=Vector(origin)
    for i in range(start,len(hall.verts)):
        hall.verts[i]=p+rot@(Vector(hall.verts[i])-p)

def head(face,h,hat,dress,style,turn):
    base=len(hall.verts)
    loft(face,[(1.485,.028,.04,-.054),(1.506,.059,.073,-.032),
               (1.548,.079,.09,-.018),(1.588,.087,.102,-.013),
               (1.617,.085,.096,-.009),(1.657,.088,.102,-.005),
               (1.701,.08,.09,.002),(1.739,.051,.057,.005),(1.748,.011,.016,.01)])
    loft(face,[(1.555,.014,.007,-.115),(1.569,.018,.017,-.119),
               (1.58,.012,.016,-.118),(1.616,.008,.006,-.104)],10)
    for side in (-1,1):
        oval(face,side*.085,-.001,1.576,.014,.019,.029,8)
        oval(ink,side*.034,-.099,1.597,.012,.005,.004,8)
        rod(h,(side*.017,-.104,1.613),(side*.053,-.09,1.615),.004,.002,6)
        if not dress and style in (1,4):
            rod(h,(0,-.118,1.548),(side*.04,-.108,1.54),.009,.004)
    oval(lip,0,-.109,1.537,.022,.005,.004,8)
    oval(h,0,.024,1.652,.096,.094,.108,14)
    oval(h,0,-.022,1.692,.093,.097,.061,14)
    for side in (-1,1):
        oval(h,side*.077,-.018,1.648,.016,.056,.048,8)
    if dress:
        oval(h,0,.119,1.618,.078,.066,.07)
    if hat:
        radius=.212 if dress else (.167 if style%2 else .144)
        loft(hat,[(1.689,radius*.87,radius*.98,0),(1.7,radius,radius*1.09,0),
                  (1.712,radius*.97,radius*1.05,0),(1.72,.112,.12,0),
                  (1.773,.109,.12,0),(1.81,.096,.109,0),
                  (1.82 if style%2 else 1.854,.069,.079,0)],22)
        loft(ink if hat!=ink else slate,[(1.722,.113,.124,0),(1.753,.112,.124,0)],20)
        if dress:
            for j in range(5):
                oval(claret if j%2 else linen,.11,.05*cos(j*1.4),1.75+.037*sin(j*1.4),.026,.029,.023,8)
            rod(straw,(.102,0,1.74),(.166,.159,1.903),.017,.003)
    transform(base,(0,0,1.49),'Z',turn)

def cycle(name,pose,count,period,phase):
    """Blend adjacent full poses with linear weights, including the loop seam."""
    pose(0)
    ob=flush(name)
    if count==1:
        return ob
    ob.shape_key_add(name='Rest')
    for j in range(1,count):
        pose(tau*j/count)
        shape=ob.shape_key_add(name='Pose %02d'%j)
        assert len(shape.data)==len(hall.verts)
        shape.data.foreach_set('co',[x for p in hall.verts for x in p])
        for ar in (hall.verts,hall.faces,hall.slots,hall.indices,hall.smooth):
            ar.clear()
        for k in (-1,0,1):
            key(shape,'value',phase+(j+k)*period/count,float(k==0))
        # Explicit zero at both loop ends; otherwise shorter channels repeat early.
        for f in (phase,phase+period):
            key(shape,'value',f,0.)
    for fc in ob.data.shape_keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation='LINEAR'
        fc.modifiers.new('CYCLES')
    return ob

def guest(x,y,z,az,kind='guest',travel=0,seated=False):
    bath=kind=='bath'
    dress=not bath and (kind=='lady' or (not travel and not seated and rng.random()<.48))
    coat=pick([navy,navy,wool[6],claret,ink]) if bath else pick(wool if dress else [navy,slate,ink,wool[5]])
    shirt=coat if bath or not dress else pick([coat,linen,coat])
    face,h=pick(skin),pick(brunette)
    hat=None if bath else pick([straw,ink,straw,coat])
    style=rng.randrange(6)
    turn=rand(-.52,.52)
    scale=rand(.91,1.06) if not seated else 1
    width=rand(.91,1.1)
    tilt=rand(-.075,.07)
    stance=rand(.083,.141)
    def pose(t):
        stride=sin(t) if travel else 0
        bob=.023*cos(2*t) if travel else .005*sin(t)
        for side in (-1,1):
            dx=side*stance
            step=t if side==1 else t+pi
            lift=max(0,-cos(step)) if travel else 0
            ankle=(dx,.278*sin(step) if travel else (-.42 if seated else side*tilt),.095+.125*lift)
            knee=(dx,-.415 if seated else ankle[1]*.51-.028-.155*lift,.49+.048*lift)
            hip=(side*.092,0,.495 if seated else .903+bob)
            limb(coat,hip,knee,[(-.12,.074),(.14,.103),(.68,.084),(1.06,.072)])
            limb(face if bath else coat,knee,ankle,[(-.06,.064),(.22,.072),(.43,.067),(.82,.044),(1.1,.04)] if bath else
                 [(-.09,.072),(.23,.082),(.73,.068),(.9,.079),(1.09,.068)])
            if bath:
                limb(linen,hip,knee,[(.85,.081),(.905,.081)])
            oval(face if bath else boots,dx,ankle[1]-.056,ankle[2]-.034,.061,.133,.057)
        body=len(hall.verts)
        if dress:
            loft(coat,[(.075,.328,.376,.068),(.124,.343,.392,.065),(.37,.285,.336,.05),
                       (.68,.218,.249,.038),(.89,.182,.176,.025),(1.087,.131,.11,.008)],32,.048)
            loft(ink,[(.116,.346,.395,.065),(.145,.342,.389,.063)],32,.048)
        loft(shirt,[(.835,.179,.133,.006),(.947,.18,.138,0),(1.087,.133 if dress else .156,.109,0),
                    (1.18,.159,.125,-.005),(1.295,.191,.139,-.015),(1.377,.207,.115,0),
                    (1.417,.173,.092,0),(1.451,.069,.077,0)],18,.017)
        loft(ink,[(1.047,.154 if dress else .17,.122,0),(1.094,.143 if dress else .164,.116,0)])
        rod(face,(0,0,1.395),(0,0,1.55),.061,.055)
        if bath:
            for height,rad,depth in [(1.243,.183,.139),(1.302,.198,.144)]:
                loft(linen,[(height,rad,depth,-.012),(height+.023,rad+.008,depth,-.012)])
        else:
            loft(linen,[(1.411,.105,.101,-.008),(1.482,.071,.078,-.008)])
            add(linen,[(-.086,-.09,1.428),(0,-.157,1.235),(.086,-.09,1.428)],[(0,1,2)])
            for side in (-1,1):
                add(coat,[(side*.077,-.103,1.431),(side*.124,-.106,1.365),
                          (side*.076,-.134,1.344),(side*.114,-.134,1.328),(0,-.161,1.19)],[(0,1,2),(2,3,4),(0,2,4)])
                oval(claret,side*.023,-.108,1.412,.032,.018,.017,8)
            for j in range(4):
                oval(gold,.018,-.15+.009*j,1.217-.059*j,.009,.008,.009,6)
        for side in (-1,1):
            shoulder=(side*.179,0,1.37)
            swing=-side*stride if travel else 0
            elbow=(side*.242,.046+.151*swing,1.092+.064*abs(swing))
            if seated or (not travel and (style+side)%3==0):
                hand=(side*.131,-.31,1.052 if seated else 1.209+.03*sin(t))
            else:
                hand=(side*.225,-.089+.277*swing,.85+.122*abs(swing)+.019*sin(t))
            limb(shirt,shoulder,elbow,[(-.14,.046),(.06,.107 if dress else .079),
                                      (.29,.102 if dress else .08),(.75,.064),(1.052,.058)])
            limb(face if bath else shirt,elbow,hand,[(-.09,.053),(.21,.062),(.72,.043),(.934,.039)])
            if not bath:
                limb(linen,elbow,hand,[(.87,.043),(.944,.044)])
            oval(face,*hand,.039,.043,.067)
            oval(face,hand[0]-.029*side,hand[1]-.024,hand[2]+.009,.017,.019,.036,7)
        head(face,h,hat,dress,style,turn+.11*sin(t))
        transform(body,(0,0,1.04),'Z',.115*stride+tilt)
        transform(body,(0,0,.9),'X',.125 if seated else .038+.019*cos(t))
        for i in range(body,len(hall.verts)):
            p=Vector(hall.verts[i])
            p.z+=(bob-(.408 if seated else 0))*min(1,p.z/.85)
            hall.verts[i]=p
    period=26 if travel else rng.randrange(92,161)
    ob=cycle('Walker' if travel else ('Spectator' if seated else 'Poolside'),
             pose,8 if travel else (4 if z<1 else 1),period,rng.randrange(period))
    ob.location=(x,y,z)
    ob.rotation_euler.z=az
    ob.scale=(scale*width,scale,scale)
    if travel:
        for f in (1,241):
            key(ob,'location',f,(x+travel*scale*1.112*(f-1)/period,y,z))
        for fc in ob.animation_data.action.fcurves:
            for p in fc.keyframe_points:
                p.interpolation='LINEAR'

for j in range(6):
    y=-20.62+j*10.61
    guest(1.8+j*.42,y+.026,.34,pi/2,'bath',1)
    guest(19.6-j*.44,y+.59,.34,-pi/2,'guest',-1)
    groups=[(1.2,2),(16.55,3),(19.67,2)]
    if j==0:
        groups.extend([(4.7,4),(8.73,3),(12.26,5)])
    elif j in (3,4,5):
        groups.extend([(5.22+j*.27,3),(10.53-j*.23,2),(13.64,2)])
    for start,count in groups:
        for i in range(count):
            angle=(1 if i==0 else -1)*rand(.62,1.54) if count==2 else rand(-1.28,1.28)
            guest(start+.715*i+rand(-.047,.047),y-rand(.476,.69),.34,angle,'bath')
    for x in (23.62,24.23):
        if all(not a-1<y<a+7 for a in (-35,9,31)):
            guest(x,y,.34,rand(-2.1,-.92),'lady' if x>24 else 'guest')
for i in range(86):
    guest(21.58+rand(-.1,.18),-41+i*.97,4.4,rand(-2.4,-.51))
for i in range(38):
    guest(-19+i*1.02,40.38,4.4,rand(-.82,.82))
for k in (1,2,4,6,9):
    for i in rng.sample(range(82),24):
        guest(25+k*.72,-40+i,.38*k+4.4,-pi/2+rand(-.16,.16),seated=True)

hall.col=swimmers
def swimmer(x,y,speed,reverse):
    face,h,cloth=pick(skin),pick(brunette+[linen,navy]),pick([navy,ink,claret])
    period=rng.randrange(35,48)
    phase=rng.randrange(period)
    def stroke(t):
        pull=(1-cos(t))*.5
        breath=.106*pull
        oval(cloth,-.444,0,-.135+breath*.44,.443,.176,.148,16)
        oval(cloth,-.207,0,-.063+breath*.48,.175,.211,.104,14)
        rod(face,(-.146,0,-.081),(-.048,0,.086+breath),.076,.06)
        base=len(hall.verts)
        head(face,h,None,False,0,0)
        transform(base,(0,0,1.59),'X',.58-.43*pull)
        transform(base,(0,0,1.59),'Z',pi/2)
        for i in range(base,len(hall.verts)):
            hall.verts[i]=Vector(hall.verts[i])+Vector((-.012,0,-1.542+breath))
        for side in (-1,1):
            shoulder=(-.19,side*.155,-.053+breath*.45)
            elbow=(.097-.34*pull,side*(.11+.245*pull),-.044+.073*pull)
            hand=(.39-.44*pull,side*(.046+.19*max(0,sin(t))),-.054+.051*sin(t))
            limb(face,shoulder,elbow,[(-.08,.055),(.28,.069),(.96,.047),(1.05,.043)])
            limb(face,elbow,hand,[(-.09,.042),(.19,.052),(.89,.028),(1.1,.023)])
            oval(face,*hand,.077,.041,.021)
            kick=.5-.5*cos(t-.78)
            knee=(-1.135+.22*kick,side*(.094+.197*kick),-.2-.14*kick)
            foot=(-1.56+.35*kick,side*(.11+.18*kick),-.225+.139*kick)
            limb(cloth,(-.702,side*.08,-.166),knee,[(-.1,.094),(.37,.099),(1.05,.069)])
            limb(face,knee,foot,[(-.09,.059),(.23,.068),(.83,.033),(1.09,.037)])
            oval(face,*foot,.103,.046,.038)
            for i in range(10):
                a=t+i*2.32
                oval(spray,-.19-.051*i+.048*sin(a),side*(.27+.057*cos(a)),.011+.038*sin(a),
                     .035+.019*sin(a),.022,.017,6)
    ob=cycle('Breaststroke | glide, pull and kick',stroke,8,period,phase)
    ob.rotation_euler.z=pi if reverse else 0
    for f in range(-5,251,4):
        u=(f-phase)*tau/period
        key(ob,'location',f,(x+(-1 if reverse else 1)*speed*(f+.043*period*sin(u))/240,y,0))
    for side in (-1,1):
        for j in range(3):
            for k in range(12):
                def point(a):
                    return (-.18-.13*j-.11*a,side*(.232+.064*j+.061*a+.024*sin(a*1.42+j)),.004)
                if (k+j)%5:
                    rod(spray,point(k),point(k+.88),.007-.0004*k,n=5)
    wake=flush('Broken wake')
    wake.parent=ob

for j in range(6):
    for i in range(5):
        swimmer([2.6,15.8,6.3,19,10][i]+rand(-1.3,1.3),-18.46+10.61*j+1.5*i+rand(-.17,.17),rand(4,6.1),i%2)
for j in range(15):
    swimmer(rand(-22,-15),-39+j*5,4.7,False)
for j in range(8):
    swimmer(3+(j%3)*5,-40+j*2.3,5,False)

hall.col=list(s.collection.children)[0]
for j in range(6):
    y=-20.62+10.61*j
    for i in range(40):
        x=-.71+i*.57
        box(tile if i%5 else blue,x,y+1.026,.199,.555,.062,.146)
        if j:
            box(tile if i%5 else blue,x,y-1.04,.199,.555,.066,.146)
    edges=(y-.83,) if not j else (y-.93,y+.9)
    for i in range(13):
        x=(-3.65+25.3*i/13) if not j else (-.9+22.7*i/12)
        for edge in edges:
            box(iron,x,edge,.109,.13,.14,.446)
            box(gold,x,edge,.373,.145,.146,.071)
            for z in (.51,.89,1.287):
                rod(gold,(x,edge,z),(x,edge,z+.051),.049,n=10)
    for yedge in edges:
        box(wood,10.43,yedge,1.365,22.74,.099,.063)
        box(gold,10.43,yedge,1.327,22.74,.081,.019)
    flush('Porcelain coping and mahogany top rails',.005)
    # Life rings with four canvas bindings on the near rail.
    for x in (3.92,15.91):
        for k in range(48):
            def rim(i):
                return (x+.266*cos(i*tau/48),y-1.01,.934+.266*sin(i*tau/48))
            rod(claret if k%12<4 else ivory,rim(k),rim(k+1),.052,n=10)
        rod(boots,(x,y-1.008,1.205),(x,y-.916,1.386),.022)
    flush('Cork life preservers')
hall.col=list(s.collection.children)[1]
for y in range(-42,43,7):
    for x in (-3,23):
        for side in (-1,1):
            for z in (1.44,3.93,9.83,11.42):
                box(trim,x,y,z,.553,.547,.094)
                box(gold,x,y,z+.055,.559,.559,.017)
            for k in range(10):
                def bracket(i):
                    t=i*pi/20
                    return (x+side*(2.7-2.5*cos(t)),y,9.91+2.5*sin(t))
                beam(trim,bracket(k),bracket(k+1),.118,.139)
            for z in (2,4.7,7.4,10.1):
                rod(dark,(x+.25*side,y-.12,z),(x+.25*side,y-.12,z+2.7),.036)
                box(gold,x+.25*side,y-.12,z,.091,.1,.069)
    for a,b,h in hall.spans[:2]:
        for k in range(1,12):
            x,z=hall.rib(a,b,h,k/12)
            box(iron,x,y,z-.1,.325,.32,.332)
            for dx in (-.098,.098):
                rod(gold,(x+dx,y-.163,z-.116),(x+dx,y-.193,z-.116),.029)
        if y<42:
            for u,v in ((.25,.5),(.5,.75)):
                x,z=hall.rib(a,b,h,u)
                X,Z=hall.rib(a,b,h,v)
                for start,end in ((y,y+7),(y+7,y)):
                    rod(dark,(x,start,z-1.33),(X,end,Z-1.33),.021)
    flush('Knee brackets | tie rods | pipe bands')
hall.col=list(s.collection.children)[2]
for y in range(-42,42,7):
    for k in range(7):
        yy=y+k+.5
        box(trim,20.849,yy,4.055,.063,.926,.369)
        box(iron,20.809,yy,4.055,.031,.821,.271)
        oval(gold,20.77,yy,4.06,.038,.086,.086,8)
    for off in (-.19,.19):
        beam(trim,(22.97,y+off,1.91),(20.91,y+off,3.84),.099,.126)
    rod(iron,(20.92,y,3.68),(23,y,3.68),.079)
flush('Promenade | recessed cast panels and corbels',.006)
for x in range(-3,22,3):
    for z in (1.86,7.1,11.47):
        if x==9 and z==7.1:
            continue
        for dx in (-.43,.43):
            box(blue,x+dx,44.535,z,.743,.076,2.524)
            for dz in (-.68,.014,.691):
                box(cream,x+dx,44.416,z+dz,.785,.113,.045)
        box(cream,x,44.238,z-1.39,2.221,.441,.157)
        for k in range(12):
            def arch(i):
                return (x+.991*cos(i*pi/12),44.24,z+1.325+.39*sin(i*pi/12))
            beam(cream,arch(k),arch(k+1),.269,.135)
        box(ivory,x,44.147,z+1.688,.191,.251,.298)
for x in range(-4,23,3):
    box(cream,x-.5,44.49,6.76,.295,.333,13.44)
    for z in (3.54,9.61,13.32):
        box(ivory,x-.5,44.26,z,.541,.469,.223)
for i in range(92):
    box(cream,-4.7+i*.303,44.09,13.355,.153,.31,.229)
for i in range(60):
    a=i*pi/30
    if i%5:
        rod(ink,(9+.985*sin(a),44.054,7.13+.985*cos(a)),(9+1.053*sin(a),44.054,7.13+1.053*cos(a)),.011)
oval(gold,9,43.942,7.13,.105,.056,.105,14)
flush('Clock court | pilasters, dentils and arched sashes',.008)
for i,label in enumerate(('XII','I','II','III','IV','V','VI','VII','VIII','IX','X','XI')):
    a=i*pi/6
    data=bpy.data.curves.new('Clock numerals','FONT')
    data.body=label
    data.align_x='CENTER'
    data.align_y='CENTER'
    data.size=.19
    data.extrude=.005
    data.materials.append(ink)
    obj=new('Roman hour',data)
    obj.location=(9+.775*sin(a),44.049,7.13+.775*cos(a))
    obj.rotation_euler.x=pi/2

# Keep broad daylight shadows and stable reflections without stochastic volume noise.
hall.haze.hide_render=True
hall.bg.inputs[1].default_value=.88
s.view_settings.exposure=-.35
hall.water.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.092,.416,.34,1)
hall.water.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.057
hall.bump.inputs['Distance'].default_value=.063
for light in bpy.data.lights:
    if light.name.startswith('Four'):
        light.energy=10.5
        light.angle=radians(1.12)
for m in (hall.glass,):
    tree=m.node_tree
    path=next(n for n in tree.nodes if n.type=='LIGHT_PATH')
    transparent=next(n for n in tree.nodes if n.type=='BSDF_TRANSPARENT')
    surface=tree.nodes['Principled BSDF']
    surface.inputs['Metallic'].default_value=.17
    surface.inputs['Roughness'].default_value=.31
    # Dense roof glazing scatters daylight; shadow rays retain the warm sun.
    mix=next(n for n in tree.nodes if n.type=='MIX_SHADER')
    tree.links.new(path.outputs['Is Shadow Ray'],mix.inputs[0])
    surface.inputs['Emission Color'].default_value=(.68,.845,1,1)
    surface.inputs['Emission Strength'].default_value=1.04
    m.cycles.emission_sampling='NONE'
    transparent.inputs[0].default_value=(.94,.965,.98,1)
# Keep the Pacific visible through the west and end walls.
sash=hall.glass.copy()
sash.name='Clear coastal sash'
tree=sash.node_tree
mix=next(n for n in tree.nodes if n.type=='MIX_SHADER')
tree.links.remove(mix.inputs[0].links[0])
mix.inputs[0].default_value=.81
for obj in s.objects:
    if obj.name.startswith('Pacific curtain'):
        for slot in obj.material_slots:
            if slot.material==hall.glass:
                slot.material=sash
cy.max_bounces=5
cy.diffuse_bounces=2
cy.glossy_bounces=3
cy.transmission_bounces=4
cy.sample_clamp_indirect=3
cy.samples=samples
cy.use_adaptive_sampling=False
cy.use_denoising=True
cy.denoiser='OPENIMAGEDENOISE'
cy.denoising_use_gpu=True
r.image_settings.file_format='PNG'
r.image_settings.color_mode='RGB'
r.image_settings.color_depth='8'
r.image_settings.compression=9
r.use_sequencer=False
r.use_persistent_data=True
r.resolution_percentage=50 if mode=='proof' else 100
r.filepath=str(out / 'frame_')
print('SHOT',mode,samples,'spp',r.resolution_percentage,'percent',flush=True)
if mode=='proof':
    for f in (170,1,127,230):
        s.frame_set(f)
        r.filepath=str(out / ('proof_%04d.png'%f))
        bpy.ops.render.render(write_still=True)
else:
    r.use_overwrite=False
    bpy.ops.render.render(animation=True)
