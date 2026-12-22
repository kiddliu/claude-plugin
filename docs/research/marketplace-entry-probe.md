# Marketplace Entry Probe — Direct External Sources

**Probed:** 2026-12-22 (UTC)
**CLI:** Claude Code `2.1.354` (`/home/kiddliu/.local/bin/claude`)
**Scope:** Verify whether `ppt-master`, `archify`, and `patent-disclosure-skill` can be exposed from a minimal `kiddliu` marketplace as direct external sources (`github` / `git-subdir` / `url`), pinned by full 40-char `sha`, with no vendoring.

**Safety / isolation:** All probes ran under `/tmp/cp-probe-20261222` with an isolated `HOME`, `CLAUDE_CONFIG_DIR`, `XDG_*`, and `GIT_CONFIG_GLOBAL`; cwd was the probe root, not this repository. Upstream files were downloaded into separate `data/` directories and treated as untrusted data; **no upstream script was executed** (including `archify-pr.mjs` and `archify.mjs`). Local git repos are synthetic copies with representative paths and the real `SKILL.md`/manifest files, plus one real shallow clone of `patent-disclosure-skill`. Real-host probes cloned upstream via Claude Code itself. The real `/home/kiddliu/.claude` settings, marketplace registry, plugin cache, and this repo (apart from this new file) were not modified; no `cp-probe-20261222` path or `kiddliu` marketplace entry appears in real config.

## Verdict at a glance

| Plugin | Working direct entry | Version observed | Install probe | Cache size |
| --- | --- | --- | --- | --- |
| `ppt-master` | `git-subdir` → `skills` (exact proposed shape) | `d643acb3e500-32c1cf49` | real host, 15s, 1 skill `ppt-master` | 80M (block usage; 40.6 MB payload) |
| `archify` | `github` skill-bundle, `strict:false`, `skills:["./archify","./archify-pr"]` | `35b223035dc0` | real host, 21s, 2 skills `archify` + `archify-pr` | 165M |
| `archify` (compact fallback) | `git-subdir` → `archify` | `35b223035dc0-5ed64eba` | real host, 7s, 1 skill `archify` | 29M |
| `patent-disclosure-skill` | `github` skill-bundle, `strict:false`, `skills:["."]` | `c314bf1caa87` | real host, 10s, 12 skills (router + 11 subskills) | 17M |

All three proposed entries pass `claude plugin validate --strict` (provided the marketplace has a top-level `description`) and all install and load. **`archify` has one real constraint:** only the whole-repo `github`/`url` skill-bundle exposes both skills with the sibling layout intact; that copies the entire 165 MB repository into the plugin cache. `git-subdir` per-skill entries cannot bridge `archify-pr` to the core, and `git-subdir` `path: "."` is broken for nested directories.

## Probe setup and representative commands

Helper `/tmp/cp-probe-20261222/scripts/claude-iso` wrapped the CLI with:

```sh
HOME="$E/home" CLAUDE_CONFIG_DIR="$E/config" XDG_CONFIG_HOME="$E/xdg-config"
GIT_CONFIG_GLOBAL="$E/gitconfig" GIT_CONFIG_NOSYSTEM=1
cd /tmp/cp-probe-20261222 && exec /home/kiddliu/.local/bin/claude "$@"
```

Representative commands (run with an `ISO_ENV` selecting a fresh isolated env per probe):

```sh
claude-iso plugin validate <marketplace-dir> --strict --json
claude-iso plugin marketplace add <marketplace-dir> --scope user --json
claude-iso plugin install <entry>@kiddliu --scope user --json
claude-iso plugin list --json
claude-iso plugin details <entry>@kiddliu
claude-iso plugin update <entry>@kiddliu --json
claude-iso plugin marketplace update kiddliu --json
```

Offline probes of the exact `github` source shape used `GIT_CONFIG_GLOBAL` `url.<file://local>.insteadOf = https://github.com/<owner>/<repo>` together with `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1`. Without that env var, a `github` source cloned over SSH (`git@github.com:...`); with it, it used HTTPS. A logging `git` shim in `PATH` captured the exact clone/fetch commands described below; these shim captures ran with local URLs rewritten from the real GitHub URLs, so the URL shown in the logged command is the original upstream URL, and the same CLI fetch path is used for real hosts (verified by the real-host timings separately).

