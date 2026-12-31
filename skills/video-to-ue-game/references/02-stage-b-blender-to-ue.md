# 阶段 B：Blender 模型 → UE 5.9 可运行第一人称 Demo

> 输入：阶段 A 的 `.blend`（默认契约，只读打开；`.glb` 为交换格式备选），或**任意 Blender 场景**（B 可脱离 A 单独调用：自己重新勘察这个场景的几何/碰撞/材质/灯光/交互物/自检）。参考环境 UE 5.9，路径与版本按本机实际适配，缺指定版本用现版本迁移并说明。
> 输出：UE C++ 工程（可玩关卡 + 第一人称漫游 + **按需求定义的交互** + HUD）+ 一键启动 + 自检日志 + 实机截图 + 交付说明。参考实现的交互是「6 只坐垫拿起/放下」，**不是所有项目都必须做坐垫**：交互物、位置、规则由项目参数决定，用户没说先问。
> 参考实现：`templates/ue-project/`（`YuejiRoom` 工程模板：工程文件/Config/C++ 源码）、`scripts/stage-b/`（导出/建图/坐垫/自检/HUD/修复）；成品在 `D:\ue\YuejiRoom\` 与 `…\yueji_ue_demo\`。

## 交付验收物（B 的「完成」定义）

```text
D:\ue\<Project>\                     # 主交付：UE 5.9 工程
├── <Project>.uproject
├── Config\DefaultEngine.ini / DefaultInput.ini / DefaultGame.ini
├── Source\<Project>\                # C++：Character / Interactable / HUD / GameMode
├── Content\                         # 由脚本生成：/Game/<Project>/*（SM、材质、贴图）、/Game/UI/T_Hud*、/Game/Maps/<Map>
├── 运行_<Project>.bat               # 一键启动（不打开编辑器）
└── README_交付说明.md               # 与 workspace 里同步一份

