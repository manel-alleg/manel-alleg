import numpy as np, soundfile as sf
from scipy.signal import fftconvolve, butter, sosfilt
SR = 48000
DUR = 50.0
N = int(SR * DUR)
rng = np.random.default_rng(21)
BEAT = 0.5; BAR = 2.0; S16 = BEAT / 4
T0 = 3.0          # downbeat when the video starts
END_HIT = 47.0    # final chord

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
    else:
        buf[i:i + len(s)] += s * g

def saw(f, n, ph=None):
    ph = rng.random() if ph is None else ph
    return 2 * ((f * tt(n) + ph) % 1) - 1

def ir(sec, decay, seed):
    r = np.random.default_rng(seed); n = int(SR * sec)
    h = r.standard_normal((n, 2)) * np.exp(-tt(n) * decay)[:, None]
    h[:, 0] = F(h[:, 0], 'low', 8000); h[:, 1] = F(h[:, 1], 'low', 8000); h[:int(SR * 0.012)] = 0
    return h / np.sqrt((h ** 2).sum(0))
IR = ir(2.0, 3.0, 2)
def verb(x, wet):
    return x + np.stack([fftconvolve(x[:, c], IR[:, c])[:len(x)] for c in range(2)], 1) * wet
def delay(x, t=0.375, fb=0.35, wet=0.3):
    d = int(t * SR); y = x.copy(); out = np.zeros_like(x)
    tap = x.copy()
    for k in range(4):
        tap = np.roll(tap, d, 0); tap[:d] = 0; tap *= fb
        tap[:, 0], tap[:, 1] = tap[:, 1].copy(), tap[:, 0].copy()   # ping-pong
        out += tap
    return x + out * wet / fb

# ---------------- sounds
def kick():
    n = int(SR * 0.45); t = tt(n)
    f = 46 + 120 * np.exp(-t * 32)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7.5)
    s += F(rng.standard_normal(n), 'band', [2000, 6000]) * np.exp(-t * 300) * 0.4  # click
    return np.tanh(s * 1.6) * 0.95
def clap():
    n = int(SR * 0.3); t = tt(n); s = np.zeros(n)
    for o in (0, 0.008, 0.017, 0.024):
        i = int(o * SR); m = n - i
        s[i:] += F(rng.standard_normal(m), 'band', [1000, 5000]) * np.exp(-tt(m) * (40 if o < 0.024 else 14))
    return s * 0.5
def hat(open_=False):
    n = int(SR * (0.22 if open_ else 0.05)); t = tt(n)
    s = F(rng.standard_normal(n), 'high', 8000) * np.exp(-t * (14 if open_ else 90))
    return s * (0.35 if open_ else 0.3)
def snare():
    n = int(SR * 0.2); t = tt(n)
    return (F(rng.standard_normal(n), 'band', [1500, 7000]) * np.exp(-t * 25) + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * 0.5) * 0.5
def tek():
    n = int(SR * 0.1); t = tt(n)
    return (F(rng.standard_normal(n), 'band', [2500, 8000]) * np.exp(-t * 60) + np.sin(2 * np.pi * 700 * t) * np.exp(-t * 70) * 0.4) * 0.45
def dum():
    n = int(SR * 0.35); t = tt(n); f = 80 + 60 * np.exp(-t * 40)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 10) * 0.5

def pluck(m, dur=0.42):
    n = int(SR * dur); t = tt(n); f = midi(m)
    s = 0.6 * saw(f, n, 0) + 0.4 * saw(f * 1.006, n, 0.3) + 0.25 * np.sign(np.sin(2 * np.pi * f * 2 * t))
    lo = F(s, 'low', 600); hi = F(s, 'low', 6500)
    e = np.exp(-t * 16)
    y = lo + (hi - lo) * e
    return y * np.minimum(1, t / 0.002) * np.exp(-t * 6)

