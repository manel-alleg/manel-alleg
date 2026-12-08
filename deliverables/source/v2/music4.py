import numpy as np, soundfile as sf
from scipy.signal import fftconvolve, butter, sosfilt
SR = 48000
DUR = 50.0
N = int(SR * DUR)
rng = np.random.default_rng(5)
BEAT = 0.5; BAR = 2.0; E8 = 0.25; S16 = 0.125
END_HIT = 47.0

def midi(m): return 440.0 * 2 ** ((m - 69) / 12)
def tt(n): return np.arange(n) / SR
def F(x, kind, f, order=2): return sosfilt(butter(order, np.array(f) / (SR / 2), kind, output='sos'), x)
def place(buf, s, t, g=1.0, pan=0.0):
    i = int(round(t * SR))
    if i < 0 or i >= len(buf): return
    s = s[:len(buf) - i]
    if s.ndim == 1:
        l = np.cos((pan + 1) * np.pi / 4) * 1.414; r = np.sin((pan + 1) * np.pi / 4) * 1.414
        buf[i:i + len(s), 0] += s * g * l; buf[i:i + len(s), 1] += s * g * r
    else: buf[i:i + len(s)] += s * g
def saw(f, n, ph=None):
    if np.isscalar(f): ph_ = f * tt(n)
    else: ph_ = np.cumsum(f) / SR
    return 2 * ((ph_ + (rng.random() if ph is None else ph)) % 1) - 1

def mk_ir(sec, decay, seed, lp=8000):
    r = np.random.default_rng(seed); n = int(SR * sec)
    h = r.standard_normal((n, 2)) * np.exp(-tt(n) * decay)[:, None]
    h[:, 0] = F(h[:, 0], 'low', lp); h[:, 1] = F(h[:, 1], 'low', lp); h[:int(SR * 0.015)] = 0
    return h / np.sqrt((h ** 2).sum(0))
HALL = mk_ir(3.0, 2.2, 3); ROOM = mk_ir(1.0, 6, 4)
def verb(x, wet, ir=HALL):
    return x + np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in range(2)], 1) * wet
def pingpong(x, d=0.375, fb=0.33, wet=0.25):
    n = int(d * SR); out = np.zeros_like(x); tap = x.copy()
    for k in range(4):
        tap = np.roll(tap, n, 0); tap[:n] = 0; tap = tap[:, ::-1] * fb; out += tap
    return x + out * wet / fb

# ---------------- instruments
def piano(m, dur=2.2, vel=1.0):
    n = int(SR * dur); t = tt(n); f0 = midi(m); s = np.zeros(n)
    B = 0.0004
    for k in range(1, 12):
        fk = f0 * k * np.sqrt(1 + B * k * k)
        if fk > 16000: break
        a = (1 / k ** 1.1) * (1 if k % 7 else 0.3)
        s += a * np.sin(2 * np.pi * fk * t + rng.random() * 6) * np.exp(-t * (0.9 + 0.55 * k) * (1 + m / 90))
    s += F(rng.standard_normal(n), 'band', [1500, 6000]) * np.exp(-t * 120) * 0.08
    s *= np.minimum(1, t / 0.003)
    r = int(SR * 0.08); s[-r:] *= np.linspace(1, 0, r)
    return s * vel * 0.35

FORMANTS = {'a': [(730, 1.0, 90), (1090, 0.5, 110), (2440, 0.25, 160)],
            'o': [(500, 1.0, 80), (850, 0.6, 100), (2600, 0.15, 160)]}
def choir(m, dur, vowel='o', voices=6):
    n = int(SR * dur); t = tt(n); src = np.zeros(n)
    for v in range(voices):
        det = (rng.random() - 0.5) * 0.012
        vib = 1 + 0.006 * np.sin(2 * np.pi * (5 + rng.random()) * t + rng.random() * 6) * np.minimum(1, t / 0.3)
        src += saw(midi(m) * (1 + det) * vib, n)
    out = np.zeros(n)
    for fc, g, bw in FORMANTS[vowel]:
        out += F(src, 'band', [fc - bw, fc + bw]) * g
    a = int(SR * 0.09); r = int(SR * 0.18)
    e = np.ones(n); e[:a] = np.linspace(0, 1, a); e[-r:] *= np.linspace(1, 0, r)
    return out * e / voices * 2.2

def lead(m, dur):
    n = int(SR * dur); t = tt(n)
    vib = 1 + 0.008 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.15) / 0.2, 0, 1)
    f = midi(m) * vib
    s = 0.6 * saw(f, n) + 0.4 * saw(f * 1.004, n) + 0.3 * np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR))
    s = F(s, 'low', 4200, 3)
    a = int(SR * 0.01); r = int(SR * 0.06)
    e = np.ones(n); e[:a] = np.linspace(0, 1, a); e[-r:] *= np.linspace(1, 0, r)
    return s * e * 0.3

