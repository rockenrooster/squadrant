"""Pack S1, SQUADRANT's first sounds (AUDIO_DIRECTION 3, 4, 7): synthesised with numpy, written as 16-bit mono WAV at
32 kHz into assets/audio/, with design/audio.json (each event's layers, variations, bus, level, pitch range, priority).

    python -I -B tools/audio/make_sfx.py        prints each check of AUDIO_DIRECTION 6 that a file fails; exit 1 on any

Nobody has heard these: they are built to numbers. The owner's ears judge them at the P2 and P6 gates.
"""
import json
import os
import sys
import wave

import numpy as np
from scipy import signal

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'assets', 'audio')
os.makedirs(OUT, exist_ok=True)
SR = 32000
EVENTS = {}
FILES = {}
FAILS = []


class Snd(np.ndarray):
    """A sound: adding two of different lengths pads the shorter with silence."""
    def __add__(self, o):
        if isinstance(o, np.ndarray) and o.ndim == 1 and self.ndim == 1 and len(o) != len(self):
            out = np.zeros(max(len(o), len(self)))
            out[:len(self)] += np.asarray(self)
            out[:len(o)] += np.asarray(o)
            return out.view(Snd)
        return np.ndarray.__add__(self, o)
    __radd__ = __add__


def n_of(ms):
    return int(SR * ms / 1000)


def t_of(n):
    return np.arange(n) / SR


def rng(seed):
    return np.random.default_rng(seed)


def filt(x, kind, f, order=2):
    return signal.sosfilt(signal.butter(order, np.asarray(f) / (SR / 2), kind, output='sos'), x)


def noise(n, seed, lo=None, hi=None):
    x = rng(seed).standard_normal(n)
    if lo and hi:
        x = filt(x, 'bandpass', [lo, hi])
    elif hi:
        x = filt(x, 'lowpass', hi)
    elif lo:
        x = filt(x, 'highpass', lo)
    return x.view(Snd)


def loop_noise(n, seed, lo, hi, tilt=0.0):
    """Noise that repeats exactly over n samples: random phases, a flat band from lo to hi, tilted by tilt dB an octave."""
    f = np.fft.rfftfreq(n, 1 / SR)
    r = rng(seed)
    mag = ((f >= lo) & (f <= hi)).astype(float) * np.where(f > 0, (np.maximum(f, 1) / 1000.0) ** (tilt / 6.0), 0)
    return np.fft.irfft(mag * np.exp(1j * r.uniform(0, 2 * np.pi, f.size)), n).view(Snd)


def decay(n, tau_ms, attack_ms=0.3):
    t = t_of(n) * 1000
    return np.minimum(1.0, t / max(attack_ms, 1e-3) + 0.35) * np.exp(-t / tau_ms)


def sweep(n, f0, f1, curve=4.0):
    """A sine falling (or rising) from f0 to f1, fast at first."""
    t = np.linspace(0, 1, n)
    f = f1 + (f0 - f1) * np.exp(-curve * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR).view(Snd)


def tone(n, f, vibrato=0.0, rate=5.0):
    t = t_of(n)
    return np.sin(2 * np.pi * f * t + vibrato * np.sin(2 * np.pi * rate * t)).view(Snd)


def ring(n, freqs, taus_ms, seed=0):
    r = rng(seed)
    t = t_of(n)
    return sum(np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * np.exp(-t * 1000 / tau) for f, tau in zip(freqs, taus_ms)).view(Snd)


def norm(x, peak_db=-3.0, fade_ms=4.0, loop=False):
    x = np.asarray(x, float)
    x = x - x.mean() if loop else x
    if not loop:
        k = min(len(x), n_of(fade_ms))
        x[-k:] *= np.linspace(1, 0, k) ** 2
        x[:8] *= np.linspace(0.3, 1, 8)
        x = np.concatenate([x, np.zeros(n_of(2))])        # every one-shot ends on true silence
    return x / (np.abs(x).max() + 1e-12) * 10 ** (peak_db / 20)


def save(name, x, loop=False, peak_db=-3.0):
    x = norm(x, peak_db, loop=loop)
    pcm = np.round(x * 32767).astype('<i2')
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    FILES[name] = x
    peak = 20 * np.log10(np.abs(x).max())
    if peak > -2.9:
        FAILS.append('%s: peak %.1f dBFS' % (name, peak))
    if loop:
        step = np.abs(np.diff(np.concatenate([x[-2:], x[:2]]))).max()
        typical = np.abs(np.diff(x)).max()
        if step > typical * 1.05:
            FAILS.append('%s: the loop joins with a step' % name)
    else:
        first = np.argmax(np.abs(x) > 10 ** (-40 / 20))
        if first > n_of(2):
            FAILS.append('%s: starts %.1f ms late' % (name, first * 1000 / SR))
        if np.abs(x[-n_of(1):]).max() > 10 ** (-60 / 20):
            FAILS.append('%s: does not end at silence' % name)
    return name + '.wav'


def event(name, bus, layers, priority=5, gap_ms=0, **more):
    """layers: (file list, gain dB, delay ms). Variations are chosen in rotation; pitch +-3%, level +-1 dB by default."""
    EVENTS[name] = dict(bus=bus, priority=priority, minGapMs=gap_ms,
                        layers=[dict(files=f, gainDb=g, delayMs=d, pitch=[0.97, 1.03], levelDb=[-1, 1]) for f, g, d in layers], **more)


def variants(name, count, fn, **kw):
    return [save('%s_%d' % (name, i + 1), fn(i), **kw) for i in range(count)]


def mix(*parts):
    n = max(len(p) + o for p, o in parts)
    out = np.zeros(n)
    for p, o in parts:
        out[o:o + len(p)] += np.asarray(p)
    return out.view(Snd)


# ------------------------------------------------------------------ layer makers
def crack(i, ms, lo, hi, seed, late_ms=0.0):
    n = n_of(ms * 6)
    x = noise(n, seed + i, lo, hi) * decay(n, ms)
    if late_ms:
        pre = noise(n_of(4), seed + 50 + i, 2500, 6000) * decay(n_of(4), 1.0) * 0.5
        x = mix((pre, 0), (x, n_of(late_ms)))
    return x


def body(i, f0, f1, ms, drive=1.6):
    n = n_of(ms * 3.5)
    x = sweep(n, f0 * (1 + 0.03 * (i - 1)), f1, 5.0) * decay(n, ms, attack_ms=1.0)
    return np.tanh(x * drive).view(Snd)


def mech(i, f, ms, seed):
    n = n_of(ms * 4)
    r = rng(seed + i)
    fr = [f * k * r.uniform(0.96, 1.04) for k in (1.0, 1.47, 2.09, 2.83)]
    return ring(n, fr, [ms, ms * 0.7, ms * 0.5, ms * 0.35], seed + i) + noise(n, seed + 9 + i, 3000, 9000) * decay(n, 2.0) * 1.5


def room(i, ms, lp, seed):
    n = n_of(ms)
    x = noise(n, seed + i, 120, lp) * np.exp(-t_of(n) * 1000 / (ms / 4.5))
    k = n_of(18)
    x[:k] *= np.linspace(0, 1, k)                 # the room answers a moment after the shot
    return x


def squelch(i, size, seed):
    """size 1 small .. 3 large: wet noise that closes down, with a falling blip."""
    ms = 60 * size
    n = n_of(ms * 3)
    t = np.linspace(0, 1, n)
    x = noise(n, seed + i, 150 / size, 2800 / size ** 0.5) * decay(n, ms * 0.7, 2.0)
    x = x * (0.6 + 0.4 * np.sin(2 * np.pi * (28 / size) * t_of(n) + i))        # the wobble that makes it wet
    return x + 0.6 * sweep(n, 420 / size, 90 / size, 6.0) * decay(n, ms * 0.5)


def boom(i, size, seed):
    """size 1 small .. 3 large."""
    n = n_of(500 + 450 * size)
    r = rng(seed + i)
    x = noise(n, seed + i, 800, 9000) * decay(n, 8 + 4 * size) * 1.2
    x = x + 1.6 * np.tanh(2.0 * sweep(n, 110 / size ** 0.5, 34, 7.0) * decay(n, 120 + 90 * size, 2.0))
    x = x + noise(n, seed + 20 + i, 60, 1800) * np.exp(-t_of(n) * 1000 / (130 + 110 * size)) * 0.8
    for _ in range(10 * size):                    # debris coming down
        p = int(r.uniform(0.12, 0.85) * n)
        k = min(n - p, n_of(12))
        x[p:p + k] += noise(k, int(r.integers(1 << 30)), 1500, 8000) * decay(k, 2.5) * r.uniform(0.05, 0.18)
    return x


# ------------------------------------------------------------------ guns
event('gun_timecard', 'gun', [(variants('gun_timecard_crack', 4, lambda i: crack(i, 6, 1800, 9000, 100)), 0, 0),
                              (variants('gun_timecard_body', 3, lambda i: body(i, 150, 62, 28)), -9, 0),
                              (variants('gun_timecard_mech', 3, lambda i: mech(i, 2300, 9, 120)), -12, 6)], priority=9)
event('gun_shredder', 'gun', [(variants('gun_shredder_crack', 3, lambda i: crack(i, 11, 900, 8000, 200, late_ms=9)), 0, 0),
                              (variants('gun_shredder_body', 3, lambda i: body(i, 120, 40, 46, 1.5)), -7, 8),
                              (variants('gun_shredder_pump', 2, lambda i: mix((mech(i, 1300, 14, 220), 0), (mech(i + 5, 1700, 12, 230), n_of(95)))), -10, 210)], priority=9)
event('gun_finalnotice', 'gun', [(variants('gun_finalnotice_thoomp', 2, lambda i: body(i, 95, 36, 80, 2.5) + 0.25 * crack(i, 20, 300, 2500, 300)), 0, 0),
                                 (variants('gun_finalnotice_whoosh', 2, lambda i: noise(n_of(450), 310 + i, 400, 5000) * np.sin(np.pi * np.linspace(0, 1, n_of(450)) ** 0.6) ** 2 + 0.2 * crack(i, 3, 2000, 6000, 320)), -8, 0)], priority=9)

# the Accountant: a spin-up, a loop of twelve shots (0.4 s at 30 a second), a spin-down
N = n_of(400)
loop = np.zeros(N)
for k in range(12):
    shot = 0.8 * crack(k % 4, 5, 1500, 9000, 400)[:n_of(30)] + body(k % 3, 135, 55, 16)[:n_of(30)]
    idx = (int(k * N / 12) + np.arange(len(shot))) % N
    np.add.at(loop, idx, shot)
whine = lambda n, f0, f1: 0.5 * signal.sawtooth(2 * np.pi * np.cumsum(np.linspace(f0, f1, n)) / SR, 0.5) + 0.3 * np.sin(2 * np.pi * np.cumsum(np.linspace(f0 * 6, f1 * 6, n)) / SR)
loop = loop + 0.10 * np.sin(2 * np.pi * 900 * t_of(N)) + 0.05 * loop_noise(N, 401, 2000, 7000)
up = whine(n_of(800), 150, 900) * np.linspace(0.15, 1, n_of(800)) ** 1.5 + 0.2 * noise(n_of(800), 402, 1500, 6000) * np.linspace(0, 1, n_of(800))
up[:8] += 0.5
dn = whine(n_of(600), 900, 120) * np.linspace(1, 0, n_of(600)) ** 1.2
event('gun_accountant_spinup', 'gun', [([save('gun_accountant_spinup', up)], -6, 0)], priority=9)
event('gun_accountant_loop', 'gun', [([save('gun_accountant_loop', loop, loop=True)], 0, 0)], priority=10, loop=True)
event('gun_accountant_spindown', 'gun', [([save('gun_accountant_spindown', dn)], -8, 0)], priority=6)

