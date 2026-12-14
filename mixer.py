"""CHIP Studio 0.5. Local loopback UI and cancellable rendering worker."""
import argparse
import gzip
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import wave
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

import chip
import compact
import transcription

ROOT = Path(__file__).resolve().parent
PARTS = ("lead", "pulse", "bass", "drums")
OUTPUTS = {n+".wav" for n in PARTS} | {"score.chip", "song.mid", "info.json"}
INPUTS = {"audio", "score", "vocals", "bass", "guitar", "drums", "other"}


def split(score, profile):
    """The existing bus effects are linear. Sum their wet contributions at unity."""
    parts = {}
    for name in PARTS:
        single = dict(score, tracks={k: v if k == name else [] for k,v in score["tracks"].items()})
        parts[name] = chip.synth(single, profile, raw=True)
    total = sum(parts.values())
    peak = max(.01, float(abs(total).max()), *(float(abs(x).max()) for x in parts.values()))
    gain = 30000/peak
    return {k: (v*gain).astype("<i2") for k,v in parts.items()}


def build(folder, opts):
    def stage(label):
        (folder/"stage").write_text(label, encoding="utf-8")

    profile = opts["profile"]
    if profile not in chip.PROFILES:
        raise ValueError("Profil inconnu")
    if (folder/"score").exists():
        stage("Lecture de la partition")
        score = compact.load((folder/"score").read_bytes())
    else:
        stage("Décodage audio")
        src = folder/"audio"
        stereo = chip.decode(src, channels=2)
        stems = None
        if opts.get("demucs"):
            stage("Séparation Demucs")
            device = opts["device"]
            segment = int(opts["segment"])
            if device not in ("cpu", "cuda") or segment not in (2,4,6):
                raise ValueError("Réglages Demucs invalides")
            # Provide an actual PCM WAV even when the uploaded source is MP3.
            with wave.open(str(folder/"mix.wav"), "wb") as stream:
                stream.setparams((2, 2, chip.RATE, 0, "NONE", ""))
                stream.writeframes((np.clip(stereo,-1,1)*32767).astype("<i2").tobytes())
            subprocess.run([sys.executable, "-m", "demucs", "-n", "htdemucs_6s",
                            "-d", device, "--segment", str(segment), "-o", str(folder),
                            str(folder/"mix.wav")], check=True)
            stems = folder/"htdemucs_6s"/"mix"
        elif (folder/"vocals.wav").exists():
            stems = folder
        stage("Transcription des quatre pistes")
        bpm = float(opts["bpm"]) if opts.get("bpm") else None
        if bpm is not None and not 40 <= bpm <= 240:
            raise ValueError("Tempo hors limites")
        tracks = transcription.read_stems(stems, chip.decode, len(stereo)) if stems else None
        score = transcription.transcribe(stereo, bpm, tracks)
        if opts.get("fidelity"):
            if not stems:
                raise ValueError("Les pistes Demucs sont requises pour le mode fidélité")
            from rhythm import enhance
            from studio import chords, expression
            from fidelity import guitar
            score["tracks"]["pulse"] = chords(guitar(tracks["guitar"]), score["bpm"], len(stereo))
            score.update(version=3, faithful=True, instrument="flute",
                         expression=expression(tracks["vocals"], score["tracks"]["lead"], score["bpm"], True))
            enhance(score, stems, chip.decode)
        del stereo, tracks
    if (score["version"] not in (1,2,3) or set(score["tracks"]) != set(PARTS)
            or not 0 < score["samples16k"] <= 16000*900 or not 20 <= score["bpm"] <= 400):
        raise ValueError("Partition incompatible ou durée supérieure à 15 minutes")
    stage("Synthèse et calcul du gain commun")
    parts = split(score, profile)
    for name, data in parts.items():
        with wave.open(str(folder/(name+".wav")), "wb") as stream:
            stream.setparams((data.ndim, 2, chip.OUT, 0, "NONE", ""))
            stream.writeframes(data.tobytes())
    stage("Préparation du mix")
    raw = json.dumps(score, separators=(",", ":")).encode()
    encoded = gzip.compress(raw, mtime=0)
    if opts.get("compact"):
        encoded = compact.smallest(score, encoded)
    (folder/"score.chip").write_bytes(encoded)
    (folder/"song.mid").write_bytes(chip.midi(score))
    (folder/"info.json").write_text(json.dumps(dict(bpm=score["bpm"], profile=profile,
                                                    version=score["version"], size=len(encoded))))


