# stage-b 脚本说明（Blender 模型 → UE 第一人称 Demo）

> 参考实现是「悦己阅读室」；参考环境 Blender 4.5 / UE 5.9，**本机路径与版本按实际适配**（缺指定版本用现有版本迁移并在 README 说明；需要新装软件前先问用户）。
> 这些脚本是参考实现，**不是通用一键工具**：`blender_export_ue2.py` 的 `BOXES`/交互物名、`ue_build.py` 的灯光坐标、`ue_cushions.py` 的坐垫列表、C++ 自检阈值、HUD 文案都按悦己场景写死，新场景必须重新勘察/改写。**交互物不预设**：参考实现是 6 只坐垫拿起/放下，用户指定其他交互物时按需求定义（用户没说先问）。
> 运行前提：**先关掉所有 UnrealEditor 进程**（否则编译报 `Unable to build while Live Coding is active`）。

## 目录约定（把本目录脚本复制到 `<项目工作目录>\scripts\` 后运行）

```text
<项目工作目录>\
├── scripts\          # 本目录脚本（blender_export_ue2.py / ue_build.py / ue_cushions.py / gen_hud.py / ...）
├── assets_v2\        # 导出的 GLB + export_info.json；ui\*.png（gen_hud.py 输出）
├── logs\             # ue_build.log / ue_cushions.log / fix_*.txt / inspect_*.txt
├── shots\  交付截图\  # 自检/实机截图
└── README_交付说明.md
```

