# 导出说明

## 环境要求

| 工具 | 要求 | 说明 |
| --- | --- | --- |
| Python | 3.9+ | 导出器只用标准库 |
| 浏览器 | Chrome / Chromium / Edge，建议 112+ | 需要 `--headless=new` 与 DevTools Protocol |
| ffmpeg | 建议 4.4+，带 `libx264` 和 `aac` | 用于编码 MP4 |
| 字体 | 任意 | 中文请确保本机有 CJK 字体 |

工具查找顺序：

1. `--chrome` / `--ffmpeg` 命令行参数；
2. 环境变量 `HTMLMOTION_CHROME` / `HTMLMOTION_FFMPEG`；
3. 常见安装位置（Windows、macOS、Linux）与 `PATH`。

在 Windows 上，`find_chrome` 也会把 Edge 作为 Chromium 的后备。  
`python bin/htmlmotion doctor` 会打印实际找到的路径与版本。

## 命令行参考

```text
htmlmotion init <dir> [--force]
htmlmotion preview <target> [--port 4173] [--no-open]
htmlmotion doctor [--chrome PATH] [--ffmpeg PATH]
htmlmotion export <target> [options]
```

### `init`

复制 `examples/orbit-demo` 模板到目标目录，包括 `htmlmotion.js`、示例音轨和可运行动画；重写项目的 `name` 与输出路径。目标非空时需要 `--force`。

### `preview`

在项目目录启动本地静态文件服务器（`127.0.0.1`，支持 Range 请求），打印 URL 并尝试用默认浏览器打开。`--port 0` 自动选择端口；指定端口被占用时会尝试后面的端口。按 `Ctrl+C` 停止。

### `doctor`

检查 Python 版本、浏览器与 ffmpeg 是否可用，打印路径与版本。不启动导出。

### `export`

| 参数 | 说明 |
| --- | --- |
| `target` | 项目目录、`htmlmotion.project.json` 或 `.html` 文件 |
| `--out FILE` | 输出 MP4（相对当前目录；覆盖配置里的 `output`） |
| `--audio FILE` | 音轨文件（相对当前目录）；与 `--silent` 互斥 |
| `--silent` | 强制不合成音轨 |
| `--width N` / `--height N` | 输出像素尺寸；必须是偶数；最大 7680 |
| `--fps N` | 1–120；默认来自配置/页面/30 |
| `--duration SEC` | 覆盖页面或配置里的动画时长 |
| `--start SEC` / `--end SEC` | 导出片段；`end` 超过时长时会截断并提示 |
| `--crf N` | x264 CRF，0–51，默认 18 |
| `--preset NAME` | `ultrafast` … `veryslow` 之一，默认 `medium` |
| `--quality N` | 中间截图 JPEG 质量 1–100，默认 92 |
| `--chrome PATH` / `--ffmpeg PATH` | 指定可执行文件 |
| `--chrome-arg ARG` | 追加给浏览器的参数，可重复。容器/CI 常用 `--no-sandbox`、`--disable-dev-shm-usage` |
| `--keep-partial` | 失败时保留写了一半的输出文件（默认删除） |

`<target>` 是 `.html` 文件时，可以没有任何项目配置：尺寸/帧率/时长从页面 `window.htmlmotion` 读取，缺省为 1920×1080 / 30fps。此时输出默认在 `<html 所在目录>/dist/<文件名>.mp4`。

## 优先级

```text
命令行参数  >  htmlmotion.project.json  >  window.htmlmotion  >  默认值
```

- 尺寸 `width` / `height`：配置缺失时使用页面元数据，再缺省为 1920×1080。
- 帧率 `fps`：默认 30。
- 时长 `duration`：配置与命令行都缺失时，必须由页面 `htmlmotion.duration` 提供。
- `start`：默认 0。
- `end`：默认等于 `duration`；可被命令行或配置覆盖；超过 `duration` 时截断。
- 输出 `output`：工程配置中相对项目目录；命令行 `--out` 相对当前工作目录；都没有时为 `dist/<entry 基名>.mp4`。

