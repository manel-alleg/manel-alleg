import torch, torch.nn as nn, torch.nn.functional as Fn, numpy as np
class SRVGG(nn.Module):
    def __init__(s, nf=64, nc=32, up=4):
        super().__init__(); s.up = up
        L = [nn.Conv2d(3, nf, 3, 1, 1), nn.PReLU(nf)]
        for _ in range(nc): L += [nn.Conv2d(nf, nf, 3, 1, 1), nn.PReLU(nf)]
        L += [nn.Conv2d(nf, 3 * up * up, 3, 1, 1)]
        s.body = nn.ModuleList(L); s.ps = nn.PixelShuffle(up)
    def forward(s, x):
        o = x
        for m in s.body: o = m(o)
        return s.ps(o) + Fn.interpolate(x, scale_factor=s.up, mode='nearest')
def load(path='/tmp/claude-0/s/245712416266/scratchpad/esr/general_x4v3.pth'):
    m = SRVGG(); sd = torch.load(path, map_location='cpu')
    sd = sd.get('params', sd.get('params_ema', sd)); m.load_state_dict(sd, strict=True); m.eval()
    torch.set_num_threads(4); return m
@torch.no_grad()
def upscale(m, rgb):  # uint8 HxWx3 -> float x4
    x = torch.from_numpy(rgb).permute(2, 0, 1)[None].float() / 255
    y = m(x).clamp(0, 1)[0].permute(1, 2, 0).numpy()
    return (y * 255 + 0.5).astype(np.uint8)