def supersaw(ms, dur, fc=3500):
    n = int(SR * dur); out = np.zeros((n, 2))
    for m in ms:
        for k, d in enumerate([-18, -11, -5, 0, 5, 11, 18]):
            s = saw(midi(m) * 2 ** (d / 1200), n)
            p = (k - 3) / 3 * 0.8
            out[:, 0] += s * np.cos((p + 1) * np.pi / 4); out[:, 1] += s * np.sin((p + 1) * np.pi / 4)
    out[:, 0] = F(out[:, 0], 'low', fc, 3); out[:, 1] = F(out[:, 1], 'low', fc, 3)
    t = tt(n); e = np.minimum(1, t / 0.01); r = int(SR * 0.15); e[-r:] *= np.linspace(1, 0, r)
    return out * e[:, None] / (len(ms) * 5)

def bass(m, dur):
    n = int(SR * dur); t = tt(n); f = midi(m)
    s = np.sin(2 * np.pi * f * t) * 0.9 + F(saw(f, n, 0), 'low', 700) * 0.45
    e = np.minimum(1, t / 0.004); r = int(SR * 0.03); e[-r:] *= np.linspace(1, 0, r)
    return s * e

KICK, CLAP, SN = kick(), clap(), snare()

# ---------------- harmony (A minor, uplifting): Am F C G
PROG = [(45, [57, 60, 64, 69]), (41, [57, 60, 65, 69]), (48, [55, 60, 64, 67]), (43, [55, 59, 62, 67])]
HOOK = [  # (16th position, midi)
    [(0, 76), (3, 76), (6, 74), (8, 72), (10, 74), (12, 76), (14, 72)],
    [(0, 72), (3, 72), (6, 74), (8, 76), (10, 77), (12, 76), (14, 74)],
    [(0, 79), (3, 79), (6, 76), (8, 74), (10, 72), (12, 74), (14, 76)],
    [(0, 74), (3, 74), (6, 71), (8, 74), (10, 79), (12, 77), (14, 76)],
]

def section(t):
    if t < T0: return 'intro'
    if t < 11: return 'verse'
    if t < 15: return 'build'
    if t < 31: return 'drop'
    if t < 35: return 'break'
    if t < 39: return 'build'
    if t < END_HIT: return 'drop'
    return 'end'

drums = np.zeros((N, 2)); bassb = np.zeros((N, 2)); chords = np.zeros((N, 2)); lead = np.zeros((N, 2)); perc = np.zeros((N, 2))
kick_times = []

# intro: filtered chord swell + pluck arpeggio (logo)
place(chords, supersaw([57, 60, 64, 69, 72], 3.1, fc=1200), 0.0, 0.7)
for k, m in enumerate([69, 72, 76, 81, 76, 72, 76, 81, 84, 81, 76, 81]):
    place(lead, pluck(m, 0.3), 0.0 + k * 0.25, 0.25 + 0.03 * k, pan=0.3 * (-1) ** k)
for k in range(8):
    place(drums, SN, 2.0 + k * 0.125, 0.15 + 0.08 * k)

