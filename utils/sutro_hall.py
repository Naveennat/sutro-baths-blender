"""Blender 4.5: blender -b --factory-startup -P utils/sutro_hall.py"""
import bpy
import math
import random
from math import sin, cos, pi, radians, sqrt
from mathutils import Vector, Matrix
from pathlib import Path

root = Path(__file__).resolve().parents[1] / 'assets'
rng = random.Random(1896)
pick, rand = rng.choice, rng.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
s = bpy.context.scene
s.name = 'The Lost Sutro Baths | March 1896'
s.unit_settings.system = 'METRIC'
s.frame_start, s.frame_end = 1, 240
r = s.render
r.engine = 'CYCLES'
r.resolution_x, r.resolution_y, r.resolution_percentage = 3840, 2160, 100
r.fps, r.fps_base = 24, 1
r.use_motion_blur = True
r.motion_blur_shutter = .38
r.use_persistent_data = True
cy = s.cycles
cy.samples, cy.adaptive_threshold = 256, .025
cy.use_denoising, cy.denoiser = True, 'OPENIMAGEDENOISE'
cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces = 10, 4, 5
cy.transmission_bounces, cy.transparent_max_bounces = 7, 16
cy.sample_clamp_indirect = 5
cy.use_animated_seed = False
s.view_settings.view_transform = 'AgX'
s.view_settings.look = 'AgX - Medium High Contrast'
s.view_settings.exposure = -.35
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.refresh_devices()
for device in ('OPTIX','HIP','ONEAPI','METAL','CUDA'):
    if any(d.type == device for d in prefs.devices):
        prefs.compute_device_type = device
        for d in prefs.devices:
            d.use = d.type == device
        cy.device = 'GPU'
        break

def key(obj, prop, frame, value):
    setattr(obj, prop, value)
    obj.keyframe_insert(data_path=prop, frame=frame)

def group(name):
    global col
    col = bpy.data.collections.new(name)
    s.collection.children.link(col)

def new(name, data):
    obj = bpy.data.objects.new(name, data)
    col.objects.link(obj)
    return obj

def node(tree, kind, x, y):
    n = tree.nodes.new('ShaderNode' + kind)
    n.location = (x, y)
    return n

