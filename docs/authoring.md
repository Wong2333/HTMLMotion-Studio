# 编写动画

HTMLMotion Studio 支持两条路：

1. **Canvas + Runtime** — 使用 `HTMLMotion.create(...)`，运行时负责舞台、预览与导出契约；
2. **任意 DOM / SVG / CSS** — 页面自己实现 `window.htmlmotion` 契约。

两条路的共同点是：导出器只会调用 `window.htmlmotion.renderAt(t)` 来得到第 `t` 秒的画面。

> **定位**：这是一个代码驱动的动画制作/渲染工具链，不限动画类型——片头、动态图形、解释视频、数据可视化、UI 动效、循环动画、MV 等都可以使用同一套契约。音频是可选输入。它不提供可视化时间轴、关键帧编辑器或素材库；画面由你的 HTML / Canvas / SVG / CSS / JavaScript 直接决定。

---

## 1. Canvas Runtime

### 最小页面

```html
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>My film</title>
</head>
<body>
  <script src="htmlmotion.js"></script>
  <script>
    HTMLMotion.create({
      width: 1920, height: 1080, fps: 30, duration: 12,
      audio: 'audio/score.mp3',
      title: 'My film',
      render(ctx, t, env) {
        // 在 1920×1080 的坐标系里只用 t 画这一帧
        ctx.fillStyle = '#07101f';
        ctx.fillRect(0, 0, 1920, 1080);
        ctx.fillStyle = '#ffc857';
        ctx.beginPath();
        ctx.arc(960, 540, 60 + 30 * Math.sin(t * 2), 0, Math.PI * 2);
        ctx.fill();
      }
    });
  </script>
</body>
</html>
```

`htmlmotion.js` 可以在 [`runtime/htmlmotion.js`](../runtime/htmlmotion.js) 找到，运行 `htmlmotion init` 时会自动复制到新项目根目录。

脚本放在 `</body>` 之前，或者用 `defer`。

### `HTMLMotion.create(options)`

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `width` | number | 否 | 创作坐标系宽度；默认 `1920` |
| `height` | number | 否 | 创作坐标系高度；默认 `1080` |
| `duration` | number | 是 | 时长（秒） |
| `fps` | number | 否 | 预览与导出时建议的帧率；默认 `30` |
| `audio` | string | 否 | 相对页面路径的音频文件；不传则静音预览 |
| `title` | string | 否 | 标题，会传给导出元数据和画布 aria-label |
| `artist` | string | 否 | 作者，会传给导出元数据 |
| `background` | string | 否 | 每帧清屏的底色，默认 `#05060a` |
| `render` | function | 是 | `render(ctx, t, env)`，见下 |

`render(ctx, t, env)` 每一帧被调用一次，调用前后运行时会自动 `save()` / `restore()` 并清屏。

`env` 的内容：

```js
{
  width, height,          // 创作坐标系尺寸
  fps, duration,
  time: t,                // 当前秒数（与 t 相同）
  progress: t / duration  // 0..1
}
```

### 预览界面

运行时创建一个全屏舞台与底部控制条：

- `▶ / ⏸`、当前时间 / 总时长、可拖动的进度条、静音、全屏；
- 点击画面任意位置也可以播放/暂停；
- `Space` 播放/暂停，`←` `→` 前后 5 秒，`M` 静音，`F` 全屏；
- 如果提供 `audio`，播放时间由 `audio.currentTime` 驱动，拖进度条会同步跳转音频；
- 音频无法加载时自动退回静音时钟；音频比 `duration` 短时，预览会在曲终后静音继续；
- 页面打开时不会自动播放，需要一次用户点击（浏览器策略）。

预览时，画布按 `object-fit: contain` 适配窗口，所以非 16:9 的浏览器窗口会出现黑边；这不会影响导出。

### 运行时暴露的 `window.htmlmotion`

`HTMLMotion.create` 会设置：

```js
window.htmlmotion = {
  duration, width, height, fps,
  audio,                  // 字符串或 null
  title, artist,
  renderAt(t),            // 只画第 t 秒
  setExportMode(on),      // 导出模式：暂停预览循环、暂停音频、隐藏控制条
  play, pause, seek, toggle,
  ready                   // Promise，字体/首帧准备好
}
```

导出器调用 `setExportMode(true)`，然后在循环中调用 `renderAt(t)`。

---

## 2. 直接实现契约（DOM / SVG / CSS）

任何页面都可以绕过运行时，直接提供以下对象：

```js
window.htmlmotion = {
  duration: 9.0,          // 必填：秒
  width: 1920,            // 可选：提示
  height: 1080,           // 可选：提示
  fps: 30,                // 可选：提示
  audio: null,            // 可选：相对路径/null
  title: 'My DOM film',   // 可选
  artist: 'Me',           // 可选

  renderAt(t) {
    // 必填：把页面更新到第 t 秒的状态
    // 可以是同步函数，也可以返回 Promise
  },

  setExportMode(on) {
    // 可选，但强烈建议：
    // on=true 时取消您自己的 requestAnimationFrame 预览循环、隐藏预览 UI、
    // 暂停/禁用在导出期间会自行运行的东西
  },

  ready: Promise.resolve() // 可选：字体、图片等初始化 Promise
};
```

真实示例：[`examples/dom-poster/index.html`](../examples/dom-poster/index.html)。它用同一个 `renderAt(t)` 同时驱动：
- 首屏的自动循环预览（`requestAnimationFrame`）；
- 导出时的确定性帧。

