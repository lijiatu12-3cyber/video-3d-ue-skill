# -*- coding: utf-8 -*-
"""Yueji reading room - editable high-detail Blender scene builder.
Run:  blender -b --factory-startup --python build_room.py
Builds a fully procedural, editable room (geometry + PBR textures + lights + cameras),
saves yueji_room.blend in this folder.
"""
import bpy, bmesh, math, random, os, sys
from mathutils import Vector, Euler, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, 'tex')
BLEND = os.path.join(HERE, 'yueji_room.blend')

# ---------------------------------------------------------------- room dims
W = 3.6            # X: -1.8 (slogan wall) .. +1.8 (bookshelf wall)
L = 6.4            # Y: 0 (entrance) .. 6.4 (window wall)
H = 2.72           # ceiling height
CY0, CY1 = -2.8, 0.0   # corridor extent (Y)
X0, X1 = -W / 2, W / 2
WALL_T = 0.10

random.seed(4217)

# ---------------------------------------------------------------- clean scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.0
scene.render.engine = 'CYCLES'
scene.cycles.device = 'GPU'
scene.cycles.samples = 256
scene.cycles.use_denoising = True
scene.cycles.denoiser = 'OPENIMAGEDENOISE'
scene.cycles.max_bounces = 8
scene.cycles.diffuse_bounces = 4
scene.cycles.glossy_bounces = 4
scene.cycles.transmission_bounces = 6
scene.cycles.transparent_max_bounces = 12
scene.cycles.caustics_reflective = False
scene.cycles.caustics_refractive = False
scene.cycles.sample_clamp_indirect = 8.0
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = -1.92

# GPU
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    print('CYCLES DEVICES:', [(d.name, d.use) for d in prefs.devices])
except Exception as e:
    print('GPU setup fail', e)


# ---------------------------------------------------------------- collections
def new_coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c

C_ARCH = new_coll('Architecture')
C_WIN = new_coll('Window_Curtains')
C_FURN = new_coll('Furniture')
C_BENCH = new_coll('Bench_SloganWall')
C_SHELF = new_coll('Bookshelf')
C_DECOR = new_coll('Decor_Props')
C_BOOKS = new_coll('Books')
C_PLANT = new_coll('Plants')
C_LIGHT = new_coll('Lights')
C_CAM = new_coll('Cameras')
C_CORR = new_coll('Corridor')


