# readme-site

Publishes a repository's README as a page on GitHub Pages, with a light and dark theme:
`https://adam-bouafia.github.io/<repo>/`. The portfolio's Projects app links to these pages ("Read online").

- The README is rendered by GitHub's own Markdown API, so it looks the same as on github.com.
- Light and dark theme: follows the system setting, with a switch in the header that is remembered.
- Images the README uses are copied into the site; links to other files go to the file on GitHub.
- A `diagrams/` folder with an `index.html` is published as well and gets a link in the header.
- Mermaid code blocks are drawn as diagrams.
- Standard library Python only.

## Use it in a repository

Add `.github/workflows/pages.yml`:

```yaml
name: pages
on:
  push:
    branches: [main]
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
    uses: adam-bouafia/adam-bouafia.github.io/.github/workflows/readme-site.yml@main
```

Then set the Pages source to GitHub Actions: `gh api -X POST repos/<owner>/<repo>/pages -f build_type=workflow`
(`-X PUT` if Pages is already on). `rollout.py` does both for every public repository, adds a "Read online" line
to each README and sets the repository website when it is empty:

```sh
python3 tools/readme-site/rollout.py /tmp/rollout            # clone and build locally only
python3 tools/readme-site/rollout.py /tmp/rollout --push     # commit, push, switch Pages on
python3 tools/readme-site/rollout.py /tmp/rollout --push <repo> ...
```

## Build one locally

```sh
GITHUB_REPOSITORY=owner/repo GITHUB_TOKEN=$(gh auth token) DEFAULT_BRANCH=main \
  python3 tools/readme-site/build.py <checkout> _site
```

## Files

- `build.py`: renders the README and writes the site.
- `template.html`: the page around it, with the theme switch.
- `assets/`: github-markdown-css 5.8.1 (MIT, Sindre Sorhus) light and dark, and `site.css`.
- `rollout.py`: adds the site to many repositories.
- `../../.github/workflows/readme-site.yml`: the reusable workflow.
