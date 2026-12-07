import numpy as np, soundfile as sf
from scipy.signal import resample_poly, butter, sosfilt, fftconvolve
SR = 48000
music = np.load('music.npy')
N = len(music)
# VO placement (seconds) aligned to edit
VO_T = [0.45, 4.6, 12.15, 15.8, 21.1, 26.4, 40.5, 47.5, 55.2]
vo = np.zeros(N)
def hp(x, f): return sosfilt(butter(2, f / (SR / 2), 'high', output='sos'), x)
def shelf_presence(x):
    b = sosfilt(butter(2, [2500 / (SR / 2), 6000 / (SR / 2)], 'band', output='sos'), x)
    return x + 0.35 * b
for i, t in enumerate(VO_T):
    s, sr = sf.read(f'vo/{i}.wav')
    s = resample_poly(s, SR, sr)
    s = shelf_presence(hp(s, 90))
    # gentle compression
    env = np.sqrt(np.convolve(s ** 2, np.ones(480) / 480, 'same')) + 1e-6
    g = np.minimum(1, (0.12 / env) ** 0.35)
    s = s * g
    s /= np.abs(s).max()
    a = int(t * SR); vo[a:a + len(s)] += s[: N - a]
# small room on voice
rng = np.random.default_rng(5); n = int(SR * 0.9)
ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 7); ir[:600] = 0; ir /= np.sqrt((ir ** 2).sum())
vo_w = vo + 0.10 * fftconvolve(vo, ir)[:N]
# ducking envelope
act = np.convolve(np.abs(vo), np.ones(SR // 10) / (SR // 10), 'same') > 0.01
act = act.astype(float)
k = int(SR * 0.25); sm = np.convolve(act, np.ones(k) / k, 'same')
duck = 1 - 0.55 * np.clip(sm * 1.5, 0, 1)
mus = music / np.abs(music).max()
mix = mus * 0.62 * duck[:, None] + vo_w[:, None] * 0.80
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
sf.write('mix.wav', mix.astype(np.float32), SR, subtype='FLOAT')
print('peak', np.abs(mix).max())
