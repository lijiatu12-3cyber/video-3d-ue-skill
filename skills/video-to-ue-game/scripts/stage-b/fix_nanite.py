# -*- coding: utf-8 -*-
import os
import unreal, traceback
out=[]
LOG = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'logs', 'fix_nanite.txt'))
os.makedirs(os.path.dirname(LOG), exist_ok=True)
def P(*a):
    out.append(' '.join(str(x) for x in a)); print(*a)
try:
    EAL=unreal.EditorAssetLibrary
    SMES=unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    sm=EAL.load_asset('/Game/YuejiRoom/SM_YuejiRoom2/StaticMeshes/SM_YuejiRoom2')
    ns=sm.get_editor_property('nanite_settings')
    P('before enabled', ns.get_editor_property('enabled'), 'tris', sm.get_num_triangles(0))
    ns.set_editor_property('enabled', False)
    sm.set_editor_property('nanite_settings', ns)
    try:
        SMES.set_nanite_settings(sm, ns, True)
    except Exception as e:
        P('set_nanite_settings err', str(e)[:120])
    EAL.save_loaded_asset(sm)
    P('after enabled', sm.get_editor_property('nanite_settings').get_editor_property('enabled'), 'tris', sm.get_num_triangles(0), 'verts', sm.get_num_vertices(0))
    P('saved', EAL.save_loaded_asset(sm))
except Exception:
    P('ERR', traceback.format_exc())
with open(LOG, 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('FIX_NANITE_DONE')