# the Leaf Blower: an igniter and a roar that opens, a seamless roar, a hiss that closes
N = n_of(1000)
roar = loop_noise(N, 500, 60, 1400, -3.0) * 1.0 + loop_noise(N, 501, 1400, 8000, -4.0) * 0.5
roar = roar * (1.0 + 0.18 * np.sin(2 * np.pi * 7 * t_of(N)) + 0.10 * np.sin(2 * np.pi * 13 * t_of(N)))
st = n_of(260)
start = roar[:st] * np.linspace(0, 1, st) ** 0.7 + mech(0, 3200, 5, 510) * 0.6
stop = noise(n_of(320), 520, 1200, 9000) * np.linspace(1, 0, n_of(320)) ** 2 + roar[:n_of(320)] * np.linspace(1, 0, n_of(320)) ** 3
event('gun_leafblower_start', 'gun', [([save('gun_leafblower_start', start)], -2, 0)], priority=9)
event('gun_leafblower_loop', 'gun', [([save('gun_leafblower_loop', roar, loop=True)], 0, 0)], priority=10, loop=True)
event('gun_leafblower_stop', 'gun', [([save('gun_leafblower_stop', stop)], -4, 0)], priority=6)

# Jumper Cables: a hum with crackle through a comb, seamless; a tick for each chain
N = n_of(800)
r = rng(600)
imp = np.zeros(N)
imp[r.integers(0, N, 90)] = r.uniform(-1, 1, 90)
comb = np.fft.irfft(np.fft.rfft(imp) * (1 / (1 - 0.82 * np.exp(-2j * np.pi * np.fft.rfftfreq(N, 1 / SR) * (1 / 1150.0)))), N)     # a comb at 1150 Hz, circular
buzz = 0.5 * np.sign(np.sin(2 * np.pi * 100 * t_of(N))) * 0.3 + 0.5 * np.sin(2 * np.pi * 200 * t_of(N))
jl = buzz + 1.4 * comb / np.abs(comb).max() + 0.25 * loop_noise(N, 601, 3000, 10000)
event('gun_jumper_start', 'gun', [([save('gun_jumper_start', mix((mech(1, 2800, 6, 610), 0), (sweep(n_of(150), 300, 1400, -3.0) * np.linspace(0.2, 1, n_of(150)), 0)))], -4, 0)], priority=9)
event('gun_jumper_loop', 'gun', [([save('gun_jumper_loop', jl, loop=True)], 0, 0)], priority=10, loop=True)
event('gun_jumper_stop', 'gun', [([save('gun_jumper_stop', sweep(n_of(200), 1200, 200, 3.0) * np.linspace(1, 0, n_of(200)) + 0.3 * noise(n_of(200), 620, 3000, 9000) * decay(n_of(200), 20))], -6, 0)], priority=6)
event('gun_jumper_chain', 'gun', [(variants('gun_jumper_chain', 3, lambda i: crack(i, 3, 3000, 11000, 630) + 0.5 * ring(n_of(60), [1800 + 300 * i, 2700 + 300 * i], [12, 8], i)), -6, 0)], priority=7, gap_ms=40)
event('tail_small', 'gun', [(variants('tail_small', 3, lambda i: room(i, 350, 5000, 700), peak_db=-9), -8, 0)], priority=3, gap_ms=60)
event('tail_large', 'gun', [(variants('tail_large', 3, lambda i: room(i, 800, 4000, 710), peak_db=-9), -6, 0)], priority=3, gap_ms=90)

# ------------------------------------------------------------------ hits, deaths, fauna
event('hit_flesh', 'impact', [(variants('hit_flesh', 4, lambda i: squelch(i, 0.6, 800), peak_db=-6), -6, 0)], priority=3, gap_ms=25)
event('hit_shell', 'impact', [(variants('hit_shell', 4, lambda i: ring(n_of(90), [760 + 90 * i, 1380 + 60 * i, 2100], [22, 14, 8], i) + crack(i, 2, 2000, 8000, 810)[:n_of(90)], peak_db=-6), -6, 0)], priority=3, gap_ms=25)
event('hit_armour', 'impact', [(variants('hit_armour', 3, lambda i: ring(n_of(260), [310 + 25 * i, 523, 811, 1290], [70, 55, 40, 22], i + 3) + 0.6 * crack(i, 3, 600, 3000, 820)[:n_of(260)], peak_db=-5), -3, 0)], priority=6, gap_ms=40)
event('hit_metal', 'impact', [(variants('hit_metal', 3, lambda i: ring(n_of(220), [2400 + 380 * i, 3650 + 200 * i, 5200], [60, 40, 25], i + 7) + crack(i, 1.5, 4000, 12000, 830)[:n_of(220)], peak_db=-7), -6, 0)], priority=3, gap_ms=25)
event('hit_shield', 'impact', [(variants('hit_shield', 3, lambda i: body(i, 260, 140, 30)[:n_of(200)] * 0.8 + ring(n_of(200), [1900 + 150 * i, 2850, 4300], [45, 30, 20], i + 11), peak_db=-6), -5, 0)], priority=4, gap_ms=30)
event('death_small', 'impact', [(variants('death_small', 5, lambda i: squelch(i, 1.0, 900), peak_db=-5), -4, 0)], priority=4, gap_ms=0, maxPerFrame=6, foldInto='death_crowd')
event('death_medium', 'impact', [(variants('death_medium', 4, lambda i: squelch(i, 1.7, 910), peak_db=-4), -2, 0)], priority=5)
event('death_large', 'impact', [(variants('death_large', 3, lambda i: mix((squelch(i, 3.0, 920), 0), (boom(i, 1, 925) * 0.5, n_of(30)))), 0, 0)], priority=8)


def crowd(i):
    r = rng(930 + i)
    return mix(*[(squelch(int(r.integers(20)), r.uniform(0.8, 1.3), 931 + i) * r.uniform(0.4, 1.0), int(r.uniform(0, 0.12) * SR) if k else 0) for k in range(9)])


event('death_crowd', 'impact', [(variants('death_crowd', 3, crowd, peak_db=-4), -2, 0)], priority=5, gap_ms=50)


def chitter(i):
    r = rng(1000 + i)
    n = n_of(260)
    x = np.zeros(n)
    p = 0
    while p < n - n_of(12):
        k = n_of(9)
        x[p:p + k] += ring(k, [r.uniform(2600, 4200), r.uniform(5000, 7000)], [2.5, 1.5], int(r.integers(99))) * r.uniform(0.5, 1)
        p += int(r.uniform(0.012, 0.035) * SR)
    return x


event('skitter_idle', 'fauna', [(variants('skitter_idle', 3, chitter, peak_db=-12), -10, 0)], priority=1, gap_ms=400)
event('skitter_attack', 'fauna', [(variants('skitter_attack', 3, lambda i: noise(n_of(180), 1010 + i, 1800, 9000) * np.sin(np.pi * np.linspace(0, 1, n_of(180))) ** 0.5
                                           * (0.5 + 0.5 * np.sin(2 * np.pi * (70 + 10 * i) * t_of(n_of(180)))) + 0.4 * sweep(n_of(180), 1400, 3200 + 300 * i, -3.0), peak_db=-8), -8, 0)], priority=3, gap_ms=80)


def gurgle(i, up=True, ms=400):
    n = n_of(ms)
    f = np.linspace(110, 260, n) if up else np.linspace(300, 90, n)
    car = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sin(2 * np.pi * (17 + 3 * i) * t_of(n)))
    return (car + 0.5 * noise(n, 1020 + i, 200, 1800) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * t_of(n)))) * np.sin(np.pi * np.linspace(0, 1, n) ** 0.7) ** 0.6


event('spitter_windup', 'fauna', [(variants('spitter_windup', 2, lambda i: gurgle(i, True), peak_db=-7), -6, 0)], priority=6)
event('spitter_spit', 'fauna', [(variants('spitter_spit', 2, lambda i: mix((crack(i, 10, 500, 5000, 1030), 0), (sweep(n_of(160), 900, 180, 5.0) * decay(n_of(160), 40), 0)), peak_db=-6), -5, 0)], priority=5)
event('burster_swell', 'fauna', [(variants('burster_swell', 2, lambda i: sweep(n_of(500), 380, 1500 + 150 * i, -2.5) * (0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(np.linspace(9, 34, n_of(500))) / SR))
                                          * np.linspace(0.3, 1, n_of(500)), peak_db=-5), -3, 0)], priority=8, telegraph=True)
event('maul_windup', 'fauna', [(variants('maul_windup', 2, lambda i: (np.tanh(2.5 * np.sin(2 * np.pi * np.cumsum(np.linspace(46, 95 + 8 * i, n_of(900))) / SR)) * (0.6 + 0.4 * np.sin(2 * np.pi * 21 * t_of(n_of(900))))
                                       + 0.35 * noise(n_of(900), 1040 + i, 150, 900)) * np.linspace(0.25, 1, n_of(900)), peak_db=-4), -2, 0)], priority=8, telegraph=True)
event('maul_roar', 'fauna', [(variants('maul_roar', 2, lambda i: (np.tanh(3.0 * sweep(n_of(700), 150, 70, 2.0)) * (0.55 + 0.45 * np.sin(2 * np.pi * 27 * t_of(n_of(700))))
                                     + 0.6 * noise(n_of(700), 1050 + i, 300, 2600)) * np.sin(np.pi * np.linspace(0, 1, n_of(700)) ** 0.5), peak_db=-4), 0, 0)], priority=8)
event('maul_step', 'fauna', [(variants('maul_step', 3, lambda i: body(i, 80, 36, 55, 2.0) + 0.3 * noise(n_of(190), 1060 + i, 100, 900) * decay(n_of(190), 30), peak_db=-6), -6, 0)], priority=3, gap_ms=120)
for nm, size, pr in (('explosion_small', 1, 7), ('explosion_medium', 2, 9), ('explosion_large', 3, 10)):
    event(nm, 'big', [(variants(nm, 3 if size < 3 else 2, lambda i, s=size: boom(i, s, 1100 + 10 * s)), 0, 0)], priority=pr)

