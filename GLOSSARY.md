# Claude Plugin Marketplace

A personal Claude Code marketplace that keeps Kidd Liu's daily skill set current by pointing at upstream skill repositories.

## Language

**Marketplace**:
The `kiddliu` Claude Code catalog in this repository; the single place users register to install and update the **daily skill set**.
_Avoid_: store, registry, repo

**Daily skill set**:
The curated group of **skills** this marketplace keeps current.
_Avoid_: bundle, collection

**Plugin**:
One installable unit in the **marketplace**, corresponding to one upstream skill package.
_Avoid_: package, bundle

**Skill**:
A Claude Code capability authored by an **upstream** and exposed through a **plugin**.
_Avoid_: tool, command, capability

**Upstream**:
The external GitHub repository that authors a **skill** and is the source of truth for its content.
_Avoid_: source repo, origin, vendor

**Pin**:
The full commit SHA of an **upstream** recorded for a **plugin**; it fixes exactly which upstream commit users receive until **sync** advances it.
_Avoid_: version, ref, tag

**Upstream version**:
The version string an **upstream** reports for itself, recorded alongside a **pin** for traceability only.
_Avoid_: release version, plugin version

**Sync**:
The scheduled process that resolves each **upstream**'s default-branch head, advances the **pins**, validates the result, and lands it on `main`.
_Avoid_: refresh, pull, update job

**Last known-good pins**:
The most recent validated **pin** set; a failed **sync** leaves it untouched.
_Avoid_: fallback, backup
