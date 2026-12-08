import numpy as np, soundfile as sf
from scipy.signal import fftconvolve, butter, sosfilt
SR = 48000
DUR = 53.5
N = int(SR * DUR)
rng = np.random.default_rng(11)
BEAT = 0.5           # 120 BPM
BAR = 2.0
T0 = 3.0             # groove downbeat = video start

def midi(m): return 440.0 * 2 ** ((m - 69) / 12)
def tt(n): return np.arange(n) / SR
def filt(x, kind, f, order=2):
    return sosfilt(butter(order, np.array(f) / (SR / 2), kind, output='sos'), x)

def ir(sec=2.2, decay=3.2, seed=1):
    r = np.random.default_rng(seed); n = int(SR * sec)
    h = r.standard_normal((n, 2)) * np.exp(-tt(n) * decay)[:, None]
    h[:, 0] = filt(h[:, 0], 'low', 7000); h[:, 1] = filt(h[:, 1], 'low', 7000)
    h[:int(SR * 0.02)] = 0
    return h / np.sqrt((h ** 2).sum(0))
IR = ir()
def verb(x, wet):
    y = np.stack([fftconvolve(x[:, c], IR[:, c])[:len(x)] for c in range(2)], 1)
    return x + y * wet

def place(buf, s, t, g=1.0, pan=0.0):
    i = int(round(t * SR))
    if i < 0 or i >= len(buf): return
    s = s[:len(buf) - i]
    l = np.cos((pan + 1) * np.pi / 4) * 1.414; r = np.sin((pan + 1) * np.pi / 4) * 1.414
    buf[i:i + len(s), 0] += s * g * l; buf[i:i + len(s), 1] += s * g * r

# ---------------- instruments
def ks(f, dur, bright=0.6, decay=0.996, seed=0):
    r = np.random.default_rng(seed); n = int(SR * dur); L = max(2, int(SR / f))
    b = filt(r.uniform(-1, 1, L * 3), 'low', 1500 + 7000 * bright)[-L:]
    out = np.empty(n)
    for k in range(n):
        j = k % L; out[k] = b[j]; b[j] = decay * 0.5 * (b[j] + b[(j + 1) % L])
    out = filt(out, 'high', 80)
    return out * np.exp(-tt(n) * 1.5)

PL = {}
def pluck(m, seed=0):
    k = (m, seed % 2)
    if k not in PL:
        a = ks(midi(m), 1.3, 0.65, 0.995, seed)
        a += 0.35 * ks(midi(m) * 1.003, 1.3, 0.8, 0.994, seed + 7)  # double course (oud)
        PL[k] = a / np.abs(a).max()
    return PL[k]

def bass(m, dur=0.45):
    n = int(SR * dur); t = tt(n); f = midi(m)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.25 * (2 * ((f * t) % 1) - 1)
    s = filt(s, 'low', 900)
    e = np.minimum(1, t / 0.005) * np.exp(-t * 5)
    return s * e

def saw_chord(ms, dur, fc=2400, att=0.01, rel=0.25):
    n = int(SR * dur); t = tt(n); s = np.zeros(n)
    for m in ms:
        for d in (-8, 0, 8):
            f = midi(m) * 2 ** (d / 1200); s += 2 * ((f * t + rng.random()) % 1) - 1
    s = filt(s, 'low', fc, 3) / (len(ms) * 3)
    e = np.minimum(1, t / att); r = int(SR * rel)
    if r < n: e[-r:] *= np.linspace(1, 0, r)
    return s * e

def dum():
    n = int(SR * 0.5); t = tt(n); f = 70 + 70 * np.exp(-t * 35)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
    return s + filt(rng.standard_normal(n), 'low', 600) * np.exp(-t * 60) * 0.25
def tek():
    n = int(SR * 0.12); t = tt(n)
    s = filt(rng.standard_normal(n), 'band', [2500, 8000]) * np.exp(-t * 55)
    return s + np.sin(2 * np.pi * 680 * t) * np.exp(-t * 70) * 0.5
