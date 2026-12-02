"""Add the README site to many repositories of one owner.

    python3 rollout.py <work dir> [--push] [repo ...]

Without repo names it takes every public, non-fork, non-archived repository of the owner except the profile
repository, the user site and the ones in SKIP. Per repository it:

1. clones the default branch (shallow),
2. writes .github/workflows/pages.yml,
3. adds a "Read online" line under the README's first heading,
4. builds the site locally with build.py to make sure it renders,
5. with --push: commits, pushes, switches Pages to GitHub Actions and sets the repository website when it is empty.

Needs the gh CLI logged in as the owner. Uses only the standard library.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

OWNER = "adam-bouafia"
HERE = Path(__file__).resolve().parent
SKIP = {OWNER, f"{OWNER}.github.io", "daycheck", "rackbench"}  # daycheck: own MkDocs site; rackbench: own app site and pages.yml

WORKFLOW = """name: pages
on:
  push:
    branches: [{branch}]
  workflow_dispatch:
permissions:
  contents: read
  pages: write
  id-token: write
concurrency:
  group: pages
  cancel-in-progress: true
jobs:
  site:
    uses: {owner}/{owner}.github.io/.github/workflows/readme-site.yml@main
"""


def sh(*args: str, cwd: Path | None = None, check: bool = True) -> str:
    return subprocess.run(args, cwd=cwd, check=check, capture_output=True, text=True).stdout


def repos() -> list[dict]:
    out = sh("gh", "api", "--paginate", f"users/{OWNER}/repos?per_page=100&type=owner", "--jq", ".[]")
    data = [json.loads(line) for line in out.splitlines() if line.strip()]
    return [r for r in data if not r["fork"] and not r["archived"] and r["visibility"] == "public" and r["name"] not in SKIP]


def add_read_line(text: str, url: str) -> str | None:
    if f"]({url})" in text:
        return None
    line = f"**Read online:** [{url.removeprefix('https://').rstrip('/')}]({url})"
    lines = text.splitlines(keepends=True)
    for i, l in enumerate(lines):
        if re.match(r"#\s", l) or re.match(r"\s*<h1[\s>]", l, re.I):
            j = i + 1
            if not l.lstrip().startswith("#"):  # an HTML heading may span lines
                while j < len(lines) and "</h1>" not in lines[j - 1].lower():
                    j += 1
            return "".join(lines[:j]) + f"\n{line}\n" + ("" if j < len(lines) and lines[j].strip() == "" else "\n") + "".join(lines[j:])
    return f"{line}\n\n{text}"


def main() -> None:
    work = Path(sys.argv[1]).resolve()
    push = "--push" in sys.argv
    names = [a for a in sys.argv[2:] if not a.startswith("--")]
    work.mkdir(parents=True, exist_ok=True)
    targets = repos()
    if names:
        targets = [r for r in targets if r["name"] in names]
    token = sh("gh", "auth", "token").strip()
    for r in targets:
        name, branch = r["name"], r["default_branch"]
        url = f"https://{OWNER}.github.io/{name}/"
        d = work / name
        try:
            if not d.exists():
                sh("git", "clone", "-q", "--depth", "1", "--filter=blob:limit=20m", f"git@github.com:{OWNER}/{name}.git", str(d))
            readme = next((p for p in (d / "README.md", d / "readme.md", d / "Readme.md") if p.is_file()), None)
            if readme is None:
                print(f"{name}: no README, skipped")
                continue
            wf = d / ".github" / "workflows" / "pages.yml"
            wf.parent.mkdir(parents=True, exist_ok=True)
            wf.write_text(WORKFLOW.format(branch=branch, owner=OWNER))
            with open(readme, encoding="utf-8", newline="") as f:  # keep CRLF files as they are
                old = f.read()
            new = add_read_line(old, url)
            if new is not None:
                if "\r\n" in old:
                    new = new.replace("\r\n", "\n").replace("\n", "\r\n")
                with open(readme, "w", encoding="utf-8", newline="") as f:
                    f.write(new)
            env = {"GITHUB_REPOSITORY": f"{OWNER}/{name}", "GITHUB_TOKEN": token, "DEFAULT_BRANCH": branch,
                   "REPO_DESCRIPTION": r.get("description") or "", "PATH": "/usr/bin:/bin"}
            subprocess.run([sys.executable, str(HERE / "build.py"), str(d), str(work / "_sites" / name)],
                           check=True, capture_output=True, text=True, env=env)
            status = "built"
            if push:
                # Pages source first, so the run started by the push can deploy.
                has = subprocess.run(["gh", "api", f"repos/{OWNER}/{name}/pages"], capture_output=True).returncode == 0
                sh("gh", "api", "-X", "PUT" if has else "POST", f"repos/{OWNER}/{name}/pages", "-f", "build_type=workflow")
                sh("git", "add", ".github/workflows/pages.yml", readme.name, cwd=d)
                if sh("git", "diff", "--cached", "--name-only", cwd=d).strip():
                    sh("git", "commit", "-q", "-m", "docs: publish the README as a site with light and dark theme", cwd=d)
                    sh("git", "push", "-q", "origin", branch, cwd=d)
                else:
                    sh("gh", "workflow", "run", "pages.yml", "-R", f"{OWNER}/{name}", "--ref", branch, check=False)
                if not r.get("homepage"):
                    sh("gh", "api", "-X", "PATCH", f"repos/{OWNER}/{name}", "-f", f"homepage={url}")
                status = "pushed"
            print(f"{name}: {status} -> {url}")
        except subprocess.CalledProcessError as e:
            print(f"{name}: FAILED {' '.join(e.cmd[:3])}: {(e.stderr or '').strip()[-300:]}")


if __name__ == "__main__":
    main()
