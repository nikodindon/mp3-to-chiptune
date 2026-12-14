import gzip
import json
import unittest
from pathlib import Path
import numpy as np

import chip
import compact
import rhythm


class Dual(unittest.TestCase):
    def test_roundtrip(self):
        old = compact.load((Path(__file__).parent/"examples/score.chip").read_bytes())
        score = dict(version=3, ppq=96, bpm=135, samples16k=32000,
                     tracks=dict(lead=[[0,180,69]], bass=[[0,240,40]],
                                 pulse=[[0,96,60],[0,96,64]],
                                 drums=[[0,24,36],[0,48,49],[150,40,45]]),
                     expression=[[111, [[0,-140],[130,138]]]], instrument="flute",
                     velocities={"bass":[84], "drums":[95,70,98]})
        for item in [old, score]:
            raw = gzip.compress(json.dumps(item).encode())
            best = compact.smallest(item,raw)
            self.assertLessEqual(len(best),len(raw))
            self.assertEqual(compact.load(best),item)
            self.assertEqual(compact.unpack(compact.pack(item)),item)
        legacy = gzip.compress(json.dumps(old).encode())
        self.assertLess(len(compact.smallest(old,legacy)),len(legacy))
        restored = compact.load(compact.smallest(score,raw))
        self.assertEqual(chip.midi(restored),chip.midi(score))
        for profile in chip.PROFILES:
            self.assertTrue(np.array_equal(chip.synth(restored,profile), chip.synth(score,profile)))

    def test_bass(self):
        t = np.arange(16000)/16000
        events = rhythm.bass_notes(np.sin(2*np.pi*55*t),120)
        self.assertEqual(events[0][2],33)
        self.assertEqual(rhythm.bass_notes(t*0,120),[])

    def test_kit(self):
        t = np.arange(16000)/16000
        kick = np.sin(2*np.pi*65*t)*np.exp(-45*t)
        self.assertEqual([n for _,_,n in rhythm.drums(kick,120)[0]], [36])
        combined = kick+.4*np.sin(2*np.pi*6000*t)*np.exp(-32*t)
        notes, levels = rhythm.drums(combined,120)
        self.assertIn(36,[n for _,_,n in notes])
        self.assertIn(42,[n for _,_,n in notes])
        self.assertEqual(len(notes),len(levels))
        self.assertEqual(rhythm.drums(t*0,120),([],[]))
