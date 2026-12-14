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

    def test_crepe_boundaries(self):
        from crepe_pitch import prepare
        from vocal import segment, disagreements
        x = np.ones(16000, dtype=np.float32)
        hz = np.full(101, 440.)
        hz[75:] = np.nan
        confidence = np.ones(101)
        confidence[:25] = .05
        pitch, voiced = prepare(x, hz, confidence)
        self.assertEqual(segment(pitch, voiced, len(x), 120), [[48, 96, 69]])
        self.assertFalse(prepare(x*0, hz, confidence)[1].any())
        self.assertEqual(disagreements([[0, 192, 69]], [[0, 96, 70]], 120, len(x)),
                         [(0, .5)])

    def test_neural_route(self):
        from unittest.mock import patch
        x = phrase()
        score = dict(version=2, ppq=96, bpm=135, samples16k=len(x),
                     tracks=dict(lead=[], bass=[[0, 50, 45]], pulse=[], drums=[]))
        with patch("crepe_pitch.track", return_value=(np.full(100, 65.), np.ones(100, bool))):
            result = refine(score, x, "crepe")
        self.assertEqual(result["tracks"]["lead"], [[0, 216, 65]])
        self.assertEqual(result["tracks"]["bass"], score["tracks"]["bass"])
