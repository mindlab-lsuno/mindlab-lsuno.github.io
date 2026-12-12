"""Looping vorticity animation for the research page.

Same solver as tools/ns_vorticity.py, with the site's violet-white-cyan map (decaying two-dimensional turbulence on a periodic
2*pi box, pseudo-spectral with 2/3 dealiasing, RK4 with an integrating factor for hyperviscosity), run
with real FFTs. After the spin-up to t = 16 the field keeps evolving and each video frame is rendered
from the spectral state. The clip loops without a jump: its last second and a half cross-fades into
the opening frames.

Writes vorticity-loop.mp4 (1152x864) and the matching still (vorticity.jpg, vorticity.webp, vorticity-md.webp,
vorticity-sm.webp),
which is the first frame of the loop and serves as the poster and the reduced-motion image.

    pip install numpy scipy pillow     # and ffmpeg with libx264 on the PATH
    python3 tools/ns_vorticity_loop.py assets/img      # a few minutes on two CPU cores
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy import fft

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
N, T0, DT, NU4, SEED = 384, 16.0, 4e-3, 3e-8, 7
FPS, SECONDS, FADE = 24, 12, 36          # loop length and cross-fade length in frames
STEPS_PER_FRAME = 2
M, H = 1152, 864                         # rendered frame: one period wide, three quarters tall
X0, Y0 = 420, 260                        # same window as the original still image
W = 2                                    # FFT worker threads

ky = np.fft.fftfreq(N, 1.0 / N)[:, None]
kx = np.fft.rfftfreq(N, 1.0 / N)[None, :]
k2 = kx**2 + ky**2
k2inv = np.where(k2 == 0, 0, 1.0 / np.where(k2 == 0, 1, k2))
dealias = (np.abs(kx) < N / 3) & (np.abs(ky) < N / 3)

# identical random initial condition to tools/ns_vorticity.py
kfx, kfy = np.meshgrid(np.fft.fftfreq(N, 1.0 / N), np.fft.fftfreq(N, 1.0 / N), indexing="xy")
kf = np.sqrt(kfx**2 + kfy**2)
rng = np.random.default_rng(SEED)
amp = np.where(kf > 0, kf**3 * np.exp(-2 * (kf / 12) ** 2), 0) ** 0.5
w0 = np.real(np.fft.ifft2(amp * np.exp(2j * np.pi * rng.random((N, N)))))
wh = fft.rfft2(w0 - w0.mean(), workers=W)
energy = (np.sum(k2inv * np.abs(wh) ** 2) * 2 - np.sum(k2inv[:, :1] * np.abs(wh[:, :1]) ** 2)) / N**4 * 0.5
wh *= np.sqrt(0.5 / energy)


def rhs(wh):
    ph = wh * k2inv
    u = fft.irfft2(1j * ky * ph, s=(N, N), workers=W)
    v = fft.irfft2(-1j * kx * ph, s=(N, N), workers=W)
    wx = fft.irfft2(1j * kx * wh, s=(N, N), workers=W)
    wy = fft.irfft2(1j * ky * wh, s=(N, N), workers=W)
    return -fft.rfft2(u * wx + v * wy, workers=W) * dealias


E = np.exp(-NU4 * k2**2 * DT / 2)


def step(wh):
    a = rhs(wh)
    b = rhs(E * (wh + 0.5 * DT * a))
    c = rhs(E * wh + 0.5 * DT * b)
    d = rhs(E * E * wh + DT * E * c)
    return E * E * wh + DT / 6 * (E * E * a + 2 * E * (b + c) + d)


# spectral upsampling to M x M with the same gentle low-pass as the still
h = N // 2
qy = np.fft.fftfreq(M, 1.0 / M)[:, None]
qx = np.fft.rfftfreq(M, 1.0 / M)[None, :]
lowpass = np.exp(-(np.sqrt(qx**2 + qy**2) / 70.0) ** 2)
neg, mid, pos = np.array([0x6D, 0x28, 0xD9]) / 255, np.ones(3), np.array([0x08, 0x91, 0xB2]) / 255  # violet / cyan
scale = None


def render(wh):
    global scale
    pad = np.zeros((M, M // 2 + 1), complex)
    pad[:h, :h], pad[-h:, :h] = wh[:h, :h], wh[-h:, :h]
    w = fft.irfft2(pad * lowpass, s=(M, M), workers=W)
    w = np.roll(w, (-Y0, -X0), axis=(0, 1))[:H, :M]
    if scale is None:
        scale = np.percentile(np.abs(w), 99.0)
    x = np.clip(w / scale, -1, 1)
    a = np.abs(x)[..., None] ** 0.72
    rgb = np.where(x[..., None] < 0, mid + (neg - mid) * a, mid + (pos - mid) * a)
    return np.clip(rgb * 255 + 0.5, 0, 255).astype(np.uint8)


for n in range(int(round(T0 / DT))):
    wh = step(wh)
    if n % 1000 == 0:
        print(f"spin-up step {n}", flush=True)

D = FPS * SECONDS
os.makedirs(OUT, exist_ok=True)
mp4 = os.path.join(OUT, "vorticity-loop.mp4")
enc = subprocess.Popen(
    ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{M}x{H}",
     "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "27", "-pix_fmt",
     "yuv420p", "-movflags", "+faststart", "-an", mp4], stdin=subprocess.PIPE)

head = []                                # frames 0..FADE-1, blended into the end of the clip
for f in range(D + FADE):
    frame = render(wh)
    if f < FADE:
        head.append(frame)
    else:
        if f == FADE:
            still = Image.fromarray(frame)
        if f >= D:                       # cross-fade back towards the opening
            i = f - D
            alpha = (i + 1) / FADE
            frame = ((1 - alpha) * frame + alpha * head[i] + 0.5).astype(np.uint8)
        enc.stdin.write(frame.tobytes())
    for _ in range(STEPS_PER_FRAME):
        wh = step(wh)
    if f % 48 == 0:
        print(f"frame {f}/{D + FADE}", flush=True)
enc.stdin.close()
enc.wait()

still.save(os.path.join(OUT, "vorticity.jpg"), quality=88, optimize=True, progressive=True)
still.save(os.path.join(OUT, "vorticity.webp"), quality=84, method=6)
still.resize((600, 450), Image.LANCZOS).save(os.path.join(OUT, "vorticity-sm.webp"), quality=84, method=6)
still.resize((768, 576), Image.LANCZOS).save(os.path.join(OUT, "vorticity-md.webp"), quality=84, method=6)
print("wrote", mp4, f"({os.path.getsize(mp4) // 1024} KB) and the poster images")
