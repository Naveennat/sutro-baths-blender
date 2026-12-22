"""Native UHD raster edition of the Blender scene. Run sutro_cache.py first."""
import sys
import ctypes as ct
from pathlib import Path
import subprocess
import time
import numpy as np
from PIL import Image
import imageio_ffmpeg
import pyglet
from pyglet.gl import *
from pyglet.graphics.shader import Shader, ShaderProgram

base = Path(__file__).resolve().parents[1]/'assets'
cache = np.load(base/'Sutro-render.npz')
poses, cams, eyes = [cache[k] for k in ('poses','cams','eyes')]
solid, panes, liquid = map(int,cache['counts'])
W,H = 3840,2160
window = pyglet.window.Window(visible=False)
print('GPU:',gl_info.get_renderer(),flush=True)
vertex = """#version 430
layout(location=0) in vec3 position;
layout(location=1) in vec3 normal;
layout(location=2) in vec4 tint;
layout(location=3) in vec3 stride;
layout(location=4) in float id;
layout(binding=0) uniform sampler2D poses;
uniform mat4 camera;
uniform mat4 light;
uniform int mode;
out vec3 world, norm;
out vec4 paint;
vec4 bone(int k){return texelFetch(poses,ivec2(k,int(id)),0);}
void main(){
    mat4 model=mat4(bone(0),bone(1),bone(2),bone(3));
    world=(model*vec4(position+stride*bone(4).x,1)).xyz;
    norm=mat3(model)*normal; paint=tint;
    vec3 pt=world; if(mode==1) pt.z=-pt.z;
    gl_Position=(mode==0? light:camera)*vec4(pt,1.);
}
"""
fragment = """#version 430
in vec3 world,norm;
in vec4 paint;
uniform mat4 light;
uniform vec3 eye;
uniform int mode;
uniform float seconds;
layout(binding=1) uniform sampler2D shade;
layout(binding=2) uniform sampler2D mirrorTex;
layout(location=0) out vec4 result;
const vec3 sun=normalize(vec3(-1.,-.49,.76));
const vec3 bright=normalize(vec3(-.61,.83,.79));
float hash(vec2 p){
    vec3 k=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));
    k+=dot(k,k.yzx+33.33);
    return fract((k.x+k.y)*k.z);
}
float noise(vec2 p){
    vec2 i=floor(p),a=fract(p); a=a*a*(3.-2.*a);
    return mix(mix(hash(i),hash(i+vec2(1,0)),a.x),
        mix(hash(i+vec2(0,1)),hash(i+1.),a.x),a.y);
}
float wave(vec2 p){
    float t=seconds;
    return noise(p*vec2(1.05,2.85)+vec2(.29*t,-.41*t))
          +.32*noise(p*vec2(3.,6.)-vec2(.48*t,-.33*t))
          +.08*noise(p*vec2(8.,14.)+t*.49);
}
float lit(vec3 uv){
    return smoothstep(-.00012,.00012,texture(shade,uv.xy).r-uv.z);
}
float shadow(vec3 p){
    vec3 uv=(light*vec4(p,1)).xyz*.5+.5;
    if(any(lessThan(uv,vec3(0)))||any(greaterThan(uv,vec3(1)))) return 1.;
    uv.z-=.00017;
    vec2 d=vec2(.000137,0.);
    return .2*(lit(uv)+lit(uv+d.xyy)+lit(uv-d.xyy)+lit(uv+d.yxy)+lit(uv-d.yxy));
}
vec3 sky(vec3 dir){
    float u=max(dot(dir,bright),0.);
    vec3 air=mix(vec3(1.54,1.59,1.54),vec3(.27,.59,.94),sqrt(abs(dir.z)));
    return air+vec3(1.,.76,.44)*(2.7*pow(u,14.)+10.*pow(u,210.)+36.*pow(u,1600.));
}
void main(){
    vec3 p=world;
    if(mode==1 && p.z<0.) discard;
    vec3 origin=eye; if(mode==1) origin.z*=-1.;
    vec3 dir=normalize(p-origin);
    vec3 n=normalize(norm);
    if(dot(n,dir)>0.) n=-n;
    float dist=length(origin-p);
    int k=int(paint.w+.5);
    vec3 color=paint.rgb;
    float ao=1.-.33*exp(-abs(p.z-.34)*2.7);
    float vis=shadow(p+n*.019);
    float ndl=max(dot(n,sun),0.);
    float spec=pow(max(0.,dot(reflect(dir,n),sun)),34.);
    vec3 gold=vec3(1.,.707,.415);
    if(k==4){
        vec2 board=vec2(p.x+p.z*.12,p.y+p.z);
        float grain=noise(board*vec2(1.3,61.)+.87*noise(board*3.));
        color*=.64+.51*grain+.17*noise(board*vec2(1.6,9.));
    }
    if(k==5||k==8) color*=.68+.42*noise((p.xy+p.zz)*3.)+.17*noise((p.xy+p.zz)*17.);
    vec3 ambient=mix(vec3(.16,.16,.15),vec3(.6,.68,.82),.5+.5*n.z);
    ambient+=vec3(.11,.071,.033)*max(-n.y,0.);
    vec3 radiance=color*(ao*ambient+gold*vis*ndl*2.17);
    if(k==4||k==5||k==6){
        radiance+=vis*gold*spec*(k==6?2.1:.46);
        radiance+=vec3(.084,.092,.103)*pow(1.-max(0.,dot(n,-dir)),4.);
    }
    if(k==1){
        vec2 uv=p.xy+p.zz;
        radiance=sky(dir)*(.87+.095*noise(uv*1.37)+.08*noise(uv*.36));
        radiance+=.11*vec3(.56,.78,.82)*noise(uv*9.);
        if(p.z<12. && (p.x< -29.||p.x>33.||abs(p.y)>45.)){
            result=vec4(radiance,.28);return;
        }
    }
    if(k==3) radiance=vec3(5.,3.4,1.75);
    if(k==2){
        vec2 q=p.xy;
        float h=wave(q);
        vec2 slope=vec2(wave(q+vec2(.037,0))-h,wave(q+vec2(0,.037))-h);
        vec3 wn=normalize(vec3(slope*.64,1));
        vec2 uv=gl_FragCoord.xy/vec2(3840.,2160.);
        vec2 warp=slope*vec2(.083,.16)*min(1.,17./dist);
        vec3 refl=texture(mirrorTex,clamp(uv+warp,.001,.999)).rgb;
        float f=.052+.67*pow(1.-clamp(dot(-dir,wn),0.,1.),3.75);
        vec2 a=q*.91+warp*8.+.17*seconds;
        float b=abs(sin(2.8*a.x+sin(a.y*3.1))+sin(3.3*a.y+cos(a.x*2.9)));
        float lace=exp(-b*13.)+.34*exp(-b*4.);
        float caustic=lace*exp(-.045*dist);
        vec3 sea=mix(vec3(.024,.145,.127),vec3(.082,.398,.315),vis);
        sea*=.78+.28*h+.23*noise(q*.67+seconds*.1);
        sea+=vec3(.23,.45,.32)*caustic*(.31+.69*vis);
        if(p.z < -1.) sea=vec3(.034,.136,.16);
        radiance=mix(sea,refl,f)+gold*vis*3.*pow(max(dot(reflect(dir,wn),sun),0.),110.);
    }
    float fog=1.-exp(-dist*.0021);
    float beam=pow(max(0.,dot(dir,bright)),9.);
    vec3 haze=mix(vec3(.32,.325,.33),vec3(1.83,1.42,.84),beam);
    radiance=mix(radiance,haze,fog);
    result=vec4(radiance,1);
}
"""
screen = """#version 430
out vec2 uv;
void main(){
    vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(p*2.-1.,0.,1.);uv=p;
}
"""
grade = """#version 430
in vec2 uv;
layout(binding=3) uniform sampler2D beauty;
layout(binding=5) uniform sampler2D distances;
layout(location=0) out vec4 outColor;
uniform vec2 glint;
uniform mat4 previous;
float viewDepth(float d){return .1/(1.-d*(1.-.1/600.));}
void main(){
    vec2 q=uv-vec2(.5);
    vec2 stepSize=1./vec2(3840,2160);
    vec3 col=texture(beauty,uv).rgb;
    float d=texture(distances,uv).r;
    float z=viewDepth(d);
    vec4 before=previous*vec4(q*2.,d*2.-1.,1.);
    vec2 smear=clamp(before.xy/before.w*.5-q,vec2(-.022),vec2(.022))*.36;
    float radiusPx=clamp(3.2*abs(1./z-1./23.),.48,1.55);
    float contact=0.;
    for(int i=0;i<8;i++){
        float a=float(i)*2.4;
        vec2 offset=vec2(cos(a),sin(a))*stepSize;
        vec2 st=uv+offset*radiusPx+smear*((float(i)-3.5)/8.);
        col+=texture(beauty,st).rgb;
        float dz=z-viewDepth(texture(distances,uv+offset*clamp(240./z,3.,22.)).r);
        contact+=smoothstep(.022,.15,dz)*(1.-smoothstep(.25,1.2,dz));
    }
    col*= (1.-.056*contact)/9.;
    vec2 from=(glint-uv);
    float radius=length(from*vec2(1.77,1.));
    if(radius<.95){
        float scatter=0.;
        for(int i=1;i<=14;i++){
            vec3 c=texture(beauty,uv+from*(float(i)*.012)).rgb;
            scatter+=smoothstep(1.,3.,c.r);
        }
        col+=vec3(1.,.745,.411)*scatter*.032*exp(-radius*4.4);
    }
    col*=.72-.49*dot(q,q);
    col=col*(2.51*col+.03)/(col*(2.43*col+.59)+.14);
    col=mix(vec3(dot(col,vec3(.213,.715,.072))),col,.91);
    outColor=vec4(pow(clamp(col,0.,1.),vec3(.522)),1.);
}
"""
def program(v,f):
    return ShaderProgram(Shader(v,'vertex'),Shader(f,'fragment'))
