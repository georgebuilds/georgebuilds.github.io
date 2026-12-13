import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from archive_status import BADGE, BADGE_SLOT, github_archived, render


ROOT = Path(__file__).resolve().parents[1]


class ArchiveStatusTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.site = Path(temporary.name)
        self.sources = {}
        for name in ("index.html", "llms.txt"):
            self.sources[name] = (ROOT / name).read_text(encoding="utf-8")
            (self.site / name).write_text(self.sources[name], encoding="utf-8")

    def outputs(self):
        return tuple((self.site / name).read_text(encoding="utf-8") for name in self.sources)

    def test_current_state(self):
        render(self.site, lambda repo: repo in {"georgebuilds/kalos", "georgebuilds/wrangle"})
        html, notes = self.outputs()
        self.assertEqual(html.count(BADGE), 2)
        self.assertRegex(html, r'data-tool="kalos"[^\n]*\n(?:[^\n]*\n){0,5}\s*' + re.escape(BADGE))
        self.assertIn("### kalos — self-hosted coding agent orchestrator (archived)", notes)
        self.assertIn("[kalos repo (archived)]", notes)
        self.assertIn("### wrangle — multi-harness routing skill (archived)", notes)
        self.assertIn("[wrangle repo (archived)]", notes)

    def test_unarchive_and_archive(self):
        requested = []
        def lookup(repo):
            requested.append(repo)
            return repo in {"georgebuilds/wrangle", "georgebuilds/knopher", "georgebuilds/camavel"}

        render(self.site, lookup)
        html, notes = self.outputs()
        self.assertIn("georgebuilds/kalos", requested)
        self.assertEqual(len(requested), 12)
        self.assertRegex(html, r'data-tool="kalos"[^\n]*\n(?:[^\n]*\n){0,5}\s*'
                         r'<span class="tool-status status-inbound">')
        self.assertEqual(html.count(BADGE), 3)
        self.assertIn("tool.status.archived': 'archivado'", html)
        self.assertIn('data-i18n="tool.status.published">published', html)
        self.assertIn("### wrangle — multi-harness routing skill (archived)", notes)
        self.assertIn("- **Status:** Archived / Legacy", notes)
        self.assertIn("[knopher repo (archived)]", notes)
        self.assertIn("[camavel repo (archived)]", notes)
        self.assertNotIn("[kalos repo (archived)]", notes)
        self.assertIsNone(BADGE_SLOT.search(html))

    def test_failed_lookup_leaves_checkout_untouched(self):
        def lookup(repo):
            if repo == "georgebuilds/wrangle":
                raise RuntimeError("GitHub unavailable")
            return True

        with self.assertRaisesRegex(RuntimeError, "GitHub unavailable"):
            render(self.site, lookup)
        self.assertEqual(self.outputs(), tuple(self.sources.values()))

    def test_swapped_slots_rejected_before_lookup(self):
        swapped = {"degu": "kalos", "kalos": "degu"}
        html = re.sub(r"<!-- status:(degu|kalos) -->",
                      lambda match: f"<!-- status:{swapped[match[1]]} -->",
                      self.sources["index.html"])
        (self.site / "index.html").write_text(html, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "status slot"):
            render(self.site, lambda repo: self.fail(f"Unexpected lookup of {repo}"))

    def test_slot_cannot_close_outside_owning_card(self):
        html = re.sub(
            r"(<!-- status:kalos -->.*?)<!-- /status -->(.*?</a>)",
            lambda match: match[1] + match[2].replace("\n", "") + "<!-- /status -->",
            self.sources["index.html"],
            flags=re.DOTALL,
        )
        self.assertNotEqual(html, self.sources["index.html"])
        (self.site / "index.html").write_text(html, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "status slot"):
            render(self.site, lambda repo: self.fail(f"Unexpected lookup of {repo}"))

    @patch("archive_status.time.sleep")
    @patch("archive_status.subprocess.check_output")
    def test_retry_then_accept_explicit_unarchive(self, request, sleep):
        request.side_effect = [
            subprocess.CalledProcessError(1, "gh"),
            '{"full_name":"georgebuilds/kalos","archived":"false","private":false}',
            '{"full_name":"georgebuilds/kalos","archived":false,"private":false}',
        ]
        self.assertIs(github_archived("georgebuilds/kalos"), False)
        self.assertEqual(sleep.call_count, 2)

    @patch("archive_status.time.sleep")
    @patch("archive_status.subprocess.check_output")
    def test_reject_wrong_repository(self, request, sleep):
        request.return_value = '{"full_name":"someone/kalos","archived":false,"private":false}'
        with self.assertRaisesRegex(RuntimeError, "Could not confirm archive status for georgebuilds/kalos"):
            github_archived("georgebuilds/kalos")
        self.assertEqual(request.call_count, 3)
