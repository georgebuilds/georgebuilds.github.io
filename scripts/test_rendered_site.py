"""Exercise the shipped JS using the Chrome installed on the Pages runner."""

import functools
import http.server
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class StudioBrowserTests(unittest.TestCase):
    def test_language_selection_and_bookmark(self):
        handler = functools.partial(QuietHandler, directory=ROOT)
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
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
            finally:
                server.shutdown()
                thread.join()

    def test_server_shutdown_precedes_socket_close(self):
        stub_html = (
            ">Software para gente curiosa<"
            ">Software for curious people<"
            "<h1>What I Learned Making Persona</h1>"
        )
        for label, check_output_kwargs, expect_success in [
            ("normal", {"return_value": stub_html}, True),
            ("error", {"side_effect": RuntimeError("browser failed")}, False),
        ]:
            with self.subTest(case=label):
                events = []
                thread_errors = []
                original_excepthook = threading.excepthook

                class RecordingServer(http.server.ThreadingHTTPServer):
                    def serve_forever(self, poll_interval=0.5):
                        try:
                            super().serve_forever(poll_interval=poll_interval)
                        finally:
                            events.append("serve_forever_done")

                    def shutdown(self):
                        events.append("shutdown")
                        super().shutdown()

                    def server_close(self):
                        events.append("server_close")
                        super().server_close()

                threading.excepthook = thread_errors.append
                try:
                    with (
                        mock.patch.object(http.server, "ThreadingHTTPServer", RecordingServer),
                        mock.patch.object(subprocess, "check_output", **check_output_kwargs),
                    ):
                        result = unittest.TestResult()
                        StudioBrowserTests("test_language_selection_and_bookmark").run(result)
                finally:
                    threading.excepthook = original_excepthook

                self.assertEqual(result.wasSuccessful(), expect_success)
                self.assertEqual(events, ["shutdown", "serve_forever_done", "server_close"])
                self.assertEqual(thread_errors, [])