# ------------------------------------------------------------------ hero, pickups, the Sweep, telegraphs, the pod
event('step_earth', 'impact', [(variants('step_earth', 4, lambda i: noise(n_of(70), 1200 + i, 90, 1100) * decay(n_of(70), 14, 1.5), peak_db=-14), -16, 0)], priority=0, gap_ms=120)
event('casing_earth', 'impact', [(variants('casing_earth', 4, lambda i: ring(n_of(110), [3900 + 250 * i, 6100 + 180 * i], [9, 6], i) * 0.6 + noise(n_of(110), 1210 + i, 300, 2500) * decay(n_of(110), 6), peak_db=-14), -16, 0)], priority=0, gap_ms=45)
event('hero_dash', 'impact', [(variants('hero_dash', 2, lambda i: noise(n_of(220), 1220 + i, 500, 6000) * np.sin(np.pi * np.linspace(0, 1, n_of(220)) ** 0.5) ** 2 + 0.25 * sweep(n_of(220), 500, 1500, -4.0) * decay(n_of(220), 50), peak_db=-7), -6, 0)], priority=5)
event('hero_hurt', 'impact', [(variants('hero_hurt', 3, lambda i: body(i, 170, 70, 35, 2.5) + 0.5 * crack(i, 5, 400, 3000, 1230), peak_db=-4), -2, 0)], priority=9)
event('shield_break', 'impact', [([save('shield_break', mix((ring(n_of(420), [1900, 2870, 4150, 5600], [90, 70, 50, 30], 4), 0), (crack(0, 8, 2500, 11000, 1240), 0), (sweep(n_of(300), 900, 200, 4.0) * decay(n_of(300), 60), 0)), peak_db=-4)], -2, 0)], priority=9)
event('shield_return', 'impact', [([save('shield_return', (tone(n_of(600), 220, 0) * 0 + np.sin(2 * np.pi * np.cumsum(np.geomspace(180, 720, n_of(600))) / SR) + 0.4 * np.sin(2 * np.pi * np.cumsum(np.geomspace(360, 1440, n_of(600))) / SR)) * np.linspace(0.1, 1, n_of(600)) ** 1.5, peak_db=-9)], -8, 0)], priority=6)
event('hero_down', 'big', [([save('hero_down', mix((body(0, 200, 40, 160, 2.5), 0), (sweep(n_of(700), 700, 110, 2.5) * np.linspace(1, 0, n_of(700)) ** 1.5 * 0.6, n_of(40))))], -2, 0)], priority=10)
arp = lambda freqs, ms, tau: mix(*[(ring(n_of(tau * 5), [f, f * 2, f * 3], [tau, tau * 0.6, tau * 0.3], k) * (1.0 if k < len(freqs) - 1 else 1.3), n_of(ms * k)) for k, f in enumerate(freqs)])
E, Fs, G, A, B = 329.63, 369.99, 392.0, 440.0, 493.88            # E minor
event('hero_revive', 'impact', [([save('hero_revive', arp([E, G, B, E * 2], 70, 90), peak_db=-6)], -4, 0)], priority=9)
event('scrap_tick', 'impact', [(variants('scrap_tick', 3, lambda i: ring(n_of(120), [2637 * (1 + 0.02 * i), 5274, 7040], [22, 12, 7], i) + crack(i, 1.5, 5000, 12000, 1300)[:n_of(120)] * 0.4, peak_db=-12), -12, 0)],
      priority=2, gap_ms=30, pitchStepPerMultiplier=1.0595, note='one semitone up for each step of the pay multiplier (AUDIO_DIRECTION 1)')
event('crate_open', 'impact', [([save('crate_open', mix((mech(0, 600, 30, 1310), 0), (noise(n_of(260), 1311, 800, 7000) * np.linspace(1, 0, n_of(260)) ** 2 * 0.5, n_of(30)), (arp([B, E * 2], 60, 70) * 0.5, n_of(60))), peak_db=-6)], -4, 0)], priority=7)
event('heavy_ammo', 'impact', [([save('heavy_ammo', mix(*[(mech(k, 1500 + 120 * k, 7, 1320), n_of(38 * k)) for k in range(7)]), peak_db=-7)], -5, 0)], priority=7)
event('powerup_guns', 'big', [([save('powerup_guns', arp([E * 2, B * 2], 90, 140), peak_db=-5)], -3, 0)], priority=9)
event('powerup_body', 'big', [([save('powerup_body', arp([A, E * 2], 110, 170), peak_db=-5)], -3, 0)], priority=9)
event('powerup_squad', 'big', [([save('powerup_squad', arp([E, B, E * 2, Fs * 2], 80, 160), peak_db=-5)], -3, 0)], priority=9)
whistle = lambda n: (np.tanh(3 * tone(n, 587, 2.5, 6.5)) + np.tanh(3 * tone(n, 784, 2.5, 6.5)) + 0.25 * noise(n, 1340, 2000, 9000)) * np.minimum(1, np.minimum(t_of(n) / 0.03 + 0.2, (n / SR - t_of(n)) / 0.15))
event('overtime_ready', 'big', [([save('overtime_ready', whistle(n_of(750)), peak_db=-5)], -3, 0)], priority=10, note='the only whistle in the game')
for k, f in enumerate((E, A, B, Fs * 2)):          # up, right, down, left: root, fourth, fifth, the octave's second
    event('quadrant_%d' % (k + 1), 'big', [([save('quadrant_%d' % (k + 1), ring(n_of(900), [f, f * 2, f * 3.01, f * 4.2], [260, 160, 90, 50], k) , peak_db=-8)], -6, 0)], priority=8,
          note='a quadrant lighting; the held note is the band\'s (TECH_SPEC 7.4)')
chord = sum(ring(n_of(1600), [f, f * 2, f * 3, f * 0.5], [520, 330, 180, 600], j) for j, f in enumerate((E, A, B, Fs * 2)))
event('sweep_stab', 'big', [([save('sweep_stab', mix((chord, 0), (boom(0, 2, 1350)[:n_of(1600)] * 3.0, 0), (crack(0, 14, 1500, 10000, 1351) * 3.0, 0)))], 0, 0)], priority=10, note='lands on the next sixteenth with the band\'s stab')
event('telegraph_charge', 'fauna', [([save('telegraph_charge', np.sin(2 * np.pi * np.cumsum(np.geomspace(300, 2400, n_of(900))) / SR) * np.linspace(0.2, 1, n_of(900)) ** 1.3 * (0.75 + 0.25 * signal.square(2 * np.pi * 30 * t_of(n_of(900)))), peak_db=-6)], -4, 0)],
      priority=10, telegraph=True, stretchToWindup=True)
ticks = np.zeros(n_of(600))
for tt in np.cumsum(np.geomspace(0.11, 0.022, 14)):
    if tt < 0.58:
        k = n_of(14)
        p = int(tt * SR)
        ticks[p:p + k] += ring(k, [1760, 3520], [4, 2.5], 1)[:len(ticks[p:p + k])]
ticks[:n_of(14)] += ring(n_of(14), [1760, 3520], [4, 2.5], 1)
event('telegraph_ground', 'fauna', [([save('telegraph_ground', ticks, peak_db=-6)], -4, 0)], priority=10, telegraph=True, stretchToWindup=True)
al = np.concatenate([tone(n_of(110), 880), tone(n_of(110), 1175)] * 2)
event('telegraph_ring', 'fauna', [([save('telegraph_ring', np.tanh(2 * al) * np.tile(np.minimum(1, np.minimum(t_of(n_of(110)) / 0.004 + 0.3, (0.11 - t_of(n_of(110))) / 0.01)), 4), peak_db=-6)], -4, 0)], priority=10, telegraph=True)
event('pod_fall', 'big', [([save('pod_fall', (np.sin(2 * np.pi * np.cumsum(np.geomspace(2600, 500, n_of(1200))) / SR) * 0.5 + noise(n_of(1200), 1400, 300, 6000)) * np.linspace(0.2, 1, n_of(1200)) ** 2)], -4, 0)], priority=10)
event('pod_slam', 'big', [([save('pod_slam', mix((boom(0, 3, 1410) * 1.2, 0), (ring(n_of(900), [180, 311, 467, 733], [400, 260, 180, 90], 9) * 0.8, n_of(10))))], 0, 0)], priority=10, note='the biggest Big: the first sound of every contract')
event('pod_hatch', 'impact', [([save('pod_hatch', mix((noise(n_of(500), 1420, 1500, 10000) * np.linspace(1, 0, n_of(500)) ** 1.5, 0), (mech(0, 420, 60, 1421) * 1.2, n_of(380))), peak_db=-6)], -4, 0)], priority=7)

# ------------------------------------------------------------------ interface
sw = lambda i, f, ms: ring(n_of(ms * 4), [f, f * 1.6, f * 2.7], [ms, ms * 0.6, ms * 0.3], i) + crack(i, 1.2, 3000, 10000, 1500)[:n_of(ms * 4)] * 0.8
event('ui_press', 'interface', [([save('ui_press', sw(0, 1400, 9), peak_db=-10)], -8, 0)], priority=6)
event('ui_confirm', 'interface', [([save('ui_confirm', mix((sw(1, 700, 16), 0), (sw(2, 1050, 12), n_of(45))), peak_db=-8)], -6, 0)], priority=7)
event('ui_back', 'interface', [([save('ui_back', sw(3, 900, 10) + 0, peak_db=-11)], -9, 0)], priority=6)
event('ui_paper', 'interface', [([save('ui_paper', noise(n_of(320), 1510, 1500, 9000) * np.sin(np.pi * np.linspace(0, 1, n_of(320)) ** 0.4) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * 31 * t_of(n_of(320)))), peak_db=-10)], -8, 0)], priority=6)
event('ui_type', 'interface', [(variants('ui_type', 3, lambda i: sw(i + 4, 2300 + 200 * i, 4) + body(i, 300, 160, 6)[:len(sw(i + 4, 2300 + 200 * i, 4))] * 0.6, peak_db=-12), -10, 0)], priority=4, gap_ms=28)
event('ui_stamp', 'interface', [([save('ui_stamp', mix((body(0, 150, 55, 45, 2.5), 0), (crack(0, 6, 300, 3500, 1520), 0)), peak_db=-5)], -3, 0)], priority=8)
event('ui_cash', 'interface', [([save('ui_cash', mix((mech(0, 900, 25, 1530), 0), (arp([B * 2, E * 4], 70, 220), n_of(70)), (mech(3, 500, 40, 1531), n_of(330))), peak_db=-6)], -4, 0)], priority=8)
dip = np.tanh(2.5 * np.sin(2 * np.pi * np.cumsum(np.concatenate([np.full(n_of(140), 311.0), np.geomspace(311, 196, n_of(360))])) / SR)) * (0.8 + 0.2 * np.sin(2 * np.pi * 6 * t_of(n_of(500))))
event('ui_deduction', 'interface', [([save('ui_deduction', filt(dip, 'bandpass', [250, 2200]) * np.minimum(1, (0.5 - t_of(n_of(500))) / 0.12 + 0.05), peak_db=-9)], -7, 0)], priority=7, note='the sad dip. One.')

# ------------------------------------------------------------------ packs S4 to S13: the worlds' fauna voices
# (Opus as the planner, 2026-11-28.) AUDIO_DIRECTION 4: a world's fauna share a timbre; three voices a kind (idle, wind-up,
# attack), a wind-up always heard before its hit. Each world gets six events in pack S1's levels and flags: the small
# kinds' idle and attack (skitter_*), the medium kinds' wind-up and attack (spitter_*), the large kinds' wind-up (a
# telegraph: never ducked) and roar (maul_*). World 1 keeps S1's Skitterkind.
def unit(x):
    x = np.asarray(x, float)
    return (x / (np.abs(x).max() + 1e-12)).view(Snd)