…\default-workspace\<项目>_ue_demo\
├── README_交付说明.md               # 交付说明（骨架见 templates/readme-stage-b-example.md）
├── 运行_<Project>.bat
├── 交付截图\                        # 01–06 实机截图 + 00_全览拼版.jpg + 自检结果_autotest.txt
├── scripts\                         # blender_export_ue2.py / ue_build.py / ue_cushions.py / gen_hud.py / fix_*.py / _run_game.ps1
├── shots\selftest\                  # 自检原始截图（Saved\SelfTestShots 同步）
└── logs\                            # 构建/运行日志
```

参考指标：房间 7.5m×9.7m×2.72m（含走廊）；`SM_YuejiRoom2` 92,102 面 / 84,773 顶点 / 61 材质槽；碰撞 `SM_YuejiCollision` 47,244 面；6 只可交互坐垫；实机 1600×900，55–135fps（RTX 5060 Laptop）；自检 7 项 PASS，`SELFTEST_DONE clock≈14.3s`。

## 流程总览（B0 → B8）

| 步 | 做什么 | 产物 | 验收 |
|---|---|---|---|
| B0 | 环境/工程探测；从模板建 `D:\ue\<Project>`（改工程名） | 可编译的空 C++ 工程 | 能 `Build.bat` 成功、能启动 |
| B1 | Blender 侧导出：合并 SM、居中原点的可交互物基准网格+材质色板、碰撞盒、`export_info.json` | `assets_v2\*.glb` + `export_info.json` | 面数/bbox/材质数合理；可交互物轴心居中 |
| B2 | Config：默认地图、GameMode、RendererSettings、输入映射 | `Config\*.ini` | 进游戏即进关卡；WASD/鼠标生效 |
| B3 | 导入 + 建图脚本：导入 GLB→SM、关 Nanite、灯光、PPV、碰撞 actor、PlayerStart、保存 | `/Game/Maps/<Map>` | 进游戏能站在房间里、不穿模、不爆/不黑 |
| B4 | C++：Character（移动/视角/拾取/放下/动画/自检）、Interactable、HUD、GameMode | 源码 | 功能全、自检 PASS |
| B5 | HUD 贴图（PIL→/Game/UI） | 9 张 `T_Hud*.png` | 中文正常显示，无豆腐块 |
| B6 | 编译 + 运行（自检模式 / 正常模式）+ 自动截图 + 日志 | `autotest.log`、`SelfTestShots\`、`shots\` | 全 PASS + 看图过关 |
| B7 | 看图/对照 Blender 渲染修：曝光、灯带、字、材质、交互、碰撞 | 修复记录 | 逐项闭环 |
| B8 | 交付：README、bat、截图/拼版/日志、同步到工程目录、「已知限制/待确认」 | 上节验收物 | 见「交付前检查清单」 |

---

## B0 环境与工程模板

```powershell
# 路径核对
$UE = 'D:\ue\UE_5.9'; $ED = "$UE\Engine\Binaries\Win64\UnrealEditor.exe"; $CMD = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
Test-Path $ED, $CMD
# 工程目录（在 D:\ue 下新建；不覆盖任何已有工程）
# 1) 复制本 skill 的 templates\ue-project → D:\ue\<Project>（见 templates\ue-project\README.md 的改名步骤）
# 2) 首次编译（编辑器模块）
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
& "$UE\Engine\Build\BatchFiles\Build.bat" <Project>Editor Win64 Development -Project="D:\ue\<Project>\<Project>.uproject" -WaitMutex -FromMsBuild
```

- 模板工程 = 自建最小 C++ 工程：`<Project>.uproject`（`EngineAssociation: "5.9"`；Plugins：`PythonScriptPlugin`、`EditorScriptingUtilities`、`Interchange`）+ `Source\<Project>\`（`<Project>.Build.cs` 依赖 `Core, CoreUObject, Engine, InputCore, Slate, SlateCore`）+ `Source\<Project>.Target.cs` + `<Project>Editor.Target.cs` + `Config\`。
- **不要用 `new_level` 建到别的已有地图上**（曾把 Demo 建到 `Campus_Textured` 上，最后手工清理了 12 个 actor）。用全新地图路径 `/Game/Maps/<Map>`；若该地图已存在，先**只清空本工程 tag 的 actor** 再重建（见 `ue_build.py`）。
- C++ 改完必编译；**编译前必须关掉所有 UnrealEditor 进程**（否则 `Unable to build while Live Coding is active`）。
- **路径/版本自适应**：参考环境是 UE 5.9 + `D:\ue\<Project>`；本机按实际安装路径与版本适配（只读探测 `UnrealEditor.exe`/`Build.bat`），本机没有指定版本时用现有版本迁移（API/ini 差异自行兼容）并在 README 写明；需要新装软件前先问用户。

## B1 Blender 侧导出（`scripts/stage-b/blender_export_ue2.py`）

在 A 的 `.blend`（或任意 Blender 场景）上只读运行：`blender -b <场景>.blend --python blender_export_ue2.py [-- <输出目录>]`；输出目录默认 `<脚本目录>/../assets_v2`（参考布局 `yueji_ue_demo\scripts\` 的上两级即 `yueji_ue_demo\assets_v2\`），`-- <dir>` 可覆盖：

| 产物 | 内容 | 要点 |
|---|---|---|
| `SM_YuejiRoom2.glb` | 全房间合并网格（除 `Cushion_*` 外全部 MESH/CURVE/FONT，按材质槽合并） | 世界原点轴心；`export_apply=False` 保留修改器；`export_yup=True`；不带相机/灯；保留所有材质槽（61 个）；含 3D 文字/灯带/玻璃/叶片 alpha |
| `SM_CushionRound.glb` | 可交互基准物（参考实现：`Cushion_Brown` 棕色坐垫）单独一份 | **轴心必须 = 包围盒中心**：网格居中（`mesh.transform(Matrix.Translation(-center))`）且物体放原点；曾因把世界坐标烘进节点/物体位置导致「拿起位置和瞄的不符」 |
| `SM_CushionPalette.glb` | 4 个坐垫材质的小色板（4 个小面片挂 `M_Cushion*`） | 只为了让 `Cushion_*` 用到的材质随导入进入 UE（`SM_CushionPalette/Materials/`），**不要摆进关卡** |
| `SM_YuejiCollision.glb` | 碰撞代理（只由 `BOXES` 碰撞盒表生成，`M_CollisionProxy`） | 不可见；UE 里 complex-as-simple；**胶囊能走的地方别放盒子**（可跨的低台 ≤34cm 不放） |
| `export_info.json` | room bbox / 三角面 / 材质数 / cushion 中心·尺寸·材质 / 碰撞盒 / cushions 列表 | UE 侧脚本按它摆坐垫、量尺寸、核对坐标 |

`BOXES` 表（米，Blender 坐标 `x0,x1,y0,y1,z0,z1`）照房间写：地板/天花板/四面墙/长凳 7 段/书架整块/三个花箱/暖气/走廊矮台/走廊墙/门洞两侧/走廊端墙等。**长凳不做整块**（不然坐不上去/碰撞错位）——按 7 段写；花箱整高；书架整块。参考脚本里的 `BOXES`、坐垫对象筛选 `Cushion_*` 与基准物 `Cushion_Brown` 是按悦己场景写死的，**新场景必须按勘察重新量取/改写**；交互物名称不是坐垫时一并改导出筛选。

导出后核对：`export_info.json` 的 `room_bbox_blender_m` ≈ 设计尺寸（如 x ±3.75、y -3.2..6.75、z -0.4..4.2 含走廊/窗外）；`room_tris` 与 Blender 统计一致。

## B2 UE 配置（模板已含；新项目按需改）

`Config\DefaultEngine.ini`（参考模板内容）：
- `GameDefaultMap=/Game/Maps/<Map>.<Map>`、`EditorStartupMap=…`、`GlobalDefaultGameMode=/Script/<Project>.<Project>GameMode`
- Renderer：`r.Shadow.Virtual.Enable=0`（VSM 关；半透明/非 Nanite 场景省事）、`r.AllowStaticLighting=False`、`r.DefaultFeature.AutoExposure=True`、`ExtendDefaultLuminanceRange=True`、`r.DefaultFeature.Bloom=True`、`MotionBlur=False`、`LensFlare=False`、`r.AntiAliasingMethod=4`（TSR）、`r.DynamicGlobalIlluminationMethod=1`/`ReflectionMethod=1`（Lumen；可关）、`DefaultGraphicsRHI_DX12` + SM6。

`Config\DefaultInput.ini`：
```ini
[/Script/Engine.InputSettings]
bCaptureMouseOnLaunch=True
DefaultViewportMouseCaptureMode=CapturePermanently_IncludingInitialMouseDown
DefaultViewportMouseLockMode=LockOnCapture
bEnableLegacyInputScales=True
DefaultPlayerInputClass=/Script/EnhancedInput.EnhancedPlayerInput
DefaultInputComponentClass=/Script/EnhancedInput.EnhancedInputComponent
+AxisConfig=(AxisKeyName="MouseX",AxisProperties=(DeadZone=0.000000,Sensitivity=0.070000,Exponent=1.000000,bInvert=False))
+AxisConfig=(AxisKeyName="MouseY",AxisProperties=(DeadZone=0.000000,Sensitivity=0.070000,Exponent=1.000000,bInvert=False))
+AxisMappings=(AxisName="YuejiForward",Scale=1.000000,Key=W)
+AxisMappings=(AxisName="YuejiForward",Scale=-1.000000,Key=S)
+AxisMappings=(AxisName="YuejiForward",Scale=1.000000,Key=Up)
+AxisMappings=(AxisName="YuejiForward",Scale=-1.000000,Key=Down)
+AxisMappings=(AxisName="YuejiRight",Scale=1.000000,Key=D)
+AxisMappings=(AxisName="YuejiRight",Scale=-1.000000,Key=A)
+AxisMappings=(AxisName="YuejiRight",Scale=1.000000,Key=Right)
+AxisMappings=(AxisName="YuejiRight",Scale=-1.000000,Key=Left)
```
> 关键：**WASD 用 AxisMappings + `BindAxis`**；`BindAxisKey` 只能绑 `MouseX/MouseY`（绑 WASD 会触发 `ensure AxisKey.IsAxis1D()` 刷屏）。

`DefaultGame.ini`：ProjectName/Description、`+DirectoriesToAlwaysCook=(Path="/Game/<Project>")`、`/Game/Maps`、`/Game/UI`。

## B3 导入与建图（`scripts/stage-b/ue_build.py`）

运行（不需要开编辑器 UI；`-unattended -nosplash -nopause -stdout`）：
```powershell
& 'D:\ue\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'D:\ue\YuejiRoom\YuejiRoom.uproject' -ExecutePythonScript='<脚本绝对路径>\ue_build.py' -unattended -nosplash -nopause -stdout
# 备选：-run=pythonscript -script=<脚本> ；改 C++ 之后先 Build 再跑 Python
```
脚本步骤（参考实现 16KB，按序）：

1. **导入 GLB**（`unreal.AssetImportTask`：filename / destination_path `/Game/<Project>` / automated=True / replace_existing=True / save=True → `AT.import_asset_tasks([task])`）。参考实现从 `../assets_v2` 导入 `SM_YuejiRoom2.glb`、`SM_CushionRound.glb`、`SM_CushionPalette.glb`、`SM_YuejiCollision.glb`。Interchange 产物的真实路径形如 `/Game/<Project>/<Name>/StaticMeshes/<Name>`；用 `find_mesh(name)` 兼容两种路径（`/Game/<Project>/StaticMeshes/<Name>` 与 Interchange 子目录）查找。
2. **关 Nanite（必做！）**：
   ```python
   sm = EAL.load_asset(mesh_path)
   ns = sm.get_editor_property('nanite_settings'); ns.set_editor_property('enabled', False)
   sm.set_editor_property('nanite_settings', ns)
   SMES.set_nanite_settings(sm, ns, True)   # 会重建 LOD0（4,219 → 92,102 面）
   EAL.save_loaded_asset(sm)
   ```
   不关的后果：薄 3D 字/细枝/透明物丢失、LOD0 兜底网格；「墙上的字不见了」的根因。注意：**导入设置里的 `set_editor_property('nanite_settings')` 不一定生效，必须显式调用 `set_nanite_settings` 并保存**。
3. **碰撞网格**：`SMES.set_collision_complexity(coll_mesh, unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)`；导入后 `coll_mesh` 与 `SM_YuejiCollision` 同名资产。
4. **UI 贴图**：`TC_EDITOR_ICON` + `TMGS_NO_MIPMAPS` + `srgb=True` + `TEXTUREGROUP_UI` + `never_stream=True`（否则 HUD 字发糊/变灰）。
5. **建图**：`LES.new_level('/Game/Maps/<Map>')`；如已存在：`ue_build.py` 的 `is_project_actor()` 只删掉带本工程 tag（`YuejiRoom`/`YuejiCollision`）、本工程 label 前缀（`YuejiRoom_`/`YuejiCushion_`/`Cushion_`/`Downlight_`/`CorridorFill_`/`Sky_Outside`/`Sky_Corridor`）、`YuejiInteractable` 类或静态网格路径含 `/Game/<Project>/` 的 actor（房间/碰撞/旧坐垫/灯光/PlayerStart/PPV/天光等），不要误删别人地图的 actor；新项目改名为 `<Project>` 后同步改这个过滤函数。
6. **房间 actor**：`spawn_actor_from_class(unreal.StaticMeshActor, Vector(0,0,0), Rotator())` → `comp.set_static_mesh(SM_YuejiRoom2)`；`comp.set_collision_profile_name('NoCollision')`、`set_collision_enabled(CollisionEnabled.NO_COLLISION)`；label `YuejiRoom_Room`；`tags=['YuejiRoom']`；`cast_shadow=True`（大件）；`mobility=Static`（若报 movable 错误，静态网格默认 static 即可）。
7. **碰撞 actor**：`SM_YuejiCollision`、`BlockAll`、`cast_shadow=False`、`set_actor_hidden_in_game(True)`、`tags=['YuejiCollision']`、`set_actor_location(0,0,0)`。**房间 actor 不能 BlockAll**（胶囊会被 hull 推出 → 掉出地图）；「掉下去」先查这里。
8. **灯光（参考数值）**：
   - `Sun_Window` DirectionalLight：`set_actor_rotation(Rotator(pitch=-35, yaw=90, roll=0), False)`、intensity 2.6、temperature 5600、`dynamic_shadow_distance_movable_light=4000`、`atmosphere_sun_light=False`（不开大气）。
   - `Window_SoftLight` RectLight：位置窗内侧 (0,-628,175)、`Rotator(pitch=0,yaw=90,roll=0)`（朝室内）、intensity 380、source 150×120、attenuation_radius 900、temperature 6000。
   - 14 盏筒灯 PointLight：`(x, -y, 258)`（y 取自 Blender 坐标取负）、intensity 150、radius 820、source_radius 3.5、temperature 4200；只有 4 盏投影（`set_cast_shadows(True)`，i∈(4,5,6,7) 那排，其余关，省性能）。
   - `Sky_Light` SkyLight：`real_time_capture=False`（没有天空时实时捕获会黑且刷警告）、`source_type=SLS_CAPTURED_SCENE`、intensity 0.6、`lower_hemisphere_color=(0.05,0.05,0.06,1)`、`recapture_sky()`。
   - 走廊补光 2 盏 PointLight 110W / radius 700 / 3600K。
   - （灯多了先减半；`sun` 和窗面光别同向叠加。）
9. **后处理**（`PostProcessVolume`，`unbound=True`）参考：`auto_exposure_min_brightness 1.0`、`auto_exposure_max_brightness 5.0`、`auto_exposure_bias -2.05`、`bloom_intensity 0.55`、`bloom_threshold -1.0`、`vignette_intensity 0.22`、`film_grain_intensity 0`、`motion_blur_amount 0`、`ambient_occlusion_intensity 0.55`、`lens_flare_intensity 0`。偏亮/偏暗优先调 bias（如 -2.4 更暗）；确认 `extend_default_luminance_range` 已开。
10. **PlayerStart**：`(10, -100, 96)`、`yaw=-90`（面向窗，房间纵深 -Y 方向），label `PlayerStart_Entrance`。
11. **WorldSettings**：`ws.set_editor_property('default_game_mode', unreal.<Project>GameMode)`（可能报错，无碍——DefaultEngine.ini 的 GlobalDefaultGameMode 已兜底）。
12. **保存**：`LES.save_current_level()`；`EAL.save_directory('/Game', only_if_is_dirty=False, recursive=True)`。
13. **重导入/改网格后**（`ue_cushions.py` 的套路）：重新导入 `SM_YuejiRoom2.glb` → 取 `new_mesh.get_editor_property('static_materials')` → 对房间 actor 的 `StaticMeshComponent` 逐槽 `comp.set_material(i, m)`（并保留原 mesh 先 `before = comp.get_editor_property('static_mesh')` 以便校验/回滚）。**`ue_build.py` 不生成坐垫**：建图只做房间/碰撞/灯光/后处理/出生点；可交互物由 `ue_cushions.py` 按 `export_info.json` 生成（参考实现）。

`ue_cushions.py`（参考实现）：按 `export_info.json.cushions` 生成 6 只 `unreal.YuejiInteractable`：`location=(cx*100, -cy*100, cz*100)`；基准网格 `SM_CushionRound` 取自 `assets_v2`（若未导入则导入）；缩放 `((sx/BASE_W, sy/BASE_D, sz/BASE_H))`，`BASE_W/BASE_D/BASE_H` 优先取 `export_info.json.cushion.size`（纯色棕坐垫网格的包围盒 m），缺省回退 0.3779/0.3779/0.07；材质 `M_Cushion{Yellow,Cream,Brown,Beige}` 依次在 `/Game/YuejiRoom/SM_CushionPalette/Materials/`、`/Game/YuejiRoom/SM_CushionRound/Materials/`、`/Game/YuejiRoom/SM_YuejiRoom2/Materials/`、`/Game/YuejiRoom/Materials/` 查找后 `mc.set_material(0, mm)`（缺失保留网格默认材质并记日志）；`pick_box.set_box_extent(Vector(sx*50+1, sy*50+1, sz*50+0.6), False)`；label `YuejiCushion_<Name>`；存盘。**注意**：先清掉旧的 `Cushion_*`/`YuejiCushion_*` 再生成，避免重复；`SM_CushionPalette` 只是材质来源，不生成 actor。

**坐标/单位换算（核心公式）**：Blender（米，Z 上，右手）→ UE（厘米，Z 上，左手，Y 镜像）：
```text
UE.x = Blender.x * 100
UE.y = -Blender.y * 100
UE.z = Blender.z * 100
UE.Rotator(pitch=..., yaw=..., roll=...)   # 永远关键字！位置参数顺序是 (roll, pitch, yaw)
```
核对：`SM` bounds ≈ 设计 bbox ×100。房间宽 X 方向；纵深：入口在 UE y≈-100（Blender y=+1.0）→ 窗在 y≈-570（Blender y=5.7）；Z 0=地面。

## B4 C++ 玩法（模板 `templates/ue-project/Source/YuejiRoom/`）

| 文件 | 作用 | 关键点 |
|---|---|---|
| `YuejiCharacter.h/.cpp` | `AYuejiCharacter`：移动、视角、瞄准、拿起/放下、缓动、状态输出、自检 | 见下 |
| `YuejiInteractable.h/.cpp` | `AYuejiInteractable`：`PickBox`(UBoxComponent)+`Mesh`(UStaticMeshComponent)；`SetHeld(bool)` 切碰撞；`GetRestHeight()`；`GetDebugLocation()` | 可交互物基类（新项目可改名 `A<Project>Interactable`） |
| `YuejiHUD.h/.cpp` | `AYuejiHUD`：Canvas 贴图 UI | 引擎默认字体不含中文 → 全部用 PIL 生成的 PNG |
| `YuejiGameMode.h/.cpp` | `AYuejiGameMode`：DefaultPawnClass/HUDClass + `EnsureWorld()` 运行时兜底 | 缺房间/碰撞/坐垫/出生点/灯时自动从 `/Game/<Project>/…` 生成 |

`YuejiCharacter` 关键常量（真实值，**改玩法调这些**）：

| 常量 | 值 | 含义 |
|---|---|---|
| 胶囊 / 眼高 / FOV | `InitCapsuleSize(32,84)` / 72 / 88° | 半径 32cm，全高 168cm + 脚底 8cm 埋入；相机在胶囊中心 +72 |
| 移动 | `MaxWalkSpeed=300`、`MaxAcceleration=1400`、`BrakingDecelerationWalking=1200`、`GroundFriction=8`、`AirControl=0.2`、`JumpZVelocity=0`、`MaxStepHeight=34`、`SetWalkableFloorAngle(50)`、`bCanWalkOffLedges=true` | 不跳、能跨 34cm、50° 以内坡可走 |
| 视角 | `Yaw += MouseX*0.18`；`Pitch = clamp(Pitch + MouseY*0.18, -78, 78)`；鼠标捕获用 `FInputModeGameOnly` + `SetConsumeCaptureMouseDown(true)`；Esc → `FInputModeGameAndUI` + `bShowMouseCursor=true` | **UE 鼠标上移 MouseY 为正 → 抬头用 `+`** |
| 交互 | `kPickReach=270`、`kInteractCooldown=0.28`、`kPickAnimDur=0.30`、`kDropAnimDur=0.26` | 270cm 视线拾取 |
| 持握 | `kHeldOffset(56,22,-12)`、`kHeldPitchRel=38`、`kHeldYawOffset=-12`、`kHeldRoll=10`；`OutRot = FRotator(CamPitch+38, CamYaw-12, 10)` | 相对视线固定：右下角、顶面朝你；随视角一致 |
| 落点搜索 | `Reach{95,80,65,55}`；`z=185→-35` 线追踪；`ImpactNormal.Z<0.6` skip；`OverlapBlockingTestByChannel(ECC_Pawn, Box(18,18,4.2))` 被挡 skip；`Place = ImpactPoint + RestHeight + 0.05` | 不允许放书架里/悬空；都不行 → toast「这里放不下，换个空地再试」 |
| 动画 | 拿起 `E=1-(1-A)^3`、`+7*sin(A*π)` 抬升、`Quat::Slerp`；持握 `sin(HeldTime*1.9)*1.2` 呼吸 + 小摆；放下 `E=1-(1-A)^2.2`、`+5*sin(A*π)` | 不 Teleport；结束 `SetHeld(false)` |
| 输入 | `BindAxis("YuejiForward"/"YuejiRight")`；`BindAxisKey(MouseX/MouseY)`；`BindKey(E/LeftMouseButton/Escape)` | E 与左键都触发 `HandleInteract` |
| 状态 | 启动带 `-YuejiState` 时每 0.2s 写 `Saved/demo_state.txt`：`t=… pos=… yaw=… pitch=… held=… canpick=… cursor=… fps=… cushion=… toast=…` | 外部脚本用它验证/对时 |
| 自检 | 启动带 `-YuejiSelfTest` 时跑 `TickSelfTest()` 9 步（见下表），写 `Saved/autotest.log`；`SnapOnce` 调 `FScreenshotRequest::RequestScreenshot(Saved/SelfTestShots/NN_name.png, true, false)` | 必须 `#include "UnrealClient.h"`；截图目录 `FPaths::ProjectSavedDir()/SelfTestShots/` |

