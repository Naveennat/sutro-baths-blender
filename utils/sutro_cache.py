"""Run with Blender on the saved Cinema scene. No edits to the .blend."""
import bpy
import numpy as np
from pathlib import Path

s = bpy.context.scene
s.frame_set(1)
dg = bpy.context.evaluated_depsgraph_get()
objs = [o for o in s.objects if o.type == 'MESH' and not o.hide_render and o.display_type != 'WIRE']
parts = [[], [], []]
for ix, ob in enumerate(objs):
    mesh = ob.evaluated_get(dg).data
    mesh.calc_loop_triangles()
    n = len(mesh.vertices)
    def attr(seq, name, cols, dtype=np.float32):
        data = np.empty(len(seq)*cols, dtype)
        seq.foreach_get(name, data)
        return data.reshape(-1,cols)
    triangles = mesh.loop_triangles
    vi = attr(triangles,'vertices',3,np.int32).ravel()
    p = attr(mesh.vertices,'co',3)
    dv = np.zeros_like(p)
    if ob.data.shape_keys:
        keys = ob.data.shape_keys.key_blocks
        p = attr(keys[0].data,'co',3)
        dv = attr(keys[1].data,'co',3)-p
    normals = attr(mesh.corner_normals,'vector',3)[attr(triangles,'loops',3,np.int32).ravel()]
    colors = []
    for m in mesh.materials:
        kind = 0
        for match,code in [('Wavy',1),('Pacific |',2),('Opaline',3),('cedar',4),('Redwood',4),
                           ('Verdigris',5),('Old brass',6),('mosaic',7),('Greywacke',8),('Limewashed',8)]:
            if match in m.name:
                kind = code
                break
        colors.append([*m.diffuse_color[:3],kind])
    mat = np.array(colors,dtype='f')[attr(triangles,'material_index',1,np.int32).ravel()]
    category = np.where(mat[:,3]==1,1,np.where(mat[:,3]==2,2,0))
    for k in set(category.tolist()):
        mask = np.repeat(category==k,3)
        ids = vi[mask]
        data = np.column_stack((p[ids],normals[mask],np.repeat(mat[category==k],3,axis=0),
                                dv[ids],np.full(len(ids),ix,dtype='f')))
        parts[k].append(data)
batches = [np.concatenate(c) for c in parts]
del parts
poses = np.zeros((240,len(objs),5,4),'f')
cams = []
eyes = []
for frame in range(1,241):
    s.frame_set(frame)
    for j,ob in enumerate(objs):
        poses[frame-1,j,:4] = np.asarray(ob.matrix_world).T
        if ob.data.shape_keys:
            poses[frame-1,j,4,0] = ob.data.shape_keys.key_blocks[1].value
    camera = s.camera
    projection = camera.calc_matrix_camera(dg,x=3840,y=2160)
    cams.append(np.asarray(projection @ camera.matrix_world.inverted()).T)
    eyes.append(tuple(camera.matrix_world.translation))
cache = Path(bpy.data.filepath).parent / 'Sutro-render.npz'
np.savez(cache, geometry=np.concatenate(batches), counts=[len(c) for c in batches],
         poses=poses, cams=np.asarray(cams,'f'), eyes=np.asarray(eyes,'f'))
print('Cached',len(objs),'objects',sum(len(c)//3 for c in batches),'triangles',cache)
