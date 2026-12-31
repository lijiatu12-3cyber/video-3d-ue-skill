# UE 工程模板（从 YuejiRoom 抽出；参考环境 UE 5.9，版本与路径按本机适配）

> 把「悦己阅读室」的 C++/配置模板 + 参考玩法（WASD+鼠标、E 拿起/放下坐垫、HUD、自动自检、实机截图）迁到新场景。
> 参考实现：`D:\ue\YuejiRoom`（完整可运行）。**新项目不要直接改它**，复制一份改。
> 玩法范围：移动/视角/碰撞/交互/HUD 为默认；交互物按需求定义（本模板只是坐垫参考实现，用户指定其他交互物时按需求改）。B 阶段可脱离 A 独立调用：输入任意 Blender 场景时先重新勘察场景、改下方场景相关常量。

## 模板里有什么

```
ue-project/
├─ YuejiRoom.uproject          # 引擎关联 5.9 / 插件 / 模块
├─ Config/
│  ├─ DefaultEngine.ini        # 渲染器、GameDefaultMap、GlobalDefaultGameMode、r.Shadow.Virtual.Enable 等
│  ├─ DefaultGame.ini
│  └─ DefaultInput.ini         # YuejiForward / YuejiRight 轴映射（WASD + 方向键）
└─ Source/
   ├─ YuejiRoom.Target.cs / YuejiRoomEditor.Target.cs
   └─ YuejiRoom/
      ├─ YuejiRoom.Build.cs
      ├─ YuejiRoom.cpp                          # IMPLEMENT_PRIMARY_GAME_MODULE（模板无单独 .h）
      ├─ YuejiGameMode.h/.cpp                   # 默认 Pawn=AYuejiCharacter；GameMode 兜底 spawn 房间 SM_YuejiRoom2(tag YuejiRoom)/碰撞 SM_YuejiCollision(tag YuejiCollision)/1 只 SM_CushionRound/PlayerStart/灯光兜底
      ├─ YuejiCharacter.h/.cpp                  # 第一人称角色：移动/视角/拿起放下/自检/持握动画
      ├─ YuejiInteractable.h/.cpp               # 可拿取坐垫 actor（PickBox + Mesh 组件；tag YuejiCushion）
      └─ YuejiHUD.h/.cpp                        # AHUD Canvas HUD（DrawHUD；9 张 PNG 贴图）+ toast + 准星
```

## 新项目「改名/复用」清单

1. **复制**：把 `templates/ue-project/` 复制到 `<工程目录>\<Project>\`（参考 `D:\ue\<Project>\`），改文件夹名为 `<Project>`。
2. **改名**（全局替换 `YuejiRoom`→`<Project>`、`Yueji`→`<Prefix>`）：
   - `YuejiRoom.uproject`：`Modules[].Name`、`Plugins`（如需要）、`EngineAssociation` 保持 5.9；
   - `Source/YuejiRoom.Target.cs`、`YuejiRoomEditor.Target.cs`：类名 `YuejiRoomTarget` / `YuejiRoomEditorTarget` 与模块名一起改；
   - `Source/YuejiRoom/` 目录名、`YuejiRoom.Build.cs`、`YuejiRoom.cpp/.h` 的 `IMPLEMENT_PRIMARY_GAME_MODULE` 模块名；
   - `YuejiGameMode`/`YuejiCharacter`/`YuejiInteractable`/`YuejiHUD` 类名、`#include "Yueji*.h"`、`UCLASS`；`AYuejiGameMode` 的默认 Pawn、`HUDClass`。
     - 建议统一前缀（如 `AYueji*`→`A<Prefix>*`）并 `grep -r "Yueji"` 清残留。
3. **资产路径**：`YuejiGameMode.cpp` / `YuejiHUD.cpp` 里 `load_asset('/Game/YuejiRoom/…')` → `/Game/<Project>/…`；`LoadRoomMesh` 先试 Interchange 路径 `/Game/<Project>/<Name>/StaticMeshes/<Name>.<Name>` 再试扁平 `/Game/<Project>/<Name>.<Name>`；`SM_YuejiRoom2`、`SM_CushionRound`、`M_*`、`T_*` 资产名按实际导入名；`EnsureWorld` 用的 actor tag 实际是 `YuejiRoom`（房间）、`YuejiCollision`（碰撞）、交互物 `YuejiCushion`，与 `ue_build.py`/`ue_cushions.py` 一致（旧文档写的 `yueji_room_collision` 已废弃）。
4. **Config**：
   - `DefaultEngine.ini`：`GameDefaultMap=/Game/Maps/<Map>`、`GlobalDefaultGameMode=/Script/<Project>.<Prefix>GameMode`、`EditorStartupMap`、渲染开关（`r.Shadow.Virtual.Enable=0`、`r.AntiAliasingMethod`、Lumen 相关保持参考值）、`[/Script/Engine.InputSettings]` 默认轴设置；
   - `DefaultInput.ini`：`AxisMappings` 的 `YuejiForward/YuejiRight` 名与 C++ `BindAxis` 一致；鼠标轴用 `BindAxisKey`；
   - `DefaultGame.ini`：项目名/版本等。
