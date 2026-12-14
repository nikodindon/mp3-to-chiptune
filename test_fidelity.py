import unittest
import numpy as np

import chip
import fidelity
import studio


class Fidelity(unittest.TestCase):
    def events(self, x, detector=fidelity.guitar):
        return studio.chords(detector(x), 120, len(x))

    def test_strong_overtones(self):
        t = np.arange(16000)/16000
        p = 2*np.pi*110*t
        x = .24*np.sin(p)+.52*np.sin(2*p)+.34*np.sin(3*p)
        self.assertEqual(self.events(x), [[0,192,45]])
        self.assertGreater(len(self.events(x, studio.detect_guitar)), 1)

    def test_hold_and_rest(self):
        t = np.arange(16000)/16000
        x = .4*np.sin(2*np.pi*220*t)
        x[7600:8400] *= .35
        x += np.sin(2*np.pi*330*t)
        self.assertEqual(sorted(n for _,_,n in self.events(x)), [57,64])
        x[6000:10000] = 0
        self.assertEqual(len(self.events(x)), 4)

    def test_triad(self):
        t = np.arange(16000)/16000
        x = sum(np.sin(2*np.pi*chip.frequency(n)*t) for n in (60,64,67))
        self.assertEqual(sorted(n for _,_,n in self.events(x)), [60,64,67])

    def test_bends(self):
        self.assertEqual(fidelity.smooth([[0,10],[6,112],[13,12]],135)[1], [6,11])
        slide = [[0,0],[6,70],[13,110]]
        self.assertEqual(fidelity.smooth(slide,135), slide)
