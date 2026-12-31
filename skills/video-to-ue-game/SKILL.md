---
name: video-to-ue-game
description: >-
  用参考/实拍视频或 Blender 场景做「视频 → Blender 可编辑 3D 建模 → 导入 Unreal Engine 做可运行第一人称游戏 Demo」两阶段工作流（参考环境 UE 5.9 / Blender 4.5，路径与版本按本机实际适配）。
  阶段 A：视频抽帧与勘察 → 贴图制作（程序化 / 训练 / 图片素材等，按用户想要的效果选）→ Blender 重建可编辑几何/材质/灯光/相机 → Cycles 渲染与参考对照迭代 → 打包 .blend/.glb + 1080p 渲染 + 对照图 + 说明。
  阶段 B：Blender 资产导出 → UE 工程/导入（关 Nanite、材质、灯光、后处理、碰撞）→ C++ 第一人称（WASD+鼠标视角）+ 按需求定义的交互（参考实现：拿起/放下坐垫）+ HUD → 编译运行 → 自动自检与实机截图 → 修复 → 交付工程与说明。
  两阶段各自独立、可单独调用（B 不依赖 A：可输入任意 Blender 场景并按新场景重新勘察定义），也可顺序串成完整成品（T18–T37 真实跑通：悦己阅读室）。适用于用户说「按以前的工作流/视频到建模到导入UE做游戏」「把这段视频做成能玩的第一人称 3D 场景」「把 Blender 模型导入 UE 做 Demo」等。不用于：网页/Three.js 场景、纯文案或只给方案不给成品。高斯泼溅/点云（OOOSplat 等）可作为贴图/素材制作的辅助手段（见硬规则 1），但不能替代最终的可编辑几何模型。
---

# 视频 → Blender → UE 游戏：两阶段工作流

> 来源：2026-12-18 ～ 12-26 的第 18–37 轮真实会话（「悦己阅读室」：一条 28 秒手持视频 → Blender 可编辑房间 → UE 5.9 第一人称「拿起/放下坐垫」Demo）。
> 本文所有命令、数值、坑都来自那几轮真跑通的结果；参考实现源码在 `scripts/`，UE 工程模板在 `templates/`，对话纪要与用户偏好见 `references/00-rounds-18-37-notes.md`。

## 两阶段（分开做，也可串起来）

| 阶段 | 输入 | 核心动作 | 输出（验收物） | 详细文档 |
|---|---|---|---|---|
| **A · 视频 → Blender 建模** | 一段实拍视频（+ 参考链接/参考图）；要还原的房间或场景 | 抽帧（≥30 帧）→ 逐帧看懂场景 → 贴图制作（按效果选方法）→ 建可编辑几何/材质/灯光/相机 → Cycles 渲染 → 对着参考帧迭代 → 打包/导出/终渲 | `*.blend`（贴图打包）、`*.glb`、6–9 张 1080p 渲染、联系表、参考对照图、`README.md`、`source/` 脚本+贴图 | `references/01-stage-a-video-to-blender.md` |
| **B · Blender → UE 可玩 Demo** | 阶段 A 的 `.blend`（默认契约；`.glb` 为交换格式备选；或任意 Blender 场景） | 按新场景重新勘察定义（交互物、碰撞、灯光、出生点、自检）→ 导出 UE 资产（合并 SM、碰撞盒、可交互物）→ UE 工程/导入/关 Nanite/材质/灯光/后处理/碰撞 → C++ 第一人称 + 按需求定义的交互 + HUD → 编译 → 运行自检+截图 → 修 → 交付 | UE 工程（`uproject` + 可玩关卡）、`运行_*.bat`、自检日志、实机截图+全览拼版、`README_交付说明.md`、源码与脚本 | `references/02-stage-b-blender-to-ue.md` |

