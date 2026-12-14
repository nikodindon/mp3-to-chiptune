"""Build an expressive CHIP v3 from existing isolated tracks."""
import argparse
import compact
import json
import os
from pathlib import Path
import subprocess
import tempfile
import urllib.request

import numpy as np

import chip
import fidelity
from vocal import pitch_frames

from expressive import PROGRAMS


def expression(samples, events, bpm, stable=False):
    pitch, error, rms = pitch_frames(samples).T
    reference = max(.001, np.percentile(rms, 95))
    frames = 6000/(96*bpm)
    result = []
    for start, duration, note in events:
        a = round(start*frames)
        b = min(len(rms), round((start+duration)*frames))
        if a >= b:
            result.append([65, []])
            continue
        level = np.percentile(rms[a:b], 75)/reference
        velocity = int(np.clip(35+79*np.sqrt(level), 35, 122))
        # Express deviations in cents relative to the chosen melody.
        delta = pitch[a:b]-note
        valid = (error[a:b] < .24) & (abs(delta) < 1.5) & (rms[a:b] > .04*reference)
        points = []
        last = 0
        for i in range(0, len(delta), 3):
            values = delta[i:i+3][valid[i:i+3]]
            cents = int(round(100*np.median(values))) if len(values) else 0
            if abs(cents-last) >= 8 or (not cents and last):
                last = cents
                points.append([min(duration-1, round(i/frames)), cents])
        result.append([velocity, fidelity.smooth(points, bpm) if stable else points])
    return result


def detect_guitar(x):
    """Spectral fallback, sustained peaks with harmonic suppression."""
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, 1024), 2048)[::320]
    grid = np.zeros((len(frames), 46))
    frequencies = chip.frequency(np.arange(40, 86))
    window = np.hanning(2048)
    for i in range(0, len(frames), 128):
        spec = abs(np.fft.rfft(frames[i:i+128]*window, 8192))
        for j, row in enumerate(spec):
            peaks = np.flatnonzero((row[1:800] > row[:799]) & (row[1:800] >= row[2:801]))+1
            if not len(peaks):
                continue
            chosen = []
            for k in peaks[np.argsort(-row[peaks])]:
                if row[k] < .24*row[peaks].max():
                    break
                hz = k*chip.RATE/8192
                if not 80 <= hz <= 1140:
                    continue
                if any(abs(hz/f-round(hz/f)) < .045 for f in chosen):
                    continue
                grid[i+j, np.argmin(abs(frequencies-hz))] = row[k]
                chosen.append(hz)
                if len(chosen) == 4:
                    break
    active = grid > max(.01, .09*np.percentile(grid.max(1), 95))
    for j in range(grid.shape[1]):
        edges = np.flatnonzero(np.diff(np.r_[False, active[:, j], False]))
        for a, b in edges.reshape(-1, 2):
            yield a/50, b/50, j+40, float(grid[a:b, j].mean())


def chords(raw, bpm, samples):
    ticks = bpm*96/60
    end = round(samples/chip.RATE*ticks)
    events = []
    playing = {}
    for a, b, note, strength in sorted(raw, key=lambda e: (e[0], -e[3])):
        start, stop = round(a*ticks), min(end, round(b*ticks))
        if start < 0 or stop-start < .09*ticks or not 36 <= note <= 91:
            continue
        playing = {n: t for n, t in playing.items() if t > start}
        if note not in playing and len(playing) < 4:
            events.append([start, stop-start, int(note)])
            playing[note] = stop
    return events


def basic_pitch(python, path):
    # Keep TensorFlow and its dependencies outside the Demucs environment.
    code = """import json, sys
from basic_pitch.inference import predict
_, _, notes = predict(sys.argv[1])
with open(sys.argv[2], 'w') as f:
    json.dump([[float(a),float(b),int(n),float(v)] for a,b,n,v,*_ in notes],f)
"""
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp)/"notes.json"
        subprocess.run([python, "-c", code, str(path), str(output)], check=True)
        return json.loads(output.read_text())


def candidates(lead, alternative):
    options = {}
    for i, (start, length, key) in enumerate(lead):
        overlaps = [(min(start+length, a+d)-max(start, a), n)
                    for a, d, n in alternative if a < start+length and a+d > start]
        overlap, other = max(overlaps, default=(0, key))
        if overlap >= length*.65 and key != other:
            options[i] = other
    return options