Local synthetic repos were commits created for the probe (`ppt-master-sim`: `skills/.claude-plugin/plugin.json` + `skills/ppt-master/SKILL.md`; `archify-sim`: real `archify/SKILL.md`, `archify-pr/SKILL.md`, `archify-pr/bin/archify-pr.mjs`, a placeholder `archify/bin/archify.mjs`, `.agents/skills/archify-review/SKILL.md`, and `docs/outside.bin`). `patent-real` is a real `--depth 1` clone at `c314bf1caa87b67bd4af0bb35b8023b340c0b18e`.

## Final proposed marketplace (validated)

```json
{
  "name": "kiddliu",
  "owner": { "name": "Kidd Liu" },
  "description": "Minimal third-party skill marketplace for Claude Code",
  "plugins": [
    {
      "name": "ppt-master",
      "source": {
        "source": "git-subdir",
        "url": "https://github.com/hugohe3/ppt-master.git",
        "path": "skills",
        "sha": "d643acb3e500deafd46ad53f05a6b540fc96c725"
      }
    },
    {
      "name": "archify",
      "source": {
        "source": "github",
        "repo": "tt-a1i/archify",
        "sha": "35b223035dc0f99287838ed3d51f9ac373877ffe"
      },
      "strict": false,
      "skills": ["./archify", "./archify-pr"]
    },
    {
      "name": "patent-disclosure-skill",
      "source": {
        "source": "github",
        "repo": "handsomestWei/patent-disclosure-skill",
        "sha": "c314bf1caa87b67bd4af0bb35b8023b340c0b18e"
      },
      "strict": false,
      "skills": ["."]
    }
  ]
}
```

`claude plugin validate <dir> --strict --json` on this file returned `success: true`, `errors: []`, `warnings: []`, exit 0. The human output showed `pathsNotRead` for `./archify`, `./archify-pr`, and `.` — the validator is schema-only for external sources and does not fetch or check those paths.

## 1. `ppt-master`

Exact proposed entry validated and installed as-is.

- Upstream manifest at `skills/.claude-plugin/plugin.json` has no `version`; entry has no `version`.
- Real-host install: exit 0, **15s**, `version = d643acb3e500-32c1cf49`, cache `.../plugins/cache/kiddliu/ppt-master/d643acb3e500-32c1cf49/`.
- Local synthetic git-subdir install: `version = f08136e53a3d-32c1cf49` (commit `f08136e53a3dcb98a95c4c906e2a8be02947259e`), confirming the version is **12-char commit SHA + `-` + 8-char subdirectory-path hash**.
- `claude plugin details ppt-master@kiddliu` → `Skills (1) ppt-master`; description from `plugin.json`. `plugin list --json` also reports `gitCommitSha` (full SHA) and `entryDeclarations: {strict: true, sourceIsExternal: true}`.
- Cache layout contains **only the `skills/` subdirectory contents**: `.claude-plugin/plugin.json`, `ppt-master/SKILL.md`, `ppt-master/scripts/`, etc. Files outside `skills/` in the source repo were not copied; no `.git`.
- Git shim observed for `git-subdir`:

```text
git clone --no-local --depth 1 --no-checkout -- <url> <temp_subdir>...
git sparse-checkout set --cone -- skills
git read-tree -u --reset <sha>
```

  No `--filter` / partial-clone option was observed. When the pinned SHA was an older commit than the shallow HEAD, the client additionally ran `git fetch --depth 1 origin <sha>` before `read-tree` and then resolved fine (no full-history fetch). Temp clone directories were removed after install.
- `git-subdir` URL shorthand (`hugohe3/ppt-master`) also passed validation; runtime shorthand not tested. `path` with leading `./` or trailing `/` passed validation. `path` containing `..` failed validation; missing `path` failed validation as `Invalid input`.
- Downstream Python dependencies (`requirements.txt`) remain outside Claude Code's automatic dependency mechanism (established previously); installing them into `${CLAUDE_PLUGIN_DATA}` or manually is still an open setup step.