def strings(ms, dur, att=0.6):
    n = int(SR * dur); t = tt(n); out = np.zeros((n, 2))
    for m in ms:
        for k, d in enumerate([-10, -4, 3, 9]):
            vib = 1 + 0.004 * np.sin(2 * np.pi * (5.2 + k * 0.3) * t)
            s = saw(midi(m) * 2 ** (d / 1200) * vib, n)
            p = -0.6 + 0.4 * k
            out[:, 0] += s * np.cos((p + 1) * np.pi / 4); out[:, 1] += s * np.sin((p + 1) * np.pi / 4)
    out[:, 0] = F(out[:, 0], 'low', 2600, 3); out[:, 1] = F(out[:, 1], 'low', 2600, 3)
    a = int(SR * att); r = int(SR * 0.4)
    e = np.ones(n); e[:a] = np.linspace(0, 1, a) ** 1.5; e[-r:] *= np.linspace(1, 0, r)
    return out * e[:, None] / (len(ms) * 4)

def bass(m, dur):
    n = int(SR * dur); t = tt(n); f = midi(m)
    s = F(saw(f, n, 0), 'low', 900) * 0.6 + np.sin(2 * np.pi * f * t) * 0.7
    e = np.minimum(1, t / 0.003) * np.exp(-t * 2.5); r = int(SR * 0.02); e[-r:] *= np.linspace(1, 0, r)
    return s * e

def kick():
    n = int(SR * 0.5); t = tt(n); f = 45 + 110 * np.exp(-t * 30)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6.5)
    s += F(rng.standard_normal(n), 'band', [2500, 7000]) * np.exp(-t * 250) * 0.35
    return np.tanh(s * 1.8)
def snare():
    n = int(SR * 0.45); t = tt(n)
    body = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 22) * 0.7 + np.sin(2 * np.pi * 330 * t) * np.exp(-t * 30) * 0.3
    wires = F(rng.standard_normal(n), 'band', [1800, 9000]) * np.exp(-t * 13)
    clap_ = F(rng.standard_normal(n), 'band', [1000, 4000]) * np.exp(-t * 30) * 0.6
    return (body + wires + clap_) * 0.6
def tom(f0):
    n = int(SR * 0.6); t = tt(n); f = f0 * (1 + 0.4 * np.exp(-t * 20))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6) * 0.8
def crash():
    n = int(SR * 2.8); t = tt(n)
    s = F(rng.standard_normal(n), 'high', 4500) * np.exp(-t * 1.6)
    s += F(rng.standard_normal(n), 'band', [3000, 9000]) * np.exp(-t * 10) * 0.5
    return s * 0.3
def hat(o=False):
    n = int(SR * (0.25 if o else 0.05)); t = tt(n)
    return F(rng.standard_normal(n), 'high', 8500) * np.exp(-t * (12 if o else 80)) * 0.28

KICK, SNARE, CRASH = kick(), snare(), crash()

# ---------------- harmony: C G Am F  (I V vi IV)
PROG = [(48, [60, 64, 67, 72]), (43, [59, 62, 67, 71]), (45, [60, 64, 69, 72]), (41, [60, 65, 69, 72])]
# anthem melody (quarter/eighth based): (beat pos, midi, dur beats)
MEL = [
    [(0, 76, 1), (1, 76, 0.5), (1.5, 74, 0.5), (2, 72, 1), (3, 74, 1)],
    [(0, 74, 1), (1, 74, 0.5), (1.5, 72, 0.5), (2, 71, 1), (3, 67, 1)],
    [(0, 72, 1), (1, 72, 0.5), (1.5, 74, 0.5), (2, 76, 1.5), (3.5, 79, 0.5)],
    [(0, 77, 1), (1, 76, 0.5), (1.5, 74, 0.5), (2, 72, 2)],
]
CHANT = [(0, 76, 1.5), (1.5, 79, 1.0), (2.5, 76, 0.5), (3, 74, 1.0)]  # "whoa-oh-oh"

def section(t):
    if t < 3: return 'intro'
    if t < 9: return 'verse'
    if t < 13: return 'build'
    if t < 33: return 'chorus'
    if t < 37: return 'break'
    if t < 39: return 'build'
    if t < END_HIT: return 'chorus'
    return 'end'

DR = np.zeros((N, 2)); BS = np.zeros((N, 2)); PN = np.zeros((N, 2)); CH = np.zeros((N, 2)); LD = np.zeros((N, 2)); ST = np.zeros((N, 2))

# intro: piano + strings swell (bar grid starts at -1 so 3.0 is a downbeat)
for b, t in enumerate([-1.0, 1.0]):
    root, ch = PROG[(b + 3) % 4]
    for k in range(4):
        if t + k * BEAT >= 0:
            for m in ch: place(PN, piano(m, 1.4, 0.7), t + k * BEAT, 0.8, pan=(m - 66) / 20)
place(ST, strings([60, 64, 67, 72], 3.2, 2.4), 0.0, 0.8)
for k in range(8): place(DR, tom(110 - k * 6), 2.0 + k * S16 * 2 if k < 4 else 2.5 + (k - 4) * S16 * 2, 0.35 + 0.06 * k)

