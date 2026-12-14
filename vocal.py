"""Re-estimate an isolated vocal against an existing Music IR v2 score."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess

import numpy as np

import chip

HOP = 160
SIZE = 1024


def pitch_frames(samples):
    """YIN-style normalized difference, evaluated at 10 ms intervals."""
    frames = np.lib.stride_tricks.sliding_window_view(
        np.pad(samples, SIZE//2), SIZE)[::HOP]
    lags = np.arange(1, 202)
    chunks = []
    for i in range(0, len(frames), 256):
        x = frames[i:i+256].astype(float)
        x -= x.mean(1, keepdims=True)
        # Compare the same 800 samples for every candidate delay.
        width = 800
        a = np.fft.rfft(x[:, :width], 2048)
        b = np.fft.rfft(x, 2048)
        cross = np.fft.irfft(a.conj()*b)[:, lags]
        power = np.cumsum(x*x, axis=1)
        energy = power[:, width-1, None]
        diff = energy + power[:, width+lags-1] - power[:, lags-1] - 2*cross
        norm = diff*lags/np.maximum(np.cumsum(diff, axis=1), 1e-10)
        valleys = ((norm[:, 1:-1] < norm[:, :-2]) &
                   (norm[:, 1:-1] <= norm[:, 2:]) & (lags[1:-1] >= 16))
        values = np.where(valleys, norm[:, 1:-1], 2.)
        good = values < .17
        idx = np.where(good.any(1), good.argmax(1), values.argmin(1))+1
        rows = np.arange(len(x))
        left, mid, right = (norm[rows, idx+j] for j in (-1, 0, 1))
        offset = .5*(left-right)/np.maximum(left+right-2*mid, 1e-10)
        hz = chip.RATE/(idx+1+np.clip(offset, -.5, .5))
        midi = 69+12*np.log2(hz/440)
        chunks.append(np.column_stack((midi, values.min(1), np.sqrt(energy[:, 0]/width))))
    return np.vstack(chunks)


def vocal_notes(samples, bpm):
    pitch, error, rms = pitch_frames(samples).T
    voiced = (error < .30) & (rms > max(.0005, .045*np.percentile(rms, 95)))
    return segment(pitch, voiced, len(samples), bpm)


def segment(pitch, voiced, size, bpm):
    # Fit a stable integer note to a phrase, allowing brief vibrato excursions.
    keys = np.arange(39, 85)
    loss = np.minimum((pitch[:, None]-keys)**2, 4.)
    loss[~voiced] = 1.
    loss = np.column_stack((loss, voiced*2.))
    cost = np.where(np.eye(len(keys)+1), 0., 6.)
    cost[-1, :-1] = cost[:-1, -1] = 2.
    score = np.zeros(len(cost))
    history = np.empty(loss.shape, np.int16)
    for i, row in enumerate(loss):
        options = score[:, None]+cost
        history[i] = options.argmin(0)
        score = options.min(0)+row
    best = score.argmin()
    notes = np.empty(len(loss), int)
    for i in reversed(range(len(notes))):
        notes[i] = keys[best] if best < len(keys) else -1
        best = history[i, best]
    edges = np.r_[0, np.flatnonzero(np.diff(notes))+1, len(notes)]
    ticks = np.rint(np.minimum(edges*HOP, size)*bpm*96/(60*chip.RATE)).astype(int)
    return [[int(ticks[i]), int(ticks[i+1]-ticks[i]), int(notes[start])]
            for i, start in enumerate(edges[:-1])
            if notes[start] >= 0 and edges[i+1]-start >= 6]


def disagreements(first, second, bpm, size):
    """Rank 5 s blocks by time with a pitch difference >= 1 semitone."""
    n = (size+HOP-1)//HOP
    def grid(events):
        values = np.full(n, -1, dtype=int)
        for start, duration, key in events:
            scale = 6000/(96*bpm)
            values[round(start*scale):round((start+duration)*scale)] = key
        return values
    a, b = grid(first), grid(second)
    mismatch = (a >= 0) & (b >= 0) & (a != b)
    counts = np.add.reduceat(mismatch, np.arange(0, n, 500))
    return [(int(i)*5, int(counts[i])/100) for i in np.argsort(-counts)[:3] if counts[i]]


def refine(score, samples, tracker="yin", device="auto", batch_size=64):
    if score.get("version") != 2 or score.get("ppq") != 96:
        raise ValueError("Partition v2 à 96 PPQ requise")
    size = score["samples16k"]
    if abs(size-len(samples)) > chip.RATE//10:
        raise ValueError("La piste vocale doit être synchronisée avec la partition")
    if tracker == "crepe":
        from crepe_pitch import track
        pitch, voiced = track(samples[:size], device, batch_size)
        lead = segment(pitch, voiced, size, score["bpm"])
    else:
        lead = vocal_notes(samples[:size], score["bpm"])
    if not lead:
        raise ValueError("Aucune note vocale détectée")
    return dict(score, vocal_tracker=tracker, tracks=dict(score["tracks"], lead=lead))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("vocals", type=Path)
    parser.add_argument("-o", type=Path, required=True)
    parser.add_argument("--profile", choices=chip.PROFILES, default="awe32")
    parser.add_argument("--tracker", choices=("yin", "crepe"), default="yin")
    parser.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto")
    parser.add_argument("--batch-size", type=int, default=64)
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error("--batch-size doit être positif")
    try:
        for folder in (args.o, args.o/"solo"):
            if folder.resolve() in (args.score.resolve().parent, args.vocals.resolve().parent):
                parser.error("Choisir un dossier distinct des sources")
        score = json.loads(gzip.decompress(args.score.read_bytes()))
        samples = chip.decode(args.vocals)
        result = refine(score, samples, args.tracker, args.device, args.batch_size)
        if args.tracker == "crepe":
            size = score["samples16k"]
            reference = vocal_notes(samples[:size], score["bpm"])
            print("Notes YIN / CREPE", len(reference), "/", len(result["tracks"]["lead"]))
            for start, duration in disagreements(reference, result["tracks"]["lead"],
                                                 score["bpm"], size):
                print(f"À comparer à {start} s : {duration:.2f} s de hauteurs différentes sur 5 s")
        chip.export(result, args.o, args.profile)
        solo = dict(result, tracks={k: v if k == "lead" else []
                                    for k, v in result["tracks"].items()})
        chip.export(solo, args.o/"solo", args.profile)
        print("Notes du chant", len(score["tracks"]["lead"]), "→", len(result["tracks"]["lead"]))
        print(args.o/"song.wav", args.o/"solo/song.wav")
    except (ValueError, RuntimeError, KeyError, OSError, EOFError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
