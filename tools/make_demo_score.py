#!/usr/bin/env python3
"""Generate the small original demo soundtrack used by the ORBIT example.

Pure Python standard library. The result is a 14-second, 120 BPM, stereo WAV;
encode it to MP3 with ffmpeg if you want a smaller preview asset:

    python tools/make_demo_score.py demo.wav
    ffmpeg -y -i demo.wav -codec:a libmp3lame -b:a 192k score.mp3
"""
from __future__ import annotations

import math
import random
import struct
import sys
import wave

SR = 44100
BPM = 120.0
BEAT = 60.0 / BPM
BAR = BEAT * 4
BARS = 7
DURATION = BAR * BARS
N = int(round(DURATION * SR))
TAU = math.tau

# MIDI note numbers for each bar: Fmaj7, Am7, Dm7, Bbmaj7, Fmaj7, C6, Fmaj7
CHORDS = [
    [53, 57, 60, 64], [57, 60, 64, 67], [50, 53, 57, 60],
    [58, 62, 65, 69], [53, 57, 60, 64], [60, 64, 67, 69], [53, 57, 60, 64],
]
BASS = [41, 45, 38, 46, 41, 48, 41]


def hz(m):
    return 440.0 * (2.0 ** ((m - 69) / 12.0))


def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def mix(left, right, t0, data, gain, pan=0.0):
    """Add a mono note into the stereo buffers, constant-power panning."""
    p = max(-1.0, min(1.0, pan))
    gl = math.cos((p + 1) * math.pi / 4) * gain
    gr = math.sin((p + 1) * math.pi / 4) * gain
    i0 = int(t0 * SR)
    for k, v in enumerate(data):
        j = i0 + k
        if 0 <= j < N:
            left[j] += v * gl
            right[j] += v * gr


def pad_note(freq, dur, attack=.35, release=.5):
    n = int(dur * SR)
    out = [0.0] * n
    ph = TAU * freq / SR
    for i in range(n):
        t = i / SR
        env = smoothstep(t / attack) * smoothstep((dur - t) / release)
        w = (math.sin(ph * i) + .42 * math.sin(ph * 2 * i + .2) + .26 * math.sin(ph * 1.004 * i) +
             .16 * math.sin(ph * 3 * i + 1.1))
        out[i] = w * env
    return out


def pluck(freq, dur=.46):
    n = int(dur * SR)
    out = [0.0] * n
    ph = TAU * freq / SR
    for i in range(n):
        t = i / SR
        env = min(1.0, t / .007) * math.exp(-t * 9.5)
        w = math.sin(ph * i) + .36 * math.sin(ph * 2 * i) * math.exp(-t * 20) + .14 * math.sin(ph * 3 * i) * math.exp(-t * 30)
        out[i] = w * env
    return out


def bass_note(freq, dur):
    n = int(dur * SR)
    out = [0.0] * n
    ph = TAU * freq / SR
    for i in range(n):
        t = i / SR
        env = min(1.0, t / .012) * (0.78 + 0.22 * math.exp(-t * 5)) * smoothstep((dur - t) / .06)
        s = math.sin(ph * i) + .18 * math.sin(2 * ph * i)
        out[i] = math.tanh(1.5 * s) * env
    return out


def kick(strong=True):
    n = int(.34 * SR)
    out = [0.0] * n
    phase = 0.0
    rnd = random.Random(7 if strong else 8)
    for i in range(n):
        t = i / SR
        f = 47 + 92 * math.exp(-t * 34)
        phase += TAU * f / SR
        env = math.exp(-t * 20) * (1 - math.exp(-t * 800))
        click = (rnd.random() * 2 - 1) * math.exp(-t * 600) * .25
        out[i] = (math.sin(phase) * env + click) * (1.0 if strong else .54)
    return out


def hat():
    n = int(.055 * SR)
    out = [0.0] * n
    rnd = random.Random(13)
    prev = 0.0
    for i in range(n):
        t = i / SR
        w = rnd.random() * 2 - 1
        out[i] = (w - prev) * math.exp(-t * 95)
        prev = w
    return out


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "score.wav"
    left = [0.0] * N
    right = [0.0] * N

    for bar in range(BARS):
        t0 = bar * BAR
        chord = CHORDS[bar]
        # pad: spread the four chord notes wide and quiet
        for j, m in enumerate(chord):
            pan = [-.55, -.2, .2, .55][j]
            mix(left, right, t0, pad_note(hz(m), BAR + .45), .062, pan)
        # bass: two warm notes per bar
        for half in range(2):
            mix(left, right, t0 + half * BAR / 2, bass_note(hz(BASS[bar] - 12), BAR / 2 - .06), .24, 0.0)
        # arpeggio in eighth notes
        order = [0, 1, 2, 3, 2, 1, 0, 2]
        for step in range(8):
            m = chord[order[step]] + 12
            ts = t0 + step * BEAT / 2
            pan = -.35 if step % 2 == 0 else .35
            pl = pluck(hz(m))
            mix(left, right, ts, pl, .105, pan)
            mix(left, right, ts + .375, pl, .03, -pan * .7)
            mix(left, right, ts + .75, pl, .011, pan * .5)
        # drums
        for b in range(4):
            tb = t0 + b * BEAT
            if b in (0, 2):
                mix(left, right, tb, kick(True), .34, 0.0)
            else:
                mix(left, right, tb, kick(False), .2, 0.0)
            if b in (1, 3):
                mix(left, right, tb, kick(False), .17, 0.0)
            # off-beat hat
            mix(left, right, tb + BEAT / 2, hat(), .05, .15 if b % 2 else -.15)
            if b in (1, 3):
                mix(left, right, tb, hat(), .035, -.2)

    peak = max(max(abs(v) for v in left), max(abs(v) for v in right)) or 1.0
    target = .86
    fade_in = int(.25 * SR)
    fade_out = int(.9 * SR)
    for i in range(N):
        g = target / peak
        if i < fade_in:
            g *= smoothstep(i / fade_in)
        if i > N - fade_out:
            g *= smoothstep((N - i) / fade_out)
        left[i] *= g
        right[i] *= g

    with wave.open(out_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        frames = bytearray()
        for l, r in zip(left, right):
            li = max(-32767, min(32767, int(l * 32767)))
            ri = max(-32767, min(32767, int(r * 32767)))
            frames += struct.pack("<hh", li, ri)
        wf.writeframes(bytes(frames))
    print(f"wrote {out_path}: {DURATION:.1f}s, {SR} Hz, stereo, peak {target}")


if __name__ == "__main__":
    main()
