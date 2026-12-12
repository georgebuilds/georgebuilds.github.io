#!/usr/bin/env python3
"""Apply GitHub archive status to the Pages checkout before uploading it."""

import json
import re
import subprocess
import time
from html.parser import HTMLParser
from pathlib import Path


BADGE = (
    '<span class="tool-status status-archived"><span class="dot"></span>'
    '<span data-i18n="tool.status.archived">archived</span></span>'
)
BADGE_SLOT = re.compile(r"<!-- status:([\w-]+) -->(.*?)<!-- /status -->")
PROJECT = re.compile(r"^### .+\n(?:(?!^#)[^\n]*\n)*", re.MULTILINE)
REPO = re.compile(r"^- \*\*Repo:\*\* https://github\.com/([\w.-]+/([\w.-]+))$", re.MULTILINE)


class StatusSlots(HTMLParser):
    def __init__(self):
        super().__init__()
        self.projects = []
        self.slugs = []
        self.open_slot = None

    def handle_starttag(self, tag, attrs):
        if tag not in ("a", "div"):
            return
        attrs = dict(attrs)
        project = attrs.get("data-tool") or attrs.get("data-framework") or attrs.get("data-archive-project")
        self.projects.append((tag, project))

    def handle_endtag(self, tag):
        if tag in ("a", "div") and self.projects and self.projects[-1][0] == tag:
            self.projects.pop()

    def handle_comment(self, data):
        marker = re.fullmatch(r" status:([\w-]+) ", data)
        if not marker and data != " /status ":
            return
        owner = next((entry for entry in reversed(self.projects) if entry[1]), None)
        if marker:
            slug = marker[1]
            if self.open_slot or not owner or slug != owner[1]:
                raise ValueError(f"Homepage status slot {slug} must open inside its project")
            self.open_slot = owner
        else:
            if not self.open_slot or owner is not self.open_slot:
                raise ValueError("Homepage status slot must close inside its owning project")
            self.slugs.append(owner[1])
            self.open_slot = None


def projects(notes):
    """Read the canonical repositories from the curated project entries."""
    repos = {}
    for section in PROJECT.finditer(notes):
        repo = REPO.search(section[0])
        if repo:
            full_name, slug = repo.groups()
            if slug in repos:
                raise ValueError(f"Duplicate portfolio repository name: {slug}")
            repos[slug] = full_name
    return repos


def github_archived(repo):
    for attempt in range(3):
        try:
            response = subprocess.check_output(
                ["gh", "api", f"repos/{repo}"], text=True, timeout=20
            )
            data = json.loads(response)
            if (
                isinstance(data, dict)
                and data.get("full_name") == repo
                and data.get("private") is False
                and type(data.get("archived")) is bool
            ):
                return data["archived"]
            raise ValueError("expected canonical public repository metadata with an archive flag")
        except (subprocess.SubprocessError, ValueError) as error:
            if attempt == 2:
                raise RuntimeError(f"Could not confirm archive status for {repo}: {error}") from error
            time.sleep(2 ** attempt)


def render(site, lookup=github_archived):
    homepage = site / "index.html"
    summary = site / "llms.txt"
    html = homepage.read_text(encoding="utf-8")
    notes = summary.read_text(encoding="utf-8")
    repos = projects(notes)
    slot_owners = StatusSlots()
    slot_owners.feed(html)
    slot_owners.close()
    slots = BADGE_SLOT.findall(html)
    expected = sorted(repos)
    if (
        not expected
        or slot_owners.open_slot
        or sorted(slug for slug, _ in slots) != expected
        or sorted(slot_owners.slugs) != expected
    ):
        raise ValueError("Homepage status slots must match the curated repository entries in llms.txt")

    # Resolve the entire snapshot before writing anything. Failed builds leave the
    # previously deployed snapshot live.
    archived = {slug for slug, repo in repos.items() if lookup(repo)}
    html = BADGE_SLOT.sub(lambda match: BADGE if match[1] in archived else match[2], html)

    def mark_project(match):
        section = match[0]
        repo = REPO.search(section)
        if not repo or repo[2] not in archived:
            return section
        heading, body = section.split("\n", 1)
        if "- **Status:** " in body:
            body = body.replace("- **Status:** ", "- **Status:** Archived / ", 1)
        else:
            body = "- **Status:** Archived\n" + body
        return heading + " (archived)\n" + body

    notes = PROJECT.sub(mark_project, notes)
    for slug in sorted(archived):
        repo = re.escape(repos[slug])
        notes = re.sub(rf"(?m)^- \[([^\n]+)\]\(https://github\.com/{repo}\)$",
                       r"- [\1 (archived)](https://github.com/" + repos[slug] + ")", notes)

    homepage.write_text(html, encoding="utf-8")
    summary.write_text(notes, encoding="utf-8")


if __name__ == "__main__":
    render(Path(__file__).resolve().parents[1])
