# ORBIT — 入门动画模板

这是一个可以独立运行的 HTMLMotion Studio 项目：14 秒、1920×1080、30fps，使用 Canvas 2D 和原创合成音轨。

```bash
# 在 htmlmotion-studio 仓库根目录下
python bin/htmlmotion preview examples/orbit-demo
python bin/htmlmotion export examples/orbit-demo
```

或直接打开 `index.html` 也可以预览（`htmlmotion.js` 与音频都在此目录内）。

## 文件

| 文件 | 作用 |
| --- | --- |
| `index.html` | 入口 HTML，加载运行时与动画脚本 |
| `animation.js` | 所有画面。`render(ctx, t, env)` 是时间的纯函数 |
| `htmlmotion.js` | HTMLMotion Runtime（与仓库根目录 `runtime/htmlmotion.js` 保持同步） |
| `htmlmotion.project.json` | 项目配置：尺寸、帧率、时长、音频、输出路径 |
| `audio/score.mp3` | 由 `tools/make_demo_score.py` 生成的原创示例音轨 |

## 改造建议

1. 修改 `animation.js` 里的 `render`，或替换为你的 Canvas/SVG/DOM 画面。
2. 在 `htmlmotion.project.json` 中改 `duration`、`audio` 和 `output`。
3. 用 `--start` / `--end` 先导出一小段做快速检查：

```bash
python bin/htmlmotion export . --start 0 --end 3 --out dist/preview.mp4
```

更完整的 API 与契约见 HTMLMotion Studio 仓库的 `docs/authoring.md`。
