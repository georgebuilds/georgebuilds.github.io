import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DiscoveryTests(unittest.TestCase):
    def test_discovery_files_agree_with_homepage_canonical_url(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        canonical = re.search(r'<link rel="canonical" href="([^"]+)"', html)[1]
        sitemap = ET.parse(ROOT / "sitemap.xml")
        locations = sitemap.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
        self.assertTrue(locations)
        self.assertEqual(locations[0].text, canonical)
        self.assertTrue(all(location.text.startswith(canonical) for location in locations))
        self.assertIn(f"Sitemap: {canonical}sitemap.xml", (ROOT / "robots.txt").read_text())
        self.assertIn(f"Canonical: {canonical}.well-known/security.txt",
                      (ROOT / ".well-known/security.txt").read_text())
        self.assertIn(f"[George Builds portfolio]({canonical})", (ROOT / "llms.txt").read_text())
