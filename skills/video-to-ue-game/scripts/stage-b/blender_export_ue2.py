# -*- coding: utf-8 -*-
"""
从 yueji_room.blend 生成 UE 专用资产（不修改源文件，只读打开、不在场景里留东西）：
  - SM_YuejiRoom2.glb       : 除 Cushion_* 外的全部可见几何，合并为 1 个网格（世界原点为轴心）
  - SM_CushionRound.glb     : 基准坐垫（Cushion_Brown）单独导出，网格居中、物体在原点（轴心 = 包围盒中心）
  - SM_CushionPalette.glb   : 4 个坐垫材质的小色板（只为了让坐垫颜色材质随导入进 UE，不摆进关卡）
  - SM_YuejiCollision.glb   : 由若干简单盒组成的隐形碰撞体
  - export_info.json        : 房间包围盒 / 坐垫清单（位置、尺寸、材质）/ 碰撞盒表
运行： blender -b <你的>.blend --python blender_export_ue2.py [-- <输出目录>]
输出目录默认 <脚本目录>/../assets_v2；可用 `-- <dir>` 覆盖。本脚本按悦己阅读室参考场景写死了
BOXES / 坐垫对象名 Cushion_Brown，新场景请按参考视频重新量取后改写（见 references/02 的 BOXES 表）。
"""
import bpy, bmesh, os, json, math, time
from mathutils import Matrix, Vector

import sys
_argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(_argv[0]) if _argv else os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets_v2'))
os.makedirs(OUT, exist_ok=True)
t0 = time.time()

# ---------------------------------------------------------------- 0) clean view layer for export
scene = bpy.context.scene
vl = bpy.context.view_layer
exp_coll = bpy.data.collections.new('UE_EXPORT')
scene.collection.children.link(exp_coll)

# ---------------------------------------------------------------- 1) collision boxes (metres, world)
# 统一用 (x0,x1) (y0,y1) (z0,z1) 表示；墙面内侧与实际墙面齐平，碰撞体略向墙内加厚
BOXES = []
def B(name, x0, x1, y0, y1, z0, z1):
    BOXES.append((name, x0, x1, y0, y1, z0, z1))

# 地板 / 天花板 / 四周墙（门与窗都按封闭处理：门扇关闭、窗台不可翻越）
B('floor',        -2.20, 2.20, -3.20, 6.75, -0.12, 0.00)
B('ceiling',      -2.20, 2.20, -3.20, 6.75, 2.72, 2.90)
B('wall_left',    -2.05, -1.80, -3.00, 6.60, 0.00, 2.72)
B('wall_right',    1.80, 2.05, -3.00, 6.60, 0.00, 2.72)
B('wall_window',  -2.05, 2.05, 6.40, 6.55, 0.00, 2.72)
B('wall_corr',    -2.05, 2.05, -2.98, -2.80, 0.00, 2.72)

# 波浪长凳（沿 y 分段，碰撞面在视觉前沿之后 1~2cm，避免"隐形墙"）
for i, (y0, y1, xf) in enumerate([(2.16, 2.70, -1.15), (2.70, 3.20, -1.15), (3.20, 3.70, -1.21),
                                 (3.70, 4.20, -1.25), (4.20, 4.70, -1.34), (4.70, 5.20, -1.34),
                                 (5.20, 5.72, -1.26)]):
    B(f'bench_{i}', -1.80, xf, y0, y1, 0.00, 0.42)
B('bench_end_near', -1.80, -1.10, 2.14, 2.20, 0.00, 0.42)
B('bench_end_far',  -1.80, -1.20, 5.72, 5.74, 0.00, 0.42)

# 书架墙（前沿 = 最深的柜体前沿 1.42）
B('bookshelf', 1.42, 2.05, 1.20, 6.20, 0.00, 2.72)

# 窗边花箱 / 暖气片（高的两个花箱整高封闭，避免穿进树冠）
B('planter_L', -1.80, -0.92, 5.85, 6.42, 0.00, 2.72)
B('planter_C', -0.14, 0.42, 5.99, 6.40, 0.00, 1.05)
B('planter_R',  0.80, 1.80, 5.90, 6.42, 0.00, 2.72)
B('radiator',  -0.82, 0.86, 6.16, 6.42, 0.00, 0.82)

# 走廊家具与盆栽
B('corr_bench',  -0.47, 1.07, -2.76, -2.31, 0.00, 0.45)
B('corr_ledge',   1.52, 1.82, -2.52, -0.18, 0.00, 0.74)
B('corr_ledge_low', 1.58, 1.82, -2.75, -2.15, 0.00, 0.42)
B('corr_plant',   1.12, 1.64, -2.36, -1.84, 0.00, 0.72)

# ---------------------------------------------------------------- 2) helpers: evaluated mesh -> new object
dg = bpy.context.evaluated_depsgraph_get()

