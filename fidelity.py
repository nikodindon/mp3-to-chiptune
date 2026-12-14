"""Optional guitar tracking for saturated, sustained sounds."""
import numpy as np


def runs(mask):
    return np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)


def guitar(x):
    # 128 ms window, 20 ms hop. Estimate peaks between FFT bins.
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, 1024), 2048)[::320]
    levels = np.zeros((len(frames), 50))
    window = np.hanning(2048)
    for i in range(0, len(frames), 128):
        spectra = abs(np.fft.rfft(frames[i:i+128]*window, 8192))
        for j, s in enumerate(spectra):
            peaks = np.flatnonzero((s[32:590] > s[31:589]) & (s[32:590] >= s[33:591]))+32
            if not len(peaks):
                continue
            top = s[peaks].max()
            if top < .01:
                continue
            # Ascending frequency: a stronger overtone cannot hide its parent.
            roots = []
            for k in peaks[s[peaks] >= .15*top]:
                shift = .5*(s[k+1]-s[k-1])/max(1e-8, 2*s[k]-s[k-1]-s[k+1])
                hz = (k+shift)*16000/8192
                note = round(69+12*np.log2(hz/440))
                if not 36 <= note <= 85:
                    continue
                parent = next((n for f,n in roots if round(hz/f) >= 2
                               and abs(hz/f-round(hz/f)) < .018*round(hz/f)), None)
                if parent is not None:
                    levels[i+j, parent-36] += .35*s[k]
                else:
                    roots.append((hz,note))
                    levels[i+j,note-36] = max(levels[i+j,note-36], s[k])
    peak = levels.max(1)
    floor = max(.01, np.percentile(peak, 95)*.065)
    for col, curve in enumerate(levels.T):
        active = curve >= np.maximum(floor, .27*peak)
        # Bridge masking by another note, never a genuine silence or fresh onset.
        for a,b in runs(~active):
            if a and b < len(curve) and b-a <= 3 and peak[a:b].min() > floor:
                if curve[a:b].min() >= .12*min(curve[a-1], curve[b]):
                    active[a:b] = True
        for a,b in runs(active):
            if b-a < 5:
                continue
            # Split repeated picking after a pronounced dip in the same pitch.
            cuts = [a]
            for k in range(a+3,b-3):
                if (k-cuts[-1] >= 5 and b-k >= 5 and curve[k] == curve[k-2:k+3].min()
                        and curve[k] < .38*min(curve[k-3], curve[k+3])):
                    cuts.append(k)
            for left,right in zip(cuts,cuts[1:]+[b]):
                yield left/50, right/50, col+36, float(curve[left:right].mean())


def smooth(points, bpm):
    """Suppress isolated excursions while retaining continuous bends."""
    if len(points) < 3:
        return points
    fixed = [points[0]]
    for (a,x),(b,y),(c,z) in zip(points, points[1:], points[2:]):
        if abs(x-z) <= 24 and abs(y-x) > 60 and (c-a)*60 <= .085*bpm*96:
            y = round((x+z)/2)
        fixed.append([b,y])
    return fixed+[points[-1]]
