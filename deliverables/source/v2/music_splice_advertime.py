import librosa, numpy as np, soundfile as sf, sys, warnings; warnings.filterwarnings('ignore')
sr = 48000
y, _ = librosa.load('Upbeat/Advertime.mp3', sr=sr, mono=False); y = y.T
b1 = 60.232562358276645; b2 = 124.24997732426304 + float(sys.argv[1])
s0 = b1 - 41.0
body = y[int(s0 * sr): int(b1 * sr)]; tail = y[int(b2 * sr):]
xf = int(0.02 * sr); ramp = np.linspace(0, 1, xf)[:, None]
out = np.concatenate([body[:-xf], body[-xf:] * (1 - ramp) + tail[:xf] * ramp, tail[xf:]])
L = int(49.5 * sr); out = out[:L] if len(out) >= L else np.concatenate([out, np.zeros((L - len(out), 2))])
fi = int(0.4 * sr); out[:fi] *= np.linspace(0, 1, fi)[:, None]
fo = int(0.5 * sr); out[-fo:] *= np.linspace(1, 0, fo)[:, None]
o = '/tmp/claude-0/s/245712416266/scratchpad/build2/advertime_edit.wav'
sf.write(o, out.astype(np.float32), sr, subtype='FLOAT')
y2, s2 = librosa.load(o, sr=44100)
oe = librosa.onset.onset_strength(y=y2[int(38*s2):int(44*s2)], sr=s2, hop_length=128)
_, b = librosa.beat.beat_track(onset_envelope=oe, sr=s2, hop_length=128, units='time')
print(sys.argv[1], np.round(np.diff(b), 3))