### 导出器对页面的操作

以 `?` 无特殊查询参数启动本地服务器打开页面后，导出器：

1. 在 1280×720 的初始视口加载一次页面，读取 `duration/width/height/fps/audio/title/artist`；
2. 设置最终视口并**重新加载**页面（让布局在目标尺寸下重新计算）；
3. 调用 `htmlmotion.ready`（若存在）并等待 `document.fonts.ready`；
4. 隐藏滚动条，调用 `setExportMode(true)`（若存在）；
5. 对每个输出帧 `t`：
   - 调用 `renderAt(t)`；如果返回 Promise 就等待它；
   - 等待浏览器两个 `requestAnimationFrame`（确保样式、布局、绘制已提交）；
   - 通过 CDP 截取一张页面 JPEG；
   - 写入 ffmpeg 管道；
6. 关闭管道、等待编码完成。

导出器不会替您操作内部 DOM。第 5 步截图的是**整个页面**，所以需要确保根节点铺满视口。

### 确定性规则

同一组 `t` 必须每次得到同样的画面：

- 只使用 `t`，不要使用 `Date.now()`、`performance.now()`、`new Date()` 或 `Math.random()`；如需随机，请在模块加载时用固定种子生成数组。
- 若使用 CSS `transition` / `animation`，在导出时它们会继续按真实时间运行，导致截图抖动。两种处理方式：
  - 使用 `setExportMode(true)` 暂停预览循环并添加一个 class，在 `.export` 下禁用过渡/动画，再由 `renderAt` 设置最终状态；
  - 或用 Web Animations API 手动把动画时间同步到 `t`（高级用法）：

    ```js
    function renderAt(t) {
      for (const a of document.getAnimations()) {
        a.pause();
        a.currentTime = t * 1000;
      }
      // 其余的 JS 状态更新...
    }
    ```

    `getAnimations()` 也会返回 CSS transitions，请确保它们被正确暂停，且页面没有其它时钟在修改状态。
- 避免依赖鼠标位置、网络状态、音频分析或真实时间。
- 第 5 步的两个 rAF 是让 DOM 改动完成布局/绘制的保险，不代表动画在“实时播放”。

### 处理异步资源

- 字体：导出器会等 `document.fonts.ready`；运行时也会在字体准备好后重绘首帧。
- 图片、JSON、音频：在建立 `window.htmlmotion` 之前加载完，或把它们放进 `window.htmlmotion.ready` 的 Promise。导出器在第一次读取元数据前会等待就绪。
- 避免在 `renderAt` 中发起网络请求；页面应当完全由本地项目文件驱动。

---

## 3. 音轨

- 时长与动画保持一致；导出时音频从 `start` 秒开始，截取到输出时长（不足则留静音）。
- `htmlmotion.project.json` 中的 `audio` 优先于页面里的 `htmlmotion.audio`；命令行 `--audio` 优先于配置；`--silent` 强制静音。
- 项目内的音频由本地静态服务器提供，支持 Range 请求，所以预览时可以拖动。
- 运行时可以在音频缺失时静音预览，但导出时会严格按配置解析音频路径；指向不存在的文件会直接报错。
- 支持格式取决于浏览器与 ffmpeg，最稳的是 `.mp3`、`.wav`、`.m4a`。

---

## 4. 字体与素材

- 所有素材都放在项目目录内，使用相对路径加载。
- 预览使用本机字体；导出时也使用运行导出那台机器上的浏览器字体。
- 因此**跨平台长片**最好在项目中用 `@font-face` 嵌入字体，尤其是中文标题；否则 Windows、macOS、Linux 的排版会不同。
- CI 里安装了 `fonts-noto-cjk` 作为中文兜底；ORBIT 的字体栈也包含 Noto Serif/Sans CJK SC。
- 不要从 CDN 加载字体、图片或脚本：本项目的定位是完全离线、可复现。

---

## 5. 性能建议

- 画布逻辑分辨率 1920×1080 对捕获来说足够；不要为了“清晰”把 `width/height` 设成 4K，除非确实需要。
- 避免每帧重新创建大量渐变/阴影对象；缓存静态渐变、离屏图案和预生成的随机数。
- Canvas 的 `shadowBlur` 与大面积 `filter: blur()` 会明显拖慢每帧截图；优先用径向渐变或预渲染的精灵。
- 先用 `--start / --end` 导出几秒检查构图、字幕与时间点，再导出完整时长。
- 1080p 的典型导出速度在普通笔记本上约为 5–15fps；带 GPU 的 Chromium 通常更快。导出时间 ≈ 帧数 ÷ 速度。

---

## 6. 调试清单

1. 浏览器直接打开页面：有没有用浏览器缓存 Ctrl+F5 刷新？
2. 控制台有没有报错？导出器只能看到页面契约是否存在，不收集 console，但会报告 JavaScript 异常。
3. 页面是否定义了 `window.htmlmotion.renderAt(t)`？
4. 导出时画面是否在自动变化（CSS 动画、自己的 rAF 循环没停）？在 `setExportMode(true)` 里停掉它们。
5. 是否在 `renderAt` 中读取了非确定性状态（当前时间、随机数）？
6. 中文是否显示成方框？安装字体或在项目里内嵌字体。
7. 截图尺寸不匹配？避免页面级 `zoom`、全局缩放或改变 `devicePixelRatio`；让根节点铺满视口。
