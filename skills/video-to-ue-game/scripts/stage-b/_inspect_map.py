import os, unreal, traceback
MAP_PATH = '/Game/Maps/YuejiRoom'   # 新项目：改成自己的地图路径；交互类名 YuejiInteractable 一并改名
LOG = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'logs', 'inspect_map.txt'))
os.makedirs(os.path.dirname(LOG), exist_ok=True)
EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
out=[]
def log(s): out.append(str(s)); print('[INSPECT] '+str(s))
def safe(fn, d='ERR'):
    try: return fn()
    except Exception as e: return d + ' (' + str(e)[:80] + ')'
try:
    LES.load_level(MAP_PATH)
    for a in EAS.get_all_level_actors():
        cls=a.get_class().get_name()
        if cls in ('PointLight','RectLight','SkyLight','DirectionalLight'):
            log('LIGHT %s | %s | loc=%s' % (cls, a.get_actor_label(), a.get_actor_location()))
            continue
        log('ACTOR %s | %s | loc=%s rot=%s tags=%s' % (cls, a.get_actor_label(), a.get_actor_location(), a.get_actor_rotation(), safe(lambda: a.tags)))
        if isinstance(a, unreal.StaticMeshActor):
            c = a.static_mesh_component
            m = c.get_editor_property('static_mesh')
            log('   mesh=%s' % (m.get_path_name() if m else None))
            log('   enabled=%s profile=%s hidden=%s' % (safe(lambda: c.get_collision_enabled()), safe(lambda: c.get_collision_profile_name()), safe(lambda: a.get_editor_property('hidden'))))
            if m:
                bb = m.get_bounding_box()
                log('   bounds min=(%.0f,%.0f,%.0f) max=(%.0f,%.0f,%.0f)' % (bb.min.x,bb.min.y,bb.min.z,bb.max.x,bb.max.y,bb.max.z))
                bs = safe(lambda: m.get_editor_property('body_setup'), None)
                if bs and bs != 'ERR':
                    log('   trace_flag=%s' % safe(lambda: bs.get_editor_property('collision_trace_flag')))
                    ag = safe(lambda: bs.get_editor_property('agg_geom'), None)
                    if ag:
                        log('   agg_geom: convex=%s' % safe(lambda: len(ag.get_editor_property('convex_elems'))))
        if isinstance(a, unreal.YuejiInteractable):
            log('   cushion mesh=%s' % safe(lambda: a.get_editor_property('mesh').get_editor_property('static_mesh')))
except Exception as e:
    log('inspect error: %s\n%s' % (e, traceback.format_exc()))
with open(LOG, 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
