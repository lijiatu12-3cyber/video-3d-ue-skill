# -*- coding: utf-8 -*-
import os
import unreal, traceback
out=[]
LOG = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'logs', 'inspect_text3.txt'))
os.makedirs(os.path.dirname(LOG), exist_ok=True)
def P(*a):
    out.append(' '.join(str(x) for x in a)); print(*a)
try:
    EAL = unreal.EditorAssetLibrary
    for name in ['SM_YuejiRoom2','SM_YuejiRoom']:
        sm=EAL.load_asset('/Game/YuejiRoom/%s/StaticMeshes/%s'%(name,name))
        P('===',name, type(sm).__name__ if sm else None)
        if not sm: continue
        try:
            ns=sm.get_editor_property('nanite_settings')
            P('  nanite enabled', ns.get_editor_property('enabled') if ns else None)
        except Exception as e: P('  nanite err', str(e)[:100])
        try: P('  num_lods', sm.get_num_lods())
        except Exception as e: P('  lods err', str(e)[:80])
        try:
            P('  tris LOD0', sm.get_num_triangles(0), 'verts LOD0', sm.get_num_vertices(0))
        except Exception as e: P('  tris err', str(e)[:100])
        try:
            sms=sm.get_editor_property('static_materials')
            P('  static_materials', len(sms))
            for i,m in enumerate(sms):
                if i in (15,16,17):
                    P('   slot',i,'name=',m.get_editor_property('material_slot_name'),'imported=',m.get_editor_property('imported_material_slot_name'),'iface=',m.get_editor_property('material_interface').get_name() if m.get_editor_property('material_interface') else None)
        except Exception as e: P('  sm err', str(e)[:120])
        try:
            nsect=sm.get_num_sections(0); P('  sections LOD0', nsect)
        except Exception as e: P('  sect err', str(e)[:80])
except Exception:
    P('ERR', traceback.format_exc())
with open(LOG, 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('INSPECT_TEXT3_DONE')
