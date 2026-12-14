import http.client
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path

import numpy as np

import chip
import compact
import mixer


class Mixer(unittest.TestCase):
    def test_gain(self):
        score = compact.load((mixer.ROOT/"examples/score.chip").read_bytes())
        score["samples16k"] = 32000
        for profile in chip.PROFILES:
            raw = chip.synth(score, profile, raw=True)
            parts = mixer.split(score, profile)
            pcm = sum(x.astype(float) for x in parts.values())
            gain = np.sum(pcm*raw)/np.sum(raw.astype(float)**2)
            self.assertLess(float(abs(pcm-raw*gain).max()), 5, profile)
            self.assertTrue(all(v.shape == raw.shape for v in parts.values()))

    def test_local_imports(self):
        with tempfile.TemporaryDirectory() as tmp, mixer.ThreadingHTTPServer(
                ("127.0.0.1", 0), mixer.Handler) as server:
            server.jobs = mixer.Jobs(Path(tmp))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            def call(path, body=None, headers=None, status=200):
                conn = http.client.HTTPConnection(*server.server_address, timeout=15)
                conn.request("GET" if body is None else "POST", path, body, headers or {})
                response = conn.getresponse()
                data = response.read()
                conn.close()
                self.assertEqual(response.status, status, data[:500])
                return data
            try:
                call("/", headers={"Host":"external.invalid"}, status=403)
                call("/build", b"", status=403)
                self.assertIn(b"CHIP Studio",call("/"))
                for kind, path in (("score","/demo"), ("audio","/original")):
                    body = call(path)
                    config = {"X-Chip":json.dumps({"profile":"awe32","compact":True,
                                                  "files":{kind:len(body)}})}
                    key = json.loads(call("/build",body,config))["key"]
                    base = "/"+key+"/"
                    server.jobs.process.wait(timeout=45)
                    self.assertTrue(json.loads(call(base+"status")).get("ready"))
                    self.assertEqual(call(base+"lead.wav")[:4],b"RIFF")
                    self.assertEqual(call(base+"song.mid")[:4],b"MThd")
                    self.assertEqual(compact.load(call(base+"score.chip"))["version"],
                                     1 if kind=="score" else 2)
                    self.assertEqual(json.loads(call("/build",body,config))["key"], key)
                    self.assertIsNone(server.jobs.process)
            finally:
                server.jobs.stop()
                server.shutdown()
                thread.join()

    def test_dotenv(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/".env"
            self.assertEqual(mixer.settings(path,{})["CHIP_HOST"],"127.0.0.1")
            path.write_text('CHIP_HOST="0.0.0.0" # LAN\nCHIP_PORT=1234\nCHIP_OPEN_BROWSER=false')
            cfg = mixer.settings(path, {"CHIP_PORT":"9876"})
            self.assertEqual(cfg,dict(CHIP_HOST="0.0.0.0", CHIP_PORT="9876", CHIP_OPEN_BROWSER="false"))

    def test_wildcard(self):
        with mixer.ThreadingHTTPServer(("0.0.0.0",0), mixer.Handler) as server:
            thread = threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                for origin, expected in [("http://127.0.0.2:"+str(server.server_port),200),
                                         ("http://external.invalid",403)]:
                    conn = http.client.HTTPConnection("127.0.0.2",server.server_port,timeout=5)
                    conn.request("GET","/",headers={"Origin":origin})
                    response = conn.getresponse()
                    self.assertEqual(response.status,expected)
                    response.read()
                    conn.close()
            finally:
                server.shutdown()
                thread.join()
