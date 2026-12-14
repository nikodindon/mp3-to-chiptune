"""Lossless CHIP container. Compare legacy gzip with columnar integer streams."""
import gzip
import json
import lzma
import zlib

MAGIC = b"CHP1"


def put(out, value):
    if value < 0:
        raise ValueError("Entier négatif")
    while value >= 128:
        out.append((value & 127) | 128)
        value >>= 7
    out.append(value)


def pack(score):
    meta = dict(score)
    tracks = meta.pop("tracks")
    meta["tracks"] = list(tracks)
    expression = meta.pop("expression", None)
    if expression is not None:
        meta["expression"] = len(expression)
    out = bytearray(json.dumps(meta, separators=(",", ":")).encode()+b"\n")
    for events in tracks.values():
        put(out, len(events))
        last = 0
        for start, _, _ in events:
            put(out, start-last)
            last = start
        for _, duration, _ in events:
            put(out, duration)
        out.extend(n for _, _, n in events)
    if expression is not None:
        out.extend(v for v, _ in expression)
        for _, points in expression:
            put(out, len(points))
        for _, points in expression:
            last = 0
            for offset, _ in points:
                put(out, offset-last)
                last = offset
        for _, points in expression:
            for _, cents in points:
                put(out, 2*abs(cents)-(cents < 0))
    return bytes(out)


def unpack(raw):
    header, data = raw.split(b"\n", 1)
    score = json.loads(header)
    it = iter(data)

    def get():
        n = 0
        for shift in range(0, 64, 7):
            byte = next(it)
            n |= (byte & 127) << shift
            if byte < 128:
                return n
        raise ValueError("Entier CHIP invalide")

    def cumulative(count):
        result = []
        current = 0
        for _ in range(count):
            current += get()
            result.append(current)
        return result

    tracks = {}
    for name in score["tracks"]:
        count = get()
        starts = cumulative(count)
        lengths = [get() for _ in range(count)]
        tracks[name] = [[a, b, next(it)] for a, b in zip(starts, lengths)]
    score["tracks"] = tracks
    if "expression" in score:
        velocities = [next(it) for _ in range(score["expression"])]
        counts = [get() for _ in velocities]
        times = [cumulative(n) for n in counts]
        def signed():
            n = get()
            return -(n//2+1) if n & 1 else n//2
        score["expression"] = [[v, [[t, signed()] for t in offsets]]
                               for v, offsets in zip(velocities, times)]
    if next(it, None) is not None:
        raise ValueError("Données CHIP en trop")
    return score


def load(raw):
    if not raw.startswith(MAGIC):
        return json.loads(gzip.decompress(raw) if raw.startswith(b"\x1f\x8b") else raw)
    try:
        if raw[4] == 0:
            return unpack(zlib.decompress(raw[5:]))
        if raw[4] == 1:
            return unpack(lzma.decompress(raw[5:]))
    except (IndexError, StopIteration, zlib.error, lzma.LZMAError) as exc:
        raise ValueError("Fichier CHIP endommagé") from exc
    raise ValueError("Codec CHIP inconnu")


def smallest(score, legacy):
    payload = pack(score)
    best = min(legacy, MAGIC+b"\0"+zlib.compress(payload, 9),
               MAGIC+b"\1"+lzma.compress(payload, preset=6), key=len)
    restored = load(best)
    if restored != score or list(restored["tracks"]) != list(score["tracks"]):
        raise ValueError("Échec du contrôle de la partition")
    return best
