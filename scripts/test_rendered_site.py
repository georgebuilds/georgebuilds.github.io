"""Exercise the shipped JS using the Chrome installed on the Pages runner."""

import functools
import http.server
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class StudioBrowserTests(unittest.TestCase):
    def test_language_selection_and_bookmark(self):
        handler = functools.partial(QuietHandler, directory=ROOT)
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.shutdown)
            origin = f"http://127.0.0.1:{server.server_port}"
            with tempfile.TemporaryDirectory() as profile:
                for url, expected in [
                    ("/?lang=es", ">Software para gente curiosa<"),
                    ("/es/?lang=en", ">Software for curious people<"),
                    ("/?lang=es#article/persona-what-i-learned", "<h1>What I Learned Making Persona</h1>"),
                ]:
                    with self.subTest(url=url):
                        html = subprocess.check_output([
                            os.environ.get("CHROME_BIN", "google-chrome"), "--headless", "--no-sandbox",
                            "--disable-gpu", "--disable-background-networking",
                            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
                            "--user-data-dir=" + profile, "--virtual-time-budget=3000",
                            "--dump-dom", origin + url,
                        ], text=True, stderr=subprocess.DEVNULL, timeout=45)
                        self.assertIn(expected, html)
