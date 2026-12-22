import base64
import copy
import json
import os
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "sync_upstreams.py"

SHA_A = "a" * 40
SHA_B = "b" * 40

DIR_MARKER = object()


class FakeGitHub:
    def __init__(self):
        self.commits = {}  # (repo, branch) -> sha
        self.files = {}  # (repo, sha, path) -> bytes | DIR_MARKER
        self.default_branches = {}  # repo -> branch (defaults to "main")
        self.fail_commits_for = set()  # repo -> 500 on commit lookup

        state = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                parsed = urlparse(self.path)
                parts = [unquote(p) for p in parsed.path.split("/") if p]
                if len(parts) < 3 or parts[0] != "repos":
                    return self._json(404, {"message": "Not Found"})
                repo = f"{parts[1]}/{parts[2]}"
                if len(parts) == 3:
                    return self._json(
                        200,
                        {"default_branch": state.default_branches.get(repo, "main")},
                    )
                if parts[3] == "commits" and len(parts) == 5:
                    if repo in state.fail_commits_for:
                        return self._json(500, {"message": "boom"})
                    branch = parts[4]
                    sha = state.commits.get((repo, branch))
                    if sha is None:
                        return self._json(404, {"message": "Not Found"})
                    return self._json(200, {"sha": sha})
                if parts[3] == "contents" and len(parts) >= 5:
                    path = "/".join(parts[4:])
                    query = parse_qs(parsed.query)
                    ref = query.get("ref", [None])[0]
                    value = state.files.get((repo, ref, path))
                    if value is None:
                        return self._json(404, {"message": "Not Found"})
                    if value is DIR_MARKER:
                        return self._json(200, [])
                    payload = base64.b64encode(value).decode()
                    return self._json(
                        200,
                        {
                            "type": "file",
                            "path": path,
                            "encoding": "base64",
                            "content": payload,
                        },
                    )
                return self._json(404, {"message": "Not Found"})

            def _json(self, status, body):
                data = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def skill_md(version):
    return f'---\nname: alpha\nversion: "{version}"\n---\n\n# Alpha\n'.encode()


class SyncScriptTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.repo_dir = self.root / "repo"
        (self.repo_dir / ".claude-plugin").mkdir(parents=True)
        self.bin_dir = self.root / "bin"
        self.bin_dir.mkdir()
        self.validator_log = self.root / "claude.log"
        self.validator_capture = self.root / "validated-marketplace.json"
        self.validator_exit = 0
        stub = self.bin_dir / "claude"
        stub.write_text(
            "#!/bin/sh\n"
            'if [ -n "$FAKE_CLAUDE_LOG" ]; then printf "%s\\n" "$*" >> "$FAKE_CLAUDE_LOG"; fi\n'
            'if [ -n "$FAKE_CLAUDE_CAPTURE" ] && [ -f "$3/.claude-plugin/marketplace.json" ]; then\n'
            '  cp "$3/.claude-plugin/marketplace.json" "$FAKE_CLAUDE_CAPTURE"\n'
            "fi\n"
            'exit "${FAKE_CLAUDE_EXIT:-0}"\n'
        )
        stub.chmod(stub.stat().st_mode | stat.S_IEXEC)

        self.fake = FakeGitHub()
        self.addCleanup(self.fake.close)
        self.addCleanup(self.tmp.cleanup)

        self.marketplace = {
            "name": "kiddliu",
            "owner": {"name": "Kidd Liu"},
            "description": "Test marketplace",
            "plugins": [
                {
                    "name": "alpha",
                    "source": {
                        "source": "github",
                        "repo": "o/alpha",
                        "sha": SHA_A,
                    },
                    "strict": False,
                    "skills": ["."],
                }
            ],
        }
        self.sources = {
            "marketplace": "kiddliu",
            "upstreams": [
                {
                    "plugin": "alpha",
                    "repo": "o/alpha",
                    "branch": "main",
                    "pin": SHA_A,
                    "upstreamVersion": "1.0.0",
                    "syncedAt": "2026-01-01T00:00:00Z",
                    "requiredPaths": ["SKILL.md"],
                    "versionSource": {
                        "path": "SKILL.md",
                        "format": "frontmatter",
                        "pointer": "version",
                    },
                }
            ],
        }
        self.fake.commits[("o/alpha", "main")] = SHA_A
        self.fake.files[("o/alpha", SHA_A, "SKILL.md")] = skill_md("1.0.0")

    def write_files(self):
        (self.repo_dir / ".claude-plugin" / "marketplace.json").write_text(
            json.dumps(self.marketplace, indent=2) + "\n"
        )
        (self.repo_dir / "sources.json").write_text(
            json.dumps(self.sources, indent=2) + "\n"
        )

    def read_files(self):
        marketplace = (self.repo_dir / ".claude-plugin" / "marketplace.json").read_text()
        sources = (self.repo_dir / "sources.json").read_text()
        return marketplace, sources

    def run_sync(self):
        env = dict(os.environ)
        env["GITHUB_API_URL"] = self.fake.url
        env["PATH"] = f"{self.bin_dir}:{env.get('PATH', '')}"
        env["FAKE_CLAUDE_LOG"] = str(self.validator_log)
        env["FAKE_CLAUDE_CAPTURE"] = str(self.validator_capture)
        env["FAKE_CLAUDE_EXIT"] = str(self.validator_exit)
        env.pop("GITHUB_TOKEN", None)
        return subprocess.run(
            [sys.executable, str(SCRIPT)],
            cwd=self.repo_dir,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_up_to_date_is_noop(self):
        self.write_files()
        before = self.read_files()
        result = self.run_sync()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read_files(), before)
        self.assertFalse(self.validator_log.exists())
        self.assertIn("up to date", result.stdout.lower())

    def test_advances_pin_and_upstream_version_when_upstream_moves(self):
        self.fake.commits[("o/alpha", "main")] = SHA_B
        self.fake.files[("o/alpha", SHA_B, "SKILL.md")] = skill_md("2.0.0")
        self.write_files()

        result = self.run_sync()

        self.assertEqual(result.returncode, 0, result.stderr)
        marketplace = json.loads(
            (self.repo_dir / ".claude-plugin" / "marketplace.json").read_text()
        )
        self.assertEqual(marketplace["plugins"][0]["source"]["sha"], SHA_B)
        self.assertEqual(marketplace["plugins"][0]["name"], "alpha")
        sources = json.loads((self.repo_dir / "sources.json").read_text())
        upstream = sources["upstreams"][0]
        self.assertEqual(upstream["pin"], SHA_B)
        self.assertEqual(upstream["upstreamVersion"], "2.0.0")
        self.assertNotEqual(upstream["syncedAt"], "2026-01-01T00:00:00Z")
        self.assertRegex(upstream["syncedAt"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        calls = self.validator_log.read_text().splitlines()
        self.assertEqual(len(calls), 1)
        self.assertIn("plugin validate", calls[0])
        self.assertIn("--strict", calls[0])
        validated = json.loads(self.validator_capture.read_text())
        self.assertEqual(validated["plugins"][0]["source"]["sha"], SHA_B)

    def add_beta_upstream(self):
        self.marketplace["plugins"].append(
            {
                "name": "beta",
                "source": {
                    "source": "git-subdir",
                    "url": "https://github.com/o/beta.git",
                    "path": "skills",
                    "sha": SHA_A,
                },
            }
        )
        self.sources["upstreams"].append(
            {
                "plugin": "beta",
                "repo": "o/beta",
                "branch": "main",
                "pin": SHA_A,
                "upstreamVersion": "1.0.0",
                "syncedAt": "2026-01-01T00:00:00Z",
                "requiredPaths": ["skills/.claude-plugin/plugin.json"],
                "versionSource": {
                    "path": "skills/.claude-plugin/plugin.json",
                    "format": "json",
                    "pointer": "version",
                },
            }
        )
        self.fake.commits[("o/beta", "main")] = SHA_A
        self.fake.files[("o/beta", SHA_A, "skills/.claude-plugin/plugin.json")] = (
            b'{"version": "1.0.0"}'
        )

    def test_missing_required_file_fails_without_changes(self):
        self.fake.commits[("o/alpha", "main")] = SHA_B
        # SHA_B has no SKILL.md at all
        self.write_files()
        before = self.read_files()

        result = self.run_sync()

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.read_files(), before)
        self.assertFalse(self.validator_log.exists())
        self.assertIn("404", result.stderr)

    def test_validator_failure_leaves_files_unchanged(self):
        self.fake.commits[("o/alpha", "main")] = SHA_B
        self.fake.files[("o/alpha", SHA_B, "SKILL.md")] = skill_md("2.0.0")
        self.validator_exit = 1
        self.write_files()
        before = self.read_files()

        result = self.run_sync()

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.read_files(), before)
        self.assertIn("validation failed", result.stderr.lower())

    def test_unreachable_upstream_fails_without_changes(self):
        self.fake.fail_commits_for.add("o/alpha")
        self.write_files()
        before = self.read_files()

        result = self.run_sync()

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.read_files(), before)
        self.assertFalse(self.validator_log.exists())
        self.assertIn("500", result.stderr)

    def test_follows_upstream_default_branch(self):
        self.fake.default_branches["o/alpha"] = "trunk"
        self.fake.commits[("o/alpha", "trunk")] = SHA_B
        self.fake.files[("o/alpha", SHA_B, "SKILL.md")] = skill_md("2.0.0")
        self.write_files()

        result = self.run_sync()

        self.assertEqual(result.returncode, 0, result.stderr)
        sources = json.loads((self.repo_dir / "sources.json").read_text())
        upstream = sources["upstreams"][0]
        self.assertEqual(upstream["branch"], "trunk")
        self.assertEqual(upstream["pin"], SHA_B)
        self.assertEqual(upstream["upstreamVersion"], "2.0.0")

    def test_missing_required_paths_config_fails(self):
        del self.sources["upstreams"][0]["requiredPaths"]
        self.fake.commits[("o/alpha", "main")] = SHA_B
        self.fake.files[("o/alpha", SHA_B, "SKILL.md")] = skill_md("2.0.0")
        self.write_files()
        before = self.read_files()

        result = self.run_sync()

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.read_files(), before)
        self.assertFalse(self.validator_log.exists())

    def test_required_path_must_be_a_file(self):
        self.sources["upstreams"][0]["requiredPaths"].append("some-dir")
        self.fake.commits[("o/alpha", "main")] = SHA_B
        self.fake.files[("o/alpha", SHA_B, "SKILL.md")] = skill_md("2.0.0")
        self.fake.files[("o/alpha", SHA_B, "some-dir")] = DIR_MARKER
        self.write_files()
        before = self.read_files()

        result = self.run_sync()

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.read_files(), before)
        self.assertFalse(self.validator_log.exists())

    def test_one_failing_upstream_leaves_all_pins_unchanged(self):
        self.add_beta_upstream()
        self.fake.commits[("o/alpha", "main")] = SHA_B
        self.fake.files[("o/alpha", SHA_B, "SKILL.md")] = skill_md("2.0.0")
        self.fake.commits[("o/beta", "main")] = SHA_B
        # beta at SHA_B is missing its required plugin.json
        self.write_files()
        before = self.read_files()

        result = self.run_sync()

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.read_files(), before)
        self.assertFalse(self.validator_log.exists())

    def test_reads_upstream_versions_from_json_and_nested_frontmatter(self):
        self.marketplace["plugins"][0] = {
            "name": "alpha",
            "source": {
                "source": "git-subdir",
                "url": "https://github.com/o/alpha.git",
                "path": "skills",
                "sha": SHA_A,
            },
        }
        self.sources["upstreams"][0]["versionSource"] = {
            "path": "skills/.claude-plugin/plugin.json",
            "format": "json",
            "pointer": "version",
        }
        self.sources["upstreams"][0]["requiredPaths"] = [
            "skills/.claude-plugin/plugin.json"
        ]
        self.sources["upstreams"][0]["upstreamVersion"] = "1.0.0"
        self.fake.files[("o/alpha", SHA_A, "SKILL.md")] = b"unused"
        self.fake.files[("o/alpha", SHA_A, "skills/.claude-plugin/plugin.json")] = (
            b'{"version": "1.0.0"}'
        )
        self.add_beta_upstream()
        self.sources["upstreams"][1]["requiredPaths"] = ["skills/ppt-master/SKILL.md"]
        self.sources["upstreams"][1]["versionSource"] = {
            "path": "skills/ppt-master/SKILL.md",
            "format": "frontmatter",
            "pointer": "metadata.version",
        }
        nested_skill = (
            b"---\n"
            b"name: beta\n"
            b"description: >\n"
            b"  multi line\n"
            b"  description text\n"
            b"metadata:\n"
            b'  version: "2.5.0"\n'
            b"---\n"
        )
        self.fake.files[("o/beta", SHA_A, "skills/ppt-master/SKILL.md")] = nested_skill
        for repo in ("o/alpha", "o/beta"):
            self.fake.commits[(repo, "main")] = SHA_B
        # alpha: json versionSource at SHA_B
        self.fake.files[("o/alpha", SHA_B, "skills/.claude-plugin/plugin.json")] = (
            b'{"version": "3.1.0"}'
        )
        # beta: nested frontmatter versionSource at SHA_B
        nested_skill_b = nested_skill.replace(b'"2.5.0"', b'"4.2.0"')
        self.fake.files[("o/beta", SHA_B, "skills/ppt-master/SKILL.md")] = nested_skill_b
        self.write_files()

        result = self.run_sync()

        self.assertEqual(result.returncode, 0, result.stderr)
        sources = json.loads((self.repo_dir / "sources.json").read_text())
        versions = {u["plugin"]: u["upstreamVersion"] for u in sources["upstreams"]}
        self.assertEqual(versions, {"alpha": "3.1.0", "beta": "4.2.0"})


if __name__ == "__main__":
    unittest.main()