def ka():
    n = int(SR * 0.08); t = tt(n)
    return filt(rng.standard_normal(n), 'band', [3500, 10000]) * np.exp(-t * 80) * 0.45
def kick():
    n = int(SR * 0.35); t = tt(n); f = 48 + 110 * np.exp(-t * 40)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 10) * 1.2
def clap():
    n = int(SR * 0.25); t = tt(n); s = np.zeros(n)
    for o in (0, 0.009, 0.019):
        i = int(o * SR); m = n - i
        s[i:] += filt(rng.standard_normal(m), 'band', [900, 4000]) * np.exp(-tt(m) * 35)
    return s * 0.6
def shaker():
    n = int(SR * 0.07); t = tt(n)
    return filt(rng.standard_normal(n), 'high', 6000) * np.sin(np.pi * t / t[-1]) * 0.25

DUM, TEK, KICK, CLAP = dum(), tek(), kick(), clap()

# ---------------- harmony: Andalusian cadence Dm C Bb A
CH = [('Dm', 50, [62, 65, 69]), ('C', 48, [60, 64, 67]), ('Bb', 46, [58, 62, 65]), ('A', 45, [61, 64, 69])]
HOOK = [  # 8ths per chord, midi (0 = rest)
    [74, 76, 77, 76, 74, 72, 74, 69],
    [76, 77, 79, 77, 76, 74, 72, 67],
    [74, 76, 77, 76, 74, 72, 70, 65],
    [73, 74, 76, 77, 76, 74, 73, 0],
]
HOOK_B = [
    [81, 0, 81, 79, 77, 79, 81, 77],
    [79, 0, 79, 77, 76, 77, 79, 76],
    [77, 0, 77, 76, 74, 76, 77, 74],
    [76, 77, 76, 74, 73, 74, 76, 0],
]

drums = np.zeros((N, 2)); bassb = np.zeros((N, 2)); lead = np.zeros((N, 2)); pads = np.zeros((N, 2)); stabs = np.zeros((N, 2))

# ---- intro 0..3: pad swell + rising arpeggio + darbuka roll
pads_i = saw_chord([50, 57, 62, 65, 69], 3.2, fc=1600, att=1.8, rel=0.3)
place(pads, pads_i, 0.0, 0.5)
arp = [62, 65, 69, 74, 77, 81, 86, 81, 77, 74, 77, 81]
for k, m in enumerate(arp):
    place(lead, pluck(m, k), 0.15 + k * 0.25, 0.35 + 0.03 * k, pan=0.3 * ((-1) ** k))
for k in range(16):  # roll crescendo in last beat... last 1s
    t = 2.0 + k / 16
    place(drums, TEK if k % 2 == 0 else ka(), t, 0.15 + 0.6 * k / 16, pan=0.1)

# ---- groove sections
nbars = int((51.0 - T0) / BAR)  # bars from 3.0 to 51.0 -> 24
def section(b):
    t = T0 + b * BAR
    if t < 11: return 'A'        # façade + welcome, no lead yet (light)
    if t < 27: return 'H'        # hook
    if t < 35: return 'B'        # peak
    if t < 43: return 'H'
    if t < 47: return 'D'        # terrace: lighter
    return 'F'                   # final hook on end card