## 2. `archify`

### 2.1 `archify-pr` core-resolution logic (read at HEAD `35b22303…`)

`archify-pr/bin/archify-pr.mjs` (4,356 bytes) resolves the core as follows:

```js
const here = path.dirname(fileURLToPath(import.meta.url));
const skillRoot = path.resolve(here, '..');
const home = process.env.HOME || process.env.USERPROFILE || os.homedir();

function siblingCandidates() {
  return [path.resolve(skillRoot, '..', 'archify', 'bin', 'archify.mjs')];
}

function globalCandidates() {
  return [
    path.join(home, '.agents', 'skills', 'archify', 'bin', 'archify.mjs'),
    path.join(home, '.codex', 'skills', 'archify', 'bin', 'archify.mjs'),
    path.join(home, '.claude', 'skills', 'archify', 'bin', 'archify.mjs'),
    path.join(home, '.cursor', 'skills', 'archify', 'bin', 'archify.mjs'),
    path.join(home, '.config', 'devin', 'skills', 'archify', 'bin', 'archify.mjs'),
    path.join(home, '.gemini', 'config', 'skills', 'archify', 'bin', 'archify.mjs'),
    path.join(home, '.gemini', 'antigravity', 'skills', 'archify', 'bin', 'archify.mjs'),
  ];
}
```

- Order: if `process.env.ARCHIFY_BIN` is non-empty, `path.resolve(ARCHIFY_BIN)` is checked as a file first. **If set to a missing file it errors immediately (`ARCHIFY_BIN points to a missing archify CLI: …`) and does not fall through.**
- Otherwise the first existing file in `siblingCandidates()` then `globalCandidates()` wins.
- If none exists it prints a diagnostic with code `archify-pr/core-skill-missing` (JSON when `--json`) and exits 1; it never downloads or installs anything.
- On success it `spawnSync(process.execPath, [resolved.core, ...args], { stdio: 'inherit' })`.
- Notable: `home` is `HOME`/`USERPROFILE`/`os.homedir()`, **not** `CLAUDE_CONFIG_DIR`; global candidates are all under `$HOME`, and project `.claude/skills/archify` is not checked.

### 2.2 Skill-bundle entry (works; the only direct shape exposing both skills)

Entry tested (both via local `url`/`file://` and exact `github` shape against real host):

```json
{
  "name": "archify",
  "source": {
    "source": "github",
    "repo": "tt-a1i/archify",
    "sha": "35b223035dc0f99287838ed3d51f9ac373877ffe"
  },
  "strict": false,
  "skills": ["./archify", "./archify-pr"]
}
```

- `--strict` validation passes (0 warnings). `validate` reports `pathsNotRead: ["./archify", "./archify-pr"]`.
- Local sim install: loads `Skills (2) archify, archify-pr`; internal `.agents/skills/archify-review/SKILL.md` is copied but **not** loaded. Cache root contains the whole repository working tree (`.agents`, `README.md`, `archify`, `archify-pr`, `docs/outside.bin`); version `2b9fe1571524`.
- Real-host install: exit 0, **21s**, version **`35b223035dc0`** (12-char commit SHA only — no subdir hash for `github`), cache **165M** containing the full repo (docs/examples/website/experiments/test/benchmarks included, `.git` excluded). `plugin details` lists both skills; `.agents` skills absent.
- **`skills` paths resolve at the repository root** for `github`/`url` sources: the whole repo is the plugin root, and both paths were found there. (For `git-subdir`, paths resolve relative to `source.path`, verified separately below.)
- Omitting `strict` (default true) also validated and installed with both skills; with no `plugin.json`, the entry is the manifest regardless of `strict`. Official README recommends `strict:false`. Future caveat: if upstream later adds a root `.claude-plugin/plugin.json`, `strict:false` + `skills` would become a conflicting-manifests error, whereas omitting `strict` would append the entry components to the manifest.
- Omitting `skills` entirely validates but loads **0 skills** at runtime (repo has no default `skills/` or root `SKILL.md`; `.agents/` is not scanned).
- **Clone cost / timeout:** observed clone command is depth-1 with no partial-clone filter: `git clone --no-local --depth 1 --no-recurse-submodules --no-checkout -- https://github.com/tt-a1i/archify.git <temp_github_...>`, then `git checkout <sha>`. Whole-tree fetch + full copy to cache. Real host took 21s here (within the 120s default); slower networks could hit the clone timeout (raise via `CLAUDE_CODE_PLUGIN_GIT_TIMEOUT_MS`). If the pinned SHA is an older commit than shallow HEAD, the client does `git fetch --depth 1 origin <sha>` (observed with local logs); if the SHA is not present in the repository at all, it escalated to `git fetch --unshallow` in one aborted probe — very expensive for this repo. A daily-refresh Action pinning the current `main` SHA avoids the older/unreachable cases in normal operation but the cache/update still moves 165 MB per version.

