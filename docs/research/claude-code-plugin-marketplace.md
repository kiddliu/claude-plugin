# Claude Code Plugin Marketplace Research

**Retrieved:** 2026-12-22 (UTC)  
**Scope:** Primary-source specification facts for designing a Claude Code plugin marketplace in `kiddliu/claude-plugin`, plus a snapshot of the three candidate upstream skill repositories (`tt-a1i/archify`, `handsomestWei/patent-disclosure-skill`, `hugohe3/ppt-master`) and their local copies under `/home/kiddliu/Projects/.claude/skills/`.

**Method and source policy:** Claude Code documentation was read from `code.claude.com/docs` (the Markdown endpoints return `last-modified` headers dated 2026-12-22). The installed Claude Code CLI was inspected (`2.1.354`) and used only for read-only validation and an isolated temporary-config probe. Upstream repositories were inspected through the GitHub API and shallow clones into new empty directories under `/tmp`; no upstream script was executed. File comparisons used SHA-256 over regular files, excluding `.git`, `node_modules`, and `__pycache__`. Claims not verifiable from a primary source are marked **UNVERIFIED**.

## Part 1 - Claude Code plugin and marketplace specification

### 1.1 `.claude-plugin/marketplace.json`

A marketplace is a directory or repository containing `.claude-plugin/marketplace.json`. The directory containing `.claude-plugin/` is the **marketplace root**; relative plugin sources resolve from that root, not from inside `.claude-plugin/` ([Create a marketplace](https://code.claude.com/docs/en/plugins/create-marketplace#create-a-marketplace), [Marketplace reference: marketplace file](https://code.claude.com/docs/en/plugins/marketplace-reference#marketplace-file)). Each user can register only one marketplace per `name` ([Marketplace reference: marketplace file](https://code.claude.com/docs/en/plugins/marketplace-reference#marketplace-file)).

#### Required and optional top-level fields

`name`, `owner`, and `plugins` are required ([Marketplace reference: top-level fields](https://code.claude.com/docs/en/plugins/marketplace-reference#top-level-fields)).

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `name` | string | Yes | Marketplace identifier: letters, digits, `.`, `_`, `-`; must start with a letter or digit; no `..`. Users append it after `@` in plugin IDs. Reserved names and impersonation rules apply. |
| `owner` | object | Yes | Maintainer information. `owner.name` is required; `email` and `url` are optional. |
| `plugins` | array | Yes | Plugin entries. Each entry is validated on its own, so one invalid entry does not fail the marketplace. |
| `$schema` | string | No | JSON Schema URL for editor autocomplete; ignored at load time. |
| `description` | string | No | Marketplace description shown to users; validation warns when missing. |
| `version` | string | No | Marketplace manifest version. |
| `metadata.description` / `metadata.version` | string | No | Alternate location for `description` and `version`. |
| `metadata.pluginRoot` | string | No | Directory under which bare plugin source names resolve. Must be a relative path inside the marketplace. |
| `forceRemoveDeletedPlugins` | boolean | No | When `true`, a plugin removed from `plugins` is uninstalled on users' machines, with documented exceptions. |
| `allowCrossMarketplaceDependenciesOn` | array of strings | No | Marketplace names whose plugins may be installed as dependencies. |
| `renames` | object | No | Maps a former plugin `name` to its current name, or `null` if removed. |

Source: [Marketplace reference: top-level fields](https://code.claude.com/docs/en/plugins/marketplace-reference#top-level-fields), [Reserved names](https://code.claude.com/docs/en/plugins/marketplace-reference#reserved-names), [Rename or remove a plugin](https://code.claude.com/docs/en/plugins/host-marketplace#rename-or-remove-a-plugin).

Unknown top-level or entry keys are ignored at load time (a typo loads silently); `claude plugin validate` reports each unknown key as a warning ([Marketplace reference: marketplace file](https://code.claude.com/docs/en/plugins/marketplace-reference#marketplace-file)). `metadata.pluginRoot` allows a bare source such as `"formatter"` to resolve under `./plugins`; it does not affect sources beginning with `./`, and a source containing `/` is not a bare name ([Marketplace reference: bare names under pluginRoot](https://code.claude.com/docs/en/plugins/marketplace-reference#bare-names-under-pluginroot)).

#### Plugin entry fields

Each object in `plugins` requires `name` and `source` ([Marketplace reference: plugin entries](https://code.claude.com/docs/en/plugins/marketplace-reference#plugin-entries)).

| Field | Type | Notes |
| --- | --- | --- |
| `name` | string | Required. Entry identifier (the install ID `<entry-name>@<marketplace>`); letters, digits, `.`, `_`, `-`, starting with a letter or digit. |
| `source` | string or object | Required. Where to fetch the plugin; see source types below. |
| `description` | string | Shown in `/plugin` listings and details. |
| `version` | string | Plugin version. If `plugin.json` also sets `version`, `plugin.json` wins and validation warns. |
| `category` | string | Free-form catalog category. |
| `tags` | array of strings | Free-form search tags. |
| `strict` | boolean | Default `true`. Controls whether `plugin.json` is definitive for components. |
| `relevance` | object | Signals that tell Claude Code when to suggest the plugin. |
| `dependencies` | array | Items may be `"name"`, `"name@marketplace"`, or objects with `name`, `marketplace`, `version`. |
| `engines` | object | Semver range under `claude-code`, e.g. `{ "claude-code": ">=2.1.400" }`. |
| `defaultEnabled` | boolean | Default `true`; entry value overrides `plugin.json`. |
| `displayName` | string | Human-readable UI name; entry value overrides `plugin.json`. |
| `metadata` | object | Free-form data ignored by Claude Code. |
| `headers` | object | HTTP headers for this entry's `archive` download. |
| `headersHelper` | string | Command printing archive-download headers as JSON; the entry must also set `strict: false`. |

Apart from the directory-listing fields, a plugin entry also accepts every `plugin.json` field such as `author`, `homepage`, `repository`, `license`, `keywords`, `commands`, and `hooks` ([Marketplace reference: plugin entries](https://code.claude.com/docs/en/plugins/marketplace-reference#plugin-entries), [Plugin manifest reference: directory listing fields](https://code.claude.com/docs/en/plugins/manifest-reference#directory-listing-fields)).

**Strict mode and precedence:**

- If the fetched plugin has **no** `plugin.json`, the marketplace entry is the manifest regardless of `strict` ([Marketplace reference: how an entry combines with plugin.json](https://code.claude.com/docs/en/plugins/marketplace-reference#entry-and-plugin-json)).
- If `plugin.json` exists and `strict` is unset or `true`, Claude Code loads the manifest and appends the entry's `commands`, `agents`, `skills`, `outputStyles`, and `themes`; entry `hooks` matchers replace the manifest's matchers per event. Entry `mcpServers`, `lspServers`, `userConfig`, and `channels` do not apply when `plugin.json` exists ([Marketplace reference: strict mode](https://code.claude.com/docs/en/plugins/marketplace-reference#strict-mode)).
- If `plugin.json` exists and `strict: false` with any of those six component fields in the entry, the plugin fails to load with `Plugin <name> has conflicting manifests` ([Marketplace reference: strict mode](https://code.claude.com/docs/en/plugins/marketplace-reference#strict-mode)).
- `plugin.json`'s `version` overrides the entry's `version`; the entry's `defaultEnabled` and display fields override the manifest's ([Plugin manifest reference: metadata precedence](https://code.claude.com/docs/en/plugins/manifest-reference#metadata-precedence)).
- Entry `hooks` must be an inline object; file-path or array forms are not yet supported in a marketplace entry ([Marketplace reference: hooks in an entry](https://code.claude.com/docs/en/plugins/marketplace-reference#hooks-in-an-entry)).

#### Plugin source shapes (inside `marketplace.json`)

A plugin entry's `source` is either a relative path string or an object whose own `source` key names its type ([Marketplace reference: plugin sources](https://code.claude.com/docs/en/plugins/marketplace-reference#plugin-sources)).

| Type | Fields | Exact syntax and key rules |
| --- | --- | --- |
| Relative path | string | Must start with `./`, unless using a bare name under `metadata.pluginRoot`; `"."` means the marketplace root. A path containing `..` fails validation. Resolves only when Claude Code has the marketplace files: `github`, `git`, `file`, and `directory` sources yes; `url` and `settings` sources no. |
| `github` | `repo`, `ref`, `sha` | `repo` is `owner/repo`. `ref` is a branch or tag (defaults to repository default branch). `sha` is a full 40-character lowercase commit SHA; when both are set, `sha` wins. |
| `url` | `url`, `ref`, `sha` | Any git repository by URL: `https://`, `http://`, `file://`, or `git@`. No `owner/repo` shorthand. `.git` suffix is not required. |
| `git-subdir` | `url`, `path`, `ref`, `sha` | `url` accepts a full git URL or GitHub `owner/repo` shorthand. `path` is the subdirectory containing the plugin. Uses sparse checkout/partial clone where supported. |
| `npm` | `package`, `version`, `registry` | `package` is a registry package, a package with version appended, or an HTTPS tarball link. `version` may be a version, semver range, or dist-tag; omitted means `latest`. Install scripts do not run during fetch. |
| `archive` | `url`, `sha256` | HTTPS zip. `sha256` is 64 hex characters, uppercase or lowercase. Download/extraction limits apply. |
| `command` | `command`, `timeout`, `mode` | Command prints one absolute plugin-directory path and exits 0. `timeout` is 1-600 seconds (default 60); `mode` is `copy` (default) or `link`. |

Source: [Marketplace reference: plugin sources](https://code.claude.com/docs/en/plugins/marketplace-reference#plugin-sources). Examples from the reference:

```json
{
  "name": "formatter",
  "source": "./plugins/formatter"
}
```

```json
{
  "name": "formatter",
  "source": {
    "source": "github",
    "repo": "your-org/formatter",
    "ref": "v2.0.0",
    "sha": "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0"
  }
}
```

```json
{
  "name": "formatter",
  "source": {
    "source": "url",
    "url": "https://gitlab.example.com/your-group/formatter.git",
    "ref": "main"
  }
}
```

```json
{
  "name": "formatter",
  "source": {
    "source": "git-subdir",
    "url": "https://github.com/your-org/monorepo.git",
    "path": "tools/formatter"
  }
}
```

```json
{
  "name": "formatter",
  "source": {
    "source": "npm",
    "package": "@<SCOPE>/<NAME>",
    "version": "^2.0.0",
    "registry": "https://npm.example.com"
  }
}
```

```json
{
  "name": "formatter",
  "source": {
    "source": "archive",
    "url": "https://artifacts.example.com/formatter-2.0.0.zip",
    "sha256": "6bfa50e3d2e00c052b46abe51fff89346ac803e45771f76dcf6df1ab74cca5e1"
  }
}
```

```json
{
  "name": "formatter",
  "source": {
    "source": "command",
    "command": "my-tool claude-plugin-path",
    "timeout": 120
  }
}
```

Source for all snippets: [Marketplace reference: plugin sources](https://code.claude.com/docs/en/plugins/marketplace-reference#plugin-sources).

**Important distinction:** `url` and `github` mean different things as a **marketplace source** (where to fetch `marketplace.json`) than as a **plugin source** (where to fetch one plugin). As a marketplace source, `url` is a direct link to `marketplace.json`; as a plugin source, `url` is a git repository to clone. `git` exists only as a marketplace source; `git-subdir`, `archive`, and `command` exist only as plugin sources ([Marketplace reference: plugin sources](https://code.claude.com/docs/en/plugins/marketplace-reference#plugin-sources), [Marketplace reference: marketplace sources](https://code.claude.com/docs/en/plugins/marketplace-reference#marketplace-sources)).

### 1.2 Plugin manifest `.claude-plugin/plugin.json` and plugin layout

The manifest is at `.claude-plugin/plugin.json`. **The manifest is optional:** without it, Claude Code loads components found in the standard layout, and the plugin name comes from the marketplace entry or, for `--plugin-dir`, the directory name ([Plugin manifest reference: manifest file](https://code.claude.com/docs/en/plugins/manifest-reference#manifest-file)). Every other plugin file belongs at the plugin root, not inside `.claude-plugin/` ([Plugin manifest reference: manifest file](https://code.claude.com/docs/en/plugins/manifest-reference#manifest-file)).

#### Fields

`name` is the only required key ([Plugin manifest reference: fields](https://code.claude.com/docs/en/plugins/manifest-reference#fields)).

| Field | Notes |
| --- | --- |
| `name` | Required. No spaces, `@`, `:`, path separators, control characters, or bidi-formatting characters; use kebab-case. Every component is namespaced under it. |
| `displayName` | UI name in place of `name`; may contain spaces and casing. |
| `version` | Version string; not checked against semver. Setting it pins the plugin until the string changes. |
| `description`, `author`, `homepage`, `repository`, `license`, `keywords` | Metadata; `author.name` is required if `author` is present; `homepage` must parse as a URL; `license` is an SPDX identifier such as `MIT`. |
| `$schema` | JSON Schema URL for editor autocomplete; ignored at load time. |
| `metadata` | Free-form object ignored by Claude Code. |
| `icon`, `documentationUrl`, `supportUrl`, `privacyPolicyUrl`, `termsOfServiceUrl` | Directory-listing metadata for Anthropic's directory; ignored at load time and invalid in a marketplace entry. |
| `defaultEnabled` | Default `true`; whether the plugin starts enabled when the user has not set it. |
| `engines` | Semver range(s) under `claude-code`, e.g. `{ "claude-code": ">=2.1.400" }`. |
| `dependencies` | Plugins that must be enabled; entries are `"name"`, `"name@marketplace"`, or objects. |
| `userConfig` | Values Claude Code prompts the user for when enabling the plugin. |
| Component keys | `skills`, `commands`, `agents`, `hooks`, `mcpServers`, `lspServers`, `outputStyles`, `workflows`, and `experimental` (`themes`, `monitors`, `evals`). |
| `network`, `types`, `channels` | Additional runtime/mod metadata documented in the reference. |

Source: [Plugin manifest reference: fields](https://code.claude.com/docs/en/plugins/manifest-reference#fields).

Top-level unrecognized fields are stripped and warned about; unknown keys inside `userConfig` options, `channels`, `lspServers`, and `monitors` are errors ([Plugin manifest reference: unrecognized fields](https://code.claude.com/docs/en/plugins/manifest-reference#unrecognized-fields)). Every component path is relative to the plugin root, must start with `./` (or `"."` for `skills`), and must resolve inside the plugin root ([Plugin manifest reference: path rules](https://code.claude.com/docs/en/plugins/manifest-reference#path-rules)).

#### Standard layout

| Component | Default location | Contents |
| --- | --- | --- |
| Manifest | `.claude-plugin/plugin.json` | Optional metadata/configuration. |
| Skills | `skills/` | One `<name>/SKILL.md` per skill. A plugin with `SKILL.md` at its root, no `skills/`, and no `skills` key loads as a single skill. |
| Commands | `commands/` | Flat Markdown command files; docs prefer `skills/` for new plugins. |
| Agents | `agents/` | Agent Markdown files. |
| Hooks | `hooks/hooks.json` | Hook configuration. |
| MCP servers | `.mcp.json` | MCP server definitions. |
| LSP servers | `.lsp.json` | LSP server configurations. |
| Output styles | `output-styles/` | Output style Markdown files. |
| Workflows | `workflows/` | Workflow `.js` files. |
| Themes | `themes/` | Theme JSON files. |
| Monitors | `monitors/monitors.json` | Monitors array. |
| Executables | `bin/` | Files here are on the Bash tool's `PATH` while the plugin is enabled; claude.ai and Cowork do not install a plugin with this directory. |

Source: [Plugin manifest reference: standard layout](https://code.claude.com/docs/en/plugins/manifest-reference#standard-layout).

A plugin skill is invoked as `/<plugin>:<skill>`; the docs example is `/my-first-plugin:hello` ([Create a marketplace: create a marketplace](https://code.claude.com/docs/en/plugins/create-marketplace#create-a-marketplace)).

#### How manifest component keys combine with defaults

- `commands`, `agents`, `outputStyles`, `workflows`, `experimental.themes`, and `experimental.monitors` **replace** their default location.
- `skills` **adds** to the default `skills/` scan.
- `hooks`, `mcpServers`, and `lspServers` **merge** with their default files.

Source: [Plugin manifest reference: how each key combines with its default location](https://code.claude.com/docs/en/plugins/manifest-reference#how-each-key-combines-with-its-default-location).

`${CLAUDE_PLUGIN_ROOT}` points at the installed version directory and changes when the plugin updates; `${CLAUDE_PLUGIN_DATA}` (`~/.claude/plugins/data/<id>/`) persists across updates and is the documented place for installed dependencies, generated code, and caches ([Plugin manifest reference: environment variables](https://code.claude.com/docs/en/plugins/manifest-reference#environment-variables)).

#### Node/Python dependencies

When Claude Code copies a plugin into its cache, it automatically installs Node.js dependencies only when the plugin root contains both `package.json` and a supported lockfile (`bun.lock`, `npm-shrinkwrap.json`, or `package-lock.json`), with registry-only exact pins, HTTPS downloads, `--ignore-scripts`, and a 60-second timeout. Python dependencies are **not** installed by this mechanism; the loading reference explicitly lists Python dependencies among things that must be installed another way ([Plugin loading reference: Node.js package dependencies](https://code.claude.com/docs/en/plugins/loading.md#node-js-package-dependencies)).

### 1.3 Installing, updating, settings, cache, and fetch behavior

#### User commands

| Action | In a session | From the shell |
| --- | --- | --- |
| Add a marketplace | `/plugin marketplace add <source>` | `claude plugin marketplace add <source> [--scope user\|project\|local] [--sparse ...]` |
| List marketplaces | `/plugin marketplace list` | `claude plugin marketplace list [--json]` |
| Refresh marketplace listing | `/plugin marketplace update [name]` | `claude plugin marketplace update [name]` |
| Remove marketplace | `/plugin marketplace remove <name>` | `claude plugin marketplace remove <name>` |
| Install plugin | `/plugin install <name>@<marketplace>` | `claude plugin install <name>@<marketplace> [--scope ...]` |
| Update one plugin | `/plugin` panel: **Installed > Update now** | `claude plugin update <name>@<marketplace>` |
| Update marketplace and installed plugins | `/plugin` panel: **Marketplaces > Update marketplace** | No single documented shell equivalent; `claude plugin marketplace update <name>` refreshes the listing only |
| Validate | `/plugin validate <path>` | `claude plugin validate <path> [--strict] [--json] [--profile directory]` |
| Tag a plugin release | `/plugin tag [path]` | `claude plugin tag [path] [--push] [--dry-run]` |

Sources: [Plugin commands reference: claude plugin marketplace commands](https://code.claude.com/docs/en/plugins/cli-reference#claude-plugin-marketplace-commands), [Plugin commands reference: /plugin in a session](https://code.claude.com/docs/en/plugins/cli-reference#plugin-in-a-session), [Install and manage plugins: keep plugins updated](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated), [Install and manage plugins: manage marketplaces](https://code.claude.com/docs/en/plugins/install#manage-marketplaces).

The docs list **no `/plugin update <plugin>` slash command**. The session forms are the `/plugin` panel actions, `/plugin marketplace update`, and `/plugin install`; per-plugin updates are documented as `claude plugin update` or the panel's **Update now** action ([Plugin commands reference: /plugin in a session](https://code.claude.com/docs/en/plugins/cli-reference#plugin-in-a-session), [Install and manage plugins: update plugins now](https://code.claude.com/docs/en/plugins/install#update-plugins-now)).

`claude plugin install` and `claude plugin update` accept a bare `<plugin>` name as well as `name@marketplace` when the name is unambiguous; `update` refuses and lists qualified commands when installed plugins from different marketplaces share the name ([Plugin commands reference: plugin arguments](https://code.claude.com/docs/en/plugins/cli-reference#claude-plugin-commands), [Plugin commands reference: update by bare name](https://code.claude.com/docs/en/plugins/cli-reference#update-by-bare-name)).

`claude plugins` is an alias for `claude plugin`; `install`/`i`, `uninstall`/`remove`, `init`/`new`, and `marketplace remove`/`rm` have documented aliases ([Plugin commands reference: claude plugin commands](https://code.claude.com/docs/en/plugins/cli-reference#claude-plugin-commands)).

**Marketplace add inputs** ([Plugin commands reference: plugin marketplace add](https://code.claude.com/docs/en/plugins/cli-reference#plugin-marketplace-add)):

| Input | Source type | Fetch behavior |
| --- | --- | --- |
| `owner/repo`, `owner/repo#ref`, `owner/repo@ref` | `github` | Clone GitHub repository, pinned to `ref` if given. |
| `user@host:path[.git][#ref]` | `git` | Clone over SSH. |
| `http(s)://...` ending in `.git[#ref]`, containing `/_git/`, or a github.com/gitlab.com repo URL | `git` | Clone the URL. |
| Any other `http(s)://` URL | `url` | Fetch that URL as `marketplace.json` only. |
| `./path`, `../path`, `/path`, `~/path` to a directory | `directory` | Read directory in place. |
| Same path forms to a `.json` file | `file` | Read file in place. |

`/plugin install` can also take a git address such as `owner/repo` directly when typed by the user (v2.1.337+); for a repository with one plugin it installs at user scope ([Install and manage plugins: install from a git address](https://code.claude.com/docs/en/plugins/install#install-from-a-git-address)). `/plugin install <plugin> --marketplace <source>` and `claude plugin install <plugin> --marketplace <source>` add a marketplace and install in one command ([Install and manage plugins: add a marketplace and install in one command](https://code.claude.com/docs/en/plugins/install#add-a-marketplace-and-install-in-one-command)).

#### Scopes and settings

Install scopes write to different settings files ([Install and manage plugins: choose an install scope](https://code.claude.com/docs/en/plugins/install#choose-an-install-scope)):

- **user**: `~/.claude/settings.json`
- **project**: `.claude/settings.json` (committed; does not download the plugin on collaborators' machines)
- **local**: `.claude/settings.local.json`

When the same plugin is configured at multiple scopes, local overrides project, and project overrides user; managed settings can force-enable or block ([Plugin loading reference: find where a plugin is enabled](https://code.claude.com/docs/en/plugins/loading.md#find-where-a-plugin-is-enabled)).

`extraKnownMarketplaces` is an object mapping marketplace name to `{ "source": <marketplace source>, "autoUpdate": <boolean> }`. `enabledPlugins` maps `plugin-name@marketplace-name` to a boolean ([Settings reference: extraKnownMarketplaces](https://code.claude.com/docs/en/settings-reference#extraknownmarketplaces), [Settings reference: enabledPlugins](https://code.claude.com/docs/en/settings-reference#enabledplugins)). Example combining both:

```json
{
  "extraKnownMarketplaces": {
    "company-tools": {
      "source": {
        "source": "github",
        "repo": "company/claude-plugins"
      },
      "autoUpdate": true
    }
  },
  "enabledPlugins": {
    "code-review@company-tools": true,
    "deploy@company-tools": false
  }
}
```

Source shape: [Settings reference: extraKnownMarketplaces](https://code.claude.com/docs/en/settings-reference#extraknownmarketplaces).

Marketplace source types in `extraKnownMarketplaces` are `github` (`repo`, optional `ref`), `git` (`url`, optional `ref`), `url` (direct `marketplace.json` URL, optional `headers`, `headersHelper`), `file` (`path` to JSON), `directory` (`path`), and `settings` (inline `name` and `plugins`) ([Settings reference: marketplace source types](https://code.claude.com/docs/en/settings-reference#marketplace-source-types), [Marketplace reference: marketplace sources](https://code.claude.com/docs/en/plugins/marketplace-reference#marketplace-sources)). Repository-provided `extraKnownMarketplaces` entries are honored only after the workspace trust dialog; project `enabledPlugins` does not install the plugin, so each collaborator must run `claude plugin install <name>@<marketplace> --scope project` once ([Plugin loading reference: enabled in project settings but not installed](https://code.claude.com/docs/en/plugins/loading.md#enabled-in-project-settings-but-not-installed)).

#### Auto-update

Background auto-update is **off by default for third-party marketplaces**. It is on by default for `claude-plugins-official` and most official Anthropic marketplaces (except `knowledge-work-plugins` and `first-party-plugins`), and for marketplaces added from claude.ai. A user enables it in `/plugin` **Marketplaces**, or an admin sets `"autoUpdate": true` on the `extraKnownMarketplaces` entry; `marketplace.json` itself has no field to turn it on ([Plugin loading reference: which marketplaces and plugins auto-update](https://code.claude.com/docs/en/plugins/loading.md#which-marketplaces-and-plugins-auto-update), [Host and maintain a marketplace: turn on auto-update](https://code.claude.com/docs/en/plugins/host-marketplace#turn-on-auto-update)).

In an interactive session, after the first message, Claude Code waits a random delay of up to ten minutes, then refreshes every auto-update marketplace and updates installed plugins from them on disk. New versions load at next session start or after `/reload-plugins` ([Plugin loading reference: when auto-update runs](https://code.claude.com/docs/en/plugins/loading.md#when-auto-update-runs)). `DISABLE_UPDATES=1`, `DISABLE_AUTOUPDATER=1`, or `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` turns auto-update off unless `FORCE_AUTOUPDATE_PLUGINS=1` is also set ([Plugin loading reference: which marketplaces and plugins auto-update](https://code.claude.com/docs/en/plugins/loading.md#which-marketplaces-and-plugins-auto-update)).

Without auto-update, changes reach users through `/plugin marketplace update <name>` or `claude plugin update <plugin>@<name>` ([Host and maintain a marketplace: keep users up to date](https://code.claude.com/docs/en/plugins/host-marketplace#keep-users-up-to-date)).

#### Version computation and what triggers an update

`claude plugin update` and background auto-update compute a version again; if it matches `installed_plugins.json`, the cached files are not replaced ([Plugin loading reference: versions and updates](https://code.claude.com/docs/en/plugins/loading.md#versions-and-updates)). The computation order is ([Plugin loading reference: how Claude Code computes the version](https://code.claude.com/docs/en/plugins/loading.md#how-claude-code-computes-the-version)):

1. `plugin.json` `version`
2. Marketplace entry `version`
3. Otherwise by source type:

| Source type | Computed version when no version field is set |
| --- | --- |
| `github`, `url`, `git-subdir` | Commit SHA of the source, shortened to 12 characters; a `git-subdir` version also carries a hash of the subdirectory path. |
| `archive` | SHA-256 digest, shortened to 12 characters (the `sha256` pin or the downloaded file's digest). |
| Relative path inside a Git-hosted marketplace | Commit SHA of the installed directory. |
| Local directory, when neither plugin directory nor marketplace is a git repository | `unknown`. |
| `npm` | `unknown`. |
| `command` | 12-character hash of what the command produced, or `<manifest version>-<hash>` if the manifest sets a version. |

Consequences:

- Setting `"version": "1.0.0"` in `plugin.json` (or in the entry when the manifest does not set it) pins users until the string changes; pushing new commits without changing it does not deliver them.
- Omitting `version` in both places lets users track source commits; the commit SHA drives updates for git sources.
- For a `command` source, the command re-runs once per session and updates when the hash changes ([Plugin loading reference: when a command source re-runs](https://code.claude.com/docs/en/plugins/loading.md#when-a-command-source-re-runs)).
- `claude plugin tag` creates an annotated `<name>--v<version>` git tag and refuses when `plugin.json` and any enclosing marketplace entry disagree on version ([Plugin commands reference: plugin tag](https://code.claude.com/docs/en/plugins/cli-reference#plugin-tag)).

#### Git/ref/tag and marketplace refresh semantics

- `claude plugin marketplace update [name]` refreshes one marketplace or all listings. A marketplace added with a branch or tag `ref` updates to the latest commit of that `ref`, not the repository's default branch ([Plugin commands reference: plugin marketplace update](https://code.claude.com/docs/en/plugins/cli-reference#plugin-marketplace-update)).
- When run with no name in the shell, `claude plugin marketplace update` refreshes listings but leaves installed plugins at their current versions; `/plugin` **Marketplaces > Update marketplace** refreshes and updates installed plugins, except `command`/`headersHelper` entries ([Install and manage plugins: update plugins now](https://code.claude.com/docs/en/plugins/install#update-plugins-now)).
- For background auto-update on a git-hosted marketplace, Claude Code checks the remote for new commits. If the checkout is up to date, it leaves it; if the check finds new commits, or the check fails because it cannot reach/authenticate, Claude Code **clones the marketplace again and replaces the existing checkout**; if that clone fails, the old checkout stays ([Host and maintain a marketplace: what background auto-update does with credentials](https://code.claude.com/docs/en/plugins/host-marketplace#what-background-auto-update-does-with-credentials)). The troubleshooting docs confirm that "cloning a marketplace, and re-cloning one to update it" has a 120-second default timeout and can be raised with `CLAUDE_CODE_PLUGIN_GIT_TIMEOUT_MS` ([Troubleshoot plugins: Git clone timed out after 120s](https://code.claude.com/docs/en/plugins/troubleshooting.md#git-clone-timed-out-after-120s)).
- A marketplace source `ref` may be a branch, tag, or (on v2.1.324+) full lowercase commit SHA; pinning `ref` to a reviewed commit prevents refreshes from moving the marketplace ([Marketplace reference: fields by type](https://code.claude.com/docs/en/plugins/marketplace-reference#fields-by-type)). For plugin sources, `sha` takes precedence over `ref` when both are present ([Marketplace reference: plugin sources](https://code.claude.com/docs/en/plugins/marketplace-reference#plugin-sources)).
- For a `name@marketplace` install, Claude Code refreshes the named marketplace before lookup (unless local/file/directory/settings/seed, refreshed within 30 seconds, nonessential traffic disabled, or managed policy blocks it); `claude plugin install` with a bare name reads cached catalogs without refreshing ([Plugin loading reference: when Claude Code refreshes a marketplace before an install](https://code.claude.com/docs/en/plugins/loading.md#when-claude-code-refreshes-a-marketplace-before-an-install)).
- The docs describe re-cloning for marketplace refresh; they do **not** document the exact `git` command used for a single-plugin `claude plugin update` beyond recomputing version and fetching its source. No claim of `git pull` is made here; **UNVERIFIED** at the single-plugin implementation level.

#### On-disk cache and records

Claude Code keeps state under `~/.claude/plugins` unless `CLAUDE_CODE_PLUGIN_CACHE_DIR` is set ([Plugin loading reference: find plugins on disk](https://code.claude.com/docs/en/plugins/loading.md#find-plugins-on-disk)):

| Path | Contents |
| --- | --- |
| `cache/<marketplace>/<plugin>/<version>/` | One directory per installed version of a marketplace plugin. `<plugin>` is the entry name; `<version>` is the resolved version. `${CLAUDE_PLUGIN_ROOT}` points here, so the path changes every version. |
| `marketplaces/<name>/` | Clone or download of a marketplace added from GitHub, another Git host, or a URL. Local `file`/`directory` marketplaces have no copy here. |
| `data/<plugin-id>/` | Persistent plugin data (`${CLAUDE_PLUGIN_DATA}`), kept across updates. |
| `known_marketplaces.json` | Per-user record of fetched marketplaces with `source`, `installLocation`, `lastUpdated`, and `autoUpdate`. |
| `installed_plugins.json` | Install records with `scope`, `installPath`, and `version`. |
| `mcpb/` | Extracted MCP bundles. |
| `synced/`, `.trash/` | claude.ai-synced plugins and removed synced plugins. |

Relative-path plugins in a marketplace added from a local path load in place; edits take effect at next session start or `/reload-plugins` without a version bump. Every other marketplace plugin is copied into the version cache ([Plugin loading reference: in-place and copied plugins](https://code.claude.com/docs/en/plugins/loading.md#in-place-and-copied-plugins)). Files outside the plugin directory are not copied; a script that reads `../shared` will not find it in the cached copy ([Plugin loading reference: in-place and copied plugins](https://code.claude.com/docs/en/plugins/loading.md#in-place-and-copied-plugins)). Previous version directories receive `.orphaned_at` and are cleaned after 14 days, skipping versions in use ([Plugin loading reference: cleanup of previous versions](https://code.claude.com/docs/en/plugins/loading.md#cleanup-of-previous-versions)).

#### Fetch/cache limitations that matter for large or unusual repositories

- **URL-hosted marketplaces:** adding a bare `marketplace.json` URL downloads only that file; relative-path plugin entries fail at install. Use external `github`/`archive` sources or host the catalog in a git repository ([Host and maintain a marketplace: avoid relative-path entries in a URL-hosted marketplace](https://code.claude.com/docs/en/plugins/host-marketplace#avoid-relative-path-entries-in-a-url-hosted-marketplace)).
- **Git LFS:** clones do not download LFS content; LFS-tracked files arrive as pointer files ([Host and maintain a marketplace: keep plugin files out of Git LFS](https://code.claude.com/docs/en/plugins/host-marketplace#keep-plugin-files-out-of-git-lfs)).
- **Submodules:** v2.1.295+ fetches only submodules that hold plugin files, with rules depending on whether the plugin is at the root or in a subdirectory ([Marketplace reference: git submodules in the marketplace repository](https://code.claude.com/docs/en/plugins/marketplace-reference#git-submodules-in-the-marketplace-repository)).
- **Private repos:** Claude Code runs git non-interactively and relies on existing credentials; it has no token field. HTTPS credential helpers must supply an already-stored credential; SSH keys must not need a passphrase prompt. `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1` can force HTTPS for GitHub `owner/repo` ([Host and maintain a marketplace: grant access to a private marketplace](https://code.claude.com/docs/en/plugins/host-marketplace#grant-access-to-a-private-marketplace)).
- **Symlinks:** links within the plugin directory are preserved; links elsewhere in the same marketplace are dereferenced; links outside the marketplace are skipped ([Host and maintain a marketplace: share files within a marketplace with symlinks](https://code.claude.com/docs/en/plugins/host-marketplace#share-files-within-a-marketplace-with-symlinks)).
- **Clone timeout:** default 120 seconds; monorepos can use `--sparse`; `marketplace add --sparse` is supported for `github`/`git` ([Troubleshoot plugins: Git clone timed out after 120s](https://code.claude.com/docs/en/plugins/troubleshooting.md#git-clone-timed-out-after-120s)).
- **No fields for some policies/features:** `marketplace.json` has no field to turn on auto-update, restrict users, deprecate a plugin, or carry git credentials ([Host and maintain a marketplace: work around what a marketplace can't do](https://code.claude.com/docs/en/plugins/host-marketplace#work-around-what-a-marketplace-cant-do)).

#### Observed CLI behavior (Claude Code 2.1.354)

- `claude plugin --help` lists `install`, `update`, `uninstall`, `list`, `validate`, `marketplace`, `tag`, `init`, `details`, `enable`, `disable`, `prune`, `eval`, `test`, and `configure`.
- `claude plugin validate <path>` exists. Its help lists `--strict`, `--json`, and `--profile directory`; exit codes are `0` pass/warnings, `1` failure, `2` unexpected validator error ([Plugin commands reference: plugin validate](https://code.claude.com/docs/en/plugins/cli-reference#plugin-validate)).
- Validating the upstream `ppt-master` repository root printed `Validation passed` for `.claude-plugin/marketplace.json`. Validating its `skills/` plugin root printed `Validation passed with warnings`, with a warning that `version` is not specified. Validating `archify/` failed with `No manifest found in directory`. Validating the `patent-disclosure-skill` repository root (which has no plugin manifest) validated components and printed `Validation passed`.
- In an isolated `HOME`/`CLAUDE_CONFIG_DIR`, `claude plugin marketplace add <local-dir> --scope user` wrote an `extraKnownMarketplaces` entry of the form `{ "<name>": { "source": { "source": "directory", "path": "<path>" } } }` to user settings and a matching `known_marketplaces.json` record. Installing a versioned probe plugin wrote `installed_plugins.json` and a cache directory under `~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/`. This is consistent with the documented settings and cache paths above; the probe did not touch the repository or the real user configuration.

### 1.4 Referencing external GitHub repositories versus vendoring

A marketplace can reference an external GitHub repository directly; it does not have to vendor plugin files into the marketplace repository. Supported plugin sources include `github` (`repo` directly), `git-subdir` (a subdirectory of another repository), and `url` (any git repository) ([Marketplace reference: plugin sources](https://code.claude.com/docs/en/plugins/marketplace-reference#plugin-sources)). The official Anthropic marketplace itself uses this extensively. At commit `c9308d8f85c0dd11919e9c9620743e5246980241`, its `.claude-plugin/marketplace.json` has 316 plugin entries: 55 relative-path entries, 99 `git-subdir` entries, 161 `url` (git) entries, and 1 `command` entry. All 260 git-based external entries carry a `sha` pin; the single command entry is unpinned ([anthropics/claude-plugins-official marketplace.json](https://github.com/anthropics/claude-plugins-official/blob/c9308d8f85c0dd11919e9c9620743e5246980241/.claude-plugin/marketplace.json)). The `anthropics/claude-code` repository also publishes a 12-entry marketplace whose entries are all `git-subdir` sources pointing at `anthropics/claude-plugins-official`, pinned with `ref: "main"` but no `sha` ([anthropics/claude-code marketplace.json](https://github.com/anthropics/claude-code/blob/5871ec6ea95113fc2d9de352db98b91eb6a48862/.claude-plugin/marketplace.json)).

**Skill-bundle plugins:** the official marketplace README documents a pattern for a source repository that ships skills without `.claude-plugin/plugin.json`: the marketplace entry sets `"strict": false` and an explicit `skills` array of directories relative to `source.path`, each containing a `SKILL.md` ([official README: skill-bundle plugins](https://github.com/anthropics/claude-plugins-official/blob/c9308d8f85c0dd11919e9c9620743e5246980241/README.md#skill-bundle-plugins)). This matches the marketplace-reference rule that an entry is the manifest when the fetched plugin has no `plugin.json` ([Marketplace reference: how an entry combines with plugin.json](https://code.claude.com/docs/en/plugins/marketplace-reference#entry-and-plugin-json)). Official examples include `amd-skills` (`git-subdir` source with `skills` paths) and `box` (`url` source with `skills` paths) ([official marketplace.json](https://github.com/anthropics/claude-plugins-official/blob/c9308d8f85c0dd11919e9c9620743e5246980241/.claude-plugin/marketplace.json)).

What each approach means for staying current:

| Approach | Update behavior (per docs) | Tradeoffs |
| --- | --- | --- |
| External `github`/`url`/`git-subdir`, no `version`, no `sha` | Computed version is the source commit SHA (12 chars, plus subdir hash for `git-subdir`). New upstream commits change the version; users get them when marketplace auto-update is on or when they update manually. | Tracks upstream closely, including unreviewed main-branch changes. Large upstream repos can make clones slow; `git-subdir` can sparse-checkout one subdirectory. |
| External source with `ref` branch/tag | `ref` defaults to default branch; marketplace updates follow the latest commit of that ref. | Follows a release line, but a moving branch/tag still changes. |
| External source with `sha` (or marketplace source `ref` = full SHA) | Exact commit pin; computed version stays fixed until the pin is changed. | Reproducible; no automatic pickup of upstream changes. Official marketplace pins all 260 external git entries by `sha`. |
| Upstream plugin has its own `version` in `plugin.json` | Manifest `version` wins over entry `version`; users stay on the cached copy until the author changes that string, regardless of new commits. | Upstream controls update cadence; the marketplace cannot override it with an entry version. |
| Vendored plugin with relative path | In a Git-hosted marketplace, computed version is the commit SHA of the installed directory when no version is set; in a local-path marketplace, files load in place and `version` is ignored. | Full control and applicable when upstream has no manifest or layout is unsuitable, but requires syncing files and licensing/attribution handling. |
| URL-hosted marketplace with relative-path entries | Only `marketplace.json` is downloaded; relative plugin paths cannot resolve. | Unsuitable for a vendored-plugin catalog; use a git-hosted marketplace or external sources. |

Sources: [Plugin loading reference: how Claude Code computes the version](https://code.claude.com/docs/en/plugins/loading.md#how-claude-code-computes-the-version), [Host and maintain a marketplace: release a new version](https://code.claude.com/docs/en/plugins/host-marketplace#release-a-new-version), [Host and maintain a marketplace: hold users on one version](https://code.claude.com/docs/en/plugins/host-marketplace#hold-users-on-one-version), [Plugin loading reference: in-place and copied plugins](https://code.claude.com/docs/en/plugins/loading.md#in-place-and-copied-plugins), [Host and maintain a marketplace: avoid relative-path entries in a URL-hosted marketplace](https://code.claude.com/docs/en/plugins/host-marketplace#avoid-relative-path-entries-in-a-url-hosted-marketplace).

For a marketplace hosted in a git repository, relative-path plugins also require the marketplace repository to be cloned as a whole; this is why the docs recommend `git-subdir` for a subdirectory of another repository ([Marketplace reference: plugin sources](https://code.claude.com/docs/en/plugins/marketplace-reference#plugin-sources)). A URL-hosted `marketplace.json` can reference only standalone sources such as `github`, `git-subdir`, `url` (git), `npm`, `archive`, or `command`.

### 1.5 Official validation, schema URLs, and example marketplaces

**Official validator.** `claude plugin validate <path>` is documented and observed. Given a directory, it validates `.claude-plugin/marketplace.json` if present, otherwise `.claude-plugin/plugin.json`, otherwise skill/agent/command files; if both marketplace and plugin manifests exist in the same directory, it validates both (v2.1.289+) ([Plugin commands reference: validate a directory](https://code.claude.com/docs/en/plugins/cli-reference#validate-a-directory)). It reports JSON syntax, required fields, name rules, relative paths with `..`, unknown fields as warnings, and nested `plugin.json` problems ([Create a marketplace: problems that validation reports](https://code.claude.com/docs/en/plugins/create-marketplace#problems-that-validation-reports)). Flags are `--strict`, `--json`, and `--profile directory`; it does not perform all install-time fetches or checks ([Plugin commands reference: plugin validate](https://code.claude.com/docs/en/plugins/cli-reference#plugin-validate), [Create a marketplace: problems that surface when you add or install](https://code.claude.com/docs/en/plugins/create-marketplace#problems-that-surface-when-you-add-or-install)).

**JSON Schema URL.** The docs define `$schema` as an optional string for editor autocomplete and state it is ignored at load time, but do **not** publish an official schema URL ([Marketplace reference: top-level fields](https://code.claude.com/docs/en/plugins/marketplace-reference#top-level-fields), [Plugin manifest reference: fields](https://code.claude.com/docs/en/plugins/manifest-reference#fields)). Observed on 2026-12-22:

- `anthropics/claude-plugins-official`'s `marketplace.json` still declares `"$schema": "https://anthropic.com/claude-code/marketplace.schema.json"` ([official marketplace.json](https://github.com/anthropics/claude-plugins-official/blob/c9308d8f85c0dd11919e9c9620743e5246980241/.claude-plugin/marketplace.json)); fetching that URL returned HTTP 404.
- `anthropics/claude-code`'s marketplace declares `"$schema": "https://json.schemastore.org/claude-code-marketplace.json"` ([claude-code marketplace.json](https://github.com/anthropics/claude-code/blob/5871ec6ea95113fc2d9de352db98b91eb6a48862/.claude-plugin/marketplace.json)).
- SchemaStore, a third-party schema catalog, lists `claude-code-plugin-manifest.json` for `**/.claude-plugin/plugin.json` and `claude-code-marketplace.json` for `**/.claude-plugin/marketplace.json` ([SchemaStore catalog](https://www.schemastore.org/api/json/catalog.json)). Both endpoints returned HTTP 200 with draft-07 schemas generated 2026-04-23. These are not Anthropic-published documents; `claude plugin validate` is the authoritative runtime check.

**Example repositories:**

- `anthropics/claude-plugins-official` (`main` at `c9308d8f85c0dd11919e9c9620743e5246980241`): official marketplace catalog and plugin implementations. Its README also documents `strict: false` + explicit `skills` for skill-bundle plugins and notes that third-party submissions are being moved to claude.ai/directory ([repository](https://github.com/anthropics/claude-plugins-official), [README](https://github.com/anthropics/claude-plugins-official/blob/c9308d8f85c0dd11919e9c9620743e5246980241/README.md), [marketplace.json](https://github.com/anthropics/claude-plugins-official/blob/c9308d8f85c0dd11919e9c9620743e5246980241/.claude-plugin/marketplace.json)).
- `anthropics/claude-code` (`main` at `5871ec6ea95113fc2d9de352db98b91eb6a48862`): repository with `.claude-plugin/marketplace.json` listing 12 `git-subdir` plugins from `claude-plugins-official` ([repository](https://github.com/anthropics/claude-code), [marketplace.json](https://github.com/anthropics/claude-code/blob/5871ec6ea95113fc2d9de352db98b91eb6a48862/.claude-plugin/marketplace.json)).

## Part 2 - Upstream repositories

### Snapshot

| Repository | Default branch | Latest commit on default branch | Latest release/tag | License |
| --- | --- | --- | --- | --- |
| [tt-a1i/archify](https://github.com/tt-a1i/archify) | `main` | `35b223035dc0f99287838ed3d51f9ac373877ffe` (2026-12-21T03:01:53Z) | `v3.4.0`, published 2026-12-18T19:03:10Z; tag commit `50e924bcff4a9c89feb831b3ba94539e9cd84f72` (2026-12-18T18:38:37Z); `main` is ahead | Apache-2.0 (current; historical MIT grants noted) |
| [handsomestWei/patent-disclosure-skill](https://github.com/handsomestWei/patent-disclosure-skill) | `main` | `c314bf1caa87b67bd4af0bb35b8023b340c0b18e` (2026-12-21T15:25:51Z) | None (no tags, no GitHub releases) | MIT |
| [hugohe3/ppt-master](https://github.com/hugohe3/ppt-master) | `main` | `d643acb3e500deafd46ad53f05a6b540fc96c725` (2026-12-21T14:44:47Z) | `v8.0.0`, published 2026-12-21T14:44:59Z; tag points at the same commit | MIT |

Metadata sources: repository metadata, commit, release, tag, and license endpoints via GitHub API on 2026-12-22; commit URLs: [archify HEAD](https://github.com/tt-a1i/archify/commit/35b223035dc0f99287838ed3d51f9ac373877ffe), [archify v3.4.0 commit](https://github.com/tt-a1i/archify/commit/50e924bcff4a9c89feb831b3ba94539e9cd84f72), [archify v3.4.0 release](https://github.com/tt-a1i/archify/releases/tag/v3.4.0), [patent HEAD](https://github.com/handsomestWei/patent-disclosure-skill/commit/c314bf1caa87b67bd4af0bb35b8023b340c0b18e), [ppt-master HEAD](https://github.com/hugohe3/ppt-master/commit/d643acb3e500deafd46ad53f05a6b540fc96c725), [ppt-master v8.0.0 release](https://github.com/hugohe3/ppt-master/releases/tag/v8.0.0).

### 2.1 `tt-a1i/archify`

**Identity and license.** Repository: <https://github.com/tt-a1i/archify>. Default branch `main`; HEAD `35b223035dc0f99287838ed3d51f9ac373877ffe` (2026-12-21T03:01:53Z). Latest release `v3.4.0` (published 2026-12-18) points at commit `50e924bcff4a9c89feb831b3ba94539e9cd84f72`; the `main` HEAD is newer, so the release tag is behind `main` ([release](https://github.com/tt-a1i/archify/releases/tag/v3.4.0), [HEAD commit](https://github.com/tt-a1i/archify/commit/35b223035dc0f99287838ed3d51f9ac373877ffe)). The repository `LICENSE` is Apache-2.0; the README says current source and packages are Apache-2.0 while historical MIT grants remain in `NOTICE` and `LICENSE-MIT` ([LICENSE](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/LICENSE), [README_EN license](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/README_EN.md#license)). The core skill frontmatter says `license: Apache-2.0`; the local 3.2.0 copy still says MIT.

**Plugin status.** Not a Claude Code plugin: no `.claude-plugin/plugin.json` or `.claude-plugin/marketplace.json` exists in the tree at HEAD. It is a monorepo containing two distributable skills plus four repository-internal skills:

| Exact `SKILL.md` path | Frontmatter `name` | Frontmatter `description` |
| --- | --- | --- |
| `archify/SKILL.md` | `archify` | "Use when visualizing requirements, Mermaid or code as architecture, workflow, sequence, data-flow, lifecycle/state, ERD, class, tree, timeline or waterfall diagrams. Show a complete behavior on canvas with distinct roles, the key guard or failure and the outcome. Use role sublabels and verified cards where helpful. Standalone HTML with image/SVG/WebM export and guided video. Code Analysis maps repos with repository evidence. Not for dashboards. By default, briefly offer Explainers. Generate only on request (做成一页, 用页面讲). [archify explainer: on-demand] [archify explainer: proactive]." |
| `archify-pr/SKILL.md` | `archify-pr` | "Explain git branch changes, diffs, GitHub pull requests and GitLab merge requests with architecture, workflow, sequence, ERD or lifecycle diagrams. Offer optional diagrams for material architecture, flow, schema or async-state changes. Build and attach Camo-safe dual-theme story or static diagrams when the user agrees or asks. Requires the core archify Skill." |
| `.agents/skills/archify-review/SKILL.md` | `archify-review` | "Review Archify issues, PRs, or code through value, cost, and impact to support evidence-based maintenance decisions. Use for issue triage, change reviews, and code quality assessments." (`metadata.internal: true`) |
| `.agents/skills/archify-tuning/SKILL.md` | `archify-tuning` | "Improve Archify diagram accuracy, visual quality and complete authoring speed with fewer repairs. Use for generation experiments or evaluating changes to layout, routing, diagnostics, authoring instructions and acceptance rules against actual diagrams and agent traces." (`metadata.internal: true`) |
| `.agents/skills/simplify-codebase/SKILL.md` | `simplify-codebase` | "Simplification audit or authorized codebase simplification whose stated objective is to remove accidental complexity. Use for evidence-backed deletion or consolidation of dead code, duplicate state, redundant APIs or layers, ownerless abstractions, obsolete compatibility or design records, and over-engineering in any language; also use for 代码简化 or 熵回收. Do not use for general code review, onboarding, style-only refactoring, or performance tuning." (`metadata.internal: true`) |
| `.agents/skills/test-value/SKILL.md` | `test-value` | "Improve test value and feedback cost when auditing slow, flaky, redundant or brittle tests; choosing tests during implementation; or reviewing test changes before a commit or PR. Keep ordinary implementation and pre-commit use scoped to the affected behavior, not a repository-wide audit." (`metadata.internal: true`) |

Sources: [archify/SKILL.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify/SKILL.md), [archify-pr/SKILL.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify-pr/SKILL.md), [.agents/skills/archify-review/SKILL.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/.agents/skills/archify-review/SKILL.md), [archify-tuning/SKILL.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/.agents/skills/archify-tuning/SKILL.md), [simplify-codebase/SKILL.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/.agents/skills/simplify-codebase/SKILL.md), [test-value/SKILL.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/.agents/skills/test-value/SKILL.md). The README's installer installs exactly two skills, `archify` and `archify-pr` ([llms.txt](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/llms.txt#L1)).

**Contents relevant to packaging.** At GitHub's tree API, the repository has 2,534 blobs totaling 164,937,712 bytes (about 164.9 MB); a depth-1 clone occupied 214 MB on disk. The `archify/` skill directory alone has 789 files totaling 27,609,015 bytes (27.6 MB); `archify-pr/` is 56 KB. The repository has 1,050 `.mjs`, 389 `.json`, 286 `.md`, 157 `.png`, 115 `.jpg`, and 93 `.html` blobs. No hooks, commands, agents, MCP, or LSP config files were found. The core skill includes `archify/bin/archify.mjs`, `archify/explainer/`, `archify/renderers/` (12 subdirectories, including renderer and shared/explainer directories), `archify/modules/code-analysis/`, `archify/scripts/`, schemas, references, examples, and assets; large bundled files include `archify/modules/code-analysis/vendor/typescript.cjs` (9,938,268 bytes) and `archify/renderers/shared/generated-validators.mjs` (1,637,714 bytes). The repository root also contains large non-skill directories; `du -sh` reports `docs/` 66 MB, `examples/` 34 MB, `website/` 7.7 MB, `experiments/` 8.7 MB, `test/` 9.8 MB, and `benchmarks/` 3.3 MB.

Runtime: Node.js `>=18` is declared in `archify/package.json`; that package has no `dependencies` (only `devDependencies` such as `ajv` and `simple-icons`, plus `package-lock.json`), and the skill says "No install is required inside the skill package" ([archify/package.json](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify/package.json), [archify/SKILL.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify/SKILL.md#L140)). `finalize` includes real-browser `browser-check` gates; browser evidence uses Chrome/Chromium or Microsoft Edge through DevTools, and SVG export uses Chrome/Chromium ([archify/SKILL.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify/SKILL.md#L58), [delivery-contract.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify/references/delivery-contract.md#L527)). The `archify-pr` wrapper locates the core skill at sibling `../archify/bin/archify.mjs`, global agent skill directories, or `ARCHIFY_BIN` ([archify-pr.mjs](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify-pr/bin/archify-pr.mjs#L26)).

There is a built-in update checker: the skill release metadata points to `https://archify.si/skill-updates/archify/stable.json`, and README says Archify "may GET the fixed stable manifest solely to show an optional reminder; it never downloads or installs updates" and "Archify never installs updates automatically" ([skill-release.json](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify/skill-release.json), [README_EN install/update](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/README_EN.md#L252)). `ARCHIFY_UPDATE_CHECK_DISABLED=1` disables the check; `ARCHIFY_UPDATE_NOTICE_DISABLED=1` or `--no-update-notice` suppresses the notice ([README_EN](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/README_EN.md#L285), [update-awareness.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify/references/update-awareness.md)).

**How upstream expects installation/update today.** README's primary path is the generic skills installer, not a Claude Code plugin marketplace: tell an agent to read `https://raw.githubusercontent.com/tt-a1i/archify/main/llms.txt`, or run `npx -y skills@latest add https://archify.si --skill archify --skill archify-pr --agent <agent> --global --copy --yes` (or `npx skills use tt-a1i/archify@archify --agent codex` for a trial). Manual Claude Code installation is copying/unzipping into `~/.claude/skills/` or `.claude/skills/`; the README also points to an `archify.zip` asset on GitHub Releases ([README_EN quick start](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/README_EN.md#L252), [README_EN installation options](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/README_EN.md#L513)). Update guidance is to rerun the installer or download the latest release; the built-in checker only displays a reminder (no install).

**Local copy comparison.** Local `/home/kiddliu/Projects/.claude/skills/archify` (no `.git`) compares to upstream `archify/` at HEAD: local has 200 files / 17,812,933 bytes; upstream `archify/` has 789 files / 27,609,015 bytes. 62 files are byte-identical, 121 differ, 17 exist only locally (mostly older rendered HTML examples and locale files), and 606 exist only upstream. Local `skill-release.json` and `package.json` say version `3.2.0`; upstream says `3.4.0`; upstream `SKILL.md` frontmatter is also `metadata.version: "3.4"` and Apache-2.0, while local is `3.2` and MIT. Local has only the core `archify` skill, not `archify-pr`. The local copy is substantially older and not a git checkout.

### 2.2 `handsomestWei/patent-disclosure-skill`

**Identity and license.** Repository: <https://github.com/handsomestWei/patent-disclosure-skill>. Default branch `main`; HEAD `c314bf1caa87b67bd4af0bb35b8023b340c0b18e` (2026-12-21T15:25:51Z). `git ls-remote` shows no tags and the GitHub releases endpoint returned no releases. `LICENSE` is MIT, copyright 2026 handsomestWei ([LICENSE](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/LICENSE), [HEAD commit](https://github.com/handsomestWei/patent-disclosure-skill/commit/c314bf1caa87b67bd4af0bb35b8023b340c0b18e)).

**Plugin status.** Not a Claude Code plugin: no `.claude-plugin/` directory or manifest exists. It is a root-skill package with a root routing `SKILL.md` and 11 subskills under `skills/` (12 `SKILL.md` files total). The root frontmatter has `version: "5.7.0"`, `user-invocable: true`, and a large Chinese/English description; the subskills set `user-invocable: false`.

Exact paths and frontmatter:

| Exact `SKILL.md` path | Frontmatter `name` | Frontmatter `description` |
| --- | --- | --- |
| `SKILL.md` | `patent-disclosure-skill` | "中国专利技能：挖掘专利点并撰写发明/实用新型/外观设计交底书；规划保护型1+N专利布局；将已有交底改写为申请文件四件套；规划发明母案与分案并核对原始披露；依据发明人材料衔接交底与申请；点名时把申请文件合并成文风，并按案件蒸馏权要选择思路，写交底或申请时可参考蒸馏结果；按著录项目检索公布公告，点名海外时检索美欧日韩等海外专利；解读中国及海外专利文献；基于已入库解读生成专利地图；对照审查政策撰写简报；辅助审查意见答复；编制权利要求对照表底稿（不构成法律意见）。\| China patents: mine patent points and draft invention/utility-model/design disclosures; plan protective 1+N patent layouts; convert an existing disclosure into application documents; plan invention divisionals and check original disclosure; sequence disclosure and application from inventor materials; on request, merge drafting style from application documents and split claim-selection playbooks by case, then apply them when drafting disclosures or applications; search CNIPA bibliographic records, and overseas patents via Google Patents on request; interpret Chinese and overseas patent documents; generate a patent map from an interpreted vault; prepare examination-policy briefs; assist office-action responses; and prepare claim-chart worksheets (not legal opinions)." |
| `skills/patent-application/SKILL.md` | `patent-application` | "申请文件：把已有交底写成权利要求书、说明书、摘要与说明书附图；规划发明母案与分案并核对原始披露。四件套须指定交底目录。内容争议写入问题清单，交付后请确认须摘要清单。已有产出上改稿则另存新时间戳目录。须显式触发。" |
| `skills/patent-chart/SKILL.md` | `patent-chart` | "权利要求对照表：独权拆成技术特征，逐格比对对比文件/产品/标准，附证据与强弱。用于无效对照、FTO 初筛、侵权/EoU、SEP、可专利性底稿。须点名。不出法律意见。" |
| `skills/patent-disclosure/SKILL.md` | `patent-disclosure` | "中国专利交底书：发明/实用新型/外观设计的专利点挖掘、轻量查新与成文。" |
| `skills/patent-distill/SKILL.md` | `patent-distill` | "专利蒸馏：把多份申请合并成一份文风；按案件从交底与权要的对照抽出权要选择思路。" |
| `skills/patent-docket/SKILL.md` | `patent-docket` | "按发明人/工程师给的材料一趟写出交底书和申请文件；申请问题清单上的缺口最多改三轮。缺技术事实就问人，不编。触发：交底申请一起做、从零出交底和申请、一条龙、帮写交底再出申请、按清单改、会稿、案卷、/patent-docket。" |
| `skills/patent-exam-policy/SKILL.md` | `patent-exam-policy` | "给交底用的政策简报：对照国知局近期口径，说明对交底写法/本稿的影响，并提示申请书式。技能进化仅为旁路，默认只改交底包，须另点名才改文件。" |
| `skills/patent-layout/SKILL.md` | `patent-layout` | "保护型 1+N 专利布局：分解 → 突围 → 功效矩阵 → 立项，出单文件 HTML（保护圈 / 族树 / 绕行路线 / 功效矩阵 / 立项校验）；确认后为每件出分件简报并派工交底包。触发：专利布局、专利围栏、族树、保护型 1+N、做围栏、/patent-layout。只护自己的核心，不做制衡型围别人。" |
| `skills/patent-map/SKILL.md` | `patent-map` | "专利地图：基于通俗解读已入库的 Obsidian 案例，点名后打开五种图。地形按 bge-small-zh 向量摊开。" |
| `skills/patent-oa/SKILL.md` | `patent-oa` | "审查答复辅助：审查意见问答与草稿；库薄时引导案例入库。须显式触发。" |
| `skills/patent-reader/SKILL.md` | `patent-reader` | "专利通俗解读：中国或海外（美欧日韩等）公开号 / PDF 成通俗笔记、图谱与 Obsidian 入库。" |
| `skills/patent-search/SKILL.md` | `patent-search` | "专利著录检索：中国专利公布公告（发明人、申请人、分类号、名称、摘要；也可从单图或权利要求生成名称/摘要关键字后查询）；用户点名海外时，用 Google Patents 检索美欧日韩等海外专利。" |

Sources: [root SKILL.md](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/SKILL.md), [skills/patent-application/SKILL.md](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/skills/patent-application/SKILL.md), [patent-chart](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/skills/patent-chart/SKILL.md), [patent-disclosure](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/skills/patent-disclosure/SKILL.md), [patent-distill](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/skills/patent-distill/SKILL.md), [patent-docket](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/skills/patent-docket/SKILL.md), [patent-exam-policy](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/skills/patent-exam-policy/SKILL.md), [patent-layout](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/skills/patent-layout/SKILL.md), [patent-map](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/skills/patent-map/SKILL.md), [patent-oa](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/skills/patent-oa/SKILL.md), [patent-reader](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/skills/patent-reader/SKILL.md), [patent-search](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/skills/patent-search/SKILL.md).

**Contents relevant to packaging.** GitHub tree: 644 blobs totaling 15,154,114 bytes (about 15.2 MB); shallow clone 26 MB on disk. It contains 308 `.py`, 182 `.md`, 52 `.yaml`, 20 `.js`, 17 `.jpg`, and 7 `.png` blobs. `skills/patent-disclosure` is the largest subpackage (5.8 MB); `docs/` is 5.4 MB of screenshots/examples. No hooks, commands, agents, MCP, or LSP config files. `requirements.txt` declares `python-docx>=1.1.0`, `latex2mathml>=3.77.0`, `PyYAML>=6.0`, `playwright>=1.40.0`, `mammoth>=1.6.0`, and `python-pptx>=0.6.21`; optional extras include `matplotlib` for formula PNGs, Playwright Chromium or system Chrome/Edge, CadQuery (Python 3.10-3.12) for STEP views, and separate optional OA/PDF requirement files. Vendored browser-side JS includes `skills/patent-disclosure/tools/vendor/mermaid.min.js` (2,571,900 bytes) and `skills/patent-map/web/vendor/three.module.min.js` (691,648 bytes). No `package.json` is present. The README badges Python 3.9+; INSTALL says Python 3.9+ and pip ([requirements.txt](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/requirements.txt), [INSTALL.md](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/INSTALL.md), [SKILL.md](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/SKILL.md)).

The root `SKILL.md` routes by reading `skills/<name>/SKILL.md` paths relative to the repository/skill root; its routing table names `skills/patent-disclosure/SKILL.md`, `skills/patent-layout/SKILL.md`, `skills/patent-application/SKILL.md`, `skills/patent-docket/SKILL.md`, `skills/patent-distill/SKILL.md`, `skills/patent-search/SKILL.md`, `skills/patent-reader/SKILL.md`, `skills/patent-chart/SKILL.md`, `skills/patent-map/SKILL.md`, `skills/patent-oa/SKILL.md`, and `skills/patent-exam-policy/SKILL.md` ([root SKILL.md](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/SKILL.md)).

**How upstream expects installation/update today.** `INSTALL.md` follows the AgentSkills layout: the repository root is the skill root. For Claude Code, clone the repository into `.claude/skills/patent-disclosure-skill` (or copy it there), then run `pip install -r requirements.txt` from the skill root; default invention drafting needs Python 3.9+, pip, and local Chrome/Edge for rendering/search. It also documents Cursor paths (`~/.cursor/skills/patent-disclosure-skill/` or project `.cursor/skills/...`). It does not document a plugin marketplace, plugin manifest, or an update procedure; no tags/releases are published ([INSTALL.md](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/INSTALL.md), [README](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/README.md)).

**Local copy comparison.** Local `/home/kiddliu/Projects/.claude/skills/patent-disclosure-skill` (no `.git`) compares to upstream repository root at HEAD: local 366 files / 10,282,640 bytes; upstream 644 files / 15,154,114 bytes. 193 files are identical, 167 differ, 6 exist only locally (OA playbook-related files not present upstream), and 284 exist only upstream. Local root `SKILL.md` says `version: "4.6.0"`; upstream says `5.7.0`. The local copy lacks four entire upstream skill directories: `skills/patent-chart`, `skills/patent-distill`, `skills/patent-layout`, and `skills/patent-map`; it has root plus seven subskills (`patent-application`, `patent-disclosure`, `patent-docket`, `patent-exam-policy`, `patent-oa`, `patent-reader`, `patent-search`). It is older and incomplete relative to HEAD.

### 2.3 `hugohe3/ppt-master`

**Identity and license.** Repository: <https://github.com/hugohe3/ppt-master>. Default branch `main`; HEAD `d643acb3e500deafd46ad53f05a6b540fc96c725` (2026-12-21T14:44:47Z), message `chore(release): bump version to 8.0.0`. Latest release `v8.0.0` was published 2026-12-21T14:44:59Z and its tag points at the same commit. `LICENSE` is MIT, copyright 2025-2026 Hugo He ([LICENSE](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/LICENSE), [HEAD commit](https://github.com/hugohe3/ppt-master/commit/d643acb3e500deafd46ad53f05a6b540fc96c725), [v8.0.0 release](https://github.com/hugohe3/ppt-master/releases/tag/v8.0.0)).

**Plugin status.** Yes, it already ships both a marketplace and a plugin manifest:

- Marketplace: `.claude-plugin/marketplace.json`, top-level `name: "ppt-master"`, owner Hugo He, `metadata.description` and `metadata.version: "8.0.0"`. It has one entry, `name: "ppt-master"`, whose `source` is `git-subdir` with `url: "https://github.com/hugohe3/ppt-master.git"` and `path: "skills"` (no `ref` or `sha`, so default branch and commit-derived version). No `version` is set on the entry ([marketplace.json](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/.claude-plugin/marketplace.json)).
- Plugin manifest: repository path `skills/.claude-plugin/plugin.json` (because the marketplace entry's source path is `skills`). It has `name: "ppt-master"`, `skills: ["./ppt-master"]`, metadata, but **no `version` field** ([plugin.json](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/skills/.claude-plugin/plugin.json)).

Therefore, relative to the plugin root (`skills/`), the single skill is at `ppt-master/SKILL.md`, while its repository path is `skills/ppt-master/SKILL.md`.

| Exact `SKILL.md` path | Frontmatter `name` | Frontmatter `description` |
| --- | --- | --- |
| `skills/ppt-master/SKILL.md` | `ppt-master` | "AI-driven presentation workflow for generating editable PPTX decks and slides, reconstructing page visuals, creating reusable Brand/Style/Layout/Deck workspaces, filling native PPTX templates, and enhancing finished PPTX files. Use when the user asks to create, generate, reconstruct, regenerate, beautify, redesign, template, fill, or enhance a presentation, PPT, PPTX, slide deck, or courseware — including adding narration or animation to one — requests a presentation-authored narrated/self-running video, or mentions ppt-master." |

Source: [skills/ppt-master/SKILL.md](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/skills/ppt-master/SKILL.md). The frontmatter also carries `metadata.version: "8.0.0"`, MIT license, and official repository URL; that metadata version is not the `plugin.json` version used by Claude Code.

**Contents relevant to packaging.** GitHub tree: 13,237 blobs totaling 45,053,667 bytes (about 45.1 MB); shallow clone 106 MB on disk. The `skills/` plugin payload (plugin root) contains 13,164 files / 40,617,673 bytes, while `skills/ppt-master/` alone has 13,163 files / 40,617,046 bytes. It includes 12,162 `.svg`, 547 `.py`, 260 `.md`, 186 `.wav`, 31 `.png`, and 7 `.webp` blobs. `skills/ppt-master/templates` is about 64 MB allocated on disk, `scripts` about 15 MB, `references` 708 KB, and `workflows` 328 KB. The Python scripts directory contains 604 files. No hooks, commands, agents, MCP, or LSP config files were found. There is no `package.json` in the plugin payload.

`requirements.txt` (which includes `skills/ppt-master/requirements.txt`) declares `PyYAML>=6.0`, `python-pptx>=0.6.21`, `XlsxWriter>=3.0.0`, `skia-pathops>=0.9.2`, `uharfbuzz>=0.50.0`, `edge-tts>=7.2.8`, `PyMuPDF>=1.23.0` (AGPL-3.0 notice), `mammoth>=1.6.0`, `markdownify>=0.11.6`, `ebooklib>=0.18`, `nbconvert>=7.0.0`, `openpyxl>=3.1.0`, `Pillow>=9.0.0`, `numpy>=1.20.0`, `requests>=2.31.0`, `beautifulsoup4>=4.12.0`, `curl_cffi>=0.7.0`, `google-genai` (version conditional on Python 3.11), and `flask>=3.0.0`. README says all that is required to install is Python 3.10-3.14 plus `pip install -r requirements.txt`; Pandoc is needed only for legacy formats ([README install](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/README.md#L190), [requirements.txt](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/skills/ppt-master/requirements.txt)).

**How upstream expects installation/update today.** README offers: (A) `git clone https://github.com/hugohe3/ppt-master.git` and `pip install -r requirements.txt`; (B) download ZIP and install dependencies, with a ~23 MB `ppt-master-skill-*.zip` release asset; (C) Claude Code plugin marketplace:

```text
/plugin marketplace add hugohe3/ppt-master
/plugin install ppt-master@ppt-master
```

README says the marketplace/plugin path fetches only the skill files, not the full repository, and instructs users to install Python dependencies from the directory containing `SKILL.md`; for plugin-root installs under `skills/`, run `python3 -m pip install -r "ppt-master/requirements.txt"` ([README quick start](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/README.md#L250)). For git-clone installs, update with `python3 skills/ppt-master/scripts/update_repo.py`; that script requires a `.git` checkout, runs `git pull --ff-only`, and re-syncs Python dependencies if the requirements include tree changed. ZIP installs require downloading a new ZIP and copying `.env`, `projects/`, and local templates ([README updating](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/README.md#L267), [update_repo.py](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/skills/ppt-master/scripts/update_repo.py)). The script's non-git error path prints instructions to clone the repository and install dependencies, so it is not an update mechanism for a plugin cache copy without `.git`.

**Local copy comparison.** Local `/home/kiddliu/Projects/.claude/skills/ppt-master` (no `.git`, no `.claude-plugin`) compares to upstream `skills/ppt-master/` at HEAD: local 13,025 files / 39,138,884 bytes; upstream 13,163 files / 40,617,046 bytes. 12,562 files are identical, 360 differ, 103 exist only locally (older assets, style references, and scripts), and 241 exist only upstream (notably new `scripts/diagram_layout/`, `data_visual_svg.py`, `diagram_fragment_svg.py`, `geo_map.py`, and `scripts/docs/`). Local `SKILL.md` frontmatter says `metadata.version: "6.7.3"`; upstream says `"8.0.0"`. The local copy is older and is a direct copy of the inner skill directory, not a plugin checkout.

## Implications and open options

These implications follow only from the cited specification and repository facts; they are options for the design, not decisions made here.

1. **The spec supports a no-vendor marketplace.** `marketplace.json` can point at external `github`, `url`, or `git-subdir` plugin sources, and the official Anthropic marketplace does so for 260 of its 316 entries, all pinned by `sha` at the inspected commit ([plugin sources](https://code.claude.com/docs/en/plugins/marketplace-reference#plugin-sources), [official marketplace.json](https://github.com/anthropics/claude-plugins-official/blob/c9308d8f85c0dd11919e9c9620743e5246980241/.claude-plugin/marketplace.json)). This is a direct way to keep upstream repositories as the source of truth rather than copying files into this repository.

2. **The three upstreams require different packaging entries.**
   - **`ppt-master`** is already a valid plugin. A marketplace can reference it with `source: { "source": "git-subdir", "url": "https://github.com/hugohe3/ppt-master.git", "path": "skills" }`, matching the upstream marketplace. Because neither `plugin.json` nor the entry sets `version`, its computed plugin version is based on the source commit SHA (plus subdirectory hash) with no `version` override. To follow releases rather than `main`, add a `ref` such as `v8.0.0`; to freeze, pin the full `sha`. Its Python dependencies are not installed by Claude Code's plugin dependency mechanism and must be handled explicitly.
   - **`archify`** has no plugin manifest and ships two distributable skill directories plus a companion dependency: `archify-pr` resolves the core at sibling `../archify/bin/archify.mjs`, a global skills directory, or `ARCHIFY_BIN` ([wrapper](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify-pr/bin/archify-pr.mjs#L26)). The official **skill-bundle** pattern (`strict: false` plus explicit `skills` paths) can expose repos without `plugin.json` ([official README](https://github.com/anthropics/claude-plugins-official/blob/c9308d8f85c0dd11919e9c9620743e5246980241/README.md#skill-bundle-plugins)); pointing a single entry at the archify repository root would also copy the 164.9 MB monorepo, whereas `git-subdir` paths or a vendored two-skill plugin would be smaller. Because `archify-pr` needs the core skill, a two-skill plugin must preserve their sibling layout or set `ARCHIFY_BIN`. Upstream releases `v3.4.0` while `main` is newer, so the `ref`/`sha` choice materially changes what users get.
   - **`patent-disclosure-skill`** has no manifest; its root `SKILL.md` is a router that reads `skills/<name>/SKILL.md` relative to the repository skill root, and the 11 subskills are marked `user-invocable: false`. The skill-bundle pattern could expose the root plus selected subdirectories via an explicit `skills` array, or the repository could be vendored under a plugin manifest. There are no tags or releases, so available git choices are the default branch `main` or a full commit `sha`. Its relative `skills/...` routing means the packaged plugin layout must preserve the repository-root directory structure.
   - A direct external `github`/`url` source with no `version` follows upstream commits (version = commit SHA), subject to marketplace auto-update being enabled; pinning `sha` stops automatic movement, while an upstream manifest `version` controls movement by staying fixed until the author changes that string ([version computation](https://code.claude.com/docs/en/plugins/loading.md#how-claude-code-computes-the-version)). A vendored copy gives control over layout and metadata but adds a manual sync step; for a local-path marketplace, edits load in place and `version` is ignored, while a git-hosted marketplace uses commit/version semantics ([in-place and copied plugins](https://code.claude.com/docs/en/plugins/loading.md#in-place-and-copied-plugins), [release a new version](https://code.claude.com/docs/en/plugins/host-marketplace#release-a-new-version)).

3. **Auto-update for a third-party marketplace is opt-in.** A new marketplace in this repo will not auto-refresh for users by default; users must enable auto-update in `/plugin` or an administrator must set `"autoUpdate": true` in `extraKnownMarketplaces`. Without that, users receive changes via `/plugin marketplace update` or `claude plugin update` ([auto-update defaults](https://code.claude.com/docs/en/plugins/loading.md#which-marketplaces-and-plugins-auto-update), [host guidance](https://code.claude.com/docs/en/plugins/host-marketplace#turn-on-auto-update)). For a private marketplace, background checks rely on pre-stored git credentials and never prompt; failures keep the old checkout ([private credentials/auto-update](https://code.claude.com/docs/en/plugins/host-marketplace#what-background-auto-update-does-with-credentials)).

4. **Python and browser prerequisites need an explicit strategy.** Claude Code's automatic dependency installation covers only Node packages with a supported lockfile; Python packages, browser binaries, and tools such as Pandoc/Obsidian are outside it ([Node.js package dependencies](https://code.claude.com/docs/en/plugins/loading.md#node-js-package-dependencies)). `ppt-master` requires Python 3.10-3.14 and its pip requirements; `patent-disclosure-skill` requires Python 3.9+ and Chrome/Edge (or a Playwright-installed Chromium); `archify` requires Node >=18 and Chrome/Chromium/Edge for browser gates/export. Because `${CLAUDE_PLUGIN_ROOT}` changes on every update and `${CLAUDE_PLUGIN_DATA}` persists, installing dependencies into the versioned plugin root is fragile across updates; the docs recommend `${CLAUDE_PLUGIN_DATA}` or another setup step ([path variables](https://code.claude.com/docs/en/plugins/manifest-reference#environment-variables)). What exact setup hook/command is best for each plugin is **UNVERIFIED**; no upstream script was run and no plugin package was built.

5. **Large repositories make clone/update cost relevant.** `archify` is 164.9 MB in the working tree (214 MB shallow clone), while its core skill directory is 27.6 MB; `ppt-master` is 45.1 MB with a 40.6 MB `skills/` payload; `patent-disclosure-skill` is 15.2 MB. `git-subdir`, sparse checkout, and `--sparse` are documented ways to reduce the checkout, while Git LFS is never fetched and clone/re-clone has a 120-second default timeout ([plugin sources](https://code.claude.com/docs/en/plugins/marketplace-reference#plugin-sources), [clone timeout](https://code.claude.com/docs/en/plugins/troubleshooting.md#git-clone-timed-out-after-120s)). A GitHub-repository marketplace that vendors large assets should account for git clone time and LFS limitations.

6. **Validation and schema choices.** `claude plugin validate` is the official validation tool and should be run on the marketplace and each plugin in CI; `--strict` turns warnings (including missing version/description and unknown fields) into failures ([plugin validate](https://code.claude.com/docs/en/plugins/cli-reference#plugin-validate)). There is no Anthropic-published `$schema` URL in the docs; `anthropic.com/claude-code/marketplace.schema.json` currently 404s, while SchemaStore provides third-party endpoints. Treat `$schema` as editor assistance and validation as authoritative.

7. **Open items to verify before implementation.**
   - Whether a concrete skill-bundle entry using `strict: false` + explicit `skills` paths validates and installs correctly for each upstream layout (especially `patent-disclosure-skill`'s root router plus 11 subskills and `archify`'s sibling dependency) is **UNVERIFIED**; only the directory-level validation and schema inspection above were run.
   - Whether upstream authors expect or permit a marketplace to distribute their skills under a different plugin name/metadata is a product/coordination decision not established by the repositories; review each repository's license and `THIRD_PARTY_NOTICES.md`/attribution obligations. `archify` has Apache-2.0 plus historical MIT/NOTICE and third-party notices; `ppt-master` has MIT plus third-party icon/asset notices and an AGPL-3.0 notice for optional PyMuPDF; `patent-disclosure-skill` is MIT with image assets and embedded examples.
   - Whether `ppt-master`'s `update_repo.py` or `archify`'s update checker behaves as expected when invoked from a Claude plugin cache path was not tested (**UNVERIFIED**); neither script was executed.
   - The local copies are not git checkouts, so there is no local commit ID to anchor; the version fields and SHA-256 comparisons above are the only basis for calling them stale.

## Sources

### Official Claude Code documentation

- [Create a marketplace](https://code.claude.com/docs/en/plugins/create-marketplace) (also served at <https://code.claude.com/docs/en/plugin-marketplaces>)
- [Create a marketplace: Markdown endpoint](https://code.claude.com/docs/en/plugins/create-marketplace.md)
- [Marketplace reference](https://code.claude.com/docs/en/plugins/marketplace-reference) ([Markdown](https://code.claude.com/docs/en/plugins/marketplace-reference.md))
- [Plugin manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference) ([Markdown](https://code.claude.com/docs/en/plugins/manifest-reference.md))
- [Plugin manifest reference (legacy URL consulted)](https://code.claude.com/docs/en/plugins-reference)
- [Plugin loading reference](https://code.claude.com/docs/en/plugins/loading) ([Markdown](https://code.claude.com/docs/en/plugins/loading.md))
- [Host and maintain a marketplace](https://code.claude.com/docs/en/plugins/host-marketplace) ([Markdown](https://code.claude.com/docs/en/plugins/host-marketplace.md))
- [Install and manage plugins](https://code.claude.com/docs/en/plugins/install) ([Markdown](https://code.claude.com/docs/en/plugins/install.md))
- [Plugin commands reference](https://code.claude.com/docs/en/plugins/cli-reference)
- [Plugin commands reference: Markdown endpoint](https://code.claude.com/docs/en/plugins/cli-reference.md)
- [Settings reference](https://code.claude.com/docs/en/settings-reference) ([Markdown](https://code.claude.com/docs/en/settings-reference.md))
- [Create a plugin](https://code.claude.com/docs/en/plugins/create)
- [Create a plugin: Markdown endpoint](https://code.claude.com/docs/en/plugins/create.md)
- [Publish and distribute a plugin](https://code.claude.com/docs/en/plugins/publish) ([Markdown](https://code.claude.com/docs/en/plugins/publish.md))
- [Troubleshoot plugins](https://code.claude.com/docs/en/plugins/troubleshooting) ([Markdown](https://code.claude.com/docs/en/plugins/troubleshooting.md))
- [Claude Code documentation index](https://code.claude.com/docs/llms.txt)

### Official examples and schema-related URLs

- [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official), commit [`c9308d8f85c0dd11919e9c9620743e5246980241`](https://github.com/anthropics/claude-plugins-official/commit/c9308d8f85c0dd11919e9c9620743e5246980241)
  - [marketplace.json](https://github.com/anthropics/claude-plugins-official/blob/c9308d8f85c0dd11919e9c9620743e5246980241/.claude-plugin/marketplace.json)
  - [README.md](https://github.com/anthropics/claude-plugins-official/blob/c9308d8f85c0dd11919e9c9620743e5246980241/README.md)
- [anthropics/claude-code](https://github.com/anthropics/claude-code), commit [`5871ec6ea95113fc2d9de352db98b91eb6a48862`](https://github.com/anthropics/claude-code/commit/5871ec6ea95113fc2d9de352db98b91eb6a48862)
  - [.claude-plugin/marketplace.json](https://github.com/anthropics/claude-code/blob/5871ec6ea95113fc2d9de352db98b91eb6a48862/.claude-plugin/marketplace.json)
- [SchemaStore catalog](https://www.schemastore.org/api/json/catalog.json), [claude-code-plugin-manifest.json](https://www.schemastore.org/claude-code-plugin-manifest.json), [claude-code-marketplace.json](https://www.schemastore.org/claude-code-marketplace.json)
- Schema URLs checked on 2026-12-22: `https://anthropic.com/claude-code/marketplace.schema.json` (HTTP 404), `https://anthropic.com/claude-code/plugin.schema.json` (HTTP 404), `https://json.schemastore.org/claude-code-plugin-manifest.json` (HTTP 200), `https://www.schemastore.org/claude-code-marketplace.json` (HTTP 200)

### Upstream repository snapshots

- [tt-a1i/archify](https://github.com/tt-a1i/archify), HEAD `35b223035dc0f99287838ed3d51f9ac373877ffe`, release `v3.4.0` / commit `50e924bcff4a9c89feb831b3ba94539e9cd84f72` ([release](https://github.com/tt-a1i/archify/releases/tag/v3.4.0))
  - [LICENSE](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/LICENSE), [NOTICE](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/NOTICE), [LICENSE-MIT](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/LICENSE-MIT)
  - [README_EN.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/README_EN.md), [README_ZH.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/README_ZH.md), [llms.txt](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/llms.txt)
  - [archify/SKILL.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify/SKILL.md), [archify/package.json](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify/package.json), [archify/skill-release.json](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify/skill-release.json)
  - [archify-pr/SKILL.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify-pr/SKILL.md), [archify-pr/bin/archify-pr.mjs](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify-pr/bin/archify-pr.mjs)
  - [.agents/skills/archify-review/SKILL.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/.agents/skills/archify-review/SKILL.md), [.agents/skills/archify-tuning/SKILL.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/.agents/skills/archify-tuning/SKILL.md), [.agents/skills/simplify-codebase/SKILL.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/.agents/skills/simplify-codebase/SKILL.md), [.agents/skills/test-value/SKILL.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/.agents/skills/test-value/SKILL.md)
  - [archify/references/delivery-contract.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify/references/delivery-contract.md), [archify/references/update-awareness.md](https://github.com/tt-a1i/archify/blob/35b223035dc0f99287838ed3d51f9ac373877ffe/archify/references/update-awareness.md)
- [handsomestWei/patent-disclosure-skill](https://github.com/handsomestWei/patent-disclosure-skill), HEAD `c314bf1caa87b67bd4af0bb35b8023b340c0b18e`
  - [LICENSE](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/LICENSE), [README.md](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/README.md), [INSTALL.md](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/INSTALL.md), [requirements.txt](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/requirements.txt)
  - [SKILL.md](https://github.com/handsomestWei/patent-disclosure-skill/blob/c314bf1caa87b67bd4af0bb35b8023b340c0b18e/SKILL.md) and all 11 `skills/<name>/SKILL.md` paths listed in section 2.2 (linked there)
- [hugohe3/ppt-master](https://github.com/hugohe3/ppt-master), HEAD `d643acb3e500deafd46ad53f05a6b540fc96c725`, release `v8.0.0` ([release](https://github.com/hugohe3/ppt-master/releases/tag/v8.0.0))
  - [LICENSE](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/LICENSE), [README.md](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/README.md), [README_CN.md](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/README_CN.md), [requirements.txt](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/requirements.txt)
  - [.claude-plugin/marketplace.json](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/.claude-plugin/marketplace.json), [skills/.claude-plugin/plugin.json](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/skills/.claude-plugin/plugin.json), [skills/ppt-master/SKILL.md](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/skills/ppt-master/SKILL.md), [skills/ppt-master/scripts/update_repo.py](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/skills/ppt-master/scripts/update_repo.py), [skills/ppt-master/requirements.txt](https://github.com/hugohe3/ppt-master/blob/d643acb3e500deafd46ad53f05a6b540fc96c725/skills/ppt-master/requirements.txt)

### GitHub API and local inspection

GitHub REST API endpoints under `https://api.github.com/` were consulted for each upstream repository (`repos/{owner}/{repo}`, `/commits?per_page=1`, `/commits/{sha}`, `/git/trees/main?recursive=1`, `/license`, `/releases?per_page=5`, `/readme`, and specific `/contents/` paths), plus `git ls-remote` against the three repository URLs. Local comparison inputs were `/home/kiddliu/Projects/.claude/skills/archify`, `/home/kiddliu/Projects/.claude/skills/patent-disclosure-skill`, and `/home/kiddliu/Projects/.claude/skills/ppt-master`; all were read only. Local Claude Code CLI observations used `claude --version` (`2.1.354`), `claude plugin --help`, subcommand help, and `claude plugin validate` against the temporary upstream clones.
