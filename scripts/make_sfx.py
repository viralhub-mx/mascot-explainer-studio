#!/usr/bin/env python3
"""
make_sfx.py — the motion sound kit (v3.9), SYNTHESISED here so the licence is ours (CC0, no third-party source):
  whoosh_1/2  frame / image slides in          coin_1/2   a coin flies A -> B (two bright partials, short)
  ting_1/2    a number settles on its value     stamp_1/2  a stamp slams on a card (low thump + paper slap)
  pop_1/2     a word / icon / logo pops in
Two variants per kind so compose_scene.py never plays the same file twice in a row. Short tails (<= 0.45 s) and
peaks at -6 dBFS; compose_scene.py matches each file's loudness to the cue's reference sound, so SFX stay under the
voice and the end scene does not get louder (G13).

Usage: python scripts/make_sfx.py   (writes remotion-app/public/sfx/<kind>_<n>.wav, 44.1 kHz mono 16-bit)
"""
import wave
from pathlib import Path

import numpy as np

SR = 44100
OUT = Path(__file__).resolve().parent.parent / "remotion-app" / "public" / "sfx"
rng = np.random.default_rng(39)


def env(n, attack, decay):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    return a * np.exp(-np.maximum(0, t - attack) / decay)


def lowpass(x, cutoff):
    """one-pole low-pass with a per-sample cutoff (array or scalar)"""
    c = np.broadcast_to(np.asarray(cutoff, float), x.shape)
    a = 1 - np.exp(-2 * np.pi * c / SR)
    y = np.zeros_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += a[i] * (x[i] - acc)
        y[i] = acc
    return y


def whoosh(dur, f0, f1):
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    noise = rng.standard_normal(n)
    sweep = f0 * (f1 / f0) ** t
    band = lowpass(noise, sweep) - lowpass(noise, sweep * 0.35)
    shape = np.sin(np.pi * t) ** 1.6
    return band * shape


def ting(f, dur=0.45):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * f * 2.76 * t) + 0.2 * np.sin(2 * np.pi * f * 5.4 * t)
    return x * env(n, 0.002, 0.12)


def coin(f1, f2):
    a = ting(f1, 0.09)[: int(0.07 * SR)]
    b = ting(f2, 0.32)
    return np.concatenate([a, b])


def stamp(f, dur=0.32):
    n = int(dur * SR)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (f + 60 * np.exp(-t * 40)) * t) * env(n, 0.001, 0.07)
    slap = lowpass(rng.standard_normal(n), 2400) * env(n, 0.0005, 0.025)
    return thump + 0.9 * slap


def pop(f, dur=0.12):
    n = int(dur * SR)
    t = np.arange(n) / SR
    freq = f * (1 + 1.4 * np.exp(-t * 60))
    return np.sin(2 * np.pi * np.cumsum(freq) / SR) * env(n, 0.001, 0.03)


def save(name, x):
    x = np.concatenate([np.zeros(int(0.004 * SR)), x, np.zeros(int(0.02 * SR))])
    fade = min(len(x), int(0.02 * SR))
    x[-fade:] *= np.linspace(1, 0, fade)
    x = x / (np.max(np.abs(x)) + 1e-9) * 10 ** (-6 / 20)
    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
    print(f"[SFX] {name}.wav {len(x) / SR:.2f}s")


def main():
    save("whoosh_1", whoosh(0.38, 500, 5200))
    save("whoosh_2", whoosh(0.32, 800, 4200))
    save("ting_1", ting(1568))
    save("ting_2", ting(1760))
    save("coin_1", coin(988, 1319))
    save("coin_2", coin(1047, 1397))
    save("stamp_1", stamp(95))
    save("stamp_2", stamp(110))
    save("pop_1", pop(520))
    save("pop_2", pop(640))
    (OUT / "CREDITS.md").write_text(
        "# SFX\n\n"
        "* `whoosh_*`, `ting_*`, `coin_*`, `stamp_*`, `pop_*`: synthesised by `scripts/make_sfx.py` (this repo) — CC0, no third-party audio.\n"
        "* other files: CC0 kit already in the repo before v3.9 (see docs/PRODUCTION_RULES.md).\n", encoding="utf-8")


if __name__ == "__main__":
    main()