for b in range(nbars):
    t = T0 + b * BAR; sec = section(b); ci = b % 4; name, root, tri = CH[ci]
    # pads (sustained, open)
    place(pads, saw_chord(tri, BAR + 0.3, fc=2000 if sec != 'D' else 1300, att=0.05, rel=0.4), t, 0.28 if sec != 'B' else 0.22)
    # bass
    if sec != 'D' or True:
        for (bt, mm, g) in [(0, root - 12, 1), (1.5, root, 0.7), (2, root - 12, 0.9), (3, root - 5, 0.8), (3.5, root - 12, 0.7)]:
            place(bassb, bass(mm), t + bt * BEAT, g * (0.6 if sec == 'D' else 1))
    # drums
    for s16 in range(16):
        tb = t + s16 * BEAT / 4; beat = s16 // 4; sub = s16 % 4
        place(drums, shaker(), tb, (0.55 if sub == 2 else 0.3) * (0.6 if sec == 'D' else 1), pan=0.4)
    # maqsum on darbuka (8ths): D T . T D . T .
    mq = ['D', 'T', '.', 'T', 'D', '.', 'T', '.']
    for e8, h in enumerate(mq):
        tb = t + e8 * BEAT / 2
        if h == 'D': place(drums, DUM, tb, 0.9)
        elif h == 'T': place(drums, TEK, tb, 0.55, pan=-0.15)
        else: place(drums, ka(), tb, 0.45, pan=0.2)
    if b % 2 == 1:  # 16th fill on last beat
        for k in range(4): place(drums, TEK if k % 2 == 0 else ka(), t + 3 * BEAT + k * BEAT / 4, 0.35 + 0.1 * k, pan=-0.1)
    if sec in ('H', 'B', 'F', 'A'):
        kb = [0, 1, 2, 3] if sec == 'B' else [0, 2]
        for k in kb: place(drums, KICK, t + k * BEAT, 0.8)
    if sec in ('H', 'B', 'F'):
        for k in (1, 3): place(drums, CLAP, t + k * BEAT, 0.55, pan=0.05)
    # stabs on offbeats in B
    if sec == 'B':
        for k in range(4):
            place(stabs, saw_chord([n + 12 for n in tri], 0.18, fc=3500, rel=0.12), t + (k + 0.5) * BEAT, 0.35, pan=0.2 if k % 2 else -0.2)
    # lead
    if sec in ('H', 'B', 'F'):
        line = (HOOK_B if sec == 'B' else HOOK)[ci]
        for e8, m in enumerate(line):
            if m == 0: continue
            acc = 1.0 if e8 % 2 == 0 else 0.8
            place(lead, pluck(m, e8 + b), t + e8 * BEAT / 2, 0.55 * acc, pan=-0.15)
            if sec == 'B': place(lead, pluck(m + 12, e8), t + e8 * BEAT / 2, 0.2, pan=0.35)
    if sec == 'D':  # sparse lead
        for e8 in (0, 3, 6):
            m = HOOK[ci][e8]
            if m: place(lead, pluck(m, e8), t + e8 * BEAT / 2, 0.4, pan=-0.2)
    if sec == 'A' and b % 2 == 1:  # teaser arpeggio
        for k, m in enumerate([tri[0] + 12, tri[1] + 12, tri[2] + 12, tri[1] + 12]):
            place(lead, pluck(m, k), t + 2 * BEAT + k * BEAT / 2, 0.35, pan=0.3)

# final hit at 51.0: Dm chord, sustained
tf = 51.0
place(pads, saw_chord([50, 57, 62, 65, 69, 74], 2.5, fc=2200, att=0.01, rel=1.8), tf, 0.5)
place(bassb, bass(38, 2.0), tf, 1.2)
place(drums, DUM, tf, 1.0); place(drums, KICK, tf, 0.9)
for k, m in enumerate([62, 69, 74]): place(lead, pluck(m, k), tf + k * 0.03, 0.5)

mix = (verb(lead, 0.35) * 0.95 + verb(pads, 0.4) * 0.6 + bassb * 0.9 + verb(drums, 0.12) * 0.9 + verb(stabs, 0.3) * 0.8)
mix = np.stack([filt(mix[:, c], 'high', 30) for c in range(2)], 1)
# glue compression (RMS)
env = np.sqrt(np.convolve((mix ** 2).mean(1), np.ones(2400) / 2400, 'same')) + 1e-6
thr = np.percentile(env, 70)
g = np.where(env > thr, (thr / env) ** 0.35, 1.0)
mix *= g[:, None]
mix /= np.abs(mix).max()
mix = np.tanh(mix * 1.4) / np.tanh(1.4)
fade = np.ones(N); fo = int(SR * 0.8); fade[-fo:] = np.linspace(1, 0, fo)
mix *= fade[:, None]
sf.write('music2.wav', (mix * 0.95).astype(np.float32), SR, subtype='FLOAT')
print('ok')
