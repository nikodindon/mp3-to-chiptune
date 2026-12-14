import unittest
import numpy as np

import chip
from vocal import vocal_notes, refine


def phrase():
    t = np.arange(8000)/chip.RATE
    chunks = []
    for note in (57, 69, 70, 67, 67):
        hz = chip.frequency(note + .63*np.sin(2*np.pi*6*t))
        phase = np.cumsum(hz)*2*np.pi/chip.RATE
        x = .22*np.sin(phase)+.42*np.sin(2*phase)+.14*np.sin(3*phase)
        chunks.extend([x, np.zeros(1920)])
    return np.concatenate(chunks)


class Vocal(unittest.TestCase):
    def test_phrase(self):
        x = phrase()
        score = dict(version=2, ppq=96, bpm=135, samples16k=len(x),
                     tracks=dict(lead=[], bass=[[0, 50, 45]], pulse=[], drums=[]))
        result = refine(score, x)
        self.assertEqual([p for _, _, p in result["tracks"]["lead"]], [57,69,70,67,67])
        self.assertEqual(score["tracks"]["lead"], [])
        for name in ("bass", "pulse", "drums"):
            self.assertEqual(result["tracks"][name], score["tracks"][name])
        with self.assertRaises(ValueError):
            refine(score, x[:-4000])
        self.assertEqual(vocal_notes(np.zeros(chip.RATE), 135), [])
