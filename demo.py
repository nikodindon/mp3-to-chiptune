"""Generate an original 16-second test phrase with known notes."""
import subprocess
from pathlib import Path

import numpy as np

from chip import RATE, frequency

MELODY = [69,72,76,79,76,72,71,72, 69,72,77,81,79,77,76,72,
          67,71,74,79,83,79,76,74, 72,71,69,64,67,71,72,69]


def demo(path):
    t = np.arange(RATE//4)/RATE
    pieces = []
    for i, note in enumerate(MELODY*2):
        bass = [45,41,43,45][i//8 % 4]
        phase = 2*np.pi*t*frequency(note)
        y = .4*np.sin(phase)+.09*np.sin(2*phase)
        y += .26*np.sin(2*np.pi*t*frequency(bass))
        if i%2 == 0:
            y += .25*np.sin(2*np.pi*73*t)*np.exp(-45*t)
        pieces.append(y*np.minimum(t*400, 1)*np.exp(-t*7))
    subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(RATE),
                    "-ac", "1", "-i", "-", "-b:a", "96k", "-n", str(path)],
                   input=np.concatenate(pieces).astype("<f4").tobytes(), check=True)


if __name__ == "__main__":
    demo(Path("demo.mp3"))
