#!/usr/bin/env python3
"""Apply GitHub archive status to the Pages checkout before uploading it."""

import json
import re
import subprocess
import time
from pathlib import Path


BADGE = (
    '<span class="tool-status status-archived"><span class="dot"></span>'
    '<span data-i18n="tool.status.archived">archived</span></span>'
)
BADGE_SLOT = re.compile(r"<!-- status:([\w-]+) -->(.*?)<!-- /status -->")
PROJECT = re.compile(r"^### .+\n(?:(?!^#)[^\n]*\n)*", re.MULTILINE)
REPO = re.compile(r"^- \*\*Repo:\*\* https://github\.com/([\w.-]+/([\w.-]+))$", re.MULTILINE)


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
    slots = BADGE_SLOT.findall(html)
    if not repos or sorted(slug for slug, _ in slots) != sorted(repos):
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
