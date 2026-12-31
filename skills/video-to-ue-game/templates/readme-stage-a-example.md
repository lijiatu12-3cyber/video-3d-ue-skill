# 【示例 · 历史交付】「悦己」阅读室 · 3DGS + 可编辑三维模型交付

> 这是 2026-12 悦己阅读室（T18–T37）的**历史交付 README 示例**，只作「说明文档该写什么」的骨架参考，不是当前 skill 的强制路线：贴图方法现在不设限（程序化/外部素材/训练等按效果选，需注明来源），几何交付仍是可编辑模型；文中旧脚本/路径/9 机位等以当前 `SKILL.md`、`references/01-stage-a-video-to-blender.md` 与 `scripts/stage-a/` 为准。

参考素材：`C:\Users\35904\Videos\微信\微信视频2.mp4`（28.2 秒，1280×720，手持拍摄）
参考方法（抖音视频）：**OOOSplat 生成 3D 高斯泼溅 → Splat-to-Model + Blender 工作流重建 → 可编辑三维模型（模型 + 灯光 + 材质）→ 渲染交付**

---

## 一、交付清单（`deliverables/`）

| 文件 | 说明 |
|---|---|
| `YuejiRoom.blend` | **核心交付**：Blender 4.5 可编辑工程（1057 个对象、62 个材质、30 盏灯、9 个相机、完整灯光/世界设置；贴图已打包，可独立打开、编辑、直接渲染） |
| `YuejiRoom.glb` | 通用交换格式（模型 + 材质 + 贴图 + 相机 + 灯光），可导入 UE / Unity / Three.js 等 |
| `renders/*.png` | 9 张 1920×1080 Cycles 终渲图（160 spp + OIDN 降噪） |
| `renders/_contact_sheet.jpg` | 九机位联系表 |
| `renders/_compare_ref_vs_render.jpg` | 参考视频帧 vs Blender 渲染对照（6 组） |
| `3dgs/yueji_room.ply` | **OOOSplat 3DGS 成果**：707,927 个高斯、SH degree 3、159.3 MB（`final.ply` 原件） |
| `3dgs/gs_stats.txt` / `gs_stats.json` | PLY 头解析与点云统计（splat 数、包围盒、尺度分位、不透明度、超大点比例） |
| `3dgs/ooosplat_gs_preview.png` | OOOSplat 预览页实拍（高斯渲染效果） |
| `3dgs/ooosplat_training.png` | OOOSplat 任务界面截图 |
| `source/` | 全部生成源码（场景脚本、贴图脚本、渲染/导出脚本）与 32 张程序化贴图 |

## 二、场景还原范围（对照参考视频）

- **房间结构**：约 3.6 m 宽 × 6.4 m 长 × 2.72 m 高的长方体阅读室；白墙、白色平顶（嵌入式筒灯 5 + 2 + 走廊 5 + 轨道射灯 3）、暖色木地板；入口端为开放走廊 → 走廊尽头小窗、长凳、盆栽、壁挂层架、矮台；走廊右侧白色房门（门框、门把手、闭门器）、红色消防报警按钮、温控器。
- **左侧「悦己」标语墙**：圆角矩形背光背景墙（青色灯带勾边）、紫色心形「悦」Logo + 立体标语「悦己·悦人·悦事·悦境·悦心」+ 副标语「以静心观己 以悦步寻真」；下方**波浪形白色长凳**（3.6 m 长曲面）与 5 个圆形坐垫（黄、米白、棕、米白、米白）+ 黑色手机。
- **右侧通顶书墙**：14 列 × 6 层橡木书架系统（层板交错、开放格 + 木饰面抽屉箱 + 顶柜 + 阶梯塔柜），约 150 本书（竖排/平叠）、20 件陶瓷器皿、绿植、相框、音响模型、「每一天都值得被爱」小立牌等。
- **窗与绿植**：左端墙大窗（白色窗框 + 中梃 + 窗台）+ 米白纱帘 + 卷帘 + 窗帘盒；窗外为程序化生成的浅色多层建筑与天空；白色暖气片；三组白色种植箱：高约 1.35 m 的室内树（枝干 + 约 280 片掌状叶）、两箱蕨类/阔叶植物、窗台小盆栽。
- **细节**：踢脚线、顶角线、门套、开关面板、消防按钮、书脊文字贴图、Logo 文字等。
- **灯光**：窗外日光（面光 + 低角度太阳）、筒灯、标语墙灯带（青色发光 + 洗墙光）、长凳底灯带、书架补光、走廊补光、入口补光；AgX 色彩管理。

## 三、与参考视频的差异（如实说明）

| 项目 | 参考视频 | 本交付 |
|---|---|---|
| 书的摆放、器皿造型 | 真实物品，细节随机 | 程序化建模 + 贴图，位置按画面还原，形状为风格化近似 |
| 植物形态 | 真实绿植 | 程序化枝叶卡片，密度接近但叶形更规整 |
| 窗外景象 | 实拍校园建筑 | 程序化绘制（同色系教学楼 + 天空） |
| 地板/木纹 | 实拍木饰面 | 程序化木纹贴图（色板取自参考帧，拼缝/色差已按参考柔化） |
| 未入镜区域（入口背后、走廊尽端） | 仅局部入镜 | 按画面可见部分合理补全 |