nb = int((END_HIT - T0) / BAR)
for b in range(nb):
    t = T0 + b * BAR; sec = section(t + 0.01); root, ch = PROG[b % 4]
    # kick
    if sec in ('verse', 'drop', 'build'):
        for k in range(4):
            place(drums, KICK, t + k * BEAT, 0.95); kick_times.append(t + k * BEAT)
    elif sec == 'break':
        place(drums, KICK, t, 0.6); kick_times.append(t)
    # build: snare roll in last bar of the build
    if sec == 'build' and (section(t + BAR + 0.01) == 'drop'):
        for k in range(16):
            place(drums, SN, t + k * S16, 0.2 + 0.5 * k / 16)
    # claps
    if sec in ('drop', 'build'):
        for k in (1, 3): place(drums, CLAP, t + k * BEAT, 0.7)
    # hats
    for s16 in range(16):
        tb = t + s16 * S16
        if sec == 'drop':
            if s16 % 4 == 2: place(drums, hat(True), tb, 0.8, pan=0.2)
            else: place(drums, hat(), tb, 0.5 + 0.3 * (s16 % 2), pan=-0.2)
        elif sec in ('verse', 'build'):
            if s16 % 4 == 2: place(drums, hat(True), tb, 0.6, pan=0.2)
            elif s16 % 2 == 0: place(drums, hat(), tb, 0.45, pan=-0.2)
    # darbuka flavour
    if sec in ('drop', 'verse'):
        for p, h in [(0, 'D'), (3, 'T'), (6, 'T'), (8, 'D'), (10, 'T'), (13, 'T'), (14, 'T')]:
            place(perc, dum() if h == 'D' else tek(), t + p * S16, 0.5 if sec == 'drop' else 0.35, pan=0.35)
    # bass: offbeat house bass + root on 1
    if sec != 'break':
        for k in range(4):
            place(bassb, bass(root, 0.22), t + k * BEAT + BEAT / 2, 0.9)
        if sec == 'drop':
            place(bassb, bass(root + 12, 0.12), t + 3 * BEAT + 3 * S16, 0.5)
    else:
        place(bassb, bass(root, 1.9), t, 0.55)
    # chords
    fc = {'verse': 1800, 'build': 2600, 'drop': 4200, 'break': 1500}[sec]
    if sec == 'drop':
        for k in range(8):  # rhythmic stabs (8ths) — modern pumping feel
            place(chords, supersaw(ch, 0.24, fc), t + k * BEAT / 2, 0.8)
    else:
        place(chords, supersaw(ch, BAR + 0.1, fc), t, 0.75)
    # lead hook
    if sec in ('drop', 'build') or (sec == 'break'):
        g = 0.75 if sec == 'drop' else 0.45
        for p, m in HOOK[b % 4]:
            place(lead, pluck(m), t + p * S16, g, pan=-0.1)
            if sec == 'drop': place(lead, pluck(m + 12, 0.25), t + p * S16, 0.22, pan=0.3)
    elif sec == 'verse' and b % 2 == 1:
        for k, m in enumerate([ch[0] + 12, ch[2] + 12, ch[3] + 12, ch[2] + 12]):
            place(lead, pluck(m, 0.3), t + 2 * BEAT + k * BEAT / 2, 0.35, pan=0.3)

# final hit
place(drums, KICK, END_HIT, 1.0); place(drums, CLAP, END_HIT, 0.5); kick_times.append(END_HIT)
place(chords, supersaw([57, 60, 64, 69, 72, 76], 2.6, 3000) * np.linspace(1, 0, int(SR * 2.6))[:, None] ** 1.5, END_HIT, 1.0)
place(bassb, bass(33, 1.8) * np.linspace(1, 0, int(SR * 1.8)), END_HIT, 1.0)
for k, m in enumerate([81, 76, 72, 69]): place(lead, pluck(m, 0.6), END_HIT + k * 0.125, 0.45)

# sidechain pump on chords & bass
sc = np.ones(N)
for kt in kick_times:
    i = int(kt * SR); n = min(int(SR * 0.45), N - i)
    if n > 0: sc[i:i + n] = np.minimum(sc[i:i + n], 1 - 0.75 * np.exp(-tt(n) / 0.09))
sc = sc[:, None]

lead = delay(lead, 0.375, 0.35, 0.28)
mix = drums * 0.9 + perc * 0.5 + bassb * sc * 0.85 + verb(chords, 0.35) * sc * 0.55 + verb(lead, 0.25) * 0.7
mix = np.stack([F(mix[:, c], 'high', 30) for c in range(2)], 1)
env = np.sqrt(np.convolve((mix ** 2).mean(1), np.ones(1200) / 1200, 'same')) + 1e-6
thr = np.percentile(env, 65); g = np.where(env > thr, (thr / env) ** 0.3, 1.0)
mix *= g[:, None]; mix /= np.abs(mix).max()
mix = np.tanh(mix * 1.5) / np.tanh(1.5)
fo = int(SR * 0.6); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
sf.write('music3.wav', (mix * 0.95).astype(np.float32), SR, subtype='FLOAT')
print('ok')
