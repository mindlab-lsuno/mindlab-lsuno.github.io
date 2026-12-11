"""Vorticity image used on the home and research pages.

Decaying two-dimensional turbulence on a periodic 2*pi box, solved in vorticity form with a
pseudo-spectral method (2/3 dealiasing), classical RK4 time stepping and an integrating factor for
fourth-order hyperviscosity. The final field is upsampled spectrally, lightly low-pass filtered and
rendered with a purple-white-gold diverging map built from the LSU New Orleans brand colours.

    pip install numpy pillow
    python3 tools/ns_vorticity.py assets/img        # about 2 minutes on one CPU core
"""
import os
import sys

import numpy as np
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
N, T, DT, NU4, SEED = 384, 16.0, 4e-3, 3e-8, 7

k = np.fft.fftfreq(N, 1.0 / N)
kx, ky = np.meshgrid(k, k, indexing="xy")
k2 = kx**2 + ky**2
k2inv = np.where(k2 == 0, 0, 1.0 / np.where(k2 == 0, 1, k2))
dealias = (np.abs(kx) < N / 3) & (np.abs(ky) < N / 3)

# random initial vorticity, energy spectrum peaked near k = 12, normalised to unit kinetic energy
rng = np.random.default_rng(SEED)
kk = np.sqrt(k2)
amp = np.where(kk > 0, kk**3 * np.exp(-2 * (kk / 12) ** 2), 0) ** 0.5
w = np.real(np.fft.ifft2(amp * np.exp(2j * np.pi * rng.random((N, N)))))
wh = np.fft.fft2(w - w.mean())
wh *= np.sqrt(0.5 / (0.5 * np.sum(k2inv * np.abs(wh) ** 2) / N**4))


def rhs(wh):
    """-(u . grad) w, with u = (psi_y, -psi_x) and psi_hat = w_hat / k^2."""
    ph = wh * k2inv
    u = np.real(np.fft.ifft2(1j * ky * ph))
    v = np.real(np.fft.ifft2(-1j * kx * ph))
    wx = np.real(np.fft.ifft2(1j * kx * wh))
    wy = np.real(np.fft.ifft2(1j * ky * wh))
    return -np.fft.fft2(u * wx + v * wy) * dealias


E = np.exp(-NU4 * k2**2 * DT / 2)  # hyperviscous decay over half a step
for step in range(int(T / DT)):
    a = rhs(wh)
    b = rhs(E * (wh + 0.5 * DT * a))
    c = rhs(E * wh + 0.5 * DT * b)
    d = rhs(E * E * wh + DT * E * c)
    wh = E * E * wh + DT / 6 * (E * E * a + 2 * E * (b + c) + d)
    if step % 500 == 0:
        print(f"step {step}, max |w| = {np.abs(np.fft.ifft2(wh).real).max():.2f}", flush=True)

# spectral upsampling to 3N, then a gentle low-pass to remove ringing in thin filaments
M, h = 3 * N, N // 2
pad = np.zeros((M, M), complex)
pad[:h, :h], pad[:h, -h:], pad[-h:, :h], pad[-h:, -h:] = wh[:h, :h], wh[:h, -h:], wh[-h:, :h], wh[-h:, -h:]
q = np.fft.fftfreq(M, 1.0 / M)
QX, QY = np.meshgrid(q, q)
w = np.real(np.fft.ifft2(pad * np.exp(-(np.sqrt(QX**2 + QY**2) / 70.0) ** 2))) * (M / N) ** 2

x = np.clip(w / np.percentile(np.abs(w), 99.0), -1, 1)
neg, mid, pos = np.array([0x46, 0x1D, 0x7C]) / 255, np.ones(3), np.array([0xB8, 0x8A, 0x00]) / 255
a = np.abs(x)[..., None] ** 0.72
rgb = np.where(x[..., None] < 0, mid + (neg - mid) * a, mid + (pos - mid) * a)
img = Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8))

# the field is periodic, so tile it and cut windows that never exceed one period
big = Image.new("RGB", (2 * M, 2 * M))
for i in range(2):
    for j in range(2):
        big.paste(img, (i * M, j * M))
os.makedirs(OUT, exist_ok=True)
hero = big.crop((420, 260, 420 + 1152, 260 + 864)).resize((1200, 900), Image.LANCZOS)
hero.save(os.path.join(OUT, "vorticity.jpg"), quality=88, optimize=True, progressive=True)
hero.save(os.path.join(OUT, "vorticity.webp"), quality=84, method=6)
hero.resize((600, 450), Image.LANCZOS).save(os.path.join(OUT, "vorticity-sm.webp"), quality=84, method=6)
big.crop((420, 300, 420 + 1152, 300 + 605)).resize((1200, 630), Image.LANCZOS).save(
    os.path.join(OUT, "og-image.jpg"), quality=86, optimize=True)
print("wrote images to", OUT)
