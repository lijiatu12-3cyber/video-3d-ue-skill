# 阶段 A：视频 → Blender 可编辑 3D 建模

> 输入：一段实拍/参考视频（如 `C:\Users\35904\Videos\微信\微信视频2.mp4`，28.2 秒 1280×720 手持）。
> 输出：可编辑的 Blender 工程 + 交换文件 + 1080p 渲染 + 参考对照 + 说明。
> 参考实现：`scripts/stage-a/`（真实跑通的「悦己阅读室」），成品在 `…\default-workspace\悦己阅读室_3D交付\`。
> 硬规则：**贴图/素材方法不设限（按用户想要的效果选）**——程序化生成是可复现的默认路线，也可用外部图片、训练（如用户同意的 OOOSplat）等并注明来源；**不改源文件**；最终交付必须是可编辑的几何模型（`.blend`/`.glb`），高斯泼溅/点云只作辅助、不能替代它；贴图需打包进交付、可随交付复现。

## 交付验收物（A 的「完成」定义）

```text
<项目>_3D交付\
├── README.md                 # 交付清单 / 还原范围 / 与参考差异 / 复现 / 技术指标 / 自检记录
├── <项目>.blend              # 可编辑工程：贴图已打包（pack_all），可独立打开/渲染
├── <项目>.glb                # 交换格式：模型+材质+贴图+相机+灯光（供 UE / 其他引擎）
├── renders\
│   ├── Cam_*.png             # 6–9 机位 1920×1080 终渲（160 spp + 降噪；参考实现 9 张）
│   ├── _contact_sheet.jpg    # 多机位联系表
│   └── _compare_ref_vs_render.jpg   # 参考视频帧 vs 渲染 对照（6 组）
└── source\                   # 全部生成脚本 + 贴图（参考实现可一键重建）
    ├── gen_textures.py / build_room.py / render_views.py / render_final.py / export_glb.py / pack_save.py
    └── tex\                  # 贴图（参考实现：32 张程序化 PNG；颜色贴图 sRGB，bump 等 Non-Color；外部/训练贴图注明来源）
