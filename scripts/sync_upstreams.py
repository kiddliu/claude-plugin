#!/usr/bin/env python3
"""Sync pinned upstream commits into the kiddliu marketplace."""

import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

MARKETPLACE_PATH = Path(".claude-plugin/marketplace.json")
SOURCES_PATH = Path("sources.json")
FULL_SHA_LEN = 40


class SyncError(RuntimeError):
    pass


def _load_json(path, label):
    try:
        return json.loads(path.read_text())
    except OSError as exc:
        raise SyncError(f"cannot read {label}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise SyncError(f"invalid JSON in {label}: {exc}") from exc


def _api_get(api_url, token, path):
    url = f"{api_url}{path}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "kiddliu-marketplace-sync",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        raise SyncError(f"GitHub API {path} returned HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise SyncError(f"cannot reach GitHub API at {api_url}: {exc.reason}") from exc
    except (TimeoutError, OSError) as exc:
        raise SyncError(f"GitHub API request failed for {path}: {exc}") from exc


def _resolve_head(api_url, token, repo):
    repo_data = _api_get(api_url, token, f"/repos/{repo}")
    branch = repo_data.get("default_branch") if isinstance(repo_data, dict) else None
    if not isinstance(branch, str) or not branch:
        raise SyncError(f"{repo}: repository metadata has no default_branch")
    data = _api_get(
        api_url,
        token,
        f"/repos/{repo}/commits/{urllib.parse.quote(branch, safe='')}",
    )
    sha = data.get("sha") if isinstance(data, dict) else None
    if not isinstance(sha, str) or len(sha) != FULL_SHA_LEN:
        raise SyncError(f"{repo}: unexpected commit response for branch {branch!r}")
    return branch, sha


def _contents_path(repo, path, sha):
    quoted = urllib.parse.quote(path, safe="/")
    return f"/repos/{repo}/contents/{quoted}?ref={sha}"


def _fetch_contents(api_url, token, repo, sha, path):
    data = _api_get(api_url, token, _contents_path(repo, path, sha))
    if not isinstance(data, dict) or data.get("type") == "dir":
        raise SyncError(f"{repo}:{path} is a directory, expected a file")
    content = data.get("content")
    if not isinstance(content, str):
        raise SyncError(f"{repo}:{path} has no content at {sha}")
    try:
        return base64.b64decode(content)
    except Exception as exc:  # noqa: BLE001 - malformed base64 from API
        raise SyncError(f"{repo}:{path} has invalid base64 content") from exc


def _check_required_paths(api_url, token, repo, sha, paths):
    for path in paths:
        data = _api_get(api_url, token, _contents_path(repo, path, sha))
        if not isinstance(data, dict) or data.get("type") != "file":
            raise SyncError(f"{repo}: required path {path!r} is not a file at {sha}")


def _strip_quotes(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def _parse_frontmatter(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise SyncError("missing YAML frontmatter")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration as exc:
        raise SyncError("unterminated YAML frontmatter") from exc

    root = {}
    stack = [(-1, root)]
    key_re = re.compile(r"^(\s*)([A-Za-z0-9_.-]+):\s*(.*)$")
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        while stack and stack[-1][0] >= indent:
            stack.pop()
        if not stack:
            raise SyncError("invalid YAML frontmatter indentation")
        parent = stack[-1][1]
        if parent is None:
            continue  # inside a block scalar
        match = key_re.match(line)
        if not match:
            continue
        key, value = match.group(2), match.group(3).strip()
        if value in (">", "|", ">-", "|-", ">+", "|+"):
            parent[key] = ""
            stack.append((indent, None))
        elif value == "":
            child = {}
            parent[key] = child
            stack.append((indent, child))
        else:
            parent[key] = _strip_quotes(value)
    return root


def _lookup_pointer(mapping, pointer):
    current = mapping
    for part in pointer.split("."):
        if not isinstance(current, dict) or part not in current:
            raise SyncError(f"version pointer {pointer!r} not found")
        current = current[part]
    if not isinstance(current, str) or not current:
        raise SyncError(f"version pointer {pointer!r} is not a non-empty string")
    return current


def _read_upstream_version(api_url, token, repo, sha, version_source):
    if not isinstance(version_source, dict):
        raise SyncError(f"{repo}: versionSource must be an object")
    path = version_source.get("path")
    fmt = version_source.get("format")
    pointer = version_source.get("pointer")
    if not all(isinstance(v, str) and v for v in (path, fmt, pointer)):
        raise SyncError(f"{repo}: versionSource needs path, format, and pointer")
    raw = _fetch_contents(api_url, token, repo, sha, path)
    text = raw.decode("utf-8")
    if fmt == "json":
        try:
            mapping = json.loads(text)
        except json.JSONDecodeError as exc:
            raise SyncError(f"{repo}:{path} is not valid JSON") from exc
    elif fmt == "frontmatter":
        mapping = _parse_frontmatter(text)
    else:
        raise SyncError(f"{repo}: unsupported versionSource format {fmt!r}")
    return _lookup_pointer(mapping, pointer)


def _update_marketplace_pin(marketplace, plugin_name, new_sha):
    plugins = marketplace.get("plugins")
    if not isinstance(plugins, list):
        raise SyncError("marketplace.json: 'plugins' must be a list")
    for entry in plugins:
        if isinstance(entry, dict) and entry.get("name") == plugin_name:
            source = entry.get("source")
            if not isinstance(source, dict) or "sha" not in source:
                raise SyncError(
                    f"marketplace.json: plugin {plugin_name!r} has no source.sha to update"
                )
            source["sha"] = new_sha
            return
    raise SyncError(f"marketplace.json: no plugin entry named {plugin_name!r}")


def _dump_json(data):
    return json.dumps(data, indent=2) + "\n"


def _validate_marketplace(marketplace):
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        (tmp_dir / ".claude-plugin").mkdir()
        (tmp_dir / ".claude-plugin" / "marketplace.json").write_text(
            _dump_json(marketplace)
        )
        try:
            result = subprocess.run(
                ["claude", "plugin", "validate", str(tmp_dir), "--strict", "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
        except FileNotFoundError as exc:
            raise SyncError("claude CLI not found on PATH for marketplace validation") from exc
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip()
            raise SyncError(
                f"marketplace validation failed (exit {result.returncode})"
                + (f": {detail}" if detail else "")
            )


def _write_json(path, data):
    path.write_text(_dump_json(data))


def sync():
    marketplace = _load_json(MARKETPLACE_PATH, "marketplace.json")
    sources = _load_json(SOURCES_PATH, "sources.json")
    api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
    token = os.environ.get("GITHUB_TOKEN")

    if not isinstance(marketplace, dict) or not isinstance(sources, dict):
        raise SyncError("marketplace.json and sources.json must contain objects")
    if (
        "marketplace" in sources
        and "name" in marketplace
        and sources["marketplace"] != marketplace["name"]
    ):
        raise SyncError("sources.json: marketplace name does not match marketplace.json")

    upstreams = sources.get("upstreams")
    if not isinstance(upstreams, list):
        raise SyncError("sources.json: 'upstreams' must be a list")

    changed = []
    for upstream in upstreams:
        if not isinstance(upstream, dict):
            raise SyncError("sources.json: each upstream must be an object")
        plugin = upstream.get("plugin")
        repo = upstream.get("repo")
        if not all(isinstance(value, str) and value for value in (plugin, repo)):
            raise SyncError("sources.json: each upstream needs plugin and repo")
        branch, head = _resolve_head(api_url, token, repo)
        if head == upstream.get("pin") and branch == upstream.get("branch"):
            print(f"{plugin}: up to date at {head}")
            continue

        required = upstream.get("requiredPaths")
        if (
            not isinstance(required, list)
            or not required
            or not all(isinstance(p, str) and p for p in required)
        ):
            raise SyncError(f"{plugin}: requiredPaths must be a non-empty list of paths")
        _check_required_paths(api_url, token, repo, head, required)
        version = _read_upstream_version(
            api_url, token, repo, head, upstream.get("versionSource")
        )
        _update_marketplace_pin(marketplace, plugin, head)
        upstream["branch"] = branch
        upstream["pin"] = head
        upstream["upstreamVersion"] = version
        upstream["syncedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        changed.append(plugin)
        print(f"{plugin}: advanced to {head} on {branch} (upstream version {version})")

    if not changed:
        print("All upstreams up to date.")
        return

    _validate_marketplace(marketplace)
    _write_json(MARKETPLACE_PATH, marketplace)
    _write_json(SOURCES_PATH, sources)
    print(f"Updated {len(changed)} upstream(s); marketplace validated.")


def main():
    try:
        sync()
    except SyncError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
