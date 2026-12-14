/* ORBIT — a 14 second demo film for HTMLMotion Studio.
 * Everything is a pure function of time, so the browser preview and the
 * exported video are the same film.
 */
(function () {
  'use strict';

  const W = 1920, H = 1080, TAU = Math.PI * 2, BEAT = 0.5;
  const F = {
    mono: '"Cascadia Mono","JetBrains Mono","SFMono-Regular",Consolas,"DejaVu Sans Mono","Liberation Mono","Courier New",monospace',
    display: '"Bahnschrift","DIN Alternate","Arial Narrow","Helvetica Neue",Arial,sans-serif',
    sans: '"Segoe UI","Microsoft YaHei","PingFang SC","Noto Sans CJK SC","Noto Sans SC",sans-serif',
    serif: '"Songti SC","STSong","SimSun","Noto Serif CJK SC","Source Han Serif SC",Georgia,serif'
  };
  const C = {
    ink: '#f4efe6', dim: 'rgba(244,239,230,.52)', faint: 'rgba(244,239,230,.16)',
    cyan: '#79f2ff', rose: '#ff4f7e', coral: '#ff7657', gold: '#ffc857', violet: '#a48bff', navy: '#030611'
  };

  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, k) => a + (b - a) * k;
  const smooth = (a, b, v) => { const x = clamp((v - a) / (b - a)); return x * x * (3 - 2 * x); };
  const easeOut = (x) => 1 - Math.pow(1 - clamp(x), 3);
  const win = (t, a, b, fi = .3, fo = .3) => Math.min(smooth(a, a + fi, t), 1 - smooth(b - fo, b, t));
  const hash = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453123; return s - Math.floor(s); };
  const pos = (x) => ((x % 1) + 1) % 1;
  const pulse = (t) => Math.pow(1 - pos(t / BEAT), 4);

  const _rgb = new Map();
  function rgba(hex, a) {
    let c = _rgb.get(hex);
    if (!c) {
      const h = hex.replace('#', '');
      const n = parseInt(h.length === 3 ? h.split('').map(x => x + x).join('') : h, 16);
      c = [(n >> 16) & 255, (n >> 8) & 255, n & 255]; _rgb.set(hex, c);
    }
    return `rgba(${c[0]},${c[1]},${c[2]},${clamp(a)})`;
  }

  const fontOf = (weight, size, family) => `${weight} ${size}px ${family}`;
  function textWidth(ctx, str, size, weight, family, spacing = 0) {
    ctx.save(); ctx.font = fontOf(weight, size, family);
    const chars = Array.from(String(str));
    let w = 0; for (const ch of chars) w += ctx.measureText(ch).width;
    w += size * spacing * Math.max(0, chars.length - 1);
    ctx.restore(); return w;
  }
  function text(ctx, str, x, y, o = {}) {
    const size = o.size ?? 24, family = o.family ?? F.sans, color = o.color ?? C.ink;
    const spacingPx = size * (o.spacing ?? 0);
    ctx.save();
    ctx.font = fontOf(o.weight ?? 500, size, family);
    ctx.fillStyle = color; ctx.strokeStyle = o.strokeColor ?? color;
    ctx.lineWidth = o.lineWidth ?? Math.max(1, size * .018);
    ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    ctx.globalAlpha *= (o.alpha ?? 1);
    ctx.textBaseline = o.baseline ?? 'middle';
    if (o.shadow) { ctx.shadowColor = o.shadow.color; ctx.shadowBlur = o.shadow.blur; ctx.shadowOffsetY = o.shadow.y ?? 0; ctx.shadowOffsetX = o.shadow.x ?? 0; }
    const chars = Array.from(String(str));
    if (!spacingPx) {
      ctx.textAlign = o.align ?? 'left';
      if (o.stroke) ctx.strokeText(String(str), x, y);
      if (o.fill !== false) ctx.fillText(String(str), x, y);
      ctx.restore(); return;
    }
    const widths = chars.map(ch => ctx.measureText(ch).width);
    const total = widths.reduce((a, b) => a + b, 0) + spacingPx * Math.max(0, chars.length - 1);
    let cx = (o.align ?? 'left') === 'center' ? x - total / 2 : (o.align === 'right' ? x - total : x);
    ctx.textAlign = 'left';
    for (let i = 0; i < chars.length; i++) {
      if (o.stroke) ctx.strokeText(chars[i], cx, y);
      if (o.fill !== false) ctx.fillText(chars[i], cx, y);
      cx += widths[i] + spacingPx;
    }
    ctx.restore();
  }

  const STARS = Array.from({ length: 210 }, (_, i) => ({
    x: hash(i + 1), y: hash(i + 501), r: .5 + hash(i + 1001) * 1.5,
    tw: hash(i + 1501) * 6.2, sp: .4 + hash(i + 2001) * 1.3, tint: i % 11
  }));

  function glow(ctx, x, y, r, color, a) {
    if (a <= .002 || r <= .1) return;
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha *= a;
    const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, rgba(color, .95)); g.addColorStop(.16, rgba(color, .56));
    g.addColorStop(.45, rgba(color, .16)); g.addColorStop(1, rgba(color, 0));
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill(); ctx.restore();
  }

  function drawStars(ctx, t, alpha) {
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    for (let i = 0; i < STARS.length; i++) {
      const s = STARS[i];
      const tw = .35 + .65 * Math.pow(.5 + .5 * Math.sin(t * s.sp + s.tw), 2);
      const x = s.x * W + Math.sin(t * .07 + s.tw) * 5, y = s.y * H + Math.cos(t * .05 + s.tw) * 4;
      const col = s.tint === 0 ? rgba(C.cyan, .75) : s.tint === 1 ? rgba(C.rose, .6) : rgba('#dbe8ff', .72);
      ctx.fillStyle = col; ctx.globalAlpha = alpha * (.25 + .6 * tw);
      ctx.beginPath(); ctx.arc(x, y, s.r * (.75 + .3 * tw), 0, TAU); ctx.fill();
    }
    ctx.restore();
  }

  function drawHorizon(ctx, t, alpha) {
    if (alpha <= .002) return;
    const hy = H * .79;
    ctx.save(); ctx.globalAlpha = alpha;
    ctx.strokeStyle = rgba(C.cyan, .22); ctx.lineWidth = 1;
    for (let i = -18; i <= 18; i++) {
      const bx = W * .5 + i * W * .055, tx = W * .5 + i * W * .009;
      ctx.beginPath(); ctx.moveTo(tx, hy); ctx.lineTo(bx, H * 1.08); ctx.stroke();
    }
    const scroll = (t * .1) % 1;
    for (let j = 0; j < 14; j++) {
      const z = (j / 14 + scroll) % 1;
      const y = hy + (H - hy) * Math.pow(z, 2.1);
      ctx.strokeStyle = rgba(C.cyan, .03 + z * .16);
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
    }
    const hg = ctx.createLinearGradient(W * .1, 0, W * .9, 0);
    hg.addColorStop(0, 'rgba(121,242,255,0)'); hg.addColorStop(.5, 'rgba(121,242,255,.55)'); hg.addColorStop(1, 'rgba(121,242,255,0)');
    ctx.strokeStyle = hg; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(0, hy); ctx.lineTo(W, hy); ctx.stroke();
    ctx.restore();
  }

  function drawPlanet(ctx, cx, cy, R, t, beat, alpha) {
    if (alpha <= .003) return;
    ctx.save(); ctx.globalAlpha *= alpha;

    glow(ctx, cx, cy, R * 2.25, C.cyan, .16 + .06 * beat);
    glow(ctx, cx, cy, R * 1.25, C.rose, .1 + .03 * beat);

    // tick halo
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(t * .08);
    ctx.strokeStyle = rgba(C.ink, .28); ctx.lineWidth = 1.4;
    for (let i = 0; i < 72; i++) {
      const a = i / 72 * TAU, r1 = R * 1.13, r2 = r1 + (i % 6 === 0 ? 23 : 10);
      ctx.beginPath(); ctx.moveTo(Math.cos(a) * r1, Math.sin(a) * r1); ctx.lineTo(Math.cos(a) * r2, Math.sin(a) * r2); ctx.stroke();
    }
    ctx.restore();

    // orbits
    const orbits = [
      { rx: R * 1.62, ry: R * .38, tilt: -.42, ph: t * .85 + .6, col: C.rose, size: R * .03 },
      { rx: R * 1.96, ry: R * .51, tilt: .56, ph: -t * .63 + 2.1, col: C.cyan, size: R * .025 },
      { rx: R * 1.2, ry: R * .255, tilt: 1.23, ph: t * 1.1 + .2, col: C.gold, size: R * .016 }
    ];
    for (const o of orbits) {
      ctx.save(); ctx.translate(cx, cy); ctx.rotate(o.tilt);
      ctx.strokeStyle = rgba(o.col, .26); ctx.lineWidth = Math.max(1, R * .007);
      ctx.beginPath(); ctx.ellipse(0, 0, o.rx, o.ry, 0, 0, TAU); ctx.stroke();
      ctx.strokeStyle = rgba(o.col, .07); ctx.lineWidth = Math.max(2, R * .03);
      ctx.beginPath(); ctx.ellipse(0, 0, o.rx, o.ry, 0, 0, TAU); ctx.stroke();
      const px = Math.cos(o.ph) * o.rx, py = Math.sin(o.ph) * o.ry;
      glow(ctx, px, py, o.size * 9, o.col, .8);
      ctx.fillStyle = '#fff8ef'; ctx.beginPath(); ctx.arc(px, py, o.size, 0, TAU); ctx.fill();
      ctx.restore();
    }

    // sphere
    const body = ctx.createRadialGradient(cx - R * .3, cy - R * .35, R * .05, cx, cy, R * 1.05);
    body.addColorStop(0, '#3b6b9e'); body.addColorStop(.5, '#152b4a'); body.addColorStop(1, '#060d1a');
    ctx.fillStyle = body; ctx.beginPath(); ctx.arc(cx, cy, R, 0, TAU); ctx.fill();

    ctx.save(); ctx.beginPath(); ctx.arc(cx, cy, R, 0, TAU); ctx.clip();
    // latitude rings
    for (let k = -2; k <= 2; k++) {
      const yy = cy + R * k * .29, rr = Math.sqrt(Math.max(0, 1 - (k * .29) ** 2)) * R;
      ctx.strokeStyle = rgba(C.cyan, k === 0 ? .26 : .15); ctx.lineWidth = Math.max(1, R * .007);
      ctx.beginPath(); ctx.ellipse(cx, yy, rr, rr * .28, 0, 0, TAU); ctx.stroke();
    }
    // rotating meridians
    const rot = t * .22;
    for (let k = 0; k < 7; k++) {
      const rx = Math.abs(Math.cos(rot + k * Math.PI / 7)) * R;
      ctx.strokeStyle = rgba(k % 2 ? C.cyan : C.ink, .13); ctx.lineWidth = Math.max(1, R * .0065);
      ctx.beginPath(); ctx.ellipse(cx, cy, rx, R, 0, 0, TAU); ctx.stroke();
    }
    // moving sheen
    const shx = cx + Math.cos(t * .25 - .8) * R * .42;
    const sh = ctx.createRadialGradient(shx, cy - R * .4, 0, shx, cy - R * .4, R * .9);
    sh.addColorStop(0, 'rgba(255,255,255,.2)'); sh.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = sh; ctx.fillRect(cx - R, cy - R, R * 2, R * 2);
    ctx.restore();

    ctx.strokeStyle = rgba(C.ink, .34); ctx.lineWidth = Math.max(1.2, R * .01);
    ctx.beginPath(); ctx.arc(cx, cy, R, 0, TAU); ctx.stroke();

    // core
    glow(ctx, cx, cy, R * .85, C.gold, .2 + .14 * beat);
    const core = ctx.createRadialGradient(cx - R * .06, cy - R * .08, 0, cx, cy, R * .6);
    core.addColorStop(0, 'rgba(255,252,236,.98)'); core.addColorStop(.16, rgba(C.gold, .9));
    core.addColorStop(.48, rgba(C.rose, .28)); core.addColorStop(1, rgba(C.rose, 0));
    ctx.fillStyle = core; ctx.beginPath(); ctx.arc(cx, cy, R * (.55 + .035 * beat), 0, TAU); ctx.fill();
    ctx.strokeStyle = rgba(C.ink, .3); ctx.lineWidth = 1.4; ctx.beginPath(); ctx.arc(cx, cy, R * .29, 0, TAU); ctx.stroke();
    ctx.fillStyle = '#fffaf0'; ctx.beginPath(); ctx.arc(cx, cy, R * .034, 0, TAU); ctx.fill();

    ctx.restore();
  }

  function drawTitle(ctx, t, beat) {
    const a = win(t, 2.65, 6.95, .45, .4);
    if (a <= .002) return;
    const enter = easeOut(clamp((t - 2.65) / .55));
    const gl = Math.max(0, 1 - (t - 2.65) / .5) * .9 + .16;
    ctx.save();
    ctx.translate(W * .5, H * .445); ctx.scale(1 + (1 - enter) * .08, 1 + (1 - enter) * .08); ctx.translate(-W * .5, -H * .445);
    const size = 344;
    const o = { size, weight: 800, family: F.display, align: 'center', spacing: .035, baseline: 'middle' };
    text(ctx, 'ORBIT', W * .5 - 8 * gl, H * .445, { ...o, color: C.cyan, alpha: a * .36 * gl, fill: true });
    text(ctx, 'ORBIT', W * .5 + 8 * gl, H * .445, { ...o, color: C.rose, alpha: a * .38 * gl, fill: true });
    text(ctx, 'ORBIT', W * .5, H * .445, { ...o, color: C.ink, alpha: a, stroke: true, strokeColor: rgba(C.navy, .45), lineWidth: 10, shadow: { color: 'rgba(0,0,0,.45)', blur: 30, y: 6 } });
    text(ctx, 'A TINY HTML FILM  /  MADE IN ONE FILE', W * .5, H * .585, { size: 20, weight: 500, family: F.mono, color: C.ink, alpha: a * .55, align: 'center', spacing: .26 });
    ctx.restore();
  }

  const CAPTIONS = [
    { s: 7.2, e: 9.05, n: '01', zh: '把一颗星球，写进一个 HTML', en: 'ONE CANVAS. ONE TIMELINE. ONE FILE.' },
    { s: 9.15, e: 10.85, n: '02', zh: '让每一帧，都跟着时间呼吸', en: 'EVERY FRAME FOLLOWS ONE CLOCK.' }
  ];
  function drawCaptions(ctx, t) {
    for (const c of CAPTIONS) {
      const a = win(t, c.s, c.e, .35, .3);
      if (a <= .002) continue;
      const x = W * .072 + (1 - a) * 26;
      ctx.save(); ctx.globalAlpha *= a;
      ctx.fillStyle = rgba(C.gold, .9); ctx.fillRect(x, H * .512, 44, 3);
      text(ctx, c.n, x + 62, H * .512, { size: 18, weight: 600, family: F.mono, color: C.gold, spacing: .16, alpha: .8 });
      text(ctx, 'CHAPTER', x + 100, H * .512, { size: 15, weight: 500, family: F.mono, color: C.dim, spacing: .24 });
      text(ctx, c.zh, x, H * .595, { size: 58, weight: 700, family: F.serif, color: C.ink, spacing: .04, shadow: { color: 'rgba(0,0,0,.5)', blur: 24, y: 3 } });
      text(ctx, c.en, x + 2, H * .662, { size: 19, weight: 500, family: F.mono, color: C.ink, alpha: .55, spacing: .17 });
      ctx.restore();
    }
  }

  function drawBoot(ctx, t) {
    const a = win(t, .15, 2.95, .5, .4);
    if (a <= .002) return;
    ctx.save(); ctx.globalAlpha *= a;
    const y = H * .36;
    ctx.strokeStyle = rgba(C.ink, .22); ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(W * .5 - 36, y); ctx.lineTo(W * .5 + 36, y); ctx.stroke();
    text(ctx, 'HTMLMotion STUDIO  /  DEMO REEL', W * .5, y - 27, { size: 17, weight: 500, family: F.mono, color: C.ink, alpha: .55, align: 'center', spacing: .28 });
    const enter = smooth(.15, 1.1, t);
    text(ctx, '14 seconds. One file.', W * .5, H * .285 - (1 - enter) * 12, { size: 50, weight: 700, family: F.serif, color: C.ink, alpha: .9 * enter, align: 'center', spacing: .04 });
    text(ctx, 'AN ORBIT IN FOURTEEN SECONDS', W * .5, y + 38, { size: 16, weight: 500, family: F.mono, color: C.ink, alpha: .38, align: 'center', spacing: .24 });
    ctx.restore();
  }

  function drawHud(ctx, t) {
    const a = smooth(.25, 1.1, t) * (1 - smooth(10.9, 11.35, t));
    if (a <= .002) return;
    ctx.save(); ctx.globalAlpha *= a;
    ctx.fillStyle = rgba(C.gold, .9); ctx.beginPath(); ctx.arc(62, 57, 4, 0, TAU); ctx.fill();
    text(ctx, 'HTMLMotion', 76, 57, { size: 16, weight: 600, family: F.mono, color: C.ink, alpha: .62, spacing: .2 });
    text(ctx, 'ORBIT / DEMO 01', W - 62, 57, { size: 15, weight: 500, family: F.mono, color: C.ink, alpha: .4, align: 'right', spacing: .22 });
    ctx.strokeStyle = rgba(C.ink, .13); ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(62, 80); ctx.lineTo(W - 62, 80); ctx.stroke();
    ctx.restore();
  }

  function drawEndCard(ctx, t, beat) {
    const a = smooth(11.15, 11.95, t) * (1 - smooth(13.62, 14.0, t));
    if (a <= .002) return;
    ctx.save(); ctx.globalAlpha *= a;
    // faint planet on the right for depth
    drawPlanet(ctx, W * .77, H * .54, 142, t, beat, .2);
    const cx = W * .5;
    const ky = H * .285;
    const kw = textWidth(ctx, 'HTMLMotion STUDIO', 17, 500, F.mono, .28);
    const lw = 30, gap = 16, total = lw + gap + kw;
    let x = cx - total / 2;
    ctx.strokeStyle = rgba(C.ink, .4); ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x, ky); ctx.lineTo(x + lw, ky); ctx.stroke(); x += lw + gap;
    text(ctx, 'HTMLMotion STUDIO', x, ky, { size: 17, weight: 500, family: F.mono, color: C.ink, alpha: .62, spacing: .28 });

    text(ctx, '写一次，导出它。', cx, H * .405, { size: 84, weight: 700, family: F.serif, color: C.ink, align: 'center', spacing: .05, shadow: { color: 'rgba(0,0,0,.45)', blur: 24, y: 3 } });
    text(ctx, 'WRITE IT.  PREVIEW IT.  EXPORT IT.', cx, H * .485, { size: 22, weight: 500, family: F.mono, color: C.ink, alpha: .52, align: 'center', spacing: .24 });

    // command pill
    const cmd = 'htmlmotion export .';
    const fs = 29;
    const cw = textWidth(ctx, cmd, fs, 500, F.mono, .02);
    const pw = cw + 76, ph = 66, py = H * .565;
    ctx.save();
    ctx.fillStyle = 'rgba(8,10,17,.78)'; ctx.strokeStyle = rgba(C.gold, .52); ctx.lineWidth = 1.3;
    const px = cx - pw / 2, r = 6;
    ctx.beginPath();
    ctx.moveTo(px + r, py - ph / 2); ctx.lineTo(px + pw - r, py - ph / 2); ctx.quadraticCurveTo(px + pw, py - ph / 2, px + pw, py - ph / 2 + r);
    ctx.lineTo(px + pw, py + ph / 2 - r); ctx.quadraticCurveTo(px + pw, py + ph / 2, px + pw - r, py + ph / 2);
    ctx.lineTo(px + r, py + ph / 2); ctx.quadraticCurveTo(px, py + ph / 2, px, py + ph / 2 - r);
    ctx.lineTo(px, py - ph / 2 + r); ctx.quadraticCurveTo(px, py - ph / 2, px + r, py - ph / 2); ctx.closePath();
    ctx.fill(); ctx.stroke();
    ctx.restore();
    ctx.fillStyle = rgba(C.gold, .9); ctx.beginPath(); ctx.arc(px + 29, py, 4.5, 0, TAU); ctx.fill();
    text(ctx, cmd, px + 48, py, { size: fs, weight: 500, family: F.mono, color: C.gold, alpha: .95, spacing: .02 });
    text(ctx, '1080p / 30fps / H.264 + AAC', cx, H * .655, { size: 17, weight: 500, family: F.mono, color: C.ink, alpha: .4, align: 'center', spacing: .2 });
    text(ctx, 'HTMLMotion STUDIO  ·  v0.1', cx, H * .82, { size: 20, weight: 600, family: F.mono, color: C.ink, alpha: .32, align: 'center', spacing: .32 });
    ctx.restore();
  }

  HTMLMotion.create({
    width: W, height: H, duration: 14.0, fps: 30,
    audio: 'audio/score.mp3',
    title: 'ORBIT — a 14 second HTMLMotion demo',
    artist: 'HTMLMotion Studio',
    background: '#030611',
    render(ctx, t, env) {
      const beat = pulse(t);

      // background
      const bg = ctx.createRadialGradient(W * .5, H * .5, 0, W * .5, H * .5, Math.max(W, H) * .8);
      bg.addColorStop(0, '#10253f'); bg.addColorStop(.42, '#07101f'); bg.addColorStop(1, C.navy);
      ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
      drawStars(ctx, t, 1);

      const mainIn = smooth(0.4, 1.8, t);
      const mainOut = 1 - smooth(10.85, 11.65, t);
      const sceneA = mainIn * mainOut;
      const capShift = smooth(6.55, 8.15, t) * (1 - smooth(10.55, 11.45, t));
      drawHorizon(ctx, t, sceneA * (.32 + .4 * smooth(0, 3, t)));

      // planet glides from centre stage to the right under the captions
      const px = W * .5 + W * .205 * capShift;
      const py = H * .52 - H * .06 * capShift;
      const pr = (214 + 6 * beat) * (1 - .11 * capShift);
      if (sceneA > .002) {
        ctx.save(); ctx.globalAlpha = sceneA;
        drawPlanet(ctx, px, py, pr, t, beat, 1);
        ctx.restore();
      }
      if (sceneA > .002) {
        ctx.save(); ctx.globalAlpha = sceneA;
        drawBoot(ctx, t);
        drawTitle(ctx, t, beat);
        drawCaptions(ctx, t);
        ctx.restore();
      }
      if (mainOut > .01) drawHud(ctx, t);
      drawEndCard(ctx, t, beat);

      // fade in from black
      if (t < .9) { ctx.fillStyle = `rgba(2,3,7,${(1 - easeOut(t / .9)) * .8})`; ctx.fillRect(0, 0, W, H); }
      // fade to black at the very end
      if (t > 13.72) { ctx.fillStyle = `rgba(2,3,7,${smooth(13.72, 14.0, t) * .82})`; ctx.fillRect(0, 0, W, H); }
    }
  });
})();
