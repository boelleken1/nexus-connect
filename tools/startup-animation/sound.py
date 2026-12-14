import subprocess
import sys

import numpy as np

SR = 48000
TOTAL = 11.8
N = int(SR * TOTAL)
RNG = np.random.default_rng(11)
T = np.arange(N) / SR
FLASH = 4.75
P2 = 5.9


def env(t0, a, d, length=None):
    t = T - t0
    out = np.zeros(N)
    m = t >= 0
    out[m] = np.where(t[m] < a, t[m] / a, np.exp(-(t[m] - a) / d))
    return out


def smooth(x, a, b):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def band_noise(freq_curve, q=2.5):
    noise = RNG.standard_normal(N)
    block = 2048
    hop = block // 2
    win = np.hanning(block)
    out = np.zeros(N + block)
    freqs = np.fft.rfftfreq(block, 1 / SR)
    for start in range(0, N - block, hop):
        c = freq_curve(start / SR)
        mask = np.exp(-((np.log2(freqs + 1) - np.log2(c)) * q) ** 2)
        spec = np.fft.rfft(noise[start:start + block] * win) * mask
        out[start:start + block] += np.fft.irfft(spec) * win
    return out[:N] / (np.std(out[:N]) + 1e-9)


def pan(mono, p):
    left = np.cos((p + 1) * np.pi / 4)
    right = np.sin((p + 1) * np.pi / 4)
    return np.stack([mono * left, mono * right], 1)


def bell(t0, f, amp, decay=1.6, p=0.0):
    t = np.clip(T - t0, 0, None)
    g = (T >= t0) * np.exp(-t / decay) * (1 - np.exp(-t / 0.004))
    s = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / (decay * 0.4)) + 0.25 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t / (decay * 0.2))
    return pan(s * g * amp, p)


def reverb(x, seconds=3.2, wet=0.35):
    n = int(SR * seconds)
    t = np.arange(n) / SR
    ir = RNG.standard_normal((n, 2)) * np.exp(-t / (seconds / 5.5))[:, None]
    ir[:, 0] = np.convolve(ir[:, 0], np.ones(3) / 3, "same")
    ir *= (1 - np.exp(-t / 0.03))[:, None]
    size = N + n
    fft_n = 1 << (size - 1).bit_length()
    out = np.zeros((N, 2))
    for ch in range(2):
        conv = np.fft.irfft(np.fft.rfft(x[:, ch], fft_n) * np.fft.rfft(ir[:, ch], fft_n), fft_n)[:N]
        out[:, ch] = conv
    out *= np.std(x) / (np.std(out) + 1e-9)
    return x * (1 - wet * 0.5) + out * wet


mix = np.zeros((N, 2))
dry = np.zeros((N, 2))

drone_f = 48 + 40 * smooth(T, 0, FLASH)
phase = np.cumsum(2 * np.pi * drone_f / SR)
drone = (np.sin(phase) + 0.4 * np.sin(2 * phase) + 0.15 * np.sin(3 * phase)) * smooth(T, 0, 3.5) * (1 - smooth(T, FLASH, FLASH + 1.2)) * 0.30
dry += pan(drone, 0)

pad_notes = [110.0, 164.8, 220.0, 277.2, 329.6]
for i, f in enumerate(pad_notes):
    sw = sum(np.sin(2 * np.pi * f * (1 + d) * T + RNG.random() * 6) for d in (-0.004, 0.0, 0.004))
    g = smooth(T, 0.4 + i * 0.35, FLASH - 0.15) * (1 - smooth(T, FLASH, FLASH + 0.9)) * 0.045
    dry += pan(sw * g, -0.7 + 0.35 * i)

riser = band_noise(lambda t: 250 * (2 ** (6 * smooth(t, 0.5, FLASH))) + 1, 1.6)
riser *= smooth(T, 0.6, FLASH - 0.05) ** 2.2 * (1 - smooth(T, FLASH - 0.05, FLASH + 0.02)) * 0.30
dry += pan(riser, 0)

shimmer = band_noise(lambda t: 3000 + 5000 * smooth(t, 0, FLASH), 3.0) * smooth(T, 1.0, FLASH) * (1 - smooth(T, FLASH - 0.05, FLASH + 0.1)) * 0.06
dry += pan(shimmer, 0.2)

scale = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.7, 1318.5]
ring_times = [0.5, 0.95, 1.4, 1.85, 2.3, 2.7, 3.1, 3.45, 3.8, 4.1, 4.35, 4.55]
for i, rt in enumerate(ring_times):
    dry += bell(rt, scale[i % len(scale)] * (0.5 if i % 4 == 0 else 1), 0.05 + 0.006 * i, 1.4, np.sin(i * 1.7) * 0.8)

rev_t = FLASH - 0.45
rev = band_noise(lambda t: 6000, 0.8) * (T > rev_t) * (T < FLASH) * ((T - rev_t) / 0.45) ** 3 * 0.22
dry += pan(rev, 0)

