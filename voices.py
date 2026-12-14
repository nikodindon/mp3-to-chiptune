"""Alternative synths. Both read v1 scores without changing their events."""
from functools import lru_cache

import numpy as np


@lru_cache(None)
def instrument(name):
    """Build one short, loopable PCM sample per timbre."""
    phase = np.arange(256) * (2*np.pi/256)
    partials = {
        "lead": [1, .34, .18, .04, .08, .045],
        "bass": [1, .48, .27, .16, .08, .04],
        "pulse": [1, .24, .12, .18],
        "strings": [1, .5, .32, .25, .16, .14, .1, .08],
    }
    wave = sum(a*np.sin((i+1)*phase) for i, a in enumerate(partials[name]))
    return np.rint(wave/abs(wave).max()*32767).astype(np.int16)


def sample(name, cycles):
    table = instrument(name)
    x = cycles*len(table)
    i = x.astype(int)
    mix = x-i
    return (table[i%256]*(1-mix) + table[(i+1)%256]*mix)/32767


def percussion(note, t, rng, gb):
    noise = rng.choice([-1., 1.], len(t))
    if note == 36:
        pitch = 55*t+2.6*(1-np.exp(-58*t))
        if gb:
            return .34*np.sign(np.sin(2*np.pi*pitch))*np.exp(-30*t)
        return (.7*np.sin(2*np.pi*pitch)*np.exp(-18*t)
                + .13*noise*np.exp(-290*t))
    if gb:
        return .25*noise*np.exp(-(36 if note == 38 else 78)*t)
    if note == 38:
        return (.24*np.sin(2*np.pi*185*t)*np.exp(-23*t)
                + .31*noise*np.exp(-19*t))
    return .12*np.diff(noise, prepend=0)*np.exp(-52*t)


def render(score, rate, gb=False, *, raw=False):
    size = score["samples16k"]*2
    audio = np.zeros((size, 2), dtype=np.float32)
    rng = np.random.default_rng(42)
    step = rate*60/score.get("ppq", 4)/score["bpm"]
    for name, events in score["tracks"].items():
        for index, (start, length, note) in enumerate(events):
            begin = round(start*step)
            end = round((start+length)*step)
            tail = 0 if gb else int(rate*(.035 if name == "bass" else .11))
            part = audio[begin:end+tail]
            if not len(part):
                continue
            t = np.arange(len(part))/rate
            phase = t*440*2**((note-69)/12)
            pan = 0.
            if name == "drums":
                y = percussion(note, t, rng, gb)
                pan = .27 if note == 42 else 0
            elif gb:
                if name == "bass":
                    # 32 samples and 16 amplitude levels for the wave channel.
                    y = .37*(np.round(15*abs(np.floor(phase%1*32)/16-1))/7.5-1)
                else:
                    lead = name == "lead"
                    duty = .5 if lead else .125
                    env = np.ceil(15*np.exp(-t*(1 if lead else 10)))/15
                    y = ((phase%1 < duty)-duty)*env*(.52 if lead else .31)
                    pan = -.16 if lead else .38
            elif name == "lead":
                vibrato = .042*np.sin(2*np.pi*5.4*t)*np.minimum(t*4, 1)
                y = .42*sample(name, phase+vibrato)*(.72+.28*np.exp(-12*t))
                y += .11*sample("strings", phase*1.003+vibrato)
                pan = -.09
            elif name == "bass":
                y = .44*sample(name, phase)*(.8+.2*np.exp(-28*t))
            else:
                y = .24*sample(name, phase)*np.exp(-13*t)
                if score["version"] in (2, 3):
                    y += .13*sample("strings", phase)*np.exp(-1.7*t)
                pan = .42 if start%2 else -.42
            if name in score.get("velocities", {}):
                if name == "drums" and note in (45, 50, 46, 49):
                    from rhythm import sound
                    y = sound(note, t, rng)
                y *= score["velocities"][name][index]/95
            if score["version"] == 3 and name == "lead":
                from expressive import lead_voice
                y = lead_voice(score, index, t, step, note, rate)
            if score["version"] == 3 and name == "pulse":
                y *= .62
            release = .005 if gb else max(.005, tail/rate)
            y *= np.clip(np.minimum(t/.003, (len(t)/rate-t)/release), 0, 1)
            if score["version"] in (2, 3):
                # Keep the vocal in front of the estimated backing parts.
                y *= {"lead": 1.18, "bass": .78, "pulse": .62, "drums": .68}[name]
            part[:, 0] += y*(1-pan)
            part[:, 1] += y*(1+pan)
    if not gb and score["version"] == 1:
        # Sustain a soft string bed under each group of eight arpeggio notes.
        groups = {}
        for start, length, note in score["tracks"]["pulse"]:
            groups.setdefault(start//8, []).append((start, note))
        for events in groups.values():
            part = audio[round(events[0][0]*step):round((events[-1][0]+1)*step)]
            t = np.arange(len(part))/rate
            env = .082*np.clip(np.minimum(t/.09, (len(t)/rate-t)/.11), 0, 1)
            for i, note in enumerate(sorted(set(n for _, n in events))[:3]):
                y = env*sample("strings", t*440*2**((note-69)/12)*(.998+i*.002))
                part[:, i%2] += y
                part[:, 1-i%2] += .55*y
    if not gb:
        # Short stereo taps, derived from dry audio only.
        dry = audio.copy()
        for beats, gain in ((.5, .16), (.75, .1), (1.25, .045)):
            delay = round(step*score.get("ppq", 4)*beats)
            audio[delay:] += dry[:-delay, ::-1]*gain
    if raw:
        return audio
    return (audio*(30000/max(.01, abs(audio).max()))).astype("<i2")
