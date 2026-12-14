# DOM POSTER — SVG / DOM / CSS 示例

一个 9 秒、1920×1080、30fps 的无声动态海报。它不使用 Canvas：所有元素都是 SVG 与 DOM，`renderAt(t)` 直接修改它们的属性和变换。

```bash
# 在 htmlmotion-studio 仓库根目录下
python bin/htmlmotion preview examples/dom-poster
python bin/htmlmotion export examples/dom-poster
```

或直接打开 `index.html` 预览（Space 暂停/继续）。导出为静音 MP4。

这个例子展示了**原始导出契约**：

```js
window.htmlmotion = {
  duration: 9.0,
  renderAt(time) { /* 更新 SVG / DOM */ },
  setExportMode(on) { /* 导出时停止预览循环、隐藏提示 UI */ }
};
```

文件：

| 文件 | 作用 |
| --- | --- |
| `index.html` | 全部 SVG、样式、动画逻辑与契约 |
| `htmlmotion.project.json` | 项目配置（`"audio": null` 表示静音） |

完整契约说明见仓库的 `docs/authoring.md`。
