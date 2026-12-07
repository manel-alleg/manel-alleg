import numpy as np, soundfile as sf
from scipy.signal import fftconvolve, butter, sosfilt, resample_poly
SR = 48000
DUR = 62.0
N = int(SR * DUR)
rng = np.random.default_rng(7)
BPM = 80.0
BEAT = 60 / BPM

def midi(m): return 440.0 * 2 ** ((m - 69) / 12)
def t_(n): return np.arange(n) / SR
def lp(x, fc, order=2):
    return sosfilt(butter(order, fc / (SR / 2), 'low', output='sos'), x)
def hp(x, fc, order=2):
    return sosfilt(butter(order, fc / (SR / 2), 'high', output='sos'), x)
def bp(x, lo, hi):
    return sosfilt(butter(2, [lo / (SR / 2), hi / (SR / 2)], 'band', output='sos'), x)

def reverb_ir(sec=3.2, decay=2.6, seed=1):
    r = np.random.default_rng(seed)
    n = int(SR * sec); t = t_(n)
    ir = r.standard_normal((n, 2)) * np.exp(-t * decay)[:, None]
    ir[:, 0] = lp(ir[:, 0], 6500); ir[:, 1] = lp(ir[:, 1], 6500)
    ir[: int(SR * 0.015)] = 0
    return ir / np.sqrt((ir ** 2).sum(0))

IR = reverb_ir()
def verb(x, wet=0.35):
    if x.ndim == 1: x = np.stack([x, x], 1)
    y = np.stack([fftconvolve(x[:, c], IR[:, c])[: len(x)] for c in range(2)], 1)
    return x * (1 - wet) + y * wet * 1.6

