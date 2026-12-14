# Contributing to HTMLMotion Studio

Thanks for considering a contribution! Issues, example films, docs fixes and PRs are all welcome.

## Design constraints

- The **exporter** must keep using Python's standard library only. No Selenium, Playwright, requests, Pillow, etc. in `htmlmotion/`.
- The **runtime** (`runtime/htmlmotion.js`) is plain browser JavaScript with no build step and no dependencies.
- Export must stay deterministic: pages are rendered at explicit timestamps, not captured in real time.
- Examples should remain copyable and self-contained. `htmlmotion init` copies `examples/orbit-demo/`; after changing `runtime/htmlmotion.js`, run:

  ```bash
  cp runtime/htmlmotion.js examples/orbit-demo/htmlmotion.js
  ```

  Tests check that these two files are identical.

## Local setup

Requirements: Python 3.9+, Chrome/Chromium/Edge, ffmpeg. Python packages are not required.

```bash
# JavaScript syntax
node --check runtime/htmlmotion.js
node --check examples/orbit-demo/animation.js

# Fast, browser-free unit tests
python -m unittest discover -s tests -v

# Environment check / optional real export
python bin/htmlmotion doctor
python bin/htmlmotion export examples/orbit-demo --start 0 --end 2 --out out/check.mp4
```

If you change the DOM poster's inline script, check its syntax too by extracting `<script>` contents and running `node --check`.

## Pull request checklist

- [ ] `python -m unittest discover -s tests -v` passes.
- [ ] `node --check` passes for changed JS.
- [ ] If runtime changed: bundled `examples/orbit-demo/htmlmotion.js` is updated.
- [ ] If CLI or config changed: docs (`README.md`, `docs/export.md`) updated.
- [ ] If you add a feature that needs Chrome/ffmpeg: mention how you tested it (CI will run the smoke export).
- [ ] No new runtime dependency was added to the exporter.

## Commit messages

Short imperative subject lines are fine, e.g. `Add --fps override` or `Fix range handling in preview server`. No strict convention required.

## Reporting bugs

Please include:

- OS, Python version, Chrome/Edge/Chromium version, ffmpeg version (`htmlmotion doctor` output);
- the command you ran;
- whether the issue reproduces with `examples/orbit-demo` or `examples/dom-poster`;
- relevant stdout/stderr or screenshots.

## License

By contributing you agree that your contribution is licensed under the MIT License (see `LICENSE`).
