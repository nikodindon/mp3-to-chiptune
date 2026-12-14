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
