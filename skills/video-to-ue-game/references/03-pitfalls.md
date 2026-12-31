# 踩坑速查表（A 阶段 + B 阶段 + 流程）

> 用法：画面/渲染不对先查 A 表；UE 里报错/不对查 B 表；流程/沟通查 C 表。每条都来自真实会话（第 18–37 轮）。
> 格式：症状 → 根因 → 修复 → 怎么验证。
> 本表是悦己参考实现的踩坑记录；条目里涉及的场景名/资产名/路径/数值是参考值，新项目按本机实际与项目参数适配。与最新规则（贴图方法不设限、B 可独立、需求模糊先问、交互物不预设等，见 SKILL.md「项目参数」）冲突的旧表述以 SKILL.md 为准。

## A · 视频 → Blender 渲染与建模

| # | 症状 | 根因 | 修复 | 验证 |
|---|---|---|---|---|
| A1 | 整张图一片白/爆亮，木色发白 | 灯太多太亮 + 曝光没降；AgX 下仍溢出 | `scene.view_settings.exposure` 逐档降（0.35 → -0.6 → -1.2 → -1.68 → -1.80 → -1.92）；窗主光 900→240W、筒灯 26/34→11/14W、世界 0.35；「宁暗勿爆」 | 预览图墙/木有层次，参考对照同明暗 |
| A2 | 木饰面发灰、发粉，没木纹 | 贴图色彩空间错（木纹图被当 Non-Color/或反之）+ tint 太灰 | `load_img(path, srgb=True)`；tint 改暖 (0.92,0.83,0.68)；重生成木纹 | 木色对参考；`tex_sheet` 目检 |
| A3 | 书架层板接缝处出现黑方块/黑条；书架底部黑带 | 共面 z-fighting：plinth 顶面 = 层板底面同高；backs 与层板/侧板重叠 | 错开 ≥2mm：plinth 高 0.24（层板在 0.25）；backs 深 0.03；层板厚 0.03；重渲无黑块 | 裁剪放大查黑块消失 |
| A4 | 地板像瓷砖/拼缝太黑太重 | 拼板太碎（短条多）、缝对比高、明暗差大 | 8 行 × 2 列长板；缝色与基色差缩小；每板明度差 ±4%；重生成 | 对照参考的浅橡木长板 |
| A5 | 特写机位把 Logo 顶裁掉 / 构图偏 | 相机 target 太低/太近 | 抬 target（Cam_H z 1.15→1.24）；重渲单张（`render_final.py -- Cam_H_BenchDetail 160`） | 看整图 |
| A6 | 走廊/门口一片灰暗、没亮度 | 走廊灯少/强度低；走廊补光没开 | 走廊灯 8→9W、补光 110W；`Spot_Corr_*` 增加；重渲 Cam_D | 对照参考走廊亮部 |
| A7 | 窗外白茫茫一片 / 全黑 | outside 贴图面朝错/位置错/自发光不够；或玻璃层反射盖住 | 面在窗外 2–3m、法线朝室内、emission 3.1；玻璃半透明；重渲 Cam_A/F | 窗里看到楼+天空且不过曝 |
| A8 | 灯光“墙上有光斑/高光点”或“房间像摄影棚” | 点光太多/太大/太靠墙；光照层次不对 | 减少补光、加大衰减半径、降低强度；以窗主光 + 少量筒灯 + 灯带为主 | 预览对照参考明暗关系 |
| A9 | 3D 字/Logo 在 Blender 里好、在 UE 里不见 | 见 B6；A 阶段本身在 Blender 渲染里正常即可 | 阶段 A 导出时保留文字材质槽，别合并进墙 | B 阶段用 `fix_nanite.py` 验证 |
| A10 | `.blend` 换电脑打不开/贴图丢 | 贴图没打包（外部路径） | `pack_save.py`：`bpy.ops.file.pack_all()` + 保存；校验 `image.packed_file`/`filepath==''` | `_chk_pack.py` 打印 packed 31 / external 0 |
| A11 | GLB 导入别的软件材质/灯不对 | 没导相机灯/贴图未嵌/材质节点不兼容 | `export_glb.py`：AUTO 贴图、`export_materials='EXPORT'`、`export_lights=True, export_cameras=True`；GLB 重新导入核对 | 重导入对象/材质/贴图数量 |
| A12 | 渲染太慢 / 想快看 | 直接 1080p@160spp | 预览 960×540@64spp（10–15s）；只重渲受影响机位；终渲再 1080p@160spp | 时间日志 |
| A13 | 渲染一跑 GPU 爆/卡 | 场景里灯全开投影 + 高采样 | 关小灯投影（只窗光/太阳）、bounces 适中、OIDN 降噪 | 单张 50–85s 可接受 |

