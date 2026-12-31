# 【示例 · 历史交付】悦己阅读室 · UE 5.9 第一人称漫游 Demo — 交付说明

> 这是悦己阅读室（T18–T37）的**历史交付 README 示例**，只作「说明文档该写什么」的骨架参考。其中部分细节是当轮旧状态（如 `ue_build.py` 摆坐垫、旧资产 `SM_YuejiRoom`、`assets/` 目录等），当前约定以 `SKILL.md`、`references/02-stage-b-blender-to-ue.md`、`scripts/` 下脚本与 `scripts/stage-b/README.md` 为准：导出一组 `assets_v2` 资产（`SM_YuejiRoom2` / `SM_CushionRound` / `SM_CushionPalette` / `SM_YuejiCollision` + `export_info.json`）、`gen_hud.py` 输出到 `assets_v2/ui/`、`ue_build.py` 不生成交互物、`ue_cushions.py` 负责参考坐垫、tag 为 `YuejiRoom`/`YuejiCollision`；新项目按需改写并把实际路径/日志/截图写进 README。

> 把 Blender 里做好的「悦己阅读室」可编辑模型导入 Unreal Engine 5.9，做成能走、能看、能拿起/放下坐垫的第一人称 Demo。

---

## 1. 交付物在哪里

| 内容 | 位置 |
|---|---|
| **UE 工程（主交付）** | `D:\ue\YuejiRoom\YuejiRoom.uproject` |
| 关卡地图 | 工程内 `/Game/Maps/YuejiRoom`（已设为默认启动地图） |
| 房间模型 / 材质 / 纹理 | 工程内 `/Game/YuejiRoom/...`（20 个静态网格合并成 `SM_YuejiRoom`，103 个材质、若干贴图） |
| 碰撞体 | `/Game/YuejiRoom/SM_YuejiCollision/StaticMeshes/SM_YuejiCollision`（由 Blender 导出的房间几何体生成，复杂碰撞） |
| 可编辑源模型（Blender） | `ooosplat_work\blender_room\yueji_room.blend`、`YuejiRoom.glb`、9 张 1080p 渲染图 |
| 源素材 / 脚本 / 日志 | `yueji_ue_demo\`（assets、scripts、logs、shots） |
| 交付截图与自检结果 | `yueji_ue_demo\交付截图\`（01~06 新截图 + `00_全览拼版.jpg` + `自检结果_autotest.txt`） |

## 2. 怎么运行（两种方式，任选其一）

**方式 A：编辑器里点播放（推荐先这样看）**
1. 双击 `D:\ue\YuejiRoom\YuejiRoom.uproject`（UE 5.9 打开；首次打开可能等 1~3 分钟加载/编译）。
2. 编辑器打开后，点工具栏的 **播放（▶ Play）** 即进入第一人称漫游。
3. 想单独占满屏幕看，可在编辑器里选「播放 → 独立进程 / 新窗口」。

**方式 B：一键启动独立游戏窗口（不打开编辑器界面）**
- 双击 `yueji_ue_demo\运行_YuejiRoom.bat`（或 `D:\ue\YuejiRoom\运行_YuejiRoom.bat`）。
- 或命令行：
  ```
  "D:\ue\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" "D:\ue\YuejiRoom\YuejiRoom.uproject" /Game/Maps/YuejiRoom -game -windowed -ResX=1600 -ResY=900
  ```
- 第一次启动会编译着色器 / 加载资源，窗口可能先黑几秒，属正常；耐心等 10~20 秒。

> 说明：这是 Development 配置的工程（不是打包后的独立 exe），所以「玩」的时候需要本机装了 UE 5.9（已装：`D:\ue\UE_5.9`）。要发给没有 UE 的电脑，需要再做一步「打包（Package）」，见文末待确认。

## 3. 操作方式

| 操作 | 按键 |
|---|---|
| 移动 | `W` 前、`S` 后、`A` 左、`D` 右 |
| 转视角 | 移动鼠标（点击游戏画面后鼠标会被锁定，`Esc` 释放；再点画面回到漫游） |
| 拿起 / 放下坐垫 | `E` 或 **鼠标左键**（需要准星对准坐垫，右上角会出现「对准坐垫再按 E」提示） |
| 退出 | 关窗口，或 `Alt+F4` |

- 坐起拿起后坐垫在右手前方；放下时会自动找地面落点（地面/窗台等，不允许悬空放在书架里）。
- 画面左上角常驻操作说明卡片；屏幕中间有准星；右上角为交互提示条。

## 4. 已实现内容（对照需求逐项）

1. **模型/材质/缩放/朝向正确导入**：Blender 场景（1057 对象 / 54.9k 三角面）经 GLB 导入 UE，合并为一个 `SM_YuejiRoom`（保留 61 个材质槽）；朝向、比例与 Blender 源模型一致（1 UE 单位 = 1cm；房间 7.5m×9.7m×2.72m）。
2. **光照/氛围**：窗侧主光 + 追光 + 射灯/筒灯（导入的 14 盏点光按方向拆成 12 盏 + 2 盏补光）+ 天光 + 后处理自动曝光；整体为暖调室内光，白天窗外无天空（见已知限制）。
3. **第一人称控制**：C++ 编写的 `AYuejiCharacter`（`WASD` 移动 420cm/s、鼠标视角、俯仰限制 ±80°、平滑加减速；鼠标上移=抬头、下移=低头——上/下方向已按你的反馈修正）。
4. **完整碰撞**：自建碰撞体 47,244 三角面（墙/地板/天花板/书架/长凳/花箱/窗台/矮台等），玩家胶囊半径 32cm、高 176cm；自检显示：书架前被挡、长凳前被挡、窗前被挡、全程不掉出房间。
5. **E 键「拿起—放下」坐垫交互**：长凳上 6 只坐垫（黄 / 白 / 棕 / 米 / 浅褐 / 米白）现在**全部可交互**，准星对准任意一只即出现「拿起坐垫」提示；按 E 或鼠标左键拿起（约 0.22 秒缓动到右下角持握位置，并随视角轻微晃动），再按 E/左键放下（约 0.18 秒缓动，落到地面/台面等合法位置），并弹出提示。
6. **HUD 提示**：左上操作说明卡片、准星、右上交互提示、Toast（欢迎语 / 已拿起 / 已放下 / 这里放不下，换个空地再试）。
7. **实际启动测试并修错**：内置自动自检（`-YuejiSelfTest` 参数），7 个步骤全部 PASS（见下）。

### 自动自检结果（`D:\ue\YuejiRoom\Saved\autotest.log`，2026-12-26 晚最终一次）

```
SELFTEST_START
STEP0 spawn at entrance (10,-90) yaw -90
STEP1 forward: pos=10.0,-516.7,86.1 moved=426.7cm PASS
STEP2 strafe to shelf: pos=109.9,-300.0,86.2 blocked_by_shelf=yes PASS
STEP3 walk into bench: pos=-92.9,-400.0,86.1 bench_front~-125 blocked=yes PASS
STEP4 aim at cushion: can_pick=1 (expect 1) PASS
STEP5 pick: holding=1 cushion_pos=51.2,-394.0,121.9 PASS
STEP6 drop: holding=0 dropped_pos=0.0,-400.0,4.6 on_floor=yes PASS
STEP7 walk to window: pos=0.0,-566.9,86.1 inside_room=yes PASS
SELFTEST_DONE clock=14.33 fps=54.1
```

### 本轮修复（12-26 晚，针对你反馈的三点）

1. **鼠标上下视角反了** → 已改：`YuejiCharacter.cpp` 的 `OnLookUp` 由 `Pitch -= V*sens` 改为 `Pitch += V*sens`（UE 里鼠标上移 `MouseY` 为正），现在上移抬头、下移低头。
2. **坐垫位置与拿起时不符 / 只能拿一只** → 根因有两个：
   - 之前只有 1 只棕色坐垫是「可交互对象」，另外 5 只只是静态摆设 → 现在 6 只全部为 `AYuejiInteractable`，可逐只拿起/放下；
   - 旧坐垫网格 `SM_Cushion` 在导出时把「世界坐标位置」烘进了网格节点，导致拿在手里/放下时位置偏移 → 重新导出居中原点的 `SM_CushionRound.glb` 并替换 6 只坐垫的网格，拿起点 = 你看的那只，放下点 = 准星下方。
3. **没有拿起 / 放下动画** → 已加：拿起 0.22s、放下 0.18s 的缓动位移 + 轻微弧线（先抬后落），持握时随视角/行走有轻微呼吸晃动；持握位置改为相对视线固定（屏幕右下角，顶面朝你），手机方向不再错位。
4. 自检新增 6 张自动截图（`D:\ue\YuejiRoom\Saved\SelfTestShots\`，同步到 `交付截图\`）：01 起点全景、02 对准坐垫、03 拿起、04 放下、05 走向窗边、06 窗边回望。

> 说明：自检通过命令行参数 `-YuejiSelfTest` 启动游戏时自动执行；平时正常启动不会进入自检。

### 补充修复（12-26 晚 · 墙面文字与灯带）

- **现象**：墙上标语「悦己·悦人·悦事·悦境·悦心」和副标题几乎看不见，只剩几块紫色碎片。
- **根因**：新房间网格 `SM_YuejiRoom2` 的 **Nanite 仍处于开启状态**（导入脚本里关闭设置未生效，LOD0 只剩 4,219 面的兜底网格），Nanite 路径下这批薄的 3D 文字没有正常渲染；文字几何与材质本身都在资产里（`M_PurpleText` 22,112 三角面、`M_PurpleSmall` 16,192 三角面，位置/法线均正确）。
- **修复**：`scripts/fix_nanite.py` 关闭 `SM_YuejiRoom2` 的 Nanite（LOD0 从 4,219 面恢复为 **92,102 面 / 84,773 顶点**）并保存；重跑自检后墙面标语与副标题完整显示。
- **顺带修灯带**：面板发光边、长凳下沿灯带原本是暗色线条，现新建发光材质 `M_LEDGlowEm` / `M_LEDSoftEm` 并赋到房间材质槽 13/14，墙面板轮廓与长凳下沿恢复青蓝色发光带，更接近 Blender 源效果。
- 截图已同步更新（`交付截图\01~06` + `00_全览拼版.jpg`）。

## 5. 与原参考视频/Blender 源的差异（已知限制，如实说明）

1. **窗外景色**：Blender 源模型窗外有城市/天空贴图，但 UE 里窗外为「暗色玻璃 + 室内射灯倒影」效果——尝试过给窗外加自发光天空面片/材质，窗洞内仍显示为暗色；不影响室内漫游，但白天场景下窗外偏暗。
2. **玻璃/窗帘**：导入时透明材质被 UE 转为不透明/半透明参数近似，玻璃在室内看是暖色反光。
3. **光照是近似还原**：Blender 的灯光在 UE 里用同位置的 UE 灯（RectLight/PointLight/SpotLight）重建，色温/强度经过调参，明暗关系与 Blender 渲染不完全一致（更暖、高光更亮）。
4. **搬运物体只支持坐垫**：书架上的书、摆件均为静态模型，不可拿起。
5. **无音效/BGM**。
6. **未做打包**：当前是工程 + 编辑器运行；要脱离 UE 5.9 分发需打包（未做，原因：本机打包耗时较长且之前任务被调整方向）。

## 6. 想改的话改哪里

- 角色逻辑（移动/视角/拾取/自检）：`D:\ue\YuejiRoom\Source\YuejiRoom\YuejiCharacter.cpp`、`YuejiGameMode.cpp`、`YuejiHUD.cpp`
- 建造关卡脚本（可重跑重建整张图）：`yueji_ue_demo\scripts\ue_build.py`（导入模型、建光照、摆坐垫、建 PlayerStart、设置 GameMode）
- 自检脚本：`YuejiCharacter.cpp` 里 `TickSelfTest()`；启动参数 `-YuejiSelfTest`
- 材质/贴图源：` ooosplat_work\blender_room\tex\`；Blender 源文件 `yueji_room.blend`
- 一键启动：`运行_YuejiRoom.bat`

## 7. 待确认事项（需要你拍板）

1. **要不要打包成独立 exe？**（用 UE 的 Packaging 输出一个几十 GB 的 Windows 包，可不装 UE 直接双击玩；耗时较长，需要你确认再做）
2. **窗外景色要不要补？**（可接受当前「暗色反光玻璃」就保持；想要白天明亮窗外，需要另做一套窗外背景/天空材质方案）
3. **要不要做「多物体搬运」**（书、花瓶、其他坐垫也可拿起）或**加音效**？
4. **是否需要一份「打包版」发给同学/老师**（脱离本机 UE 环境）？

---

*生成日期：2026-12-26；UE 5.9；工程：`D:\ue\YuejiRoom`；房间模型来源：Blender 重建模型（见 `ooosplat_work\blender_room`）*