def eval_object_to_mesh(ob):
    """返回 (mesh, materials)，几何已烘焙到世界坐标。"""
    ev = ob.evaluated_get(dg)
    try:
        me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    except Exception as e:
        print('ERR new_from_object', ob.name, e)
        raise
    me.transform(ob.matrix_world)
    mats = [s.material for s in ev.material_slots] if hasattr(ev, 'material_slots') else []
    me.materials.clear()
    for m in mats:
        me.materials.append(m)
    return me, mats

# ---------------------------------------------------------------- 3) room mesh: merge all visual objects except ALL cushions
cushion_name = 'Cushion_Brown'
vis = [o for o in scene.objects if o.type in {'MESH', 'CURVE', 'FONT'} and not o.name.startswith('Cushion_')]
print('visual objects to merge:', len(vis))

# 先收集每对象的求值网格，再逐个创建新对象并 join（保留材质槽）
temp_objs = []
tris_sum = 0
for ob in vis:
    me, mats = eval_object_to_mesh(ob)
    try:
        me.calc_loop_triangles()
        tris_sum += len(me.loop_triangles)
    except Exception:
        pass
    t = bpy.data.objects.new('ue_' + ob.name, me)
    exp_coll.objects.link(t)
    temp_objs.append(t)

# 目标对象（第一个，取名字）——join 后所有几何进入它的局部空间
target = temp_objs[0]
target.name = 'SM_YuejiRoom2'
target.data.name = 'SM_YuejiRoom2'
for t in temp_objs:
    t.select_set(True)
vl.objects.active = target
try:
    with bpy.context.temp_override(active_object=target, object=target,
                                   selected_objects=temp_objs, selected_editable_objects=temp_objs):
        bpy.ops.object.join()
    print('join ok')
except Exception as e:
    print('JOIN FAILED:', e)
    raise

# 烘焙世界矩阵 -> 以世界原点为轴心
target.data.transform(target.matrix_world)
target.matrix_world = Matrix.Identity(4)
target.data.update()
target.data.calc_loop_triangles()
print('ROOM: objects merged', len(temp_objs), 'tris', len(target.data.loop_triangles),
      'verts', len(target.data.vertices), 'mats', len(target.data.materials))

# 平滑法线：如果存在自定义法线，确保自动平滑标签不被破坏（join/transform 已保留）
try:
    target.data.use_auto_smooth = True
except Exception:
    pass

# ---------------------------------------------------------------- 4) cushion: separate asset, pivot at bbox centre
cob = bpy.data.objects.get(cushion_name)
if cob is None:
    raise RuntimeError('Cushion_Brown not found')
cme, cmats = eval_object_to_mesh(cob)
cs = [v.co for v in cme.vertices]
cx = sum(v.x for v in cs) / len(cs); cy = sum(v.y for v in cs) / len(cs); cz = sum(v.z for v in cs) / len(cs)
x0 = min(v.x for v in cs); x1 = max(v.x for v in cs)
y0 = min(v.y for v in cs); y1 = max(v.y for v in cs)
z0 = min(v.z for v in cs); z1 = max(v.z for v in cs)
center = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
cme.transform(Matrix.Translation(-center))
ct = bpy.data.objects.new('SM_CushionRound', cme)
exp_coll.objects.link(ct)
ct.location = (0.0, 0.0, 0.0)   # 网格本身已居中；物体放原点，导入 UE 后轴心 = 包围盒中心
cme.materials.clear()
for m in cmats:
    cme.materials.append(m)
ct.data.calc_loop_triangles()
CUSHION_INFO = {
    'blender_center': [round(center.x, 4), round(center.y, 4), round(center.z, 4)],
    'size': [round(x1 - x0, 4), round(y1 - y0, 4), round(z1 - z0, 4)],
    'tris': len(ct.data.loop_triangles), 'verts': len(ct.data.vertices),
    'materials': [m.name for m in cme.materials if m],
}
print('CUSHION:', CUSHION_INFO)

# ---------------------------------------------------------------- 5) collision mesh
bm = bmesh.new()
for (name, x0, x1, y0, y1, z0, z1) in BOXES:
    vs = [bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)), bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0)),
          bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)), bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1))]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    for f in faces:
        try:
            bm.faces.new([vs[i] for i in f])
        except Exception as e:
            print('face err', name, e)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
