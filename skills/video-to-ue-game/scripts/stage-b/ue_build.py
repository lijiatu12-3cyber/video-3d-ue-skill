# -*- coding: utf-8 -*-
"""在 UE 编辑器内执行：导入 GLB / UI 贴图 → 生成 /Game/Maps/YuejiRoom 关卡（悦己阅读室参考实现）。
读取 <脚本目录>/../assets_v2 下的 SM_YuejiRoom2 / SM_CushionRound / SM_CushionPalette / SM_YuejiCollision
与 ui/*.png；交互坐垫由 ue_cushions.py 负责生成（本脚本不摆坐垫）。
运行：
  UnrealEditor-Cmd.exe <UE安装目录>\\Engine\\Binaries\\Win64\\UnrealEditor-Cmd.exe <工程路径>\\<Project>.uproject -ExecutePythonScript=<此脚本> -unattended -nosplash
"""
import os
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, '..', 'assets_v2'))
LOG_PATH = os.path.normpath(os.path.join(HERE, '..', 'logs', 'ue_build.log'))


def log(msg):
    print('[YUEJI] ' + str(msg))
    unreal.log('[YUEJI] ' + str(msg))
    try:
        with open(LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(str(msg) + '\n')
    except Exception:
        pass


EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
SMES = None
try:
    SMES = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
except Exception as e:
    log('StaticMeshEditorSubsystem unavailable: %s' % e)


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
    # Interchange 会把 GLB 导入成 <folder>/<name>/StaticMeshes/<name> 的子目录结构
    for p in ['/Game/YuejiRoom/%s/StaticMeshes/%s' % (folder, name),
              '/Game/YuejiRoom/%s' % name]:
        a = find_asset(p)
        if a:
            return a, p
    return None, None


def is_project_actor(a):
    """重建关卡时只清理本工程生成/本工程的 actor，不误删别人地图里的东西。"""
    try:
        tags = set(str(t) for t in a.get_editor_property('tags'))
    except Exception:
        tags = set()
    if tags & {'YuejiRoom', 'YuejiCollision'}:
        return True
    try:
        label = a.get_actor_label()
    except Exception:
        label = ''
    if label.startswith(('YuejiRoom_', 'YuejiCushion_', 'Cushion_', 'Downlight_', 'CorridorFill_',
                         'Sky_Outside', 'Sky_Corridor')):
        return True
    if label in ('Sun_Window', 'Window_SoftLight', 'Sky_Light', 'PostProcess_Global', 'PlayerStart_Entrance'):
        return True
    try:
        if a.get_class().get_name() == 'YuejiInteractable':
            return True
        mc = a.get_component_by_class(unreal.StaticMeshComponent)
        if mc:
            sm = mc.get_editor_property('static_mesh')
            if sm and '/Game/YuejiRoom/' in sm.get_path_name():
                return True
    except Exception:
        pass
    return False


def main():
    log('=== session start ===')
    with open(LOG_PATH, 'w', encoding='utf-8') as f:
        f.write('')

    # ------------------------------------------------------------------ 1) 导入房间 / 坐垫基准网格 / 坐垫材质色板 / 碰撞代理
    for glb, name in [('SM_YuejiRoom2.glb', 'SM_YuejiRoom2'),
                      ('SM_CushionRound.glb', 'SM_CushionRound'),
                      ('SM_CushionPalette.glb', 'SM_CushionPalette'),
                      ('SM_YuejiCollision.glb', 'SM_YuejiCollision')]:
        m, path = find_mesh(name, name)
        if m:
            log('already imported: %s' % path)
            continue
        p = os.path.join(ASSETS, glb)
        log('import %s' % p)
        try:
            paths = import_file(p, '/Game/YuejiRoom')
            log('  -> %d assets' % len(paths))
        except Exception as e:
            log('  import FAILED: %s' % e)

    room_mesh, room_path = find_mesh('SM_YuejiRoom2', 'SM_YuejiRoom2')
    cushion_mesh, cushion_path = find_mesh('SM_CushionRound', 'SM_CushionRound')
    palette_mesh, palette_path = find_mesh('SM_CushionPalette', 'SM_CushionPalette')
    coll_mesh, coll_path = find_mesh('SM_YuejiCollision', 'SM_YuejiCollision')
    log('meshes: room=%s cushion=%s palette=%s coll=%s' % (room_path, cushion_path, palette_path, coll_path))

    # Nanite 不支持半透明材质（窗帘/窗玻璃/叶片/Logo 会被丢弃），这里关掉 Nanite 改用普通网格
    if SMES:
        for m, nm in [(room_mesh, 'SM_YuejiRoom2'), (cushion_mesh, 'SM_CushionRound'),
                      (palette_mesh, 'SM_CushionPalette'), (coll_mesh, 'SM_YuejiCollision')]:
            if not m:
                continue
            try:
                ns = m.get_editor_property('nanite_settings')
                ns.set_editor_property('enabled', False)
                SMES.set_nanite_settings(m, ns, True)
                EAL.save_loaded_asset(m)
                log('nanite disabled: %s -> enabled=%s' % (nm, m.get_editor_property('nanite_settings').get_editor_property('enabled')))
            except Exception as e:
                log('nanite disable failed for %s: %s' % (nm, e))

    # ------------------------------------------------------------------ 2) 碰撞代理：复杂碰撞（逐三角面）
    if coll_mesh and SMES:
        try:
            ok = SMES.set_collision_complexity(coll_mesh, unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            log('set_collision_complexity(%s) -> %s' % (coll_mesh.get_name(), ok))
            EAL.save_loaded_asset(coll_mesh)
        except Exception as e:
            log('set_collision_complexity failed: %s' % e)

    # ------------------------------------------------------------------ 3) 导入 UI 贴图
    ui_dir = os.path.join(ASSETS, 'ui')
    ui_names = ['T_HudHeader', 'T_HudPromptPick', 'T_HudPromptDrop', 'T_HudToastPicked',
                'T_HudToastDropped', 'T_HudToastWelcome', 'T_HudToastBlocked', 'T_HudToastAim', 'T_HudEsc']
    for n in ui_names:
        p = os.path.join(ui_dir, n + '.png')
        try:
            if not EAL.does_asset_exist('/Game/UI/' + n):
                import_file(p, '/Game/UI', n)
            tex = find_asset('/Game/UI/' + n)
            if tex:
                tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
                tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
                tex.set_editor_property('srgb', True)
                tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
                tex.set_editor_property('never_stream', True)
                EAL.save_loaded_asset(tex)
            log('ui %s ok' % n)
        except Exception as e:
            log('ui %s FAILED: %s' % (n, e))

    # ------------------------------------------------------------------ 4) 新建关卡
    map_path = '/Game/Maps/YuejiRoom'
    try:
        ok = LES.new_level(map_path)
        log('new_level -> %s' % ok)
        if not ok:
            # 关卡已存在：只清掉本工程的 actor 后重建，不动别人的 actor（见 references/03 B17）
            old = EAS.get_all_level_actors()
            n = 0
            for a in old:
                if is_project_actor(a):
                    try:
                        EAS.destroy_actor(a)
                        n += 1
                    except Exception:
                        pass
            log('cleared %d project actors from existing level (kept %d foreign)' % (n, len(old) - n))
    except Exception as e:
        log('new_level via subsystem failed: %s' % e)

    log('current level: %s' % LES.get_current_level().get_path_name())

    # ------------------------------------------------------------------ 5) 房间模型
    if room_mesh:
        a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0))
        a.set_actor_label('YuejiRoom_Room')
        a.set_editor_property('tags', ['YuejiRoom'])
        comp = a.static_mesh_component
        comp.set_mobility(unreal.ComponentMobility.STATIC)
        comp.set_static_mesh(room_mesh)
        comp.set_collision_profile_name('NoCollision')
        comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        comp.set_editor_property('cast_shadow', True)
        log('room actor spawned: collision=%s profile=%s' % (comp.get_collision_enabled(), comp.get_collision_profile_name()))

    # ------------------------------------------------------------------ 6) 碰撞代理 actor（隐藏，仅碰撞）
    if coll_mesh:
        a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0))
        a.set_actor_label('YuejiRoom_Collision')
        a.set_editor_property('tags', ['YuejiCollision'])
        comp = a.static_mesh_component
        comp.set_mobility(unreal.ComponentMobility.STATIC)
        comp.set_static_mesh(coll_mesh)
        comp.set_mobility(unreal.ComponentMobility.STATIC)
        comp.set_collision_profile_name('BlockAll')
        comp.set_editor_property('generate_overlap_events', False)
        comp.set_editor_property('can_ever_affect_navigation', False)
        comp.set_editor_property('cast_shadow', False)
        a.set_actor_hidden_in_game(True)
        log('collision actor spawned')

    # ------------------------------------------------------------------ 7) 灯光
    # 7.1 天花筒灯（与 Blender 场景一致的 14 个位置）
    spots = [(-55, 90), (55, 90), (-55, 235), (55, 235), (-55, 375), (55, 375), (-55, 515), (55, 515),
             (-55, 605), (55, 605), (-50, -90), (50, -90), (-50, -210), (50, -210)]
    for i, (x, y) in enumerate(spots):
        L = EAS.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, -y, 258.0), unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0))
        L.set_actor_label('Downlight_%02d' % i)
        c = L.get_component_by_class(unreal.PointLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity', 150.0)
        c.set_editor_property('attenuation_radius', 820.0)
        c.set_editor_property('source_radius', 3.5)
        c.set_editor_property('use_temperature', True)
        c.set_editor_property('temperature', 4200.0)
        c.set_editor_property('cast_shadows', i in (4, 5, 6, 7))
        c.set_editor_property('indirect_lighting_intensity', 1.0)
    log('downlights spawned: %d' % len(spots))

    # 7.2 窗外方向光
    dl = EAS.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, -900, 500), unreal.Rotator(pitch=0.0, yaw=90.0, roll=0.0))
    dl.set_actor_label('Sun_Window')
    dl.set_actor_rotation(unreal.Rotator(pitch=-35.0, yaw=90.0, roll=0.0), False)
    dc = dl.get_component_by_class(unreal.DirectionalLightComponent)
    dc.set_mobility(unreal.ComponentMobility.MOVABLE)
    dc.set_editor_property('intensity', 2.6)
    dc.set_editor_property('use_temperature', True)
    dc.set_editor_property('temperature', 5600.0)
    dc.set_editor_property('cast_shadows', True)
    dc.set_editor_property('dynamic_shadow_distance_movable_light', 4000.0)
    dc.set_editor_property('atmosphere_sun_light', False)

    # 7.3 窗口面光源（柔光补光）
    rl = EAS.spawn_actor_from_class(unreal.RectLight, unreal.Vector(0, -628, 175), unreal.Rotator(pitch=0.0, yaw=90.0, roll=0.0))
    rl.set_actor_label('Window_SoftLight')
    rc = rl.get_component_by_class(unreal.RectLightComponent)
    rc.set_mobility(unreal.ComponentMobility.MOVABLE)
    rc.set_editor_property('intensity', 380.0)
    rc.set_editor_property('source_width', 150.0)
    rc.set_editor_property('source_height', 120.0)
    rc.set_editor_property('attenuation_radius', 900.0)
    rc.set_editor_property('use_temperature', True)
    rc.set_editor_property('temperature', 6000.0)
    rc.set_editor_property('cast_shadows', False)

    # 7.4 天光
    sl = EAS.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 300), unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0))
    sl.set_actor_label('Sky_Light')
    sc = sl.get_component_by_class(unreal.SkyLightComponent)
    sc.set_mobility(unreal.ComponentMobility.MOVABLE)
    sc.set_editor_property('real_time_capture', False)
    try:
        sc.set_editor_property('source_type', unreal.SkyLightSourceType.SLS_CAPTURED_SCENE)
    except Exception as e:
        log('skylight source_type: %s' % e)
    sc.set_editor_property('intensity', 0.6)
    sc.set_editor_property('cast_shadows', False)
    sc.set_editor_property('lower_hemisphere_color', unreal.LinearColor(0.05, 0.05, 0.06, 1.0))
    try:
        sc.recapture_sky()
    except Exception as e:
        log('recapture_sky: %s' % e)

    # 7.5 入口补光（让走廊不至于全黑）
    for i, (x, y) in enumerate([(-50, 150), (50, 150)]):
        L = EAS.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, 250.0), unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0))
        L.set_actor_label('CorridorFill_%d' % i)
        c = L.get_component_by_class(unreal.PointLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity', 110.0)
        c.set_editor_property('attenuation_radius', 700.0)
        c.set_editor_property('use_temperature', True)
        c.set_editor_property('temperature', 3600.0)
        c.set_editor_property('cast_shadows', False)
    log('sun/rect/sky lights spawned')

    # ------------------------------------------------------------------ 8) 后期处理
    ppv = EAS.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0))
    ppv.set_actor_label('PostProcess_Global')
    try:
        ppv.set_editor_property('unbound', True)
    except Exception as e:
        log('ppv unbound failed: %s' % e)
    s = ppv.get_editor_property('settings')
    for k, v in [
        ('override_auto_exposure_min_brightness', True), ('auto_exposure_min_brightness', 1.0),
        ('override_auto_exposure_max_brightness', True), ('auto_exposure_max_brightness', 5.0),
        ('override_auto_exposure_bias', True), ('auto_exposure_bias', -2.05),
        ('override_bloom_intensity', True), ('bloom_intensity', 0.55),
        ('override_bloom_threshold', True), ('bloom_threshold', -1.0),
        ('override_vignette_intensity', True), ('vignette_intensity', 0.22),
        ('override_film_grain_intensity', True), ('film_grain_intensity', 0.0),
        ('override_motion_blur_amount', True), ('motion_blur_amount', 0.0),
        ('override_ambient_occlusion_intensity', True), ('ambient_occlusion_intensity', 0.55),
        ('override_lens_flare_intensity', True), ('lens_flare_intensity', 0.0),
    ]:
        try:
            s.set_editor_property(k, v)
        except Exception as e:
            log('pp setting %s failed: %s' % (k, e))
    ppv.set_editor_property('settings', s)
    log('post process spawned')

    # ------------------------------------------------------------------ 9) 玩家出生点
    ps = EAS.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(10.0, -100.0, 96.0), unreal.Rotator(pitch=0.0, yaw=-90.0, roll=0.0))
    ps.set_actor_label('PlayerStart_Entrance')
    log('player start spawned')

    # ------------------------------------------------------------------ 10) 世界设置：默认 GameMode
    ws = None
    for getter in [
        lambda: LES.get_current_level().get_world_settings(),
        lambda: unreal.EditorLevelLibrary.get_editor_world().get_world_settings(),
        lambda: [x for x in EAS.get_all_level_actors() if isinstance(x, unreal.WorldSettings)][0],
    ]:
        try:
            ws = getter()
            if ws:
                break
        except Exception:
            pass
    if ws:
        try:
            ws.set_editor_property('default_game_mode', unreal.YuejiGameMode)
            log('world default_game_mode set -> %s' % ws.get_editor_property('default_game_mode'))
        except Exception as e:
            log('default_game_mode set failed: %s' % e)
    else:
        log('world settings not found')


    # ------------------------------------------------------------------ 11) 保存
    try:
        ok = LES.save_current_level()
        log('save_current_level -> %s' % ok)
    except Exception as e:
        log('save_current_level failed: %s' % e)
    for d in ['/Game/YuejiRoom', '/Game/UI', '/Game/Maps']:
        try:
            EAL.save_directory(d, only_if_is_dirty=False, recursive=True)
        except Exception as e:
            log('save_directory %s failed: %s' % (d, e))
    log('=== session done ===')


try:
    main()
except Exception as e:
    import traceback
    log('FATAL: %s\n%s' % (e, traceback.format_exc()))