### 2.3 `git-subdir` single-skill entries and sibling analysis

Both proposed separate entries validate and load their individual skill:

| Entry | `source.path` | Version | Cache root contents | Loaded skills |
| --- | --- | --- | --- | --- |
| `archify` core | `archify` | `35b223035dc0-5ed64eba` | contents of `archify/` only (`SKILL.md`, `bin/archify.mjs`, `package.json`, …), 29M | 1: `archify` |
| `archify-pr` | `archify-pr` | `35b223035dc0-5cb05b2e` | contents of `archify-pr/` only (`SKILL.md`, `bin/archify-pr.mjs`, `references/`), 60K | 1: `archify-pr` |

Real-host install times: 7s (core), 4s (pr). With entry names literally `archify` and `archify-pr`, caches would be:

```text
.../plugins/cache/kiddliu/archify/<version>/bin/archify.mjs
.../plugins/cache/kiddliu/archify-pr/<version>/bin/archify-pr.mjs
```

The wrapper's computation for the installed `archify-pr` plugin:

```text
here      = .../cache/kiddliu/archify-pr/<version>/bin
skillRoot = path.resolve(here, '..') = .../cache/kiddliu/archify-pr/<version>
sibling   = path.resolve(skillRoot, '..', 'archify', 'bin', 'archify.mjs')
          = .../cache/kiddliu/archify-pr/archify/bin/archify.mjs   -> does NOT exist
```

It looks **inside the `archify-pr` plugin directory's parent** (`cache/<mkt>/archify-pr/archify/bin/...`), not at `cache/<mkt>/archify/<version>/bin/archify.mjs`. The core plugin, even if installed from the same marketplace and named `archify`, is in a different cache subtree. Nowhere under `archify-pr`'s plugin root contains a sibling `archify/` directory. Global candidates are also absent from a normal plugin install (plugin cache lives under `plugins/cache/`, not `$HOME/.claude/skills/archify`). Therefore neither `../archify/bin/archify.mjs` nor the global candidates resolve after a plain plugin install.

By contrast, with the **skill-bundle** entry, the cache root is `.../cache/kiddliu/archify/<version>/` containing both `archify/` and `archify-pr/`; the wrapper computes `.../archify/<version>/archify/bin/archify.mjs`, which exists (verified in both synthetic and real caches). The wrapper itself was not executed (untrusted upstream code); paths were verified statically against the actual cache layouts.

### 2.4 `git-subdir` `path: "."` / `"./"`

- Validation accepts `path: "."` (and `"./"` within `path`). Local installs of both succeed as plugin installs.
- Runtime results are broken: `git sparse-checkout set --cone -- .` writes patterns `/*` and `!/*/`, which materialize **only root-level files** and exclude all subdirectories. For `archify-dot` (`skills:["./archify","./archify-pr"]`), the cache contained only `README.md`; `plugin list` reported `Path not found: .../archify (skills)` and `.../archify-pr (skills)`, and `plugin details` showed 0 skills. `path: "./"` behaved identically.
- It does **not** avoid fetching the repository snapshot: the observed command was still `git clone --no-local --depth 1 --no-checkout -- <url> <temp>`, then `sparse-checkout set --cone -- .`, then `fetch --depth 1` (when needed) and `read-tree -u --reset <sha>`. The sparse step only narrows the checkout/copy, not the depth-1 tree download (no `--filter`).
- Version hashes: path `.` → `cdb4ee2a`; path `./` → `e3b0c442` (the empty-string SHA-256 prefix). Same `path` string always yields the same 8-hex suffix (`skills` → `32c1cf49` across both repos and commits; `archify` → `5ed64eba`; `archify-pr` → `5cb05b2e`) — the observed suffix is the first 8 hex chars of `SHA-256(path)`.

