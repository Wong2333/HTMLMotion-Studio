<div align="center">
  <img src="docs/assets/banner.svg" alt="HTMLMotion Studio" width="100%">
</div>

# HTMLMotion Studio

**用 HTML 做动画，导出成视频。**
把动画写成确定的 `renderAt(t)`，在浏览器里预览，再用一条命令离线导出为 MP4。

[GitHub 仓库](https://github.com/Wong2333/HTMLMotion-Studio) · [ORBIT 示例](examples/orbit-demo/) · [DOM / SVG 示例](examples/dom-poster/) · [文档](docs/authoring.md)

代码驱动的通用动画工具链：片头、动态图形、解释视频、数据可视化、UI 动效、循环动画和 MV 都可以制作。画面由 HTML / Canvas / SVG / CSS / JavaScript 决定，音频可选，不依赖实时录制。

## 原理

1. 页面实现 `window.htmlmotion.renderAt(t)`（Canvas 运行时已内置）。
2. 无头 Chromium 通过 DevTools Protocol 逐帧调用 `renderAt(t)`，截取 JPEG。
3. 截图送入 ffmpeg，与可选音轨合成为 H.264 / AAC MP4。

导出器只使用 Python 标准库、本机 Chromium 和 ffmpeg。每一帧都对应固定时间，不受渲染速度影响。

## 快速开始

需要 Python 3.9+、Chrome / Chromium / Edge（建议 112+）和带 `libx264`、`aac` 的 ffmpeg。

```bash
git clone https://github.com/Wong2333/HTMLMotion-Studio.git
cd HTMLMotion-Studio
python bin/htmlmotion doctor
python bin/htmlmotion init my-film
python bin/htmlmotion preview my-film
python bin/htmlmotion export my-film
```

Windows 也可以用 `bin\htmlmotion.cmd`；没有 `python` 命令时用 `py -3`。工具不在 PATH 时可设置 `HTMLMOTION_CHROME` / `HTMLMOTION_FFMPEG`，或传 `--chrome` / `--ffmpeg`。

## 示例

| 示例 | 做法 | 输出 |
| --- | --- | --- |
| [ORBIT](examples/orbit-demo/) | Canvas 2D + 运行时 + 示例音轨 | 14 秒 · 1920×1080 · 30fps |
| [DOM POSTER](examples/dom-poster/) | SVG / DOM / CSS，无 Canvas | 9 秒 · 1920×1080 · 30fps · 静音 |

```bash
python bin/htmlmotion export examples/orbit-demo --start 0 --end 3 --out out/orbit-preview.mp4
```

两个示例都可以直接用浏览器打开。ORBIT 的示例音轨由 [tools/make_demo_score.py](tools/make_demo_score.py) 生成。

## 写动画

Canvas + 运行时：

```html
<script src="htmlmotion.js"></script>
<script>
HTMLMotion.create({
  width: 1920, height: 1080, fps: 30, duration: 12,
  audio: 'audio/score.mp3',          // 可选
  render(ctx, t, env) {
    // 只依赖 t 绘制这一帧；不要使用 Date.now() / Math.random()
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

运行时在 [runtime/htmlmotion.js](runtime/htmlmotion.js)，`htmlmotion init` 会把它复制到项目目录。

不用 Canvas 也可以：任何 DOM / SVG 页面只要实现 `window.htmlmotion` 契约（`duration`、`renderAt(t)` 和可选的 `setExportMode(on)`）即可。字段表、预览控制与确定性规则见 [docs/authoring.md](docs/authoring.md)，完整示例见 [examples/dom-poster/index.html](examples/dom-poster/index.html)。项目配置 `htmlmotion.project.json` 的字段和完整 CLI 参数见 [docs/export.md](docs/export.md)。

## 自动化

- [ci.yml](.github/workflows/ci.yml)：单元测试、JS 语法检查和两个示例的真实 Chrome 冒烟导出，生成 `smoke-videos` Artifact。
- [pages.yml](.github/workflows/pages.yml)：把 `site/` 和两个示例部署到 GitHub Pages。启用方式：仓库 **Settings → Pages → Source** 选择 **GitHub Actions**。
- [render.yml](.github/workflows/render.yml)：手动触发或推送 `v*` 标签时，导出两个示例的完整 MP4。

`dist/` 和 `out/` 已在 `.gitignore` 中忽略；需要长期发布成片时建议使用 GitHub Releases。

## 文档

- [编写动画](docs/authoring.md) — Canvas 运行时、页面契约、确定性规则与字体说明
- [导出说明](docs/export.md) — CLI 参数、项目配置、编码参数与故障排查
- [贡献指南](CONTRIBUTING.md) — 开发与测试说明
- [更新日志](CHANGELOG.md)

## 说明

- `renderAt(t)` 必须是确定的：不要使用实际时间、随机数或自动运行的 CSS 动画。
- 这是代码驱动的渲染/导出工具链，不提供可视化时间轴或关键帧编辑器。
- 中文显示依赖导出机器的字体；CI 使用 Noto CJK 字体。

## 许可

[MIT License](LICENSE)。示例音轨由项目脚本生成。