def place(buf, sig, t0, gain=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= len(buf): return
    s = sig[: len(buf) - i]
    if s.ndim == 1:
        l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
        buf[i:i + len(s), 0] += s * gain * l * 1.41
        buf[i:i + len(s), 1] += s * gain * r * 1.41
    else:
        buf[i:i + len(s)] += s * gain

def env_curve(points):
    """piecewise-linear automation, points: [(t, v), ...]"""
    t = t_(N); ts, vs = zip(*points)
    return np.interp(t, ts, vs)

# ---------------- PAD (warm detuned saw, lowpassed) ----------------
def saw(f, n, ph=0):
    t = t_(n); return 2 * ((f * t + ph) % 1) - 1

def pad_chord(notes, dur):
    n = int(SR * dur); out = np.zeros((n, 2))
    for m in notes:
        for d, p in [(-7, -0.6), (0, 0), (7, 0.6)]:
            f = midi(m) * 2 ** (d / 1200)
            s = saw(f, n, rng.random())
            l = np.cos((p + 1) * np.pi / 4); r = np.sin((p + 1) * np.pi / 4)
            out[:, 0] += s * l; out[:, 1] += s * r
    out[:, 0] = lp(out[:, 0], 900, 4); out[:, 1] = lp(out[:, 1], 900, 4)
    a = int(SR * 1.2); rl = int(SR * 1.5)
    e = np.ones(n); e[:a] = np.linspace(0, 1, a) ** 2; e[-rl:] = np.linspace(1, 0, rl) ** 2
    return out * e[:, None] / (len(notes) * 3)

# D Hijaz: D Eb F# G A Bb C
D3 = 50
CH = {
    'I': [D3, D3 + 4, D3 + 7, D3 + 12],          # D F# A D
    'bII': [D3 + 1, D3 + 5, D3 + 8, D3 + 13],     # Eb G Bb
    'vii': [D3 - 2, D3 + 1, D3 + 5, D3 + 10],     # C Eb G
    'iv': [D3 + 5, D3 + 8, D3 + 12, D3 + 17],     # G Bb D
}
prog = ['I', 'bII', 'I', 'vii', 'I', 'iv', 'bII', 'I']
mix_pad = np.zeros((N, 2))
bar = 4 * BEAT
t = 0.0; i = 0
while t < DUR:
    c = pad_chord(CH[prog[i % len(prog)]], bar + 1.6)
    place(mix_pad, c, t, 1.0); t += bar; i += 1
# drone
drone = np.zeros((N, 2))
dd = (saw(midi(D3 - 12), N) * 0.6 + np.sin(2 * np.pi * midi(D3 - 24) * t_(N)) * 0.9)
drone[:, 0] = lp(dd, 300); drone[:, 1] = drone[:, 0]
mix_pad = verb(mix_pad, 0.45)

# ---------------- OUD-LIKE PLUCKS (Karplus-Strong) ----------------
def pluck(f, dur=1.6, bright=0.5, seed=0):
    r = np.random.default_rng(seed)
    n = int(SR * dur); L = int(SR / f)
    buf = r.uniform(-1, 1, L); buf = lp(buf, 2000 + 5000 * bright, 1)
    out = np.zeros(n)
    for k in range(n):
        out[k] = buf[k % L]
        buf[k % L] = 0.996 * 0.5 * (buf[k % L] + buf[(k + 1) % L])
    out = hp(out, 90)
    out *= np.exp(-t_(n) * 1.2)
    return out

hijaz = [D3 + 12 + s for s in [0, 1, 4, 5, 7, 8, 10, 12, 13, 16]]  # D4 Eb F# G A Bb C D5 Eb5 F#5
# melodic phrases: (beat offset, scale degree, length beats)
phrase_a = [(0, 4, 1), (1, 5, .5), (1.5, 4, .5), (2, 3, 1), (3, 2, .5), (3.5, 1, .5), (4, 0, 2), (6.5, 1, .5), (7, 2, 1)]
phrase_b = [(0, 7, 1), (1, 6, .5), (1.5, 5, .5), (2, 4, 1.5), (3.5, 5, .5), (4, 4, .5), (4.5, 3, .5), (5, 2, 1), (6, 1, .5), (6.5, 2, .5), (7, 0, 1)]
phrase_c = [(0, 0, .5), (.5, 2, .5), (1, 4, 1), (2, 5, .5), (2.5, 4, .5), (3, 7, 2), (5, 6, .5), (5.5, 5, .5), (6, 4, 2)]
cache = {}
def note(deg, seed):
    key = (deg, seed % 3)
    if key not in cache: cache[key] = pluck(midi(hijaz[deg]), 1.8, 0.45, seed)
    return cache[key]

mel = np.zeros((N, 2))
def play_phrase(ph, t0, gain=1.0, oct_shift=0, seed=0):
    for j, (b, d, l) in enumerate(ph):
        s = note(d, seed + j)
        if oct_shift: s = resample_poly(s, 1, 2) if oct_shift > 0 else s
        place(mel, s, t0 + b * BEAT, gain * (0.85 + 0.3 * rng.random()), pan=-0.25)
        # tremolo double-hit on long notes (oud risha)
        if l >= 1.5:
            for q in range(1, int(l * 4)):
                place(mel, s[: int(SR * 0.4)] * 0.25, t0 + (b + q * 0.25) * BEAT, gain, pan=-0.25)

# timeline of phrases (section-aware, seconds)
sched = [
    (3.6, phrase_a, 0.55), (9.6, phrase_b, 0.55),
    (15.6, phrase_c, 0.7), (21.6, phrase_a, 0.75), (27.6, phrase_b, 0.75), (33.6, phrase_c, 0.8),
    (43.6, phrase_a, 0.65), (49.6, phrase_b, 0.55),
]
for k, (t0, ph, g) in enumerate(sched): play_phrase(ph, t0, g, seed=k * 11)
mel = verb(mel, 0.4)

# kanun-like shimmer arps (high, short plucks) during buffet
shim = np.zeros((N, 2))
arp = [7, 9, 11, 9, 7, 6, 4, 6]
hi_scale = [D3 + 24 + s for s in [0, 1, 4, 5, 7, 8, 10, 12, 13, 16, 17, 19]]
for k, t0 in enumerate(np.arange(20.85, 40.0, BEAT / 2)):
    deg = arp[k % len(arp)]
    s = pluck(midi(hi_scale[deg]), 0.6, 0.9, k) if k < 16 else None
    if s is None: s = cache.setdefault(('hi', deg), pluck(midi(hi_scale[deg]), 0.6, 0.9, deg))
    place(shim, s, t0, 0.18 + 0.05 * (k % 2), pan=0.45 if k % 2 else 0.2)
shim = verb(shim, 0.55)

# ---------------- PERCUSSION (frame drum dum/tek) ----------------
def dum():
    n = int(SR * 0.7); t = t_(n)
    f = 48 + 60 * np.exp(-t * 28)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6)
    s += lp(rng.standard_normal(n), 400) * np.exp(-t * 30) * 0.3
    return s
