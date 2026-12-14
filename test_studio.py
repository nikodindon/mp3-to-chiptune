import io
import json
import unittest
from unittest.mock import patch

import numpy as np

import chip
import studio
from expressive import midi_events


class Studio(unittest.TestCase):
    def test_chord(self):
        t = np.arange(16000)/16000
        x = sum(np.sin(2*np.pi*t*chip.frequency(n)) for n in (60, 64, 67))
        notes = studio.chords(studio.detect_guitar(x), 120, len(x))
        self.assertEqual({n for a, d, n in notes if a <= 96 < a+d}, {60,64,67})
        self.assertEqual(len(studio.chords([(0,1,n,1) for n in range(60,70)],120,len(x))), 4)

    def test_velocity_bends_and_render(self):
        t = np.arange(16000)/16000
        x = np.sin(2*np.pi*t*445)*np.where(t < .5, .15, .65)
        lead = [[0,96,69],[96,96,69]]
        dynamics = studio.expression(x, lead, 120)
        self.assertLess(dynamics[0][0], dynamics[1][0])
        self.assertTrue(dynamics[1][1])
        score = dict(version=3, ppq=96, bpm=120, samples16k=len(x), instrument="flute",
                     expression=dynamics, tracks=dict(lead=lead, bass=[],
                     pulse=[[0,180,60],[10,70,64],[20,120,67]], drums=[]))
        messages = midi_events(score, "lead", lead, 0, 192)
        self.assertIn((96,1,bytes([224,0,64])), messages)
        self.assertIn(bytes([192,73]), chip.midi(score))
        for profile in chip.PROFILES:
            self.assertTrue(chip.synth(score, profile).any())
        timbres = set()
        for instrument in studio.PROGRAMS:
            score["instrument"] = instrument
            timbres.add(chip.synth(score, "awe32").tobytes())
        self.assertEqual(len(timbres), 4)

    def test_review(self):
        def answer(i):
            return io.BytesIO(json.dumps({"choices":[{"message":{"content":
                json.dumps({"replace":[i]})}}]}).encode())
        args = ([[0,80,61]], [[0,80,60]], "http://localhost/v1", "test")
        with patch("urllib.request.urlopen", return_value=answer(0)):
            self.assertEqual(studio.review(*args), [[0,61,60]])
        with patch("urllib.request.urlopen", return_value=answer(5)):
            with self.assertRaises(ValueError):
                studio.review(*args)
