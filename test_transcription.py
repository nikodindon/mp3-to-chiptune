import json
from pathlib import Path
import tempfile
import unittest
import wave

import numpy as np

import chip
import demo
import transcription as tr


def mix():
    t = np.arange(chip.RATE//4)/chip.RATE
    parts = {k: [] for k in ("vocals", "bass", "guitar", "drums")}
    for i, note in enumerate(demo.MELODY):
        p = 2*np.pi*t*chip.frequency(note)
        parts["vocals"].append((.11*np.sin(p)+.08*np.sin(2*p)+.05*np.sin(3*p))
                               *np.minimum(1, t*200)*np.exp(-t*3))
        parts["guitar"].append(.38*np.sin(2*np.pi*t*chip.frequency(60)))
        parts["bass"].append(.24*np.sin(2*np.pi*110*t))
        parts["drums"].append(.35*np.sin(2*np.pi*65*t)*np.exp(-45*t)*(i%2 == 0))
    stems = {k: np.concatenate(v) for k, v in parts.items()}
    center = stems["vocals"]+stems["bass"]+stems["drums"]
    return np.column_stack((center+stems["guitar"], center+.2*stems["guitar"])), stems


def matches(score):
    unit = score["bpm"]*score.get("ppq", 4)/60
    return sum(any(t <= (i+.5)*unit/4 < t+d and p == note
                   for t, d, p in score["tracks"]["lead"])
               for i, note in enumerate(demo.MELODY))


class Tracking(unittest.TestCase):
    def test_mix(self):
        stereo, _ = mix()
        old = chip.arrange(*chip.analyze(stereo.mean(1), 120))
        new = tr.transcribe(stereo, 120)
        self.assertGreaterEqual(matches(new), 28)
        self.assertGreater(matches(new), matches(old))
        self.assertTrue(new["tracks"]["bass"])
        self.assertTrue(new["tracks"]["pulse"])
        self.assertTrue(new["tracks"]["drums"])

    def test_stems_and_replay(self):
        stereo, parts = mix()
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name, x in parts.items():
                with wave.open(str(folder/(name+".wav")), "wb") as stream:
                    stream.setparams((1, 2, chip.RATE, 0, "NONE", ""))
                    stream.writeframes((x*32767).astype("<i2").tobytes())
            score = tr.transcribe(stereo, 120, tr.read_stems(folder, chip.decode, len(stereo)))
            self.assertGreaterEqual(matches(score), 30)
            self.assertEqual(score["analysis"], "stems")
            restored = json.loads(json.dumps(score))
            for profile in chip.PROFILES:
                audio = chip.synth(restored, profile)
                self.assertEqual(len(audio), len(stereo)*2)
                self.assertTrue(audio.any())
            self.assertEqual(chip.midi(restored).count(b"MTrk"), 4)
            with self.assertRaises(ValueError):
                tr.read_stems(folder, chip.decode, len(stereo)//2)

    def test_rhythm(self):
        x = np.zeros(16*chip.RATE)
        for t in np.arange(.25, 16, 60/135):
            i = round(t*chip.RATE)
            x[i:i+100] = np.hanning(100)
        bpm, flux = tr.rhythm(x)
        self.assertAlmostEqual(bpm, 135, delta=.25)
        self.assertAlmostEqual(tr.hits(flux)[0][0], 25, delta=2)

    def test_rest(self):
        score = tr.transcribe(np.zeros((4000, 2)))
        self.assertFalse(any(score["tracks"].values()))
