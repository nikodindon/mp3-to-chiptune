"""Original FM, tracker and wavetable voicings for Music IR v1."""
import numpy as np

from voices import percussion, sample, instrument

TAU = 2*np.pi


def fm(name, phase, t):
    ratio, depth, decay, gain = {
        "lead": (2, 1.65, 9, .34),
        "bass": (1, 2.8, 17, .42),
        "pulse": (3, 3.8, 14, .21)
    }[name]
    angle = TAU*phase
    mod = (.37+depth*np.exp(-decay*t))*np.sin(ratio*angle)
    carrier = np.sin(angle+mod)
    if name == "lead":
        carrier += .31*np.sin(2*angle+.6*np.sin(angle))
    return gain*carrier*np.exp(-t*(10 if name == "pulse" else .45))


def tracker(name, phase, t):
    # Nearest-neighbour playback of small signed 8-bit loops.
    table = (instrument("strings" if name == "lead" else name)[::4] >> 8)
    wave = table[(phase*64).astype(int)%64]/128
    return wave*(.52 if name != "pulse" else .3)*np.exp(-t*(9 if name == "pulse" else .7))


def wavetable(name, phase, t):
    if name == "bass":
        return .47*sample("bass", phase)*(.68+.32*np.exp(-15*t))
    if name == "pulse":
        return (.21*sample("pulse", phase)+.06*sample("lead", 3*phase))*np.exp(-10*t)
    # Layered reed, slow vibrato, bell-like attack and detuned strings.
    vibrato = .035*np.sin(TAU*5.2*t)*np.minimum(1, t*5)
    body = .36*sample("lead", phase+vibrato)
    strike = .14*sample("pulse", 2*phase)*np.exp(-20*t)
    return body+strike+.13*sample("strings", .996*phase)


def ambience(audio, rate):
    dry = audio.copy()
    # Two modulated delay lines and a diffuse stereo tail.
    for ch in range(2):
        for start in range(0, len(audio), rate):
            i = np.arange(start, min(start+rate, len(audio)))
            lag = rate*(.018+.003*np.sin(TAU*.67*i/rate+ch*np.pi))
            audio[i, ch] += .2*np.interp(i-lag, np.arange(max(0,start-rate),i[-1]+1),
                                          dry[max(0,start-rate):i[-1]+1, ch], left=0)
    for k, ms in enumerate((31, 47, 71, 97, 113, 149, 179, 223, 281, 353, 419)):
        n = int(rate*ms/1000)
        audio[n:] += (.14*np.exp(-ms/185))*dry[:-n, ::1 if k%2 else -1]


def render_retro(score, rate, profile, *, raw=False):
    audio = np.zeros((score["samples16k"]*2, 2), dtype=np.float32)
    step = rate*60/score.get("ppq", 4)/score["bpm"]
    rng = np.random.default_rng(42)
    voice = {"amiga": tracker, "opl3": fm, "awe32": wavetable}[profile]
    for name, events in score["tracks"].items():
        pan = {"lead": -.12, "bass": 0, "pulse": .36, "drums": .05}[name]
        if profile == "amiga":
            pan = -.66 if name in ("lead", "drums") else .66
        release = {"amiga": .004, "opl3": .035, "awe32": .16}[profile]
        if name == "bass":
            release = min(release, .03)
        for index, (start, length, note) in enumerate(events):
            part = audio[round(start*step):round((start+length)*step+release*rate)]
            if not len(part):
                continue
            t = np.arange(len(part))/rate
            if name == "drums":
                y = percussion(note, t, rng, profile == "opl3")
                if profile == "amiga":
                    y = np.round(y[::2].repeat(2)[:len(y)]*127)/127
            else:
                phase = t*440*2**((note-69)/12)
                y = voice(name, phase, t)
                if name == "pulse" and score["version"] in (2, 3) and profile == "awe32":
                    if score.get("faithful"):
                        # Pick attack followed by a sustained, mildly driven tone.
                        body = .28*sample("strings", phase)+.14*sample("lead", phase*1.002)
                        y = .36*np.tanh(3*body)*(.64+.36*np.exp(-12*t))
                        pan = .25 if note % 2 else -.25
                    else:
                        y += .12*sample("strings", phase)*np.exp(-1.7*t)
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
            y *= np.clip(np.minimum(t/.003, (len(t)/rate-t)/release), 0, 1)
            if score["version"] in (2, 3):
                # Keep the vocal in front of the estimated backing parts.
                y *= {"lead": 1.18, "bass": .78, "pulse": .62, "drums": .68}[name]
            part[:, 0] += y*(1-pan)
            part[:, 1] += y*(1+pan)
    if profile == "awe32":
        ambience(audio, rate)
    if raw:
        return audio
    return (audio*(30000/max(.01, abs(audio).max()))).astype("<i2")