class Jobs:
    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()
        self.process = None
        self.current = None

    def stop(self):
        if self.process and self.process.poll() is None:
            if os.name == "posix":
                try:
                    os.killpg(self.process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            else:
                self.process.kill()
            self.process.wait()
        self.process = None

    def start(self, opts, stream, length):
        sizes = opts.pop("files")
        if (not sizes or set(sizes)-INPUTS or any(type(n) != int or n <= 0 for n in sizes.values())
                or sum(sizes.values()) != length or length > 1024**3):
            raise ValueError("Entrée vide, incorrecte ou supérieure à 1 Gio")
        with tempfile.TemporaryDirectory(dir=self.path) as tmp:
            work = Path(tmp)
            config = json.dumps(opts, sort_keys=True)
            digest = hashlib.sha256(config.encode())
            (work/"config").write_text(config)
            for name, size in sizes.items():
                target = name if name in ("score","audio") else name+".wav"
                digest.update(f"{name}:{size}:".encode())
                with (work/target).open("wb") as out:
                    while size:
                        data = stream.read(min(size, 1024**2))
                        if not data:
                            raise ValueError("Import interrompu")
                        digest.update(data)
                        out.write(data)
                        size -= len(data)
            key = digest.hexdigest()
            folder = self.path/key
            with self.lock:
                self.stop()
                self.current = folder
                if not (folder/"done").exists():
                    shutil.rmtree(folder, ignore_errors=True)
                    work.rename(folder)
                    with (folder/"log").open("wb") as log:
                        self.process = subprocess.Popen([sys.executable, str(Path(__file__).resolve()),
                            "--worker", str(folder)], stdout=log, stderr=log, start_new_session=os.name=="posix")
                return key

    def status(self, folder):
        with self.lock:
            if (folder/"done").exists():
                return {"ready": True}
            if folder != self.current or not self.process:
                return {"error": "Import annulé"}
            if self.process.poll() is not None:
                return {"error": (folder/"log").read_text(errors="replace")[-500:] or "Conversion interrompue"}
            stage = folder/"stage"
            return {"stage": stage.read_text() if stage.exists() else "Préparation"}


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, mime="application/json", status=200):
        if isinstance(body, dict):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        # On wildcard binds, validate the actual destination of this connection.
        address, port = self.connection.getsockname()[:2]
        names = {address}
        if address == "127.0.0.1":
            names.add("localhost")
        hosts = {f"{name}:{port}" for name in names}
        if port == 80:
            hosts.update(names)
        host = self.headers.get("Host", "")
        return host in hosts and self.headers.get("Origin", "http://"+host) == "http://"+host

    def do_POST(self):
        if not self.allowed() or "X-Chip" not in self.headers:
            return self.send_error(403)
        jobs = self.server.jobs
        try:
            if self.path == "/build":
                key = jobs.start(json.loads(self.headers["X-Chip"]), self.rfile, int(self.headers["Content-Length"]))
                self.reply({"key": key})
            elif self.path == "/cancel":
                with jobs.lock:
                    jobs.stop()
                self.reply({})
            else:
                self.send_error(404)
        except (ValueError, KeyError, TypeError) as exc:
            self.reply({"error": str(exc)}, status=400)

    def do_GET(self):
        if not self.allowed():
            return self.send_error(403)
        files = {"/": ("web/index.html","text/html; charset=utf-8"),
                 "/mix.js": ("web/mix.js","text/javascript"), "/style.css": ("web/style.css","text/css"),
                 "/demo": ("examples/score.chip","application/octet-stream"),
                 "/original": ("examples/demo.mp3","audio/mpeg")}
        if self.path == "/initial":
            initial = getattr(self.server, "initial", None)
            return self.reply({"title":initial.stem if initial else None})
        if self.path == "/example":
            return self.reply((ROOT/"examples/score.chip").read_bytes(), "application/octet-stream")
        if self.path == "/demo" and getattr(self.server, "initial", None):
            return self.reply(self.server.initial.read_bytes(), "application/octet-stream")
        if self.path in files:
            path, mime = files[self.path]
            return self.reply((ROOT/path).read_bytes(), mime)
        parts = self.path.split("/")
        if len(parts)==3 and len(parts[1])==64 and all(c in "0123456789abcdef" for c in parts[1]):
            folder = self.server.jobs.path/parts[1]
            if parts[2]=="status":
                return self.reply(self.server.jobs.status(folder))
            if parts[2] in OUTPUTS and (folder/"done").exists():
                return self.reply((folder/parts[2]).read_bytes(), "application/octet-stream")
        self.send_error(404)


def settings(path, env):
    values = {"CHIP_HOST": "127.0.0.1", "CHIP_PORT": "8765", "CHIP_OPEN_BROWSER": "true"}
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.partition("#")[0].partition("=")
            if sep and key.strip() in values:
                values[key.strip()] = value.strip().strip(chr(34)+chr(39))
    return {k: env.get(k, v) for k, v in values.items()}


def ipv4(value):
    return str(ipaddress.IPv4Address(value))


if __name__ == "__main__":
    config = settings(ROOT/".env", os.environ)
    parser = argparse.ArgumentParser()
    parser.add_argument("score", nargs="?", type=Path, help="Partition CHIP à ouvrir")
    parser.add_argument("--host", type=ipv4, default=config["CHIP_HOST"], help="Adresse IPv4")
    parser.add_argument("--port", type=int, default=config["CHIP_PORT"])
    parser.add_argument("--browser", action=argparse.BooleanOptionalAction,
                        default=config["CHIP_OPEN_BROWSER"].lower() in ("1", "true", "yes", "on"))
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        build(args.worker, json.loads((args.worker/"config").read_text()))
        (args.worker/"done").touch()
    else:
        if not 0 <= args.port <= 65535:
            parser.error("Port attendu entre 0 et 65535")
        with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer((args.host, args.port), Handler) as server:
            if args.score and (not args.score.is_file() or args.score.suffix.lower() != ".chip"):
                parser.error("Indiquer une partition .chip existante")
            server.initial = args.score
            server.jobs = Jobs(Path(tmp))
            local = "127.0.0.1" if args.host == "0.0.0.0" else args.host
            url = f"http://{local}:{server.server_port}"
            print(f"Écoute sur {args.host}:{server.server_port}", flush=True)
            if not ipaddress.IPv4Address(args.host).is_loopback:
                print("Accès sans authentification. Utiliser uniquement sur un réseau de confiance.", flush=True)
            print("CHIP Studio", url, flush=True)
            if args.browser:
                webbrowser.open(url)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                server.jobs.stop()
