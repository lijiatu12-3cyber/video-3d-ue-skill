"""导出交换 GLB（含相机/灯光/贴图）。
用法：blender -b <场景.blend> --python export_glb.py [-- <输出.glb>]
不传输出路径时输出到 <场景所在目录>/<场景文件名>.glb（不覆盖源文件）。
"""
import bpy, os, sys, time
t0 = time.time()
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if argv:
    out = os.path.abspath(argv[0])
else:
    src = bpy.data.filepath
    if not src:
        raise SystemExit('没有打开的 .blend：请先传 -- <输出.glb>')
    out = os.path.splitext(src)[0] + '.glb'
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
for o in bpy.data.objects:
    if o.type == 'CAMERA' and not o.name.startswith('Cam_'):
        o.select_set(False)
bpy.ops.export_scene.gltf(
    filepath=out, export_format='GLB', use_selection=False,
    export_apply=True, export_cameras=True, export_lights=True,
    export_yup=True, export_image_format='AUTO', export_materials='EXPORT',
    export_extras=False, export_texcoords=True, export_normals=True,
    export_tangents=False, export_animations=False, export_skins=False,
)
print('GLB', round(os.path.getsize(out)/1048576, 1), 'MB in', round(time.time()-t0,1), 's', out)