def prompt(fn, rel_db=-25.0):
    """fn's sound from its first audible sample: a one-shot starts within 2 ms (AUDIO_DIRECTION 6), so a wind-up that swells
    from nothing begins where it is first heard"""
    def g(i):
        x = np.asarray(fn(i), float)
        k = int(np.argmax(np.abs(x) > np.abs(x).max() * 10 ** (rel_db / 20)))
        return x[max(0, k - n_of(1)):].view(Snd)
    return g


def arch(n, a=0.5, p=0.6):
    """up over the first part (a, as a power), down to silence"""
    return np.sin(np.pi * np.linspace(0, 1, n) ** a) ** p


def clicks(n, times, fn):
    """fn(k) placed at each of `times` (seconds)"""
    x = np.zeros(n)
    for k, ts in enumerate(times):
        p = int(ts * SR)
        if p >= n:
            break
        c = np.asarray(fn(k), float)
        m = min(len(c), n - p)
        x[p:p + m] += c[:m]
    return x.view(Snd)


def accel(dur, gap0, gap1):
    """times whose gaps glide from gap0 to gap1 seconds"""
    t, out = 0.0, []
    while t < dur:
        out.append(t)
        t += gap0 + (gap1 - gap0) * (t / dur)
    return out


def ends(n, attack_s=0.004, release_s=0.03):
    t = t_of(n)
    return np.minimum(1, np.minimum(t / attack_s, (n / SR - t) / release_s))


def saw_up(n, f0, f1, geom=True):
    f = np.geomspace(f0, f1, n) if geom else np.linspace(f0, f1, n)
    return signal.sawtooth(2 * np.pi * np.cumsum(f) / SR)


# World 2, the Scrapshells: a rattle (loose scrap: little metal ticks, a clunk under them, a scrape, a ratchet)
def w2_tick(seed, f):
    r = rng(seed)
    return ring(n_of(14), [f * r.uniform(0.95, 1.05), f * 2.7 * r.uniform(0.97, 1.03), f * 4.4], [3.5, 2.2, 1.2], seed)


def w2_idle(i):
    r = rng(2000 + i)
    n = n_of(280)
    x = clicks(n, np.cumsum(r.uniform(0.012, 0.04, 14)) - 0.012, lambda k: w2_tick(2010 + 13 * i + k, r.uniform(1700, 3400)) * r.uniform(0.4, 1.0))
    return mix((x, 0), (mech(i, 420, 18, 2020) * 0.5, 0))


def w2_attack(i):
    n = n_of(200)
    scrape = noise(n, 2030 + i, 1500, 5200) * arch(n, 0.4, 1.0) * (0.6 + 0.4 * np.sin(2 * np.pi * (55 + 9 * i) * t_of(n)))
    return mix((scrape, 0), (mech(i, 950 + 60 * i, 22, 2040), n_of(150)))


def w2_windup(i):
    n = n_of(560)
    r = rng(2050 + i)
    x = clicks(n, accel(0.54, 0.06, 0.012), lambda k: w2_tick(2060 + k, r.uniform(1500, 2600)))
    grind = filt(saw_up(n, 90, 260 + 20 * i), 'bandpass', [400, 2500]) * np.linspace(0.1, 1, n) ** 1.5
    return mix((x, 0), (grind * 0.6, 0))


def w2_spit(i):
    return mix((mech(i, 520 + 40 * i, 60, 2070) * 1.2, 0), (crack(i, 8, 600, 5000, 2080), 0),
               (noise(n_of(220), 2090 + i, 2000, 7000) * decay(n_of(220), 40) * 0.4, n_of(15)))


def w2_big_windup(i):
    n = n_of(900)
    ratchet = clicks(n, accel(0.88, 0.11, 0.025), lambda k: mech(k % 4, 700 + 80 * (k % 3), 12, 2110 + i))
    rumble = noise(n, 2120 + i, 60, 500) * np.linspace(0.2, 1, n) ** 1.2
    groan = filt(np.tanh(2 * saw_up(n, 55, 90 + 6 * i, False)), 'lowpass', 900) * np.linspace(0.2, 1, n)
    return mix((ratchet * 0.8, 0), (rumble * 0.6, 0), (groan * 0.5, 0))


def w2_big_roar(i):
    n = n_of(720)
    groan = filt(np.tanh(2.5 * saw_up(n, 85, 58, False)), 'bandpass', [120, 1400]) * (0.6 + 0.4 * np.sin(2 * np.pi * 19 * t_of(n)))
    scrape = noise(n, 2130 + i, 900, 4200) * (0.5 + 0.5 * np.sin(2 * np.pi * 37 * t_of(n)))
    return mix(((groan + 0.5 * scrape) * arch(n, 0.45, 0.8), 0), (mech(i, 380, 90, 2140) * 0.4, 0))


# World 3, the Rimefolk: ice that creaks (stick-slip clicks rung through the ice's resonances), cracks and tinkles
def creak(n, rate0, rate1, res, taus, seed, jitter=0.35):
    r = rng(seed)
    x = np.zeros(n)
    t, dur = 0.0, n / SR
    while t < dur:
        x[int(t * SR)] += r.uniform(0.5, 1.0) * (1 if r.random() < 0.5 else -1)
        t += r.uniform(1 - jitter, 1 + jitter) / (rate0 + (rate1 - rate0) * t / dur)
    y = np.zeros(n)
    for f, tau in zip(res, taus):
        rr = np.exp(-1000.0 / (tau * SR))
        y += signal.lfilter([1 - rr], [1, -2 * rr * np.cos(2 * np.pi * f / SR), rr * rr], x)
    return y.view(Snd)


def w3_idle(i):
    n = n_of(300)
    return creak(n, 35 + 8 * i, 70, [950 + 60 * i, 2300, 4100], [9, 6, 4], 3000 + i) * arch(n, 0.6, 0.5)


def w3_attack(i):
    n = n_of(260)
    snap = noise(n_of(30), 3010 + i, 1200, 11000) * decay(n_of(30), 3)
    tink = ring(n, [3100 + 200 * i, 4700 + 150 * i, 6900], [60, 40, 25], 3020 + i)
    return mix((snap, 0), (tink * 0.6, n_of(4)), (creak(n_of(120), 60, 120, [2600], [5], 3030 + i) * 0.5, n_of(20)))


def w3_windup(i):
    n = n_of(540)
    return creak(n, 18 + 4 * i, 130, [700 + 80 * i, 1800, 3600], [12, 8, 5], 3040 + i) * np.linspace(0.3, 1, n) ** 1.2


def w3_spit(i):
    n = n_of(300)
    return mix((noise(n, 3050 + i, 1500, 8000) * arch(n, 0.5, 2.0) * 0.5, 0), (ring(n, [2600 + 180 * i, 3900, 6100], [90, 60, 30], 3060 + i), n_of(40)))


def w3_big_windup(i):
    n = n_of(950)
    groan = creak(n, 8 + 2 * i, 45, [170 + 15 * i, 420, 1100], [40, 25, 12], 3070 + i)
    return mix((groan * np.linspace(0.3, 1, n), 0), (noise(n, 3080 + i, 40, 300) * np.linspace(0.2, 1, n) ** 1.5 * 0.5, 0))


def w3_big_roar(i):
    n = n_of(900)
    r = rng(3100 + i)
    tinkles = clicks(n, np.sort(r.uniform(0.05, 0.8, 9)), lambda k: ring(n_of(80), [r.uniform(3000, 6500)], [18], 3110 + k) * r.uniform(0.2, 0.5))
    return mix((noise(n_of(60), 3090 + i, 800, 10000) * decay(n_of(60), 8) * 1.2, 0), (np.tanh(2 * sweep(n, 120, 38, 3.0) * decay(n, 260, 2.0)), 0),
               (tinkles, 0), (creak(n_of(600), 15, 40, [300, 800], [30, 15], 3120 + i) * 0.6, n_of(60)))


# World 4, the Mycelids: breath (noise through two vowel formants; inhales swell, exhales fall) and spore pops
def breath(n, f1, f2, seed, inhale=True, rattle=0.0):
    x = noise(n, seed, 150, 7000)
    y = filt(x, 'bandpass', [f1 * 0.7, f1 * 1.4]) + 0.6 * filt(x, 'bandpass', [f2 * 0.8, f2 * 1.25]) + 0.15 * filt(x, 'highpass', 3000)
    u = np.linspace(0, 1, n)
    env = u ** 1.4 * np.minimum(1, (1 - u) / 0.12) if inhale else np.minimum(1, u / 0.06) * (1 - u) ** 1.6
    if rattle:
        env = env * (1 - rattle + rattle * (0.5 + 0.5 * np.sin(2 * np.pi * 26 * t_of(n))))
    return (y * env).view(Snd)


def w4_idle(i):
    return breath(n_of(320), 520 + 40 * i, 1500 + 80 * i, 4000 + i, inhale=i % 2 == 0)


def w4_attack(i):
    n = n_of(200)
    return mix((noise(n, 4010 + i, 200, 3000) * decay(n, 35, 1.0), 0), (sweep(n_of(60), 600 + 50 * i, 180, 6.0) * decay(n_of(60), 12) * 0.7, 0))


def w4_windup(i):
    n = n_of(560)
    x = noise(n, 4020 + i, 150, 6000)
    u = np.linspace(0, 1, n)
    y = filt(x, 'bandpass', [600 + 40 * i, 1300]) * (1 - u) + filt(x, 'bandpass', [300, 700]) * u * 1.3  # "ah" closing to "oo"
    return y * u ** 1.3 * np.minimum(1, (1 - u) / 0.08)


def w4_spit(i):
    n = n_of(260)
    cough = noise(n, 4030 + i, 300, 2500) * decay(n, 45, 2.0) * (0.6 + 0.4 * np.sin(2 * np.pi * 40 * t_of(n)))
    return mix((cough, 0), (sweep(n_of(90), 300, 90, 5.0) * decay(n_of(90), 25) * 0.8, n_of(10)))


def w4_big_windup(i):
    n = n_of(950)
    growl = np.tanh(2 * np.sin(2 * np.pi * np.cumsum(np.linspace(40, 70, n)) / SR)) * np.linspace(0, 1, n) ** 2
    return mix((breath(n, 300 + 20 * i, 800, 4040 + i, inhale=True, rattle=0.5), 0), (growl * 0.3, 0))


def w4_big_roar(i):
    n = n_of(760)
    growl = filt(np.tanh(2.5 * saw_up(n, 80, 55, False)), 'lowpass', 700) * (1 - np.linspace(0, 1, n)) ** 1.2
    return mix((breath(n, 450 + 30 * i, 1100, 4050 + i, inhale=False, rattle=0.3) * 1.4, 0), (growl * 0.45, 0))


# World 5, the Tidefolk: gurgles (bubbles whose pitch rises as they close, a wet noise, a gargle)
def bubble(f0, ms):
    n = n_of(ms)
    return (np.sin(2 * np.pi * np.cumsum(f0 * (1 + 1.8 * np.linspace(0, 1, n) ** 1.5)) / SR) * decay(n, ms * 0.35, 0.5)).view(Snd)


