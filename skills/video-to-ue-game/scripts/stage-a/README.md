# stage-a 脚本说明（视频 → Blender 可编辑模型）

> 这套脚本是「悦己阅读室」的参考实现，**可改写后复用当模板**：改路径常量 + 改 `build_room.py` 里的几何/材质/相机即可做新场景。参考环境 Blender 4.5；本机版本不同用现有版本迁移并说明。
> 用法：把整个 `stage-a/` 复制到新工作目录 `<工作目录>/blender_room/`，`tex/` 与脚本同级。`gen_textures.py` 是默认的程序化贴图路线；**贴图方法不设限**（程序化/外部素材/训练如用户同意的 OOOSplat 等按效果选，来源与处理写进交付）。

## 文件

| 文件 | 作用 | 要改的路径/常量 |
|---|---|---|
| `gen_textures.py` | 用 numpy+PIL 程序化生成 32 张贴图（地板/木纹/墙/布/书脊×20/窗外/Logo/招牌/叶子×3）到 `tex/`（参考默认路线） | 顶部 `TEX`（默认 `<脚本目录>/tex`，相对，无需改）；**Logo/招牌文字/配色按你的场景改**；换外部/训练贴图时把生成的 PNG 以同名放进 `tex/` 或改 `build_room.py` 的贴图名，并记录来源 |
| `build_room.py` | 程序化搭整个房间：墙/地/顶/窗/帘/暖气/花箱/植物/长凳/坐垫/标语墙/灯带/书架/书/器皿/门/走廊/走道灯/灯带/相机/灯光/世界/渲染设置；保存 `.blend` | 顶部 `TEX`、`BLEND`（默认相对）；**几何/坐标/材质/相机=场景内容，按新视频重写对应段落**；`render` 设置（曝光、分辨率、samples、AgX）按参考调 |
| `render_views.py` | 按机位列表渲预览/终图：`-- Cam_A_Entrance,Cam_B_Slogan 960 540 40 _prev` | 无硬编码，参数化 |
| `render_final.py` | 终渲 1920×1080@160spp 到 `renders/final/`：`-- [机位…] [spp]` | 无硬编码（机位数量 6–9 个，参考 9 个） |
| `export_glb.py` | 导出交换 GLB（含材质/贴图/相机/灯）：`-- [输出.glb]`；不传输出路径时写到 `<场景所在目录>/<场景文件名>.glb` | 输出路径用 `-- <out.glb>` 传，不再硬编码 |
| `pack_save.py` | 打包全部贴图进 `.blend` 并另存（换机可开、不覆盖源文件）：`-- [输出.blend]`；不传时另存为 `<输入>_packed.blend` | 输出路径用 `-- <out.blend>` 传，不再硬编码 |

## 最小运行顺序

```bash
# 用带 numpy+PIL 的 Python 生成贴图
python gen_textures.py
# Blender 4.5（路径按你的机器）
"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --factory-startup --python build_room.py
# 预览迭代（快）
"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b yueji_room.blend --python render_views.py -- Cam_A_Entrance,Cam_B_Slogan,Cam_C_Shelf,Cam_D_Corridor 960 540 64 _prev
# 终渲 6–9 机位（参考 9 个）
"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b yueji_room.blend --python render_final.py -- 160
# 打包 + 导出（推荐显式给输出路径）
"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b yueji_room.blend --python pack_save.py -- "<交付目录>\YuejiRoom.blend"
"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b yueji_room.blend --python export_glb.py -- "<交付目录>\YuejiRoom.glb"
```

## 换新场景的「改名/复用」清单（stage-a）

1. 把 `stage-a/` 复制到 `<工作目录>/blender_room/`，`gen_textures.py` 的贴图名/文字改成新场景的；先跑一次生成 `tex/`。
2. `build_room.py`：
   - 房间尺寸常量 `X0/X1/L/H`（半宽、宽、长、高）；
   - 材质段 `M_*`（墙/地/木/布/灯带/字/玻璃/…）；贴图用 `tex_pbr(...)`；自发光用 `emit_mat(...)`；
   - 各家具段落（窗/帘/花箱/树/植物/长凳/坐垫/标语面板/书架/书/器皿/门/走廊）按新参考改位置/尺寸/材质；
   - 灯光段 `add_light('Key_Window'…)`、`Spot_*`、`Glow_*`、`TrackSpot_*`、`Sun_*`，曝光 `scene.view_settings.exposure`；
   - 相机段 `cam('Cam_<字母>_<用途>', pos, target, lens)`，设计 6–9 个机位（参考 9 个：Hero/入口/角落/长凳/书架/窗/走廊/特写×2）；
   - 对象名保持语义前缀（`Shelf_*`, `Book_*`, `Cushion_*`, `Planter_*`, `Plant_*`, `Wall_*`, `Window*`, `Curtain*`, `Bench*`, `Slogan*`, `Logo_*`, `Text_*`, `LED*`, `Cam_*`, 灯名 `Key_/Sun_/Spot_/Glow_/Fill_/TrackSpot_/Shelf_`）——B 阶段脚本按这些名字筛选。
3. `pack_save.py`/`export_glb.py` 用 `-- <输出路径>` 指定交付位置（缺省不覆盖输入）；`render_final.py` 的相机名按新场景改。
4. 渲染后生成参考对照拼版（README 里的 `_mkcompare.py` 思路），按 `references/01` 的清单自检。

## 说明

- `build_room.py` 是 70KB 的参考实现，不是通用参数化框架——**几何必须按新视频重写**；能直接复用的是：材质/贴图管线、灯光/曝光/AgX/降噪/渲染设置、机位/相机/世界、打包/导出/渲染脚本。
- 参考实现的贴图是程序化生成的（风格化、可控、可复现），与真实照片有差距——写进差异表即可；若用户想要更接近照片的效果，可改用外部素材/AI 加工/训练贴图（如用户同意的 OOOSplat），注明来源并保证随交付可用。
- 首次渲染/改完 `.blend` 后记得 `pack_save.py`，否则交付换机丢贴图。
- 源素材与旧版本 .blend 不要覆盖：`pack_save.py`/`export_glb.py` 默认输出新文件，交付再复制到交付目录。