### 2.5 Can any supported entry/manifest field bridge `archify-pr` → core without vendoring?

No clean supported field does this:

- **`env`**: unknown in both `plugin.json` and marketplace entries. Validation warns `Unknown field 'env'. Claude Code ignores it at load time.` (`--strict` fails); runtime ignores it. There is no plugin-wide environment field.
- **`dependencies`**: installs/enables another plugin (so `archify-pr` could auto-install a core plugin), but it does not modify environment variables or the wrapper's lookup paths; the core still sits at `cache/<mkt>/<core>/<ver>/bin/archify.mjs`, which the wrapper never checks.
- **`${CLAUDE_PLUGIN_ROOT}`**: resolves inline in skill/command/agent Markdown and in hook/MCP/LSP fields, and is exported to hook/MCP/LSP processes — **not** to Bash-tool commands. Upstream `archify-pr/SKILL.md` does not contain such a variable, and it cannot set `ARCHIFY_BIN`.
- **`userConfig`**: values substitute via `${user_config.KEY}` in MCP/LSP config, exec-form hook args, and skill/agent content; `CLAUDE_PLUGIN_OPTION_<KEY>` is exported only to hook processes. Using it would require a modified skill (`archify-pr/SKILL.md` has no placeholder) or an exec-form hook; it still cannot set `ARCHIFY_BIN` for the Bash tool / wrapper.
- **`hooks`**: inline hooks are accepted in a manifest-less entry, and hook processes receive `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA`, `CLAUDE_PROJECT_DIR`, `CLAUDE_PLUGIN_OPTION_*`. Hooks cannot export env to Bash tool commands. A custom `SessionStart` hook could theoretically create a symlink at `$HOME/.claude/skills/archify` pointing into the core plugin cache (or edit settings) so the wrapper's global candidate matches, but that is custom bootstrap code with side effects outside the plugin, depends on plugin naming/cache layout, and is **UNTESTED**; it is not an `env`-style bridge.
- **User settings `env` (outside marketplace)**: Claude Code settings reference says top-level `env` sets variables for every session and its subprocesses, so a user could set `"ARCHIFY_BIN": "/stable/path/archify/bin/archify.mjs"`. This is user configuration, not part of the marketplace entry, and pointing at a versioned plugin cache path is fragile because `${CLAUDE_PLUGIN_ROOT}` changes on update. Not end-to-end tested with the upstream wrapper (wrapper not executed). A stable path requires a separate core checkout/global install.
- The wrapper's global candidate `$HOME/.claude/skills/archify/bin/archify.mjs` would work if the user separately installs the core globally with upstream's installer/manual copy (not project-scoped: project `.claude/skills` is not searched). That is an extra manual prerequisite, not something the marketplace plugin supplies.

### 2.6 Conclusion and minimal fallbacks