自检步骤（模板值，新项目按自己的房间/物体改坐标与阈值）：

| 步 | 动作 | 判据（PASS 条件） |
|---|---|---|
| STEP0 | 出生 (10,-90,96) yaw -90，记录起点 | — |
| STEP1 | 前进 1.5s | 位移 > 150cm（实测 ~428cm） |
| STEP2 | 右移 1.4s 顶书架 | X 停在 60..130（书架在 X~142–205） |
| STEP3 | 左移 1.2s 顶长凳 | X 停在 -105..-60（长凳前沿 -125） |
| STEP4 | Teleport (95,-372,96) yaw 180 pitch -28；等 0.2s | `can_pick == 1` |
| STEP5 | 0.2–0.3s 触发 `HandleInteract()` 拿起；>1.0s 后 | `holding == 1`，`cushion_pos` 在相机右下（约 (51,-394,122)） |
| STEP6 | Teleport (95,-400,96) yaw 180 pitch -30；0.45–0.55s 放下；>0.95s 低头 pitch -48 | `holding==0`；落点 `z≈4.6`（地面+半高）、`x<20` |
| STEP7 | 从 (0,-100,96) 前进 3.5s | 被花箱挡：`Y∈(-600,-100)`、`Z∈(80,100)` |
| STEP8 | 转身 yaw 101 pitch -3 拍 `06_end.png` | 截图生成 |