脚本内 `HERE = os.path.dirname(__file__)`，`ASSETS = HERE\..\assets_v2`，日志写 `HERE\..\logs\`；默认输出/读取的是**脚本目录上一级**的 `assets_v2`（在 skill 源目录直接跑会写到 `scripts\assets_v2`，所以要先复制到项目的 `scripts\` 下）。

## 文件

| 文件 | 作用 | 要改的路径/常量 |
|---|---|---|
| `blender_export_ue2.py` | 在 Blender 场景上**只读**导出：`SM_YuejiRoom2.glb`（合并房间网格，按材质分 primitive，91–92k 面参考）、`SM_CushionRound.glb`（可交互基准物：参考为 `Cushion_Brown` 棕色坐垫，网格居中且物体放原点，导入 UE 后轴心=包围盒中心）、`SM_CushionPalette.glb`（4 个坐垫材质小色板，**不要摆进关卡**，只为让材质随导入进入 UE）、`SM_YuejiCollision.glb`（碰撞盒代理，单网格）、`export_info.json`（room bbox/面数/材质数 + 基准坐垫 center/size/materials + 6 只 cushions + BOXES 碰撞盒表） | 输出目录默认 `<脚本目录>/../assets_v2`，可用 `blender -b <场景>.blend --python blender_export_ue2.py -- <输出目录>` 覆盖；交互物筛选前缀 `Cushion_`、基准物常量 `cushion_name`（参考 `Cushion_Brown`）、`CUSHIONS` 列表按新场景改；**碰撞盒 `BOXES` 必须按新场景几何重新量取/改写**；贴图/材质槽顺序别乱 |
| `ue_build.py` | 读 `assets_v2` 的 4 个 GLB 与 `ui/*.png` 导入 UE、关 Nanite、建/开地图、房间 actor（`NoCollision`）、碰撞 actor（复杂碰撞 `BlockAll`、隐藏）、灯光、PPV、PlayerStart、WorldSettings、保存；**不生成可交互物**（由 `ue_cushions.py` 负责） | `HERE` 相对路径、`/Game/YuejiRoom`→`/Game/<Project>`、地图 `/Game/Maps/YuejiRoom`、灯光/PPV 坐标、`is_project_actor()` 的 tag/label/类名过滤（参考 tag `YuejiRoom`/`YuejiCollision`）、`game_mode` 类名 |
| `ue_cushions.py` | 参考实现：重新导入 `SM_YuejiRoom2.glb` 并逐槽赋回房间 actor 材质；导入/查找 `SM_CushionRound` 基准网格；按 `export_info.json.cushions` 生成 6 只 `AYuejiInteractable`（`location=(cx*100,-cy*100,cz*100)`，缩放用基准 `cushion.size`，`pick_box` 按尺寸，逐只赋坐垫材质）；清旧 `Cushion_*`/`YuejiCushion_*` 再生成；存盘 | `ASSETS`、`/Game/YuejiRoom`、交互类名 `unreal.YuejiInteractable`、材质名（`M_Cushion{Yellow,Cream,Brown,Beige}`）与材质查找目录顺序（`SM_CushionPalette`→`SM_CushionRound`→`SM_YuejiRoom2`→旧 `SM_YuejiRoom`）；新交互物按其位置/缩放/规则重写 |
| `gen_hud.py` | PIL 生成 HUD 9 张 PNG 到 `<脚本目录>/../assets_v2/ui/`（2× 超采样绘制再降采样；参考成品尺寸：T_HudHeader 980×136、提示条 500×78、Toast 380–480×64、T_HudEsc 760×64） | `OUT` 相对脚本无需改；**文字/图标/颜色/控件按新场景与需求改**（参考文字是悦己/坐垫专用） |
| `fix_nanite.py` | 兜底/诊断：把 `SM_YuejiRoom2` 的 Nanite 关掉并重建 LOD0 保存（正常 `ue_build.py`/`ue_cushions.py` 已关；用于复核或旧资产补救）；日志写 `<脚本目录>/../logs/fix_nanite.txt` | 资产路径 `/Game/YuejiRoom/SM_YuejiRoom2/StaticMeshes/SM_YuejiRoom2` 按新工程改 |
| `fix_led2.py` | 把 `M_LEDGlowEm`/`M_LEDSoftEm` 的发光常量调到参考亮度（(0.42,0.78,1.0)×85 / (0.66,0.89,1.0)×42）并 recompile+保存；**仅当新工程复用了这两个自发光材质时适用**；日志 `logs/fix_led2.txt` | 材质名/路径/数值常量 |
| `_run_game.ps1` | 杀旧进程→启游戏（`-game -windowed -ResX=1600 -ResY=900 -YuejiState`）→等窗口→置顶→可选等待后外部截屏→读 `Saved\demo_state.txt`/`Saved\autotest.log`；参数 `-Tag`、`-Wait`、`-Extra '-YuejiSelfTest'`、`-Keep`，以及 `-Root`、`-Exe`、`-Project`、`-Map`、`-WindowTitle`（`-Root` 默认=脚本目录上一级；`-Exe`/`-Project` 不传时按本机自动探测/参考默认，找不到会提示传入）；自检参数名随 C++ 改 | `$Root`、`$Exe`、`$Project`、`$Map`、`$WindowTitle` |
| `_inspect_map.py` | 诊断：`load_level(MAP_PATH)` 列出关卡 actor/组件/碰撞配置/bounds/材质槽 → `logs/inspect_map.txt` | `MAP_PATH`、交互类名 `unreal.YuejiInteractable` |
| `inspect_text3.py` | 诊断：`SM_YuejiRoom2`/`SM_YuejiRoom` 的 Nanite/面数/材质槽 15–17 的材质与槽名 → `logs/inspect_text3.txt` | 资产名/`/Game/YuejiRoom` 路径 |

## 运行顺序（参考；`$BL/$PY/$UE/$PROJ` 按本机实际填写）

```powershell
$BL   = 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'   # 参考 Blender 4.5.10
$PY   = 'D:\dsh\resources\runtime\primary-runtime\dependencies\python\python.exe'  # 自备含 Pillow 的 python
$UE   = 'D:\ue\UE_5.9'                                                   # 本机 UE 安装目录
$PROJ = 'D:\ue\YuejiRoom\YuejiRoom.uproject'                             # 本机新工程 uproject
# 0) 关掉旧进程（Build 前也必须关）
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
# 1) 从阶段 A 的 .blend（或任意 Blender 场景）导出 → 默认 脚本目录\..\assets_v2
& $BL -b '<场景>.blend' --python .\<脚本目录>\blender_export_ue2.py
#    （可选）& $BL -b '<场景>.blend' --python .\blender_export_ue2.py -- '<输出目录>'
# 2) 生成 HUD 贴图 → assets_v2\ui\
& $PY .\gen_hud.py
# 3) 首次编译或改了 C++/配置后（先关编辑器！）
& "$UE\Engine\Build\BatchFiles\Build.bat" YuejiRoomEditor Win64 Development -Project="$PROJ" -WaitMutex -FromMsBuild
# 4) 导入/建图（不需要开编辑器 UI）
& "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PROJ" -ExecutePythonScript="<本目录>\ue_build.py" -unattended -nosplash -nopause -stdout
# 5) 可交互物（参考实现：6 只坐垫；脚本自己会导入 SM_CushionRound/SM_CushionPalette）
& "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PROJ" -ExecutePythonScript="<本目录>\ue_cushions.py" -unattended -nosplash -nopause -stdout
# 6) 自检 + 截图
& powershell -NoProfile -ExecutionPolicy Bypass -File .\_run_game.ps1 -Tag st -Wait 28 -Extra '-YuejiSelfTest'
# 7) 查 <工程>\Saved\autotest.log 与 <工程>\Saved\SelfTestShots\*.png；改完重跑 3–6
```

- `SM_CushionRound.glb` 由 `blender_export_ue2.py` 直接生成（参考场景取 `Cushion_Brown` 居中到原点），**不需要**额外的 `fix_cushion.py`。
- **B 可脱离 A 单独调用**：输入任意 Blender 场景时，先重新勘察该场景（几何尺寸/材质/灯光/碰撞/交互物/出生点）并改写上述场景相关常量，再走 1–7；A 不是 B 的前置条件。
- `ue_build.py` 建图时先清 `is_project_actor()` 命中的旧 actor（本工程 tag/label/类/资产），不会误删别的工程 actor；重复运行安全。

## 换新项目「改名/复用」清单（stage-b）

1. **工程**：复制 `templates/ue-project/` 到新目录，改文件夹/`*.uproject`/`Source/<Project>`/`Config/Default*.ini` 里的名字与路径；`.uproject` 的 `Modules[].Name` 与 Source 目录名一致；`DefaultEngine.ini` 的 `GameDefaultMap`、`EditorStartupMap`、`GlobalDefaultGameMode` 指到新地图/新 GameMode；`DefaultInput.ini` 的 AxisMappings 名保持 `YuejiForward/YuejiRight`（或 C++ 同步改）。
2. **C++**：`Yueji*.h/.cpp` → `<Project>*.h/.cpp`；`AYuejiGameMode`/`AYuejiCharacter`/`AYuejiInteractable`/`AYuejiHUD` 类名与 `UCLASS`、`#include`、`IMPLEMENT_PRIMARY_GAME_MODULE` 一致；`YuejiGameMode.cpp`/`YuejiHUD.cpp` 的 `load_asset('/Game/YuejiRoom/…')` 路径改新工程资产路径（`LoadRoomMesh` 先试 Interchange 子目录路径 `/Game/<Project>/<Name>/StaticMeshes/<Name>.<Name>` 再试扁平路径）；自检常量/关卡 tag/actor 名（`YuejiRoom_Room`、`YuejiRoom_Collision`、`Cushion_*`；tag 为 `YuejiRoom`/`YuejiCollision`）同步；`kHeldOffset` 等按新交互物尺寸重算。
3. **脚本**：`blender_export_ue2.py` 的 `BOXES`/`cushion_name`/`CUSHIONS`/筛选前缀；`ue_build.py` 的 `/Game/YuejiRoom`、地图名、灯光坐标、`is_project_actor` 过滤；`ue_cushions.py` 的交互物生成；`fix_*.py`/`inspect_*.py` 的资产名；`_run_game.ps1` 的 `-Project/-Exe/-Root/-Map/-WindowTitle`；`gen_hud.py` 的文案/色板。用 `grep -r "Yueji\|35904\|yueji_ue_demo" .` 查残留（除 README 说明外）。
4. **素材**：`assets_v2/`（新导出的 GLB + `export_info.json` + `ui/`）、`logs/`、`shots/`、`交付截图/`。
5. **地图/tag**：`ue_build.py` 打在本工程 actor 上的 tag 与 C++ `EnsureWorld` 用的 tag 一致。
6. **README**：按最终日志/截图重写 `<项目工作目录>/README_交付说明.md`（骨架见 `templates/readme-stage-b-example.md`），并同步一份到工程目录。

## 说明

- 默认玩法范围固定：WASD + 鼠标视角 + 碰撞 + 按需求定义的交互 + HUD；不擅自加跳跃/背包/投掷/合成/音效/exe（用户明确要求才扩展）。
- 交互物、位置、规则由需求决定（参考实现只是坐垫拿起/放下）；用户没说先问。
- 每次 Build 前确保没有 UnrealEditor 进程；每次改 C++ 后必须重新 Build 才生效。
- 失败先查 `references/03-pitfalls.md` 的 B 表。
