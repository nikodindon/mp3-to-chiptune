"""CHIP v3 performance data shared by all synths and the MIDI writer."""
import numpy as np

PROGRAMS = {"flute": 73, "violin": 40, "sax": 65, "synth": 80}


def lead_voice(score, index, t, step, note, rate):
    velocity, points = score["expression"][index]
    ticks = np.arange(len(t))/step
    positions = [0]+[k for k, _ in points]
    cents = np.interp(ticks, positions, [0]+[c for _, c in points])
    phase = np.cumsum(440*2**((note-69+cents/100)/12))*2*np.pi/rate
    partials = {"flute": [1,.23,.09], "violin": [1,.62,.48,.28,.2,.17,.1],
                "sax": [1,.85,.39,.52,.18], "synth": [1,0,.33,0,.2]}[score["instrument"]]
    wave = sum(a*np.sin((i+1)*phase) for i,a in enumerate(partials))
    return .44*wave/np.linalg.norm(partials)*(velocity/110)*np.minimum(t/.014, 1)


def midi_events(score, name, events, channel, end):
    pending = []
    if name == "lead":
        for order, (control, value) in enumerate([(101,0),(100,0),(6,2),(38,0),(101,127),(100,127)]):
            pending.append((0, order-10, bytes([176,control,value])))
    for i, (start, length, note) in enumerate(events):
        stop = min(end, start+length)
        if start >= stop:
            continue
        velocity = 50 if name == "pulse" else 95
        if name in score.get("velocities", {}):
            velocity = score["velocities"][name][i]
        if name == "lead":
            velocity, points = score["expression"][i]
            for offset, cents in points:
                if start+offset < stop:
                    bend = max(0, min(16383, 8192+round(cents*8192/200)))
                    pending.append((start+offset, 2, bytes([224,bend & 127,bend >> 7])))
            pending.append((stop, 1, bytes([224,0,64])))
        pending.append((start, 3, bytes([144+channel,note,velocity])))
        pending.append((stop, 0, bytes([128+channel,note,0])))
    return sorted(pending)