`YuejiGameMode::EnsureWorld()`：运行时兜底（`TActorIterator` 找 `YuejiRoom`/`YuejiCollision` tag、`AYuejiInteractable`、`APlayerStart`、灯；缺则用 `/Game/YuejiRoom/…` 资源生成——`LoadRoomMesh` 先试 Interchange 真实路径 `/Game/YuejiRoom/<Name>/StaticMeshes/<Name>.<Name>` 再试扁平路径；房间用 `SM_YuejiRoom2`、坐垫用 `SM_CushionRound`，坐标按 Blender→UE 换算：坐垫 `(-119,-372,46)`、PlayerStart `(10,-100,96)` yaw -90、Sun `(-35,90,0)`；碰撞全通道 Block + `CTF_UseComplexAsSimple` + `SetGenerateOverlapEvents(false)` + 隐藏）。**改名/换资产时同步改这里的路径与坐标**，或者干脆不依赖它（关卡静态摆好就行），但保留兜底更稳。

## B5 HUD（`scripts/stage-b/gen_hud.py` → `<脚本目录>/../assets_v2/ui/` → `/Game/UI/`）

- 9 张 PNG（2× 超采样绘制，再下采样）：`T_HudHeader`（980×136：Logo+「悦己阅读室」+副标+按键说明）、`T_HudPromptPick`/`T_HudPromptDrop`（500×78：E 键帽 + 文字）、`T_HudToastPicked/Dropped/Welcome/Blocked/Aim`（380–480×64）、`T_HudEsc`（760×64）。
- `YuejiHUD::DrawHUD`：`Scale=H/1080`；顶部信息条；准星十字（可拾取时金黄 + 圆环）；底部提示条居中（持握=Drop，可拾取=Pick）；Toast 按关键词匹配贴图（「拿起」/「放下」/「欢迎」/「放不下」/「对准」）顶部居中淡出下滑；Esc 提示居中。
- 贴图必须 `/Game/UI` 且按 B3 的 UI 设置导入；`BeginPlay` 里 `EAL.load_asset('/Game/UI/T_Hud…')`，加载失败在屏幕打印提示。
- 新项目换文字/Logo：改 `gen_hud.py` 的色板/文案，重跑 → 重新导入（或 `-ExecutePythonScript` 跑一小段导入代码）→ 重启游戏。
- 参考实现的 HUD 文案/控件是悦己/坐垫专用的；新项目按项目参数改 `gen_hud.py` 与 `YuejiHUD.cpp`（或重写 HUD 逻辑），默认仍是「中文 HUD」。

