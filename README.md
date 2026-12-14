<div align="center">
  <img src="docs/assets/banner.svg" alt="HTMLMotion Studio" width="100%">
</div>

# HTMLMotion Studio

**用 HTML 做动画，导出成视频。**
写一个确定性的 HTML 页面，在浏览器里实时预览，再用一条命令离线导出为 1080p MP4。

> **HTMLMotion Studio** 是一套代码驱动的通用动画制作/渲染工具链：画面内容完全由你写的 HTML / Canvas / SVG / CSS / JavaScript 决定，音频是可选项。MV 只是众多用途之一。

不需要前端框架、不需要录屏、不需要 WebCodecs 兼容层，也不会上传任何素材。导出器只使用三样东西：**Python 标准库 + Chromium 无头浏览器 + ffmpeg**。

[示例动画（CI 构建产物）](#github-上直接运行) · [ORBIT 示例](examples/orbit-demo/) · [DOM / SVG 示例](examples/dom-poster/) · [文档](docs/authoring.md)

---

## 为什么是“逐帧渲染”而不是“录屏”

实时录屏的速度取决于电脑性能：掉一帧，音画就会漂移；切到后台，浏览器还可能降频。HTMLMotion Studio 换了一个思路：

1. 页面暴露 `window.htmlmotion.renderAt(t)`，只根据秒数 `t` 画出这一帧；
2. 导出器通过 Chrome DevTools Protocol 逐帧调用它，并抓取完整页面截图；
3. 截图直接送进 ffmpeg 的管道，与可选的音轨合成为 H.264 + AAC 的 MP4。

输出始终是稳定的固定帧率，**画面慢不慢于渲染速度无关**：第 50 帧永远对应第 50/30 秒。

## 特性

- **Canvas 运行时**：`runtime/htmlmotion.js` 提供全屏舞台、可选的音频时间线、播放控制、键盘快捷键，以及导出契约。
- **不限于 Canvas**：任何 DOM / SVG / CSS 页面，只要实现 `renderAt(t)` 都能被同一个导出器逐帧截图。
- **一个命令导出**：`htmlmotion export .` 自动找浏览器、启动本地静态服务器、逐帧渲染、合成 MP4。
- **项目文件**：`htmlmotion.project.json` 管理尺寸、帧率、时长、音频、CRF 和输出路径。
- **轻量、可移植**：导出器只有 Python 标准库，不依赖 Selenium / Puppeteer / Playwright。
- **完全离线**：运行时不发任何外部请求；导出时只访问本机静态服务器与本地工具。
- **GitHub 就绪**：内置 CI（单元测试 + 真实冒烟导出 + 构建产物）和 GitHub Pages 演示部署。

## 适用场景：不止 MV

HTMLMotion Studio 是代码驱动的动画制作/渲染工具链，不包含任何 MV 专用的画面、素材或时间线逻辑：

| 类型 | 例子 |
| --- | --- |
| 片头 / 频道包装 | 标题序列、栏目片头、片尾卡、Logo 演绎 |
| 动态图形 | 动态海报、信息图、数据故事、图表动画 |
| 讲解内容 | 教程、产品说明、科普短片、要点/字幕动画 |
| 界面动效 | 产品演示、UI 原型动效、加载动画、循环转场 |
| 纯视觉动画 | 无声短片、循环背景、GIF 风格短片 |
| 音乐相关 | 音乐可视化、节奏动画、MV |

声音不是必需项：项目配置里的 `audio` 可以不写或写 `null`，也可以在导出时加 `--silent`。时长、尺寸、帧率、片段范围和是否带音轨都是每个项目独立的配置。

## 快速开始

需要：

- **Python 3.9+**（仅标准库）
- **Chromium 系浏览器**：Chrome / Chromium / Edge（建议 112+，需要 `--headless=new`）
- **ffmpeg**（需要 `libx264` 与 `aac` 编码器）

```bash
git clone <你的仓库地址> htmlmotion-studio
cd htmlmotion-studio

# 1. 检查环境
python bin/htmlmotion doctor

# 2. 新建一个可运行项目（复制 ORBIT 模板）
python bin/htmlmotion init my-film

# 3. 浏览器预览
python bin/htmlmotion preview my-film

# 4. 导出 MP4（默认输出在 my-film/dist/）
python bin/htmlmotion export my-film
```

Windows 下也可以用 `bin\htmlmotion.cmd`。如果 `python` 命令不存在，用 `py -3 bin\htmlmotion ...`。

### 浏览器和 ffmpeg 不在 PATH 里？

```powershell
# PowerShell
$env:HTMLMOTION_CHROME = "C:\Program Files\Google\Chrome\Application\chrome.exe"
$env:HTMLMOTION_FFMPEG  = "C:\Tools\ffmpeg\bin\ffmpeg.exe"
python bin/htmlmotion doctor
```

```bash
# bash / zsh
export HTMLMOTION_CHROME=/usr/bin/google-chrome
export HTMLMOTION_FFMPEG=/usr/bin/ffmpeg
```

也可以每次传 `--chrome PATH` / `--ffmpeg PATH`。工具查找顺序：命令行参数 → 环境变量 → 常见安装位置 / `PATH`。

## 内置示例

| 示例 | 入口 | 技术 | 输出 |
| --- | --- | --- | --- |
| **ORBIT** | [`examples/orbit-demo/`](examples/orbit-demo/) | Canvas 2D + HTMLMotion Runtime + 原创合成音轨 | 14 秒 · 1920×1080 · 30fps · 有音轨 |
| **DOM POSTER** | [`examples/dom-poster/`](examples/dom-poster/) | SVG / DOM / CSS，不使用 Canvas | 9 秒 · 1920×1080 · 30fps · 静音 |

两个示例都可以直接打开浏览，也可以用 CLI 导出：

```bash
# 先导出一小段，速度很快，适合调画面
python bin/htmlmotion export examples/orbit-demo --start 0 --end 3 --out out/orbit-preview.mp4
python bin/htmlmotion export examples/dom-poster --start 0 --end 2 --out out/dom-preview.mp4
```

ORBIT 的示例音轨由 [`tools/make_demo_score.py`](tools/make_demo_score.py) 使用 Python 标准库合成，120 BPM，14 秒；它和画面代码一样是纯时间函数，可以自由修改。

## 写自己的动画

### 方式 A：Canvas + 运行时（推荐）

```html
<!doctype html>
<meta charset="utf-8">
<canvas></canvas>
<script src="htmlmotion.js"></script>
<script>
HTMLMotion.create({
  width: 1920, height: 1080, fps: 30, duration: 12,
  audio: 'audio/score.mp3',          // 可选；匹配时长
  title: 'My film',
  render(ctx, t, env) {
    // 只依赖 t 绘制；不要用 Date.now() / Math.random()
    // env = { width, height, fps, duration, time, progress }
    ctx.fillStyle = '#07101f';
    ctx.fillRect(0, 0, 1920, 1080);
    ctx.fillStyle = '#ffc857';
    ctx.beginPath();
    ctx.arc(960, 540, 80 + 30 * Math.sin(t * Math.PI), 0, Math.PI * 2);
    ctx.fill();
  }
});
</script>
```

`HTMLMotion.create` 会自动创建全屏舞台、播放条、音画同步预览，并暴露导出所需的 `window.htmlmotion`。运行时文件在 [`runtime/htmlmotion.js`](runtime/htmlmotion.js)，新建项目时 `htmlmotion init` 会把它复制到项目根目录。

> 页面需要从本地 HTTP 服务打开以播放音频；`htmlmotion preview` 会启动这样的服务器（并支持 Range，可拖动进度）。

### 方式 B：任意 DOM / SVG，实现契约

```html
<script>
window.htmlmotion = {
  duration: 8,
  renderAt(t) {
    // 根据 t 更新 DOM / SVG / CSS 状态
    document.querySelector('#ring').style.transform = `rotate(${t * 40}deg)`;
  },
  setExportMode(on) {
    // 可选：导出时暂停自己的预览循环并隐藏预览 UI
  }
};
</script>
```

导出器会调用 `renderAt(t)`，等待两帧浏览器绘制，然后截图。细节、字段表、字体与确定性注意事项见 **[docs/authoring.md](docs/authoring.md)**。

## 项目配置

在项目根目录放一个 `htmlmotion.project.json`：

```json
{
  "name": "orbit-demo",
  "title": "ORBIT — a tiny HTML film",
  "artist": "HTMLMotion Studio",
  "entry": "index.html",
  "width": 1920,
  "height": 1080,
  "fps": 30,
  "duration": 14.0,
  "audio": "audio/score.mp3",
  "output": "dist/orbit-demo.mp4",
  "crf": 18,
  "preset": "medium",
  "quality": 92
}
```

- 路径相对于**项目目录**。
- `audio` 可以省略以使用页面里的 `htmlmotion.audio`，也可以显式写 `null` 表示静音。
- 命令行参数优先级高于配置文件：`--width`、`--height`、`--fps`、`--duration`、`--start`、`--end`、`--audio`、`--silent`、`--out`、`--crf`、`--preset`、`--quality`。
- 也可以直接传一个 HTML 文件给 `export`，无需配置文件（此时尺寸/帧率/时长来自页面或命令行）。

完整字段和参数说明见 **[docs/export.md](docs/export.md)**。

## CLI 一览

```text
htmlmotion init <dir> [--force]
htmlmotion preview <target> [--port 4173] [--no-open]
htmlmotion doctor [--chrome PATH] [--ffmpeg PATH]
htmlmotion export <target> [--out FILE] [--audio FILE | --silent]
                       [--width N] [--height N] [--fps N]
                       [--duration SEC] [--start SEC] [--end SEC]
                       [--crf N] [--preset NAME] [--quality N]
                       [--chrome PATH] [--ffmpeg PATH]
                       [--chrome-arg ARG ...]
```

`<target>` 可以是项目目录、`htmlmotion.project.json` 或一个 `.html` 文件。

## GitHub 上直接运行

这个仓库已经按“克隆 / 上传后即可发布”的方式组织好：

```text
README.md  LICENSE  CHANGELOG.md  CONTRIBUTING.md
.github/workflows/ci.yml     # 单测 + 两个示例的真实冒烟导出；产物上传为 Artifact
.github/workflows/pages.yml  # 把 site/ 和 examples/ 部署成 GitHub Pages 在线 Demo
.github/workflows/render.yml # 手动/打标签时在 Actions 里导出两个示例的完整 MP4
site/index.html              # 在线 Demo 首页
.github/                    # 工作流
docs/                       # 作者手册、导出说明、GitHub 发布说明
examples/                   # 两个可运行示例
runtime/                    # HTMLMotion Runtime 源文件
htmlmotion/                     # Python 导出器包
tools/                      # 示例音轨生成脚本
tests/                      # 不依赖浏览器的单元测试
```

### 发布步骤

**用 Git 推送：**

```bash
cd htmlmotion-studio
git init
git add .
git commit -m "Initial commit: HTMLMotion Studio"
git branch -M main
git remote add origin https://github.com/<your-name>/htmlmotion-studio.git
git push -u origin main
```

**或者用 GitHub 网页上传：** 新建仓库，把整个 `htmlmotion-studio` 目录里的内容拖进去（保留 `.github`、`runtime`、`examples` 等目录结构）。GitHub 的文件上传界面支持拖拽文件夹；如果浏览器不支持，可以用 GitHub Desktop 或上面的 Git 命令。

推送后：

1. 打开仓库的 **Actions** 页，确认工作流被允许运行；CI 中的 “Export smoke clips” 会生成 `orbit-smoke.mp4` 与 `dom-smoke.mp4`，可在该次运行的 **Artifacts → smoke-videos** 下载。
2. 打开 **Settings → Pages**，把 **Build and deployment → Source** 设为 **GitHub Actions**（Pages 工作流也带自动启用尝试，但首次建议手动确认）。
3. 推送一次（或手动运行 “Deploy demos to GitHub Pages”），在线演示地址为：

   ```text
   https://<your-name>.github.io/<repo-name>/
   ```

   首页链接到 `/examples/orbit-demo/`（可实时播放的 Canvas 动画）和 `/examples/dom-poster/`（SVG/DOM 动画）。

需要完整成片而不想占用自己的电脑？打开 **Actions → Render full demos → Run workflow**，GitHub runner 会并行导出 ORBIT 与 DOM POSTER 的完整 MP4（或推送 `v*` 标签触发），产物位于 **Artifacts → orbit-demo-mp4 / dom-poster-mp4**。

详细的 GitHub 设置、工作流说明和常见问题见 **[docs/github.md](docs/github.md)**。

> 注意：`dist/` 与 `out/` 默认被 `.gitignore` 忽略。仓库里不提交自动导出的 MP4；想要固定发布的完整视频，建议把最终 MP4 挂到 GitHub Releases，而不是每一次提交都塞进 Git 历史。

## 文档

- [docs/authoring.md](docs/authoring.md) — Canvas 运行时 API、导出契约、确定性规则、字体与性能建议
- [docs/export.md](docs/export.md) — 导出器参数、项目配置、编码参数、故障排查
- [docs/github.md](docs/github.md) — GitHub Actions、Pages、发布与产物说明
- [CONTRIBUTING.md](CONTRIBUTING.md) — 开发、测试与提交建议

## 限制与说明

- **导出是“离线 CLI + 本地浏览器”**，不是网页内点击按钮生成 MP4；这样无需在浏览器里打包编码器，也保证了输出稳定。
- `renderAt(t)` 必须**确定性**：同一个 `t` 永远画出同一帧。不要直接使用 `Date.now()`、`Math.random()` 或 `performance.now()`；CSS `animation` / `transition` 若在导出时仍自动运行，也会破坏确定性（请像 DOM POSTER 那样用 `renderAt` 控制，或在 `setExportMode(true)` 中暂停/禁用）。
- 示例中的中文文本依赖导出机器的字体。CI 安装了 `fonts-noto-cjk`；本地若出现方框，请安装中文字体或在项目里用 `@font-face` 嵌入字体文件。
- 冒烟导出在普通 GitHub runner 上需要数秒到数十秒；长片的实际导出速度取决于页面复杂度和机器性能（1080p 的典型速度约为 5–15 帧/秒）。
- 导出器不支持 DRM 视频、跨域 iframe 内容或需要联网登录的页面。请让所有素材位于项目目录内。
- 这是一个**代码驱动**的动画制作与渲染工具链，不是自带可视化时间轴、关键帧编辑器或素材库的 GUI 动画软件。需要这类编辑体验时，可以在它之上另行构建界面；底层仍然只需要实现 `renderAt(t)`。
- 版本 0.1.0，接口可能会在后续版本中调整。

## 许可

代码、文档与示例资产以 [MIT License](LICENSE) 发布。示例音轨由项目脚本生成，可随项目自由使用。

---

### English TL;DR

**HTMLMotion Studio** turns deterministic HTML animations into MP4 files. It is a general-purpose animation toolkit, not a music-video-only tool: use it for title sequences, motion graphics, explainers, data stories, UI motion, loops, or music videos. A page exposes `window.htmlmotion.renderAt(t)` (Canvas runtime included), a stdlib-only Python exporter drives headless Chromium frame-by-frame over CDP, pipes JPEG frames into ffmpeg and optionally muxes a soundtrack. No screen recording, no dropped frames, no external Python dependencies. Clone, run `python bin/htmlmotion init my-film`, preview with `python bin/htmlmotion preview my-film`, export with `python bin/htmlmotion export my-film`. GitHub Actions runs unit tests plus real smoke exports, and can publish live demos to GitHub Pages.