```

参考指标（悦己阅读室）：1057 对象 / 985 网格 / 54,112 三角面 / 62 材质 / 30 灯 / 9 相机 / 32 贴图；`.blend` 46–48MB、`.glb` 9.2MB；终渲 1920×1080@160spp 单张 50–85 秒（RTX 5060 Laptop 8GB）；预览 960×540@64spp 10–15 秒。

## 流程总览（A0 → A6）

| 步 | 做什么 | 产物 | 验收 |
|---|---|---|---|
| A0 | 环境自检 + 建立工作目录 + 看视频 | `ref_frames\`（抽帧 ≥30 帧）、视频参数 | ffprobe/Blender/字体正常；不看视频不动手；本机路径/版本按实际适配 |
| A1 | 逐帧勘察：空间、元素、尺寸、配色、文字、灯光 | 场景清单（下方模板）+ 色板 | 每个可见元素都有归属（做/近似/不做） |
| A2 | 贴图制作（程序化 / 外部素材 / 训练等，按效果选） | `tex\*.png` + 缩略图拼版 + 来源说明 | 色板/风格接近参考；来源可追溯、随交付可用；sRGB/Non-Color 正确 |
| A3 | 写 `build_room.py`：壳/家具/软装/绿植/文字/灯光/相机 | `*.blend`（约 20–40 秒构建） | 渲染预览里结构/比例/布局对 |
| A4 | 灯光、色彩管理、相机、渲染参数 | 预览图 | 不爆不灰、木色对、构图对 |
| A5 | 渲染 → 看图 → 对照参考 → 修 → 重渲（3–5 轮） | 逐轮修复记录 | 曝光/共面/色偏/取景/走廊/文字逐项过 |
| A6 | 最终 1080p 渲染 + 打包 + GLB + 校验 + README + 对照图 | 上节验收物 | 见「交付前检查清单」 |

---

## A0 环境自检与工作目录

```powershell
$WS = 'C:\Users\35904\Documents\deepseek-harness\default-workspace\<项目>_work'   # 新目录，不碰源素材
New-Item -ItemType Directory -Force -Path $WS,"$WS\ref_frames","$WS\renders","$WS\tex" | Out-Null
# 视频信息（分辨率/时长/帧率/编码）
& 'C:\Program Files\OOOSplat\engines\ffmpeg\ffprobe.exe' -v error -show_entries format=duration,size -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames -of default=noprint_wrappers=1 '<视频>'
# 抽帧到 ref_frames\f_001.jpg ...（2 fps 起读懂；28 秒 ≈ 56 帧；短片段把 fps 调高，保证至少 30 帧）
& 'C:\Program Files\OOOSplat\engines\ffmpeg\ffmpeg.exe' -y -v error -i '<视频>' -vf "fps=2,scale=1280:-1" -q:v 2 "$WS\ref_frames\f_%03d.jpg"
```

- 抽帧后**必须逐张看**（`read_image`）；至少看：开头、每个转角、每面墙、细节特写、结尾。参考帧是后续所有「像不像」的判据。抽帧总数最低 30 帧、无上限；视频不足 30 帧时先用现有帧并如实说明。
- 参考链接（抖音等）打不开/拿不到原片属于需求模糊：先向用户确认或要可用来源；用户确认无法提供后，再以手头视频帧为准，不猜原片内容，并把参考来源与缺失写进 README。
- 不在 WSL 里跑图形/建模（旧教训：Vulkan/dzn 窗口渲染失败）；用 Windows 原生 Blender + Cycles CUDA。

## A1 逐帧勘察：场景清单模板

边看边填（悦己阅读室示例已填，供照抄结构）：

```markdown
## 空间
- 类型：室内阅读/活动室；入口端开放走廊
- 主房间：约 3.6m 宽 × 6.4m 长 × 2.72m 高；走廊 Y -2.6..0.4（总深 9.95m）
- 墙：白漆（暖白）；顶：白色平顶 + 嵌入式筒灯（5+2+走廊 5+轨道射灯 3）；地：暖橡木地板 8 行×2 列长板
- 门：走廊右侧白门（门框/把手/闭门器）+ 红色消防按钮 + 温控器；走廊尽头小窗+长凳+盆栽+壁挂层架
## 元素清单（做 / 近似 / 不做）
- 左墙「悦己」标语墙：圆角矩形背光面板（青色灯带勾边）+ 紫色心形「悦」Logo + 3D 字「悦己·悦人·悦事·悦境·悦心」+ 副标「以静心观己 以悦步寻真」→ 做（PIL 贴图 + Blender 立体挤出）
- 波浪白长凳（3.6m 曲面）+ 5 个圆坐垫（黄/米白/棕/米白/米白）+ 黑色手机 → 做（曲面轮廓挤出 / 车削）
- 右墙通顶书墙：14 列×6 层橡木书架（层板交错、开放格+木饰面抽屉箱+顶柜+阶梯塔柜）→ 做（参数化格架）
- 书约 150 本（竖排/平叠，书脊贴图 20 种）、陶瓷器皿 ~20、绿植、相框、音响、小立牌「每一天都值得被爱」→ 做
- 窗：白色窗框+中梃+窗台 + 米白纱帘 + 卷帘 + 窗帘盒 + 窗外程序化建筑天空 + 白暖气片 → 做
- 三组白色种植箱：1.35m 室内树（枝干+~280 掌状叶）、两箱蕨/阔叶、窗台小盆栽 → 做
- 细节：踢脚线、顶角线、门套、开关面板、消防按钮、书脊字、Logo 字 → 做
- 未入镜区域（入口背后、走廊尽端）：按可见部分合理补全 → 做并写进 README 差异
## 配色（从参考帧采样，PIL 取 3×3 区域中位色）
- 墙 #F2EDE4 / 橡木 #C8A878 / 地板 #B98A57 / 标语紫 #5B3F7A / 灯带青 #7FE0F5 / 坐垫：黄 #E3B23C、棕 #8B5A2B、米 #E8DCC2…
## 文字/Logo（要照抄的字，逐字核对）
- 「悦己·悦人·悦事·悦境·悦心」；「以静心观己 以悦步寻真」；立牌「每一天都值得被爱」；书脊/「悦读时光」等
## 灯光
- 窗外日光（面光+低角度太阳）；嵌入式筒灯；轨道射灯 3 盏；标语墙灯带（洗墙+轮廓）；长凳底灯带；书架补光；走廊补光；入口补光
```

尺寸估计方法（没有标尺时）：门高 2.0–2.1m、门宽 0.85–0.95m、长凳坐高 42cm、书架层板间距 28–36cm、书高 17–25cm、窗台高 ~0.9m、室内吊顶 2.6–2.8m。用相邻两元素做比例尺，不要凭感觉写尺寸。配色采样可用：

```python
from PIL import Image
im = Image.open('ref_frames/f_030.jpg').convert('RGB')
im.crop((x-3, y-3, x+3, y+3)).resize((1,1)).getpixel((0,0))   # 坐标按 1280×720 帧
```

## A2 贴图制作（参考实现：程序化 `gen_textures.py`）

> 方法不设限、以达到用户想要的效果为准：脚本程序化（可复现、默认路线）、外部图片素材、AI/参考图加工、训练模型（如 OOOSplat 训练贴图，需用户同意）都可以。无论哪种，贴图要随交付可用，并注明来源/生成方式；外部素材不能替代可编辑几何。下面以参考实现的程序化路线为例。

参考实现 15.8KB，**纯 numpy + Pillow**，运行约 5–10 秒，输出 32 张 PNG 到 `tex\`：

| 贴图 | 尺寸 | 做法要点 |
|---|---|---|
| `floor_wood.png` | 2048² | 8 行×2 列长板；每块板：基色 + 竖向木纹（正弦+噪声）+ 每块板明度/色相微差 + 拼缝深线（对比别太强，参考是浅橡木长板） |
| `oak.png` | 1024² | 橡木饰面：基色(206,166,116) 附近 + 竖向细纹 + 少量节疤斑点；**必须 sRGB** |
| `wall.png` | 1024² | 墙漆：暖白 + 极低对比云状噪声（rolled paint） |
| `fabric_weave.png` | 512² | 纱帘布纹：细横竖织纹 + 波纹 |
| `book_00..19.png` | 小 | 书脊：底色板（绿/蓝/米/红/紫…）+ 竖排中文小字（如「悦读时光」「光心灵之」）+ 色条/小方块；**文字必须真写** |
| `leaf_cluster.png` / `leaf_single.png` / `leaf_fern.png` | 小 RGBA | 掌状叶（7 裂）/单叶/蕨叶：极坐标画叶形 + 叶脉；带 alpha |
| `outside.png` | 小 | 窗外：渐变天空 + 浅色多层教学楼 + 树丛（程序化，和参考同色系） |
| `logo.png` | 小 RGBA | 紫色心形 + 白字「悦」（PIL 画心形/斜切形状 + 字体 `msyhbd.ttc`） |
| `sign_reading.png` | 小 | 小立牌「每一天都值得被爱」（米底 + 深色小字 + 木框） |

规则：
- 颜色贴图 → `load_img(path, srgb=True)`（Blender 里 `colorspace_settings.name='sRGB'`）；bump/roughness/normal 类 → Non-Color。**木色发灰发粉几乎都是这里错**。
- 生成后必看：用 PIL 拼一张 `tex_sheet.jpg` 目检（色板、文字是否写对、书脊是否像个书）。
- 文字：字体用 `C:\Windows\Fonts\msyh.ttc`（常规）/`msyhbd.ttc`（粗）/`simhei.ttf`；字号按贴图像素调；别用系统没有的字体，别让文字出框。
- 所有随机用固定 seed；重跑结果一致。改色板/文字后重跑 `gen_textures.py` 再进 Blender。
- 外部/训练贴图：在 `source\` 或 README 记录来源、许可与处理步骤；保证交付目录内能找到原图/脚本，不依赖会话内临时文件。

## A3 场景脚本（`build_room.py`，参考 70KB / ~2,800 行）

结构照参考实现来写（新场景以它为骨架改，不要从零造轮子）：

1. **常量与设置（文件头）**：`METRIC`、`OUT_DIR`（=`tex` 所在目录）、`BLEND` 保存路径；Cycles：`scene.render.engine='CYCLES'`、`scene.cycles.samples=256`、`use_denoising=True`、`denoiser='OPENIMAGEDENOISE'`、`max_bounces=8 / diffuse 4 / glossy 4 / transmission 6 / transparent 12`、`render.resolution 1280×720`、`preferences.addon... compute_device_type='CUDA'`；色彩管理 `view_transform='AgX'`、`look='AgX - Medium High Contrast'`、`exposure=-1.92`（可先 -1.6 起，看预览调）。
2. **集合划分**：`new_coll(name)` 建 Collection；建议：`Architecture`（墙/地/顶/门窗/走廊）、`Furniture`（书架/长凳/花箱/暖气）、`Decor`（坐垫/书/器皿/相框/小物）、`Plants`（树/蕨/草）、`Lights`、`Cameras`。**UE 阶段会按对象/材质/标签筛选，命名要能批量认出来**（见下）。
3. **材质工厂**（参考函数：`hexc`、`load_img`、`pbr`、`tex_pbr`、`emit_mat`、`alpha_mat`、`translucent_mat`）：
   - `pbr(name, base, rough, metal=0, coat=0)`：纯色/金属/清漆（木饰面用 `tex_pbr` 贴图 + tint）；`coat` 用于木饰面/地板清漆感。
   - `tex_pbr(name, img, tint=(1,1,1), rough=0.6, coat=0, bump=0…)`：`Mix`（Multiply，tint）+ `Image Texture(sRGB)` → Base Color；可接 `Bump`（Noise 或贴图灰度）做木纹/布纹凹凸。
   - `emit_mat(name, color, strength)`：自发光（灯带、灯罩）。
   - `alpha_mat`：叶/纱帘/窗帘（`Alpha` 接贴图 alpha，`blend_method` 按 Blender 4.5：`surface_render_method='DITHERED'`/`blend_method` 兼容写；背面剔除按需）。
   - `translucent_mat`：玻璃（`Transmission Weight` 0.9、`Roughness` 0.02、`IOR` 1.45、alpha 0.06–0.12）。
4. **几何工厂**：
   - `box(name, center, size, mat, coll, uv_scale=1.0, bevel=0.0)`：立方体 + 尺寸缩放 + 倒角修改器（小物件 0.003–0.006）；UV 按世界方向平面投影（`uv_planar`）——**同一个橡木贴图在任意盒子上都不拉伸**；
   - `plane`（地毯/玻璃/贴图面板）、`rounded_rect_pts`/`prism_yz`（圆角面板/灯带/长凳曲面轮廓挤出）、`ring_yz`（圆角边框）、`tube`（枝干/曲线管）、`lathe`（车削：坐垫/花瓶/圆罐/灯罩）、`cyl`（筒灯/灯带截面/柱子）、`leaf_card`（叶片卡片：平面 + alpha 贴图 + 随机旋转/弯曲）、`text_3d`（Blender `FONT` 曲线 + extrude/bevel → 转 mesh：标语、副标、Logo 字）。
   - 文字做法（参考）：`font = bpy.data.fonts.load('C:/Windows/Fonts/msyhbd.ttc')`；curve `extrude=0.012`、`bevel_depth=0.0015`、`align_x='CENTER'`；`bpy.data.meshes.new_from_object`（或 convert）→ 设置材质 `M_PurpleText`（金属 0.75 / 粗糙 0.3），放在面板表面 x≈-1.74（面板前 -1.758）——**字要真的在面板前面 ≥2–3cm**，别贴死、别被墙挡。
5. **构建函数**：按清单分块：`build_shell`（地板/墙/天花板/踢脚线/顶角线）、`build_window`（窗框/玻璃/中梃/窗台/暖气/窗帘/窗帘盒/窗外贴图面/卷帘）、`build_planter_plants`/`build_potted_small`/`build_plant_tree`（树干+枝+掌状叶~280）/`build_grass_tuft`/`build_fern`、`build_bench_slogan`（长凳曲面：轮廓点→挤出；坐垫：lathe/圆柱圆角；面板+灯带+Logo+3D 字）、`build_bookshelf`（参数化 14 列×6 层：层板、竖隔板、木饰面抽屉箱、顶柜、阶梯塔柜、背板）、`add_book`/`book_row`/`book_stack`、`build_branch_decor`（斜枝摆件）、`build_door_corridor`（门框/门板/把手/消防按钮/温控器/壁挂层架/走廊矮台/盆栽/走廊窗）、`build_lights`、`build_cameras`。
6. **命名规范**（为 UE 阶段铺路）：语义前缀 + 英文驼峰/下划线，如 `Wall_*`、`Floor_Wood`、`Ceiling`、`SloganPanel`、`SloganText`、`SloganSubText`、`Logo`、`Bench_*`、`Cushion_Yellow`…、`Cushion_Brown`（**可交互物单独前缀，导出时排除**）、`Shelf_*`、`Book_*`、`Plant_*`、`Leaf_*`、`Glow_*`、`Corridor_*`、`Door_*`、`Cam_A_Entrance`…；对象加自定义属性可选（如 `root["interact"]="cushion"`）。灯光命名 `Key_Window`、`Sun_Outside`、`Spot_*`、`Glow_*`、`TrackSpot_*`、`Fill_*`、`Shelf_Accent`。
7. **随机确定性**：`random.Random(seed)` / `mathutils.noise`；不要用全局 `random` 影响可复现性。
8. **main**：清空场景 → 建集合 → 材质 → 各 build_* → 灯光/世界/相机 → 选中视角设置 → `bpy.ops.wm.save_as_mainfile(filepath=BLEND)` → 打印统计（对象数/三角面/材质数/灯数/相机数）。
9. **依赖**：`build_room.py` 从当前目录或 `OUT_DIR` 读 `tex\`；运行前先 `gen_textures.py`（或备好贴图）。用 `-b --factory-startup --python build_room.py` 运行；参考环境为 Blender 4.5.10，本机版本不同时按现有版本迁移（`Principled BSDF` 输入名等 API 差异自行兼容）并在 README 写明。

## A4 灯光、色彩管理、相机、渲染

**世界**：`World` 背景灰/暖白、`Strength` 0.35（低，别抢室内灯）。

**灯（参考真实数值，可 ±50% 起调）**：
- `Key_Window` AREA（窗外侧，0,L-0.1,1.78）：功率 200–240W，尺寸约 1.8×1.5，温度偏冷白（6500K），朝室内打。
- `Sun_Outside` SUN：强度 1.4，角度 3°，暖白；从窗外斜射（别穿墙）。
- 筒灯：每盏 `SPOT`/`AREA` 12–14W，`spot_size` ~70°，色温 3800K；沿主房间 5+2、走廊 5 布置，位置 z=2.58–2.6。
- 轨道射灯：3 盏 6W SPOT，打在标语墙/长凳方向。
- `Glow_PanelWash` / `Glow_PanelEdge`：AREA 6–7W，青白色，贴面板背/上方做洗墙与勾边；`Glow_Bench` 3W 长凳底灯带。
- `Shelf_Accent` 7W 书架补光、`Fill_Entrance` 8W 入口补光、走廊 `Spot_Corr_*` 9W×5。
- 灯带本体：细条 `emit_mat` 小圆柱/盒（`Glow_*`），材质发光强度按出图调（不易过曝）。
- **总原则**：先全部减半再逐盏加，宁暗勿爆；墙不能超过 250（AgX 下 sRGB 读值），木色要有层次。

**色彩管理**：`AgX` + `AgX - Medium High Contrast` + `exposure` 实测 -1.68 ～ -1.92（参考最终 -1.92）；`renderer.tone_mapping` 无。**曝光是全局最省事的调法**；木色/墙色不对先查贴图 sRGB 与 tint，再调曝光。

**相机**（参考 9 机位，focal lens 17–35mm，对应 36mm 传感器；全部 `track_to` 或直接算 look-at 旋转；新场景按参考帧构图设计 6–9 个）：

| 机位 | 位置 | 目标 | 焦距 | 用途 |
|---|---|---|---|---|
| Cam_A_Entrance | (0.22, 0.95, 1.42) | (0.05, 5.0, 1.12) | 19 | 入口全景（对标参考 f_004） |
| Cam_B_Slogan | (1.05, 3.60, 1.34) | (-1.8, 4.16, 1.26) | 19 | 标语墙+长凳（f_030） |
| Cam_C_Shelf | (-0.55, 4.55, 1.32) | (1.75, 3.55, 1.35) | 19 | 书架墙（f_042） |
| Cam_D_Corridor | (0.95, 2.05, 1.42) | (-0.55, -1.6, 1.10) | 19 | 回望走廊+门（f_046） |
| Cam_E_Corner | (-1.05, 2.45, 1.52) | (0.9, 5.35, 1.15) | 17 | 角落全景 |
| Cam_F_Window | (0.25, 3.30, 1.45) | (0.15, 6.4, 1.30) | 20 | 窗与绿植（f_008） |
| Cam_G_Hero | (0.95, 1.05, 1.55) | (-0.2, 4.6, 1.15) | 18 | 主视角 Hero（f_001） |
| Cam_H_BenchDetail | (0.45, 2.35, 1.26) | (-1.62, 3.95, 1.24) | 21.5 | 长凳/标语特写 |
| Cam_I_ShelfDetail | (-0.40, 3.95, 1.35) | (1.80, 4.55, 1.35) | 35 | 书架细节 |

**渲染脚本**：`render_views.py -- [Cams] <w> <h> <spp> <outdir>`（预览：960×540@64spp，10–15s/张）；`render_final.py -- [Cams] <spp>`（1920×1080@160spp，输出 `renders/final/`，50–85s/张）。相机名逗号分隔；省略 = 全部。

## A5 迭代：看图 → 对照 → 修 → 重渲

每一轮：`render_views` 受影响机位 → `read_image` 看 → 和 `ref_frames` 对应帧并排比 → 改 `build_room.py`/`gen_textures.py` → 重建 → 再渲。**别等全部机位都渲完再改**；每次只动 1–3 个变量。真实踩过并修掉的（详见 `03-pitfalls.md`）：

| 轮 | 症状 | 根因 | 修 |
|---|---|---|---|
| 1 | 画面一片白 | 灯光叠加 + 曝光 0.35 | exposure 逐档降到 -1.68，窗主光 900→240，筒灯 26/34→11/14… |
| 2 | 木饰面发灰/发粉，地板像瓷砖 | 木纹贴图 sRGB 错 + tint 太灰 | `load_img(srgb=True)`、tint 改为 (0.92,0.83,0.68)；木纹对比/明度重生成 |
| 3 | 书架接缝黑方块、书架底部黑条 | plinth 顶面与层板共面 z-fighting；backs 深度 0.33 与层板 0.30 重叠 | plinth 高 0.24（层板在 0.25）；backs 深 0.03、层板深 0.30；错开 ≥2mm |
| 4 | 地板拼缝像瓷砖 | 拼板太小、缝太黑 | 8 行×2 列长板，缝色/明度差减小 |
| 5 | 走廊/门口偏暗、Cam_H 切掉 Logo 顶 | 走廊灯不够；target 低了 | 走廊灯 8→9/110W、走廊补光；Cam_H target z 1.15→1.24 后重渲单张 |
| 6 | 窗外空/太暗 | outside 贴图未生效或曝光 | 确认 `M_Outside` emission 3.1、面朝内、位置在窗外；别在玻璃后叠太多层反射 |

## A6 打包、导出、终渲、交付

```powershell
# 打包贴图（pack_all → 所有 image.filepath 为空）并另存
& 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' -b "$WS\yueji_room.blend" --python "$WS\pack_save.py"
# 校验：packed 数 / 外部依赖数 / 对象/三角面/材质/灯/相机数（可用一个 _chk.py 打印）
# 终渲 6–9 机位（参考 9 个；后台跑，约 8–12 分钟）
& 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' -b "$WS\yueji_room.blend" --python "$WS\render_final.py" -- Cam_A_Entrance,Cam_B_Slogan,Cam_C_Shelf,Cam_D_Corridor,Cam_E_Corner,Cam_F_Window,Cam_G_Hero,Cam_H_BenchDetail,Cam_I_ShelfDetail 160
# 导出 GLB（含相机、灯光、贴图；9.2MB 左右）
& 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' -b "$WS\yueji_room.blend" --python "$WS\export_glb.py"
# 校验 GLB：重新导入空场景，核对对象/网格/材质/贴图/相机/灯数量
```

- `export_glb.py` 用 `bpy.ops.export_scene.gltf(filepath=…, export_format='GLB', export_apply=True, export_cameras=True, export_lights=True, export_yup=True, export_image_format='AUTO', export_materials='EXPORT')`；导出前取消选择隐藏的预览物。注意：**GLB 中灯光数量会少于 Blender（Spot/Area 合并/剔除），对象数不必完全相等**，在 README 里如实写「重导入核对：对象/材质/贴图/相机数量正常」。
- 生成 `_contact_sheet.jpg`（机位宫格 + 中文机位标签）与 `_compare_ref_vs_render.jpg`（参考帧 | 渲染并排，PIL 脚本，见参考成品）。
- 交付前把 `source/` 整理为「脚本 + tex/ + README 复现命令」；README 照 `templates/readme-stage-a-example.md` 写，必须包含：交付清单、还原范围、**与参考的差异（如实）**、复现命令、技术指标、质量自检记录、生成日期。
- 把最终产物复制到干净交付目录 `<项目>_3D交付\`；**源目录保持不动**。

## 交付前检查清单（A）

- [ ] 参考帧逐张看过；清单里每个元素都有「做/近似/不做」的结论，差异写进 README。
- [ ] 文字/Logo 逐字核对（参考帧能读出的字，一个不差；读不清的宁可近似也别乱写）。
- [ ] 比例与尺寸：房间长宽高、门/凳/书架/坐垫/书与参考同量级。
- [ ] 预览 6 机位对照参考 6 组都「结构/配色/光影」对得上；没有明显穿模、浮空、黑块。
- [ ] 曝光不过亮不过暗；木色与参考同色系；灯光有层次（窗主光 + 室内暖灯 + 灯带）。
- [ ] `.blend` 打包后可独立打开；`pack_all` 后无外部图片路径；贴图来源与生成方式写进 README。
- [ ] `.glb` 重新导入核对通过；文件大小合理（个位数到几十 MB）。
- [ ] 6–9 张 1080p 终渲 + 联系表 + 对照图都有；README 如实写差异与自检记录。
- [ ] 交付目录在 workspace 下、路径写进最终回复；源素材与旧版本未被覆盖。

## 参考实现速查（新版场景从哪改起）

- 换场景 → 主要重写 `build_room.py` 的 `build_*` 函数与清单；`gen_textures.py` 改色板/文字/贴图种类；`render_*.py` 只改机位/分辨率/采样；`export_glb.py`/`pack_save.py` 通常不用动。
- 新项目硬编码路径：`OUT_DIR`/`BLEND`/`tex` 路径、相机表、灯光数值；把工作目录放到 `<本机工作区>\<项目>_work\`，别写进旧目录；本机工具路径/版本按实际适配（缺指定版本用现版本迁移并说明）。
- 后接阶段 B 时：确保对象命名可识别（`Cushion_*` 可交互物；`Wall/Floor/Ceiling/Shelf/Bench/Planter/Radiator/Corridor/Door` 等构件的名字和坐标能在 `blender_export_ue2.py` 的 `BOXES` 里对应上）；`yueji_room.blend` 是阶段 B 导出脚本的输入之一（见 `references/02`）。