- **Direct shape meeting all three goals:** `github` (or `url`) whole-repo skill-bundle with `strict:false` and `skills:["./archify","./archify-pr"]` exposes both skills, preserves the sibling layout, needs no vendoring, and measured **21s / 165M cache** on this host (within the 120s default timeout). It is practical if a 165 MB cache and a 165 MB clone/copy per install/update are acceptable; that is the main caveat. `git-subdir` cannot express two sibling directories at once (only one `path`; root `.`/`./` is broken), and there is no plugin-source `sparsePaths`/`path` option on `github`/`url` (those fields exist only for marketplace sources).
- **Minimal fallbacks if 165 MB is unacceptable:**
  1. **Expose only the core `archify`** via `git-subdir` `path: "archify"` (7s / 29M; one skill) and drop `archify-pr`. Cleanest fully-direct/self-contained option.
  2. **Expose `archify-pr` via `git-subdir` `path: "archify-pr"`** (60K) plus require the user to either install the core globally so `$HOME/.claude/skills/archify/bin/archify.mjs` exists, or set `ARCHIFY_BIN` in user settings `env`. Not self-contained; the marketplace entry cannot do this itself; document the prerequisite and that project-scoped core installs / custom `CLAUDE_CONFIG_DIR` are not detected by the wrapper's global paths.
  3. **Vendor only a minimal two-skill plugin** (preserving `archify/` + `archify-pr/` sibling layout) — works but violates the no-vendoring preference.
  4. **Decision needed:** the whole-repo skill-bundle is the only zero-vendoring way to ship both skills today; accept its size or accept fallback 1/2.

## 3. `patent-disclosure-skill`

### 3.1 Skill-bundle variant matrix (exact `github` shape, local clone via URL rewrite; `v1-dot` also verified on real host)

All variants used:

```json
{
  "name": "patent-disclosure-skill",
  "source": {
    "source": "github",
    "repo": "handsomestWei/patent-disclosure-skill",
    "sha": "c314bf1caa87b67bd4af0bb35b8023b340c0b18e"
  },
  "strict": false,
  "skills": ["."]
}
```

| Variant (`skills` value) | Validate `--strict` | Runtime result | Loaded skills |
| --- | --- | --- | --- |
| `["."]` | pass | install + load OK, no warnings | **12**: `patent-disclosure-skill` (root router) + 11 subskills |
| `[".", "./skills/patent-application", … 11 explicit]` | pass | install + load OK, no warnings, deduped | 12 (same set) |
| `["./skills"]` | pass | install + load OK | 11 subskills; root router **not** loaded |
| no `skills` key | pass | install + load OK | 11 subskills; root router **not** loaded |
| 11 explicit subskill paths only | pass | install + load OK | 11 subskills; root router not loaded |
| `["./skills/"]` (trailing slash) | pass | install + load OK | 11 subskills |
| `["./"]` | pass | install + load OK | 12 — identical to `"."` (both denote plugin root per docs) |
| `["./../skills"]` | **pass (quirk)** | install OK but `plugin list` errors: `Path escapes plugin directory: ./../skills (skills)`; plugin still loads 11 from default `skills/` scan | 11 subskills |

Key mechanics:

- The `skills` key **adds to** the default `skills/` scan. Because the repo has a `skills/` directory, the 11 subskills load automatically whenever the plugin root is the repo root; `["."]` adds the root router skill on top. That is why `["."]` alone yields all 12 without listing subskills.
- `skills: ["."]` on a root-skill plugin is valid and loads the root `SKILL.md` as skill `patent-disclosure-skill`. The default `skills/` scan also picks up subskills, so no explicit subskill list is needed.
- `user-invocable: false` on the 11 subskills caused **no warnings and no drops**: all 11 appear in `plugin details` inventory, install/list show no warnings/errors, and validating the installed cache directory produced no warnings. Exact UI slash-menu hiding / model invocation behavior for `user-invocable: false` was not exercised (**UNTESTED**; inventory and loading confirmed).
- Root `SKILL.md` frontmatter `version: "5.7.0"` is not a plugin version; the computed plugin version is the 12-char source commit SHA: `c314bf1caa87`.
- Real-host install: 10s, cache 17M (du; 15.15 MB payload).

### 3.2 Cache layout, plugin root, and router relative reads