## B6 编译、运行、自动截图

```powershell
# 编译（先关编辑器！）
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
& 'D:\ue\UE_5.9\Engine\Build\BatchFiles\Build.bat' YuejiRoomEditor Win64 Development -Project='D:\ue\YuejiRoom\YuejiRoom.uproject' -WaitMutex -FromMsBuild
# 自动自检 + 截图（脚本会：清日志→启动→等窗口→置顶→等待→截屏→读 demo_state/autotest→关进程）
& '…\scripts\_run_game.ps1' -Tag st -Wait 28 -Extra '-YuejiSelfTest'
# 官方命令形态（等价）：
# UnrealEditor.exe <uproject> /Game/Maps/<Map> -game -windowed -ResX=1600 -ResY=900 -YuejiState -abslog=<log> -ExecCmds=DisableAllScreenMessages [-YuejiSelfTest]
# 截图结果：D:\ue\YuejiRoom\Saved\SelfTestShots\01_start.png … 06_end.png；日志：Saved\autotest.log、Saved\demo_state.txt
```
- `_run_game.ps1` 细节（见脚本）：`Start-Process` 启动；`EnumWindows` 找标题含 `YuejiRoom` 的窗口；`SetWindowPos(h,-1,0,0,0,0, 0x1|0x2|0x40)` 置顶；`CopyFromScreen` 存 `shots\_<Tag>.png`；**如窗口不在最前/鼠标乱转，把光标移到窗口中心**（本 skill 的截图以游戏内截图为准，外部截屏仅作补充）。
- 自动自检的截图是**最可靠的验收证据**：由游戏内自检在准确时刻调用 `FScreenshotRequest`，不受外部定时误差影响（外部截图曾因时钟错位拍到错误瞬间）。
- 若弹出「Target Upgrade Required」之类对话框：确认即可（重启编辑器通常不再出现）；或 `-game` 前先运行一次编辑器。
- 首次进游戏/改了 C++ 或材质后：等 10–20 秒着色器编译；黑屏先看日志。

