# Expose only the core archify skill

The marketplace exposes only `archify`'s core skill (via a `git-subdir` source at upstream's `archify/` directory), not its companion `archify-pr` skill. Upstream's only zero-vendoring shape that exposes both skills is a whole-repository `github` source, which copies the entire 165 MB monorepo into each user's plugin cache per version; splitting the two skills breaks `archify-pr`'s sibling lookup of the core CLI, and no supported entry field bridges it. The local daily set previously contained only core archify as well.

## Considered Options

- **Whole-repo skill bundle exposing `archify` + `archify-pr`** — works directly, but 165 MB per cache version and a heavier clone on every update.
- **Separate `archify-pr` plugin** — 60 KB, but requires the core to be separately installed at a global path or `ARCHIFY_BIN` to be set; not self-contained.
- **Vendoring a minimal two-skill archify plugin** — works, but breaks the no-upstream-source rule.
- **Core `archify` only (chosen)** — 29 MB cache, self-contained, fully direct.

## Consequences

- If `archify-pr` becomes needed, revisit the sourcing strategy for archify (see ADR-0001).
