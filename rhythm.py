"""Dynamics, independent drum attacks and low-frequency bass tracking."""
import numpy as np
from transcription import windows, follow, melodic_events, RATE


def bass_notes(x, bpm):
    frames = windows(x, 3072, 320)
    hz = 440*2**((np.arange(23, 55)-69)/12)
    bins = np.rint(hz[:, None]*np.arange(1, 5)*8192/RATE).astype(int)
    scores = []
    for i in range(0, len(frames), 128):
        spec = abs(np.fft.rfft(frames[i:i+128]*np.hanning(3072), 8192))
        h = spec[:, bins]
        scores.append(np.sqrt(h[...,0]+.65*np.minimum(h[...,1], 3*h[...,0])
                              +.45*h[...,2]+.2*h[...,3]))
    scores = np.vstack(scores)
    notes = follow(scores, 23, 1.15, .20)
    return melodic_events(notes, scores, 23, lambda t: round(float(t)*bpm*1.6))


def velocities(x, events, bpm):
    rate = RATE/(bpm*1.6)
    levels = []
    for start, length, _ in events:
        part = x[round(start*rate):round((start+length)*rate)]
        levels.append(float(np.sqrt(np.mean(part**2))) if len(part) else 0)
    ref = max(1e-6, np.percentile(levels, 95)) if levels else 1
    return [int(np.clip(32+78*np.sqrt(level/ref), 32, 120)) for level in levels]


def drums(x, bpm):
    frames = windows(x, 768, 160)
    bands = [(32,110), (110,185), (185,330), (600,3000), (4200,7800)]
    chunks = []
    for i in range(0, len(frames), 256):
        s = abs(np.fft.rfft(frames[i:i+256]*np.hanning(768), 1024))
        chunks.append(np.stack([s[:, round(a*.064):round(b*.064)].mean(1)
                                for a,b in bands], axis=1))
    energy = np.vstack(chunks)
    onset = np.maximum(0, energy-np.pad(energy, ((3,0),(0,0)))[:-3])
    peaks = onset.max(0)
    ref = np.maximum(np.percentile(onset, 99, axis=0), peaks*.17)
    strength = onset/np.maximum(ref, .0001)
    hits = []
    # Kick, snare/toms and metallic percussion have independent clocks.
    for family, curve in enumerate((strength[:,0], strength[:,1:4].max(1), strength[:,4])):
        blocked = np.zeros(len(curve), bool)
        for i in np.argsort(-curve):
            if curve[i] < .50:
                break
            if blocked[i] or onset[i].max() < .003:
                continue
            low, tom, high, noise, metal = strength[i]
            # Require energy relative to the local hit too. Normalizing each
            # band independently otherwise amplifies leakage in sparse kits.
            local = energy[max(0,i-2):i+4].max(0)
            if family == 0 and local[0] < .15*local.max():
                continue
            if family == 1 and max(local[1:4]) < .32*local.max():
                continue
            if family == 2 and local[4] < .005*local.max():
                continue
            if family == 0:
                note, duration = 36, .14
            elif family == 1:
                if max(tom, high) < .35 or (low > 1.4*max(tom,high) and noise < .55):
                    continue
                note = 38 if noise > .55 else (45 if tom > high else 50)
                duration = .18
            else:
                tail = energy[i+8:i+17,4]
                sustain = tail.mean()/max(energy[i,4], 1e-6) if len(tail) else 0
                note = (49 if metal > 1.25 else 46) if sustain > .38 else 42
                duration = {49:.46,46:.23,42:.07}[note]
            hits.append((int(i), note, duration, int(np.clip(42+53*curve[i], 40, 124))))
            blocked[max(0,i-5):i+6] = True
    events, levels, previous = [], [], {}
    for frame, note, duration, velocity in sorted(hits):
        start = round(frame*bpm*.016)
        if note in previous:
            prev = events[previous[note]]
            prev[1] = min(prev[1], start-prev[0])
        previous[note] = len(events)
        events.append([start, round(duration*bpm*1.6), note])
        levels.append(velocity)
    return events, levels


def sound(note, t, rng):
    if note in (45,50):
        hz = 112 if note == 45 else 171
        return .53*np.sin(2*np.pi*(hz*t+1.6*(1-np.exp(-55*t))))*np.exp(-15*t)
    noise = rng.uniform(-1,1,len(t))
    return .15*np.diff(noise, prepend=0)*np.exp(-(7 if note == 49 else 15)*t)


def enhance(score, folder, decode):
    bass, kit = [decode(folder/(name+".wav"), allow_silence=True) for name in ("bass","drums")]
    if any(abs(len(x)-score["samples16k"]) > RATE//10 for x in (bass,kit)):
        raise ValueError("Durée incompatible pour la basse ou la batterie")
    tracks = score["tracks"]
    tracks["bass"] = bass_notes(bass, score["bpm"])
    tracks["drums"], levels = drums(kit, score["bpm"])
    score["velocities"] = {"bass": velocities(bass, tracks["bass"], score["bpm"]),
                           "drums": levels}
