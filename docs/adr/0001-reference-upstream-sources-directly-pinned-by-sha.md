# Reference upstream skill repos directly, pinned by SHA and refreshed daily

The marketplace catalog references each upstream repository as an external plugin source pinned to a full commit SHA rather than vendoring skill files into this repository. A daily sync workflow resolves each upstream default-branch head, updates the pins, validates the result, and pushes directly to `main`; on any failure it leaves the last known-good pins in place. We chose this to keep the marketplace repository minimal — no upstream source code — while keeping freshness automatic and every change traceable to upstream commits.

## Considered Options

- **Vendoring upstream skill directories with a daily sync** — full layout control and small installs, but copies tens of MB of upstream source into this repository and needs a per-upstream mirroring script.
- **Unpinned external sources following the default branch** — zero maintenance, but no scheduled validation gate and nothing recorded in the repo for traceability.
- **Pinned external sources with a daily pin workflow (chosen)** — the repo stays tiny and changes are validated before landing; the cost is that users fetch content from upstream at install time.

## Consequences

- Plugin manifests omit `version`, so Claude Code derives each plugin's version from the pinned commit; changing a pin is what signals an update.
- Third-party marketplace auto-update is opt-in, so each machine must enable `autoUpdate` for `kiddliu`.
- `claude plugin validate` cannot check externally referenced paths; the sync workflow must also verify the expected upstream files exist at the new pin.