## B · UE 导入 / 建图 / 运行 / 交互

| # | 症状 | 根因 | 修复 | 验证 |
|---|---|---|---|---|
| B1 | 编辑期/运行期报 `get_static_mesh` 之类 API 不存在 | Python 编辑器 API 名记错 | 用 `EAL.load_asset` 找资产；`comp.get_editor_property('static_mesh')` / `comp.set_static_mesh(m)`；打印 `dir()` 或查 `unreal` 模块 | 脚本 `-stdout` 输出 |
| B2 | 灯/角色转向怪，`Rotator(0,90,0)` 效果不对 | `unreal.Rotator` 位置参数顺序是 `(roll, pitch, yaw)` | 永远用关键字：`unreal.Rotator(pitch=-35, yaw=90, roll=0)` | 看灯/相机/角色朝向；`demo_state` yaw |
| B3 | 进游戏直接掉出地图 / 被弹飞 | 房间 actor 被设成 `BlockAll`（hull 碰撞把胶囊挤出去）；或没碰撞网格 | 房间 actor：`NoCollision` profile + `NO_COLLISION`；碰撞交给 `SM_YuejiCollision` 的 BlockAll 复杂碰撞 actor；GameMode `EnsureWorld` 兜底 | 自检 STEP1/7 位置、`demo_state` z 稳定 86 左右 |
| B4 | 按 W 报 `ensure AxisKey.IsAxis1D()` / WASD 不生效 | `BindAxisKey(EKeys::W)` 绑了非 1D 轴键 | WASD 走 `DefaultInput.ini` 的 `AxisMappings` + `BindAxis("YuejiForward"/"YuejiRight")`；`BindAxisKey` 只给 MouseX/MouseY | 无 ensure；自检 STEP1 位移>150cm |
| B5 | 编译报 `Unable to build while Live Coding is active` | 上轮游戏/编辑器进程未退出 | 先 `Get-Process UnrealEditor | Stop-Process -Force`，等 1–2s 再 Build | 编译通过 |
| B6 | 墙面 3D 文字只剩几块紫色碎片；细枝/透明物丢失 | 导入的 SM **Nanite 仍启用**：LOD0 被替换为 4,219 面兜底网格，薄字不渲染 | `fix_nanite.py`：`ns.enabled=False` + `SMES.set_nanite_settings(sm,ns,True)` + `save_loaded_asset`（→92,102 面/84,773 顶点）；之后重跑自检 | 01_start/06_end 截图里标语完整 |
| B7 | 灯带（面板轮廓/长凳下沿）是一条暗线 | 自发光材质导入后发光弱/被自动曝光压暗 | 新建 unlit 发光材质 `M_LEDGlowEm`(0.42,0.78,1.0)×85、`M_LEDSoftEm`(0.66,0.89,1.0)×42 → 赋材质槽 13/14；`fix_led2.py` 改 MaterialExpressionConstant | 06_end 截图青蓝灯带 |
| B8 | 画面整体过曝/过暖/发灰 | 灯叠加 + 自动曝光 bias 不合适；Lumen/TSR 组合 | PPV：`auto_exposure_min/max 1.0/5.0`、`bias -2.05`（更暗就 -2.4）；筒灯 150W、SkyLight 0.6；`r.Shadow.Virtual.Enable=0`；逐档调 + 实机截图 | 实机截图对照 Blender 渲染 |
| B9 | 窗外黑 / 玻璃反光 | UE 半透明/天空近似问题；试过自发光天空面片、材质重建、贴图重导都仍暗 | **记录为已知限制**（最多试 2–3 轮就收手） | 写进 README 已知限制 |
| B10 | 鼠标上下视角反了 | UE 里鼠标上移 `MouseY` 为正，代码写了 `Pitch -= V` | `OnLookUp` → `Pitch += V*0.18`，clamp ±78°；注释写清方向 | 手动上下移动；自检 pitch 变化 |
| B11 | 视角自己一直转 / 乱转 | 游戏窗口没在前台 + 指针不在中心 → 鼠标捕获产生大 delta | 外部脚本把窗口置顶（`SetWindowPos TOPMOST`）并把光标移到窗口中心；`SetWindowFocus`；截图用游戏内 `FScreenshotRequest` | `demo_state` 的 yaw/pitch 稳定 |
| B12 | 只能拿起一只坐垫；拿起的坐垫位置/朝向和眼睛看到的不符 | 只有 1 只 `AYuejiInteractable`，其余是静态 mesh；旧 `SM_Cushion` 网格把世界坐标烘进节点（轴心不在中心） | 6 只全生成 `AYuejiInteractable`；单独导出居中原点的 `SM_CushionRound.glb`；持握位姿改成相对相机 (`kHeldOffset`, `kHeldPitchRel` 等)；`ue_cushions.py` 逐只 `set_material` | 自检 STEP4/5/6；03/04 截图 |
| B13 | 拿起/放下生硬/瞬移 | 直接 `SetActorLocation` | 缓动 `E=1-(1-A)^3` + `sin(πA)` 弧线 + Slerp；持握呼吸晃动；`kPickAnimDur=0.30 / kDropAnimDur=0.26` | 03/04 截图 + 手测 |
| B14 | 放下能放进书架/悬空/穿进家具 | 落点没检测表面与重叠 | 从 z=185 向下线追踪，`ImpactNormal.Z<0.6` 拒绝；`OverlapBlockingTestByChannel(ECC_Pawn, Box(18,18,4.2))` 拒绝；Reach 递减 95/80/65/55；失败 toast | 自检 STEP6 落点 `z≈4.6,x<20` |
| B15 | 自检截图缺前几张或拍到错误瞬间 | 外部定时截图与游戏内时钟不同步（窗口出现时间不定） | 截图放进游戏内自检：`FScreenshotRequest::RequestScreenshot(SelfTestShotFile(name), true, false)`（`UnrealClient.h`）+ `SnapOnce` | `Saved/SelfTestShots/01..06` 齐全 |
| B16 | 编译/运行后改动不生效 | 改的是 Python/关卡但没保存；或改 C++ 没编译；或素材被旧版本覆盖 | `save_current_level` + `save_directory`；Build 后再跑；`fix_*` 脚本改完 `save_loaded_asset`；确认窗口是本次进程（先杀旧进程） | 日志/截图时间戳 |
| B17 | 用 `new_level` 把 Demo 建到了别的已有地图上，还存盘了 | 测试时误用已有地图名 | 先 `inspect` 当前地图 actor（`_inspect_map.py`）；只删本工程 tag/资产的 actor 还原；新建独立地图 `/Game/Maps/<Map>` | 地图 actor 列表核对 |
| B18 | 编辑器里 `-game` 启动弹 Target Upgrade 对话框 | 首次运行/版本弹窗 | 点确认（或先开一次编辑器）；脚本可等窗口后自动按；之后正常 | 游戏窗口出现 |
| B19 | 自检/实机都看到旧画面（灯带/字没变） | 改了材质/关卡但游戏用了缓存的另一份/没保存；或关的是旧进程 | 每次重跑前杀进程；`save_loaded_asset`；核对 `Saved` 时间戳与 `demo_state` | 时间戳 + 截图 |
| B20 | 游戏报缺少资产/加载失败（`EnsureWorld` 路径错） | 资产路径在新工程里变了（`/Game/<Project>/…`）；或只写了扁平路径，但 Interchange 实际导入在 `/Game/<Project>/<Name>/StaticMeshes/<Name>` 子目录 | 同步改 `YuejiGameMode.cpp` 与 `YuejiHUD.cpp` 的 `load_asset` 路径、`ue_build.py` 导入路径；`LoadRoomMesh` 先试 Interchange 路径 `/Game/<Project>/<Name>/StaticMeshes/<Name>.<Name>` 再试扁平 `/Game/<Project>/<Name>.<Name>` | 日志无 load 失败；HUD 显示；兜底 actor 真能生成 |
| B21 | 新工程跑旧流程时缺资产 / 坐垫颜色不对（`M_Cushion*` MISSING、旧 `SM_YuejiRoom`/`SM_Cushion` 找不到） | 旧脚本与文档不一致：导出已是 `SM_YuejiRoom2`，建图还找旧名/旧目录 `assets`；坐垫材质只在房间网格目录找；`ue_build` 与 `ue_cushions` 都摆了坐垫 | 按已对齐的流程：`blender_export_ue2.py` 输出到 `assets_v2`（`SM_YuejiRoom2` / `SM_CushionRound` / `SM_CushionPalette` / `SM_YuejiCollision` / `export_info.json`）；`ue_build.py` 只建房间+碰撞+灯光+后处理+出生点（读 `assets_v2`，不再摆坐垫）；`ue_cushions.py` 导入/使用 `SM_CushionRound` 与 `SM_CushionPalette`，在 4 个材质目录里找 4 种坐垫材质并逐只赋值；`gen_hud.py` 也输出到 `assets_v2/ui` | `ue_cushions.log` 里 4 种材质都有路径、无 MISSING；实机坐垫颜色/位置正确 |

