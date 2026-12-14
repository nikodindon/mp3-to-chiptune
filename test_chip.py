import gzip
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

import chip
import demo


class Conversion(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            src = folder/"test.mp3"
            demo.demo(src)
            score = chip.arrange(*chip.analyze(chip.decode(src)))
            self.assertAlmostEqual(score["bpm"], 120, delta=1)
            lead = {k: pitch for i, size, pitch in score["tracks"]["lead"]
                    for k in range(i, i+size)}
            matches = sum(lead.get(i*2) == n for i, n in enumerate(demo.MELODY*2))
            self.assertGreaterEqual(matches, 60)
            chip.export(score, folder)
            src.unlink()
            restored = json.loads(gzip.decompress((folder/"score.chip").read_bytes()))
            chip.export(restored, folder/"again")
            for name in ("song.wav", "song.mid"):
                self.assertEqual((folder/name).read_bytes(), (folder/"again"/name).read_bytes())
            self.assertEqual((folder/"song.mid").read_bytes().count(b"MTrk"), 4)
            self.assertGreater(abs(chip.synth(score)).max(), 1000)

    def test_silence_between_notes(self):
        x = np.zeros(chip.RATE*3)
        x[:chip.RATE] = np.sin(2*np.pi*440*np.arange(chip.RATE)/chip.RATE)
        score = chip.arrange(*chip.analyze(x, 100))
        self.assertEqual(score["tracks"]["lead"][0][2], 69)
        self.assertFalse(chip.synth(score)[-chip.OUT:].any())

    def test_vlq(self):
        self.assertEqual(chip.vlq(128), b"\x81\x00")
        self.assertEqual(chip.vlq(16383), b"\xff\x7f")

    def test_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            score = json.loads((Path(__file__).parent/"examples/score.json").read_bytes())
            score["samples16k"] = chip.RATE
            self.assertTrue(np.array_equal(chip.synth(score), chip.synth(score, "nes")))
            outputs = set()
            for profile in ("nes", "gb", "snes"):
                chip.export(score, folder, profile)
                with chip.wave.open(str(folder/"song.wav")) as audio:
                    self.assertEqual(audio.getnchannels(), 1 if profile == "nes" else 2)
                    self.assertEqual(audio.getnframes(), chip.OUT)
                    data = audio.readframes(chip.OUT)
                self.assertEqual(data, chip.synth(score, profile).tobytes())
                if profile != "nes":
                    samples = np.frombuffer(data, "<i2").reshape(-1, 2)
                    self.assertTrue(np.any(samples[:, 0] != samples[:, 1]))
                outputs.add(data)
            self.assertEqual(len(outputs), 3)