def material(name, color, rough=.5, metal=0, grain=None, glow=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if glow:
        b.inputs['Emission Color'].default_value = (*color,1)
        b.inputs['Emission Strength'].default_value = glow
    if grain:
        scale, strength, dark = grain
        geo = node(t, 'NewGeometry', -1150, 0)
        vec = node(t, 'VectorMath', -960, 0)
        vec.operation = 'MULTIPLY'
        vec.inputs[1].default_value = scale
        t.links.new(geo.outputs['Position'], vec.inputs[0])
        tex = node(t, 'TexNoise', -745, 0)
        tex.inputs['Scale'].default_value = 1
        tex.inputs['Detail'].default_value = 4
        t.links.new(vec.outputs[0], tex.inputs[0])
        ramp = node(t, 'ValToRGB', -505, 270)
        for e, c, pos in zip(ramp.color_ramp.elements, (dark,color),(.28,.69)):
            e.color, e.position = (*c,1), pos
        t.links.new(tex.outputs[0],ramp.inputs[0])
        t.links.new(ramp.outputs[0], b.inputs['Base Color'])
        bump = node(t,'Bump',-300,-110)
        bump.inputs['Strength'].default_value = strength
        bump.inputs['Distance'].default_value = .012
        t.links.new(tex.outputs[0], bump.inputs['Height'])
        t.links.new(bump.outputs[0], b.inputs['Normal'])
    return m

def shadow_pass(m, fraction, tint):
    t = m.node_tree
    out = t.nodes['Material Output']
    out.location.x = 850
    mix = node(t,'MixShader',620,240)
    trans = node(t,'BsdfTransparent',315,-60)
    trans.inputs[0].default_value = (*tint,1)
    path = node(t,'LightPath',45,600)
    fac = node(t,'Math',335,550)
    fac.operation = 'MAXIMUM'
    fac.inputs[1].default_value = fraction
    for a,b in ((path.outputs['Is Shadow Ray'],fac.inputs[0]), (fac.outputs[0],mix.inputs[0]),
                (t.nodes['Principled BSDF'].outputs[0],mix.inputs[1]), (trans.outputs[0],mix.inputs[2]),
                (mix.outputs[0],out.inputs[0])):
        t.links.new(a,b)

iron = material('Verdigris | bottle enamel',(.105,.235,.128),.33,.42,((3,3,3),.17,(.024,.074,.043)))
trim = material('Sunlit reed green',(.245,.365,.142),.31,.36)
dark = material('Japanned iron',(.019,.035,.039),.26,.58)
gold = material('Old brass',(.58,.306,.075),.26,.73)
ivory = material('Porcelain handrail',(.78,.72,.54),.31,.14)
wood = material('Redwood | hand rubbed',(.48,.193,.064),.43,0,((1,26,14),.22,(.105,.038,.014)))
wet = material('Damp cedar | transverse boards',(.48,.215,.092),.24,0,((1.2,42,16),.29,(.15,.049,.015)))
wet2 = material('Honey cedar',(.34,.129,.04),.32,0,((1.4,25,18),.23,(.14,.058,.023)))
rock = material('Greywacke breccia',(.19,.149,.111),.84,0,((2,2,2),.65,(.032,.043,.041)))
cream = material('Limewashed masonry',(.86,.695,.415),.78,0,((3,3,3),.26,(.49,.352,.204)))
tile = material('Glazed coping',(.54,.63,.53),.24)
lamp = material('Opaline milk glass',(1,.69,.36),.28,glow=4)
glass = material('Wavy cylinder glass',(.46,.65,.71),.19,.37,((1,1.6,1),.23,(.24,.37,.39)))
shadow_pass(glass,.72,(.94,.97,.98))
green = material('Monterey cypress',(.068,.127,.045),.86)
foam = material('Windblown spindrift',(.78,.88,.89),.39)
water = material('Pacific | rippled saline water',(.055,.32,.245),.085)
t = water.node_tree
b = t.nodes['Principled BSDF']
b.inputs['IOR'].default_value = 1.333
b.inputs['Transmission Weight'].default_value = .65
b.inputs['Base Color'].default_value = (.29,.73,.63,1)
b.inputs['Coat Weight'].default_value = .32
b.inputs['Coat Roughness'].default_value = .075
shadow_pass(water,0,(.51,.79,.73))
geo = node(t,'NewGeometry',-1200,0)
vec = node(t,'VectorMath',-992,0)
vec.operation='MULTIPLY'
vec.inputs[1].default_value = (1.95,4.3,1)
t.links.new(geo.outputs['Position'],vec.inputs[0])
noise = node(t,'TexNoise',-743,0)
noise.noise_dimensions='4D'
noise.inputs['Scale'].default_value = 1
noise.inputs['Detail'].default_value = 2.6
t.links.new(vec.outputs[0],noise.inputs[0])
for f in (1,241):
    key(noise.inputs['W'],'default_value',f,f/66)
bump = node(t,'Bump',-330,0)
bump.inputs['Strength'].default_value = .56
bump.inputs['Distance'].default_value = .045
t.links.new(noise.outputs[0],bump.inputs['Height'])
for socket in ('Normal','Coat Normal'):
    t.links.new(bump.outputs[0],b.inputs[socket])
floor = material('Sea green mosaic | light lace',(.24,.56,.45),.27)
t = floor.node_tree
p = node(t,'NewGeometry',-1200,50)
v = node(t,'TexVoronoi',-925,100)
v.feature='DISTANCE_TO_EDGE'
v.voronoi_dimensions='4D'
v.inputs['Scale'].default_value=1.75
for f in (1,241):
    key(v.inputs['W'],'default_value',f,f/142)
t.links.new(p.outputs['Position'],v.inputs[0])
ramp = node(t,'ValToRGB',-672,180)
ramp.color_ramp.elements[0].color = (.51,.93,.66,1)
ramp.color_ramp.elements[1].color = (.096,.38,.32,1)
ramp.color_ramp.elements[1].position=.067
t.links.new(v.outputs[0],ramp.inputs[0])
brick = node(t,'TexBrick',-370,140)
brick.inputs['Mortar Size'].default_value=.006
brick.inputs['Mortar'].default_value=(.06,.14,.13,1)
brick.inputs['Scale'].default_value=2.5
brick.inputs['Row Height'].default_value=.5
brick.offset=0
t.links.new(p.outputs['Position'],brick.inputs[0])
for i in (1,2):
    t.links.new(ramp.outputs[0],brick.inputs[i])
t.links.new(brick.outputs[0],t.nodes['Principled BSDF'].inputs['Base Color'])

# Mesh batches keep thousands of individual rivets and balusters editable
# without putting tens of thousands of objects in the dependency graph.
verts, faces, indices, slots, smooth = [], [], [], {}, []
def add(m, points, polys, rounded=False):
    i = len(verts)
    verts.extend(points)
    k = slots.setdefault(m,len(slots))
    for f in polys:
        faces.append(tuple(i+j for j in f))
        indices.append(k)
        smooth.append(rounded)

def flush(name, bevel=0):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    for m in slots:
        mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',indices)
    mesh.polygons.foreach_set('use_smooth',smooth)
    mesh.update()
    for ar in (verts,faces,indices,slots,smooth):
        ar.clear()
    ob = new(name,mesh)
    if bevel:
        mod = ob.modifiers.new('Eased arrises','BEVEL')
        mod.width, mod.segments = bevel, 2
        mod.harden_normals = True
    return ob

cube = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def box(m,x,y,z,w,d,h):
    a,b,c=w/2,d/2,h/2
    add(m,[(x+i*a,y+j*b,z+k*c) for k in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],cube)

def rod(m,a,b,r,rb=None,n=8):
    a,b=Vector(a),Vector(b)
    z=(b-a).normalized()
    u=z.orthogonal().normalized()
    v=z.cross(u)
    ring=[u*cos(i*2*pi/n)+v*sin(i*2*pi/n) for i in range(n)]
    add(m,[p+q*h for p,h in ((a,r),(b,r if rb is None else rb)) for q in ring],
        [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+[tuple(reversed(range(n))),tuple(range(n,2*n))],True)

def beam(m,a,b,w,h=None):
    a,b=Vector(a),Vector(b)
    z=(b-a).normalized()
    u=Vector((0,1,0)) if abs(z.y)<.0001 else Vector((1,0,0))
    v=z.cross(u).normalized()*(h or w)*.5
    u=u*w*.5
    add(m,[p+i*u+j*v for p in (a,b) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],cube)

def oval(m,x,y,z,a,b,c,n=10):
    rings=max(4,n//2)
    points=[]
    for j in range(rings+1):
        el=pi*(j/rings-.5)
        for i in range(n):
            az=2*pi*i/n
            points.append((x+a*cos(az)*cos(el),y+b*sin(az)*cos(el),z+c*sin(el)))
    add(m,points,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
                  for j in range(rings) for i in range(n)],True)

def rail(x0,y0,x1,y1,z,ornate=False):
    dist=math.hypot(x1-x0,y1-y0)
    ct=math.ceil(dist/(.29 if ornate else 2))
    for i in range(ct+1):
        x,y=x0+(x1-x0)*i/ct,y0+(y1-y0)*i/ct
        major = i%5==0 or i==ct or not ornate
        rod(iron if ornate else ivory,(x,y,z),(x,y,z+1),.04 if major else .015,n=6)
        if major:
            oval(gold,x,y,z+1.04,.055,.055,.067,8)
        elif ornate:
            rod(trim,(x,y,z+.26),(x,y,z+.57),.048,.019,6)
    for dz in (.16,.55,.98):
        rod(wood if ornate and dz>.9 else ivory,(x0,y0,z+dz),(x1,y1,z+dz),.047 if dz>.9 else .022)

group('01  |  Seven baths • mosaic and cedar')
box(floor,0,0,-1.83,60,89,.16)
box(rock,0,0,-2.2,69,94,.55)
def deck(x0,x1,y0,y1,z=.34):
    box(wood,(x0+x1)/2,(y0+y1)/2,z-.39,x1-x0,y1-y0,.63)
    count=math.ceil((y1-y0)/.215)
    dy=(y1-y0)/count
    for j in range(count):
        box(pick([wet,wet,wet2]),(x0+x1)/2,y0+(j+.5)*dy,z-.038,x1-x0,dy-.007,.076)
    for yy in (y0,y1):
        box(tile,(x0+x1)/2,yy,-.77,x1-x0,.11,1.5)
        box(gold,(x0+x1)/2,yy,z-.098,x1-x0,.04,.035)
    flush('Redwood staging | %.1f m'%y0,.006)

deck(-31,34,-46,-42)
deck(-31,34,42,46)
deck(-31,-26,-42,42)
deck(21.86,34,-42,42)
deck(-3.85,-1,-21.8,42)
deck(-3.85,21.86,-21.8,-19.6)
for x in (-26,-3.85,-1,21.86):
    y0=-42 if x in (-26,21.86) else -21.8
    box(tile,x,(42+y0)/2,-.85,.1,42-y0,1.77)
flush('Porcelain tank walls')
def surface(x0,x1,y0,y1):
    add(water,[(x0,y0,0),(x1,y0,0),(x1,y1,0),(x0,y1,0)],[(0,1,2,3)])
surface(-26,-3.85,-42,42)
surface(-3.85,21.86,-42,-21.8)
flush('01 | L plunge • 84 m')
rail(-3.65,-21.45,21.65,-21.45,.34)
rail(-3.7,-20,-3.7,41,.34)
flush('Main promenade | brass finials')
for j in range(6):
    yy=-19.6+j*10.61
    end=yy+(8.54 if j<5 else 8.55)
    surface(-1,21.86,yy,end)
    flush('%02d | '%(j+2)+('Fresh plunge' if j==5 else 'Salt tank'))
    if j<5:
        deck(-1,21.86,end,yy+10.61)
        for y in (end+.12,yy+10.49):
            rail(-.9,y,21.8,y,.34)
        for x in (0,4,8,12,16,20):
            box(iron,x,end+1,-.74,.19,1.65,1.52)
        flush('Bridge %02d | stanchions'%(j+1))
    for x in (1,20):
        for a in (x,x+.58):
            rod(ivory,(a,yy+.31,-1.5),(a,yy+.31,.89),.037)
            rod(ivory,(a,yy+.31,.89),(a,yy-.25,.89),.037)
            rod(ivory,(a,yy-.25,.89),(a,yy-.25,.33),.037)
        for k in range(6):
            box(wood,x+.29,yy+.31,.09-k*.246,.65,.12,.047)
    flush('Pool ladders %02d'%j)

group('02  |  Cast columns and bowstring trusses')
spans=[(-30,-3,16.8),(-3,23,19),(23,34,16)]
def rib(a,b,h,u):
    return a+(b-a)*u,13.8+(h-13.8)*4*u*(1-u)
for j,y in enumerate(range(-42,43,7)):
    for x in (-30,-3,23,34):
        box(iron,x,y,6.95,.36,.38,13.5)
        for off in (-.19,.19):
            box(trim,x+off,y,7,.057,.5,13.4)
        for z,w,d in ((.59,.86,.55),(.94,.67,.17),(1.11,.51,.11),(11.75,.58,.16),(12.06,.77,.25),(13.45,.74,.18)):
            box(iron,x,y,z,w,w,d)
            box(gold,x,y,z+d*.5,w+.025,w+.025,.031)
        for side in (-1,1):
            if -43<=y+side*2.4<=43:
                beam(iron,(x,y,9.8),(x,y+side*2.4,12.25),.17,.22)
    for a,b,h in spans:
        for k in range(12):
            x,z=rib(a,b,h,k/12)
            X,Z=rib(a,b,h,(k+1)/12)
            for dz,size in ((0,.21),(-1.32,.18)):
                beam(iron,(x,y,z+dz),(X,y,Z+dz),.23,size)
                beam(trim,(x,y,z+dz-.098),(X,y,Z+dz-.098),.29,.041)
            beam(iron,(x,y,z),(x,y,z-1.34),.12)
            beam(iron,(x,y,z-1.3*(k%2)),(X,y,Z-1.3*(1-k%2)),.089,.098)
            box(iron,x,y,z-1.28,.35,.27,.34)
            for dx in (-.105,.105):
                for dz in (-.09,.09):
                    rod(gold,(x+dx,y-.14,z-1.28+dz),(x+dx,y-.17,z-1.28+dz),.029,n=6)
        for side in (-1,1):
            x=a if side==1 else b
            beam(iron,(x,y,10.25),(x+side*2.18,y,rib(a,b,h,1/12)[1]-1.32),.2,.23)
    flush('Bent %02d • riveted bowstring'%j)
for x in (-30,-3,23,34):
    for z in (12.23,13.66):
        box(iron,x,0,z,.32,92,.32)
for a,b,h in spans:
    for k in range(25):
        x,z=rib(a,b,h,k/24)
        box(dark if k%3 else iron,x,0,z+.14,.055 if k%3 else .135,92,.13)
        if k<24:
            X,Z=rib(a,b,h,(k+1)/24)
            add(glass,[(x,-46,z+.18),(X,-46,Z+.18),(X,46,Z+.18),(x,46,z+.18)],[(0,1,2,3)])
            for y in range(-45,46,2):
                beam(dark,(x,y,z+.175),(X,y,Z+.175),.057,.068)
    for y in (-46,46):
        for k in range(12):
            x,z=rib(a,b,h,k/12)
            X,Z=rib(a,b,h,(k+1)/12)
            add(glass,[(x,y,12),(X,y,12),(X,y,Z),(x,y,z)],[(0,1,2,3)])
            box(iron,x,y,6+z/2,.12,.19,z-12)
flush('Glazed lanterns | purlins and glazing bars')
for x in (-30,34):
    box(glass,x,0,7.02,.019,92,13.5)
    for y in range(-46,47,2):
        box(iron,x,y,7,.12,.1,13.5)
    for i in range(10):
        box(iron,x,0,1.2+i*1.34,.1,92,.1)
for y in (-46,46):
    box(glass,2,y,6.1,64,.02,12.2)
    for x in range(-30,35,2):
        box(iron,x,y,6,.128,.12,12.4)
    for z in range(1,14):
        box(iron,2,y,z,64,.1,.062)
flush('Pacific curtain wall • industrial sash')

group('03  |  Galleries • clock court • dressing cabins')
for i in range(26):
    y=-41.6+3.3*i
    box(iron,29,y,2.1,7.8,3.3,3.6)
    box(wood,25.01,y,1.79,.17,1.69,2.91)
    for z in (1.15,2.37):
        box(wet2,24.91,y,z,.05,1.36,.92)
    oval(gold,24.825,y-.61,1.58,.065,.065,.065)
    for off in (-.93,.93):
        box(cream,24.9,y+off,1.95,.24,.14,3.34)
    box(dark,24.94,y,3.55,.23,1.67,.36)
    for p in range(6):
        box(trim,24.78,y-.7+p*.28,3.55,.07,.056,.37)
flush('Panelled dressing cabins',.016)
box(wood,21.52,0,4.16,1.04,88,.48)
box(wood,28.91,0,4.16,10.18,88,.48)
for lo,hi in [(-44,-35),(-28.44,9),(15.56,31),(37.56,44)]:
    box(wood,22.93,(lo+hi)/2,4.16,1.78,hi-lo,.48)
box(iron,21,0,4.07,.25,88,.64)
for z in (3.8,4.31):
    box(gold,20.85,0,z,.08,88,.06)
for k in range(12):
    x=25+k*.72
    box(wood,x,0,4.49+k*.38,.74,87,.21)
    box(iron,x+.31,0,4.68+k*.38,.085,87,.39)
    box(wet,x,0,4.86+k*.38,.42,87,.1)
for y in range(-42,43,7):
    beam(iron,(23,y,1.98),(21,y,3.92),.21)
    beam(iron,(24.8,y,4.4),(33.5,y,8.91),.25)
flush('East grandstand • twelve tiers')
rail(21.08,-43,21.08,43,4.4,True)
flush('Promenade | turned spindles')
for y in (-35,9,31):
    for k in range(23):
        box(wood,22.96,y+k*.29,.34+(k+1)*.176,1.74,.32,.144)
    for x in (22.15,23.77):
        beam(iron,(x,y,.31),(x,y+6.5,4.28),.17)
        rod(wood,(x,y,1.38),(x,y+6.5,5.35),.062)
        for k in range(12):
            rod(iron,(x,y+k*.58,.35+k*.352),(x,y+k*.58,1.38+k*.352),.03)
flush('Gallery companion stairs')
box(cream,9,45.31,6.95,28,1.2,13.9)
box(wood,3,42.36,4.17,52,5.2,.46)
rail(-22.8,39.86,28.8,39.86,4.4,True)
for x in range(-21,28,3):
    box(iron,x,40.14,2.09,.25,.32,4.16)
    if -4<=x<=22:
        for z in (1.86,7.1,11.47):
            if x==9 and z==7.1:
                continue
            box(dark,x,44.63,z,1.61,.15,2.62)
            for dx in (-.87,0,.87):
                box(ivory,x+dx,44.5,z,.105,.25,2.84)
            for dz in (-1.36,.5,1.37):
                box(ivory,x,44.46,z+dz,1.94,.28,.12)
for z in (3.24,9.34,13.62):
    box(wood,9,44.49,z,28,.58,.35)
    box(cream,9,44.36,z+.22,28,.61,.14)
for x in (3,15):
    for side in (-1,1):
        beam(wood,(x,44.26,14.1),(x+side*2.59,44.26,12.94),.35,.24)
    box(wood,x,43.72,9.38,6.1,1.9,.24)
    rail(x-3,42.91,x+3,42.91,9.5,True)
flush('North court | twin pediments and balconies')
for rad,y,m in ((1.32,44.48,dark),(1.22,44.34,gold),(1.13,44.23,ivory)):
    rod(m,(9,y,7.13),(9,y-.14,7.13),rad,n=64)
for k in range(12):
    a=k*pi/6
    rod(dark,(9+.89*sin(a),44.06,7.13+.89*cos(a)),(9+1.06*sin(a),44.06,7.13+1.06*cos(a)),.037)
for angle,length in ((127,.61),(78,.92)):
    rod(dark,(9,44.02,7.13),(9+length*sin(radians(angle)),44.02,7.13+length*cos(radians(angle))),.043)
flush('Court clock | late afternoon')
for x in (-16,-8,0,6,12,18,24):
    rod(wood,(x,41,4.4),(x,41,5.2),.32,.52,16)
    for k in range(28):
        a=rand(0,2*pi)
        tip=(x+cos(a)*rand(.5,1.5),41+sin(a)*rand(.5,1.5),rand(5.5,7.32))
        rod(green,(x,41,5.08),tip,.119,.009,5)
flush('Potted fan palms')
for y in (-14,6,26):
    box(wood,-2.22,y,3.5,2.75,1.7,.15)
    for x in (-3.4,-1.1):
        for dy in (-.74,.74):
            box(iron,x,y+dy,1.88,.12,.12,3.34)
    for k in range(12):
        box(wet,-2.2,y-3.9+k*.27,.49+.268*k,1.14,.29,.11)
    for x in (-2.8,-1.6):
        beam(iron,(x,y-4,.34),(x,y-.76,3.44),.105)
        rod(iron,(x,y-4,1.34),(x,y-.76,4.44),.052)
    for side in (-1,1):
        yy=y+side*.68
        rail(-3.46,yy,-1,yy,3.57)
        beam(iron,(-3.48,yy,3.67),(-9.7,yy,.27),.115,.26)
    beam(wet,(-3.48,y,3.54),(-9.7,y,.14),1.31,.11)
    box(wood,.42,y,3.52,2.61,.56,.094)
flush('Toboggan slides and springboards')
group('04  |  Electric pendants • glass and brass')
for y in range(-38,43,10):
    for x,top,bottom in ((-14,16.5,8.4),(0,15.58,9.1),(19,16.19,9.1),(9.8,18.84,12.4)):
        a,b,h=spans[0 if x<0 else 1]
        top=rib(a,b,h,(x-a)/(b-a))[1]+.14
        beam(dark,(x-.61,y,top-.19),(x+.61,y,top-.19),.077)
        rod(dark,(x,y,bottom),(x,y,top),.023)
        rod(gold,(x,y,bottom+.18),(x,y,bottom+.51),.132,.078,12)
        rod(dark,(x,y,bottom),(x,y,bottom+.24),.51,.21,24)
        rod(gold,(x,y,bottom-.03),(x,y,bottom+.012),.522,n=24)
        oval(lamp,x,y,bottom-.12,.26,.26,.286,16)
flush('Opal drops | enamel shades')

group('05  |  Visitors • Sunday dress and bathing wool')
navy = material('Navy serge',(.014,.028,.056),.76)
claret = material('Claret velvet',(.207,.029,.019),.71)
slate = material('Worsted',(.068,.089,.109),.8)
straw = material('Wheat straw',(.62,.405,.176),.87)
linen = material('Unbleached linen',(.76,.72,.605),.8)
hair = material('Chestnut',(.052,.021,.011),.63)
skin = [material('Complexion %s'%i,c,.56) for i,c in enumerate(((.62,.321,.175),(.38,.163,.082),(.71,.422,.279),(.238,.105,.053)))]
def visitor(x,y,z,heading,walk=0,bather=False):
    dress = rng.random()<.46 and not bather
    cloth = pick([navy,slate,claret,iron,wood]) if not bather else navy
    face=pick(skin)
    shirt=pick([cloth,linen,cloth]) if not bather else navy
    for side in (-1,1):
        dx=side*.095
        rod(cloth,(dx,0,.12),(dx,0,.91),.069,.096)
        oval(dark,dx,-.051,.076,.087,.155,.072,8)
    if dress:
        rod(cloth,(0,0,.094),(0,0,1.06),.38,.149,14)
        rod(dark,(0,0,.155),(0,0,.19),.37,.36,14)
    rod(shirt,(0,0,.88),(0,0,1.1),.18,.147,10)
    rod(shirt,(0,0,1.08),(0,0,1.399),.144,.214,10)
    rod(dark,(0,0,1.045),(0,0,1.105),.166,.16,10)
    if bather:
        for dz in (1.22,1.29):
            rod(ivory,(0,0,dz),(0,0,dz+.025),.15+(dz-1.08)*.22,.157+(dz-1.08)*.22,10)
    rod(face,(0,0,1.39),(0,0,1.56),.074)
    rod(linen,(0,0,1.395),(0,0,1.46),.125,.098)
    oval(face,0,-.02,1.593,.109,.12,.15)
    oval(face,0,-.133,1.58,.025,.031,.027,6)
    oval(hair,0,.015,1.664,.117,.123,.095)
    if not bather:
        hat=pick([straw,dark,cloth])
        radius=.255 if dress else .19
        rod(hat,(0,0,1.705),(0,0,1.732),radius,n=16)
        rod(hat,(0,0,1.731),(0,0,1.856),.131,.12,16)
        rod(dark,(0,0,1.738),(0,0,1.773),.134,n=16)
        if dress:
            oval(claret,.137,.008,1.777,.068,.07,.055,8)
    for side in (-1,1):
        elbow=(side*.254,0,1.12)
        hand=(side*.196,-rand(.07,.31),rand(.89,1.25))
        rod(shirt,(side*.154,0,1.369),elbow,.088,.066)
        rod(face if bather else shirt,elbow,hand,.067,.046)
        oval(face,*hand,.051,.05,.073,8)
    ob=flush('Promenading' if walk else ('Bather' if bather else 'Gallery guest'))
    ob.location=(x,y,z)
    ob.rotation_euler.z=heading
    ob.scale=(rand(.94,1.05),)*3
    if walk:
        # Alternating stride via a local shape key, anchored at the hips.
        ob.shape_key_add(name='Standing')
        stride=ob.shape_key_add(name='Stride')
        stride.slider_min=-1
        for v in stride.data:
            if v.co.z<.89:
                v.co.y+=math.copysign(.28*(1-v.co.z/.89),v.co.x)
        for f in range(1,254,13):
            key(stride,'value',f,cos((f-1)*pi/13))
        for f in (1,241):
            key(ob,'location',f,(x+walk*(f-1)/240,y,z))
    elif rng.random()<.35:
        for f in (1,80,166,241):
            key(ob,'rotation_euler',f,(0,0,heading+rand(-.19,.19)))

for j in range(11):
    y=-20.6+j*5.305
    if j%2==0:
        visitor(1.1+j*.62,y,.34,pi/2,9.2,True)
        visitor(20-j*.24,y+.45,.34,-pi/2,-7.8)
        for x in (1.8,2.61,18,18.93):
            visitor(x,y-.48,.34,rand(-1.3,1.3),bather=True)
    for x in (-2.81,24.36):
        if x>0 or all(abs(y-u)>3.8 for u in (-14,6,26)):
            visitor(x,y,.34,rand(-2,2),bather=x<0)
for i in range(92):
    visitor(rand(21.45,21.78),-41+i*.888,4.4,rand(-2.3,-.62))
for i in range(42):
    visitor(-19+i*.934,40.31,4.4,rand(-.8,.8))
for i in range(80):
    k=rng.randrange(1,11)
    visitor(25+k*.72,rand(-40,40),4.91+k*.38,-1.57)
group('06  |  Swimmers • strokes and travelling wakes')
for j in range(45):
    x=rand(-23,-12) if j<15 else rand(1,13)
    y=rand(-39,39) if j<15 else -18.42+(j%6)*10.61+rand(0,5.6)
    speed=rand(2.8,6.3)
    face=pick(skin)
    oval(navy,-.39,0,-.086,.53,.178,.156)
    oval(face,.04,0,.105,.122,.11,.144)
    oval(pick([hair,navy,ivory]),.022,0,.183,.128,.116,.097)
    for side in (-1,1):
        rod(face,(-.13,side*.11,-.01),(.05,side*.34,.063),.066,.05)
        rod(face,(.05,side*.34,.063),(.29,side*.21,-.047),.052,.038)
    for k in range(3):
        for side in (-1,1):
            for q in range(8):
                a=q*.22
                rad=.27+k*.19
                def wake(u):
                    return (-k*.28+rad*cos(u+1.26),side*rad*sin(u+1.26),.008)
                rod(foam,wake(a),wake(a+.21),.007,n=4)
    ob=flush('Breaststroke %02d'%j)
    ob.shape_key_add(name='Catch')
    pull=ob.shape_key_add(name='Pull')
    for v in pull.data:
        if v.co.x>-.08 and .15<abs(v.co.y)<.4 and v.co.z>.018:
            v.co.x-=.25
            v.co.y*=1.21
    for f in range(1,255,12):
        key(pull,'value',f,.5+.5*sin(f/7+j))
        key(ob,'location',f,(x+speed*f/240,y,.021*sin(f/7+j)))

group('07  |  Lands End • breakers and headlands')
box(water,-160,0,-3.36,260,620,.17)
flush('Pacific shelf')
for j in range(65):
    x=rand(-101,-44)
    y=pick([-1,1])*rand(31,82)
    z=rand(0,14)*min(1,(abs(y)-30)/23)
    oval(rock,x,y,-4,rand(6,13),rand(4,11),z+4,9)
    if z>5:
        rod(wood,(x,y,z-1),(x-2,y,z+2),.23,.09)
        oval(green,x-2.6,y,z+2,3,1.65,.82,9)
flush('Cliff stacks and wind-pruned cypress')
for j in range(9):
    x=-42-j*5.4
    for k in range(60):
        y=-60+k*2
        xx=x+1.5*sin(k*.37+j)
        oval(water,xx,y,-3.51,2.4,2.8,1.37,8)
        oval(foam,xx+.39,y,-2.28,.56,1.51,rand(.12,.38),8)
    ob=flush('Rolling whitewater')
    for f in range(1,260,17):
        key(ob,'location',f,(f*.033,0,.46*sin(j+f/17)))
for j in range(13):
    for side in (-1,1):
        add(ivory,[(0,0,0),(.21,0,.05),(.15,.56*side,.21),(.04,.83*side,.08)],[(0,1,2,3)])
    bird=flush('Western gull')
    pos=Vector((rand(-85,-48),rand(-38,38),rand(5,18)))
    for f in (1,241):
        key(bird,'location',f,pos+Vector((3,21,2))*((f-1)/240))

group('08  |  West light and sea mist')
s.world=bpy.data.worlds.new('Pacific sky')
s.world.use_nodes=True
t=s.world.node_tree
bg=t.nodes['Background']
bg.inputs[1].default_value=1.45
sky=node(t,'TexCoord',-970,50)
dot=node(t,'VectorMath',-755,50)
dot.operation='DOT_PRODUCT'
dot.inputs[1].default_value=Vector((-.61,.83,.79)).normalized()
t.links.new(sky.outputs['Normal'],dot.inputs[0])
halo=node(t,'ValToRGB',-500,50)
halo.color_ramp.elements[0].position=.38
halo.color_ramp.elements[0].color=(.48,.68,.94,1)
halo.color_ramp.elements[1].color=(21,13,5,1)
for pos,c in ((.91,(1.17,1.31,1.42,1)),(.983,(2.9,2.27,1.46,1)),(.998,(6,4.6,2.7,1))):
    halo.color_ramp.elements.new(pos).color=c
t.links.new(dot.outputs['Value'],halo.inputs[0])
t.links.new(halo.outputs[0],bg.inputs[0])
def sun(name,vec,energy,color,angle):
    data=bpy.data.lights.new(name,'SUN')
    data.energy,data.color,data.angle=energy,color,radians(angle)
    ob=new(name,data)
    ob.rotation_euler=Vector(vec).to_track_quat('-Z','Y').to_euler()
sun('Four o’clock • west', (1,.49,-.76),7.3,(1,.71,.41),1.7)
sun('Warm return from promenade',(-.12,1,-.28),1.8,(1,.82,.6),14)
mist=material('Salt haze',(.9,.92,1))
t=mist.node_tree
t.nodes.remove(t.nodes['Principled BSDF'])
scatter=node(t,'VolumeScatter',-70,40)
scatter.inputs['Density'].default_value=.0036
scatter.inputs['Anisotropy'].default_value=.29
t.links.new(scatter.outputs[0],t.nodes['Material Output'].inputs['Volume'])
box(mist,-20,0,11,114,106,27)
haze=flush('Marine layer | thin scattering volume')
haze.display_type='WIRE'

group('09  |  Camera • single take')
cam=bpy.data.cameras.new('Vista | 22 mm')
obj=new('Descending through the nave',cam)
s.camera=obj
cam.lens=22
cam.clip_end=600
cam.dof.use_dof=True
cam.dof.aperture_fstop=6.3
for frame,y,x,z,pitch,yaw,focus in [
    (1,-40,6.7,10.6,-9,-2,39),(49,-34,6.6,9.9,-10,-2,34),
    (91,-24,6.3,7,-10,-1,25),(121,-15,6.4,4.58,-7,2,20),
    (162,-3,7.3,2.88,-2,5,18),(193,5,8.6,2.65,2,4,17),
    (215,9.6,9.35,2.87,17,1,18),(241,12.6,9.85,3.4,43,-2,22)]:
    key(obj,'location',frame,(x,y,z))
    key(obj,'rotation_euler',frame,(radians(90+pitch),0,radians(-yaw)))
    key(cam.dof,'focus_distance',frame,focus)
for label,f in [('Establish',1),('Descend',49),('Skim',121),('Look up',193)]:
    s.timeline_markers.new(label,frame=f)
s.frame_set(1)
r.image_settings.file_format='FFMPEG'
r.ffmpeg.format='MPEG4'
r.ffmpeg.codec='H264'
r.ffmpeg.constant_rate_factor='PERC_LOSSLESS'
r.ffmpeg.audio_codec='AAC'
r.filepath='//Sutro1896-Master.mp4'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.shading.color_type='MATERIAL'
if __name__ == '__main__':
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'Sutro1896-Cinema.blend'),compress=True)
