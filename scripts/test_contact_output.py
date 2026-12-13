import unittest

from check_contact_output import contains_contact, CONTACTS


class ContactOutputTests(unittest.TestCase):
    def test_shipped_encodings(self):
        for separator in ("@", "&#64;", "&#x40;", "&commat;", "%40", r"\u0040",
                          r"\x40", r"\u{40}", "%26%2364%3B"):
            with self.subTest(separator=separator):
                data = CONTACTS[0].replace("@", separator).encode()
                self.assertTrue(contains_contact(data))
        self.assertFalse(contains_contact(b"https://georgebuilds.github.io/about/george/"))