cm = bpy.data.meshes.new('SM_YuejiCollision')
bm.to_mesh(cm); bm.free()
col_mat = bpy.data.materials.new('M_CollisionProxy')
col_mat.use_nodes = True
bsdf = col_mat.node_tree.nodes.get('Principled BSDF')
if bsdf:
    bsdf.inputs['Base Color'].default_value = (0.25, 0.35, 0.55, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.9
cm.materials.append(col_mat)
ct2 = bpy.data.objects.new('SM_YuejiCollision', cm)
exp_coll.objects.link(ct2)
cm.calc_loop_triangles()
print('COLLISION: boxes', len(BOXES), 'tris', len(cm.loop_triangles))

# ---------------------------------------------------------------- 6) export each asset as GLB
def export_glb(ob, path):
    for o in bpy.data.objects:
        o.select_set(False)
    ob.select_set(True)
    vl.objects.active = ob
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True,
        export_apply=False, export_cameras=False, export_lights=False,
        export_yup=True, export_image_format='AUTO', export_materials='EXPORT',
        export_normals=True, export_texcoords=True, export_tangents=False,
        export_animations=False, export_skins=False, export_extras=False,
    )
    print('EXPORTED', os.path.basename(path), round(os.path.getsize(path) / 1048576, 2), 'MB')

# collect cushion specs (all Cushion_* objects)
CUSHIONS = []
for co in scene.objects:
    if co.type == 'MESH' and co.name.startswith('Cushion_'):
        me2, mats2 = eval_object_to_mesh(co)
        vs = [v.co for v in me2.vertices]
        x0 = min(v.x for v in vs); x1 = max(v.x for v in vs)
        y0 = min(v.y for v in vs); y1 = max(v.y for v in vs)
        z0 = min(v.z for v in vs); z1 = max(v.z for v in vs)
        CUSHIONS.append({'name': co.name, 'center': [round((x0+x1)/2, 4), round((y0+y1)/2, 4), round((z0+z1)/2, 4)],
                         'size': [round(x1-x0, 4), round(y1-y0, 4), round(z1-z0, 4)],
                         'material': (mats2[0].name if mats2 and mats2[0] else '')})
print('CUSHIONS:', [c['name'] for c in CUSHIONS])
export_glb(target, os.path.join(OUT, 'SM_YuejiRoom2.glb'))
export_glb(ct, os.path.join(OUT, 'SM_CushionRound.glb'))
export_glb(ct2, os.path.join(OUT, 'SM_YuejiCollision.glb'))

# 坐垫颜色材质色板：把所有 Cushion_* 用到的材质挂到 4 个小面片上导出一个 GLB，
# 这样 bpy 里没有烘焙进房间网格的坐垫材质也会随导入进入 UE（SM_CushionPalette/Materials/）。
palette_mats = []
for c in CUSHIONS:
    m = bpy.data.materials.get(c.get('material', ''))
    if m is not None and m not in palette_mats:
        palette_mats.append(m)
if palette_mats:
    pme = bpy.data.meshes.new('_CushionPaletteTmp')
    pverts, pfaces, pmat_idx = [], [], []
    for i, _m in enumerate(palette_mats):
        b = len(pverts)
        x = i * 0.05
        pverts += [(x, 0.0, 0.0), (x + 0.02, 0.0, 0.0), (x + 0.02, 0.02, 0.0), (x, 0.02, 0.0)]
        pfaces.append((b, b + 1, b + 2, b + 3))
        pmat_idx.append(i)
    pme.from_pydata(pverts, [], pfaces)
    pme.update()
    for m in palette_mats:
        pme.materials.append(m)
    for poly, mi in zip(pme.polygons, pmat_idx):
        poly.material_index = mi
    pobj = bpy.data.objects.new('SM_CushionPalette', pme)
    exp_coll.objects.link(pobj)
    export_glb(pobj, os.path.join(OUT, 'SM_CushionPalette.glb'))
    print('CUSHION PALETTE MATS:', [m.name for m in palette_mats])
    bpy.data.objects.remove(pobj, do_unlink=True)
    bpy.data.meshes.remove(pme)

# 房间包围盒（供 UE 侧校验）
v = [target.data.vertices[i].co for i in range(0, len(target.data.vertices), 7)]
bx0 = min(p.x for p in v); bx1 = max(p.x for p in v)
by0 = min(p.y for p in v); by1 = max(p.y for p in v)
bz0 = min(p.z for p in v); bz1 = max(p.z for p in v)
info = {
    'room_bbox_blender_m': [[round(bx0, 3), round(bx1, 3)], [round(by0, 3), round(by1, 3)], [round(bz0, 3), round(bz1, 3)]],
    'room_tris': len(target.data.loop_triangles), 'room_verts': len(target.data.vertices),
    'room_materials': len(target.data.materials),
    'cushion': CUSHION_INFO,
    'collision_boxes': [list(b) for b in BOXES],
    'cushions': CUSHIONS,
}
with open(os.path.join(OUT, 'export_info.json'), 'w', encoding='utf-8') as f:
    json.dump(info, f, ensure_ascii=False, indent=1)
print('INFO', json.dumps(info, ensure_ascii=False))
print('DONE in', round(time.time() - t0, 1), 's')
