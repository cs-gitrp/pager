# Pager: Contributing upstream to HolmesGPT

**Status:** plan, 24 Dec 2026. Issue numbers and the CONTRIBUTING rules below were read from GitHub on 24 Dec 2026;
re-check before starting each one (it may be fixed, assigned or have an open PR).

## 1. Why, and the honest rule

- A merged PR to a CNCF project is verifiable proof: the maintainers reviewed it and took it. "Contributor to
  HolmesGPT (CNCF)" is only true once something is merged.
- It's the route into **LFX Mentorship 2027 Term 1** (project proposals open 6 Jan 2027; mentee applications
  **3-16 Feb 2027**, per [CNCF](https://www.cncf.io/blog/2026/12/21/cncf-celebrates-successful-mentees-from-lfx-mentorship-2026-term-3/),
  list in `cncf/mentoring` under `programs/lfx-mentorship/2027/01-Mar-May`) and **GSoC 2027** (contributor
  applications **15-30 Mar 2027**, per Google's [2027 flyer](https://developers.google.com/open-source/gsoc/resources/downloads/GSoC2027Flyer.pdf);
  organisations announced after the 18 Jan-2 Feb org window).
- **The rule:** Chandan opens a PR only when he can explain every line, why it's needed, and how he tested it. Claude
  can help write it; Chandan writes the PR description and answers review comments himself. A maintainer who catches
  an author unable to explain their own PR stops trusting them, and that is worse than no PR.

## 2. Their rules (from [CONTRIBUTING.md](https://github.com/HolmesGPT/holmesgpt/blob/master/CONTRIBUTING.md))

| Rule | What it means for us |
|---|---|
| Sign commits with `git commit -s` (DCO) | Every commit has `Signed-off-by: Chandan Singh <email>`; set it up once |
| Fork, feature branch, PR to upstream; small and focused, one change per PR | One issue = one PR, a few files |
| Always new commits and merge; **never force-push or rebase** | Address review with new commits; merge `master` in if needed |
| New features need unit tests; new toolsets need integration tests; coverage ≥ 40% | Tests in every PR |
| Run `make test-without-llm` before submitting; `make test-llm-ask-holmes` for LLM evals (needs a key) | Run both where relevant, paste results in the PR |
| Pre-commit via `poetry run pre-commit run -a` (runs in CI too; configured for Python 3.11) | Use Python 3.11 locally in the Codespace |
| Follow GOVERNANCE.md; bugs as issues labelled `bug` | Read GOVERNANCE.md and MAINTAINERS.md first |

The repo has a `.claude/` folder, so the maintainers use Claude Code themselves; check whether they have a written
policy on AI-assisted contributions (**verify**) and follow it, disclosing assistance if asked.

## 3. Which issues first

Chosen because each sits on Pager's own path (Prometheus, Loki, Alertmanager, small models, MCP), so the fix is
tested by Pager's stack anyway, and each is small enough to review in one sitting.

### Tier 1: small, contained bug fixes (start here, January 2027)