- 只要「视频 → 3D 模型」→ 只执行 **A**，按 A 的验收清单收尾。
- 只要「这个 `.blend`/`.glb` → UE 可玩 Demo」→ 只执行 **B**，从 `references/02` 开始。
- **B 可以脱离 A 单独调用**：没有阶段 A 的导出物时，B 先自行勘察输入的 Blender 场景（几何范围、可走/不可走、碰撞盒、材质、灯光、相机、交互物、自检用点），按新场景重新定义功能与参数；不要假设它是悦己阅读室。
- 完整成品（「按以前的工作流做游戏」）→ **A 验收通过后再做 B**；B 不回头改 A 的 `.blend` 源文件（只读打开、另存/导出到新目录）。
- 两阶段唯一契约：B 默认以只读方式直接打开 A 的 `.blend` 做资产导出（`blender_export_ue2.py`）；A 的 `.glb` 与参考渲染图（`renders/final/`）作为交换格式/画面参照。A 交付后源文件冻结。

## 项目参数（每个新任务先确认；有歧义先问）

- **两阶段都按新场景定义自己的参数**：A 的视频、房间、机位、贴图、灯光按参考视频/新需求重新勘察；B 的交互物、碰撞盒、灯光、出生点、自检坐标与判据按新场景重新定义。参考实现里的悦己数值只是示例，不是通用默认。
- **交互物不预设**：skill 不把「坐垫」写死为交互物。用户指定什么就做什么（例如可拿起/放下的小物、门/开关、座位、可点击的“超链接”式交互等，规则按用户要求定）；用户没说时先问用户：要哪种交互物、放在哪、怎么交互。悦己的「6 只坐垫、拿起/放下」只是参考实现。
- **玩法范围固定**：默认每个项目做「WASD + 鼠标视角 + 碰撞 + 按需求定义的交互 + 中文 HUD」，不做跳跃、背包、投掷、合成、音效，不打包 exe；除非用户明确要求扩展。
- **验收口径**：A 终渲 6–9 张（1080p，按场景复杂度设计机位）；B 自检按新场景重写（等价的 STEP、`autotest.log` + 6 张游戏内截图 + 正常启动实机验证）；帧率只记录实测值、不设硬性下限，越高越好（参考：1600×900 下 55–135fps）。若某步对当前项目不适用（例如没有坐垫），改为该项目的等价验证并写进 README。
- **需求模糊先问用户**：参考链接打不开、交互物种类/位置/玩法不确定、验收标准拿不准等影响结果的情况，先提问确认；能自行查证的小细节（构图、贴图颜色、6–9 张内的机位数量、视觉取舍）可合理决定并记录进 README。缺路径/授权也要问。
- **路径与版本自适应**：本文路径/版本是本机参考环境；开工时用只读命令探测本机实际安装位置并适配。本机没有适配版本时用现有版本迁移（新版 Blender/UE/Python 的 API 差异自行兼容），并在交付说明写明版本差异。需要新装软件/插件/训练模型前先征得用户同意（见硬规则 8）。

## 硬规则（来自用户偏好与踩坑，必须遵守）