def tek():
    n = int(SR * 0.18); t = t_(n)
    s = bp(rng.standard_normal(n), 1800, 7000) * np.exp(-t * 45)
    s += np.sin(2 * np.pi * 420 * t) * np.exp(-t * 60) * 0.3
    return s * 0.7
def ka():
    n = int(SR * 0.12); t = t_(n)
    return bp(rng.standard_normal(n), 3000, 9000) * np.exp(-t * 70) * 0.35
DUM, TEK = dum(), tek()
# maqsum: D T . T D . T .  (8ths)
pat = ['D', 'T', 'k', 'T', 'D', 'k', 'T', 'k']
perc = np.zeros((N, 2))
for b8, t0 in enumerate(np.arange(12.0, 54.4, BEAT / 2)):
    h = pat[b8 % 8]
    if 40.25 <= t0 < 43.25: continue        # breath on slide 2
    if h == 'D': place(perc, DUM, t0, 0.9)
    elif h == 'T': place(perc, TEK, t0, 0.55, pan=0.15)
    else: place(perc, ka(), t0, 0.5, pan=-0.3)
perc_env = env_curve([(0, 0), (12, 0), (12.1, 0.35), (20.5, 0.45), (20.85, 1.0), (40.0, 1.0), (40.25, 0), (43.25, 0.8),
                      (46.9, 0.8), (47.2, 0.45), (54.0, 0.35), (54.4, 0), (DUR, 0)])
perc = verb(perc * perc_env[:, None], 0.18)

# ---------------- CINEMATIC FX ----------------
fx = np.zeros((N, 2))
def boom(big=1.0):
    n = int(SR * 4); t = t_(n)
    f = 32 + 70 * np.exp(-t * 9)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.3)
    s += lp(rng.standard_normal(n), 1200) * np.exp(-t * 7) * 0.35
    return s * big
def riser(sec):
    n = int(SR * sec); t = t_(n)
    x = rng.standard_normal(n); y = np.zeros(n)
    blk = 2048
    for k in range(0, n, blk):
        fc = 300 + 7000 * (k / n) ** 2
        y[k:k + blk] = bp(x[k:k + blk + 0], max(100, fc * 0.6), min(20000, fc * 1.4))[: len(y[k:k + blk])]
    return y * (t / sec) ** 2.2 * 0.6
def chime():
    n = int(SR * 3); t = t_(n); s = np.zeros(n)
    for m, a in [(86, 1), (93, .6), (98, .4), (105, .25)]:
        s += np.sin(2 * np.pi * midi(m) * t) * np.exp(-t * (1.5 + m / 60)) * a
    return s * 0.25
for tb, g in [(0.35, 0.9), (12.0, 0.75), (40.25, 0.6), (54.4, 1.0)]:
    place(fx, boom(g), tb, 0.9)
for tr, sec in [(10.0, 2.0), (52.4, 2.0)]:
    place(fx, riser(sec), tr, 0.5)
for tc in [1.6, 12.2, 40.4, 55.6]:
    place(fx, chime(), tc, 0.5, pan=0.2)
fx = verb(fx, 0.5)

# ---------------- MIX ----------------
pad_env = env_curve([(0, 0), (0.3, 0.6), (3.6, 0.7), (20.85, 0.55), (40.25, 0.75), (43.25, 0.55), (54.4, 0.8), (60, 0.5), (DUR, 0)])
music = (mix_pad * 0.55 * pad_env[:, None] + drone * 0.22 * pad_env[:, None] + mel * 0.65 + shim * 0.6 + perc * 0.55 + fx * 0.7)
music = hp(music.T, 28).T
fade = env_curve([(0, 1), (59.6, 1), (61.4, 0), (DUR, 0)])
music *= fade[:, None]
np.save('music.npy', music.astype(np.float32))
sf.write('music_raw.wav', music / np.abs(music).max() * 0.9, SR)
print('ok', np.abs(music).max())
