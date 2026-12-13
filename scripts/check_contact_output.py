"""Check the assembled Pages artifact for known contact addresses."""

import base64
import html
import re
import sys
from pathlib import Path
from urllib.parse import unquote


# Keep the inventory independent of current page configuration to catch old copies.
CONTACTS = [base64.b64decode("Z2VvcmdlQGdlb3JnZWJ1aWxkcy5jb20=").decode("ascii")]
JS_ESCAPE = re.compile(r"\\(?:x([a-f0-9]{2})|u([a-f0-9]{4})|u\{([a-f0-9]{1,6})\})", re.I)


def decode_escape(match):
    code = int(next(group for group in match.groups() if group), 16)
    return chr(code) if code <= 0x10ffff else match[0]


def contains_contact(data):
    text = data.decode("utf-8", errors="replace")
    for _ in range(3):
        if any(address in text.lower() for address in CONTACTS):
            return True
        decoded = JS_ESCAPE.sub(decode_escape, html.unescape(unquote(text)))
        if decoded == text:
            break
        text = decoded
    return any(address in text.lower() for address in CONTACTS)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if not (root / "index.html").is_file():
        sys.exit("Pages artifact is missing")
    failures = [path.relative_to(root) for path in root.rglob("*")
                if path.is_file() and contains_contact(path.read_bytes())]
    for path in failures:
        print(f"Contact address in {path}", file=sys.stderr)
    sys.exit(bool(failures))