# ---------------------------------------------------------------- materials
def hexc(h, a=1.0):
    h = h.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    # sRGB -> linear
    def s2l(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (s2l(r), s2l(g), s2l(b), a)


def load_img(name, colorspace='sRGB'):
    img = bpy.data.images.load(os.path.join(TEX, name), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def pbr(name, color, rough=0.55, metal=0.0, coat=0.0, emit=None, emit_s=0.0,
        alpha=1.0, transmission=0.0, ior=1.45, sheen=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['IOR'].default_value = ior
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = coat
        bsdf.inputs['Coat Roughness'].default_value = 0.05
    if 'Transmission Weight' in bsdf.inputs:
        bsdf.inputs['Transmission Weight'].default_value = transmission
    if 'Sheen Weight' in bsdf.inputs:
        bsdf.inputs['Sheen Weight'].default_value = sheen
    if emit is not None:
        bsdf.inputs['Emission Color'].default_value = emit
        bsdf.inputs['Emission Strength'].default_value = emit_s
    bsdf.inputs['Alpha'].default_value = alpha
    if alpha < 1.0:
        m.blend_method = 'BLEND'
    return m


def tex_pbr(name, img, rough=0.55, bump=None, bump_s=0.35, bump_dist=0.01,
            tint=(1, 1, 1, 1), rough_from=None, emit=None, emit_s=0.0, uv_scale=None,
            metal=0.0, coat=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    if uv_scale:
        mp.inputs['Scale'].default_value = (uv_scale, uv_scale, 1)
    ti = nt.nodes.new('ShaderNodeTexImage')
    ti.image = load_img(img)
    ti.interpolation = 'Cubic'
    nt.links.new(mp.outputs['Vector'], ti.inputs['Vector'])
    if tuple(tint[:3]) != (1, 1, 1):
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 1.0
        nt.links.new(ti.outputs['Color'], mix.inputs[6])
        mix.inputs[7].default_value = tint
        nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    else:
        nt.links.new(ti.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = coat
    if bump:
        tb = nt.nodes.new('ShaderNodeTexImage')
        bimg = bpy.data.images.load(os.path.join(TEX, bump), check_existing=False)
        bimg.colorspace_settings.name = 'Non-Color'
        bimg.name = 'bump_' + bump
        tb.image = bimg
        tb.interpolation = 'Cubic'
        nt.links.new(mp.outputs['Vector'], tb.inputs['Vector'])
        bn = nt.nodes.new('ShaderNodeBump')
        bn.inputs['Strength'].default_value = bump_s
        bn.inputs['Distance'].default_value = bump_dist
        nt.links.new(tb.outputs['Color'], bn.inputs['Height'])
        nt.links.new(bn.outputs['Normal'], bsdf.inputs['Normal'])
    if emit is not None:
        bsdf.inputs['Emission Color'].default_value = emit
        bsdf.inputs['Emission Strength'].default_value = emit_s
        if emit_s > 0:
            nt.links.new(ti.outputs['Color'], bsdf.inputs['Emission Color'])
    return m


def emit_mat(name, color, strength=5.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (0.02, 0.02, 0.02, 1)
    bsdf.inputs['Emission Color'].default_value = color
    bsdf.inputs['Emission Strength'].default_value = strength
    bsdf.inputs['Roughness'].default_value = 0.6
    return m


def alpha_mat(name, img, rough=0.6, color=None, scale=1.0, emit_s=0.0, sheen=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    mp.inputs['Scale'].default_value = (scale, scale, 1)
    ti = nt.nodes.new('ShaderNodeTexImage')
    ti.image = load_img(img)
    ti.extension = 'CLIP'
    nt.links.new(mp.outputs['Vector'], ti.inputs['Vector'])
    if color is not None:
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 1.0
        nt.links.new(ti.outputs['Color'], mix.inputs[6])
        mix.inputs[7].default_value = color
        nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    else:
        nt.links.new(ti.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(ti.outputs['Alpha'], bsdf.inputs['Alpha'])
    bsdf.inputs['Roughness'].default_value = rough
    m.blend_method = 'CLIP'
    if emit_s > 0:
        bsdf.inputs['Emission Strength'].default_value = emit_s
    return m


def translucent_mat(name, color, alpha=0.55):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix = nt.nodes.new('ShaderNodeMixShader')
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent')
    df = nt.nodes.new('ShaderNodeBsdfDiffuse')
    tr.inputs['Color'].default_value = color
    df.inputs['Color'].default_value = color
    tr.inputs['Color'].default_value = color
    mix.inputs[0].default_value = 0.55
    nt.links.new(df.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return m


# base materials
M_WALL = tex_pbr('M_WallPaint', 'wall.png', rough=0.78, uv_scale=1.0)
M_CEIL = pbr('M_Ceiling', hexc('#f5f3ee'), rough=0.85)
M_FLOOR = tex_pbr('M_FloorOak', 'floor_wood.png', rough=0.42, bump='floor_wood.png',
                  bump_s=0.25, bump_dist=0.004, coat=0.25, tint=(0.94, 0.86, 0.76, 1))
M_OAK = tex_pbr('M_Oak', 'oak.png', rough=0.46, bump='oak.png', bump_s=0.28, bump_dist=0.003, tint=(0.92, 0.83, 0.68, 1), coat=0.15)
M_OAK_DARK = tex_pbr('M_OakDark', 'oak.png', rough=0.5, bump='oak.png', bump_s=0.28, bump_dist=0.003,
                     tint=(0.62, 0.50, 0.38, 1))
M_BACK = pbr('M_ShelfBack', hexc('#e9dfcd'), rough=0.82)
M_WHITE = pbr('M_WhiteLacquer', hexc('#f7f6f3'), rough=0.28, coat=0.35)
M_WHITE_MATTE = pbr('M_WhiteMatte', hexc('#f2f1ee'), rough=0.6)
M_BASE = pbr('M_Baseboard', hexc('#f4f3f0'), rough=0.5)
M_CERAMIC = pbr('M_CeramicWhite', hexc('#f3f1ec'), rough=0.16, coat=0.5)
M_CERAMIC2 = pbr('M_CeramicCream', hexc('#e9e0cf'), rough=0.2, coat=0.45)
M_CELADON = pbr('M_Celadon', hexc('#a8bfa8'), rough=0.22, coat=0.5)
M_GOLD = pbr('M_Gold', hexc('#c9a44e'), rough=0.28, metal=1.0)
M_BLACK = pbr('M_Black', hexc('#17171a'), rough=0.42)
M_METAL = pbr('M_BrushedSteel', hexc('#b9bcc0'), rough=0.28, metal=1.0)
M_PURPLE = pbr('M_PurpleText', hexc('#5b2a78'), rough=0.26, coat=0.5)
M_PURPLE2 = pbr('M_PurpleSmall', hexc('#4a2464'), rough=0.32, coat=0.3)
M_CUSH_YEL = pbr('M_CushionYellow', hexc('#e3b33c'), rough=0.85, sheen=0.4)
M_CUSH_BRN = pbr('M_CushionBrown', hexc('#8f5b31'), rough=0.85, sheen=0.4)
M_CUSH_BGE = pbr('M_CushionBeige', hexc('#dcc9a8'), rough=0.85, sheen=0.4)
M_CUSH_WHT = pbr('M_CushionCream', hexc('#eee7da'), rough=0.85, sheen=0.4)
M_QUILT = pbr('M_QuiltPattern', hexc('#e0b23c'), rough=0.85, sheen=0.4)
M_SOIL = pbr('M_Soil', hexc('#3a2c20'), rough=0.95)
M_GREENPOT = pbr('M_GreenPot', hexc('#7fa15b'), rough=0.35, coat=0.3)
M_SOFTWHITE = pbr('M_SoftWhite', hexc('#efeee9'), rough=0.5)
M_SKIRT = pbr('M_Skirting', hexc('#ecebe7'), rough=0.45)

# book materials
BOOK_MATS = [tex_pbr(f'M_Book_{i:02d}', f'book_{i:02d}.png', rough=0.55) for i in range(20)]

# leaf materials
M_LEAF = alpha_mat('M_LeafCluster', 'leaf_cluster.png', rough=0.55)
M_LEAF_S = alpha_mat('M_LeafSingle', 'leaf_single.png', rough=0.55)
M_LEAF_F = alpha_mat('M_LeafFern', 'leaf_fern.png', rough=0.55)
M_GRASS = pbr('M_GrassBlades', hexc('#6f9a48'), rough=0.7)
M_BARK = pbr('M_Bark', hexc('#6b5a44'), rough=0.85)
M_CURTAIN = translucent_mat('M_SheerCurtain', hexc('#f1ede4'), alpha=0.74)
M_GLASS = pbr('M_WindowGlass', hexc('#ffffff'), rough=0.02, transmission=1.0, ior=1.45)
M_GLASS.blend_method = 'BLEND'
M_LOGO = alpha_mat('M_Logo', 'logo.png', rough=0.25)
M_SIGN = tex_pbr('M_SignReading', 'sign_reading.png', rough=0.6)
M_OUTSIDE = emit_mat('M_Outside', (1, 1, 1, 1), 3.1)
# override outside with image emission
{
    'm': M_OUTSIDE
}
nt = M_OUTSIDE.node_tree
bsdf = nt.nodes.get('Principled BSDF')
ti = nt.nodes.new('ShaderNodeTexImage')
ti.image = load_img('outside.png')
ti.interpolation = 'Cubic'
nt.links.new(ti.outputs['Color'], bsdf.inputs['Emission Color'])
bsdf.inputs['Base Color'].default_value = (0, 0, 0, 1)
bsdf.inputs['Emission Strength'].default_value = 2.0
M_CORR_OUT = emit_mat('M_OutsideCorridor', (1, 1, 1, 1), 3.4)
nt2 = M_CORR_OUT.node_tree
b2 = nt2.nodes.get('Principled BSDF')
ti2 = nt2.nodes.new('ShaderNodeTexImage')
ti2.image = load_img('outside.png')
ti2.interpolation = 'Cubic'
nt2.links.new(ti2.outputs['Color'], b2.inputs['Emission Color'])
b2.inputs['Base Color'].default_value = (0, 0, 0, 1)
b2.inputs['Emission Strength'].default_value = 3.0
M_GLOW = emit_mat('M_LEDGlow', hexc('#7fd4ff'), 5.5)
M_GLOW_SOFT = emit_mat('M_LEDSoft', hexc('#b6e8ff'), 3.5)
M_DOWNLIGHT = emit_mat('M_DownlightDisc', hexc('#fff1d8'), 26.0)
M_RING = pbr('M_DownlightRing', hexc('#b9b4aa'), rough=0.45)
M_TRACK = pbr('M_TrackBlack', hexc('#141414'), rough=0.35, metal=0.4)


# ---------------------------------------------------------------- mesh helpers
def finish_mesh(bm, name, mat, coll, smooth=False, auto_smooth=None, parent=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if parent is not None:
        ob.parent = parent
    return ob


def uv_planar(bm, scale=0.5, offset=(0, 0, 0)):
    """Smart box-projection UVs in object-local space."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        for l in f.loops:
            co = l.vert.co
            if abs(n.z) >= 0.5:
                u, v = co.x, co.y
            elif abs(n.x) >= abs(n.y):
                u, v = co.y, co.z
            else:
                u, v = co.x, co.z
            l[uv].uv = ((u + offset[0]) * scale, (v + offset[1]) * scale)


def box(name, center, size, mat, coll, uv_scale=1.0 / 0.7, bevel=0.0, segs=2, smooth=False,
        rot=None, parent=None, uv_offset=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    bm.normal_update()
    uv_planar(bm, uv_scale, uv_offset)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs,
                        affect='EDGES', profile=0.5, clamp_overlap=True)
    ob = finish_mesh(bm, name, mat, coll, smooth=smooth, parent=parent)
    ob.location = center
    if rot:
        ob.rotation_euler = rot
    return ob


def plane(name, center, sx, sy, mat, coll, rot=(0, 0, 0), parent=None, uv_rect=(0, 0, 1, 1),
          subdiv=0):
    bm = bmesh.new()
    u0, v0, u1, v1 = uv_rect
    if subdiv:
        # grid in XY
        vs = []
        for j in range(subdiv + 1):
            row = []
            for i in range(subdiv + 1):
                x = (i / subdiv - 0.5) * sx
                y = (j / subdiv - 0.5) * sy
                row.append(bm.verts.new((x, y, 0)))
            vs.append(row)
        for j in range(subdiv):
            for i in range(subdiv):
                bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
        uv = bm.loops.layers.uv.verify()
        for f in bm.faces:
            for l in f.loops:
                u = (l.vert.co.x / sx + 0.5)
                v = (l.vert.co.y / sy + 0.5)
                l[uv].uv = (u0 + u * (u1 - u0), v0 + v * (v1 - v0))
    else:
        v = [bm.verts.new((-sx / 2, -sy / 2, 0)), bm.verts.new((sx / 2, -sy / 2, 0)),
             bm.verts.new((sx / 2, sy / 2, 0)), bm.verts.new((-sx / 2, sy / 2, 0))]
        f = bm.faces.new(v)
        uv = bm.loops.layers.uv.verify()
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for l, uvc in zip(f.loops, uvs):
            l[uv].uv = uvc
    bm.normal_update()
    ob = finish_mesh(bm, name, mat, coll)
    ob.location = center
    ob.rotation_euler = rot
    if parent:
        ob.parent = parent
    return ob


def rounded_rect_pts(y0, y1, z0, z1, r, seg=8):
    """Rounded rectangle outline in (y,z), CCW seen from +X."""
    pts = []
    cs = [(y0 + r, z0 + r, math.pi, 1.5 * math.pi), (y1 - r, z0 + r, 1.5 * math.pi, 2 * math.pi),
          (y1 - r, z1 - r, 0, 0.5 * math.pi), (y0 + r, z1 - r, 0.5 * math.pi, math.pi)]
    for cy, cz, a0, a1 in cs:
        for k in range(seg + 1):
            a = a0 + (a1 - a0) * k / seg
            pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def prism_yz(name, pts, x0, x1, mat, coll, bevel=0.0, segs=2, smooth=False, parent=None):
    """Extrude a (y,z) polygon along X from x0 to x1."""
    bm = bmesh.new()
    n = len(pts)
    v0 = [bm.verts.new((x0, y, z)) for (y, z) in pts]
    v1 = [bm.verts.new((x1, y, z)) for (y, z) in pts]
    bm.faces.new(v0[::-1])
    bm.faces.new(v1)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs,
                        affect='EDGES', profile=0.55, clamp_overlap=True)
    return finish_mesh(bm, name, mat, coll, smooth=smooth, parent=parent)


def ring_yz(name, outer, inner, x, mat, coll):
    """Flat ring between two (y,z) outlines at plane X=x, facing +X."""
    bm = bmesh.new()
    n = len(outer)
    a = [bm.verts.new((x, y, z)) for (y, z) in outer]
    b = [bm.verts.new((x, y, z)) for (y, z) in inner]
    # ensure ccw (normal +X)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], b[i], b[j], a[j]))
    bm.normal_update()
    return finish_mesh(bm, name, mat, coll)


def tube(name, points, radius, mat, coll, res=8, parent=None, radii=None):
    """Curve tube from list of (x,y,z) points."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.resolution_u = 2
    cu.bevel_depth = radius
    cu.bevel_resolution = 2
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY')
    sp.points.add(len(points) - 1)
    for i, p in enumerate(points):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
        if radii:
            sp.points[i].radius = radii[i]
    ob = bpy.data.objects.new(name, cu)
    coll.objects.link(ob)
    cu.materials.append(mat)
    if parent:
        ob.parent = parent
    return ob


def lathe(name, profile, mat, coll, segs=40, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0,
          smooth=True, parent=None):
    """Surface of revolution around local Z. profile = [(r,z),...] bottom→top."""
    bm = bmesh.new()
    rings = []
    for (r, z) in profile:
        if r <= 1e-6:
            rings.append([bm.verts.new((0, 0, z * scale))])
        else:
            ring = []
            for k in range(segs):
                a = 2 * math.pi * k / segs
                ring.append(bm.verts.new((math.cos(a) * r * scale, math.sin(a) * r * scale, z * scale)))
            rings.append(ring)
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        if len(A) == 1 and len(B) == 1:
            continue
        if len(A) == 1:
            for k in range(segs):
                bm.faces.new((A[0], B[(k + 1) % segs], B[k]))
        elif len(B) == 1:
            for k in range(segs):
                bm.faces.new((A[k], A[(k + 1) % segs], B[0]))
        else:
            for k in range(segs):
                k2 = (k + 1) % segs
                bm.faces.new((A[k], A[k2], B[k2], B[k]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = finish_mesh(bm, name, mat, coll, smooth=smooth, parent=parent)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def cyl(name, center, r, h, mat, coll, segs=24, rot=(0, 0, 0), parent=None, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h)
    bm.normal_update()
    ob = finish_mesh(bm, name, mat, coll, smooth=smooth, parent=parent)
    ob.location = center
    ob.rotation_euler = rot
    return ob


def leaf_card(name, center, size, tex_mat, coll, rot=(0, 0, 0), parent=None, aspect=1.0):
    """Vertical-ish card anchored at its bottom, facing random."""
    bm = bmesh.new()
    w = size * aspect
    v = [bm.verts.new((-w / 2, 0, 0)), bm.verts.new((w / 2, 0, 0)),
         bm.verts.new((w / 2, 0, size)), bm.verts.new((-w / 2, 0, size))]
    f = bm.faces.new(v)
    uv = bm.loops.layers.uv.verify()
    for l, (u, vv) in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        l[uv].uv = (u, vv)
    ob = finish_mesh(bm, name, tex_mat, coll)
    ob.location = center
    ob.rotation_euler = rot
    if parent:
        ob.parent = parent
    return ob


# ================================================================ ARCHITECTURE
def build_shell():
    # floor (main + corridor), tiled texture 2.4m per repeat
    fy0, fy1 = CY0 - 0.1, L + 0.05
    bm = bmesh.new()
    vs = [bm.verts.new((X0 - 0.06, fy0, 0)), bm.verts.new((X1 + 0.06, fy0, 0)),
          bm.verts.new((X1 + 0.06, fy1, 0)), bm.verts.new((X0 - 0.06, fy1, 0))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.verify()
    for l in f.loops:
        l[uv].uv = (l.vert.co.x / 2.4, l.vert.co.y / 2.4)
    finish_mesh(bm, 'Floor', M_FLOOR, C_ARCH)

    # ceiling
    bm = bmesh.new()
    vs = [bm.verts.new((X0 - 0.06, fy0, H)), bm.verts.new((X1 + 0.06, fy0, H)),
          bm.verts.new((X1 + 0.06, fy1, H)), bm.verts.new((X0 - 0.06, fy1, H))]
    f = bm.faces.new(vs[::-1])
    finish_mesh(bm, 'Ceiling', M_CEIL, C_ARCH)

    # ---- left wall (X=-1.8, from -1.8-WALL_T to -1.8)
    def wall_x(name, y0, y1, z0, z1, x= X0):
        box(name, (x - WALL_T / 2, (y0 + y1) / 2, (z0 + z1) / 2), (WALL_T, y1 - y0, z1 - z0),
            M_WALL, C_ARCH, uv_scale=0.45)
    # left wall with door opening (y 0.28..1.16, z 0..2.08)
    wall_x('WL_corr', CY0 - 0.12, 0.28, 0, H)
    wall_x('WL_afterdoor', 1.16, L + 0.05, 0, H)
    wall_x('WL_above_door', 0.28, 1.16, 2.08, H)
    # right wall full
    wall_x('WR_corr', CY0 - 0.12, 0.0, 0, H, x=X1 + WALL_T)
    wall_x('WR', 0.0, L + 0.05, 0, H, x=X1 + WALL_T)
    # window wall Y=L with opening x -0.9..0.85, z 0.95..2.55
    def wall_y(name, x0, x1, z0, z1, y=L):
        box(name, ((x0 + x1) / 2, y + WALL_T / 2, (z0 + z1) / 2), (x1 - x0, WALL_T, z1 - z0),
            M_WALL, C_ARCH, uv_scale=0.45)
    wall_y('WY_left', X0 - WALL_T, -0.9, 0, H)
    wall_y('WY_right', 0.85, X1 + 2 * WALL_T, 0, H)
    wall_y('WY_below', -0.9, 0.85, 0, 0.95)
    wall_y('WY_above', -0.9, 0.85, 2.55, H)
    # corridor far wall Y=CY0 with window x -0.3..0.9, z 0.95..2.15
    def wall_y0(name, x0, x1, z0, z1):
        box(name, ((x0 + x1) / 2, CY0 - WALL_T / 2, (z0 + z1) / 2), (x1 - x0, WALL_T, z1 - z0),
            M_WALL, C_ARCH, uv_scale=0.45)
    wall_y0('WY0_left', X0 - 0.06, -0.3, 0, H)
    wall_y0('WY0_right', 0.9, X1 + 0.06, 0, H)
    wall_y0('WY0_below', -0.3, 0.9, 0, 0.95)
    wall_y0('WY0_above', -0.3, 0.9, 2.15, H)

    # skirting boards (visible stretches)
    SK = 0.085
    box('Skirt_R_1', (X1 - 0.008, 0.0 + 3.2, SK / 2), (0.016, 6.36, SK), M_SKIRT, C_ARCH, uv_scale=1.0, bevel=0.003)
    box('Skirt_R_corr', (X1 - 0.008, -1.4, SK / 2), (0.016, 2.8, SK), M_SKIRT, C_ARCH, uv_scale=1.0, bevel=0.003)
    box('Skirt_L_corr', (X0 + 0.008, -1.4, SK / 2), (0.016, 2.8, SK), M_SKIRT, C_ARCH, uv_scale=1.0, bevel=0.003)
    box('Skirt_L_door', (X0 + 0.008, 0.14, SK / 2), (0.016, 0.28, SK), M_SKIRT, C_ARCH, uv_scale=1.0, bevel=0.003)
    box('Skirt_L_win', (X0 + 0.008, 5.92, SK / 2), (0.016, 0.96, SK), M_SKIRT, C_ARCH, uv_scale=1.0, bevel=0.003)
    box('Skirt_Y_co', (X0 + 0.9, CY0 + 0.008, SK / 2), (1.8, 0.016, SK), M_SKIRT, C_ARCH, uv_scale=1.0, bevel=0.003)
    box('Skirt_Y_co2', (X1 - 0.7, CY0 + 0.008, SK / 2), (0.6, 0.016, SK), M_SKIRT, C_ARCH, uv_scale=1.0, bevel=0.003)
    # ceiling cove / shadow gap strip along walls (thin dark line)
    for (n, c, s) in [('Cove_L', ((X0 + 0.012), 3.2, H - 0.012), (0.012, 6.4, 0.02)),
                      ('Cove_R', ((X1 - 0.012), 3.2, H - 0.012), (0.012, 6.4, 0.02)),
                      ('Cove_Y', (0.0, L - 0.012, H - 0.012), (3.6, 0.012, 0.02))]:
        box(n, c, s, pbr('M_Cove', hexc('#e2dfd8'), 0.8), C_ARCH, uv_scale=1.0)

    # outside planes behind windows
    plane('Outside_Main', (0.0, L + 0.55, 1.9), 7.5, 4.6, M_OUTSIDE, C_WIN, rot=(math.radians(90), 0, math.radians(180)), subdiv=0)
    plane('Outside_Corr', (0.3, CY0 - 0.5, 1.65), 6.0, 3.8, M_CORR_OUT, C_CORR, rot=(math.radians(90), 0, 0), subdiv=0)


def build_window():
    # frame: outer border + mullions. Opening x -0.9..0.85, z 0.95..2.55, at Y=L
    fy = L - 0.02
    FW = 0.055
    def fbox(n, x, z, sx, sz, d=0.07, y=fy):
        box(n, (x, y, z), (sx, d, sz), M_WHITE, C_WIN, uv_scale=1.6, bevel=0.004)
    # outer frame
    fbox('Win_Frame_T', -0.025, 2.55 - FW / 2, 1.75, FW)
    fbox('Win_Frame_B', -0.025, 0.95 + FW / 2, 1.75, FW + 0.02)
    fbox('Win_Frame_L', -0.9 + FW / 2, 1.75, FW, 1.6 - 2 * FW)
    fbox('Win_Frame_R', 0.85 - FW / 2, 1.75, FW, 1.6 - 2 * FW)
    # vertical mullion split at x = 0.12
    fbox('Win_Mull_V', 0.12, 1.75, 0.05, 1.6 - 2 * FW)
    # horizontal transom across right pane at z=2.02
    fbox('Win_Mull_H', 0.47, 2.02, 0.64, 0.042)
    # glass panes
    plane('Win_Glass_L', (-0.31, fy - 0.005, 1.75), 0.92, 1.52, M_GLASS, C_WIN, rot=(math.radians(90), 0, 0))
    plane('Win_Glass_R', (0.47, fy - 0.005, 1.75), 0.64, 1.52, M_GLASS, C_WIN, rot=(math.radians(90), 0, 0))
    # window sill (inside)
    box('Win_Sill', (-0.025, L - 0.10, 0.935), (1.86, 0.22, 0.035), M_WHITE, C_WIN, uv_scale=1.6, bevel=0.006)

    # ceiling pelmet above the window / curtains
    box('Curtain_Pelmet', (0.0, L - 0.11, 2.63), (2.72, 0.24, 0.18), M_WHITE, C_ARCH, uv_scale=1.2, bevel=0.008)
    # curtains: two sheer panels (left wider, right narrow), wavy ribbons
    def curtain(name, xa, xb, y, z0=0.03, z1=2.63, folds=0.035, seed=1):
        bm = bmesh.new()
        rs = random.Random(seed)
        nx = 120
        zs = [z0 + (z1 - z0) * k / 10 for k in range(11)]
        grid = []
        for kz, z in enumerate(zs):
            row = []
            for i in range(nx + 1):
                t = i / nx
                x = xa + (xb - xa) * t
                wav = math.sin(t * math.pi * 2 * 7.5 + 0.5) * 0.5 + 0.5
                wav2 = math.sin(t * math.pi * 2 * 15 + 1.7) * 0.5 + 0.5
                dy = (wav * 0.7 + wav2 * 0.3) * folds
                # subtle bottom flare
                fl = 0.015 * (1 - z / 2.65)
                row.append(bm.verts.new((x, y + dy + fl, z)))
            grid.append(row)
        for kz in range(len(zs) - 1):
            for i in range(nx):
                bm.faces.new((grid[kz][i], grid[kz][i + 1], grid[kz + 1][i + 1], grid[kz + 1][i]))
        uv = bm.loops.layers.uv.verify()
        for f in bm.faces:
            for l in f.loops:
                l[uv].uv = (l.vert.co.x * 0.9, l.vert.co.z * 0.9)
        ob = finish_mesh(bm, name, M_CURTAIN, C_WIN, smooth=True)
        return ob
    curtain('Curtain_L', -1.80, -0.62, L - 0.14, folds=0.040, seed=3)
    curtain('Curtain_R', 0.86, 1.80, L - 0.14, folds=0.035, seed=5)
    # curtain rod
    cyl('Curtain_Rod', (0.0, L - 0.13, 2.655), 0.012, 3.55, M_WHITE_MATTE, C_WIN, segs=16, rot=(0, math.radians(90), 0))
    # roller-blind cassette above left pane
    box('Blind_Cassette', (-0.35, L - 0.12, 2.585), (1.0, 0.05, 0.06), M_WHITE, C_WIN, uv_scale=1.6, bevel=0.008)

    # radiator under window
    rx0, rx1 = -0.72, 0.62
    rz0, rz1 = 0.27, 0.84
    ry = L - 0.07
    n_fin = 14
    for i in range(n_fin):
        x = rx0 + (i + 0.5) * (rx1 - rx0) / n_fin
        box(f'Radiator_Fin_{i}', (x, ry, (rz0 + rz1) / 2), (0.052, 0.075, rz1 - rz0), M_WHITE_MATTE, C_WIN, uv_scale=1.6, bevel=0.016, segs=2)
    box('Radiator_TopPipe', ((rx0 + rx1) / 2, ry, rz1 + 0.035), (rx1 - rx0 + 0.04, 0.03, 0.03), M_WHITE_MATTE, C_WIN, uv_scale=1.6, bevel=0.012)
    box('Radiator_BotPipe', ((rx0 + rx1) / 2, ry, rz0 - 0.02), (rx1 - rx0 + 0.04, 0.03, 0.03), M_WHITE_MATTE, C_WIN, uv_scale=1.6, bevel=0.012)
    box('Radiator_Valve', (rx1 + 0.03, ry, rz0 + 0.08), (0.05, 0.05, 0.12), M_WHITE_MATTE, C_WIN, uv_scale=1.6, bevel=0.008)

    # planter boxes (white) + soil
    box('Planter_L', (-1.36, L - 0.28, 0.43), (0.86, 0.52, 0.86), M_WHITE, C_WIN, uv_scale=0.9, bevel=0.012)
    box('Planter_L_Soil', (-1.36, L - 0.28, 0.855), (0.80, 0.46, 0.02), M_SOIL, C_WIN, uv_scale=1.0)
    box('Planter_R', (1.30, L - 0.25, 0.40), (0.98, 0.46, 0.80), M_WHITE, C_WIN, uv_scale=0.9, bevel=0.012)
    box('Planter_R_Soil', (1.30, L - 0.25, 0.795), (0.92, 0.40, 0.02), M_SOIL, C_WIN, uv_scale=1.0)
    # small planter at window center-left in front (the low white box at the left planter's right)
    box('Planter_C', (0.14, L - 0.21, 0.44), (0.52, 0.36, 0.88), M_WHITE, C_WIN, uv_scale=0.9, bevel=0.01)
    box('Planter_C_Soil', (0.14, L - 0.21, 0.875), (0.46, 0.30, 0.02), M_SOIL, C_WIN, uv_scale=1.0)


# ================================================================ PLANTS
def build_plant_tree(base, height=1.95, n_leaf=280, seed=11):
    """Tall indoor tree (pachira-like) with several stems + compound leaf cards."""
    rs = random.Random(seed)
    bx, by, bz = base
    stems = []
    for s in range(4):
        ang = rs.uniform(0, 2 * math.pi)
        lean = rs.uniform(0.10, 0.32)
        hh = height * rs.uniform(0.72, 1.0)
        pts = []
        for k in range(7):
            t = k / 6
            x = bx + math.cos(ang) * lean * (t ** 1.4) * hh * 0.55
            y = by + math.sin(ang) * lean * (t ** 1.4) * hh * 0.55
            z = bz + t * hh
            pts.append((x, y, z))
        tube(f'Tree_Stem_{s}', pts, 0.014, M_BARK, C_PLANT, res=5,
             radii=[1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4])
        stems.append(pts)
    # branches + leaves
    for s, pts in enumerate(stems):
        for b in range(5):
            i0 = rs.randint(2, 5)
            p0 = Vector(pts[i0])
            ang = rs.uniform(0, 2 * math.pi)
            ln = rs.uniform(0.28, 0.55)
            p1 = p0 + Vector((math.cos(ang) * ln, math.sin(ang) * ln, rs.uniform(0.18, 0.42)))
            p2 = p1 + Vector((math.cos(ang + 0.4) * ln * 0.5, math.sin(ang + 0.4) * ln * 0.5, rs.uniform(0.05, 0.22)))
            tube(f'Tree_Branch_{s}_{b}', [tuple(p0), tuple(p1), tuple(p2)], 0.006, M_BARK, C_PLANT, res=4,
                 radii=[1.0, 0.8, 0.5])
            for k in range(3):
                q = p0.lerp(p2, 0.35 + 0.3 * k) if k else p2
                leaf_card(f'Tree_Leaf_{s}_{b}_{k}', (q.x, q.y, q.z), rs.uniform(0.18, 0.27), M_LEAF, C_PLANT,
                          rot=(rs.uniform(-0.9, 0.9), rs.uniform(-0.6, 0.6), rs.uniform(0, 6.28)), aspect=1.0)
    # extra canopy cards near the top
    for k in range(n_leaf):
        st = rs.choice(stems)
        t = rs.uniform(0.55, 1.0)
        idx = min(len(st) - 1, int(t * (len(st) - 1)))
        p = Vector(st[idx])
        r = rs.uniform(0.05, 0.42)
        a = rs.uniform(0, 2 * math.pi)
        pos = (p.x + math.cos(a) * r, p.y + math.sin(a) * r, p.z + rs.uniform(-0.25, 0.3))
        leaf_card(f'Tree_LeafX_{k}', pos, rs.uniform(0.17, 0.26), M_LEAF, C_PLANT,
                  rot=(rs.uniform(-1.1, 1.1), rs.uniform(-0.8, 0.8), rs.uniform(0, 6.28)))


def build_grass_tuft(base, n=34, height=0.34, spread=0.16, mat=None, seed=1, size=0.22):
    rs = random.Random(seed)
    bx, by, bz = base
    for k in range(n):
        x = bx + rs.uniform(-spread, spread)
        y = by + rs.uniform(-spread, spread) * 0.7
        leaf_card(f'Grass_{seed}_{k}', (x, y, bz), height * rs.uniform(0.6, 1.1), mat or M_LEAF_S, C_PLANT,
                  rot=(rs.uniform(-0.35, 0.35), rs.uniform(-0.45, 0.45), rs.uniform(0, 6.28)), aspect=0.42)


def build_fern(base, n=9, size=0.55, seed=2, mat=None):
    rs = random.Random(seed)
    bx, by, bz = base
    for k in range(n):
        a = k / n * 2 * math.pi + rs.uniform(-0.2, 0.2)
        tilt = rs.uniform(0.55, 0.95)
        leaf_card(f'Fern_{seed}_{k}', (bx + math.cos(a) * 0.05, by + math.sin(a) * 0.05, bz), size * rs.uniform(0.75, 1.15),
                  mat or M_LEAF_F, C_PLANT,
                  rot=(-tilt * math.cos(a + math.pi / 2) * 0.0 + rs.uniform(-0.2, 0.2), rs.uniform(0.45, 0.95), a + math.pi / 2),
                  aspect=0.6)


def build_planter_plants():
    # tall tree in left planter
    build_plant_tree((-1.34, L - 0.30, 0.86), height=1.92, n_leaf=200, seed=21)
    build_grass_tuft((-1.62, L - 0.20, 0.86), n=30, height=0.38, spread=0.11, seed=31)
    build_grass_tuft((-1.06, L - 0.20, 0.86), n=24, height=0.30, spread=0.09, seed=32)
    build_fern((-1.55, L - 0.36, 0.86), n=7, size=0.42, seed=33)
    # center low planter: ferns / grassy plants
    build_fern((0.04, L - 0.22, 0.88), n=9, size=0.44, seed=41)
    build_fern((0.26, L - 0.22, 0.88), n=8, size=0.38, seed=42)
    build_grass_tuft((0.14, L - 0.20, 0.88), n=22, height=0.30, spread=0.10, seed=43)
    # right planter: mixed greenery
    for i, (fx, fy, sz, sd) in enumerate([(1.02, L - 0.24, 0.42, 51), (1.26, L - 0.30, 0.50, 52), (1.50, L - 0.22, 0.44, 53), (1.68, L - 0.32, 0.36, 54)]):
        build_fern((fx, fy, 0.80), n=8, size=sz, seed=sd)
    build_grass_tuft((1.38, L - 0.22, 0.80), n=26, height=0.34, spread=0.12, seed=55)
    # small plant in a pot on the window sill left
    build_potted_small((-0.72, L - 0.16, 0.95), pot_h=0.12, n=10, seed=61)


def build_potted_small(base, pot_h=0.12, n=10, seed=1, pot_mat=None, size=0.24, pot_r=0.055, mature=0.25):
    rs = random.Random(seed)
    bx, by, bz = base
    prof = [(0, 0), (pot_r * 0.8, 0), (pot_r * 0.92, 0.01), (pot_r, pot_h * 0.75), (pot_r * 1.02, pot_h), (pot_r * 0.9, pot_h), (0, pot_h * 0.96)]
    lathe(f'Pot_{seed}', prof, pot_mat or M_CERAMIC, C_PLANT, segs=24, loc=(bx, by, bz))
    cyl(f'PotSoil_{seed}', (bx, by, bz + pot_h * 0.9), pot_r * 0.85, 0.012, M_SOIL, C_PLANT, segs=16)
    for k in range(n):
        a = rs.uniform(0, 2 * math.pi)
        r = rs.uniform(0, pot_r * 0.6)
        leaf_card(f'PotLeaf_{seed}_{k}', (bx + math.cos(a) * r, by + math.sin(a) * r, bz + pot_h * 0.9),
                  size * rs.uniform(0.7, 1.25), M_LEAF, C_PLANT,
                  rot=(rs.uniform(-0.75, 0.75), rs.uniform(-0.45, 0.45), rs.uniform(0, 6.28)))


# ================================================================ BENCH + SLOGAN WALL
def build_bench_slogan():
    # --- backlit rounded panel on left wall
    py0, py1, pz0, pz1, pr = 2.32, 5.46, 0.62, 2.38, 0.22
    panel = prism_yz('SloganPanel', rounded_rect_pts(py0, py1, pz0, pz1, pr, 10), X0 + 0.004, X0 + 0.042,
                     M_WALL, C_BENCH, bevel=0.012, segs=3)
    # glow halo ring behind panel edges
    outer = rounded_rect_pts(py0 - 0.05, py1 + 0.05, pz0 - 0.045, pz1 + 0.045, pr + 0.035, 10)
    inner = rounded_rect_pts(py0 - 0.012, py1 + 0.012, pz0 - 0.010, pz1 + 0.010, pr + 0.01, 10)
    ring_yz('SloganGlowRing', outer, inner, X0 + 0.047, M_GLOW, C_BENCH)
    # top/bottom bench under-glow strip
    box('BenchUnderGlow', (-1.06, 3.95, 0.345), (0.018, 3.32, 0.012), M_GLOW_SOFT, C_BENCH, uv_scale=1.0)

    # --- logo decal + slogan text
    plane('Logo', (X0 + 0.048, 2.76, 1.95), 0.52, 0.52, M_LOGO, C_BENCH, rot=(math.radians(90), 0, math.radians(90)))
    # 3D text helper
    def make_text(name, body, size, loc, mat, extrude=0.012, bevel=0.0025, font='msyhbd.ttc', spacing=1.0):
        cu = bpy.data.curves.new(name, 'FONT')
        cu.body = body
        try:
            cu.font = bpy.data.fonts.load(os.path.join(r'C:\Windows\Fonts', font))
        except Exception as e:
            print('font fail', e)
        cu.align_x = 'CENTER'
        cu.align_y = 'CENTER'
        cu.size = size
        cu.extrude = extrude
        cu.bevel_depth = bevel
        cu.bevel_resolution = 2
        cu.space_character = spacing
        cu.resolution_u = 6
        ob = bpy.data.objects.new(name, cu)
        C_BENCH.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = (math.radians(90), 0, math.radians(90))
        cu.materials.append(mat)
        return ob
    make_text('SloganMain', '悦己·悦人·悦事·悦境·悦心', 0.242, (X0 + 0.058, 4.02, 1.93), M_PURPLE, extrude=0.014)
    make_text('SloganSub', '以静心观己  以悦步寻真', 0.086, (X0 + 0.056, 4.06, 1.60), M_PURPLE2, extrude=0.006, bevel=0.0015, spacing=1.12)

    # --- curved wavy bench (closed profile swept along Y)
    ys = [2.18 + (5.68 - 2.18) * i / 44 for i in range(45)]

    def front_x(y):
        t = y - 2.18
        return -1.80 + 0.60 + 0.10 * math.sin(t * 1.65 + 0.2) + 0.045 * math.sin(t * 4.2 + 1.1)

    bm = bmesh.new()
    rings = []
    for y in ys:
        xf = front_x(y)
        xb = -1.80
        prof = [(xb, 0.0), (xb, 0.42), (xf - 0.045, 0.42), (xf - 0.008, 0.39), (xf, 0.33),
                (xf - 0.012, 0.20), (xf - 0.05, 0.08), (xf - 0.09, 0.0)]
        ring = [bm.verts.new((x, y, z)) for (x, z) in prof]
        rings.append(ring)
    n = len(rings[0])
    for k in range(len(rings) - 1):
        A, B = rings[k], rings[k + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((A[i], B[i], B[j], A[j]))
    # caps
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = finish_mesh(bm, 'Bench', M_WHITE, C_BENCH, smooth=True)
    # subtle bevel + smooth via modifier
    mod = ob.modifiers.new('Bevel', 'BEVEL')
    mod.width = 0.025
    mod.segments = 3
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(38)
    mod.harden_normals = True

    # --- cushions
    def cushion(name, x, y, z, r, h, mat, tilt=0.0):
        bm2 = bmesh.new()
        bmesh.ops.create_cone(bm2, cap_ends=True, cap_tris=False, segments=40, radius1=r, radius2=r * 0.92, depth=h)
        bmesh.ops.bevel(bm2, geom=[e for e in bm2.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4],
                        offset=h * 0.42, segments=3, affect='EDGES', profile=0.55)
        ob2 = finish_mesh(bm2, name, mat, C_BENCH, smooth=True)
        ob2.location = (x, y, z + h / 2)
        ob2.rotation_euler = (tilt, 0, 0)
        return ob2
    cz = 0.425
    cushion('Cushion_Yellow', -1.30, 2.62, cz, 0.195, 0.075, M_CUSH_YEL)
    cushion('Cushion_Cream', -1.24, 3.16, cz, 0.18, 0.065, M_CUSH_WHT)
    cushion('Cushion_Brown', -1.19, 3.72, cz, 0.195, 0.07, M_CUSH_BRN)
    cushion('Cushion_Beige', -1.22, 4.32, cz, 0.205, 0.065, M_CUSH_BGE)
    cushion('Cushion_Beige2', -1.25, 4.98, cz, 0.195, 0.065, M_CUSH_BGE)
    cushion('Cushion_Cream2', -1.30, 5.42, cz, 0.165, 0.06, M_CUSH_WHT)
    # black pouch on bench end
    box('Bench_Pouch', (-1.28, 2.34, 0.47), (0.16, 0.11, 0.05), M_BLACK, C_BENCH, uv_scale=2.0, bevel=0.018, segs=3)
    # small fabric stitched details on cushions (quilt lines) - simplified as thin rings
    # track light fixture near entrance + fire alarm + thermostat
    box('TrackRail', (-0.95, 1.70, 2.70), (0.035, 0.80, 0.03), M_TRACK, C_BENCH, uv_scale=1.5, bevel=0.006, rot=(0, 0, math.radians(6)))
    for i, ty in enumerate([1.44, 1.70, 1.96]):
        cyl(f'TrackHead_{i}', (-0.965 - 0.012 * i, ty, 2.64), 0.034, 0.10, M_TRACK, C_BENCH, segs=20, rot=(0, 0, 0))
        cyl(f'TrackLens_{i}', (-0.965 - 0.012 * i, ty, 2.587), 0.026, 0.008, M_DOWNLIGHT, C_BENCH, segs=20, rot=(0, 0, 0))
    # fire alarm + switch + socket
    box('FireAlarm', (X0 + 0.018, 1.43, 1.62), (0.032, 0.11, 0.13), pbr('M_AlarmRed', hexc('#c0392b'), 0.45), C_BENCH, uv_scale=2.0, bevel=0.006)
    box('WallSwitch', (X0 + 0.014, 1.72, 1.42), (0.022, 0.075, 0.075), M_WHITE_MATTE, C_BENCH, uv_scale=2.0, bevel=0.004)
    box('Socket', (X0 + 0.012, 0.62, 1.10), (0.018, 0.08, 0.08), M_WHITE_MATTE, C_BENCH, uv_scale=2.0, bevel=0.004)


# ================================================================ BOOKS
def add_book(name, pos, dims, mat_idx, flat=False, yaw=0.0, coll=None):
    """pos = center of bottom face; dims = (dx,dy,dz) (dx depth from wall, dy width/length, dz thickness/height)."""
    dx, dy, dz = dims
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= dx
        v.co.y *= dy
        v.co.z *= dz
    bm.normal_update()
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        for l in f.loops:
            co = l.vert.co
            if n.x < -0.5:  # spine faces -X (room)
                if flat:
                    l[uv].uv = ((co.z / dz + 0.5), (co.y / dy + 0.5))
                else:
                    l[uv].uv = ((co.y / dy + 0.5), (co.z / dz + 0.5))
            elif n.x > 0.5:
                u = (co.z / dz + 0.5) if flat else (co.y / dy + 0.5)
                v = (co.y / dy + 0.5) if flat else (co.z / dz + 0.5)
                l[uv].uv = (u, v)
            elif abs(n.y) > 0.5:
                l[uv].uv = ((co.x / dx + 0.5) * 0.6 + 0.2, (co.z / dz + 0.5) * (0.7 if not flat else 0.5) + 0.1)
            else:
                l[uv].uv = ((co.y / dy + 0.5) * 0.8 + 0.1, (co.x / dx + 0.5) * 0.5 + 0.2)
    ob = finish_mesh(bm, name, BOOK_MATS[mat_idx % len(BOOK_MATS)], coll or C_BOOKS)
    ob.location = (pos[0], pos[1], pos[2] + dz / 2)
    if yaw:
        ob.rotation_euler = (0, 0, yaw)
    return ob


def book_row(y0, z, n=10, depth=0.17, x_wall=1.79, seed=1, hmin=0.17, hmax=0.25, coll=None, lean_last=False):
    """Vertical row of books on shelf top at z, spines facing -X at x = x_wall - depth."""
    rs = random.Random(seed)
    y = y0
    for i in range(n):
        t = rs.uniform(0.018, 0.040)
        h = rs.uniform(hmin, hmax)
        d = depth * rs.uniform(0.82, 0.98)
        mi = rs.randint(0, 19)
        gap = rs.uniform(0.0, 0.004)
        add_book(f'BookRow_{seed}_{i}', (x_wall - d / 2, y + t / 2, z), (d, t, h), mi, flat=False, coll=coll)
        y += t + gap
    return y


def book_stack(y0, z, n=4, depth=0.24, width=0.30, x_wall=1.79, seed=1, coll=None, top_shift=0.0):
    rs = random.Random(seed)
    zz = z
    for i in range(n):
        t = rs.uniform(0.022, 0.038)
        mi = rs.choice([4, 10, 11, 14, 13, 19, 9, 2])
        off = rs.uniform(-0.02, 0.02)
        add_book(f'BookStack_{seed}_{i}', (x_wall - depth / 2 + off, y0 + width / 2 + top_shift, zz),
                 (depth, width, t), mi, flat=True, coll=coll)
        zz += t


# ================================================================ SHELF WALL
def build_bookshelf():
    """Light-oak modular bookshelf wall: open shelves + oak box cabinets + stepped tower,
    populated with books, vases, celadon pots, plants, frames and small sculptures."""
    # backing panel (warm cream) + oak edge strips
    box('ShelfBackPanel', (X1 - 0.008, 3.70, 1.30), (0.016, 4.96, 2.60), M_BACK, C_SHELF, uv_scale=1.0)
    box('ShelfEdge_L', (X1 - 0.018, 1.24, 1.30), (0.036, 0.04, 2.60), M_OAK, C_SHELF, uv_scale=1.1)
    box('ShelfEdge_R', (X1 - 0.018, 6.18, 1.30), (0.036, 0.04, 2.60), M_OAK, C_SHELF, uv_scale=1.1)
    box('ShelfEdge_T', (X1 - 0.018, 3.70, 2.61), (0.036, 4.96, 0.04), M_OAK, C_SHELF, uv_scale=1.1)

    DEPTH = 0.30
    TH = 0.028
    XW = X1 - 0.014          # wall-side inner surface x

    def shelf(name, y0, y1, z, depth=DEPTH):
        box(name, (XW - depth / 2 + 0.006, (y0 + y1) / 2, z - TH / 2), (depth, y1 - y0 + 0.012, TH), M_OAK, C_SHELF,
            uv_scale=1.15, bevel=0.0035)

    def divider(name, y, z0, z1, depth=DEPTH):
        box(name, (XW - depth / 2, y, (z0 + z1) / 2), (depth, 0.030, z1 - z0), M_OAK, C_SHELF,
            uv_scale=1.15, bevel=0.0035)

    def cab(name, y0, y1, z0, z1, depth=0.335):
        ym = (y0 + y1) / 2
        box(name + '_Body', (XW - depth / 2, ym, (z0 + z1) / 2), (depth, y1 - y0, z1 - z0), M_OAK, C_SHELF,
            uv_scale=0.9, bevel=0.005)
        # door panel (slightly proud, with shadow gap all round)
        box(name + '_Door', (XW - depth - 0.006, ym, (z0 + z1) / 2), (0.014, y1 - y0 - 0.024, z1 - z0 - 0.024),
            M_OAK, C_SHELF, uv_scale=0.55, bevel=0.0025, uv_offset=(0.21 + ym * 0.07, 0.13 + z0 * 0.11))
        # thin dark reveal behind the door edge
        box(name + '_Reveal', (XW - depth - 0.001, ym, (z0 + z1) / 2), (0.008, y1 - y0 - 0.004, z1 - z0 - 0.004),
            pbr('M_Reveal', hexc('#6b543a'), 0.8), C_SHELF, uv_scale=1.0)

    # -------- row heights (top surface z)
    Z1, Z2, Z3, Z4, Z5, Z6, Z7 = 2.47, 2.09, 1.71, 1.33, 0.95, 0.59, 0.25
    # -------- cabinets (they sit on rows)
    cab('Cab_TopBridge', 3.75, 4.95, 2.15, Z1, depth=0.36)
    cab('Cab_TopL', 2.90, 3.70, Z2, Z1 - 0.005, depth=0.335)
    cab('Cab_R3_L', 1.55, 2.45, Z3, Z2 - 0.005, depth=0.335)
    cab('Cab_R3_R', 4.60, 5.55, Z3, Z2 - 0.005, depth=0.335)
    cab('Cab_R4_L', 2.30, 3.20, Z4, Z3 - 0.005, depth=0.335)
    cab('Cab_R4_R', 4.15, 5.00, Z4, Z3 - 0.005, depth=0.335)
    cab('Cab_R5_L', 1.70, 2.50, Z5, Z4 - 0.005, depth=0.335)
    cab('Cab_R5_R', 5.15, 5.60, Z5, Z4 - 0.005, depth=0.335)

    # -------- shelves per row (segments, avoiding where a cabinet sits for its full height? cabinets sit ON shelves so shelves continue below them)
    shelf('Shelf_Top_L', 1.26, 3.75, Z1)
    shelf('Shelf_Top_R', 4.95, 6.16, Z1)
    for i, (y0, y1) in enumerate([(1.26, 2.20), (2.20, 2.90), (2.90, 3.75), (3.75, 4.95), (4.95, 5.70), (5.70, 6.16)]):
        shelf(f'Shelf_R2_{i}', y0, y1, Z2)
    for i, (y0, y1) in enumerate([(1.26, 1.55), (1.55, 2.45), (2.45, 2.90), (2.90, 3.10), (3.10, 3.75), (3.75, 4.10), (4.10, 4.60), (4.60, 5.55), (5.55, 5.70), (5.70, 6.16)]):
        shelf(f'Shelf_R3_{i}', y0, y1, Z3)
    for i, (y0, y1) in enumerate([(1.26, 2.30), (2.30, 3.20), (3.20, 4.15), (4.15, 5.00), (5.00, 5.70), (5.70, 6.16)]):
        shelf(f'Shelf_R4_{i}', y0, y1, Z4)
    for i, (y0, y1) in enumerate([(1.26, 1.70), (1.70, 2.50), (2.50, 3.20), (3.20, 4.20), (4.20, 5.15), (5.15, 5.60), (5.60, 5.70), (5.70, 6.16)]):
        shelf(f'Shelf_R5_{i}', y0, y1, Z5)
    for i, (y0, y1) in enumerate([(1.26, 2.20), (2.20, 3.10), (3.10, 4.10), (4.10, 5.00), (5.00, 5.70), (5.70, 6.16)]):
        shelf(f'Shelf_R6_{i}', y0, y1, Z6)
    for i, (y0, y1) in enumerate([(1.26, 2.20), (2.20, 3.10), (3.10, 4.10), (4.10, 5.00), (5.00, 5.70), (5.70, 6.16)]):
        shelf(f'Shelf_R7_{i}', y0, y1, Z7)
    # plinth
    box('Shelf_Plinth', (XW - 0.14, 3.71, 0.12), (0.28, 4.90, 0.24), M_OAK_DARK, C_SHELF, uv_scale=1.0, bevel=0.003)

    # -------- vertical dividers
    for i, (y, z0, z1) in enumerate([
        (2.20, Z7, Z2), (2.90, Z7, Z2), (3.10, Z7, Z3), (3.75, Z7, Z1), (4.10, Z7, Z3),
        (4.60, Z7, Z2), (4.95, Z7, Z1), (5.00, Z7, Z3), (5.55, Z7, Z2), (5.70, Z7, Z2)]):
        divider(f'Divider_{i}', y, z0, z1)

    # -------- stepped tower at the window end (y 5.70..6.16) : solid steps rising toward window
    steps = [(5.70, 0.25, 0.86), (5.78, 0.86, 1.12), (5.86, 1.12, 1.38), (5.94, 1.38, 1.64), (6.02, 1.64, 1.90), (6.08, 1.90, 2.16)]
    for i, (y0, z0, z1) in enumerate(steps):
        box(f'Tower_Step_{i}', (XW - 0.16, (y0 + 6.16) / 2, (z0 + z1) / 2), (0.32, 6.16 - y0, z1 - z0),
            M_OAK, C_SHELF, uv_scale=1.0, bevel=0.004)
        # dark shelf slot shadow at the front-bottom of each step
        box(f'Tower_Slot_{i}', (XW - 0.325, (y0 + 6.16) / 2 + 0.01, z0 + 0.045), (0.012, 6.16 - y0 - 0.03, 0.07),
            pbr('M_TowerSlot', hexc('#7a6548'), 0.8), C_SHELF, uv_scale=1.0)

    # helper to reach into the shelf (decor sits at x = XW - 0.17 or so)
    def vx(d=0.16):
        return XW - d

    # ================= TOP ROW (Z1) =================
    # on top bridge cabinet
    for i, (dy, dx, h, mat, r) in enumerate([(3.98, 0.20, 0.30, M_CERAMIC, 0.050), (4.18, 0.15, 0.36, M_CERAMIC, 0.046), (4.40, 0.19, 0.25, M_CERAMIC2, 0.056), (4.62, 0.22, 0.32, M_CERAMIC, 0.048)]):
        lathe(f'Vase_Top_{i}', [(0, 0), (r * 0.8, 0), (r, 0.03), (r * 0.95, h * 0.45), (r * 0.5, h * 0.8), (r * 0.42, h * 0.93), (r * 0.55, h), (0, h * 0.98)],
              mat, C_DECOR, segs=32, loc=(vx(dx), dy, Z1))
    # top-left long shelf: tall white vases, round vases, small bird
    lathe('Vase_TopL_1', [(0, 0), (0.052, 0), (0.066, 0.03), (0.072, 0.10), (0.048, 0.17), (0.030, 0.21), (0.034, 0.26), (0.045, 0.27), (0, 0.27)], M_CERAMIC, C_DECOR, loc=(vx(0.13), 1.60, Z1))
    lathe('Vase_TopL_2', [(0, 0), (0.040, 0), (0.058, 0.02), (0.082, 0.07), (0.078, 0.13), (0.050, 0.16), (0.035, 0.18), (0.040, 0.21), (0, 0.21)], M_CERAMIC, C_DECOR, loc=(vx(0.14), 1.94, Z1))
    lathe('Vase_TopL_3', [(0, 0), (0.045, 0), (0.062, 0.02), (0.066, 0.05), (0.052, 0.09), (0.030, 0.12), (0.025, 0.16), (0.038, 0.18), (0, 0.18)], M_CERAMIC2, C_DECOR, loc=(vx(0.18), 2.32, Z1))
    lathe('Vase_TopL_4', [(0, 0), (0.040, 0), (0.055, 0.02), (0.06, 0.07), (0.05, 0.12), (0.032, 0.15), (0.028, 0.19), (0.040, 0.21), (0, 0.21)], M_CERAMIC, C_DECOR, loc=(vx(0.15), 2.66, Z1))
    lathe('Bird_Body', [(0, 0), (0.018, 0.005), (0.035, 0.03), (0.034, 0.055), (0.020, 0.07), (0.012, 0.085), (0.02, 0.095), (0, 0.095)], M_CERAMIC, C_DECOR, loc=(vx(0.21), 3.18, Z1), rot=(0, math.radians(-15), 0))
    # top-right shelf
    lathe('Vase_TopR_1', [(0, 0), (0.050, 0), (0.065, 0.02), (0.070, 0.07), (0.050, 0.13), (0.030, 0.17), (0.028, 0.21), (0.040, 0.23), (0, 0.23)], M_CERAMIC, C_DECOR, loc=(vx(0.14), 5.12, Z1))
    lathe('Vase_TopR_2', [(0, 0), (0.045, 0), (0.060, 0.02), (0.070, 0.08), (0.065, 0.14), (0.045, 0.19), (0.035, 0.24), (0.050, 0.27), (0, 0.27)], pbr('M_PinkVase', hexc('#e6b7a8'), 0.3, coat=0.4), C_DECOR, loc=(vx(0.17), 5.40, Z1))
    lathe('Vase_TopR_3', [(0, 0), (0.050, 0), (0.075, 0.03), (0.080, 0.08), (0.065, 0.12), (0.040, 0.15), (0.032, 0.17), (0.045, 0.19), (0, 0.19)], M_CERAMIC2, C_DECOR, loc=(vx(0.14), 5.70, Z1))
    lathe('Vase_TopR_4', [(0, 0), (0.035, 0), (0.050, 0.02), (0.060, 0.06), (0.055, 0.10), (0.030, 0.13), (0.022, 0.16), (0.030, 0.18), (0, 0.18)], M_CERAMIC, C_DECOR, loc=(vx(0.22), 5.96, Z1))

    # ================= ROW 2 (Z2) =================
    book_stack(1.34, Z2, n=5, depth=0.20, width=0.28, seed=101)
    book_stack(1.66, Z2, n=4, depth=0.19, width=0.26, seed=102)
    build_potted_small((vx(0.14), 2.10, Z2), pot_h=0.085, n=9, seed=103, pot_mat=M_GREENPOT, size=0.17, pot_r=0.038)
    # under Cab_TopL (y 2.90..3.70) - small photo frame + white box
    box('Decor_WhiteBox', (vx(0.16), 3.02, Z2 + 0.055), (0.24, 0.22, 0.11), M_WHITE_MATTE, C_DECOR, uv_scale=2.0, bevel=0.006)
    box('Decor_WhiteBox2', (vx(0.16), 3.34, Z2 + 0.050), (0.24, 0.20, 0.10), M_WHITE_MATTE, C_DECOR, uv_scale=2.0, bevel=0.006)
    box('PhotoFrame_R2', (vx(0.13), 3.58, Z2 + 0.085), (0.02, 0.13, 0.17), M_METAL, C_DECOR, uv_scale=2.0, bevel=0.005)
    # under top bridge (3.75..4.95): books + little white box
    book_row(3.84, Z2, n=7, depth=0.17, seed=104, hmin=0.17, hmax=0.24)
    box('Decor_WhiteBox3', (vx(0.15), 4.56, Z2 + 0.055), (0.24, 0.24, 0.11), M_WHITE_MATTE, C_DECOR, uv_scale=2.0, bevel=0.006)
    # right: dish + vases + ring
    lathe('Dish_R2', [(0, 0), (0.03, 0), (0.055, 0.008), (0.06, 0.02), (0.056, 0.03), (0.04, 0.024), (0, 0.012)], M_CERAMIC, C_DECOR, loc=(vx(0.20), 5.06, Z2))
    lathe('Vase_R2_S', [(0, 0), (0.03, 0), (0.045, 0.02), (0.05, 0.06), (0.04, 0.09), (0.025, 0.11), (0.02, 0.14), (0.03, 0.16), (0, 0.16)], M_CERAMIC, C_DECOR, loc=(vx(0.16), 5.55, Z2))
    build_potted_small((vx(0.14), 5.36, Z2), pot_h=0.075, n=8, seed=105, pot_mat=M_CERAMIC, size=0.15, pot_r=0.034)

    # ================= ROW 3 (Z3) =================
    # (1.26..1.55) small jugs
    lathe('Vase_R3_0', [(0, 0), (0.032, 0), (0.048, 0.02), (0.055, 0.06), (0.045, 0.11), (0.028, 0.14), (0.024, 0.18), (0.036, 0.20), (0, 0.20)], M_CERAMIC, C_DECOR, loc=(vx(0.15), 1.40, Z3))
    # (1.55..2.45) cab occupies; (2.45..2.90) books
    book_row(2.50, Z3, n=6, depth=0.17, seed=111, hmin=0.17, hmax=0.24)
    # (2.90..3.10) tiny vase
    lathe('Vase_R3_S', [(0, 0), (0.028, 0), (0.04, 0.02), (0.046, 0.05), (0.038, 0.08), (0.024, 0.10), (0.020, 0.13), (0.028, 0.15), (0, 0.15)], M_CERAMIC2, C_DECOR, loc=(vx(0.14), 3.00, Z3))
    # (3.10..3.75) open: books + small pot
    book_row(3.16, Z3, n=7, depth=0.17, seed=112, hmin=0.16, hmax=0.23)
    build_potted_small((vx(0.14), 3.60, Z3), pot_h=0.07, n=8, seed=113, pot_mat=M_GREENPOT, size=0.15, pot_r=0.032)
    # (3.75..4.10) small: ring sculpture
    lathe('RingSculpt', [(0.0, 0.0), (0.045, 0.0), (0.07, 0.02), (0.078, 0.06), (0.07, 0.10), (0.045, 0.12), (0.0, 0.12)], M_CERAMIC, C_DECOR, loc=(vx(0.17), 3.92, Z3 + 0.005), rot=(0, math.radians(90), 0))
    # (4.10..4.60) celadon pots
    lathe('Celadon_1', [(0, 0), (0.045, 0), (0.06, 0.02), (0.075, 0.08), (0.07, 0.13), (0.055, 0.16), (0.058, 0.19), (0.05, 0.20), (0, 0.19)], M_CELADON, C_DECOR, loc=(vx(0.17), 4.20, Z3))
    lathe('Celadon_2', [(0, 0), (0.038, 0), (0.052, 0.02), (0.062, 0.07), (0.058, 0.11), (0.043, 0.14), (0.048, 0.16), (0.038, 0.17), (0, 0.16)], pbr('M_Celadon2', hexc('#b7c9b4'), 0.25, coat=0.45), C_DECOR, loc=(vx(0.19), 4.44, Z3))
    # (5.55..5.70) small item
    lathe('Vase_R3_R', [(0, 0), (0.03, 0), (0.042, 0.02), (0.048, 0.05), (0.04, 0.09), (0.026, 0.11), (0.022, 0.14), (0.03, 0.16), (0, 0.16)], M_CERAMIC, C_DECOR, loc=(vx(0.15), 5.63, Z3))
    # green/white book stacks on the R3 right shelf? (cabinet occupies) -> put on R4 right open part
    # ================= ROW 4 (Z4) =================
    book_row(1.34, Z4, n=11, depth=0.17, seed=121, hmin=0.18, hmax=0.25)
    book_row(3.26, Z4, n=8, depth=0.17, seed=122, hmin=0.17, hmax=0.24)
    # (5.00..5.70): signature green/white flat stacks + red book
    zz = Z4
    for i in range(4):
        t = 0.028
        add_book(f'GreenStack_A_{i}', (vx(0.17), 5.22, zz), (0.25, 0.28, t), [4, 10, 4, 14][i], flat=True)
        zz += t
    zz = Z4
    for i in range(3):
        t = 0.028
        add_book(f'GreenStack_B_{i}', (vx(0.17), 5.54, zz), (0.25, 0.24, t), [10, 4, 11][i], flat=True)
        zz += t
    add_book('RedBook_R4', (vx(0.18), 5.06, Z4), (0.20, 0.24, 0.034), 16, flat=True)
    add_book('RedBook_R4b', (vx(0.18), 5.06, Z4 + 0.034), (0.20, 0.24, 0.030), 13, flat=True)
    # ================= ROW 5 (Z5) =================
    lathe('Vase_R5_1', [(0, 0), (0.040, 0), (0.055, 0.02), (0.065, 0.07), (0.055, 0.12), (0.035, 0.15), (0.030, 0.19), (0.042, 0.21), (0, 0.21)], M_CERAMIC, C_DECOR, loc=(vx(0.15), 1.36, Z5))
    lathe('Vase_R5_2', [(0, 0), (0.030, 0), (0.045, 0.02), (0.052, 0.05), (0.045, 0.09), (0.028, 0.12), (0.024, 0.16), (0.036, 0.18), (0, 0.18)], M_CERAMIC2, C_DECOR, loc=(vx(0.18), 1.56, Z5))
    # (2.50..3.20) celadon pots
    lathe('Celadon_3', [(0, 0), (0.040, 0), (0.055, 0.02), (0.066, 0.06), (0.060, 0.11), (0.045, 0.14), (0.05, 0.16), (0.04, 0.17), (0, 0.16)], M_CELADON, C_DECOR, loc=(vx(0.16), 2.62, Z5))
    lathe('Celadon_4', [(0, 0), (0.036, 0), (0.05, 0.02), (0.058, 0.05), (0.053, 0.09), (0.04, 0.12), (0.045, 0.14), (0.035, 0.15), (0, 0.14)], M_CELADON, C_DECOR, loc=(vx(0.18), 2.86, Z5))
    lathe('Vase_R5_3', [(0, 0), (0.032, 0), (0.045, 0.02), (0.052, 0.05), (0.045, 0.09), (0.028, 0.12), (0.024, 0.15), (0.032, 0.17), (0, 0.17)], M_CERAMIC, C_DECOR, loc=(vx(0.15), 3.06, Z5))
    book_row(3.30, Z5, n=8, depth=0.17, seed=131, hmin=0.19, hmax=0.26)
    book_row(4.28, Z5, n=7, depth=0.17, seed=132, hmin=0.18, hmax=0.25)
    book_stack(4.76, Z5, n=3, depth=0.19, width=0.26, seed=133)
    # ================= ROW 6 (Z6) =================
    book_row(1.32, Z6, n=8, depth=0.18, seed=141, hmin=0.20, hmax=0.27)
    book_stack(2.28, Z6, n=4, depth=0.22, width=0.28, seed=142)
    book_row(3.18, Z6, n=8, depth=0.18, seed=143, hmin=0.20, hmax=0.27)
    book_row(4.18, Z6, n=7, depth=0.18, seed=144, hmin=0.20, hmax=0.27)
    book_stack(5.04, Z6, n=4, depth=0.22, width=0.28, seed=145)
    # ================= BASE ROW (Z7) =================
    book_row(1.32, Z7, n=9, depth=0.20, seed=151, hmin=0.21, hmax=0.29)
    book_stack(2.24, Z7, n=4, depth=0.24, width=0.30, seed=152)
    book_row(3.16, Z7, n=8, depth=0.20, seed=153, hmin=0.21, hmax=0.29)
    book_row(4.16, Z7, n=8, depth=0.20, seed=154, hmin=0.21, hmax=0.29)
    book_row(5.04, Z7, n=5, depth=0.20, seed=155, hmin=0.21, hmax=0.29)
    # ================= extra fillers =================
    lathe('Vase_Extra2', [(0, 0), (0.03, 0), (0.045, 0.02), (0.05, 0.06), (0.04, 0.1), (0.026, 0.13), (0.022, 0.16), (0.03, 0.18), (0, 0.18)], M_CERAMIC, C_DECOR, loc=(vx(0.17), 4.82, Z2))
    book_stack(5.36, Z6, n=3, depth=0.20, width=0.28, seed=183)
    # ================= cabinet tops decor =================
    build_potted_small((vx(0.19), 2.74, Z4 + 0.33), pot_h=0.085, n=8, seed=161, pot_mat=M_GREENPOT, size=0.17, pot_r=0.036)
    lathe('Vase_R4Cab', [(0, 0), (0.045, 0), (0.06, 0.02), (0.065, 0.06), (0.05, 0.10), (0.03, 0.13), (0.025, 0.17), (0.036, 0.19), (0, 0.19)], M_CERAMIC2, C_DECOR, loc=(vx(0.18), 4.02, Z4 + 0.33))
    lathe('Vase_R4Cab2', [(0, 0), (0.035, 0), (0.05, 0.02), (0.06, 0.05), (0.055, 0.09), (0.035, 0.12), (0.025, 0.15), (0.03, 0.17), (0, 0.17)], M_CERAMIC, C_DECOR, loc=(vx(0.20), 4.78, Z4 + 0.33))
    build_potted_small((vx(0.18), 2.06, Z2 + 0.33), pot_h=0.075, n=8, seed=162, pot_mat=M_GREENPOT, size=0.16, pot_r=0.032)
    lathe('Vase_R2Cab', [(0, 0), (0.04, 0), (0.055, 0.02), (0.06, 0.06), (0.05, 0.10), (0.03, 0.13), (0.025, 0.17), (0.036, 0.19), (0, 0.19)], M_CERAMIC, C_DECOR, loc=(vx(0.17), 4.80, Z2 + 0.33))
    build_branch_decor((vx(0.17), 5.34, Z2), seed=163, height=0.36)
    # ================= tower steps decor =================
    lathe('Vase_Tower_1', [(0, 0), (0.03, 0), (0.045, 0.02), (0.05, 0.05), (0.04, 0.08), (0.028, 0.10), (0.022, 0.13), (0.03, 0.15), (0, 0.15)], M_CERAMIC, C_DECOR, loc=(vx(0.15), 5.80, 1.12))
    build_potted_small((vx(0.16), 5.88, 1.38), pot_h=0.08, n=7, seed=171, pot_mat=M_CERAMIC, size=0.15, pot_r=0.032)
    lathe('Vase_Tower_2', [(0, 0), (0.035, 0), (0.05, 0.02), (0.055, 0.05), (0.045, 0.09), (0.03, 0.11), (0.025, 0.14), (0.035, 0.17), (0, 0.17)], M_CERAMIC2, C_DECOR, loc=(vx(0.17), 5.97, 1.64))
    lathe('Vase_Tower_3', [(0, 0), (0.028, 0), (0.04, 0.02), (0.046, 0.05), (0.04, 0.08), (0.026, 0.10), (0.02, 0.13), (0.028, 0.15), (0, 0.15)], M_CERAMIC, C_DECOR, loc=(vx(0.16), 6.05, 1.90))


def build_branch_decor(base, seed=1, height=0.45, mat=None, on_wall=False):
    """A few wavy branches with small leaves; optionally wall-mounted (no vase)."""
    rs = random.Random(seed)
    bx, by, bz = base
    if not on_wall:
        lathe(f'BranchVase_{seed}', [(0, 0), (0.04, 0), (0.055, 0.02), (0.05, 0.08), (0.035, 0.12), (0.03, 0.15), (0.04, 0.17), (0, 0.16)], M_CERAMIC, C_DECOR, loc=(bx, by, bz))
    for b in range(4 if on_wall else 3):
        ang = rs.uniform(-1.4, 1.4) if on_wall else rs.uniform(0, 2 * math.pi)
        pts = []
        for k in range(6):
            t = k / 5
            if on_wall:
                pts.append((bx + 0.02 + 0.02 * math.sin(t * 5 + b), by + (0.13 + 0.10 * b) * t * math.cos(ang) + 0.05 * math.sin(t * 4 + b), bz + (0.15 + height * 0.7) * t + 0.06 * b))
            else:
                pts.append((bx + math.cos(ang) * 0.10 * t + 0.04 * math.sin(t * 5 + b), by + math.sin(ang) * 0.10 * t,
                            bz + 0.14 + height * t))
        tube(f'Branch_{seed}_{b}', pts, 0.0045, M_BARK, C_DECOR, res=4)
        for k in range(6):
            t = 0.3 + 0.13 * k
            idx = min(5, int(t * 5))
            p = pts[idx]
            leaf_card(f'BranchLeaf_{seed}_{b}_{k}', (p[0] + 0.008, p[1], p[2]), rs.uniform(0.06, 0.095), M_LEAF_S, C_DECOR,
                      rot=(rs.uniform(-0.6, 0.6), rs.uniform(-0.7, 0.7), rs.uniform(0, 6.28)), aspect=0.5)


# ================================================================ DOOR + CORRIDOR
def build_door_corridor():
    # door recess and leaf on left wall at y 0.28..1.16, z 0..2.08 (wall at X0)
    box('Door_Frame_L', (X0 + 0.02, 0.28 - 0.025, 1.04), (0.06, 0.05, 2.08), M_WHITE, C_CORR, uv_scale=1.2, bevel=0.005)
    box('Door_Frame_R', (X0 + 0.02, 1.16 + 0.025, 1.04), (0.06, 0.05, 2.08), M_WHITE, C_CORR, uv_scale=1.2, bevel=0.005)
    box('Door_Frame_T', (X0 + 0.02, 0.72, 2.08 + 0.025), (0.06, 0.94, 0.05), M_WHITE, C_CORR, uv_scale=1.2, bevel=0.005)
    box('Door_Leaf', (X0 - 0.02, 0.72, 1.03), (0.045, 0.86, 2.04), M_WHITE_MATTE, C_CORR, uv_scale=1.0, bevel=0.006)
    # handle
    cyl('Door_Handle', (X0 + 0.05, 0.38, 1.02), 0.028, 0.02, M_METAL, C_CORR, segs=20, rot=(0, math.radians(90), 0))
    box('Door_HandleLever', (X0 + 0.065, 0.42, 1.02), (0.02, 0.13, 0.022), M_METAL, C_CORR, uv_scale=2.0, bevel=0.006)
    # corridor window (far wall) frame + glass + outside already built
    fy = CY0 + 0.015
    def cbox(n, x, z, sx, sz, d=0.06):
        box(n, (x, fy, z), (sx, d, sz), M_WHITE, C_CORR, uv_scale=1.6, bevel=0.004)
    wx0, wx1, wz0, wz1 = -0.28, 0.98, 0.98, 2.30
    cbox('CorrWin_T', (wx0 + wx1) / 2, wz1 - 0.03, wx1 - wx0, 0.06)
    cbox('CorrWin_B', (wx0 + wx1) / 2, wz0 + 0.03, wx1 - wx0, 0.06)
    cbox('CorrWin_L', wx0 + 0.03, (wz0 + wz1) / 2, 0.06, wz1 - wz0 - 0.12)
    cbox('CorrWin_R', wx1 - 0.03, (wz0 + wz1) / 2, 0.06, wz1 - wz0 - 0.12)
    cbox('CorrWin_Mull', (wx0 + wx1) / 2, (wz0 + wz1) / 2, 0.05, wz1 - wz0 - 0.12)
    plane('CorrWin_Glass', ((wx0 + wx1) / 2, CY0 + 0.02, (wz0 + wz1) / 2), wx1 - wx0 - 0.1, wz1 - wz0 - 0.1, M_GLASS, C_CORR, rot=(math.radians(90), 0, 0))
    box('CorrWin_Sill', ((wx0 + wx1) / 2, CY0 + 0.08, wz0 - 0.02), (1.44, 0.18, 0.035), M_WHITE, C_CORR, uv_scale=1.6, bevel=0.005)
    # low white bench under corridor window
    box('CorrBench', (0.30, CY0 + 0.26, 0.22), (1.5, 0.42, 0.44), M_WHITE, C_CORR, uv_scale=0.9, bevel=0.03, segs=3)
    box('CorrBench_Cushion', (0.30, CY0 + 0.26, 0.455), (0.5, 0.34, 0.05), M_CUSH_BGE, C_CORR, uv_scale=1.0, bevel=0.02, segs=3)
    # long low white ledge on left corridor wall
    box('CorrLedge', (X1 - 0.14, -1.35, 0.36), (0.28, 2.3, 0.72), M_WHITE, C_CORR, uv_scale=0.9, bevel=0.02, segs=3)
    box('CorrLedgeLow', (X1 - 0.10, -2.45, 0.20), (0.20, 0.55, 0.40), M_WHITE, C_CORR, uv_scale=0.9, bevel=0.015, segs=2)
    # potted plant in corridor (large, near left wall)
    build_potted_small((X1 - 0.42, -2.10, 0.0), pot_h=0.40, n=26, seed=201, pot_mat=M_CERAMIC, size=0.55, pot_r=0.19, mature=0.62)
    build_potted_small((X1 - 0.42, -2.10, 0.40), pot_h=0.0, n=14, seed=202, pot_mat=M_CERAMIC, size=0.44, pot_r=0.1)
    # wall branch decoration on right corridor wall
    build_branch_decor((X0 + 0.045, -1.80, 1.30), seed=211, height=0.55, on_wall=True)
    # small white shelves on corridor right wall
    box('CorrShelf1', (X0 + 0.10, -1.75, 1.90), (0.22, 0.9, 0.03), M_WHITE, C_CORR, uv_scale=1.5, bevel=0.004)
    box('CorrShelf2', (X0 + 0.10, -1.75, 1.58), (0.22, 0.7, 0.03), M_WHITE, C_CORR, uv_scale=1.5, bevel=0.004)
    # downlights in ceiling (emissive discs) main room + corridor
    dl_positions = [(-0.55, 0.9), (0.55, 0.9), (-0.55, 2.35), (0.55, 2.35), (-0.55, 3.75), (0.55, 3.75),
                    (-0.55, 5.15), (0.55, 5.15), (-0.55, 6.05), (0.55, 6.05),
                    (-0.5, -0.9), (0.5, -0.9), (-0.5, -2.1), (0.5, -2.1)]
    for i, (x, y) in enumerate(dl_positions):
        cyl(f'Downlight_Ring_{i}', (x, y, H - 0.004), 0.066, 0.012, M_RING, C_ARCH, segs=28)
        cyl(f'Downlight_Disc_{i}', (x, y, H - 0.010), 0.042, 0.006, M_DOWNLIGHT, C_ARCH, segs=24)


# ================================================================ LIGHTS
def add_light(name, ltype, loc, energy, color=(1, 1, 1), size=0.1, size_y=None, rot=None,
              spot_size=None, spot_blend=0.5, target=None, coll=None):
    ld = bpy.data.lights.new(name, ltype)
    ld.energy = energy
    ld.color = color
    if ltype == 'AREA':
        ld.shape = 'RECTANGLE' if size_y else 'SQUARE'
        ld.size = size
        if size_y:
            ld.size_y = size_y
    elif ltype == 'SPOT':
        ld.spot_size = spot_size or math.radians(70)
        ld.spot_blend = spot_blend
        ld.shadow_soft_size = size
    elif ltype == 'POINT':
        ld.shadow_soft_size = size
    elif ltype == 'SUN':
        ld.angle = size
    ob = bpy.data.objects.new(name, ld)
    (coll or C_LIGHT).objects.link(ob)
    ob.location = loc
    if target is not None:
        d = Vector(target) - Vector(loc)
        ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    elif rot is not None:
        ob.rotation_euler = rot
    return ob


def build_lights():
    # world: soft overcast sky
    world = bpy.data.worlds.new('World')
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get('Background')
    sky = nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'NISHITA'
    sky.sun_elevation = math.radians(28)
    sky.sun_rotation = math.radians(200)
    sky.sun_disc = False
    sky.altitude = 50
    sky.air_density = 1.0
    sky.dust_density = 2.0
    sky.ozone_density = 1.0
    bg.inputs['Strength'].default_value = 0.34
    nt.links.new(sky.outputs['Color'], bg.inputs['Color'])

    # daylight through the window: big soft area light just inside the glass
    add_light('Key_Window', 'AREA', (0.0, L - 0.10, 1.78), 200, color=(1.0, 0.965, 0.92),
              size=1.62, size_y=1.5, target=(0.0, 2.0, 1.2))
    # soft sun shaft from outside (angled slightly from right-front)
    add_light('Sun_Outside', 'SUN', (2.2, 9.5, 6.2), 1.0, color=(1.0, 0.95, 0.86), size=math.radians(12),
              target=(-0.4, 1.0, 0.4))
    # warm ceiling downlights
    spots = [(-0.55, 0.9), (0.55, 0.9), (-0.55, 2.35), (0.55, 2.35), (-0.55, 3.75), (0.55, 3.75),
             (-0.55, 5.15), (0.55, 5.15), (-0.55, 6.05), (0.55, 6.05)]
    for i, (x, y) in enumerate(spots):
        e = 6 if (x < 0 and 2.0 < y < 5.2) else 8
        add_light(f'Spot_{i}', 'SPOT', (x, y, H - 0.06), e, color=(1.0, 0.88, 0.74), size=0.035,
                  spot_size=math.radians(68), spot_blend=0.55, target=(x, y, 0.0))
    # corridor downlights
    for i, (x, y) in enumerate([(-0.5, -0.9), (0.5, -0.9), (-0.5, -2.1), (0.5, -2.1)]):
        add_light(f'Spot_Corr_{i}', 'SPOT', (x, y, H - 0.06), 12, color=(1.0, 0.88, 0.74), size=0.035,
                  spot_size=math.radians(68), spot_blend=0.55, target=(x, y, 0.0))
    # slogan wall backlight: cyan area light hidden in front of panel edge
    add_light('Glow_PanelWash', 'AREA', (X0 + 0.14, 3.9, 1.52), 7, color=(0.62, 0.86, 1.0),
              size=3.0, size_y=1.7, target=(X0 + 0.30, 3.9, 1.45))
    add_light('Glow_PanelEdge', 'AREA', (X0 + 0.06, 3.9, 2.42), 6, color=(0.66, 0.88, 1.0),
              size=3.0, size_y=0.08, target=(X0 + 0.7, 3.9, 2.3))
    # under-bench glow
    add_light('Glow_Bench', 'AREA', (-1.02, 3.95, 0.335), 3, color=(0.7, 0.9, 1.0),
              size=3.2, size_y=0.04, target=(-0.7, 3.95, 0.0))
    # track spots hitting slogan wall
    for i, ty in enumerate([3.3, 4.0, 4.7]):
        add_light(f'TrackSpot_{i}', 'SPOT', (-0.45, ty - 0.25, 2.58), 6, color=(1.0, 0.86, 0.7), size=0.04,
                  spot_size=math.radians(46), spot_blend=0.6, target=(X0 + 0.15, ty, 1.85))
    # gentle fill from the entrance side (bounce card style) for even exposure
    add_light('Fill_Entrance', 'AREA', (0.0, -0.6, 2.2), 8, color=(1.0, 0.96, 0.9),
              size=2.0, size_y=0.6, target=(0.0, 3.0, 1.0))
    # shelf accent: small warm strip above shelves to make them sparkle
    add_light('Fill_ShelfMid', 'AREA', (0.25, 3.7, 1.45), 36, (1.0, 0.96, 0.9), size=0.6, size_y=4.2, rot=(0, math.radians(-90), 0))
add_light('Fill_Base', 'AREA', (0.36, 3.7, 0.44), 20, (1.0, 0.95, 0.88), size=0.18, size_y=4.2, rot=(0, math.radians(-90), 0))
add_light('Fill_ShelfLow', 'AREA', (0.30, 3.7, 0.98), 26, (1.0, 0.95, 0.88), size=0.30, size_y=4.2, rot=(0, math.radians(-90), 0))
add_light('Fill_ShelfTop', 'AREA', (0.35, 3.7, 2.05), 26, (1.0, 0.96, 0.9), size=0.4, size_y=4.2, rot=(0, math.radians(-90), 0))
add_light('Fill_RoomFront', 'AREA', (0.0, 1.4, 2.0), 14, (1.0, 0.97, 0.93), size=1.2, size_y=2.4, rot=(math.radians(60), 0, 0))
add_light('Fill_ShelfNear', 'AREA', (0.2, 5.6, 1.5), 16, (1.0, 0.96, 0.9), size=0.8, size_y=1.0, rot=(math.radians(75), 0, math.radians(-70)))
add_light('Shelf_Accent', 'AREA', (X1 - 0.55, 3.7, 2.6), 7, color=(1.0, 0.92, 0.82),
              size=0.05, size_y=4.6, target=(X1 - 0.35, 3.7, 1.3))


# ================================================================ CAMERAS
def build_cameras():
    def cam(name, loc, target, lens=22.0, fstop=None):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.sensor_width = 36
        cd.clip_start = 0.03
        cd.clip_end = 60
        ob = bpy.data.objects.new(name, cd)
        C_CAM.objects.link(ob)
        ob.location = loc
        d = Vector(target) - Vector(loc)
        ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        if fstop:
            cd.dof.use_dof = True
            cd.dof.aperture_fstop = fstop
            cd.dof.focus_distance = d.length
        return ob
    # approximate poses matching reference frames
    cam('Cam_A_Entrance', (0.22, 0.95, 1.42), (0.05, 5.0, 1.12), lens=19.0)
    cam('Cam_B_Slogan', (1.05, 3.60, 1.34), (-1.8, 4.16, 1.26), lens=19.0)
    cam('Cam_C_Shelf', (-0.55, 4.55, 1.32), (1.75, 3.55, 1.35), lens=19.0)
    cam('Cam_D_Corridor', (0.95, 2.05, 1.42), (-0.55, -1.6, 1.10), lens=19.0)
    cam('Cam_E_Corner', (-1.05, 2.45, 1.52), (0.9, 5.35, 1.15), lens=17.0)
    cam('Cam_F_Window', (0.25, 3.30, 1.45), (0.15, 6.4, 1.30), lens=20.0)
    cam('Cam_G_Hero', (0.95, 1.05, 1.55), (-0.2, 4.6, 1.15), lens=18.0)
    cam('Cam_H_BenchDetail', (0.45, 2.35, 1.26), (-1.62, 3.95, 1.24), lens=21.5)
    cam('Cam_I_ShelfDetail', (-0.40, 3.95, 1.35), (1.80, 4.55, 1.35), lens=35.0)
    scene.camera = bpy.data.objects.get('Cam_A_Entrance')


# ================================================================ MAIN
print('BUILD: shell')
build_shell()
print('BUILD: window')
build_window()
print('BUILD: plants')
build_planter_plants()
print('BUILD: bench')
build_bench_slogan()
print('BUILD: shelf')
build_bookshelf()
print('BUILD: door/corridor')
build_door_corridor()
print('BUILD: lights')
build_lights()
print('BUILD: cameras')
build_cameras()

# stats
n_obj = len(bpy.data.objects)
tri = 0
dg = bpy.context.evaluated_depsgraph_get()
for ob in bpy.data.objects:
    if ob.type == 'MESH':
        try:
            tri += len(ob.evaluated_get(dg).data.loop_triangles) or len(ob.data.polygons) * 2
        except Exception:
            tri += len(ob.data.polygons) * 2
print('OBJECTS:', n_obj, 'approx tris:', tri)

for c in bpy.data.collections:
    if c.name in ('Lights', 'Cameras'):
        c.hide_render = False

bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print('SAVED', BLEND)