def review(lead, alternative, url, model):
    options = candidates(lead, alternative)
    changes = []
    ids = list(options)
    for offset in range(0, len(ids), 24):
        batch = ids[offset:offset+24]
        rows = [[i, lead[i], options[i], [n for _, _, n in lead[max(0,i-3):i+4]]]
                for i in batch]
        prompt = ("Review vocal MIDI notes. Rows are [id,[start,duration,pitch],alternate,"
                  "neighbor pitches]. Only select alternatives for clear pitch errors. "
                  'Return JSON {"replace":[ids]} only. '+json.dumps(rows))
        payload = dict(model=model, temperature=0, stream=False,
                       messages=[dict(role="user", content=prompt)])
        headers = {"Content-Type": "application/json"}
        if os.getenv("CHIP_API_KEY"):
            headers["Authorization"] = "Bearer "+os.environ["CHIP_API_KEY"]
        req = urllib.request.Request(url.rstrip("/")+"/chat/completions",
                                     json.dumps(payload).encode(), headers)
        with urllib.request.urlopen(req, timeout=180) as response:
            answer = json.load(response)["choices"][0]["message"]["content"]
        selected = json.loads(answer)["replace"]
        if not isinstance(selected, list) or any(type(i) is not int or i not in batch for i in selected):
            raise ValueError("Réponse du modèle hors des choix proposés")
        for i in sorted(set(selected)):
            changes.append([i, lead[i][2], options[i]])
    return changes


def read_score(path):
    score = compact.load(path.read_bytes())
    if score.get("version") != 2 or score.get("ppq") != 96:
        raise ValueError("Partition v2 requise")
    return score


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("stems", type=Path)
    parser.add_argument("-o", type=Path, required=True)
    parser.add_argument("--profile", choices=chip.PROFILES, default="awe32")
    parser.add_argument("--lead", choices=PROGRAMS, default="flute")
    parser.add_argument("--fidelity", action="store_true", help="Guitare, basse et batterie enrichies")
    parser.add_argument("--max-compression", action="store_true", help="CHIP compact sans perte")
    parser.add_argument("--faithful", action="store_true", help="Suivi harmonique et bends filtrés")
    parser.add_argument("--basic-python")
    parser.add_argument("--alternate", type=Path)
    parser.add_argument("--model")
    parser.add_argument("--url", default="http://127.0.0.1:8080/v1")
    args = parser.parse_args()
    args.faithful = args.faithful or args.fidelity
    if bool(args.model) != bool(args.alternate):
        parser.error("--alternate et --model vont ensemble")
    if any(p.resolve().parent in {(args.o/d).resolve() for d in ("", "solo", "guitar", "bass", "drums")}
           for p in (args.score, args.alternate) if p):
        parser.error("Choisir un nouveau dossier de sortie")
    score = read_score(args.score)
    bpm, size = score["bpm"], score["samples16k"]
    voice = chip.decode(args.stems/"vocals.wav")
    path = args.stems/"guitar.wav"
    guitar = chip.decode(path, allow_silence=True)
    if any(abs(len(x)-size) > chip.RATE//10 for x in (voice, guitar)):
        parser.error("Durée incompatible avec la partition")
    detector = fidelity.guitar if args.faithful else detect_guitar
    raw = basic_pitch(args.basic_python, path) if args.basic_python else detector(guitar)
    tracks = score["tracks"]
    poly = chords(raw, bpm, size)
    if poly:
        tracks["pulse"] = poly
    else:
        print("Guitare non détectée, piste précédente conservée")
    changes = []
    if args.model:
        other = read_score(args.alternate)
        if other["bpm"] != bpm or other["samples16k"] != size:
            parser.error("Partitions non alignées")
        changes = review(tracks["lead"], other["tracks"]["lead"], args.url, args.model)
        for i, old, new in changes:
            tracks["lead"][i][2] = new
    score.update(version=3, instrument=args.lead, expression=expression(voice, tracks["lead"], bpm, args.faithful))
    if args.faithful:
        score["faithful"] = True
    if args.fidelity:
        from rhythm import enhance
        enhance(score, args.stems, chip.decode)
        print("Basse", len(tracks["bass"]), "notes · batterie", len(tracks["drums"]), "frappes")
    chip.export(score, args.o, args.profile, args.max_compression)
    solo = dict(score, tracks={k: v if k == "lead" else [] for k, v in tracks.items()})
    solo.pop("velocities", None)
    chip.export(solo, args.o/"solo", args.profile, args.max_compression)
    if args.faithful:
        isolated = dict(score, expression=[], tracks={
            k: v if k == "pulse" else [] for k, v in tracks.items()})
        isolated.pop("velocities", None)
        chip.export(isolated, args.o/"guitar", args.profile, args.max_compression)
    if args.fidelity:
        for name in ("bass", "drums"):
            isolated = dict(score, expression=[], velocities={name: score["velocities"][name]},
                            tracks={k: v if k == name else [] for k, v in tracks.items()})
            chip.export(isolated, args.o/name, args.profile, args.max_compression)
    (args.o/"changes.json").write_text(json.dumps(changes))
    print("Guitare", len(tracks["pulse"]), "notes · corrections", len(changes), args.o/"song.wav")


if __name__ == "__main__":
    main()
