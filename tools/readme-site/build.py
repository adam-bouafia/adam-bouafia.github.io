"""Turn a repository's README into a small website for GitHub Pages.

The README is rendered by GitHub's own Markdown API, so it looks exactly like on github.com, then wrapped in a page
with a light/dark switch. Images the README uses and the `diagrams/` folder are copied next to it; links to other
files in the repository point to them on GitHub.

    python3 build.py <repo checkout> <out dir>

Environment: GITHUB_REPOSITORY (owner/name), GITHUB_TOKEN, optional REPO_DESCRIPTION, DEFAULT_BRANCH, PORTFOLIO_URL.
Only the standard library is used.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import shutil
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".avif", ".ico"}


def render_markdown(text: str, repo: str, token: str) -> str:
    """Render GitHub-flavoured Markdown with the GitHub API (same output as github.com)."""
    req = urllib.request.Request(
        "https://api.github.com/markdown",
        data=json.dumps({"text": text, "mode": "gfm", "context": repo}).encode(),
        headers={"Authorization": f"Bearer {token}", "Accept": "text/html", "X-GitHub-Api-Version": "2022-11-28"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8")


def slugify(text: str, seen: dict[str, int]) -> str:
    """GitHub's heading anchor: lower case, punctuation dropped, spaces to hyphens, numbered when repeated."""
    plain = re.sub(r"<[^>]+>", "", text)
    plain = html.unescape(plain).strip().lower()
    slug = re.sub(r"[^\w\- ]", "", plain).replace(" ", "-")
    n = seen.get(slug, 0)
    seen[slug] = n + 1
    return slug if n == 0 else f"{slug}-{n}"


def add_heading_ids(body: str) -> str:
    seen: dict[str, int] = {}

    def sub(m: re.Match[str]) -> str:
        level, attrs, inner = m.group(1), m.group(2), m.group(3)
        if " id=" in attrs:
            return m.group(0)
        sid = slugify(inner, seen)
        return f'<h{level}{attrs} id="{sid}"><a class="anchor" href="#{sid}" aria-hidden="true">#</a>{inner}</h{level}>'

    return re.sub(r"<h([1-6])([^>]*)>(.*?)</h\1>", sub, body, flags=re.S)


def drop_self_link(body: str, site_url: str) -> str:
    """The README's own 'Read online' line points at this page; leave it out here."""
    return re.sub(r"<p[^>]*>(?:(?!</p>).)*?Read (?:it )?online(?:(?!</p>).)*?" + re.escape(site_url) + r".*?</p>\s*",
                  "", body, count=1, flags=re.S)


def fix_paths(body: str, src: Path, out: Path, repo: str, branch: str) -> str:
    """Copy local images into the site; send other relative links to the file on GitHub."""

    def sub(m: re.Match[str]) -> str:
        attr, url = m.group(1), html.unescape(m.group(2))
        if re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|#|mailto:)", url, re.I):
            return m.group(0)
        path, _, frag = url.partition("#")
        path = path.split("?")[0]
        while path.startswith("./"):
            path = path[2:]
        path = path.lstrip("/")
        local = (src / path).resolve()
        if not str(local).startswith(str(src.resolve())) or not path:
            return m.group(0)
        if path.startswith("diagrams/") and (out / "diagrams").is_dir():
            return m.group(0)
        if local.is_file() and (attr == "src" or local.suffix.lower() in IMAGE_EXT):
            dest = out / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(local, dest)
            return m.group(0)
        kind = "tree" if local.is_dir() else "blob"
        target = f"https://github.com/{repo}/{kind}/{branch}/{path}" + (f"#{frag}" if frag else "")
        return f'{attr}="{html.escape(target, quote=True)}"'

    return re.sub(r'\b(src|href)="([^"]*)"', sub, body)


def main() -> None:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    repo = os.environ["GITHUB_REPOSITORY"]
    owner, name = repo.split("/", 1)
    token = os.environ["GITHUB_TOKEN"]
    branch = os.environ.get("DEFAULT_BRANCH") or "main"
    description = os.environ.get("REPO_DESCRIPTION", "")
    portfolio = os.environ.get("PORTFOLIO_URL", f"https://{owner.lower()}.github.io/")
    site_url = f"https://{owner.lower()}.github.io/{name}/"

    readme = next((p for p in (src / "README.md", src / "readme.md", src / "Readme.md", src / "README.markdown") if p.is_file()), None)
    if readme is None:
        sys.exit("no README found")
    out.mkdir(parents=True, exist_ok=True)
    if (src / "diagrams" / "index.html").is_file():
        shutil.copytree(src / "diagrams", out / "diagrams", dirs_exist_ok=True)

    body = render_markdown(readme.read_text(encoding="utf-8"), repo, token)
    body = drop_self_link(body, site_url)
    body = add_heading_ids(body)
    body = fix_paths(body, src, out, repo, branch)

    first_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
    title = html.unescape(re.sub(r"<[^>]+>", "", first_h1.group(1))).strip("# \n") if first_h1 else name
    links = [f'<a href="https://github.com/{repo}">GitHub</a>']
    if (out / "diagrams").is_dir():
        links.append('<a href="diagrams/">Diagrams</a>')
    links.append(f'<a href="{html.escape(portfolio)}">Portfolio</a>')

    page = (HERE / "template.html").read_text(encoding="utf-8")
    for key, value in {
        "__TITLE__": html.escape(title),
        "__DESCRIPTION__": html.escape(description or title),
        "__NAME__": html.escape(name),
        "__LINKS__": "\n      ".join(links),
        "__BODY__": body,
        "__REPO__": html.escape(repo),
        "__BRANCH__": html.escape(branch),
        "__DATE__": dt.date.today().isoformat(),
        "__CANONICAL__": html.escape(site_url),
    }.items():
        page = page.replace(key, value)
    (out / "index.html").write_text(page, encoding="utf-8")
    for css in ("github-markdown-light.css", "github-markdown-dark.css", "site.css"):
        shutil.copy2(HERE / "assets" / css, out / css)
    (out / ".nojekyll").write_text("")
    print(f"built {out / 'index.html'} ({len(body):,} characters of README)")


if __name__ == "__main__":
    main()