main=program(vertex,fragment)
shadow=program(vertex,"""#version 430
void main(){}""")
finish=program(screen,grade)
def gen(func):
    obj=GLuint()
    func(1,ct.byref(obj))
    return obj.value
def tex(unit,w,h,internal,format):
    obj=gen(glGenTextures)
    glActiveTexture(GL_TEXTURE0+unit)
    glBindTexture(GL_TEXTURE_2D,obj)
    glTexImage2D(GL_TEXTURE_2D,0,internal,w,h,0,format,GL_FLOAT,None)
    for flag,val in [(GL_TEXTURE_MIN_FILTER,GL_LINEAR),(GL_TEXTURE_MAG_FILTER,GL_LINEAR),
                     (GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE),(GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE)]:
        glTexParameteri(GL_TEXTURE_2D,flag,val)
    return obj
def target(unit,w,h):
    fb=gen(glGenFramebuffers)
    glBindFramebuffer(GL_FRAMEBUFFER,fb)
    if unit==1:
        depth=tex(1,w,h,GL_DEPTH_COMPONENT24,GL_DEPTH_COMPONENT)
        glFramebufferTexture2D(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,GL_TEXTURE_2D,depth,0)
        glDrawBuffer(GL_NONE)
        glReadBuffer(GL_NONE)
    else:
        rgb=tex(unit,w,h,GL_RGBA8 if unit==4 else GL_RGBA16F,GL_RGBA)
        glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,rgb,0)
        if unit==3:
            depth=tex(5,w,h,GL_DEPTH_COMPONENT24,GL_DEPTH_COMPONENT)
            glFramebufferTexture2D(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,GL_TEXTURE_2D,depth,0)
        else:
            depth=gen(glGenRenderbuffers)
            glBindRenderbuffer(GL_RENDERBUFFER,depth)
            glRenderbufferStorage(GL_RENDERBUFFER,GL_DEPTH_COMPONENT24,w,h)
            glFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,GL_RENDERBUFFER,depth)
    assert glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE
    return fb,w,h
