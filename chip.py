"""Local audio to symbolic score and chip synth."""
import argparse
import compact
import gzip
import json
from pathlib import Path
import struct
import subprocess
import wave

import numpy as np

RATE = 16000
OUT = 32000
NAMES = "C C# D D# E F F# G G# A A# B".split()


def decode(path, channels=1, allow_silence=False):
    with path.open("rb") as source:
        data = subprocess.check_output([
            "ffmpeg", "-v", "error", "-nostdin", "-protocol_whitelist", "pipe",
            "-i", "pipe:0", "-vn", "-ac", str(channels), "-ar", str(RATE),
            "-f", "f32le", "-"
        ], stdin=source)
    x = np.frombuffer(data, "<f4")
    if len(x) < channels*RATE // 4 or not np.isfinite(x).all() or (not allow_silence and abs(x).max() < 1e-5):
        raise ValueError("Audio silencieux, invalide ou trop court (< 250 ms)")
    return x if channels == 1 else x.reshape(-1, channels)


def frequency(note):
    return 440 * 2 ** ((note - 69) / 12)


def features(x):
    # 128 ms window, 10 ms hop. Keep only the strongest bin per semitone.
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, 1024), 2048)[::160]
    window = np.hanning(2048)
    edges = np.rint(frequency(np.arange(32, 90) - .5) * 8192 / RATE).astype(int)
    chunks = []
    for i in range(0, len(frames), 128):
        spec = abs(np.fft.rfft(frames[i:i+128] * window, 8192))
        pitches = np.maximum.reduceat(spec[:, :edges[-1]+1], edges, axis=1)[:, :-1]
        chunks.append(np.column_stack((pitches, spec[:, 1200:].mean(axis=1))))
    return np.vstack(chunks)