1. **贴图/素材方法不设限（以用户想要的效果为准）**：程序化生成（脚本绘制）、图片素材、AI/参考图加工、OOOSplat 训练等都可以用；用户明确允许用 OOOSplat 软件训练。最终交付的仍然必须是可编辑的 `.blend`/`.glb` 几何与可玩 UE 场景；高斯泼溅/点云（OOOSplat、MipMap、3DGS）只作贴图/材质/外观参考等辅助，不能替代最终的可编辑 3D 模型。参考实现 A 的贴图全部由脚本程序化生成，是可复现的默认路线，但不是唯一路线；外部素材需注明来源。
2. **不改源文件**：原素材、原 `.blend` 只读；所有产出写到新目录/新文件（用户原话：「改动前备份原始成果，不要覆盖源文件」）。
3. **每阶段都要有能跑/能看/能验收的结果**，不要只给方案或教程；每次修改后实际跑一遍（渲染 / 编译 / 运行）并留截图或日志自证。
4. **零基础用户**：用大白话分阶段汇报「做了什么 / 现在能看到什么 / 下一步做什么」；需求模糊先问用户（见「项目参数」），缺路径/授权也问；只有能自行查证的小细节才自行解决并记录；提专业词附一句通俗解释。
5. **自验闭环**：A = 参考帧 vs 渲染逐组对照并修；B = 自动自检（`autotest.log`）+ 真实运行截图 + 对照 Blender 渲染图修。说不通的差异如实写进「已知限制」，不藏。
6. **视觉质量优先**：比例、光照、材质、文字/Logo、构图对齐参考；宁可少做功能也不牺牲画面。逐项核对：曝光、木色/色温、共面 z-fighting、机位裁切、灯带、字是不是真的显示。
7. **交付带说明**：工程路径、运行方式、按键、已实现清单、自检结果、修复记录、已知限制、改哪里、待确认事项——骨架照 `templates/readme-stage-a-example.md` 和 `templates/readme-stage-b-example.md`。
8. **只用本机已有工具链**（见下）；需要新装软件/插件、启用训练前先征得用户同意，不要自作主张装一堆（用户明确反感「你怎么搞了一堆软件」）。文档里的路径/版本按本机实际适配，缺指定版本时用现有版本迁移并说明。

## 开工前 60 秒环境自检（只读，不改任何东西）

> 下表是参考环境的本机快照；实际以只读探测结果为准（路径/版本自适应见「项目参数」）。

```powershell
# Blender
& 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' --version | Select-Object -First 1
# DSH 自带 Python（numpy / Pillow）
& 'D:\dsh\resources\runtime\primary-runtime\dependencies\python\python.exe' -c "import numpy, PIL; print(numpy.__version__, PIL.__version__)"
# Node（跑 UE 侧辅助脚本/自动化时用）
& 'D:/dsh/resources/runtime/primary-runtime/dependencies/node/bin/node.exe' -v
# ffmpeg / ffprobe（抽帧；OOOSplat 自带的即可，本机别的 ffmpeg 同样可用）
& 'C:\Program Files\OOOSplat\engines\ffmpeg\ffmpeg.exe' -version | Select-Object -First 1
# UE 5.9
Test-Path 'D:\ue\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
# 中文字体（画 Logo/标语/HUD 用）
Get-ChildItem 'C:\Windows\Fonts\msyh*.ttc','C:\Windows\Fonts\simhei.ttf' | Select-Object Name
```

