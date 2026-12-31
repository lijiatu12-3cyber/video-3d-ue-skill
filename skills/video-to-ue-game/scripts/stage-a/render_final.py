# -*- coding: utf-8 -*-
"""Final 1920x1080 renders: blender -b yueji_room.blend --python render_final.py -- [cams] [spp] [suffix]"""
import bpy, sys, os, time

argv = sys.argv
args = argv[argv.index('--') + 1:] if '--' in argv else []
ALL = ['Cam_A_Entrance','Cam_B_Slogan','Cam_C_Shelf','Cam_D_Corridor','Cam_E_Corner','Cam_F_Window','Cam_G_Hero','Cam_H_BenchDetail','Cam_I_ShelfDetail']
cams = args[0].split(',') if args else ALL
spp = int(args[1]) if len(args) > 1 else 160
suffix = args[2] if len(args) > 2 else ''
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'renders', 'final')
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.cycles.samples = spp
scene.cycles.use_denoising = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.color_depth = '8'
scene.render.image_settings.compression = 35
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = 'GPU'
except Exception as e:
    print('GPU fail', e)
for name in cams:
    cam = bpy.data.objects.get(name)
    if cam is None:
        print('MISSING', name); continue
    scene.camera = cam
    scene.render.filepath = os.path.join(OUT, f'{name}{suffix}.png')
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f'FINAL {name} in {time.time() - t0:.1f}s', flush=True)
print('ALL_DONE', flush=True)
