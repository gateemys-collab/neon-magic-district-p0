# Blender 4.0 资产制作与导出说明

本目录保存 **霓虹魔法街区（P0）** 的所有 Blender 源文件（`.blend`）与自动化建模/导出脚本（`build_assets.py`），与运行期资源 `assets/glb/` 分离组织，便于后续美术迭代与替换。

## 资产清单

| 源文件 | 导出运行资源 | 用途说明 |
|---|---|---|
| `hero_building_corner.blend` | `assets/glb/hero_building_corner.glb` | 主街核心转角建筑（星灯工坊）：带倒角石柱、内退发光橱窗与吊灯、3D窗框窗台、二层檐口、屋顶玻璃花房与招牌支架 |
| `neon_fish.blend` | `assets/glb/neon_fish.glb` | 空中霓虹鱼：半透明流线光体 + 发光霓虹肋条 + 独立枢轴尾鳍/胸鳍（`TailFinPivot` / `LeftFinPivot` / `RightFinPivot`）与背脊乘骑鞍座 |
| `bounce_flower.blend` | `assets/glb/bounce_flower.glb` | 街心广场弹跳花：八角石材花坛 + 8片独立枢轴花瓣（`PetalPivot_0..7`）+ 可伸缩发光花心垫（`CenterPadPivot`） |
| `boarding_dock.blend` | `assets/glb/boarding_dock.glb` | 魔法候乘平台：斜坡玻璃雨棚、发光导引柱与站台踏步 |
| `landmark_spire.blend` | `assets/glb/landmark_spire.glb` | 远景地标（星穹塔）：退台式轮廓、发光纵肋与多层环冠 |
| `street_lamp.blend` | `assets/glb/street_lamp.glb` | 暖光街灯：铁艺支架与磨砂暖光灯罩 |

## 重新生成与导出命令

环境要求：Blender 4.0+（Linux 下需安装 `python3-numpy` 供内置 `io_scene_gltf2` 导出器使用）。

在仓库根目录运行：

```bash
blender --background --python games/neon-magic-district/source/blender/build_assets.py
```

脚本会自动重新生成所有 `.blend` 源文件，并以 Y-up、应用变换、保留法线与 UV、内嵌 PBR 材质的参数导出为 `games/neon-magic-district/assets/glb/*.glb`。

## 手工微调流程

1. 使用 Blender 4.0+ 打开任意 `.blend` 文件修改造型、倒角或材质。
2. 保持交互节点命名不变（如 `TailFinPivot`、`LeftFinPivot`、`RightFinPivot`、`CenterPadPivot`、`PetalPivot_0..7`），确保 Three.js 动画绑定正常工作。
3. 通过 `File -> Export -> glTF 2.0 (.glb)`，勾选 `+Y Up` 与 `Apply Modifiers`，覆盖导出至 `assets/glb/` 对应文件。