| 工具 | 路径 | 用途 |
|---|---|---|
| Blender 4.5.10 LTS | `C:\Program Files\Blender Foundation\Blender 4.5\blender.exe` | 阶段 A 建模/渲染；阶段 B 侧导出 |
| DSH Python 3.13（numpy 2.3 / Pillow 12.3） | `D:\dsh\resources\runtime\primary-runtime\dependencies\python\python.exe` | 贴图、HUD 贴图、图像拼版、校验 |
| ffmpeg / ffprobe | `C:\Program Files\OOOSplat\engines\ffmpeg\` | 抽帧、视频信息 |
| OOOSplat（可选） | `C:\Program Files\OOOSplat\` | 仅在用户同意/需要时用于训练、贴图或外观辅助；其自带 ffmpeg 可直接借用 |
| UE 5.9 | `D:\ue\UE_5.9\Engine\Binaries\Win64\` | 阶段 B 工程/编译/运行（C++ 工程放 `D:\ue\<Project>`） |
| 字体 | `C:\Windows\Fonts\msyh.ttc` / `msyhbd.ttc` / `simhei.ttf` / `simsun.ttc` | 标语、Logo、书本封面、HUD 中文 |

## 目录导航

| 路径 | 内容 | 何时读 |
|---|---|---|
| `references/00-rounds-18-37-notes.md` | 第 18–37 轮对话纪要：用户原话、每轮产出、需求演变、被否定的路线、最终交付 | 第一次用本 skill / 想理解用户偏好 |
| `references/01-stage-a-video-to-blender.md` | 阶段 A 全流程：抽帧→勘察→贴图→建模→灯光渲染→迭代→打包导出→交付；含场景清单模板与质量门槛 | 做「视频 → Blender」时 |
| `references/02-stage-b-blender-to-ue.md` | 阶段 B 全流程：Blender 导出→UE 工程→导入/Nanite/材质/灯光/碰撞→C++ 角色/交互/HUD/自检→编译运行→修复→交付；含改名复用清单 | 做「Blender → UE」时 |
| `references/03-pitfalls.md` | 全部踩坑速查表（症状→根因→修复→验证），两阶段通用 | 画面/运行不对时先查它 |
| `scripts/stage-a/` | 阶段 A 参考实现（真实跑通的悦己阅读室场景）：`gen_textures.py`、`build_room.py`、`render_views.py`、`render_final.py`、`export_glb.py`、`pack_save.py` + `README.md` | 写新场景脚本时当骨架 |
| `scripts/stage-b/` | 阶段 B 参考脚本：`blender_export_ue2.py`、`ue_build.py`、`ue_cushions.py`、`gen_hud.py`、`fix_nanite.py`、`fix_led2.py`、`_run_game.ps1`、`_inspect_map.py`、`inspect_text3.py` + `README.md` | 做 UE 导入/建图/自检时 |
| `templates/ue-project/` | 可直接复制的 UE 5.9 C++ 工程模板（`YuejiRoom.uproject`、`Config/`、`Source/`：第一人称角色、拾取放下、HUD、自检、GameMode 兜底） | 建 UE 工程时（按 `README.md` 改名） |
| `templates/readme-stage-a-example.md` / `readme-stage-b-example.md` | 两次交付的真实 README，当交付说明模板照抄结构 | 写交付说明时 |
| 参考成品（本机） | A：`…\default-workspace\悦己阅读室_3D交付\`；B：`D:\ue\YuejiRoom` + `…\yueji_ue_demo\` | 想看真实成品/截图/日志 |

## 快速命令

**阶段 A（以参考实现为例；新场景请改写 `build_room.py`）**

```powershell
$WS = 'C:\Users\35904\Documents\deepseek-harness\default-workspace\ooosplat_work\blender_room'
# 1) 抽帧：2 fps → ref_frames/f_###.jpg（28 秒视频 ≈ 56 帧）
& 'C:\Program Files\OOOSplat\engines\ffmpeg\ffmpeg.exe' -y -i '<视频>' -vf "fps=2,scale=1280:-1" -q:v 2 "$WS\ref_frames\f_%03d.jpg"
# 2) 程序化贴图（改色板/文字后重跑）
& 'D:\dsh\resources\runtime\primary-runtime\dependencies\python\python.exe' "$WS\gen_textures.py"
# 3) 生成场景（Cycles GPU，保存 .blend；约 20–40 秒）
& 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' -b --factory-startup --python "$WS\build_room.py"
# 4) 预览渲染（960×540 / 64 spp / 10–15 秒一张）
& 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' -b "$WS\yueji_room.blend" --python "$WS\render_views.py" -- Cam_A_Entrance,Cam_G_Hero 960 540 64 _prev
# 5) 终渲（1920×1080 / 160 spp / 50–85 秒一张）→ renders\final\
& 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' -b "$WS\yueji_room.blend" --python "$WS\render_final.py" -- Cam_A_Entrance,Cam_G_Hero 160
# 6) 打包贴图 + 导出 GLB
& 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' -b "$WS\yueji_room.blend" --python "$WS\pack_save.py"
& 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' -b "$WS\yueji_room.blend" --python "$WS\export_glb.py"
```

**阶段 B（以 `D:\ue\YuejiRoom` 为例；新项目替换工程名/地图名）**

```powershell
# 0) 先关掉残留的 UnrealEditor（否则 Live Coding 锁会让编译失败）
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
# 1) 编译 C++ 编辑器模块
& 'D:\ue\UE_5.9\Engine\Build\BatchFiles\Build.bat' YuejiRoomEditor Win64 Development -Project='D:\ue\YuejiRoom\YuejiRoom.uproject' -WaitMutex -FromMsBuild
# 2) Blender 侧导出 UE 资产（SM_YuejiRoom2 / SM_CushionRound / SM_CushionPalette / SM_YuejiCollision / export_info.json）
#    默认输出到脚本目录的上一级 assets_v2；可加 `-- '<输出目录>'` 覆盖
& 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' -b '<yueji_room.blend>' --python '…\yueji_ue_demo\scripts\blender_export_ue2.py'
# 3) UE Python 建关卡（导入 GLB→SM、关 Nanite、灯光、后处理、碰撞体、PlayerStart、保存；不含坐垫）
& 'D:\ue\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'D:\ue\YuejiRoom\YuejiRoom.uproject' -ExecutePythonScript='…\scripts\ue_build.py' -unattended -nosplash -nopause -stdout
# 4) 可交互坐垫（6 只 AYuejiInteractable + 居中原点网格 SM_CushionRound + 坐垫材质对齐）
& 'D:\ue\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'D:\ue\YuejiRoom\YuejiRoom.uproject' -ExecutePythonScript='…\scripts\ue_cushions.py' -unattended -nosplash -nopause -stdout
# 5) 编译 + 运行自动自检（截图在 Saved\SelfTestShots\，结果在 Saved\autotest.log）
& '…\scripts\_run_game.ps1' -Tag st -Wait 28 -Extra '-YuejiSelfTest'
# 6) 日常运行（一键 bat 或命令行）
& 'D:\ue\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe' 'D:\ue\YuejiRoom\YuejiRoom.uproject' /Game/Maps/YuejiRoom -game -windowed -ResX=1600 -ResY=900
```

## 两阶段验收清单（交付前逐条打勾）

**A 阶段**
- [ ] 场景清单逐项落地（按参考视频实际清单调整，不要求照搬悦己清单）：参考如 房间结构 / 墙地面顶 / 门窗与窗帘 / 主要家具与道具 / 绿植 / Logo+标语+副标 / 灯（筒灯、轨道灯、灯带、窗外光） / 走廊与门 / 墙面开关等细节。
- [ ] 贴图来源清晰、文件自包含；`.blend` 的 `pack_all` 后 `bpy.data.images` 里 `filepath == ''`（无外部路径依赖）。程序化、外部素材、训练贴图都要能随交付复现/找到。
- [ ] 预览 → 参考帧逐组对照 → 修过曝光/木色/共面/取景 → 1080p 终渲 6–9 机位 + 联系表 + `_compare_ref_vs_render.jpg`。
- [ ] `.blend`/`.glb` 重新打开/导入核对：对象/材质/贴图/相机/灯光数量；`.glb` 能正常打开。
- [ ] `README.md`：交付清单、还原范围、与参考的差异、复现命令、技术指标、质量自检记录。

**B 阶段**
- [ ] 模型/材质/缩放/朝向与 Blender 一致（bounds 换算核对：`UE = (x*100, -y*100, z*100)`）；无穿模错位。
- [ ] 窗外/灯带/文字/Logo 等细节在实机里真显示（不是「导入成功」就算完）。
- [ ] WASD + 鼠标视角（上下方向对）、Esc 释放鼠标、再点画面恢复；碰撞按新场景碰撞表验证（参考：顶书架/长凳/花箱被挡、不掉出房间、能走到窗边）。
- [ ] 交互按项目定义的规则验证。参考实现（坐垫拿起/放下）：对准任意一只坐垫出现提示、E/左键拿起（缓动+持握位）、再按放下（落地面/台面，非法位置提示）；拿起位置与眼睛看到的那只一致。用户要求其他交互物时按其规则实现并验证。
- [ ] HUD：左上操作说明、准星、提示条、Toast。
- [ ] 自动自检（参考 `-YuejiSelfTest`，新项目按实际参数名重写）全 PASS + 6 张截图 + `autotest.log`；正常启动（不带参数）也实际跑过并截图。
- [ ] `README_交付说明.md`：路径、运行方式、按键、已实现、自检结果、修复记录、已知限制、改哪里、待确认；同步一份到 UE 工程目录。
- [ ] 清理残留进程；源文件未被改动。

## 常见失败速查（高频 20 条；全表见 `references/03-pitfalls.md`）

| 症状 | 根因 | 修 |
|---|---|---|
| 渲染一片白/过曝 | 多盏灯叠加 + AgX 曝光过高 | `scene.view_settings.exposure` 一档一档降（实测 -1.92 起步）；AgX + `Medium High Contrast` |
| 木饰面发灰/发粉、没木纹 | 贴图色彩空间错（颜色贴图应为 sRGB） | `load_img` 传 `srgb=True`；重新生成贴图并核对色板 |
| 书架接缝处黑方块 | 共面（plinth 顶面与层板同高 z-fighting） | 盒子错开 ≥2mm（如 plinth 高 0.24 而非 0.25） |
| 地板像瓷砖/拼缝太重 | 木地板拼板太碎、对比太强 | 8 行 × 2 列长板，降低拼缝对比与明暗差 |
| 特写机位切掉 Logo 顶部 | 构图没留边 | 抬目标点（Cam_H target z 1.15→1.24）并重渲单张 |
| Blender 启动报 `LIBGL_ALWAYS_SOFTWARE` 之类 | WSL/远程无 GPU 窗口渲染（旧教训，别走 WSL） | 用 Windows 原生 Blender + Cycles CUDA；不要折腾 WSL Vulkan |
| UE Python 报 `get_static_mesh` 不存在 | API 名记错 | 用 `load_asset` 查资产；组件用 `set_static_mesh`/`get_editor_property('static_mesh')` |
| `Rotator(0,90,0)` 后角色/灯朝向怪 | UE `Rotator` 位置参数顺序是 `(roll,pitch,yaw)` | 永远用关键字：`unreal.Rotator(pitch=…, yaw=…, roll=…)` |
| 玩家出生直接掉出地图 | 房间 actor 被设成 `BlockAll` 碰撞（胶囊被 hull 推出） | 房间 actor `NoCollision`；碰撞交给专门的 `SM_YuejiCollision` 复杂碰撞 actor |
| 游戏里按 `W` 报 `AxisKey ISAxis1D` ensure | 用 `BindAxisKey` 绑了 W/S/A/D（它们不是 1D 轴键） | WASD 走 `DefaultInput.ini` 的 `AxisMappings` + `BindAxis`；只有 `MouseX/MouseY` 用 `BindAxisKey` |
| 编译报 `Unable to build while Live Coding is active` | 上一次游戏/编辑器进程没关 | 先 `Get-Process UnrealEditor | Stop-Process -Force` 再 Build |
| 墙面 3D 文字只剩碎片/细物丢失 | 导入后 Nanite 仍开启，LOD0 被换成 4k 面兜底网格且薄字不渲染 | `fix_nanite.py`：`nanite_settings.enabled=False` + `SMES.set_nanite_settings` + 保存（4,219 → 92,102 面） |
| 灯带变成暗色线条 | 自发光材质导进来没亮（或强度太低） | 新加 unlit 发光材质（实测 LinearColor (0.42,0.78,1.0)×85 / (0.66,0.89,1.0)×42），赋到对应材质槽并保存 |
| 拿起的坐垫和瞄的那只位置对不上 | 导出可交互物时把世界坐标烘进了节点（轴心不在物体中心） | 可交互物单独导出、轴心=包围盒中心；UE 里 `set_actor_location(中心)` |
| 鼠标视角上下反了 | `OnLookUp` 写成 `Pitch -= V`（UE 里鼠标上移 `MouseY` 为正） | `Pitch += V*sens`，clamp ±78° |
| 视角自己一直转/乱转 | 游戏窗口不在前台、指针不在画面中心导致捕获鼠标产生大 delta | 置顶窗口 + `SetCursorPos(窗口中心)`；或读 `demo_state.txt` 的指针位置再校正 |
| 拿起/放下生硬 | 直接 Teleport | 0.30s/0.26s 缓出 + `sin(pi*a)` 弧线 + 持握时轻微呼吸晃动 |
| 玻璃/窗外景色变黑或反光 | UE 半透明/窗外远景近似问题（曾多次尝试自发光天空/材质均不理想） | 如实写进「已知限制」；不要在这上面无限耗 |
| 自检截图缺前几张/时间错位 | 外部定时截图与游戏内时钟不同步 | 把截图放进游戏内自检：`FScreenshotRequest::RequestScreenshot`；自检里再用 `demo_state.txt` 对时 |
| 交付说明里「导入 20 个网格/103 材质」等概述与最终状态不一致 | 改了关卡没更新文档 | 交付前重新读最终日志与截图，按当前事实改写 README |
| B 单独调用旧脚本报 `SM_YuejiRoom`/`SM_Cushion` 找不到或坐垫材质 MISSING | 文档与脚本曾对不上（旧名/旧目录） | 用已对齐的脚本：`ue_build.py` 导入 `SM_YuejiRoom2`/`SM_CushionRound`/`SM_CushionPalette`/`SM_YuejiCollision`（读取 `assets_v2`）；`ue_cushions.py` 负责居中原点坐垫与 4 种坐垫材质 |

## 交付回复模板（给用户）

> 用大白话、分阶段。例：**阶段 A 完成**：模型可编辑、贴图来源与打包情况说明清楚、6–9 张 1080p 渲染 + 参考对照图（附路径）；差异逐条列（如书/器皿为风格化近似）。**阶段 B 完成**：怎么启动（bat/编辑器 Play）、按键表、按需求实现的交互说明、自检全 PASS 的证据（日志节选 + 6 张截图/拼版）、本轮修了什么（症状→根因→修）、已知限制、待确认。最后一行给主交付路径。

## 真实参考实现索引（本机）

| 阶段 | 路径 | 看什么 |
|---|---|---|
| A | `C:\Users\35904\Documents\deepseek-harness\default-workspace\ooosplat_work\blender_room\` | `build_room.py`、`gen_textures.py`、`renders\final\`、`yueji_room.blend` |
| A 交付 | `…\default-workspace\悦己阅读室_3D交付\` | `README.md`、`YuejiRoom.blend`、`renders\_compare_ref_vs_render.jpg`、`source\` |
| B 工程 | `D:\ue\YuejiRoom\` | `Source\YuejiRoom\Yueji*.cpp/.h`、`Config\`、`运行_YuejiRoom.bat`、`README_交付说明.md` |
| B 素材/日志/截图 | `…\default-workspace\yueji_ue_demo\` | `scripts\`、`shots\selftest\`、`交付截图\`、`logs\` |
| 对话原文 | `C:\Users\35904\.dsh\sessions\--C-Users-35904-Documents-deepseek-harness-default-workspace--\session-cd52ab1c-…\session.v4.jsonl.zstd` | 11.5MB zstd（Node 24 `zlib.zstdDecompressSync` 解压）；用 `_skill_work/extract_turns.cjs` 按 `turn` 切分（原分析产物在 `…\default-workspace\_skill_work\`） |
