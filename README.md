# claude-plugin

A personal Claude Code plugin marketplace (`kiddliu`) that keeps Kidd Liu's daily skill set up to date from upstream repositories. Entry declarations reuse upstream's plugin manifest where one exists (`ppt-master`); manifest-less upstreams are exposed through marketplace-declared skill paths and pinned by commit.

## Plugins

| Plugin | Upstream | License | Notes |
| --- | --- | --- | --- |
| `archify` | [tt-a1i/archify](https://github.com/tt-a1i/archify) | Apache-2.0 | Core `archify` skill only; `archify-pr` is not exposed (see ADR-0002) |
| `patent-disclosure-skill` | [handsomestWei/patent-disclosure-skill](https://github.com/handsomestWei/patent-disclosure-skill) | MIT | Root router plus 11 subskills |
| `ppt-master` | [hugohe3/ppt-master](https://github.com/hugohe3/ppt-master) | MIT | Uses upstream's own plugin manifest |

## Install

From a shell:

```sh
claude plugin marketplace add kiddliu/claude-plugin
claude plugin install archify@kiddliu
claude plugin install patent-disclosure-skill@kiddliu
claude plugin install ppt-master@kiddliu
```

Inside a Claude Code session:

```text
/plugin marketplace add kiddliu/claude-plugin
/plugin install archify@kiddliu
/plugin install patent-disclosure-skill@kiddliu
/plugin install ppt-master@kiddliu
```

## Keep plugins up to date

Third-party marketplaces do not auto-update by default. Enable it for `kiddliu` once — in `/plugin` → **Marketplaces**, or in `~/.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "kiddliu": {
      "source": { "source": "github", "repo": "kiddliu/claude-plugin" },
      "autoUpdate": true
    }
  }
}
```

To update manually:

- In `/plugin`: **Marketplaces** → **Update marketplace** (updates the listing and installed plugins), or
- From a shell: `claude plugin marketplace update kiddliu`, then `claude plugin update archify@kiddliu` (and likewise for the other plugins).

## Prerequisites (one-time)

Claude Code does not install Python dependencies or browsers for plugins. Install these once into your normal environment; they persist across plugin updates.

- **`archify`** — Node.js ≥ 18 and a Chromium-based browser (Chrome/Chromium/Edge) for browser checks and export. No `npm install` is required inside the skill.
- **`patent-disclosure-skill`** — Python 3.9+, the pip packages in upstream's `requirements.txt`, and Chrome/Edge (or a Playwright-installed Chromium). Optional extras are described in upstream's `INSTALL.md`. After installing the plugin (the `*` glob picks the currently installed version; re-run if upstream changes its requirements):
  ```sh
  python3 -m pip install -r "$(ls -dt ~/.claude/plugins/cache/kiddliu/patent-disclosure-skill/*/requirements.txt | head -n 1)"
  ```
- **`ppt-master`** — Python 3.10–3.14 and the pip packages in `skills/ppt-master/requirements.txt` (Pandoc is optional for legacy formats). After installing the plugin (re-run if upstream changes its requirements):
  ```sh
  python3 -m pip install -r "$(ls -dt ~/.claude/plugins/cache/kiddliu/ppt-master/*/ppt-master/requirements.txt | head -n 1)"
  ```

## How updates work

- Each marketplace entry points directly at an upstream repository pinned to a full commit SHA; no upstream source code is stored here.
- Manifests omit `version`, so Claude Code derives each plugin's version from the pinned commit. Changing a pin is the update signal.
- The `Sync upstream skill pins` GitHub Actions workflow runs daily at 06:00 Asia/Shanghai (22:00 UTC) and on manual `workflow_dispatch`. It resolves each upstream's default-branch head, checks that expected upstream files exist at the new commit, runs `claude plugin validate --strict`, and pushes the updated pins to `main` only if every check passes. On any failure it exits without changing the pins, leaving the last known-good state in place.
- `sources.json` records each upstream's repository, default branch, pin, upstream version, when the pin last advanced, expected paths, and where the upstream version is read from.
- See `docs/adr/0001-reference-upstream-sources-directly-pinned-by-sha.md` and `docs/adr/0002-expose-only-archify-core-skill.md` for the decisions behind this design.

## Credits

- [tt-a1i/archify](https://github.com/tt-a1i/archify) — Apache-2.0 (historical MIT notices remain upstream)
- [handsomestWei/patent-disclosure-skill](https://github.com/handsomestWei/patent-disclosure-skill) — MIT
- [hugohe3/ppt-master](https://github.com/hugohe3/ppt-master) — MIT

## Repo notes

- `GLOSSARY.md`, `docs/adr/` — domain language and decisions
- `docs/agents/` — agent workflow configuration (issue tracker, triage labels, domain docs)
- `docs/research/` — primary-source research and probe results behind the design
- `tests/` — tests for `scripts/sync_upstreams.py` (`python3 -m unittest discover -s tests -v`)