- Cache root: `.../plugins/cache/kiddliu/patent-disclosure-skill/c314bf1caa87/`.
- It preserves the **entire repository working tree** (minus `.git`): root `SKILL.md`, `skills/<11>/SKILL.md`, `scripts/`, `docs/`, `.github/`, `requirements.txt`, etc. (17M).
- The root router `SKILL.md` references `skills/patent-application/SKILL.md`, … `skills/patent-search/SKILL.md` (11 distinct paths). All 11 exist at the corresponding relative paths in the cache; none are missing. So the router's relative `skills/<name>/SKILL.md` reads resolve after install (disk layout verified; actual model-driven routing was not executed — **UNTESTED** end-to-end).
- Plugin root name is the entry name `patent-disclosure-skill`; skill inventory names are unprefixed in `plugin details` (`patent-application`, …, `patent-disclosure-skill`). Per plugin docs every plugin component is namespaced as `<plugin>:<skill>` (so the root router is addressed under `patent-disclosure-skill:patent-disclosure-skill` and subskills under `patent-disclosure-skill:<subskill>`); exact slash-menu rendering was not observed in the interactive UI (**UNTESTED**, derived from docs).
- Manifest-less install record stores `entryDeclarations: {skills:["."], strict:false, sourceIsExternal:true}` in `installed_plugins.json`; no `.claude-plugin/plugin.json` is created in the cache.

### 3.3 Path-rule quirks