## B7 迭代与真实修复案例（详见 `03-pitfalls.md`）

先跑 `-YuejiSelfTest`（参考参数名；新项目按项目改）→ 看 `autotest.log`（PASS/FAIL 与数值）→ 看 6 张截图 → 对照 Blender 渲染图/参考帧 → 修 → 重编译/重建 → 重跑。自检必须按新场景重写坐标/阈值/判定对象（例如没有坐垫时改成该项目的交互物或等价验证）；真实踩过的高价值案例：

| 症状 | 根因 | 修 |
|---|---|---|
| 椅子/房间穿模、玩家直接掉到 -8000 | 房间 actor 是 `BlockAll` + 碰撞网格缺墙/方向错 | 房间 `NoCollision`；碰撞 actor 用 `SM_YuejiCollision` 复杂碰撞；`YuejiGameMode::EnsureWorld` 兜底 |
| 前进方向反了（按 W 往后退） | UE 里 yaw=-90 时 `GetUnitAxis(X)` 前进 = -Y，与「入口→窗」一致；本模板 STEP1 从 y=-90 向前到 y=-518 | 校对 `MoveForward` 方向与出生 yaw；实测数值写进自检 |
| 书墙/长凳阻挡位置不对 | 碰撞盒坐标没按 Blender→UE 的 Y 取负 | 碰撞盒与 `BOXES`、房间 bbox 三方核对；自检 STEP2/3/7 用位置阈值卡死 |
| 鼠标上下反了 | `OnLookUp` 符号 | `Pitch += V*0.18` |
| 坐垫拿起后位置/朝向不对、只能拿一只 | 只有 1 只 AYuejiInteractable；旧网格轴心烘了世界坐标 | 6 只全部 AYuejiInteractable；`SM_CushionRound` 居中原点；`kHeldOffset` 相对视线 |
| 墙上的字只剩碎片 | Nanite 没关（LOD0 4,219 面兜底） | `fix_nanite.py`：`set_nanite_settings(...,True)` + 保存（→92,102 面） |
| 灯带发光条发暗 | 自发光材质导入后强度不够 | 新建 unlit 发光材质 `M_LEDGlowEm/M_LEDSoftEm`（LinearColor×85 / ×42）赋槽 13/14，保存 |
| 画面过曝/偏暖 | 灯叠加 + 自动曝光 bias | PPV bias -2.05 起，逐档调；筒灯 150W；`SkyLight 0.6`；测试图对照 |
| 窗外黑/反光玻璃 | 半透明/天空近似 | 记录为已知限制（不要耗超过 2–3 轮） |
| 自检截图少/错位 | 外部截图时钟不同步 | 截图放进游戏内 `FScreenshotRequest`；`SnapOnce` 去重 |
| 编译失败 Live Coding | 残留 UnrealEditor 进程 | 先 `Stop-Process` 再 Build |