## C · 流程 / 协作 / 交付

| # | 坑 | 教训 / 做法 |
|---|---|---|
| C1 | 自作主张换方向 / 装了一堆软件 | 用户反感的原话：「我说了让你操作mipmap，你怎么搞了一堆软件」。**先按用户字面要求 + 本 skill 既有路线做**；要引入新工具先问。 |
| C2 | 只给方案/教程、不给可运行结果 | 用户要求：分阶段、每阶段有可运行/可看结果；每轮改完实际跑 + 截图/日志。 |
| C3 | 渲染/验证滞后，说「应该好了」 | 必须有实机/出图证据：A 用参考对照图；B 用 `autotest.log` + 实机截图；不一致就继续查。 |
| C4 | 长会话上下文爆炸，读取变慢（T22） | 勤压缩/分阶段摘要；大输出只取关键行；把结论写文件；别让历史堆在上下文。 |
| C5 | 源文件被覆盖 | 用户原话「改动前备份原始成果，不要覆盖源文件」；B 阶段只读 A 的 `.blend`，导出另存 `assets_v2\`；交付前 `git`/复制一份备份。 |
| C6 | 交付说明与现状不一致（写的「20 个网格/103 材质」，实际变了） | 交付前按最终日志/截图**重写** README；数字以最终文件/日志为准。 |
| C7 | 用户反馈三点，只修两点/没复测 | 逐条列回执：症状→根因→修→怎么验证（见 T30/T33 的回复格式）。 |
| C8 | 渲染机位/相机命名乱、复用难 | 相机统一 `Cam_<字母>_<用途>`；灯光 `Key_/Sun_/Spot_/Glow_/Fill_/TrackSpot_/Shelf_`；对象语义前缀（见 01 文档）以便 B 阶段筛选。 |
| C9 | 第一次做就追求完美画质，时间失控 | 先用 960×540@64spp 快速预览迭代 3–5 轮，再 1080p@160spp 终渲；A 阶段单次会话别挂太久（参考 2–4 小时）。 |
| C10 | 中文乱码/豆腐块（HUD、字贴图） | UE 默认字体不含中文 → HUD 用 PIL 生成 PNG；Windows 字体 `msyh.ttc/msyhbd.ttc`；PowerShell 输出 UTF-8（`chcp 65001` / `[Console]::OutputEncoding`）。 |
| C11 | 自检脚本用外部截图判断画面 | 外部截图时钟不可靠 → 游戏内截图 + `demo_state`/`autotest` 日志双证据。 |
| C12 | 进程残留导致各种灵异（编译失败、旧画面、鼠标乱转） | 每次重跑前 `Get-Process UnrealEditor | Stop-Process -Force`；`_run_game.ps1` 结束时杀进程；`Keep` 参数慎用。 |
| C13 | 文档/脚本硬编码旧路径，换项目就错 | 新项目：路径常量集中在脚本头部/表格里，按「改名/复用清单」全局替换，并 `grep -r` 确认残留。 |
| C14 | 需求模糊仍硬做，结果返工 | 参考链接打不开、交互物种类/位置/玩法不确定、验收标准拿不准等影响结果的情况**先向用户问清**；能自行查证的小细节（构图、颜色、6–9 张内机位数量、视觉取舍）自行决定并写进 README。 |
| C15 | 把参考实现的「坐垫拿起/放下」当成所有项目的默认，或擅自扩玩法 | **交互物不预设**：用户指定什么做什么，用户没说先问；默认玩法范围固定为 WASD+鼠标+碰撞+按需求交互+HUD，不做跳跃/背包/投掷/合成/音效/exe（用户明确要求才扩展）。 |
| C16 | 照搬文档硬编码路径/版本，本机对不上就卡住 | 开工只读探测本机路径；缺指定版本用现有版本迁移（API/ini/脚本差异自行兼容）并在 README 写明；需要新装软件前先问用户。 |
| C17 | 限制贴图方法导致效果达不到用户预期 | 贴图/素材方法不设限，按想要的效果选程序化、外部素材、AI/参考加工或训练（如用户同意的 OOOSplat）；注明来源并随交付可用；最终仍须交付可编辑几何，高斯泼溅/点云只是辅助。 |
| C18 | 把 B 阶段写成必须依赖 A 阶段 | B 可脱离 A 单独调用：输入任意 Blender 场景时先自行勘察并重新定义碰撞、交互物、灯光、出生点、自检，再按本流程走。 |
