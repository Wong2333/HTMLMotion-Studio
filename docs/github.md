# 上传到 GitHub 并启用自动化

这个仓库不需要任何本地构建步骤就能推送到 GitHub。工作流、Pages 站点、示例和脚本都已经在仓库里。

## 1. 创建仓库

### 方式 A：Git 命令行

在 `htmlmotion-studio` 目录下：

```bash
git init
git add .
git commit -m "Initial commit: HTMLMotion Studio"
git branch -M main
git remote add origin https://github.com/<your-name>/htmlmotion-studio.git
git push -u origin main
```

在 GitHub 上先创建一个空仓库（不要勾选自动生成 README / .gitignore / License），再把上面的 remote 换成你的仓库地址。

### 方式 B：网页上传

1. 在 GitHub 新建仓库（空仓库）；
2. 在仓库页面选择 **Add file → Upload files**；
3. 把 `htmlmotion-studio` 目录里的**内容**拖进去（确保 `.github`、`htmlmotion`、`examples`、`runtime`、`site`、`docs` 等目录都在根目录，而不是 `htmlmotion-studio/` 子目录套一层）；
4. 提交信息写 `Initial commit`，选择直接提交到 `main`。

命令行更稳妥，尤其是隐藏目录 `.github` 用某些浏览器拖拽时可能被忽略。

## 2. 工作流

### `ci.yml` — 测试与真实冒烟导出

触发：推送到 `main`、任何 Pull Request、手动 `workflow_dispatch`。

步骤：

1. Python 3.12、Node 20；
2. `apt-get install ffmpeg fonts-noto-cjk`；
3. `node --check` 检查运行时与 ORBIT 动画脚本；
4. 运行不依赖浏览器的 Python 单元测试（13 个，含可选的 Node 语法检查）；
5. 使用官方 `browser-actions/setup-chrome@v1` 安装 Chromium；
6. 运行真实导出：
   - ORBIT 前 3 秒（带音轨）→ `out/orbit-smoke.mp4`
   - DOM POSTER 前 2 秒（无声）→ `out/dom-smoke.mp4`
   - 用 `ffmpeg -v error -i ... -f null -` 验证可解码；
7. 无论成功失败，尝试把 `out/*.mp4` 作为 **Artifacts → smoke-videos** 上传（保留 14 天）。

查看与下载：仓库 **Actions → 选择一次运行 → Artifacts**。

> CI 运行时是临时的，但会真正启动无头 Chrome、逐帧截图并调用 ffmpeg；它验证的是最关键的导出链路，而不只是纯 Python 逻辑。
> 容器/受限环境中需要给 Chromium 传 `--no-sandbox` 和 `--disable-dev-shm-usage`，工作流已经这样做。

### `pages.yml` — 在线演示

触发：推送到 `main` 且改动了 `site/`、`examples/`、`runtime/` 或该工作流；也可手动运行。

它会：

1. 把 `site/index.html`、`runtime/`、`examples/orbit-demo/`、`examples/dom-poster/` 拷贝到 `_site/`；
2. 使用 `actions/configure-pages@v5` 配置 Pages（尝试自动启用）；
3. 上传静态站点产物；
4. 用 `actions/deploy-pages@v4` 部署到 `github-pages` 环境。

### 启用 Pages

首次发布后，在仓库中打开：

**Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**。

如果 `configure-pages` 的自动启用步骤失败（不同仓库权限策略下可能发生），手动切到 GitHub Actions 后重新运行工作流即可。

之后：

```text
https://<your-name>.github.io/<repo-name>/
```

- `/examples/orbit-demo/` — ORBIT 实时预览（点击画面开始，可播放示例音轨）；
- `/examples/dom-poster/` — DOM / SVG 动态海报。

> GitHub Pages 只托管静态文件，不能运行 Python 导出器。导出仍然通过本地 CLI 或 Actions 完成。
> 私有仓库使用 Pages 的能力取决于 GitHub 套餐；公开仓库最省心。

### `render.yml` — 完整视频按需导出

触发：手动 `workflow_dispatch`，或推送 `v*` 标签。

它使用矩阵并行导出两个示例的**完整时长**：

- `examples/orbit-demo` → `out/orbit-demo.mp4` → Artifact `orbit-demo-mp4`
- `examples/dom-poster` → `out/dom-poster.mp4` → Artifact `dom-poster-mp4`

适合不想占用本机导出、或者只需要偶尔生成一次成片的场景。想让它自动发布到 GitHub Releases，可以在后续增加一个带 `contents: write` 权限的 release 步骤（本项目默认只上传 Artifact，避免意外发布）。

## 3. 仓库设置建议

在仓库 About 区域可以填写：

- **Description**: `Make deterministic HTML/Canvas/SVG animations and export them to MP4 offline — Python, headless Chromium, ffmpeg.`
- **Website**: 你的 Pages 地址（启用后）。
- **Topics**: `html`, `animation`, `canvas`, `svg`, `video`, `ffmpeg`, `chrome-devtools`, `python`, `motion-graphics`, `offline`.

Actions 页面第一次使用时如果出现 “Workflows aren’t being run on this repository”，请到 **Settings → Actions → General** 允许工作流，并确认默认分支是 `main`（工作流只监听 `main` 的 push）。如果一定要用 `master`，同步修改 `.github/workflows/*.yml` 里的分支名。

## 4. 大文件与产物

- `.gitignore` 忽略 `dist/`、`out/`、`*.log`、临时目录与 Python 缓存。
- 仓库不提交每次导出的 MP4；CI 把它们作为短期 Artifact 上传。
- 想长期发布成片时，建议创建 **GitHub Releases** 并附加 MP4，而不是反复提交进 Git 历史。
- 示例 ORBIT 的音轨约 330KB，已包含在仓库中。
- 如果你要提交较大的自定义示例动画或视频，单文件需小于 GitHub 的 100MB 限制，并留意仓库体积。

## 5. 常见问题

| 问题 | 处理 |
| --- | --- |
| Actions 没有自动运行 | 检查默认分支是否为 `main`，以及在 Settings → Actions 是否允许工作流 |
| Pages 部署报 “Get Pages site failed” | 到 Settings → Pages 把 Source 设为 GitHub Actions，然后重新运行 `pages.yml` |
| Pages 页面 404 | 等待 1–2 分钟；确认 Pages 页面显示已发布，且 URL 使用 `https://<user>.github.io/<repo>/` |
| Pages 上 ORBIT 没有声音 | 浏览器要求用户点击后才能播放；点击画面或播放键 |
| CI 的 Chrome 启动失败 | 确认工作流有 `--chrome-arg=--no-sandbox --chrome-arg=--disable-dev-shm-usage`，并查看 `browser-actions/setup-chrome` 步骤是否成功 |
| CI 导出慢 | 冒烟导出只有 2–3 秒片段；首次运行需要安装 Chrome、ffmpeg 与字体，属正常现象 |
| 想要完整示片 | 在 Actions 里运行 `Render full demos`，或在本地执行 `htmlmotion export examples/orbit-demo` |

## 6. 不需要的 Secrets

本项目没有 Token、API Key 或外部服务依赖。`GITHUB_TOKEN` 由 Actions 自动提供，工作流只使用官方 Actions 所需的默认权限：

```yaml
permissions:
  contents: read
  pages: write
  id-token: write
```

不要把自己的 PAT 写进仓库或 `.env`。
