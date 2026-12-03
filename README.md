# 霓虹魔法街区 · P0 场景试制

一个可实际游玩的 3D 实时 WebGL 霓虹魔法街区试制原型（独立项目目录，不依赖其他游戏模块），用于验证温暖幻想都市的美术氛围、建筑与 PBR 材质层次、双视角探索以及三项核心魔法互动。

## 快速启动

本游戏为纯静态 HTML5 + Three.js（本地内置 `src/vendor/`，无外部 CDN 依赖），任选一种本地 HTTP 服务启动：

```bash
# 方式 1：Python 3（推荐）
cd games/neon-magic-district
python3 -m http.server 8080
# 浏览器打开 http://localhost:8080

# 方式 2：Node.js
npx serve games/neon-magic-district -l 8080
```

支持 URL 参数快速切换画质：`?q=high`（高画质，默认）或 `?q=low`（低画质，移动端/低配流畅优先）。

## 操作方式

- **电脑键鼠**：
  - `W A S D` / 方向键：行走（按住 `Shift` 轻跑）
  - `E` / `空格`：触发魔法互动（搭乘/下鱼、触发弹跳花）
  - 鼠标左键拖动：旋转观察视角（斜俯视下按住 `Shift` + 拖动可平移，点击地面可自动行走前往）
  - 滚轮：缩放景距
  - `V`：快速切换 **第三人称漫步** / **斜俯视全局** 双视角
- **手机触控**：
  - 左下虚拟摇杆：移动
  - 右侧空白区域拖动：旋转视角
  - 右下发光按钮：在可互动范围亮起，点击触发魔法互动
  - 顶部右上角按钮：切换视角、静音、画质与音量设置、操作指南

## 目录结构

```text
games/neon-magic-district/
├── index.html                  # 游戏入口与移动端优先 HUD
├── src/
│   ├── main.js                 # 渲染管线、双视角相机、输入、存档与状态循环
│   ├── world.js                # 街区建筑、雨后路面、广场、侧巷、二层连廊、屋顶与灯光
│   ├── magic.js                # 三大核心魔法互动（空中霓虹鱼、弹跳花、发光长带）
│   ├── character.js            # 比例协调的占位旅人角色与步幅同步动画
│   ├── collision.js            # 多层可行走平台、阶梯、长带高度与安全复位
│   ├── textures.js             # 程序化 PBR 湿滑路面/石材/砖墙/木平台/霓虹招牌贴图
│   ├── ambient.js              # 远景高架电车、侧巷摇曳灯笼、呼吸灯牌与魔法微粒
│   ├── audio.js                # Web Audio 程序化城市环境音与魔法交互音效
│   ├── style.css               # 夜间暖调毛玻璃 HUD 样式
│   └── vendor/                 # 本地内置 Three.js 运行库（MIT）
├── assets/glb/                 # Blender 4.0 导出的运行时 3D 模型（.glb）
├── source/blender/             # Blender 源文件（.blend）、建模导出脚本与说明
├── screenshots/                # 实机运行截图与自动化验证报告
├── tools/verify_and_shoot.py   # Playwright 自动化验收与截图脚本
└── docs/DELIVERY_REPORT.md     # 交付清单、实测性能记录、素材许可与后续建议
```
