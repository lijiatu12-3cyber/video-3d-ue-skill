"""打包贴图并另存 .blend。
用法：blender -b <输入.blend> --python pack_save.py [-- <输出.blend>]
不传输出路径时另存为 <输入文件名>_packed.blend（不覆盖源文件）。
"""
import bpy, os, sys
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if argv:
    out = os.path.abspath(argv[0])
else:
    src = bpy.data.filepath
    if not src:
        raise SystemExit('没有打开的 .blend：请先传 -- <输出.blend>')
    out = os.path.splitext(src)[0] + '_packed.blend'
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=out)
print('PACKED_SAVED', round(os.path.getsize(out)/1048576, 1), 'MB', out)