def bind(fb):
    glBindFramebuffer(GL_FRAMEBUFFER,fb[0])
    glViewport(0,0,fb[1],fb[2])
    glClearColor(.65,.84,1.,1.)
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT)
def matrix(p,name,m):
    loc=glGetUniformLocation(p.id,name.encode())
    if loc>=0:
        glUniformMatrix4fv(loc,1,GL_FALSE,m.ctypes.data_as(ct.POINTER(GLfloat)))

geometry=cache['geometry']
vao=gen(glGenVertexArrays)
glBindVertexArray(vao)
buf=gen(glGenBuffers)
glBindBuffer(GL_ARRAY_BUFFER,buf)
glBufferData(GL_ARRAY_BUFFER,geometry.nbytes,geometry.ctypes.data,GL_STATIC_DRAW)
offset=0
for i,dim in enumerate((3,3,4,3,1)):
    glEnableVertexAttribArray(i)
    glVertexAttribPointer(i,dim,GL_FLOAT,GL_FALSE,56,ct.c_void_p(offset))
    offset+=dim*4
del geometry
shadow_fb=target(1,6144,6144)
reflection=target(2,W//2,H//2)
color=target(3,W,H)
output=target(4,W,H)
pose=tex(0,5,poses.shape[1],GL_RGBA32F,GL_RGBA)
light=np.eye(4,dtype='f')
z=np.array([-1,-.49,.76])
z/=np.linalg.norm(z)
x=np.cross([0,0,1],z)
x/=np.linalg.norm(x)
light[:3,:3]=[x/61,np.cross(z,x)/55,-z/95]
light=light.T.copy()
glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
def render(i):
    glActiveTexture(GL_TEXTURE0)
    glBindTexture(GL_TEXTURE_2D,pose)
    glTexSubImage2D(GL_TEXTURE_2D,0,0,0,5,poses.shape[1],GL_RGBA,GL_FLOAT,poses[i].ctypes.data)
    glEnable(GL_DEPTH_TEST)
    glDepthFunc(GL_LESS)
    bind(shadow_fb)
    shadow.use()
    shadow['mode']=0
    matrix(shadow,'light',light)
    matrix(shadow,'camera',cams[i])
    glDrawArrays(GL_TRIANGLES,0,solid)
    main.use()
    main['eye']=tuple(float(x) for x in eyes[i])
    main['seconds']=i/24
    matrix(main,'camera',cams[i])
    matrix(main,'light',light)
    for num,fb in [(1,reflection),(2,color)]:
        bind(fb)
        main['mode']=num
        glActiveTexture(GL_TEXTURE2)
        glBindTexture(GL_TEXTURE_2D,0 if num==1 else mirror_id)
        glDrawArrays(GL_TRIANGLES,0,solid)
        glEnable(GL_BLEND)
        glDrawArrays(GL_TRIANGLES,solid,panes)
        glDisable(GL_BLEND)
        if num==2:
            glDrawArrays(GL_TRIANGLES,solid+panes,liquid)
    glDisable(GL_DEPTH_TEST)
    bind(output)
    finish.use()
    matrix(finish,'previous',np.ascontiguousarray(np.linalg.inv(cams[i])@cams[max(0,i-1)]))
    sun=cams[i].T@np.array([-.61,.83,.79,0.])
    finish['glint']=tuple(sun[:2]/max(.02,sun[3])*.5+.5)
    glDrawArrays(GL_TRIANGLES,0,3)
    frame=np.empty((H,W,3),dtype='u1')
    glReadPixels(0,0,W,H,GL_RGB,GL_UNSIGNED_BYTE,frame.ctypes.data)
    return frame

glActiveTexture(GL_TEXTURE2)
mirror=GLint()
glGetIntegerv(GL_TEXTURE_BINDING_2D,ct.byref(mirror))
mirror_id=mirror.value
start=time.monotonic()
if 'movie' in sys.argv:
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y',
         '-f','rawvideo','-pixel_format','rgb24','-video_size','3840x2160','-framerate','24',
         '-i','pipe:0','-vf','vflip,scale=out_color_matrix=bt709,format=yuv420p',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
         '-c:v','libx264','-preset','veryfast','-crf','15','-threads','10',str(base/'Sutro-picture.mp4')]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i in range(240):
            proc.stdin.write(render(i))
            if (i+1)%24==0:
                print('Frame',i+1,'elapsed',round(time.monotonic()-start,1),flush=True)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('picture encoding failed')
else:
    for i in [0,150,239]:
        img=Image.fromarray(render(i)[::-1])
        img.resize((1280,720),Image.Resampling.LANCZOS).save(base/f'proof{i}.png')
        print(i,round(time.monotonic()-start,2),flush=True)
window.close()