for b in range(int((END_HIT - 3) / BAR)):
    t = 3 + b * BAR; sec = section(t + 0.01); root, ch = PROG[b % 4]
    nxt = section(t + BAR + 0.01)
    # piano: driving 8ths in verse/chorus, whole notes in break
    if sec in ('verse', 'build', 'chorus'):
        for k in range(8):
            v = 1.0 if k % 2 == 0 else 0.7
            for m in ch: place(PN, piano(m, 0.6, v), t + k * E8, 0.55 if sec == 'chorus' else 0.75, pan=(m - 66) / 20)
        place(PN, piano(root, 2.0, 1.0), t, 0.6)
    else:
        for m in ch + [root]: place(PN, piano(m, 2.2, 0.9), t, 0.9, pan=(m - 66) / 20)
    # bass: driving 8ths (pop-rock)
    if sec in ('chorus', 'build'):
        for k in range(8): place(BS, bass(root - 12 if k % 2 == 0 else root - 12, 0.24), t + k * E8, 0.85 if k % 2 == 0 else 0.65)
    elif sec == 'verse':
        place(BS, bass(root - 12, 0.9), t, 0.7); place(BS, bass(root - 12, 0.9), t + 2 * BEAT, 0.6)
    # strings
    if sec in ('chorus', 'build', 'break'):
        place(ST, strings([n + 12 for n in ch[:3]] if sec == 'chorus' else ch, BAR + 0.3, 0.4 if sec == 'chorus' else 1.2), t, 0.9)
    # drums
    if sec == 'chorus':
        for k in range(4): place(DR, KICK, t + k * BEAT, 0.9)
        place(DR, KICK, t + 3.5 * BEAT, 0.5)
        for k in (1, 3): place(DR, SNARE, t + k * BEAT, 0.9)
        for k in range(8): place(DR, hat(k % 2 == 1), t + k * E8, 0.6, pan=0.25)
        if section(t - BAR + 0.01) != 'chorus': place(DR, CRASH, t, 1.0, pan=-0.2)
        if b % 4 == 0: place(DR, CRASH, t, 0.6, pan=0.3)
    elif sec == 'verse':
        place(DR, KICK, t, 0.8); place(DR, KICK, t + 2.5 * BEAT, 0.6)
        for k in (1, 3): place(DR, SNARE, t + k * BEAT, 0.45)
        for k in range(8): place(DR, hat(), t + k * E8, 0.45, pan=0.25)
    elif sec == 'build':
        for k in range(4): place(DR, KICK, t + k * BEAT, 0.8)
        if nxt == 'chorus':   # snare/tom fill into chorus
            for k in range(8): place(DR, SNARE, t + k * E8, 0.25 + 0.07 * k)
            for k, f0 in enumerate([180, 150, 120, 95]): place(DR, tom(f0), t + 3 * BEAT + k * S16, 0.8)
        else:
            for k in (1, 3): place(DR, SNARE, t + k * BEAT, 0.6)
    # melody & chant
    if sec == 'chorus':
        for p, m, d in MEL[b % 4]:
            place(LD, lead(m, d * BEAT * 0.95), t + p * BEAT, 0.9, pan=-0.05)
        if b % 2 == 1:
            for p, m, d in CHANT:
                for mm, pp in [(m, -0.3), (m - 12, 0.3), (m - 5, 0)]:
                    place(CH, choir(mm, d * BEAT * 0.95, 'o'), t + p * BEAT, 0.55, pan=pp)
    if sec == 'break':
        for p, m, d in CHANT:
            place(CH, choir(m - 12, d * BEAT * 0.95, 'a'), t + p * BEAT, 0.5)
    if sec == 'build' and nxt == 'chorus':
        place(ST, strings([72, 76, 79], BAR, 1.8), t, 0.8)

# final hit
place(DR, KICK, END_HIT, 1.0); place(DR, SNARE, END_HIT, 0.8); place(DR, CRASH, END_HIT, 1.2)
for m in [48, 60, 64, 67, 72, 76]: place(PN, piano(m, 3.0, 1.0), END_HIT, 0.9, pan=(m - 66) / 20)
place(ST, strings([60, 64, 67, 72, 76], 3.0, 0.05), END_HIT, 1.0)
place(CH, choir(72, 2.6, 'a'), END_HIT, 0.5); place(CH, choir(67, 2.6, 'a'), END_HIT, 0.4)
place(BS, bass(36, 2.5), END_HIT, 0.9)

mix = (verb(DR, 0.18, ROOM) * 0.9 + BS * 0.75 + verb(PN, 0.3) * 0.6 + verb(CH, 0.6) * 0.6 +
       verb(pingpong(LD), 0.35) * 0.7 + verb(ST, 0.45) * 0.55)
mix = np.stack([F(mix[:, c], 'high', 30) for c in range(2)], 1)
env = np.sqrt(np.convolve((mix ** 2).mean(1), np.ones(1200) / 1200, 'same')) + 1e-6
thr = np.percentile(env, 60); g = np.where(env > thr, (thr / env) ** 0.3, 1.0)
mix *= g[:, None]; mix /= np.abs(mix).max()
mix = np.tanh(mix * 1.4) / np.tanh(1.4)
fo = int(SR * 0.7); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
sf.write('music4.wav', (mix * 0.95).astype(np.float32), SR, subtype='FLOAT')
print('ok')
