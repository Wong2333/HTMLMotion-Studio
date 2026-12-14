/*!
 * HTMLMotion Runtime 0.1.0
 * A tiny browser runtime for deterministic Canvas animations:
 * full-screen preview with an audio timeline, plus a clean contract for the
 * HTMLMotion Studio offline video exporter (window.htmlmotion.renderAt(t)).
 */
(function (global) {
  'use strict';

  var CSS = '\
  html.htmlmotion-html, html.htmlmotion-html body { margin:0 !important; height:100% !important; overflow:hidden !important; background:#020308 !important; }\
  .htmlmotion-shell, .htmlmotion-shell * { box-sizing:border-box; }\
  .htmlmotion-shell { position:fixed; inset:0; z-index:2147483000; display:flex; flex-direction:column; background:#020308; color:#f4efe6; font-family:"Segoe UI","Microsoft YaHei","PingFang SC","Noto Sans CJK SC","Noto Sans SC",system-ui,sans-serif; -webkit-font-smoothing:antialiased; text-align:left; }\
  .htmlmotion-viewport { position:relative; flex:1 1 auto; min-height:0; display:flex; align-items:center; justify-content:center; background:#000; cursor:pointer; }\
  .htmlmotion-canvas { display:block; width:100%; height:100%; object-fit:contain; background:#000; }\
  .htmlmotion-bar { display:flex; align-items:center; gap:12px; padding:10px 16px calc(10px + env(safe-area-inset-bottom, 0px)); background:#07090f; border-top:1px solid rgba(244,239,230,.12); flex:none; }\
  .htmlmotion-btn { width:36px; height:36px; flex:none; display:grid; place-items:center; padding:0; margin:0; border:1px solid rgba(244,239,230,.22); border-radius:50%; background:transparent; color:#f4efe6; cursor:pointer; transition:background .18s ease, border-color .18s ease, transform .18s ease; }\
  .htmlmotion-btn:hover { background:rgba(244,239,230,.09); border-color:rgba(244,239,230,.52); transform:translateY(-1px); }\
  .htmlmotion-btn svg { width:16px; height:16px; display:block; fill:currentColor; }\
  .htmlmotion-btn:focus-visible, .htmlmotion-range:focus-visible, .htmlmotion-bigplay:focus-visible { outline:2px solid #79f2ff; outline-offset:3px; }\
  .htmlmotion-play { background:#f4efe6; color:#08090d; border-color:transparent; }\
  .htmlmotion-play:hover { background:#fffaf0; border-color:transparent; }\
  .htmlmotion-shell .ico-pause { display:none; } .htmlmotion-shell.is-playing .ico-pause { display:block; } .htmlmotion-shell.is-playing .ico-play { display:none; }\
  .htmlmotion-shell .ico-muted { display:none; } .htmlmotion-shell.is-muted .ico-muted { display:block; } .htmlmotion-shell.is-muted .ico-vol { display:none; }\
  .htmlmotion-time { flex:none; min-width:96px; font:11px/1 "Cascadia Mono","JetBrains Mono",Consolas,"Courier New",monospace; letter-spacing:.05em; white-space:nowrap; color:rgba(244,239,230,.86); }\
  .htmlmotion-time .sep { color:rgba(244,239,230,.35); margin:0 4px; }\
  .htmlmotion-time .dur { color:rgba(244,239,230,.45); }\
  .htmlmotion-range { -webkit-appearance:none; appearance:none; flex:1 1 160px; min-width:60px; height:22px; margin:0; padding:0; background:transparent; cursor:pointer; }\
  .htmlmotion-range::-webkit-slider-runnable-track { height:4px; border-radius:99px; background:linear-gradient(90deg, #ffc857 0%, #ffc857 var(--p,0%), rgba(244,239,230,.18) var(--p,0%), rgba(244,239,230,.18) 100%); }\
  .htmlmotion-range::-webkit-slider-thumb { -webkit-appearance:none; appearance:none; width:14px; height:14px; margin-top:-5px; border-radius:50%; background:#fff7e8; box-shadow:0 0 0 1px rgba(0,0,0,.25), 0 0 12px rgba(255,200,87,.35); }\
  .htmlmotion-range::-moz-range-track { height:4px; border-radius:99px; background:rgba(244,239,230,.18); }\
  .htmlmotion-range::-moz-range-progress { height:4px; border-radius:99px; background:#ffc857; }\
  .htmlmotion-range::-moz-range-thumb { width:14px; height:14px; border:0; border-radius:50%; background:#fff7e8; }\
  .htmlmotion-right { display:flex; gap:9px; flex:none; margin-left:2px; }\
  .htmlmotion-bigplay { position:absolute; left:50%; top:50%; transform:translate(-50%,-50%); width:88px; height:88px; display:grid; place-items:center; padding:0; border:1px solid rgba(244,239,230,.4); border-radius:50%; background:rgba(5,8,14,.5); color:#f4efe6; cursor:pointer; backdrop-filter:blur(10px); -webkit-backdrop-filter:blur(10px); transition:opacity .28s ease, transform .28s ease, background .2s ease; }\
  .htmlmotion-bigplay:hover { background:rgba(8,12,22,.72); border-color:rgba(244,239,230,.8); }\
  .htmlmotion-bigplay svg { width:30px; height:30px; margin-left:4px; fill:currentColor; }\
  .htmlmotion-shell.is-playing .htmlmotion-bigplay { opacity:0; pointer-events:none; transform:translate(-50%,-50%) scale(1.08); }\
  .htmlmotion-hint { position:absolute; left:16px; bottom:14px; padding:5px 9px; border:1px solid rgba(244,239,230,.16); border-radius:3px; background:rgba(5,8,14,.55); color:rgba(244,239,230,.62); font:9px/1.5 "Cascadia Mono","JetBrains Mono",Consolas,monospace; letter-spacing:.12em; pointer-events:none; }\
  .htmlmotion-shell.is-playing .htmlmotion-hint { opacity:0; }\
  html.htmlmotion-export, html.htmlmotion-export body { width:100% !important; height:100% !important; margin:0 !important; overflow:hidden !important; background:#020308 !important; }\
  html.htmlmotion-export .htmlmotion-shell { position:fixed; inset:0; display:block; width:100vw; height:100vh; background:#000; }\
  html.htmlmotion-export .htmlmotion-viewport { position:absolute; inset:0; width:100vw; height:100vh; display:block; background:#000; cursor:default; }\
  html.htmlmotion-export .htmlmotion-canvas { width:100vw !important; height:100vh !important; object-fit:contain; }\
  html.htmlmotion-export .htmlmotion-bar, html.htmlmotion-export .htmlmotion-bigplay, html.htmlmotion-export .htmlmotion-hint { display:none !important; }\
  @media (max-width:560px) { .htmlmotion-bar { gap:8px; padding:8px 10px calc(8px + env(safe-area-inset-bottom, 0px)); } .htmlmotion-btn { width:32px; height:32px; } .htmlmotion-time { min-width:0; font-size:10px; } .htmlmotion-bigplay { width:70px; height:70px; } .htmlmotion-bigplay svg { width:24px; height:24px; } .htmlmotion-hint { display:none; } }\
  ';

  var ICONS = {
    play: '<svg class="ico-play" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.2v13.6a.8.8 0 0 0 1.22.68l10.8-6.8a.8.8 0 0 0 0-1.36L9.22 4.52A.8.8 0 0 0 8 5.2z"/></svg>',
    pause: '<svg class="ico-pause" viewBox="0 0 24 24" aria-hidden="true"><rect x="6.5" y="5" width="4" height="14" rx="1"/><rect x="13.5" y="5" width="4" height="14" rx="1"/></svg>',
    vol: '<svg class="ico-vol" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9.2h3.2L12 5v14l-4.8-4.2H4z"/><path d="M15.3 8.6a5 5 0 0 1 0 6.8M18 6a8.6 8.6 0 0 1 0 12" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>',
    muted: '<svg class="ico-muted" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9.2h3.2L12 5v14l-4.8-4.2H4z"/><path d="M16 9.2l5 5.6M21 9.2l-5 5.6" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>',
    fs: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4.5 9V4.5H9M15 4.5h4.5V9M19.5 15v4.5H15M9 19.5H4.5V15" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    big: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.2v13.6a.8.8 0 0 0 1.22.68l10.8-6.8a.8.8 0 0 0 0-1.36L9.22 4.52A.8.8 0 0 0 8 5.2z"/></svg>'
  };

  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function fmtTime(sec) {
    sec = Math.max(0, Math.floor(sec));
    var m = Math.floor(sec / 60), s = sec % 60;
    return (m < 10 ? '0' : '') + m + ':' + (s < 10 ? '0' : '') + s;
  }
  function injectStyle() {
    if (document.getElementById('htmlmotion-runtime-style')) return;
    var st = document.createElement('style');
    st.id = 'htmlmotion-runtime-style';
    st.textContent = CSS;
    (document.head || document.documentElement).appendChild(st);
  }
  function makeButton(className, html, label) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'htmlmotion-btn ' + className;
    b.innerHTML = html;
    b.setAttribute('aria-label', label);
    b.title = label;
    return b;
  }

  /**
   * HTMLMotion.create({
   *   width, height, fps, duration, audio, title, artist, background,
   *   render(ctx, t, env) { // draw at time t in author pixels
   *   }
   * })
   */
  function create(opts) {
    opts = opts || {};
    if (typeof opts.render !== 'function') throw new Error('HTMLMotion.create: opts.render(ctx, t, env) is required');
    var W = Math.max(1, Math.round(Number(opts.width) || 1920));
    var H = Math.max(1, Math.round(Number(opts.height) || 1080));
    var FPS = Math.max(1, Math.round(Number(opts.fps) || 30));
    var DURATION = Number(opts.duration);
    if (!(DURATION > 0) || !isFinite(DURATION)) throw new Error('HTMLMotion.create: opts.duration must be a positive number');
    var BG = opts.background || '#05060a';
    var audioSrc = opts.audio ? String(opts.audio) : null;

    injectStyle();
    document.documentElement.classList.add('htmlmotion-html');

    var shell = document.createElement('div');
    shell.className = 'htmlmotion-shell';
    var viewport = document.createElement('div');
    viewport.className = 'htmlmotion-viewport';
    var canvas = document.createElement('canvas');
    canvas.className = 'htmlmotion-canvas';
    canvas.width = W; canvas.height = H;
    canvas.setAttribute('role', 'img');
    canvas.setAttribute('aria-label', opts.title || 'HTMLMotion animation');
    var ctx = canvas.getContext('2d', { alpha: false });
    var bigPlay = document.createElement('button');
    bigPlay.type = 'button';
    bigPlay.className = 'htmlmotion-bigplay';
    bigPlay.innerHTML = ICONS.big;
    bigPlay.setAttribute('aria-label', '播放');
    bigPlay.title = '播放';
    var hint = document.createElement('div');
    hint.className = 'htmlmotion-hint';
    hint.textContent = 'SPACE 播放/暂停 · ← → 快进 · F 全屏';

    viewport.appendChild(canvas);
    viewport.appendChild(bigPlay);
    viewport.appendChild(hint);

    var bar = document.createElement('div');
    bar.className = 'htmlmotion-bar';
    var playBtn = makeButton('htmlmotion-play', ICONS.play + ICONS.pause, '播放');
    var timeEl = document.createElement('div');
    timeEl.className = 'htmlmotion-time';
    timeEl.innerHTML = '<span class="cur">00:00</span><span class="sep">/</span><span class="dur">' + fmtTime(DURATION) + '</span>';
    var curEl = timeEl.querySelector('.cur');
    var range = document.createElement('input');
    range.className = 'htmlmotion-range';
    range.type = 'range'; range.min = '0'; range.max = String(DURATION); range.step = '0.01'; range.value = '0';
    range.setAttribute('aria-label', '进度');
    var right = document.createElement('div');
    right.className = 'htmlmotion-right';
    var muteBtn = makeButton('htmlmotion-mute', ICONS.vol + ICONS.muted, '静音');
    var fsBtn = makeButton('htmlmotion-fs', ICONS.fs, '全屏');
    right.appendChild(muteBtn); right.appendChild(fsBtn);
    bar.appendChild(playBtn); bar.appendChild(timeEl); bar.appendChild(range); bar.appendChild(right);
    shell.appendChild(viewport); shell.appendChild(bar);
    (document.body || document.documentElement).appendChild(shell);

    var audio = null, audioUsable = false;
    if (audioSrc) {
      audio = new Audio();
      audio.preload = 'auto';
      audio.src = audioSrc;
      audioUsable = true;
      audio.addEventListener('error', function () {
        audioUsable = false;
        if (playing && !exportMode) startSilentClock(t);
        updateUI();
      });
      audio.addEventListener('ended', function () {
        if (exportMode) return;
        if (!playing) return;
        var ad = audio.duration;
        if (isFinite(ad) && ad + 0.02 < DURATION) {
          // The preview can keep animating silently if the music is shorter.
          audioUsable = false;
          startSilentClock(ad);
          return;
        }
        finishPlayback();
      });
      audio.addEventListener('volumechange', updateUI);
      try { audio.load(); } catch (e) {}
    }
    if (!audio) { muteBtn.style.display = 'none'; }

    var t = 0, playing = false, raf = 0, exportMode = false, seeking = false;
    var perfBase = 0, perfT0 = 0;
    var envCache = { width: W, height: H, fps: FPS, duration: DURATION, progress: 0 };

    function drawAt(time) {
      t = clamp(Number(time) || 0, 0, DURATION);
      ctx.save();
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
      ctx.fillStyle = BG;
      ctx.fillRect(0, 0, W, H);
      envCache.progress = DURATION > 0 ? t / DURATION : 0;
      envCache.time = t;
      try { opts.render(ctx, t, envCache); } finally { ctx.restore(); }
      envCache.time = t;
    }

    function readClock() {
      if (playing) {
        if (audio && audioUsable) return clamp(audio.currentTime || 0, 0, DURATION);
        return clamp(perfT0 + (performance.now() - perfBase) / 1000, 0, DURATION);
      }
      return t;
    }
    function startSilentClock(from) {
      perfT0 = clamp(from, 0, DURATION);
      perfBase = performance.now();
    }
    function pauseAudio() {
      if (audio) { try { audio.pause(); } catch (e) {} }
    }
    function stopLoop() {
      if (raf) { cancelAnimationFrame(raf); raf = 0; }
    }
    function finishPlayback() {
      playing = false;
      stopLoop();
      pauseAudio();
      t = DURATION;
      drawAt(t);
      updateUI();
    }
    function tick() {
      if (!playing || exportMode) return;
      var ct = readClock();
      t = ct;
      drawAt(ct);
      updateUI();
      if (ct >= DURATION - 0.0005) { finishPlayback(); return; }
      raf = requestAnimationFrame(tick);
    }
    function play() {
      if (exportMode || playing) return;
      if (t >= DURATION - 0.02) t = 0;
      playing = true;
      shell.classList.add('is-playing');
      if (audio && audioUsable) {
        try { audio.currentTime = t; } catch (e) {}
        var p = null;
        try { p = audio.play(); } catch (e) {}
        if (p && typeof p.catch === 'function') {
          p.catch(function () {
            audioUsable = false;
            if (playing) { startSilentClock(t); updateUI(); }
          });
        }
      } else {
        startSilentClock(t);
      }
      updateUI();
      if (!raf) raf = requestAnimationFrame(tick);
    }
    function pause() {
      if (!playing) return;
      t = readClock();
      playing = false;
      stopLoop();
      pauseAudio();
      drawAt(t);
      updateUI();
    }
    function togglePlay() { if (playing) pause(); else play(); }
    function seek(time) {
      var target = clamp(Number(time) || 0, 0, DURATION);
      t = target;
      if (playing) {
        if (audio && audioUsable) { try { audio.currentTime = target; } catch (e) {} }
        else startSilentClock(target);
      } else {
        if (audio && audioUsable) { try { audio.currentTime = target; } catch (e) {} }
      }
      drawAt(target);
      updateUI();
    }
    function updateUI() {
      shell.classList.toggle('is-playing', playing);
      if (curEl) curEl.textContent = fmtTime(playing ? readClock() : t);
      var pct = DURATION > 0 ? clamp((playing ? readClock() : t) / DURATION, 0, 1) : 0;
      range.style.setProperty('--p', (pct * 100).toFixed(2) + '%');
      if (!seeking) range.value = String((pct * DURATION).toFixed(2));
      range.setAttribute('aria-valuetext', fmtTime(pct * DURATION));
      var label = playing ? '暂停' : '播放';
      playBtn.setAttribute('aria-label', label); playBtn.title = label;
      bigPlay.setAttribute('aria-label', '播放'); bigPlay.title = '播放';
      if (audio) {
        var muted = !!audio.muted;
        shell.classList.toggle('is-muted', muted);
        muteBtn.setAttribute('aria-label', muted ? '取消静音' : '静音');
        muteBtn.title = muted ? '取消静音' : '静音';
        muteBtn.style.display = audioUsable ? '' : 'none';
      } else {
        muteBtn.style.display = 'none';
      }
    }
    function setExportMode(on) {
      exportMode = !!on;
      if (exportMode) {
        if (playing) {
          t = readClock(); playing = false; stopLoop(); pauseAudio();
        }
        document.documentElement.classList.add('htmlmotion-export');
        shell.classList.remove('is-playing');
      } else {
        document.documentElement.classList.remove('htmlmotion-export');
      }
    }
    function toggleMute() {
      if (!audio || !audioUsable) return;
      audio.muted = !audio.muted;
      updateUI();
    }
    function toggleFullscreen() {
      try {
        if (document.fullscreenElement) {
          if (document.exitFullscreen) { var q = document.exitFullscreen(); if (q && q.catch) q.catch(function () {}); }
        } else if (document.documentElement.requestFullscreen) {
          var p = document.documentElement.requestFullscreen(); if (p && p.catch) p.catch(function () {});
        }
      } catch (e) {}
    }

    bigPlay.addEventListener('click', function (ev) { ev.stopPropagation(); togglePlay(); });
    playBtn.addEventListener('click', function (ev) { ev.stopPropagation(); togglePlay(); });
    viewport.addEventListener('click', function () { togglePlay(); });
    muteBtn.addEventListener('click', function (ev) { ev.stopPropagation(); toggleMute(); });
    fsBtn.addEventListener('click', function (ev) { ev.stopPropagation(); toggleFullscreen(); });
    range.addEventListener('pointerdown', function () { seeking = true; });
    window.addEventListener('pointerup', function () { if (seeking) { seeking = false; } });
    range.addEventListener('input', function () { seeking = true; seek(Number(range.value)); });
    range.addEventListener('change', function () { seeking = false; });
    window.addEventListener('keydown', function (ev) {
      if (exportMode) return;
      if (ev.defaultPrevented || ev.altKey || ev.ctrlKey || ev.metaKey) return;
      var tag = ev.target && ev.target.tagName ? ev.target.tagName.toLowerCase() : '';
      var key = ev.key;
      if (key === ' ' || key === 'Spacebar' || ev.code === 'Space') {
        if (tag === 'button' || tag === 'input') return;
        ev.preventDefault(); togglePlay();
      } else if (key === 'ArrowLeft' || key === 'ArrowRight') {
        if (tag === 'input') return;
        ev.preventDefault(); seek(t + (key === 'ArrowRight' ? 5 : -5));
      } else if (key === 'm' || key === 'M') {
        toggleMute();
      } else if (key === 'f' || key === 'F') {
        toggleFullscreen();
      }
    });
    document.addEventListener('fullscreenchange', updateUI);

    var ready = (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(function () {
      if (!playing && !exportMode) drawAt(t);
    });

    drawAt(0);
    updateUI();

    var api = {
      duration: DURATION, width: W, height: H, fps: FPS,
      audio: audioSrc, title: opts.title || '', artist: opts.artist || '',
      renderAt: function (time) { drawAt(time); },
      setExportMode: setExportMode,
      play: play, pause: pause, seek: seek, toggle: togglePlay,
      ready: ready
    };
    global.htmlmotion = api;
    return api;
  }

  global.HTMLMotion = { create: create, version: '0.1.0' };
})(window);
