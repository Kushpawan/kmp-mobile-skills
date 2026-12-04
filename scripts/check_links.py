#!/usr/bin/env python3
"""Check that the skill packs and pages this repository links to still exist.

Two checks, standard library only:

  * companions (default): every repository in docs/companions.json must exist on GitHub, must not be
    archived, and must not have been renamed. A failure here means the README "Works well with" table
    and the skills that route to that pack need an update.
  * --all: every http(s) link in the Markdown files (skills, agents, docs, README, INSTALL) is fetched.
    A 404 or 410 is a failure. Sites that refuse automated requests (401, 403, 429) and network errors
    are reported as warnings, because they say nothing about whether the page exists.

Set GITHUB_TOKEN to raise the GitHub API rate limit (CI passes the workflow token).

Usage:
    python3 scripts/check_links.py              # companions only
    python3 scripts/check_links.py --all        # companions and every Markdown link
    python3 scripts/check_links.py --all --json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skilllib import REPO_ROOT  # noqa: E402

COMPANIONS = REPO_ROOT / "docs" / "companions.json"
MARKDOWN_GLOBS = ("skills/**/*.md", "agents/*.md", "docs/*.md", "*.md", "benchmark/*.md")
# Some sites (support.google.com) answer 404 to clients that do not look like a browser.
USER_AGENT = "Mozilla/5.0 (compatible; kmp-mobile-skills-link-check)"
TIMEOUT = 20
URL_RE = re.compile(r"https?://[^\s<>()\[\]`\"']+")
FENCE_RE = re.compile(r"^(```|~~~).*?^\1", re.DOTALL | re.MULTILINE)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
# Hosts used as placeholders in examples, never real pages.
PLACEHOLDER_HOSTS = ("example.com", "example.org", "localhost", "127.0.0.1", "api.example", "your-", "/FILE/")
BLOCKED_CODES = {401, 403, 429}
BROKEN_CODES = {404, 410}


def github_api(path: str, opener=urllib.request.urlopen) -> tuple[int, dict]:
    request = urllib.request.Request(f"https://api.github.com/{path}", headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
    })
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with opener(request, timeout=TIMEOUT) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, {}


def check_companion(repo: str, opener=urllib.request.urlopen) -> tuple[str, str]:
    """Return (status, detail) where status is PASS, FAIL or WARN."""
    try:
        code, data = github_api(f"repos/{repo}", opener)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return "WARN", f"network error: {exc}"
    if code in BROKEN_CODES:
        return "FAIL", "repository not found"
    if code in BLOCKED_CODES:
        return "WARN", f"GitHub API returned {code} (rate limit?); set GITHUB_TOKEN"
    if code != 200:
        return "WARN", f"GitHub API returned {code}"
    if data.get("archived"):
        return "FAIL", "repository is archived"
    full_name = data.get("full_name", repo)
    if full_name.lower() != repo.lower():
        return "FAIL", f"repository moved to {full_name}; update docs/companions.json and links"
    return "PASS", f"last push {data.get('pushed_at', '?')}"


def extract_urls(text: str) -> set[str]:
    text = FENCE_RE.sub("", text)
    text = INLINE_CODE_RE.sub("", text)
    urls = set()
    for raw in URL_RE.findall(text):
        url = raw.rstrip(".,;:!?*_")
        if any(host in url for host in PLACEHOLDER_HOSTS) or any(c in url for c in "{<$"):
            continue
        urls.add(url)
    return urls


def markdown_urls(root: Path = REPO_ROOT) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    seen: set[Path] = set()
    for pattern in MARKDOWN_GLOBS:
        for path in sorted(root.glob(pattern)):
            if path in seen or not path.is_file() or "results" in path.parts:
                continue
            seen.add(path)
            for url in extract_urls(path.read_text(encoding="utf-8", errors="replace")):
                found.setdefault(url, []).append(path.relative_to(root).as_posix())
    return found


def check_url(url: str, opener=urllib.request.urlopen) -> tuple[str, str]:
    for method in ("HEAD", "GET"):
        request = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT})
        try:
            with opener(request, timeout=TIMEOUT) as response:
                return "PASS", str(response.status)
        except urllib.error.HTTPError as exc:
            if method == "HEAD":
                continue  # some servers answer HEAD with an error the page does not have; retry with GET
            if exc.code in BROKEN_CODES:
                return "FAIL", str(exc.code)
            if exc.code in BLOCKED_CODES:
                return "WARN", f"{exc.code} (site refuses automated requests)"
            return "WARN", str(exc.code)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return "WARN", f"network error: {getattr(exc, 'reason', exc)}"
    return "WARN", "no response"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--all", action="store_true", help="also fetch every http(s) link in the Markdown files")
    parser.add_argument("--json", action="store_true", help="print results as JSON")
    parser.add_argument("--workers", type=int, default=8, help="parallel requests for --all (default 8)")
    args = parser.parse_args(argv)

    results = []
    companions = json.loads(COMPANIONS.read_text(encoding="utf-8")).get("companions", [])
    for item in companions:
        status, detail = check_companion(item["repo"])
        results.append({"kind": "companion", "target": item["repo"], "status": status, "detail": detail})

    if args.all:
        urls = markdown_urls()
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
            checked = list(pool.map(lambda u: (u, check_url(u)), sorted(urls)))
        for url, (status, detail) in checked:
            results.append({"kind": "link", "target": url, "status": status, "detail": detail,
                            "files": urls[url]})

    failures = [r for r in results if r["status"] == "FAIL"]
    warnings = [r for r in results if r["status"] == "WARN"]
    if args.json:
        print(json.dumps({"results": results, "ok": not failures}, indent=2))
    else:
        for r in results:
            if r["status"] != "PASS" or r["kind"] == "companion":
                where = f"  (in {', '.join(r['files'][:3])})" if r.get("files") else ""
                print(f"{r['status']:4}  {r['target']}: {r['detail']}{where}")
        print(f"{len(results)} checked, {len(failures)} broken, {len(warnings)} warnings -> "
              f"{'FAIL' if failures else 'PASS'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
