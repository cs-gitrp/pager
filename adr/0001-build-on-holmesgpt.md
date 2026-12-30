# ADR 0001: Build on HolmesGPT as a pinned library, not a fork

**Status:** accepted, 24 Dec 2026; refined by [0012](0012-any-investigator.md). Also true: commits in a fork are [not counted](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference) on a GitHub profile. There is no NOTICE file at 0.50; keep LICENSE.

## Context

Pager needs an investigation engine with connectors to Prometheus, Loki, Tempo, Kubernetes and ArgoCD, an LLM tool
loop, and MCP support. HolmesGPT (CNCF sandbox, Apache-2.0 at 0.50.0, 40+ toolsets, Python SDK with
`custom_toolsets`/`additional_toolsets`) has all of it. Chandan also wants a clear line between upstream work and his,
and upstream PRs on his record.

## Options

| Option | For | Against |
|---|---|---|
| A. Write our own engine | Full control | Months of connector work; no credibility from the CNCF base; no upstream path |
| B. Hard fork | Change anything | Every upstream release becomes a merge; authorship blurs in git; maintainers see a competitor, not a contributor |
| C. **Pinned dependency + own packages + upstream PRs** | Clean authorship; upgrades through an eval-gated PR; changes flow upstream | Limited to extension points; must wait for or work around upstream fixes |
| D. Fork + plugin hybrid | — | Same rot as B |

## Decision

C. HolmesGPT installed from PyPI, hash-pinned (`holmesgpt==0.50.*`). Pager's sub-agents are HolmesGPT instances with
scoped toolsets; Pager owns the outer loop and everything around it. Needed changes go upstream; a short-lived patch in
`patches/` (with PR link and expiry) is allowed only while a PR is under review.

## Consequences

- Pager's harness must work through the SDK's extension points; if one is missing, that's an upstream proposal.
- A contract test suite pins the interfaces Pager uses; HolmesGPT upgrade PRs must pass the nightly eval and the A0/A1
  core-120 comparison.
- Apache-2.0 obligations: keep LICENSE and NOTICE, state changes (none in-repo), credit on every surface.
