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
               sampleRate=SR, buses=dict(own_gun=-18, squad_guns=-26, impact=-24, fauna=-22, big=-8, music=-24, interface=-20), events=EVENTS),
          open(os.path.join(ROOT, 'design', 'audio.json'), 'w'), indent=1)
total = sum(len(x) for x in FILES.values())
print('SFX wrote %d files, %d events, %.1f s, %.1f MB' % (len(FILES), len(EVENTS), total / SR, total * 2 / 1e6))
for f in FAILS:
    print('FAIL', f)
sys.exit(1 if FAILS else 0)
