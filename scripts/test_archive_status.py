import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from archive_status import GROUP, LANTERN, LANTERN_ROW, ROW, github_archived, render


ROOT = Path(__file__).resolve().parents[1]


class ArchiveStatusTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.site = Path(temporary.name)
        (self.site / "es").mkdir()
        self.sources = {}
        for name in ("index.html", "es/index.html", "llms.txt"):
            self.sources[name] = (ROOT / name).read_text(encoding="utf-8")
            (self.site / name).write_text(self.sources[name], encoding="utf-8")

    def outputs(self):
        return tuple((self.site / name).read_text(encoding="utf-8") for name in self.sources)

    def test_current_state(self):
        render(self.site, lambda repo: repo in {"georgebuilds/kalos", "georgebuilds/wrangle"})
        self.assertEqual(self.outputs(), tuple(self.sources.values()))

    def test_move_rows_and_update_index_without_touching_other_markup(self):
        archived = {"wrangle", "knopher", "camavel"}
        lookup = lambda repo: repo.split("/")[1] in archived
        render(self.site, lookup)
        html, es_html, notes = self.outputs()
        for source_name, page in (("index.html", html), ("es/index.html", es_html)):
            groups = {group[2]: {row[1] for row in ROW.finditer(group[3])}
                      for group in GROUP.finditer(page)}
            self.assertEqual(groups["archive"], archived)
            self.assertIn("kalos", groups["tools"])
            lantern = [row[1] for section in LANTERN.finditer(page)
                       for row in LANTERN_ROW.finditer(section[2])]
            self.assertEqual(lantern, ["lantern-wei"])
            strip_rows = lambda doc: GROUP.sub(lambda g: g[1] + g[4], doc)
            self.assertEqual(strip_rows(page), strip_rows(self.sources[source_name]))
            self.assertEqual(sorted(m[0] for m in ROW.finditer(page)),
                             sorted(m[0] for m in ROW.finditer(self.sources[source_name])))
        self.assertIn("[camavel](https://github.com/georgebuilds/camavel) (archived)", notes)
        self.assertNotIn("[kalos](https://github.com/georgebuilds/kalos) (archived)", notes)
        render(self.site, lookup)
        self.assertEqual(self.outputs(), (html, es_html, notes))

    def test_lantern_umbrella_mismatch_rejected_before_lookup(self):
        html = self.sources["index.html"].replace('data-project="lantern-wei"', 'data-project="repo-watch"')
        (self.site / "index.html").write_text(html, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "project rows"):
            render(self.site, lambda repo: self.fail(f"Unexpected lookup of {repo}"))

    def test_lantern_archive_updates_llms_without_altering_umbrella_markup(self):
        render(self.site, lambda repo: repo == "georgebuilds/lantern-wei")
        html, es_html, notes = self.outputs()
        self.assertIn("[lantern-wei](https://github.com/georgebuilds/lantern-wei) (archived)", notes)
        self.assertIn('data-project="lantern-wei"', html)
        self.assertIn('data-project="lantern-wei"', es_html)

    def test_failed_lookup_leaves_checkout_untouched(self):
        def lookup(repo):
            if repo == "georgebuilds/wrangle":
                raise RuntimeError("GitHub unavailable")
            return True

        with self.assertRaisesRegex(RuntimeError, "GitHub unavailable"):
            render(self.site, lookup)
        self.assertEqual(self.outputs(), tuple(self.sources.values()))

    def test_invalid_directory_rejected_before_lookup(self):
        html = self.sources["index.html"].replace('data-project="kalos"', 'data-project="degu"')
        (self.site / "index.html").write_text(html, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "project rows"):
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
