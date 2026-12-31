# -*- coding: utf-8 -*-
import os
import unreal, traceback
out=[]
LOG = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'logs', 'fix_led2.txt'))
os.makedirs(os.path.dirname(LOG), exist_ok=True)
def P(*a):
    out.append(' '.join(str(x) for x in a)); print(*a)
try:
    EAL=unreal.EditorAssetLibrary; MEL=unreal.MaterialEditingLibrary
    for name, mul in [('M_LEDGlowEm', 85.0), ('M_LEDSoftEm', 42.0)]:
        m=EAL.load_asset('/Game/YuejiRoom/LED/'+name)
        n=MEL.get_material_property_input_node(m, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        c=n.get_editor_property('constant')
        P(name, 'old', c.r, c.g, c.b)
        # keep hue ratios, set absolute values
        base={'M_LEDGlowEm':(0.42,0.78,1.0),'M_LEDSoftEm':(0.66,0.89,1.0)}[name]
        n.set_editor_property('constant', unreal.LinearColor(base[0]*mul, base[1]*mul, base[2]*mul, 1.0))
        MEL.recompile_material(m)
        EAL.save_loaded_asset(m)
        P(name, 'new', base[0]*mul, base[1]*mul, base[2]*mul)
except Exception:
    P('ERR', traceback.format_exc())
with open(LOG, 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('FIX_LED2_DONE')