def bubbles(n, count, lo, hi, seed, ms=(6, 16)):
    r = rng(seed)
    return clicks(n, np.sort(r.uniform(0, n / SR * 0.85, count)), lambda k: bubble(r.uniform(lo, hi), r.uniform(*ms)) * r.uniform(0.4, 1.0))


def w5_idle(i):
    n = n_of(300)
    return mix((bubbles(n, 7, 350, 1300, 5000 + 10 * i), 0), (noise(n, 5001 + i, 200, 1500) * arch(n, 0.5, 1.0) * 0.25, 0))


def w5_attack(i):
    n = n_of(220)
    snap = ring(n_of(50), [1300 + 100 * i, 2900], [6, 4], 5010 + i) + noise(n_of(50), 5011 + i, 1000, 6000) * decay(n_of(50), 3)
    return mix((snap, 0), (noise(n, 5012 + i, 400, 5000) * decay(n, 50, 4.0) * 0.6, n_of(15)), (bubbles(n, 4, 500, 1600, 5013 + i) * 0.5, n_of(30)))


def w5_windup(i):
    return mix((gurgle(i + 3, True, 520), 0), (bubbles(n_of(520), 10, 300, 1100, 5020 + i) * 0.6, 0))


def w5_spit(i):
    n = n_of(260)
    return mix((noise(n, 5030 + i, 300, 4000) * decay(n, 40, 2.0), 0), (bubbles(n, 5, 600, 1800, 5031 + i), n_of(10)))


def w5_big_windup(i):
    n = n_of(950)
    low = np.sin(2 * np.pi * np.cumsum(np.linspace(55, 140, n)) / SR) * (0.5 + 0.5 * np.sin(2 * np.pi * (13 + 2 * i) * t_of(n)))
    return mix((np.tanh(2 * low) * 0.8 * np.linspace(0.25, 1, n), 0), (bubbles(n, 26, 200, 900, 5040 + i, (8, 24)) * 0.7 * np.linspace(0.25, 1, n), 0))


def w5_big_roar(i):
    n = n_of(760)
    roar = filt(np.tanh(2.5 * saw_up(n, 110, 60, False)), 'lowpass', 1000) * (0.55 + 0.45 * np.sin(2 * np.pi * 18 * t_of(n)))
    wash = noise(n, 5050 + i, 300, 3500) * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t_of(n))) * 0.6
    return mix(((roar + wash) * arch(n, 0.45, 0.8), 0), (bubbles(n, 12, 250, 900, 5051 + i) * 0.4, 0))


# World 6, the Cinderkin: hisses (steam, a kettle's rise, a furnace) over embers' crackle
def embers(n, count, seed):
    r = rng(seed)
    return clicks(n, np.sort(r.uniform(0, n / SR, count)), lambda k: noise(n_of(3), seed + k, 2000, 10000) * decay(n_of(3), 0.6) * r.uniform(0.3, 1.0))


def hiss(n, lo, hi, seed, flutter=11.0):
    return (noise(n, seed, lo, hi) * (0.75 + 0.25 * np.sin(2 * np.pi * flutter * t_of(n)))).view(Snd)


def w6_idle(i):
    n = n_of(300)
    return mix((hiss(n, 2500, 9000, 6000 + i) * arch(n, 0.4, 1.2) * 0.7, 0), (embers(n, 6, 6001 + 10 * i), 0))


def w6_attack(i):
    n = n_of(240)
    return mix((hiss(n, 1800, 10000, 6010 + i, 23) * decay(n, 60, 2.0), 0), (embers(n, 8, 6011 + 10 * i), 0))


def w6_windup(i):
    n = n_of(540)
    u = np.linspace(0, 1, n)
    x = noise(n, 6020 + i, 400, 12000)
    rise = filt(x, 'bandpass', [1500, 3500]) * (1 - u) + filt(x, 'bandpass', [3500, 8000]) * u
    kettle = np.sin(2 * np.pi * np.cumsum(np.geomspace(900, 2400 + 100 * i, n)) / SR) * u ** 2 * 0.3
    return (rise + kettle) * u ** 1.2 * np.minimum(1, (1 - u) / 0.05)


def w6_spit(i):
    n = n_of(320)
    return mix((noise(n, 6030 + i, 60, 800) * decay(n, 70, 4.0) * 1.2, 0), (hiss(n, 2000, 9000, 6031 + i) * decay(n, 110, 20.0) * 0.6, n_of(30)),
               (embers(n, 10, 6032 + i), 0))


def w6_big_windup(i):
    n = n_of(950)
    u = np.linspace(0, 1, n)
    roar = noise(n, 6040 + i, 80, 700) * (0.7 + 0.3 * np.sin(2 * np.pi * 7 * t_of(n)))
    return mix((roar * 1.1 * u ** 1.1, 0), (hiss(n, 3000, 9000, 6041 + i) * 0.4 * u ** 2.1, 0), (embers(n, 30, 6042 + i) * u, 0))


def w6_big_roar(i):
    n = n_of(800)
    blast = noise(n, 6050 + i, 70, 2500) * (0.6 + 0.4 * np.sin(2 * np.pi * 13 * t_of(n)))
    growl = filt(np.tanh(2 * saw_up(n, 75, 50, False)), 'lowpass', 600)
    return mix(((blast + 0.5 * growl) * arch(n, 0.35, 0.9), 0), (embers(n, 40, 6051 + i), 0))


# World 7, the Facets: rings (a crystal's inharmonic partials, each with a slow beating twin), rubbed glass, shards
FACET = [1.0, 2.32, 4.25, 6.63]


def chime(n, f, taus, seed, beat=1.5):
    t = t_of(n)
    r = rng(seed)
    out = np.zeros(n)
    for k, (ratio, tau) in enumerate(zip(FACET, taus)):
        ph = r.uniform(0, 6.28)
        out += np.exp(-t * 1000 / tau) / (1 + k) * (np.sin(2 * np.pi * f * ratio * t + ph) + 0.5 * np.sin(2 * np.pi * (f * ratio + beat) * t + ph))
    return out.view(Snd)


def w7_idle(i):
    n = n_of(400)
    return chime(n, 1300 + 170 * i, [180, 120, 70, 40], 7000 + i) * np.minimum(1, t_of(n) / 0.004)


def w7_attack(i):
    zing = np.sin(2 * np.pi * np.cumsum(np.geomspace(2200 + 200 * i, 5200, n_of(90))) / SR) * decay(n_of(90), 25)
    return mix((chime(n_of(300), 2100 + 150 * i, [90, 60, 35, 20], 7010 + i), 0), (zing * 0.5, 0))


def w7_windup(i):
    n = n_of(560)
    u = np.linspace(0, 1, n)
    f = np.linspace(620 + 40 * i, 900 + 40 * i, n)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.6 * np.sin(2 * np.pi * np.cumsum(f * 1.003 + 2.5) / SR) + 0.3 * np.sin(2 * np.pi * np.cumsum(f * 2.32) / SR)
    return x * u ** 1.3 * np.minimum(1, (1 - u) / 0.05)


def w7_spit(i):
    n = n_of(320)
    return mix((chime(n, 2600 + 120 * i, [70, 45, 30, 20], 7020 + i), 0), (noise(n, 7021 + i, 2500, 9000) * arch(n, 0.5, 2.0) * 0.35, 0))


def w7_big_windup(i):
    n = n_of(950)
    u = np.linspace(0, 1, n)
    t = t_of(n)
    f = 200 + 20 * i
    bowl = sum((np.sin(2 * np.pi * f * q * t) + np.sin(2 * np.pi * (f * q + 3 + k) * t)) / (k + 1) for k, q in enumerate(FACET[:3]))
    return bowl * u ** 1.2 * np.minimum(1, (1 - u) / 0.04)


def w7_big_roar(i):
    n = n_of(1000)
    r = rng(7040 + i)
    shards = clicks(n, np.sort(r.uniform(0.02, 0.7, 14)), lambda k: chime(n_of(120), r.uniform(2500, 6000), [30, 20, 12, 8], 7042 + k) * r.uniform(0.2, 0.6))
    return mix((chime(n, 110 + 10 * i, [500, 350, 200, 120], 7041 + i, beat=0.8) * 1.2, 0), (shards, 0), (crack(i, 6, 1500, 9000, 7043), 0))


# World 8, the Overgrowth: a rustle (leaves: grains of bright noise), wood that creaks, whips and pods; its bots speak in a
# buzzer
def rustle(n, density, seed, lo=2000, hi=7000):
    r = rng(seed)
    g = np.zeros(n)
    t = 0
    while t < n:
        k = int(r.uniform(0.004, 0.02) * SR)
        seg = g[t:t + k]
        seg += r.uniform(0.2, 1.0) * np.hanning(k)[:len(seg)]
        t += int(SR / density * r.uniform(0.3, 1.7)) + 1
    return (noise(n, seed, lo, hi) * g).view(Snd)


def wood_creak(n, r0, r1, seed):
    return creak(n, r0, r1, [300, 750, 1600], [20, 12, 8], seed, 0.5)


def w8_idle(i):
    n = n_of(300)
    return rustle(n, 60, 8000 + i) * arch(n, 0.5, 0.8)


def w8_attack(i):
    n = n_of(240)
    whip = noise(n_of(140), 8010 + i, 800, 8000) * np.linspace(0.1, 1, n_of(140)) ** 3
    return mix((whip, 0), (crack(i, 4, 1500, 10000, 8011), n_of(130)), (rustle(n, 80, 8012 + i) * 0.4, 0))


def w8_windup(i):
    n = n_of(540)
    u = np.linspace(0, 1, n)
    return mix((rustle(n, 50 + 90 * i, 8020 + i) * 0.7 * u ** 1.1, 0), (wood_creak(n, 10, 45, 8021 + i) * 0.8 * u ** 1.1, 0))


def w8_spit(i):
    n = n_of(300)
    pod = np.tanh(2 * sweep(n_of(160), 260, 70, 5.0) * decay(n_of(160), 45, 1.0))
    return mix((pod, 0), (crack(i, 5, 300, 3000, 8030), 0), (rustle(n, 70, 8031 + i) * 0.5, n_of(20)))


def w8_big_windup(i):
    n = n_of(950)
    u = np.linspace(0, 1, n)
    return mix((rustle(n, 120, 8040 + i, 1500, 6500) * u * np.linspace(0.3, 1, n), 0), (wood_creak(n, 6, 30, 8041 + i) * 1.1 * np.linspace(0.3, 1, n), 0))


def w8_big_roar(i):
    n = n_of(850)
    r = rng(8050 + i)
    cracks = clicks(n, np.sort(r.uniform(0.0, 0.5, 6)), lambda k: crack(k, 5, 800, 7000, 8051 + k) * r.uniform(0.5, 1.0))
    thump = np.tanh(2 * sweep(n_of(300), 110, 40, 5.0) * decay(n_of(300), 90, 1.0))
    return mix((rustle(n, 160, 8052 + i, 1200, 6000) * arch(n, 0.3, 0.7), 0), (cracks, 0), (thump, 0))


def w8_bot_windup(i):
    n = n_of(620)
    u = np.linspace(0, 1, n)
    x = filt(signal.square(2 * np.pi * np.cumsum(np.geomspace(200, 420 + 20 * i, n)) / SR, 0.5), 'lowpass', 3000)
    return x * (signal.square(2 * np.pi * np.cumsum(6 + 10 * u) / SR, 0.6) * 0.5 + 0.5) * np.linspace(0.4, 1, n)


