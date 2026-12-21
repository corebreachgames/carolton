"""A quiet two-verse arrangement of the traditional carol Silent Night.

Render from the repository root with Blender's bundled Python and NumPy.
All instruments are synthesized here. Times in the score are quarter notes.
"""
from pathlib import Path
import wave

import numpy as np

RATE = 24000
BEAT = 60 / 68
BARS = 64
FRAMES = round(BARS * 3 * BEAT * RATE)
mix = np.zeros((FRAMES, 2), dtype=np.float32)
rng = np.random.default_rng(2512)


def note(at, pitch, length, gain, voice='piano', pan=0):
    # Score in C, played a tone lower. Slightly staggered hands and tuning.
    start = round((at * BEAT + rng.uniform(-.014, .014)) * RATE)
    hz = 440 * 2 ** ((pitch - 2 - 69 + rng.uniform(-.017, .017)) / 12)
    hold = length * BEAT
    t = np.arange(round((hold + 2.35) * RATE)) / RATE
    phase = 2 * np.pi * hz * t
    s = np.zeros_like(t)
    if voice == 'strings':
        env = (1 - np.exp(-t * 3.3))**2
        phase += .061 * np.sin(2 * np.pi * 4.73 * t)
        for tune in (.9971, 1.0014, 1.0033):
            for n, amp in enumerate([.49, .18, .079, .038, .015], 1):
                s += amp * np.sin(phase * tune * n + rng.uniform(-3, 3))
    elif voice == 'celesta':
        env = (1 - np.exp(-t * 48))**2
        for partial, amp, decay in [(1, 1, 1.46), (2.002, .21, 2.75),
                                    (3.96, .072, 4.2), (5.41, .034, 6)]:
            s += amp * np.sin(phase * partial) * np.exp(-decay * t)
    else:
        env = (1 - np.exp(-t * 69))**2
        for n, amp in enumerate([1, .42, .18, .092, .037, .014], 1):
            p = phase * n * np.sqrt(1 + .00012 * n*n)
            unison = .62 * np.sin(p) + .38 * np.sin(p * 1.00093)
            decay = .55 + .00069 * hz + (n-1)*.49
            s += amp * unison * np.exp(-decay * t)
    release = 2.8 if voice == 'strings' else 4.6
    env *= np.exp(-release * np.maximum(t-hold, 0))
    env *= np.clip((t[-1] - t) * 18, 0, 1)
    s *= env * gain * rng.uniform(.93, 1.07)
    stereo = s[:, None] * np.sqrt([1-pan, 1+pan])
    start %= FRAMES
    count = min(len(t), FRAMES-start)
    mix[start:start+count] += stereo[:count]
    # Carry the last chord's natural decay through the repeat.
    mix[:len(t)-count] += stereo[count:]


# Bass and a close voicing for each bar, with a few passing inversions.
chords = {
    'C': (48, 55, 60, 64), 'CE': (40, 55, 60, 64), 'CG': (43, 55, 60, 64),
    'F': (41, 53, 57, 60), 'FA': (45, 53, 60, 65), 'F6': (41, 57, 60, 62),
    'G': (43, 55, 59, 62), 'G7': (43, 53, 59, 62), 'Gs': (43, 55, 60, 62),
    'Am': (45, 52, 57, 60), 'Em': (40, 55, 59, 64), 'Dm': (38, 53, 57, 62),
    'Bm7b5': (47, 53, 57, 62),
}
first = 'C C CE C G G7 C CE F FA C C F F6 CE Am G G7 C CE CG G7 C C'.split()
second = 'C CE Am C G G7 C CE F Dm CE Am F F6 CE C G Bm7b5 Am CE CG G7 C C'.split()
lead = [(67,1.5), (69,.5), (67,1), (64,3)]
answer = [(69,2), (69,1), (72,1.5), (71,.5), (69,1)]
melody = (lead*2 + [(74,2), (74,1), (71,3), (72,2), (72,1), (67,3)]
          + (answer+lead)*2
          + [(74,2), (74,1), (77,1.5), (74,.5), (71,1), (72,3), (76,3),
             (72,1.5), (67,.5), (64,1), (67,1.5), (65,.5), (62,1), (60,6)])
assert sum(d for _, d in melody) == 72

def accompany(bar, progression, variation=False):
    for i, chord in enumerate(progression):
        beat = (bar+i)*3
        bass, low, mid, high = chords[chord]
        note(beat, bass, 2.7, .39, pan=-.26)
        order = (low, mid, high, mid) if variation else (low, high, mid, high)
        for j, key in enumerate(order):
            if j == 3 and (i % 4 == 3 or not variation):
                continue
            note(beat + (.54, 1, 1.99, 2.48)[j], key, 1.37,
                 (.19, .237, .18, .126)[j], pan=-.14)
        if i % 2 == 0 or variation:
            for key, side in [(low, -.48), (mid, .46)]:
                note(beat+.02, key, 2.66, .14, 'strings', side)

for bar, progression in [(4, first), (36, second)]:
    variation = bar == 36
    accompany(bar, progression, variation)
    beat = 0
    for pitch, duration in melody:
        accent = 1 if beat % 3 == 0 else .83
        note(bar*3+beat, pitch, duration*.94, .59*accent, pan=.128)
        if (variation and beat % 6 == 0) or beat in (9, 21, 33, 45, 57, 66):
            note(bar*3+beat+.042, pitch+12, 1.8, .095, 'celesta', .39)
        beat += duration

# A short pickup, an eight-bar interlude and a turnaround.
for bar, changes, tune in [
    (0, 'C Am F Gs', [72, 67, 64, 69, 64, 60, 65, 69, 72, 67, 62, 59]),
    (28, 'Am Em F CE Dm Am F6 G7', [69, 72, 76, 71, 67, 64, 69, 65, 60, 64, 67, 72,
                                   74, 69, 65, 72, 69, 64, 65, 69, 74, 71, 67, 62]),
    (60, 'FA CE Gs G7', [69, 72, 65, 67, 64, 60, 62, 67, 72, 71, 67, 62])
]:
    accompany(bar, changes.split())
    for j, key in enumerate(tune):
        note(bar*3+j, key, 1.42, .354 if j%3 == 0 else .208, pan=.14)
        if j%6 == 0:
            note(bar*3+j, key+12, 2, .087, 'celesta', .32)

# Diffuse stereo reflections with circular delays at the loop boundary.
wet = mix.copy()
for delay in [.037, .051, .079, .113, .157, .229, .317, .433]:
    wet += np.roll(wet[:, ::-1], round(delay*RATE), axis=0) * (.44 - .46*delay)
mix = .78*mix + .22*wet
mix *= .84 / np.max(np.abs(mix))
print(f'{FRAMES/RATE:.1f}s, RMS {10*np.log10(np.mean(mix**2)):.1f} dBFS')
path = Path(__file__).resolve().parents[1] / 'game' / 'carol.wav'
with wave.open(str(path), 'wb') as out:
    out.setparams((2, 2, RATE, FRAMES, 'NONE', ''))
    out.writeframes((mix * 32767).round().astype('<i2').tobytes())
