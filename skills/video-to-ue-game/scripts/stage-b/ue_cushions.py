# -*- coding: utf-8 -*-
"""在 UE 编辑器内执行（悦己阅读室参考实现）：
  - 确保 SM_YuejiRoom2（不含坐垫的房间网格）已导入并换到房间 actor 上（逐槽赋材质）
  - 导入居中原点的基准坐垫 SM_CushionRound 与坐垫材质色板 SM_CushionPalette（若尚未导入）
  - 按 export_info.json 把 6 只坐垫都做成 AYuejiInteractable（位置/缩放/材质按导出清单）
新场景：交互物类型、摆放、交互规则由项目参数决定，本脚本只是「坐在垫子上的拾取/放下」参考实现。
运行：UnrealEditor-Cmd.exe <工程路径>\\<Project>.uproject -ExecutePythonScript=<此脚本> -unattended -nosplash（脚本复制到 <项目>\\scripts\\ 下运行）
"""
import os
import json
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, '..', 'assets_v2'))
LOG_PATH = os.path.normpath(os.path.join(HERE, '..', 'logs', 'ue_cushions.log'))

EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
SMES = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

_logs = []
def log(msg):
    s = str(msg)
    _logs.append(s)
    print('[YUEJI2] ' + s)
    unreal.log('[YUEJI2] ' + s)
    try:
        with open(LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(s + '\n')
    except Exception:
        pass

try:
    with open(LOG_PATH, 'w', encoding='utf-8') as f:
        f.write('')
except Exception:
    pass


def import_file(path, dest, name=None, replace=True):
    task = unreal.AssetImportTask()
    task.filename = path
    task.destination_path = dest
    if name:
        task.destination_name = name
    task.automated = True
    task.replace_existing = replace
    task.save = True
    AT.import_asset_tasks([task])
    return list(task.imported_object_paths)


def find_asset(path):
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    return None


def find_mesh(folder, name):
    for p in ['/Game/YuejiRoom/%s/StaticMeshes/%s' % (folder, name), '/Game/YuejiRoom/%s' % name]:
        a = find_asset(p)
        if a:
            return a, p
    return None, None


LES.load_level('/Game/Maps/YuejiRoom')

# ------------------------------------------------------------------ 1) 导入新房间网格
new_mesh, new_path = find_mesh('SM_YuejiRoom2', 'SM_YuejiRoom2')
if not new_mesh:
    paths = import_file(os.path.join(ASSETS, 'SM_YuejiRoom2.glb'), '/Game/YuejiRoom')
    log('imported: %s' % paths)
    new_mesh, new_path = find_mesh('SM_YuejiRoom2', 'SM_YuejiRoom2')
log('new mesh: %s' % new_path)
if not new_mesh:
    log('FATAL: new mesh not found')
    raise SystemExit(0)

try:
    ns = new_mesh.get_editor_property('nanite_settings')
    if ns.get_editor_property('enabled'):
        ns.set_editor_property('enabled', False)
        SMES.set_nanite_settings(new_mesh, ns, True)
        log('nanite disabled on new mesh')
except Exception as e:
    log('nanite: %s' % e)

mats = []
for sm in new_mesh.get_editor_property('static_materials'):
    mi = sm.get_editor_property('material_interface')
    mats.append(mi)
log('new mesh material slots: %d' % len(mats))
log('first mats: %s' % [m.get_name() if m else None for m in mats[:8]])

# ------------------------------------------------------------------ 2) 房间 actor 换网格 + 逐个槽赋材质
room = None
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'YuejiRoom_Room':
        room = a
        break
if not room:
    log('FATAL: room actor not found')
    raise SystemExit(0)
comp = room.static_mesh_component
comp.set_static_mesh(new_mesh)
for i, m in enumerate(mats):
    if m:
        comp.set_material(i, m)
comp.set_collision_profile_name('NoCollision')
log('room actor mesh swapped -> SM_YuejiRoom2 (%d slots)' % len(mats))

# ------------------------------------------------------------------ 3) 6 只可交互坐垫
with open(os.path.join(ASSETS, 'export_info.json'), 'r', encoding='utf-8') as f:
    info = json.load(f)
cushions = info.get('cushions', [])
log('cushions in export: %d' % len(cushions))

# 旧的可交互坐垫删掉（新网格里已没有烘焙坐垫）；同时清掉上次运行残留的 YuejiCushion_* actor
for a in list(EAS.get_all_level_actors()):
    label = a.get_actor_label()
    if label in ('Cushion_Brown', 'YuejiCushion_Old') or label.startswith('YuejiCushion_'):
        log('destroy old cushion actor: %s' % label)
        EAS.destroy_actor(a)

cushion_mesh, cushion_path = find_mesh('SM_CushionRound', 'SM_CushionRound')
if not cushion_mesh:
    paths = import_file(os.path.join(ASSETS, 'SM_CushionRound.glb'), '/Game/YuejiRoom')
    log('imported SM_CushionRound: %s' % paths)
    cushion_mesh, cushion_path = find_mesh('SM_CushionRound', 'SM_CushionRound')
log('cushion mesh: %s' % cushion_path)

palette_mesh, palette_path = find_mesh('SM_CushionPalette', 'SM_CushionPalette')
if not palette_mesh:
    paths = import_file(os.path.join(ASSETS, 'SM_CushionPalette.glb'), '/Game/YuejiRoom')
    log('imported SM_CushionPalette: %s' % paths)
    palette_mesh, palette_path = find_mesh('SM_CushionPalette', 'SM_CushionPalette')
log('cushion palette: %s' % palette_path)

# 基准网格来自居中原点的 SM_CushionRound（Cushion_Brown），比例基准取导出清单里的基准坐垫尺寸
cushion_info = info.get('cushion', {})
base_size = cushion_info.get('size', [0.3779, 0.3779, 0.07])
BASE_W, BASE_D, BASE_H = base_size[0], base_size[1], base_size[2]
log('base cushion size (m): %.4f x %.4f x %.4f' % (BASE_W, BASE_D, BASE_H))

# 坐垫 4 种颜色材质：优先从色板/坐垫网格的导入目录找，再退回房间网格的材质目录
MAT_DIRS = ['/Game/YuejiRoom/SM_CushionPalette/Materials/',
            '/Game/YuejiRoom/SM_CushionRound/Materials/',
            '/Game/YuejiRoom/SM_YuejiRoom2/Materials/',
            '/Game/YuejiRoom/Materials/']
mat_map = {}
for p in ['M_CushionYellow', 'M_CushionCream', 'M_CushionBrown', 'M_CushionBeige']:
    a = None
    for d in MAT_DIRS:
        a = find_asset(d + p)
        if a:
            break
    mat_map[p] = a
    log('mat %s: %s' % (p, (a.get_path_name() if a else 'MISSING')))

spawned = 0
for c in cushions:
    name = c['name']
    cx, cy, cz = c['center']
    sx, sy, sz = c['size']
    mat_name = c.get('material', 'M_CushionBrown')
    # Blender(m) -> UE(cm)：x*100, -y*100, z*100
    loc = unreal.Vector(round(cx * 100.0, 2), round(-cy * 100.0, 2), round(cz * 100.0, 2))
    rot = unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0)
    try:
        a = EAS.spawn_actor_from_class(unreal.YuejiInteractable, loc, rot)
        label = 'YuejiCushion_' + name.replace('Cushion_', '')
        a.set_actor_label(label)
        mc = a.get_editor_property('mesh')
        mc.set_mobility(unreal.ComponentMobility.MOVABLE)
        if cushion_mesh:
            mc.set_static_mesh(cushion_mesh)
        # 每个坐垫的尺寸不同：用缩放匹配基准网格的包围盒尺寸
        a.set_actor_scale3d(unreal.Vector(round(sx / BASE_W, 4), round(sy / BASE_D, 4), round(sz / BASE_H, 4)))
        mm = mat_map.get(mat_name)
        if mm:
            mc.set_material(0, mm)
        else:
            log('mat %s missing -> keeps mesh default material' % mat_name)
        pb = a.get_editor_property('pick_box')
        pb.set_box_extent(unreal.Vector(round(sx * 50.0 + 1.0, 2), round(sy * 50.0 + 1.0, 2), round(sz * 50.0 + 0.6, 2)), False)
        log('spawn %s at %.1f,%.1f,%.1f scale %.3f,%.3f,%.3f mat %s' % (label, loc.x, loc.y, loc.z, sx / BASE_W, sy / BASE_D, sz / BASE_H, mat_name))
        spawned += 1
    except Exception as e:
        log('spawn FAILED %s: %s' % (name, e))
log('cushions spawned: %d' % spawned)

# 让世界分区/光照等不因保存而报错：直接保存关卡
saved = LES.save_current_level()
log('level saved: %s' % saved)
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'YuejiRoom_Room':
        log('room bounds origin=%s extent=%s' % (a.get_actor_bounds(False)[0], a.get_actor_bounds(False)[1]))
log('C U S H I O N S  D O N E')