def w8_bot_buzz(i):
    n = n_of(520)
    t = t_of(n)
    f = 170 + 15 * i
    x = filt(signal.square(2 * np.pi * f * t, 0.5) * 0.6 + signal.square(2 * np.pi * f * 2.01 * t, 0.3) * 0.3, 'lowpass', 3500)
    return x * ends(n, 0.005, 0.04)


# World 9, the hive: hums (wings: a buzzing saw that wanders in pitch), dives, a swarm
def drone(n, f, seed, wob=0.025):
    r = rng(seed)
    t = t_of(n)
    ff = f * (1 + wob * np.sin(2 * np.pi * r.uniform(2.5, 5) * t + r.uniform(0, 6.28)))
    return filt(signal.sawtooth(2 * np.pi * np.cumsum(ff) / SR), 'bandpass', [f * 0.8, min(f * 14, 12000)]).view(Snd)


def w9_idle(i):
    n = n_of(320)
    return drone(n, 210 + 25 * i, 9000 + i) * arch(n, 0.5, 0.8)


def w9_attack(i):
    n = n_of(260)
    dive = filt(saw_up(n, 260, 520 + 30 * i), 'bandpass', [250, 6000]) * np.linspace(0.3, 1, n) ** 2 * np.minimum(1, (n / SR - t_of(n)) / 0.02)
    click = ring(n_of(40), [2400, 3700], [5, 3], 9010 + i) + noise(n_of(40), 9011 + i, 2000, 8000) * decay(n_of(40), 3)
    return mix((dive, 0), (click, n - n_of(40)))


def w9_windup(i):
    n = n_of(540)
    u = np.linspace(0, 1, n)
    return filt(saw_up(n, 150, 330 + 20 * i), 'bandpass', [140, 5000]) * u ** 1.2 * np.minimum(1, (1 - u) / 0.04)


def w9_spit(i):
    n = n_of(280)
    return mix((squelch(i, 1.2, 9020), 0), (drone(n, 260 + 20 * i, 9021 + i) * decay(n, 120, 5.0) * 0.6, 0))


def w9_big_windup(i):
    n = n_of(950)
    u = np.linspace(0, 1, n)
    swarm = sum(drone(n, f, 9030 + 7 * i + k) for k, f in enumerate((92, 118 + 4 * i, 141, 187)))
    return swarm * u ** 1.1 * np.minimum(1, (1 - u) / 0.04)


def w9_big_roar(i):
    n = n_of(800)
    swarm = sum(drone(n, f, 9040 + 7 * i + k, 0.05) for k, f in enumerate((70, 104, 133, 166, 221)))
    growl = filt(np.tanh(2.5 * saw_up(n, 80, 52, False)), 'lowpass', 700)
    return (swarm * 0.8 + growl * 0.6) * arch(n, 0.4, 0.8)


# World 10, Security: office tones (two-tone keypad beeps, a stapler, the PA's chime, an error buzz, the lift's bell and a
# servo, a klaxon)
def beep(ms, f1, f2=None):
    n = n_of(ms)
    t = t_of(n)
    return ((np.sin(2 * np.pi * f1 * t) + (np.sin(2 * np.pi * f2 * t) if f2 else 0)) * ends(n, 0.004, 0.008)).view(Snd)


KEYPAD = [(697, 1209), (770, 1336), (852, 1477), (941, 1633), (697, 1477), (852, 1209)]


def w10_idle(i):
    return mix((beep(70, *KEYPAD[i % 6]), 0), (beep(90, *KEYPAD[(i + 3) % 6]), n_of(95)))


def w10_attack(i):
    return mix((mech(i, 1700 + 100 * i, 8, 10010), 0), (crack(i, 4, 1500, 9000, 10011), n_of(2)), (body(i, 220, 110, 14) * 0.6, n_of(30)),
               (mech(i + 3, 900, 12, 10012), n_of(45)))


def w10_windup(i):
    notes = [(523.25, 659.25, 783.99), (587.33, 739.99, 880.0)][i % 2]
    return mix(*[(ring(n_of(420), [f, f * 2, f * 3.01], [220, 120, 60], 10020 + k), n_of(150 * k)) for k, f in enumerate(notes)])


def w10_spit(i):
    n = n_of(300)
    buzz = filt(signal.square(2 * np.pi * (155 + 10 * i) * t_of(n), 0.5), 'lowpass', 2500) * ends(n, 0.004, 0.02)
    return mix((beep(60, 1400 + 100 * i), 0), (buzz * 0.8, n_of(55)))


def w10_big_windup(i):
    n = n_of(950)
    u = np.linspace(0, 1, n)
    servo = filt(saw_up(n, 120, 480 + 20 * i), 'bandpass', [200, 2500]) * u ** 1.5 * 0.7 * np.minimum(1, (1 - u) / 0.05)
    return mix((ring(n_of(900), [880 + 30 * i, 1760, 2643], [600, 300, 150], 10030 + i), 0), (servo, 0))


def w10_big_roar(i):
    n = n_of(760)
    t = t_of(n)
    f = np.where((t * 4.0).astype(int) % 2 == 0, 440.0 + 20 * i, 554.0 + 25 * i)
    k = np.tanh(2.0 * (signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) * 0.6 + signal.square(2 * np.pi * np.cumsum(f * 0.5) / SR) * 0.3))
    return mix((filt(k, 'bandpass', [180, 4000]) * ends(n, 0.01, 0.06), 0), (mech(i, 420, 70, 10040) * 0.8, 0))


WORLD_VOICES = {
    2: (w2_idle, w2_attack, w2_windup, w2_spit, w2_big_windup, w2_big_roar),
    3: (w3_idle, w3_attack, w3_windup, w3_spit, w3_big_windup, w3_big_roar),
    4: (w4_idle, w4_attack, w4_windup, w4_spit, w4_big_windup, w4_big_roar),
    5: (w5_idle, w5_attack, w5_windup, w5_spit, w5_big_windup, w5_big_roar),
    6: (w6_idle, w6_attack, w6_windup, w6_spit, w6_big_windup, w6_big_roar),
    7: (w7_idle, w7_attack, w7_windup, w7_spit, w7_big_windup, w7_big_roar),
    8: (w8_idle, w8_attack, w8_windup, w8_spit, w8_big_windup, w8_big_roar),
    9: (w9_idle, w9_attack, w9_windup, w9_spit, w9_big_windup, w9_big_roar),
    10: (w10_idle, w10_attack, w10_windup, w10_spit, w10_big_windup, w10_big_roar),
}
for w, (f_idle, f_attack, f_windup, f_spit, f_bigw, f_bigr) in WORLD_VOICES.items():
    p = 'w%02d_' % w
    event(p + 'idle', 'fauna', [(variants(p + 'idle', 3, prompt(f_idle), peak_db=-12), -10, 0)], priority=1, gap_ms=400)
    event(p + 'attack', 'fauna', [(variants(p + 'attack', 3, prompt(f_attack), peak_db=-8), -8, 0)], priority=3, gap_ms=80)
    event(p + 'windup', 'fauna', [(variants(p + 'windup', 2, prompt(f_windup), peak_db=-7), -6, 0)], priority=6)
    event(p + 'spit', 'fauna', [(variants(p + 'spit', 2, prompt(f_spit), peak_db=-6), -5, 0)], priority=5)
    event(p + 'big_windup', 'fauna', [(variants(p + 'big_windup', 2, prompt(f_bigw), peak_db=-4), -2, 0)], priority=8, telegraph=True)
    event(p + 'big_roar', 'fauna', [(variants(p + 'big_roar', 2, prompt(f_bigr), peak_db=-4), 0, 0)], priority=8)
event('w08_bot_windup', 'fauna', [(variants('w08_bot_windup', 2, prompt(w8_bot_windup), peak_db=-5), -4, 0)], priority=8, telegraph=True,
      note="world 8's Riot Bots speak in a buzzer")
event('w08_bot_buzz', 'fauna', [(variants('w08_bot_buzz', 2, prompt(w8_bot_buzz), peak_db=-5), -3, 0)], priority=8)

# ------------------------------------------------------------------ the hazards (the arenas' own sounds)
def debris(n, count, seed, lo=1500, hi=8000):
    r = rng(seed)
    return clicks(n, np.sort(r.uniform(0.05, n / SR * 0.8, count)), lambda k: noise(n_of(12), seed + k, lo, hi) * decay(n_of(12), 2.5) * r.uniform(0.1, 0.4))


def thunder(i):
    n = n_of(2600)
    r = rng(11040 + i)
    roll = noise(n, 11041 + i, 30, 380) * np.exp(-t_of(n) / 1.0) * (0.6 + 0.4 * np.sin(2 * np.pi * 1.3 * t_of(n) + r.uniform(0, 6)))
    return mix((noise(n_of(80), 11042 + i, 800, 12000) * decay(n_of(80), 10) * 1.5, 0), (roll * 1.4, n_of(30)), (np.tanh(2 * sweep(n_of(700), 90, 30, 3.0) * decay(n_of(700), 220, 2.0)), n_of(20)))


def shatter(i, big=False):
    n = n_of(1300 if big else 700)
    r = rng(11060 + i)
    rings = clicks(n, np.sort(r.uniform(0, 0.25 if big else 0.12, 26 if big else 12)),
                   lambda k: ring(n_of(220), [r.uniform(2200, 7000), r.uniform(4000, 9000)], [40, 25], 11061 + k) * r.uniform(0.2, 0.7))
    return mix((crack(i, 10 if big else 6, 1500, 12000, 11062), 0), (rings, n_of(3)), (debris(n, 30 if big else 12, 11063 + i, 3000, 9000), n_of(40)))


def zap(i):
    n = n_of(220)
    imp = noise(n, 11080 + i, 2000, 12000) * decay(n, 30, 0.5)
    comb = signal.lfilter([1], np.r_[1, np.zeros(int(SR / 1600) - 1), -0.7], imp)
    return mix((comb, 0), (np.sin(2 * np.pi * np.cumsum(np.geomspace(4200, 900, n_of(120))) / SR) * decay(n_of(120), 40) * 0.5, 0))


event('hz_crusher', 'big', [([save('hz_crusher', mix((body(0, 90, 32, 140, 3.0), 0), (mech(0, 260, 120, 11000) * 1.3, 0),
                                                     (noise(n_of(500), 11001, 1500, 8000) * np.linspace(1, 0, n_of(500)) ** 2 * 0.5, n_of(60))), peak_db=-4)], -2, 0)],
      priority=9, note='a press comes down: the slam, its ring, the hydraulics letting go')
event('hz_vent', 'big', [(variants('hz_vent', 2, lambda i: mix((noise(n_of(900), 11010 + i, 300, 9000) * arch(n_of(900), 0.25, 1.2), 0),
                                                               (noise(n_of(200), 11012 + i, 60, 600) * decay(n_of(200), 50, 2.0) * 1.2, 0)), peak_db=-5), -4, 0)], priority=8)