5. **自检常量**（`YuejiCharacter.cpp`）：`TickSelfTest()` 内 STEP0–STEP8 的传送坐标/朝向、`TestPos0/TestPos1`、碰撞/落地判断阈值按新场景重写（参考 `references/02` 的 STEP 表）；持握常量 `kEyeHeight`(72)、`kPickReach`(270)、`kInteractCooldown`(0.28)、`kPickAnimDur`(0.30)、`kDropAnimDur`(0.26)、`kHeldOffset`(56,22,-12)、`kHeldPitchRel`(38)、`kHeldYawOffset`(-12)、`kHeldRoll`(10)、`Reaches`(95/80/65/55) 按新交互物改；截图目录 `FPaths::ProjectSavedDir()/SelfTestShots`，日志写 `Saved/autotest.log`（`GLog` 不存在，改用 `AppendLog/SavedFile` 写法），实时状态写 `Saved/demo_state.txt`。
6. **关卡**：新地图 `/Game/Maps/<Map>` 由 `ue_build.py` 生成（房间 SM_YuejiRoom2 + 碰撞 SM_YuejiCollision + 灯光/PPV/PlayerStart/GameMode），再跑 `ue_cushions.py` 生成交互物（参考 6 只 `AYuejiInteractable`）；房间 actor 为 `NoCollision`（tag `YuejiRoom`），碰撞 actor 为复杂碰撞 `BlockAll`（tag `YuejiCollision`，隐藏）；地板碰撞由碰撞 GLB 提供；走廊/门按新场景。
7. **Build**（改 C++/配置后必须）：
   ```powershell
   Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
   & "<UE安装目录>\Engine\Build\BatchFiles\Build.bat" <Project>Editor Win64 Development -Project="<工程目录>\<Project>.uproject" -WaitMutex -FromMsBuild
   ```
   或 `"<UE安装目录>\Engine\Build\BatchFiles\Build.bat"` 用编辑器 `Tools > Refresh/Compile`；构建日志看 `logs/build_out.txt`。
8. **运行**：双击 `运行_<Project>.bat` 或
   `"<UE安装目录>\Engine\Binaries\Win64\UnrealEditor.exe" "<工程目录>\<Project>.uproject" /Game/Maps/<Map> -game -windowed -ResX=1600 -ResY=900`
   （首次编译着色器 10–20s；早先有 Target Upgrade 弹窗点确认即可）。
9. **打包（可选，给没装 UE 的电脑）**：用 `RunUAT BuildCookRun -project=… -platform=Win64 -clientconfig=Shipping -cook -build -stage -pak -archive -archivedirectory=…`；参考实现未做，需在 `Config` 补 `[/Script/EngineSettings.GameMapsSettings]` 等。

## 玩法说明（模板自带 = 悦己参考实现）

| 操作 | 按键 / 行为 |
|---|---|
| 移动 | `W/S/A/D`（或方向键）；速度 300cm/s，胶囊 32/84，眼高 72，最大台阶 34，可行走角 50° |
| 视野 | 鼠标（`MouseX` 转 yaw，`MouseY` 俯仰；上移抬头，clamp ±78°）；FOV 88 |
| 交互 | 对准（270cm 内，视线命中 `AYuejiInteractable` 的 PickBox 或 Mesh）→ 准星金环 + 胶囊提示「E 拿起坐垫」；`E` 或鼠标左键拿起；再按 `E`/左键放下 |
| 拿起 | 缓动 0.30s 到右下持握位（相机局部 `(56,22,-12)`，俯仰 +38°、偏航 -12°、滚转 +10°），持握时轻微呼吸晃动；HUD 变「E 放下坐垫」 |
| 放下 | 从眼高 185cm 向下取落点，`Reach=95/80/65/55`；要求落在朝上的面（`Normal.Z≥0.6`）且不与其他碰撞体重叠（Box 18×18×4.2）；缓动 0.26s + 弧线 + Slerp 回正；失败 toast「这里放不下，换个空地再试」 |
| 空闲 | 0.28s 冷却；准星在可交互目标上变金环；toast 1.6s 消失（「已拿起坐垫·再按 E 放下」「已放下坐垫」「对准坐垫再按 E」等） |
| 自动自检（`-YuejiSelfTest`） | 参考 STEP：STEP0 出生(10,-90) → STEP1 前进 → STEP2 侧移到书架被挡 → STEP3 走向长凳被挡 → STEP4 对准坐垫 → STEP5 拿起 → STEP6 放到地面 → STEP7 走到窗边在室内 → 收尾；输出 `Saved/autotest.log`（PASS/FAIL + 数值 + fps）与 `Saved/SelfTestShots/*.png`（参考 6 张）；同时写 `Saved/demo_state.txt` 实时状态（pos/yaw/pitch/held/canpick/fps/cushion/toast）；**新场景必须重写 TickSelfTest** |
| HUD | **AHUD Canvas 绘制**（`YuejiHUD.cpp` 的 `DrawHUD()`，非 Slate）9 张 PNG（`<脚本目录>/../assets_v2/ui/`）：Header 980×136（标题/操作提示）、Pick 胶囊 500×78、Toast ×4、Crosshair ×3（普通/可拿/持握）；`gen_hud.py` 生成（2x 超采样后降采样） |

> 模板里自检坐标/朝向/坐垫位置是「悦己阅读室」的；换场景必须改 STEP 表（参考 `references/02-stage-b-blender-to-ue.md` 的 STEP0–8 常量），否则自检会 FAIL。
