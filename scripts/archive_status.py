#!/usr/bin/env python3
"""Apply GitHub archive status to the Pages checkout before uploading it."""

import json
import re
import subprocess
import time
from pathlib import Path


REPO = re.compile(
    r"^- \[([\w-]+)\]\(https://github\.com/(georgebuilds/\1)\)(?: \(archived\))?$",
    re.MULTILINE,
)
GROUP = re.compile(r'(<ul (?:class="archive-links" )?data-group="([\w-]+)">)(.*?)(</ul>)', re.DOTALL)
ROW = re.compile(r'<li><a data-project="([\w-]+)" data-group="([\w-]+)" [^>]*>.*?</a></li>', re.DOTALL)
LANTERN = re.compile(r'(<section class="lantern-umbrella" id="lantern"[^>]*>)(.*?)(</section>)', re.DOTALL)
LANTERN_ROW = re.compile(r'<li><a\b[^>]*\bdata-project="([\w-]+)"[^>]*>.*?</a></li>', re.DOTALL)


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


def group_rows(html, slugs):
    groups = list(GROUP.finditer(html))
    names = [group[2] for group in groups]
    rows = [row for group in groups for row in ROW.finditer(group[3])]
    lantern_sections = list(LANTERN.finditer(html))
    lantern_rows = [row for section in lantern_sections for row in LANTERN_ROW.finditer(section[2])]
    project_slugs = [row[1] for row in rows] + [row[1] for row in lantern_rows]
    if (sorted(names) != ["apps", "archive", "frameworks", "tools"]
            or len(lantern_sections) > 1
            or not slugs or len(slugs) != len(set(slugs))
            or len(project_slugs) != len(set(project_slugs))
            or sorted(project_slugs) != sorted(slugs)
            or any(row[2] not in {"apps", "frameworks", "tools"} for row in rows)):
        raise ValueError("Directory groups and project rows must match the public repository index")

    return groups


def render_directory(html, groups, archived):
    names = [group[2] for group in groups]
    moved = {name: [] for name in names}
    contents = {}
    for group in groups:
        def route_row(row):
            destination = "archive" if row[1] in archived else row[2]
            if destination == group[2]:
                return row[0]
            moved[destination].append(row[0])
            return ""
        contents[group[2]] = ROW.sub(route_row, group[3])

    def render_group(group):
        additions = "".join("\n        " + row for row in moved[group[2]])
        return group[1] + contents[group[2]] + additions + group[4]

    return GROUP.sub(render_group, html)


def render(site, lookup=github_archived):
    summary = site / "llms.txt"
    notes = summary.read_text(encoding="utf-8")
    repos = REPO.findall(notes)
    slugs = [slug for slug, _ in repos]
    pages = [site / "index.html"]
    if (site / "es/index.html").exists():
        pages.append(site / "es/index.html")
    documents = [(path, path.read_text(encoding="utf-8")) for path in pages]
    checked = [(path, html, group_rows(html, slugs)) for path, html in documents]
    archived = {slug for slug, repo in repos if lookup(repo)}

    def mark_repo(repo):
        return f"- [{repo[1]}](https://github.com/{repo[2]})" + (
            " (archived)" if repo[1] in archived else ""
        )

    for path, html, groups in checked:
        path.write_text(render_directory(html, groups, archived), encoding="utf-8")
    summary.write_text(REPO.sub(mark_repo, notes), encoding="utf-8")


if __name__ == "__main__":
    render(Path(__file__).resolve().parents[1])