## 项目配置 `htmlmotion.project.json`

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
  "quality": 92,
  "silent": false
}
```

- `entry` 必须是项目目录内的文件。
- 路径字段（`entry`、`audio`、`output`）相对项目目录解析。
- `audio`：
  - 省略：先看页面里的 `htmlmotion.audio`；
  - `null` / `false` / `""`：强制静音；
  - 路径：使用该文件，覆盖页面里的 `htmlmotion.audio`；
  - `silent: true` 也会静音，但命令行 `--audio` 优先。
- `width`/`height` 必须是偶数（H.264 `yuv420p` 要求）。如果屏幕捕获尺寸与期望尺寸不一致，导出会直接报错，不会静默拉伸。

## 实际执行流程

1. 启动本地静态服务器（项目目录为根，绑定 `127.0.0.1`）。
2. 用临时 user-data-dir 启动无头 Chromium，开启 DevTools 端口。
3. 第一次加载页面（默认 1280×720），等待：
   - `document.readyState === "complete"`；
   - `window.htmlmotion.renderAt` 可用；
   - `window.htmlmotion.ready`（若有）与 `document.fonts.ready` 完成。
4. 读取元数据，解析最终设置。
5. 设置最终视口并重新加载页面。
6. 隐藏滚动条，调用 `window.htmlmotion.setExportMode(true)`（若存在）。
7. 启动 ffmpeg，按帧循环：
   - 对每个 `t = start + i / fps` 调用 `renderAt(t)`；等待其 Promise（如有）以及两个 rAF；
   - CDP 截取 JPEG 页面；
   - 写入 ffmpeg 标准输入。
8. 关闭输入，等待 ffmpeg 完成；校验文件存在且非空。
9. 关闭浏览器、临时目录与本地服务器；失败时默认清理半成品。

### 帧数与时长

输出帧数为 `ceil((end - start) × fps)`，输出视频时长被强制为 `帧数 / fps`。  
例如 14 秒 × 30fps = 420 帧；3 秒片段 = 90 帧。

ffmpeg 编码参数（默认）：

```text
视频: H.264 High, yuv420p, BT.709 limited range, 30fps, CRF 18, preset medium, faststart
音频: AAC LC, 256 kbps, 44.1 kHz, 立体声（无声时 -an）
```

输出始终为 `.mp4`。没有启用硬件编码器，以便在 Linux/macOS/Windows 与 CI 上获得一致结果。

## 工具与参数细节

### 浏览器参数

导出器默认传入：

- `--headless=new`
- `--hide-scrollbars`
- `--mute-audio`（不会影响页面内的音频元素测量与时间；导出不使用实时声音）
- `--disable-extensions`、`--no-first-run`、`--no-default-browser-check`
- `--disable-background-networking`、`--disable-component-update`、`--disable-sync`
- `--disable-background-timer-throttling`、`--disable-renderer-backgrounding`
- `--autoplay-policy=no-user-gesture-required`
- `--remote-debugging-port=<临时端口>`、`--remote-allow-origins=*`
- 临时 `--user-data-dir`
- `--force-device-scale-factor=1`

**不会**默认加 `--no-sandbox`。在 Docker/CI 的 root 或受限环境下，如果 Chrome 启动失败，请加：

```bash
htmlmotion export . --chrome-arg=--no-sandbox --chrome-arg=--disable-dev-shm-usage
```

GitHub Action 的 `ci.yml` 已经这样做了。

### 视口与截图尺寸

- 用 CDP `Emulation.setDeviceMetricsOverride` 把设备缩放设为 1，视口设为最终 `width×height`。
- 页面必须铺满视口。运行时默认会这样做；手写 DOM 页面请设置 `html, body { margin: 0; height: 100%; overflow: hidden; }`。
- 导出器只截取视口，不截取视口外内容。

### 临时文件

- 使用系统临时目录（`tempfile.mkdtemp`）存放浏览器 profile、日志和中间 ffmpeg 日志。
- 成功后自动清理；失败时也会尽力清理。
- 极少数情况下浏览器仍占用文件，目录可能残留；可以手动删除系统临时目录下的 `htmlmotion-*` 文件夹。

## 常见问题

| 现象 | 可能原因与处理 |
| --- | --- |
| `找不到 Chrome / Chromium / Edge` | 安装 Chrome，设置 `HTMLMOTION_CHROME`，或传 `--chrome` |
| `找不到 ffmpeg` | 安装 ffmpeg 并在 PATH 中，设置 `HTMLMOTION_FFMPEG`，或传 `--ffmpeg` |
| 等待窗口 45 秒后报“没有暴露 window.htmlmotion” | 运行时脚本 404、路径写错、页面脚本报错，或页面未实现契约。先直接打开页面看控制台 |
| `页面 JavaScript 错误: ...` | `renderAt` 或初始化代码抛错；用 `--start` / `--end` 缩小范围，在浏览器里复现 |
| 浏览器启动失败 | 查看报错中的 Chrome 日志；容器中尝试 `--chrome-arg=--no-sandbox`；确认不是仅有 IE/旧版 Edge |
| 截图尺寸与目标不一致 | 页面用了页面级 `zoom` / 缩放或改变了视口；移除 `zoom`，不要修改 `devicePixelRatio` |
| 导出画面在抖 / 不受 `t` 控制 | 页面有仍在运行的 rAF / CSS animation / transition。在 `setExportMode(true)` 中停掉并禁用它们 |
| 画面是空的 | 页面背景透明或被遮住；确认 `renderAt(0)` 在浏览器里能正常显示；DOM 页面的根节点铺满视口 |
| 中文变成方框 | 运行导出的机器缺少中文字体。安装 Noto CJK 或嵌入字体 |
| 导出声音缺失 | 检查项目 `audio`、页面 `htmlmotion.audio` 或 `--audio`；确认没有被 `--silent` 覆盖 |
| ffmpeg 失败 | 检查是否有 `libx264` 和 `aac`；先手动执行 `ffmpeg -encoders | grep -E "libx264|aac"` |
| 导出速度很慢 | 1080p 页面复杂时每帧 60–200ms 很常见；先用片段验证，或降低中间 `quality`、尺寸与 fps |
| 在 GitHub Actions 中 Chrome 启动失败 | 确认工作流里传了 `--chrome-arg=--no-sandbox --chrome-arg=--disable-dev-shm-usage`，且使用 `browser-actions/setup-chrome` 的路径 |

## 离线声明

导出过程只使用：

- 本机 `127.0.0.1` 上的临时静态服务器；
- 本机安装的浏览器；
- 本机安装的 ffmpeg；
- 项目目录中的文件。

不访问任何外部网络。GitHub Actions 在安装 Chrome/ffmpeg 时需要网络，这是 CI runner 的准备工作，与导出器运行时无关。