模型不是对照片的逐像素复刻，而是「结构 / 布局 / 配色 / 材质 / 灯光」对齐参考视频的**可编辑重建**（参考方法中的 agentic 程序化重建路线）；所有几何、贴图、灯光均为可编辑资产，并非从 GS 逐点提取的网格。

## 四、OOOSplat 3DGS（同一素材）

- 输入视频：1280×720 / 29.97 fps / 28.23 s / HEVC；抽帧 339 帧 @ 12 fps。
- 空三：COLMAP（CPU 模式；本机驱动 573.24 < 580，CUDA 版本自动回退）；稀疏点 23,460；几何辅助 MoGe-2 深度/法线（减少悬浮点）。
- 训练：Brush 30,000 步，RTX 5060 Laptop 8GB，质量档「精细」。
- 导出：`final.ply` 707,927 splats / SH degree 3 / 59 属性 / 159.3 MB；均色 sRGB(119,115,107)。
- 训练过程：2026-12-22 21:38 首次启动，22:36 因 GPU 与 Cycles 渲染争抢而中断（24,835 步）；22:45 恢复重训，23:27 会话中断（19,825 步）；**2026-12-24 21:38 重新恢复训练并从 0 完整跑完 30,000 步，22:14:58 完成**，任务状态 `completed`。
- 说明：3DGS（PLY/SPZ/SOG）是渲染表达、没有实体网格，不能直接当碰撞体/可编辑模型；最终可编辑网格来自 Blender 工作流。GS 在本项目中作为**空间/配色/比例对照与展示**（`ooosplat_gs_preview.png` 可见 GS 渲染已还原标语墙、长凳、窗、绿植、书架布局）。

## 五、复现

```powershell
# 1) 生成贴图（numpy + Pillow）
python source/gen_textures.py
# 2) 生成场景（Blender 4.5 LTS）
"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --factory-startup --python source/build_room.py
# 3) 渲染任意机位（Cam_A_Entrance ... Cam_I_ShelfDetail）
"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b yueji_room.blend --python source/render_final.py -- Cam_G_Hero 160
# 4) 导出 GLB
"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b yueji_room.blend --python source/export_glb.py
```

- `source/build_room.py` 依赖 `source/tex/`（脚本默认从当前目录 `tex/` 读取，请从 `source/` 目录运行，或复制 `tex` 到运行目录）。
- 渲染脚本 `render_final.py` 参数：`-- [Cam1,Cam2,...] [spp]`；`render_views.py` 参数：`-- [Cams] <宽> <高> <spp> <输出子目录>`。

## 六、技术指标

- `YuejiRoom.blend` 46.3 MB（贴图打包）；`YuejiRoom.glb` 9.2 MB。
- 场景：1057 对象 / 985 网格 / 54,112 三角面 / 30 盏灯 / 9 个相机 / 62 个材质 / 32 张贴图（全部程序化生成，无外部图片）。
- GLB 重新导入 Blender 验证：1057 对象 / 1018 网格 / 9 相机 / 18 灯光，材质与贴图完整。
- 终渲：1920×1080 / Cycles / 160 spp + 降噪 / CUDA（RTX 5060 Laptop 8GB），单机位约 50–85 秒。
- 3DGS：707,927 splats，SH degree 3，`final.ply` 159.3 MB。
- 拍摄视频：1280×720 / 29.97 fps / 28.23 s / 845 帧 / HEVC。

## 七、质量自检记录

1. **结构核对**：入口全景 / 主视角 / 标语墙 / 书架墙 / 窗景 / 走廊 6 组与参考帧对照（`_compare_ref_vs_render.jpg`）。
2. **渲染核对**：9 机位 960×540 预览 → 修复曝光、木料颜色（sRGB/Non-Color 冲突）、共面黑斑（plinth 与层板 z-fighting）、**地板色差/拼缝过重**、**长凳特写机位（Cam_H）取景裁切**、**走廊偏暗**等问题；Chrome 终图 1080p 全部重新出图。
3. **资产核对**：`.blend` 贴图打包后可独立打开；GLB 重新导入 Blender 验证对象/材质/贴图/相机/灯光数量正常。
4. **3DGS 核对**：`final.ply` 头解析与统计；OOOSplat 预览页截图（`ooosplat_gs_preview.png`）确认布局正确、无明显悬浮点。
5. **重跑记录（2026-12-24）**：12-22 的训练在 19,825/30,000 步被会话中断；本次重启 OOOSplat → `resume_task` → 完整训练 30,000 步 → 导出 `final.ply` → 9 机位 1080p 重渲 → 重新打包 `.blend` / 导出 `.glb` / 汇总交付。