tb = np.clip(T - FLASH, 0, None)
boom_f = 38 + 110 * np.exp(-tb / 0.09)
boom = np.sin(np.cumsum(2 * np.pi * boom_f / SR)) * (T >= FLASH) * np.exp(-tb / 1.1) * (1 - np.exp(-tb / 0.003)) * 0.95
crack = band_noise(lambda t: 1800 if t < FLASH + 0.05 else 600, 0.7) * (T >= FLASH) * np.exp(-tb / 0.18) * 0.6
air = band_noise(lambda t: 7000, 0.6) * (T >= FLASH) * np.exp(-tb / 0.9) * 0.18
dry += pan(boom, 0) + pan(crack, 0) + pan(air, 0)
for k, f in enumerate([261.6, 392.0, 523.25, 784.0]):
    dry += bell(FLASH + 0.02, f, 0.10 - 0.012 * k, 2.8, -0.5 + k * 0.35)

beams = [(0.30, -38, 1.5), (0.55, -4, 1.1), (1.25, 90, 1.6), (1.70, -58, 1.5), (1.95, -20, 1.5), (2.45, 212, 1.2), (2.60, 148, 1.2), (2.75, -142, 1.2)]
for t0, deg, dur in beams:
    a0 = P2 + t0
    rising = 1 if np.sin(np.radians(deg)) < 0.3 else -1
    f0, f1 = (400, 6500) if rising > 0 else (5000, 350)

    def curve(t, a0=a0, dur=dur, f0=f0, f1=f1):
        u = np.clip((t - a0) / dur, 0, 1)
        return f0 * (f1 / f0) ** u

    w = band_noise(curve, 2.0)
    g = np.sin(np.clip((T - a0) / dur, 0, 1) * np.pi) ** 1.6 * ((T >= a0) & (T <= a0 + dur)) * 0.17
    dry += pan(w * g, np.clip(np.cos(np.radians(deg)), -1, 1) * 0.85)

low = band_noise(lambda t: 90, 1.5) * np.sin(np.clip((T - P2 - 0.2) / 3.0, 0, 1) * np.pi) ** 2 * ((T > P2 + 0.2) & (T < P2 + 3.2)) * 0.18
dry += pan(low, 0)

notes = [(P2 + 1.7, 587.33), (P2 + 2.02, 739.99), (P2 + 2.34, 987.77)]
for t0, f in notes:
    dry += bell(t0, f, 0.11, 2.4, 0.0)
    dry += bell(t0, f / 2, 0.07, 3.0, 0.0)

sw_noise = band_noise(lambda t: 1500 + 9000 * smooth(t, P2 + 2.3, P2 + 3.8), 2.4)
sw_g = smooth(T, P2 + 2.3, P2 + 2.9) * (1 - smooth(T, P2 + 3.5, P2 + 3.95)) * 0.16
dry += pan(sw_noise * sw_g, 0.1)

hit_t = P2 + 3.45
tb2 = np.clip(T - hit_t, 0, None)
hit = np.sin(np.cumsum(2 * np.pi * (42 + 40 * np.exp(-tb2 / 0.12)) / SR)) * (T >= hit_t) * np.exp(-tb2 / 1.4) * (1 - np.exp(-tb2 / 0.004)) * 0.6
dry += pan(hit, 0)

chord = [146.8, 220.0, 293.7, 370.0, 440.0, 587.3, 740.0]
for i, f in enumerate(chord):
    sw = sum(np.sin(2 * np.pi * f * (1 + d) * T + 1.3 * i) for d in (-0.003, 0.0, 0.003))
    g = smooth(T, hit_t - 0.1, hit_t + 0.9) * (1 - smooth(T, TOTAL - 1.6, TOTAL - 0.05)) * 0.05
    dry += pan(sw * g, -0.6 + 0.2 * i)

for i, f in enumerate([1174.7, 1480.0, 1760.0, 1975.5, 2349.3]):
    dry += bell(hit_t + 0.15 + 0.11 * i, f, 0.05, 2.0, -0.7 + 0.35 * i)

mix = reverb(dry, 3.4, 0.38)
mix = mix + dry * 0.35
mix[:, 0] = np.convolve(mix[:, 0], np.array([1.0]), "same")
mix *= (1 - smooth(T, TOTAL - 1.0, TOTAL - 0.02))[:, None]
mix *= smooth(T, 0, 0.08)[:, None]
lim = np.tanh(mix * 1.15 / (np.max(np.abs(mix)) + 1e-9) * 1.4)
lim = lim / np.max(np.abs(lim)) * 0.89
pcm = (lim * 32767).astype("<i2")
proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s16le", sys.argv[1]], stdin=subprocess.PIPE)
proc.stdin.write(pcm.tobytes())
proc.stdin.close()
proc.wait()