| Issue | Problem | Why it's a good first PR |
|---|---|---|
| [#2749](https://github.com/HolmesGPT/holmesgpt/issues/2749) | `execute_prometheus_range_query` parses step `500ms` and `1w` wrongly | Pure parsing, easy unit tests; Pager's metric sub-agent depends on it |
| [#2854](https://github.com/HolmesGPT/holmesgpt/issues/2854) | Toolset time parameters fail on `now` and relative durations like `-7d` | Same area; shared time-parsing helper; table-driven tests |
| [#2764](https://github.com/HolmesGPT/holmesgpt/issues/2764) | Boolean env vars crash startup when `yes`/`on`/empty | Tiny, clear fix and tests |
| [#2737](https://github.com/HolmesGPT/holmesgpt/issues/2737) | `investigate alertmanager` fails on alerts without a severity label | Pager's demo alerts hit this path |
| [#2738](https://github.com/HolmesGPT/holmesgpt/issues/2738) | `investigate alertmanager --alertmanager-file` fails for every file | Same command; reproducible from a fixture |
| [#2807](https://github.com/HolmesGPT/holmesgpt/issues/2807) | `grafana_loki_query` drops series labels for LogQL metric queries | Pager's log sub-agent needs labels; integration test against Loki in the Codespace |

### Tier 2: fixes that matter for small models and tools (February 2027)

| Issue | Problem | Pager link |
|---|---|---|
| [#2848](https://github.com/HolmesGPT/holmesgpt/issues/2848) | Prometheus instant/range tools not visible to the LLM on an OpenAI-compatible endpoint (0.49.0) | Exactly how Pager talks to vLLM; reproduced on day 5 |
| [#2777](https://github.com/HolmesGPT/holmesgpt/issues/2777) | Nested enum and description dropped from MCP tool schemas | Pager's MCP tools use nested enums; small models need full schemas |
| [#2831](https://github.com/HolmesGPT/holmesgpt/issues/2831) | Repeated tool calls not blocked when arguments are coerced to schema types | Pager's harness has the same guard; port the idea |
| [#2743](https://github.com/HolmesGPT/holmesgpt/issues/2743) | `holmes investigate pagerduty` fetches only the first 25 incidents | Pagination; Pager's PagerDuty integration (I4) |

### Tier 3: features, proposal first (Phase 2 onward)

Open an issue (or comment on an existing one) with a short design and **wait for a maintainer's yes** before coding.

1. **Eval scenarios from the OpenTelemetry Demo.** Capsules exported in HolmesGPT's own fixture format
   (`tests/llm/fixtures/test_ask_holmes/<case>/test_case.yaml` + mocked tool outputs + `expected_output`), starting with
   3-5 flagd scenarios with exact ground truth. Low burden on them: same format, small.
2. **A chaos-driven live benchmark harness.** Proposal: a separate tool (in `experimental/` or a sister repo, their
   call) that runs flagd/Chaos Mesh faults on kind and emits fixtures plus scores. Offer, don't push.
3. **[#2822](https://github.com/HolmesGPT/holmesgpt/issues/2822): inference-server diagnostics, starting with vLLM, with
   eval scenarios.** Fits Pager's AI-workload incidents (V9) and its own vLLM serving. Comment with what Pager has
   measured before offering code.
4. **New toolsets**, if not already present (**verify** in the toolset list): a flagd/OpenFeature toolset (flag state
   and change history; "what flag changed?" is the fastest clue in the demo) and a Chaos Mesh toolset (list active
   experiments, so an agent knows chaos is running). Each needs integration tests (their rule).

## 4. How to earn maintainer trust

1. **Read before writing:** GOVERNANCE.md, MAINTAINERS.md, recent merged PRs (their size, style, how review goes).
2. **Comment before coding:** "Reproduced on 0.50.0 with <steps>. I'd like to fix it: <one-paragraph approach>. OK?"
   Don't open a PR for an issue someone else claimed.
3. **Small and boring first.** Two or three tiny fixes that are easy to merge build more trust than one big feature.
4. **Every PR:** linked issue, what changed, how tested (commands and output), before/after, no unrelated changes,
   DCO sign-off, green CI.
5. **Respond fast and politely** to review; push new commits, never force-push.
6. **Give back beyond code:** review someone else's PR, improve a docs page you had to read twice, answer a question in
   an issue you understand.
7. **Show up where they talk:** find the community channel (CNCF Slack or similar, **verify**) and any community
   meeting; introduce Pager once, honestly ("a research harness built on HolmesGPT; happy to upstream anything useful").
8. **Never surprise them:** no large PR without agreement; no marketing in issues.

## 5. Tracker

Fill as work happens; it feeds [CONTRIBUTIONS.md](../CONTRIBUTIONS.md) and the resume line.

| # | Issue | Status | PR | Merged | Notes |
|---|---|---|---|---|---|
| 1 | #2749 | not started | | | |
| 2 | #2854 | not started | | | |
| 3 | #2764 | not started | | | |
| 4 | #2737 / #2738 | not started | | | |
| 5 | #2807 | not started | | | |
| 6 | #2848 | not started | | | |
| 7 | #2777 | not started | | | |
| 8 | Eval scenarios proposal | not started | | | |
| 9 | #2822 vLLM diagnostics | not started | | | |

## 6. Timeline against the 2027 programmes

| Date | Goal |
|---|---|
| 28 Dec 2026 - 5 Jan 2027 | Dev env in a Codespace; `make test-without-llm` green; first issue comment |
| 6 Jan 2027 | LFX project proposals open: watch `cncf/mentoring` for HolmesGPT or neighbouring projects (OpenTelemetry, Chaos Mesh, K8sGPT) |
| January 2027 | Tier 1 PRs; target ≥ 3 merged by 3 Feb |
| 3-16 Feb 2027 | LFX mentee application if a fitting project is listed; cite merged PRs |
| February-March 2027 | Tier 2 PRs; eval-scenarios proposal |
| ~late Feb 2027 | GSoC organisations announced: check if CNCF is in and lists HolmesGPT or OTel ideas |
| 15-30 Mar 2027 | GSoC contributor application |

Note: Pager's build comes after Distill, but this track doesn't need Pager built; Tier 1 fixes only need HolmesGPT's
own dev setup.
