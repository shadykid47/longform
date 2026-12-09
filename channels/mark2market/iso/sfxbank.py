#!/usr/bin/env python3
"""Procedural foley bank for the iso renderer (numpy only: the longform venv has no scipy).
Writes channels/mark2market/iso/sfx/<kind>_<n>.wav, a few takes per kind, once; mix.py loads them.
Materials, after the iso style test: steel coin, ceramic tile, wooden block, glass plink, ink pen, servo, low hum.
Usage: .venv/bin/python channels/mark2market/iso/sfxbank.py [--force]"""
import sys
from pathlib import Path
import numpy as np, soundfile as sf

SR = 48000
D = Path(__file__).resolve().parent / "sfx"
rng = np.random.default_rng(23)
T = lambda d: np.arange(int(d * SR)) / SR


def fft_filter(x, lo=None, hi=None):
    """Brick-wall-ish band filter with soft edges, done in the frequency domain."""
    n = len(x); X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / SR); g = np.ones_like(f)
    if lo: g *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)
    if hi: g *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * g, n)


bp = lambda x, lo, hi: fft_filter(x, lo, hi)
lp = lambda x, f: fft_filter(x, None, f)
hp = lambda x, f: fft_filter(x, f, None)
nz = lambda d: rng.standard_normal(int(d * SR))
ex = lambda d, tau: np.exp(-T(d) / tau)
def nrm(x, p=.9): m = np.abs(x).max(); return x * (p / m) if m > 0 else x
def fade(x, a=.003, b=.03):
    x = x.copy(); na, nb = min(len(x), int(a * SR)), min(len(x), int(b * SR))
    x[:na] *= np.linspace(0, 1, na); x[len(x) - nb:] *= np.linspace(1, 0, nb); return x
def partials(d, fs, taus, amps):
    t = T(d); return sum(a * np.sin(2 * np.pi * f * t + rng.random() * 6) * np.exp(-t / tau) for f, tau, a in zip(fs, taus, amps))


def tick(f=1900): d = .06; return nrm(np.sin(2 * np.pi * f * T(d)) * ex(d, .010) + hp(nz(d), 4000) * ex(d, .0015) * .4)
def coin(p=1.): d = .35; return nrm(partials(d, [2380 * p, 3710 * p, 5590 * p], [.12, .08, .05], [1, .6, .3]) + hp(nz(d), 3000) * ex(d, .002) * .5)
def clink(): d = .9; return nrm(partials(d, [1830, 2960, 4410, 6120], [.28, .18, .11, .06], [1, .7, .45, .25]) + hp(nz(d), 3500) * ex(d, .002) * .6)
def tile(p=1.): d = .18; return nrm(partials(d, [1450 * p, 3120 * p, 4700 * p], [.035, .02, .012], [1, .5, .3]) + bp(nz(d), 2000, 7000) * ex(d, .004) * .5)
def block(f=900): d = .16; return nrm(partials(d, [f, f * 2.32, f * .5], [.03, .012, .02], [1, .5, .4]) + hp(nz(d), 1500) * ex(d, .003) * .5)
def plink(p=1.): d = .4; return nrm(partials(d, [2100 * p, 3390 * p, 5020 * p], [.10, .06, .035], [1, .45, .2]) + hp(nz(d), 4000) * ex(d, .001) * .3)
def slide():
    d = .22; t = T(d); x = bp(nz(d), 900, 3200) * np.sin(np.pi * t / d) ** 1.5 * .5; y = np.zeros(int(.3 * SR)); y[:len(x)] += x
    c = tick(1300); y[int(.2 * SR):int(.2 * SR) + len(c)] += c * .6; return nrm(y)
def cut(): d = .32; t = T(d); return nrm(bp(nz(d), 1800, 5200) * (.5 + .5 * np.sign(np.sin(2 * np.pi * 38 * t))) * np.sin(np.pi * t / d) ** .6)
def servo(d=.4, up=0):
    t = T(d); f = (380 + 260 * (t / d)) if up else (520 - 120 * (t / d)); ph = 2 * np.pi * np.cumsum(f) / SR
    x = lp(np.sin(ph) + .35 * np.sin(2 * ph) + .15 * np.sin(3 * ph), 2200) * np.sin(np.pi * t / d) ** .5 + bp(nz(d), 2000, 5000) * .05
    return nrm(fade(x, .02, .06))
def marimba(m, d=1.4):
    f = 440 * 2 ** ((m - 69) / 12); t = T(d)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t / .55) + .35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t / .09) + .1 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t / .03)
    return nrm(fade(x + lp(nz(d), 2500) * ex(d, .004) * .15, .002, .2))
def rattle():
    d = .35; out = np.zeros(int(d * SR))
    for _ in range(90):
        s = int(rng.random() * (len(out) - 700)); L = 600; out[s:s + L] += rng.standard_normal(L) * np.exp(-np.arange(L) / (.0025 * SR)) * (.4 + rng.random() * .6)
    return nrm(bp(out, 1400, 6000) * np.exp(-T(d) / .15))
def hum(d=4.):
    t = T(d); x = np.sin(2 * np.pi * 60 * t) + .5 * np.sin(2 * np.pi * 120 * t) + .25 * np.sin(2 * np.pi * 180 * t) + lp(nz(d), 300) * .3
    return nrm(fade(x * (1 + .08 * np.sin(2 * np.pi * .3 * t)), .8, .8))

RECIPES = {
    'tick': [lambda f=f: tick(f) for f in (1500, 1900, 2300)], 'coin': [lambda p=p: coin(p) for p in (.94, 1, 1.06, 1.12)],
    'clink': [clink], 'tile': [lambda p=p: tile(p) for p in (.92, 1, 1.08)], 'block': [lambda f=f: block(f) for f in (760, 900, 1050)],
    'plink': [lambda p=p: plink(p) for p in (1, 1.12, 1.26)], 'slide': [slide], 'cut': [cut],
    'servo': [lambda: servo(up=0), lambda: servo(up=1)], 'note': [lambda m=m: marimba(m) for m in (72, 76, 79)],
    'rattle': [rattle], 'hum': [hum],
}


def build(force=False):
    D.mkdir(exist_ok=True)
    for k, fs in RECIPES.items():
        for i, fn in enumerate(fs):
            f = D / f"{k}_{i}.wav"
            if f.exists() and not force: continue
            sf.write(f, np.stack([fn()] * 2, 1).astype(np.float32), SR)


if __name__ == "__main__":
    build("--force" in sys.argv); print("bank:", D, len(list(D.glob('*.wav'))), "files")