event('hz_crash', 'big', [(variants('hz_crash', 2, lambda i: mix((boom(i, 1, 11020) * 0.6, 0), (mech(i, 330, 90, 11021), 0),
                                                                 (debris(n_of(900), 18, 11022 + i), n_of(30))), peak_db=-4), -2, 0)],
      priority=9, note='a prop or a sign comes down')
event('hz_ice_crack', 'impact', [(variants('hz_ice_crack', 3, lambda i: mix((unit(creak(n_of(260), 40, 140, [1100, 2600, 4800], [8, 5, 3], 11030 + i)) * 0.8, 0),
                                                                            (noise(n_of(30), 11033 + i, 2000, 12000) * decay(n_of(30), 3), n_of(200))), peak_db=-6), -4, 0)], priority=6, gap_ms=60)
event('hz_ice_break', 'big', [([save('hz_ice_break', mix((shatter(0), 0), (noise(n_of(800), 11035, 200, 5000) * decay(n_of(800), 160, 6.0) * 0.9, n_of(40)),
                                                         (bubbles(n_of(800), 14, 250, 900, 11036), n_of(120))), peak_db=-4)], -2, 0)], priority=9)
event('hz_thunder', 'big', [(variants('hz_thunder', 2, thunder, peak_db=-4), 0, 0)], priority=9)
event('hz_splash', 'impact', [(variants('hz_splash', 2, lambda i: mix((noise(n_of(500), 11050 + i, 300, 6000) * decay(n_of(500), 90, 4.0), 0),
                                                                     (bubbles(n_of(500), 10, 300, 1200, 11052 + i), n_of(60))), peak_db=-5), -4, 0)], priority=7)
event('hz_glint', 'impact', [(variants('hz_glint', 3, lambda i: chime(n_of(250), 3000 + 400 * i, [60, 40, 25, 15], 11055 + i) * np.minimum(1, t_of(n_of(250)) / 0.002),
                                       peak_db=-10), -10, 0)], priority=2, gap_ms=60)
event('hz_shatter', 'big', [(variants('hz_shatter', 2, lambda i: shatter(i, True), peak_db=-4), -1, 0)], priority=9)
event('hz_sparks', 'impact', [(variants('hz_sparks', 2, lambda i: mix((clicks(n_of(600), np.sort(rng(11070 + i).uniform(0, 0.5, 22)),
                                                                              lambda k: noise(n_of(6), 11071 + k, 2500, 11000) * decay(n_of(6), 1.0)), 0),
                                                                       (filt(signal.square(2 * np.pi * 100 * t_of(n_of(600)), 0.5), 'bandpass', [200, 3000]) * decay(n_of(600), 200, 2.0) * 0.3, 0)),
                                       peak_db=-6), -5, 0)], priority=6)
event('hz_laser_warn', 'fauna', [([save('hz_laser_warn', (filt(saw_up(n_of(650), 90, 360), 'bandpass', [150, 3000]) + 0.4 * np.sin(2 * np.pi * np.cumsum(np.geomspace(800, 2200, n_of(650))) / SR))
                                       * np.linspace(0.15, 1, n_of(650)) ** 1.5 * (0.7 + 0.3 * signal.square(2 * np.pi * 24 * t_of(n_of(650)))), peak_db=-6)], -4, 0)],
      priority=10, telegraph=True, note='a laser grid flickers before it comes on')
event('hz_laser_hit', 'impact', [(variants('hz_laser_hit', 3, zap, peak_db=-6), -4, 0)], priority=7, gap_ms=60)
event('hz_turret', 'impact', [(variants('hz_turret', 3, lambda i: mix((np.sin(2 * np.pi * np.cumsum(np.geomspace(2400 + 150 * i, 700, n_of(110))) / SR) * decay(n_of(110), 30), 0),
                                                                     (crack(i, 3, 2000, 9000, 11090), 0)), peak_db=-8), -8, 0)], priority=4, gap_ms=70)
event('hz_turret_ours', 'impact', [([save('hz_turret_ours', mix((mech(0, 700, 30, 11095), 0), (beep(80, 880), n_of(60)), (beep(110, 1318.5), n_of(150))), peak_db=-6)], -4, 0)],
      priority=8, note='a turret turned to the squad: its chirp goes up')
event('hz_turret_theirs', 'impact', [([save('hz_turret_theirs', mix((mech(1, 700, 30, 11096), 0), (beep(80, 1318.5), n_of(60)), (beep(110, 880), n_of(150))), peak_db=-6)], -4, 0)],
      priority=8, note='back to security: down')
event('hz_air', 'big', [([save('hz_air', prompt(lambda i: noise(n_of(1800), 11100, 80, 2500) * np.minimum(1, t_of(n_of(1800)) / 0.03) * np.exp(-t_of(n_of(1800)) / 0.7)
                               * (0.75 + 0.25 * np.sin(2 * np.pi * 3 * t_of(n_of(1800)))))(0), peak_db=-5)], -3, 0)], priority=8, note='a pane out: the rush of air past it')
event('hz_seal', 'impact', [([save('hz_seal', mix((noise(n_of(500), 11110, 2000, 9000) * np.linspace(1, 0, n_of(500)) ** 1.5 * 0.6, 0), (body(0, 160, 70, 40, 2.0), n_of(380))), peak_db=-6)], -4, 0)],
      priority=7)
event('hz_tear', 'impact', [(variants('hz_tear', 2, lambda i: mix((squelch(i, 2.0, 11120), 0), (noise(n_of(260), 11121 + i, 600, 5000) * (0.5 + 0.5 * signal.square(2 * np.pi * 70 * t_of(n_of(260))))
                                                                                                      * decay(n_of(260), 70), n_of(20))), peak_db=-5), -3, 0)], priority=7)
event('hz_gust', 'impact', [([save('hz_gust', prompt(lambda i: noise(n_of(1300), 11130, 300, 5000) * arch(n_of(1300), 0.6, 1.0) * (0.7 + 0.3 * np.sin(2 * np.pi * 5 * t_of(n_of(1300)))))(0), peak_db=-6)], -4, 0)],
      priority=7, note='sand on the wind, before the gust')
event('hz_thump', 'impact', [(variants('hz_thump', 3, lambda i: mix((body(i, 120, 45, 70, 2.5), 0), (squelch(i, 1.6, 11140) * 0.6, n_of(5))), peak_db=-5), -3, 0)], priority=6, gap_ms=120)
event('hz_egg', 'impact', [(variants('hz_egg', 2, lambda i: mix((body(i, 140, 60, 40, 2.0), 0), (squelch(i, 1.4, 11150), n_of(8))), peak_db=-5), -3, 0)], priority=6)


# ------------------------------------------------------------------ pack S14: feedback (2026-11-30, Opus as the planner)
# The owner, after the visual feedback pass: "Need sounds yes and VFX to ones that make sense". The events that had no sound:
# a swap, the gadget and a dash charge back, the heavy run dry, a vent, a throw and the grenade's landing, ink, the Bubble
# bursting, a health pack's own (it borrowed the interface's confirm), a drop, the mission's moments (a mark in and down, a
# gate passed and open, a lamp lit, a wave clear, the pod coming, a boss), an elite arriving, a weak point open, the
# multiplier losing a step, a hero bled out or extracted, low health, shots into walls. Good news stays in E minor with the
# quadrant chord and the stings; warnings are tones a tritone or a fourth apart; machines are mech and noise.
def slide(n, lo, hi, seed, shape=0.5):
    """noise in a band that swells and dies away (a draw, a whoosh, a spray)"""
    return noise(n, seed, lo, hi) * np.sin(np.pi * np.linspace(0, 1, n) ** shape) ** 2


def horn(ms, f, hold=0.6):
    """a brass-like note: four harmonics through a soft clip, 25 ms in, held, then down"""
    n = n_of(ms)
    t = t_of(n)
    x = sum(a * np.sin(2 * np.pi * f * k * t) for k, a in ((1, 1.0), (2, 0.5), (3, 0.3), (4, 0.15)))
    env = np.minimum(1, t / 0.025 + 0.05) * np.clip((n / SR - t) / (ms / 1000 * (1 - hold)), 0, 1)
    return (np.tanh(1.8 * x) * env).view(Snd)


def radio(x):
    return np.tanh(2.0 * filt(x, 'bandpass', [350, 3000]))


event('weapon_swap', 'gun', [(variants('weapon_swap', 2, lambda i: mix((mech(i, 1700, 10, 14000), 0), (slide(n_of(110), 1500, 7000, 14001 + i), n_of(5)),
                                                                        (mech(i + 2, 2300, 8, 14002), n_of(105)), (body(i, 190, 110, 12, 1.4) * 0.5, n_of(105))), peak_db=-7), -6, 0)],
      priority=5, note='a holster and a draw: a latch, the slide, the other latch')
event('gadget_ready', 'interface', [([save('gadget_ready', mix((mech(0, 1250, 10, 14010) * 0.7, 0), (arp([B * 2, E * 4], 50, 55) * 0.6, n_of(15))), peak_db=-10)], -12, 0)],
      priority=6, note='the gadget back: a latch and two quick notes up, quiet (every few seconds)')
event('dash_ready', 'interface', [([save('dash_ready', ring(n_of(90), [B * 4, B * 6], [14, 8], 3) + crack(0, 1.0, 4000, 11000, 14020)[:n_of(90)] * 0.3, peak_db=-12)], -16, 0)],
      priority=4, note='a dash charge back: a servo tick')
event('heavy_empty', 'gun', [([save('heavy_empty', mix((mech(0, 950, 7, 14030), 0), (mech(1, 760, 9, 14031), n_of(75)), (body(0, 150, 95, 22, 1.2) * 0.35, n_of(75)),
                                                      (ring(n_of(260), [220, 410], [45, 28], 2) * 0.35, n_of(80))), peak_db=-7)], -5, 0)],
      priority=8, note='the heavy run dry: click, clack, a hollow tunk')
event('gate_open', 'big', [([save('gate_open', mix((body(0, 110, 50, 60, 2.2), 0), (mech(0, 420, 40, 14040) * 0.8, 0), (horn(260, B) * 0.5, n_of(60)),
                                                  (horn(260, E * 2) * 0.5, n_of(150)), (horn(700, G * 2) * 0.55, n_of(240))), peak_db=-5)], -4, 0)],
      priority=8, note='RUSH: the gate unlatches, three brass notes up')
event('gate_pass', 'big', [([save('gate_pass', mix((arp([E * 2, B * 2], 70, 100), 0), (slide(n_of(300), 800, 6000, 14050, 0.4) * 0.3, 0)), peak_db=-7)], -6, 0)],
      priority=7, note='RUSH: a gate passed')
_n = n_of(900)
_hum = filt(signal.square(2 * np.pi * 100 * t_of(_n), 0.5), 'bandpass', [180, 2400]) * np.minimum(1, t_of(_n) / 0.25) * np.exp(-np.maximum(0, t_of(_n) - 0.25) / 0.45)
_flick = clicks(_n, [0.06, 0.11, 0.19], lambda k: noise(n_of(10), 14070 + k, 2000, 9000) * decay(n_of(10), 2.0) * 0.5)
event('lamp_on', 'impact', [([save('lamp_on', mix((body(0, 130, 60, 45, 2.0), 0), (mech(0, 520, 25, 14071) * 0.9, 0), (_hum * 0.45, n_of(40)), (_flick, 0)), peak_db=-5)], -4, 0)],
      priority=8, note='BLACKOUT: a lamp lit: the breaker, the lamp flickering on, its hum')