def tempo(f):
    energy = np.log1p(f)
    attacks = np.maximum(0, energy[3:] - energy[:-3]).sum(axis=1)
    attacks -= attacks.mean()
    lags = np.arange(32, min(91, len(attacks)//2))
    if not len(lags) or attacks.std() < .01:
        return 120
    corr = [np.mean(attacks[:-k] * attacks[k:]) * np.exp(-.4*np.log(k/50)**2)
            for k in lags]
    return round(6000 / int(lags[np.argmax(corr)]), 2)


def analyze(x, bpm=None):
    f = features(x)
    bpm = bpm or tempo(f)
    step = 1500 / bpm
    rows = np.array([f[int(i):int(i+step), :-1].mean(axis=0)
                     for i in np.arange(0, len(x)/160, step)])
    peaks = rows.max(axis=1)
    floor = np.percentile(peaks, 98) * .035
    chroma = np.zeros(12)
    np.add.at(chroma, np.arange(32, 89) % 12, rows.sum(axis=0))
    profiles = {"maj": [6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88],
                "min": [6.33,2.68,3.52,5.38,2.6,3.53,2.54,4.75,3.98,2.69,3.34,3.17]}
    _, key = max((np.dot(chroma, np.roll(p, n)/np.linalg.norm(p)), NAMES[n]+mode)
                 for mode, p in profiles.items() for n in range(12))
    return bpm, key, rows, floor, len(x)


def arrange(bpm, key, rows, floor, samples):
    tracks = {name: [] for name in ("lead", "bass", "pulse", "drums")}
    chords = []
    for i, row in enumerate(rows):
        if i % 8 == 0:
            group = rows[i:i+8]
            c = np.bincount(np.arange(32, 89)%12, group.sum(axis=0))
            _, root, third = max((c[r]*1.2+c[(r+t)%12]+c[(r+7)%12], r, t)
                                 for r in range(12) for t in (3, 4))
            chord = NAMES[root] + ("m" if third == 3 else "")
            chords.append(chord if group.max() > floor else "-")
        if row.max() <= floor:
            continue
        for name, lo, hi in (("bass", 32, 53), ("lead", 53, 89)):
            band = row[lo-32:hi-32]
            if band.max() < max(floor, row.max()*.16, np.median(band)*1.6):
                continue
            pitch = int(band.argmax()) + lo
            events = tracks[name]
            # Suppress semitone jitter when two bass bins nearly tie.
            if name == "bass" and events and abs(events[-1][2]-pitch) == 1:
                previous = events[-1][2]
                if row[previous-32] >= .9*band.max():
                    pitch = previous
            if events and events[-1][2] == pitch and sum(events[-1][:2]) == i:
                events[-1][1] += 1
            else:
                events.append([i, 1, pitch])
        tracks["pulse"].append([i, 1, 48+root+(0, third, 7, third)[i%4]])
        if i % 2 == 0:
            tracks["drums"].append([i, 1, (36, 42, 38, 42)[i//2 % 4]])
    return dict(version=1, bpm=bpm, key=key, samples16k=samples, chords=chords, tracks=tracks)


PROFILES = ("nes", "gb", "snes", "opl3", "amiga", "awe32")


def synth(score, profile="nes", *, raw=False):
    if profile in ("opl3", "amiga", "awe32"):
        from retro import render_retro
        return render_retro(score, OUT, profile, raw=raw)
    if profile in ("gb", "snes"):
        from voices import render
        return render(score, OUT, gb=profile == "gb", raw=raw)
    if profile != "nes":
        raise ValueError("Profil inconnu")

    audio = np.zeros(score["samples16k"]*2, dtype=np.float32)
    rng = np.random.default_rng(42)
    step = OUT*60/score.get("ppq", 4)/score["bpm"]
    for name, events in score["tracks"].items():
        for index, (start, length, note) in enumerate(events):
            part = audio[round(start*step):round((start+length)*step)]
            t = np.arange(len(part))/OUT
            phase = t*frequency(note)
            if name == "drums":
                if note == 36:
                    y = .48*np.sin(2*np.pi*(50*t+3*(1-np.exp(-42*t))))*np.exp(-27*t)
                else:
                    y = rng.uniform(-1, 1, len(t))*.32*np.exp(-t*(32 if note == 38 else 80))
            elif name == "bass":
                y = .36*(4*abs(phase%1-.5)-1)
            else:
                lead = name == "lead"
                duty = .25 if lead else .5
                y = ((phase%1 < duty)-duty)*(.49 if lead else .15)
                y *= .65+.35*np.exp(-18*t)
            if name in score.get("velocities", {}):
                if name == "drums" and note in (45, 50, 46, 49):
                    from rhythm import sound
                    y = sound(note, t, rng)
                y *= score["velocities"][name][index]/95
            if score["version"] == 3 and name == "lead":
                from expressive import lead_voice
                y = lead_voice(score, index, t, step, note, OUT)
            if score["version"] == 3 and name == "pulse":
                y *= .62
            if score["version"] in (2, 3):
                # Keep the vocal in front of the estimated backing parts.
                y *= {"lead": 1.18, "bass": .78, "pulse": .62, "drums": .68}[name]
            part += y*np.clip(np.minimum(t*400, (len(t)/OUT-t)*140), 0, 1)
    if raw:
        return audio
    return (audio*(30000/max(.01, abs(audio).max()))).astype("<i2")


def vlq(n):
    result = [n & 127]
    while n > 127:
        n >>= 7
        result.insert(0, 128 | (n & 127))
    return bytes(result)


def midi(score):
    scale = 96//score.get("ppq", 4)
    data = b"MThd" + struct.pack(">IHHH", 6, 1, 4, 96)
    end = round(score["samples16k"]/RATE*score["bpm"]*96/60)
    for (name, events), channel, program in zip(score["tracks"].items(), (0,1,2,9), (80,38,81,0)):
        track = bytearray(b"\0\xff\x03"+bytes([len(name)])+name.encode())
        if channel == 0:
            track += b"\0\xff\x51\x03"+round(60e6/score["bpm"]).to_bytes(3, "big")
        if score["version"] == 3:
            from expressive import PROGRAMS, midi_events
            program = {"lead": PROGRAMS[score["instrument"]], "pulse": 29}.get(name, program)
        if channel != 9:
            track += bytes([0, 192+channel, program])
        pos = 0
        if score["version"] == 3:
            for at, _, message in midi_events(score, name, events, channel, end):
                track += vlq(at-pos)+message
                pos = at
            events = []
        for start, length, note in events:
            stop = min(end, (start+length)*scale)
            if start*scale >= stop:
                continue
            track += vlq(start*scale-pos)+bytes([144+channel, note, 50 if channel == 2 else 95])
            track += vlq(stop-start*scale)+bytes([128+channel, note, 0])
            pos = stop
        track += vlq(end-pos)+b"\xff\x2f\0"
        data += b"MTrk"+struct.pack(">I", len(track))+track
    return data


def export(score, folder, profile="nes", maximum=False):
    folder.mkdir(exist_ok=True, parents=True)
    page = Path(__file__).with_name("listen.html").read_text(encoding="utf-8")
    (folder/"listen.html").write_text(page.replace("8-bit", profile.upper()), encoding="utf-8")
    raw = json.dumps(score, separators=(",", ":")).encode()
    (folder/"score.json").write_bytes(raw)
    encoded = gzip.compress(raw, mtime=0)
    if maximum:
        best = compact.smallest(score, encoded)
        print(folder, "CHIP", len(encoded), "→", len(best), "octets")
        encoded = best
    (folder/"score.chip").write_bytes(encoded)
    (folder/"song.mid").write_bytes(midi(score))
    with wave.open(str(folder/"song.wav"), "wb") as stream:
        stream.setparams((1 if profile == "nes" else 2, 2, OUT, 0, "NONE", ""))
        stream.writeframes(synth(score, profile).tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("-o", type=Path)
    parser.add_argument("--max-compression", action="store_true")
    parser.add_argument("--bpm", type=float)
    analysis = parser.add_mutually_exclusive_group()
    analysis.add_argument("--classic", action="store_true", help="Analyse v0.1")
    analysis.add_argument("--stems", type=Path, help="Pistes WAV séparées")
    analysis.add_argument("--demucs", action="store_true", help="Demucs htdemucs_6s optionnel")
    modes = parser.add_mutually_exclusive_group()
    for profile in PROFILES:
        flags = ["-"+profile, "--"+profile]
        if profile == "gb":
            flags.extend(["-gameboy", "--gameboy"])
        modes.add_argument(*flags, dest="profile", action="store_const", const=profile,
                           help="Synthèse " + profile.upper())
    parser.set_defaults(profile="nes")
    args = parser.parse_args()
    src = args.source
    suffix = "" if args.profile == "nes" else "-"+args.profile
    folder = args.o or Path("out")/(src.stem+suffix)
    try:
        if args.bpm is not None and not 40 <= args.bpm <= 240:
            parser.error("Tempo attendu entre 40 et 240")
        if src.suffix.lower() in (".chip", ".json"):
            raw = src.read_bytes()
            score = compact.load(raw)
            if score["version"] != 1 and not (score["version"] in (2, 3) and score.get("ppq") == 96):
                parser.error("Version inconnue")
        elif args.classic:
            score = arrange(*analyze(decode(src), args.bpm))
        else:
            from transcription import convert
            score = convert(src, decode, args.bpm, args.stems, args.demucs)
        if any(src.resolve() == (folder/file).resolve() for file in
               ("listen.html", "score.chip", "score.json", "song.mid", "song.wav")):
            parser.error("Choisir un autre dossier de sortie avec -o")
        export(score, folder, args.profile, args.max_compression)
        print(args.profile.upper(), score["bpm"], "BPM ·", score.get("key", score.get("analysis")), "·", folder)
        for file in (src, folder/"score.chip", folder/"song.mid", folder/"song.wav"):
            print(f"{file.stat().st_size:10,d} octets  {file}")
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
