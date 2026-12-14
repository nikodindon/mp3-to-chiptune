"""Stereo harmonic tracking, with optional isolated instrument inputs."""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

RATE = 16000
HOP = 320
FPS = RATE/HOP


def windows(x, size, hop):
    return np.lib.stride_tricks.sliding_window_view(np.pad(x, size//2), size)[::hop]


def rhythm(x):
    frames = windows(x, 512, 160)
    bands = []
    for i in range(0, len(frames), 512):
        spec = abs(np.fft.rfft(frames[i:i+512]*np.hanning(512)))
        bands.append(np.log1p(spec))
    s = np.vstack(bands)
    flux = np.maximum(0, np.diff(s, axis=0, prepend=s[:1]))
    a = flux.sum(1)
    a -= a.mean()
    c = np.fft.irfft(abs(np.fft.rfft(a, 2*len(a)))**2)
    bpm = 120.
    if len(a) >= 300 and c[0] > 1e-8:
        # Reward a pulse that continues through several bars.
        b = np.arange(75, 181, .05)
        lags = np.arange(min(len(a), 2000))
        votes = sum(np.interp(i*6000/b, lags, c[lags], right=0) for i in range(1, 17))
        bpm = round(float(b[votes.argmax()]), 2)
    return bpm, flux


def hits(flux):
    bands = np.stack([flux[:, 1:5].mean(1), flux[:, 5:32].mean(1),
                      flux[:, 112:].mean(1)], axis=1)
    bands[1:] += bands[:-1].copy()
    bands[0] = 0
    z = bands / np.maximum(.001, np.percentile(bands, 98, axis=0))
    strength = z.max(1)
    candidates = np.where((strength > .84) & (strength >= np.roll(strength, 1))
                          & (strength > np.roll(strength, -1)))[0]
    accepted = []
    blocked = np.zeros(len(z), bool)
    for i in candidates[np.argsort(-strength[candidates])]:
        if blocked[i]:
            continue
        low, mid, high = z[i]
        pitch = 36 if low > max(.73, high*.75) else 38 if mid > .72 else 42
        accepted.append((int(i), pitch))
        blocked[max(0, i-8):i+9] = True
    return sorted(accepted)


def harmonic_bank(lo, hi, harmonics):
    # Three tuning candidates per note to accommodate bends and vibrato.
    notes = np.arange(lo, hi)[:, None]+np.array([-.31, 0, .31])
    hz = 440*2**((notes-69)/12)
    return np.rint(hz[..., None]*np.arange(1, harmonics+1)*4096/RATE).astype(int)


LEAD = harmonic_bank(50, 84, 7)
BASS = harmonic_bank(28, 53, 4)
GUITAR = harmonic_bank(40, 77, 3)


def evidence(s, bank):
    h = np.sqrt(s[:, bank])
    # Require support near the fundamental. Penalize subharmonic guesses.
    if bank is LEAD:
        # Reduce bass bleed and prefer several aligned vocal overtones.
        h *= np.clip(bank/90, .22, 1.3)
        score = h[..., 0]+h[..., 1]+.9*h[..., 2]+.7*h[..., 3:].sum(-1)
        score += .8*np.minimum(h[..., 1], h[..., 2])
        return score.max(-1)
    total = h[..., 0]*1.4+h[..., 1]*.85+h[..., 2]*.7
    total += .55*h[..., 3:].sum(-1)
    total *= .52+.48*np.minimum(1, (h[..., 0]+h[..., 1])/(h.max(-1)+1e-6))
    return total.max(-1)


def analyze_bands(center, side, isolated=None):
    sources = isolated if isolated is not None else (center, side)
    frames = [windows(x, 2048, HOP) for x in sources]
    w = np.hanning(2048)
    chunks = []
    for i in range(0, len(frames[0]), 128):
        spectra = [abs(np.fft.rfft(f[i:i+128]*w, 4096)) for f in frames]
        if isolated is None:
            mid, wide = spectra
            # Suppress wide double-tracked guitars in the centered vocal.
            vocal = mid*(mid/(mid+2.5*wide+1e-6))**2
            guitar = wide
            bass = mid
        else:
            vocal, bass, guitar = spectra
        chunks.append((evidence(vocal, LEAD), evidence(bass, BASS),
                       evidence(guitar, GUITAR)))
    return [np.vstack(part) for part in zip(*chunks)]


def follow(scores, low, penalty, rest):
    """Viterbi path over MIDI pitches and one explicit rest state."""
    peak = scores.max(1)
    ref = max(1e-5, np.percentile(peak, 95))
    strength = np.minimum(1, peak/(.4*ref))
    centered = scores-np.median(scores, axis=1, keepdims=True)
    reward = centered/(peak[:, None]+1e-6)*strength[:, None]
    reward = np.column_stack((reward, rest+.16*(1-strength)))
    count = reward.shape[1]
    d = abs(np.arange(count)[:, None]-np.arange(count))
    cost = penalty*((d > 0)*.74+np.minimum(d, 12)*.095)
    cost[-1, :] = cost[:, -1] = penalty*.61
    cost[-1, -1] = 0
    path = np.empty(reward.shape, np.int16)
    state = np.zeros(count)
    for i, row in enumerate(reward):
        options = state[:, None]-cost
        path[i] = options.argmax(0)
        state = options.max(0)+row
    best = state.argmax()
    notes = np.empty(len(scores), int)
    for i in reversed(range(len(scores))):
        notes[i] = low+best if best != count-1 and peak[i] > .065*ref else -1
        best = path[i, best]
    return notes


def melodic_events(notes, scores, low, tick):
    changes = np.flatnonzero(np.diff(notes))+1
    events = []
    for a, b in zip(np.r_[0, changes], np.r_[changes, len(notes)]):
        n = int(notes[a])
        if n < 0 or b-a < 3:
            continue
        # A fresh attack after an energy valley can repeat the same pitch.
        power = scores[a:b, n-low]
        cuts = [int(a)]
        for j in range(4, len(power)-3):
            if (a+j-cuts[-1] >= 5 and power[j] < .64*min(power[j-3], power[j+3])
                    and power[j] == power[j-2:j+3].min()):
                cuts.append(int(a+j))
        for left, right in zip(cuts, cuts[1:]+[int(b)]):
            start = tick(left/FPS)
            events.append([start, tick(right/FPS)-start, n])
    return events


def transcribe(stereo, bpm=None, stems=None):
    center = stereo.mean(1)
    side = (stereo[:, 0]-stereo[:, 1])*.5
    detected, flux = rhythm(center if stems is None else stems["drums"])
    bpm = bpm or detected
    isolated = None if stems is None else (stems["vocals"], stems["bass"], stems["guitar"])
    voice, bass, guitar = analyze_bands(center, side, isolated)
    tracks = {}
    # Integer ticks at 96 PPQ, matching the MIDI writer.
    def tick(seconds):
        return round(float(seconds)*bpm*96/60)

    for name, scores, low, penalty, rest in (("lead", voice, 50, .92, .23),
                                       ("bass", bass, 28, 1.15, .16),
                                       ("pulse", guitar, 40, 1.4, .31)):
        notes = follow(scores, low, penalty, rest)
        tracks[name] = melodic_events(notes, scores, low, tick)
    drums = hits(flux)
    tracks["drums"] = []
    for i, (frame, note) in enumerate(drums):
        start = tick(frame/100)
        stop = tick(drums[i+1][0]/100) if i+1 < len(drums) else tick(len(center)/RATE)
        if stop > start:
            tracks["drums"].append([start, min(24, stop-start), note])
    return dict(version=2, ppq=96, bpm=bpm, samples16k=len(center), tracks=tracks,
                analysis="stems" if stems is not None else "stereo")


def read_stems(folder, decode, size):
    parts = {}
    for name in ("vocals", "bass", "drums", "guitar"):
        path = folder/(name+".wav")
        if name == "guitar" and not path.exists():
            path = folder/"other.wav"
        x = decode(path, allow_silence=True)
        if abs(len(x)-size) > RATE//10:
            raise ValueError(f"Durée incompatible avec le mix pour {path}")
        parts[name] = np.pad(x[:size], (0, max(0, size-len(x))))
    return parts


def convert(src, decode, bpm, folder, demucs):
    stereo = decode(src, channels=2)
    if demucs:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, "-m", "demucs", "-n", "htdemucs_6s",
                            "-o", tmp, str(src.resolve())], check=True)
            folder = Path(tmp)/"htdemucs_6s"/src.stem
            stems = read_stems(folder, decode, len(stereo))
    else:
        stems = read_stems(folder, decode, len(stereo)) if folder else None
    return transcribe(stereo, bpm, stems)