- `"."` is explicitly allowed for `skills` (and `"./"` is equivalent to the plugin root); both loaded 12 skills.
- Validator quirk: `claude plugin validate --strict` rejects `../x` / `/abs` / bare names (`must start with "./"`) but **accepts `./../skills`**; runtime containment rejects it as `Path escapes plugin directory` while continuing to load other components. `validate` also does not check existence of paths from external sources (`pathsNotRead`); runtime failures appear as `Path not found` and the affected component is skipped.
- Root `SKILL.md` works as a plugin skill at the repo root when exposed with `skills: ["."]`: it loaded as skill `patent-disclosure-skill` (plus the 11 default-scanned subskills). With **no** `skills` key at the full repo root, the root SKILL.md was **not** auto-loaded (the existing default `skills/` directory takes the standard-layout scan slot → 11 subskills only); explicit `"."` is required for the router. The only no-`skills`-key case that loaded the root router was `git-subdir` `path:"."` (where sparse checkout left root `SKILL.md` present but omitted `skills/`, making the router's relative reads broken).

## 4. General answers

### 4.1 Minimal manifest-less skill-bundle entry that passes `validate --strict`

- Marketplace top level: `name`, `owner.name`, `plugins` are required; **`description` is required for `--strict`** — without it validation warns `No marketplace description provided…` and `--strict` exits 1. With a description, the three-plugin marketplace above exits 0 with zero warnings.
- Entry: only `name` and `source` are required; add `skills` when the repo has no manifest/default layout that already exposes the desired skills. **No `version`, entry `description`, `author`, or `strict` is required**, and omitting them produces no `--strict` warnings. `strict:false` is optional for manifest-less plugins (entry is the manifest regardless) and both forms installed correctly. Unknown keys (`bogusField`, `env`) trigger `Unknown field '<x>'. Claude Code ignores it at load time.` warnings and `--strict` failure.
- Minimal validated example (strict success, 0 errors/warnings):

```json
{
  "name": "kiddliu-min",
  "owner": { "name": "Kidd Liu" },
  "description": "Minimal probe",
  "plugins": [
    {
      "name": "patent-disclosure-skill",
      "source": {
        "source": "github",
        "repo": "handsomestWei/patent-disclosure-skill",
        "sha": "c314bf1caa87b67bd4af0bb35b8023b340c0b18e"
      },
      "skills": ["."]
    }
  ]
}
```

### 4.2 SHA pin changes, computed versions, and updates

- Version resolution confirmed empirically: no `version` in manifest/entry →
  - `github` / `url`: 12-char commit SHA (no suffix).
  - `git-subdir`: `<12-char commit SHA>-<8-char SHA-256(path) prefix>`.
- Changing **only** the `sha` pin changes the computed version and triggers an update:
  - `git-subdir` (`ppt-master`): `f08136e53a3d-32c1cf49` → `a9d8b2a7c4b4-32c1cf49`; `claude plugin update` reported `updated` and fetched the new commit; old cache dir got `.orphaned_at`.
  - `github` and `url` (`archify`): `2b9fe1571524` → `398160bce36f` for both; `claude plugin update` updated both.
  - With the catalog still pinning the old SHA, `claude plugin update` reported `already at the latest version (<old>)`, `updateOutcome: up_to_date`.
- `installed_plugins.json` updates `gitCommitSha` to the full new SHA; `version` changes. Previous version directories remain until cleanup and are marked `.orphaned_at` (cleanup after 14 days per docs).
- `git-subdir` reinstallation of the same commit with a different `path` yields a different suffix (and therefore a different version), as expected from the path hash.

### 4.3 `skills` path restrictions: `github` vs `git-subdir` vs `url`

- Schema/validation rules are the same for all source types: `skills` is a string or array of strings; each must be a directory path relative to the plugin root; prefixes `"./"` (or `"."`/`"./"` for the plugin root) are required; bare names, absolute paths, and leading `../` fail validation; trailing `/` is accepted. Directory semantics: either a folder holding `SKILL.md` directly or a folder of `<name>/SKILL.md` children (observed: `./skills` collection → 11; `"."` root with `skills/` default → 12; `./archify` single skill folder → skill `archify`).
- Resolution base differs:
  - **`github` / `url`**: plugin root = repository root (whole repo cloned and copied into cache). `./archify`, `./archify-pr`, `.` resolve at repo root. No plugin-source `path` or `sparsePaths` field exists on `github`/`url` plugin entries (only on marketplace sources `github`/`git`).
  - **`git-subdir`**: plugin root = contents of `source.path`. `skills` paths resolve relative to that subdirectory (e.g. with `path:"skills"` on the patent repo, `"."` loads the 11 subskill children; `./skills/patent-application` is not found relative to the subdir; `./patent-application` works). `path:"."`/`"./"` are broken for nested dirs because of the cone sparse-checkout root-only behavior.
- Validate-time vs load-time: for external sources `validate` only checks schema/prefix and does not read paths; existence and containment are enforced at install/load (`Path not found`, `Path escapes plugin directory`). Offending components are skipped; the rest of the plugin still loads.
- `skills` adds to the default `skills/` scan for plugins rooted at the repo root; for `git-subdir` subdir roots, the default scan looks for `<subdir>/skills/`, which may not exist (observed 0 skills for patent `path:"skills"` without a `skills` key).

## Blockers and untested items

**Blockers / constraints**

- `archify`: no single-path `git-subdir` entry can contain both sibling skills; `path:"."`/`"./"` use sparse patterns `/*` + `!/*/` and omit all subdirectories; separate `git-subdir` entries break the wrapper's sibling lookup; no manifest/entry `env` field exists. The only direct zero-vendor shape is the whole-repo `github`/`url` skill-bundle (165 MB cache; 21s real-host install here; daily updates move the full tree).
- `archify-pr` requires the core at a sibling of the `archify-pr` plugin root (only satisfied when both live in the same plugin root), at one of the seven `$HOME` global skill paths (not plugin cache), or via `ARCHIFY_BIN` in the process environment. Wrapper uses `HOME`, not `CLAUDE_CONFIG_DIR`, and ignores project `.claude/skills`.
- `ppt-master` and `patent-disclosure-skill`: no direct-source blockers. Python/browser dependencies remain outside Claude Code's plugin dependency installer.

**UNTESTED**

- Upstream `archify-pr.mjs` and `archify.mjs` were never executed (untrusted); resolution is from static code reading plus cache path existence checks.
- End-to-end model invocation of skills (including the patent root router's runtime relative reads and `user-invocable: false` UI/trigger behavior) was not performed; file layout and inventories were verified.
- Hook-based symlink/bootstrap workaround for `archify-pr`→core, and user-settings `env.ARCHIFY_BIN` end-to-end with the wrapper, were not tested (docs analysis only).
- Real-host install of `git-subdir` `path:"."`/`"./"` was not run (local install + direct git sparse-checkout/commands verified the mechanism and the same code path for `archify`/`archify-pr` paths was run on real host).
- `git-subdir` URL shorthand (`owner/repo`) and plugin entry `version` overriding the computed version were validated only, not installed.
- Release-asset/archive alternatives for `archify` were not evaluated.