_wc = sum(ring(n_of(1500), [f, f * 2, f * 3], [700, 380, 200], j + 20) for j, f in enumerate((E, B, E * 2, G * 2)))
event('wave_clear', 'big', [([save('wave_clear', _wc * np.minimum(1, t_of(n_of(1500)) / 0.012 + 0.2), peak_db=-7)], -6, 0)],
      priority=7, note='a wave cleared: the open chord, rung soft')
_n = n_of(2400)
_t = t_of(_n)
_brass = np.tanh(2.5 * (signal.sawtooth(2 * np.pi * 41.2 * _t) + 0.8 * signal.sawtooth(2 * np.pi * 61.74 * _t + 1.0) + 0.5 * signal.sawtooth(2 * np.pi * 82.4 * _t + 2.0)))
_brass = filt(_brass, 'lowpass', 900) * np.minimum(1, _t / 0.04 + 0.05) * np.exp(-_t / 0.9)
event('boss_arrive', 'big', [([save('boss_arrive', mix((_brass, 0), (noise(_n, 14090, 30, 180) * np.exp(-_t / 1.2) * 1.2, 0), (slide(n_of(700), 1800, 6000, 14091, 0.3) * 0.18, n_of(120)),
                                                      (np.tanh(2 * sweep(n_of(900), 80, 30, 2.5) * decay(n_of(900), 400, 5.0)), 0)), peak_db=-4)], -2, 0)],
      priority=10, note='a boss comes: low brass on E and B an octave down, the floor rumbling, metal scraping')
event('mark_arrive', 'big', [([save('mark_arrive', mix((ring(n_of(600), [E * 4, E * 8], [150, 60], 1), 0), (ring(n_of(600), [B * 4, B * 8], [180, 70], 2) * 0.8, n_of(140)),
                                                      (crack(0, 1.0, 3000, 9000, 14100) * 0.4, 0)), peak_db=-8)], -6, 0)],
      priority=7, note='HUNT: a mark comes in: two pings')
event('mark_down', 'big', [([save('mark_down', arp([E * 2, G * 2, B * 2, E * 4], 55, 130), peak_db=-6)], -5, 0)], priority=8, note='HUNT: a mark down, NEST: a nest')
_pw = mix(*[(beep(110, 880 if k % 2 == 0 else 622.25), n_of(130 * k)) for k in range(6)])
event('pod_warn', 'big', [([save('pod_warn', radio(_pw + noise(len(_pw), 14120, 1000, 4000) * 0.08), peak_db=-6)], -8, 0)],
      priority=9, note='the pod is on its way: the radio, three times two notes a tritone apart')
event('pickup_drop', 'impact', [(variants('pickup_drop', 3, lambda i: ring(n_of(220), [B * 4 * (1 + 0.03 * i), B * 6, E * 8], [40, 25, 12], i) * 0.6
                                          + body(i, 200, 120, 18, 1.2)[:n_of(220)] * 0.4, peak_db=-10), -10, 0)], priority=4, gap_ms=60,
      note='health, ammunition or a power-up dropped: a small bright ding as it lands')
event('health_pack', 'impact', [([save('health_pack', mix((slide(n_of(160), 2500, 9000, 14130, 0.4) * 0.5, 0), (arp([G, B], 70, 120) * 0.9, n_of(20)),
                                                          (body(0, 180, 120, 20, 1.2) * 0.3, 0)), peak_db=-6)], -5, 0)],
      priority=7, note='a health pack: a spray and two warm notes up')
event('hero_out', 'big', [([save('hero_out', sweep(n_of(1400), 520, 70, 1.5) * np.linspace(1, 0, n_of(1400)) ** 1.2 * 0.8
                                 + noise(n_of(1400), 14150, 800, 5000) * np.linspace(0.6, 0, n_of(1400)) * 0.2, peak_db=-6)], -4, 0)],
      priority=9, note='a hero bled out: a long fall into static')
_n = n_of(850)
event('hero_extract', 'big', [([save('hero_extract', mix((np.sin(2 * np.pi * np.cumsum(np.geomspace(220, 1760, _n)) / SR) * arch(_n, 0.3, 1.0) * 0.6, 0),
                                                        (slide(_n, 2000, 10000, 14160, 0.3) * 0.35, 0), (ring(n_of(500), [E * 4, B * 4], [160, 90], 5) * 0.4, n_of(600))), peak_db=-6)], -5, 0)],
      priority=7, note='a hero into the pod: up and away')
event('bubble_pop', 'impact', [(variants('bubble_pop', 2, lambda i: mix((crack(i, 1.5, 2500, 11000, 14170), 0), (ring(n_of(240), [1760 + 120 * i, 2637, 3951], [45, 30, 18], i), 0),
                                                                        (sweep(n_of(150), 1400, 500, 5.0) * decay(n_of(150), 40) * 0.4, n_of(5))), peak_db=-6), -5, 0)],
      priority=7, note='a bubble burst (the Bubble power-up spent, a Shielded enemy\'s broken): glass and a pop')
event('ink_splat', 'impact', [(variants('ink_splat', 2, lambda i: mix((squelch(i, 1.4, 14180), 0), (noise(n_of(200), 14181 + i, 200, 2500) * decay(n_of(200), 35), 0)), peak_db=-5), -3, 0)],
      priority=8, note='an Inker\'s glob on a hero')
_n = n_of(700)
event('gun_vent', 'gun', [([save('gun_vent', mix((mech(0, 1900, 6, 14190), 0), (noise(_n, 14191, 1500, 10000) * arch(_n, 0.15, 1.2) * (0.85 + 0.15 * np.sin(2 * np.pi * 37 * t_of(_n))), n_of(10))),
                                peak_db=-6)], -5, 0)], priority=7, note='a burner overheated: the valve, steam')
event('elite_arrive', 'fauna', [([save('elite_arrive', mix((body(0, 120, 45, 70, 2.4), 0), (ring(n_of(900), [622.25, 932.33, 1244.5, 1864.66], [300, 220, 150, 90], 7) * 0.7, n_of(10)),
                                                          (slide(n_of(300), 3000, 9000, 14200, 0.2) * 0.3, 0)), peak_db=-5)], -4, 0)],
      priority=8, note='an elite comes: a thud and a metal ring a tritone off the key')
event('weak_open', 'big', [([save('weak_open', mix((arp([B * 2, E * 4, B * 4], 45, 140), 0), (slide(n_of(500), 4000, 11000, 14210, 0.3) * 0.25, 0)), peak_db=-6)], -4, 0)],
      priority=9, note='a weak point open (a boss stuck, a Geode open): shoot it now')
event('mult_down', 'interface', [([save('mult_down', mix((beep(70, B * 2), 0), (beep(90, Fs * 2), n_of(80))) * 0.8, peak_db=-11)], -10, 0)],
      priority=5, note='the pay multiplier loses a step: two notes down a fourth')
event('heartbeat', 'interface', [([save('heartbeat', mix((filt(body(0, 62, 38, 45, 2.2), 'lowpass', 300), 0), (filt(body(1, 55, 34, 40, 2.0), 'lowpass', 300) * 0.75, n_of(190))),
                                  peak_db=-6)], -8, 0)], priority=6, note='low health: lub-dub, once a second while it lasts')
event('hit_wall', 'impact', [(variants('hit_wall', 3, lambda i: crack(i, 2.5, 700, 6000, 14240) * 0.8 + noise(n_of(80), 14245 + i, 150, 1500) * decay(n_of(80), 12) * 0.6
                                       + ring(n_of(80), [2800 + 450 * i, 4100], [12, 7], i) * 0.25, peak_db=-10), -14, 0)], priority=2, gap_ms=40,
      note='your shot into a wall: dust and a tick')
event('gadget_throw', 'impact', [([save('gadget_throw', mix((mech(0, 2700, 5, 14250) * 0.8, 0), (slide(n_of(220), 700, 5000, 14251, 0.5) * 0.8, n_of(25))), peak_db=-7)], -7, 0)],
      priority=5, note='a grenade thrown: the pin, the whoosh')
event('grenade_clink', 'impact', [(variants('grenade_clink', 3, lambda i: ring(n_of(160), [1850 + 210 * i, 3080 + 150 * i, 4620], [28, 16, 9], i) * 0.8
                                            + body(i, 260, 160, 10, 1.2)[:n_of(160)] * 0.3 + crack(i, 1.0, 3000, 10000, 14260)[:n_of(160)] * 0.4, peak_db=-9), -8, 0)],
      priority=5, gap_ms=60, note='a grenade comes to rest')


# ------------------------------------------------------------------ checks on whole events, and the table
def composite(name):
    parts = []
    for lay in EVENTS[name]['layers']:
        x = FILES[lay['files'][0][:-4]] * 10 ** (lay['gainDb'] / 20)
        parts.append((x, n_of(lay['delayMs'])))
    return mix(*parts)


for name in ('gun_timecard', 'gun_shredder'):
    x = composite(name)[:n_of(200)]
    crest = 20 * np.log10(np.abs(x).max() / np.sqrt(np.mean(x ** 2)))
    spec = np.abs(np.fft.rfft(x)) ** 2
    low = spec[np.fft.rfftfreq(len(x), 1 / SR) < 200].sum() / spec.sum()
    print('SHOT %s: crest %.1f dB, energy under 200 Hz %.0f%%' % (name, crest, low * 100))
    if crest < 12:
        FAILS.append('%s: crest factor %.1f dB' % (name, crest))
    if low < 0.25:
        FAILS.append('%s: only %.0f%% of its energy is under 200 Hz' % (name, low * 100))
few = [n for n, e in EVENTS.items() if e['minGapMs'] and e['minGapMs'] < 500 and not e.get('loop') and max(len(l['files']) for l in e['layers']) < 3 and e['bus'] in ('impact', 'gun')]
for n in few:
    FAILS.append('%s: heard often but has fewer than three variations' % n)
json.dump(dict(_schema='An event is layers played together; each layer picks one of its files in rotation with a random pitch (a ratio) and level (dB) in the ranges, '
                       'after delayMs. bus: gun (the own-gun bus for the local seat, squad-guns for others), impact, fauna, big, interface. priority 0..10: when voices run out '
                       'the lowest goes first; telegraph events are never ducked or dropped. minGapMs: the least time between two starts of the event. loop: the file repeats seamlessly '
                       'until its stop event. Files are assets/audio/<name>, 16-bit mono, 32 kHz.',
               _status='Pack S1: built to numbers, unheard. The owner judges them at P2 and P6.',
               sampleRate=SR, buses=dict(own_gun=-18, squad_guns=-26, impact=-24, fauna=-22, big=-20, music=-24, interface=-20), events=EVENTS),
          open(os.path.join(ROOT, 'design', 'audio.json'), 'w'), indent=1)
total = sum(len(x) for x in FILES.values())
print('SFX wrote %d files, %d events, %.1f s, %.1f MB' % (len(FILES), len(EVENTS), total / SR, total * 2 / 1e6))
for f in FAILS:
    print('FAIL', f)
sys.exit(1 if FAILS else 0)
