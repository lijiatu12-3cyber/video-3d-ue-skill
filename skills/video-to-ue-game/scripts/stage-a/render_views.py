# -*- coding: utf-8 -*-
"""Render cameras from yueji_room.blend.
blender -b yueji_room.blend --python render_views.py -- Cam_A_Entrance,Cam_B_Slogan 960 540 32 [suffix]
"""
import bpy, sys, os, time

argv = sys.argv
args = argv[argv.index('--') + 1:] if '--' in argv else []
cams = args[0].split(',') if args else ['Cam_A_Entrance']
w = int(args[1]) if len(args) > 1 else 1280
h = int(args[2]) if len(args) > 2 else 720
spp = int(args[3]) if len(args) > 3 else 128
suffix = args[4] if len(args) > 4 else ''

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'renders')
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
scene.render.resolution_x = w
scene.render.resolution_y = h
scene.render.resolution_percentage = 100
scene.cycles.samples = spp
scene.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = 'GPU'
except Exception as e:
    print('GPU fail', e)

# view layer: include lights/cameras (they are objects); everything else default
for name in cams:
    cam = bpy.data.objects.get(name)
    if cam is None:
        print('MISSING CAM', name)
        continue
    scene.camera = cam
    scene.render.filepath = os.path.join(OUT, f'{name}{suffix}.png')
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f'RENDERED {name} in {time.time() - t0:.1f}s -> {scene.render.filepath}')