## B8 交付

- `README_交付说明.md`（照 `templates/readme-stage-b-example.md`）：1 交付物在哪；2 运行方式（编辑器 Play / 一键 bat / 命令行）；3 操作表；4 已实现逐项（对照需求）；自检结果（贴 `autotest.log` 原文）+ 本轮修复（症状→根因→修）；5 已知限制（如实）；6 改哪里（C++ 文件、脚本、资产）；7 待确认事项；结尾生成日期。
- `交付截图\`：`01_起点全景.png` … `06_窗边回望.png` + `00_全览拼版.jpg`（PIL 拼版，带中文标题）+ `自检结果_autotest.txt`。
- `运行_<Project>.bat`：`chcp 65001` + 绝对路径 `UnrealEditor.exe <uproject> /Game/Maps/<Map> -game -windowed -ResX=1600 -ResY=900`；同时复制到 UE 工程目录。
- 把 README 复制一份到 `D:\ue\<Project>\README_交付说明.md`；清理残留进程；确认阶段 A 的源文件未被改动。

## 改名/复用清单（新项目把 `Yueji` 替换掉）

| 旧名 | 出现位置 |
|---|---|
| `YuejiRoom`（工程/模块/地图） | `YuejiRoom.uproject`、`Source\`、`Config\*.ini`、`ue_build.py` 的 `/Game/Maps/YuejiRoom`、`_run_game.ps1` 的窗口标题匹配、bat |
| `YuejiCharacter` / `YuejiGameMode` / `YuejiHUD` / `YuejiInteractable` | C++ 文件名/类名/`#include`、`Build.cs` 无需改；`DefaultEngine.ini` 的 `GlobalDefaultGameMode=/Script/<Project>.<Project>GameMode`；`ue_build.py` 的 `unreal.YuejiInteractable`/`unreal.YuejiGameMode` |
| `/Game/YuejiRoom`、`/Game/UI`、`SM_YuejiRoom2`、`SM_YuejiCollision`、`SM_CushionRound`、`SM_CushionPalette` | `ue_build.py`、`ue_cushions.py`、`fix_nanite.py`、`fix_led2.py`、`YuejiGameMode.cpp`（`LoadRoomMesh` 路径）、`YuejiHUD.cpp`、`blender_export_ue2.py`（导出名） |
| `YuejiForward` / `YuejiRight` | `DefaultInput.ini` + `YuejiCharacter.cpp` 的 `BindAxis` |
| 坐标/阈值常量（房间 bbox、坐垫位置、碰撞盒、STEP 阈值） | `ue_build.py` 灯光坐标、`blender_export_ue2.py` 的 `BOXES`、`ue_cushions.py`、`YuejiCharacter.cpp` 自检、`YuejiGameMode.cpp` 兜底 |

> 偷懒做法：只做一次成品、不改名，就把模板当「悦己阅读室」专用工程用；新项目照上表全局替换 + 重跑 Python 建图 + 重新编译。替换后务必 `grep -r "Yueji"` 确认无残留（除 README 说明外）。

## 交付前检查清单（B）

- [ ] `Build.bat` 成功；无残留 UnrealEditor 进程；工程可打开、Play 可进。
- [ ] 实机：站得住、不掉图、不穿墙；按新场景碰撞表验证（参考：书架/长凳/花箱能挡、走到窗边不穿出）；WASD/鼠标正反都对。
- [ ] 交互按项目规则验证。参考实现（6 只坐垫）：全部可拿；拿起位置=瞄准那只；有拿起/放下缓动；落地位置正确；非法位置有提示。用户指定其他交互物时按其规则实现并验证（**不预设坐垫**）。
- [ ] 场景细节在实机里肉眼确认（按需求清单）：参考如 标语文字、灯带、Logo、书、绿植、窗帘、灯；与 Blender 渲染图对比无明显缺失。
- [ ] `autotest.log` 全 PASS；`SelfTestShots\01..06` 齐全且画面正确（等价自检按新场景重写并写清）；正常启动（无参数）也跑过一遍并截图。
- [ ] HUD 中文正常、无豆腐块；准星/提示/Toast 工作。
- [ ] README / 交付截图 / 拼版 / bat / 自检日志齐全并同步到工程目录；已知限制如实。
- [ ] 交付回复用大白话：路径、怎么开、按键、自检结果、修了什么、已知限制、待确认。
