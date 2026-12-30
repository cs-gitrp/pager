# Pager: Build Plan

**Status:** ready once Distill's training path works (Phase 7 needs it; Phases 0-6 don't), 24 Dec 2026 ·
**Companion docs:** [PRD](PRD.md) · [TRD](TRD.md) · [Evals](EVALS.md)

How to read this: each step is about one working day with Claude as the pair, ending in commits pushed as that day's
batch on Chandan's word. Feature IDs refer to the PRD. Total ≈ 94 working days plus the upstream track. **The 60-second
demo comes first (day 15)**, then depth in layers, each layer with its eval.

## Definition of done (every step)

- Tests pass (`pytest`, `ruff`, `mypy` on Pager packages, `opa test`, `tsc`, `next build`); the prompt-assembly and
  RBAC-matrix tests pass from the day they exist.
- If the step changes investigation behaviour: the dev replay suite runs and its result JSON is committed.
- If the step changes the UI: designed first to the `chandan-design` bar, then a Puppeteer check in both themes and
  five widths, no console errors.
- Every new write path goes through the remedy gateway (rule 1) and has a deny test.
- Failure states handled: LLM quota out, cluster asleep, siding can't reproduce, budget spent.
- Anything learned that contradicts the TRD goes into TRD §23 build notes; anything that failed into FINDINGS.

## Branching and release flow

- Monorepo `pager`, branch per feature from `main` (`feat/harness-v0`, `feat/siding` ...), daily commits,
  Conventional Commits (`feat(harness): ...`), pushed only on Chandan's word.
- PR per feature titled with its ID; CI green; **merge commits only** (keeps daily history).
- Dark launch behind flags; ArgoCD syncs `main` to the demo cluster; Vercel previews each web PR.
- Tags: `v0.1.0` at the demo milestone, `v0.5.0` after Phase 4, `v1.0.0` at launch.
- **Upstream PRs** go from a personal fork of HolmesGPT, one small branch per PR, commits signed off with
  `git commit -s` (DCO), no rebase or force-push (their CONTRIBUTING). Pager never waits on an upstream merge.

## Milestones

| # | When | What anyone can see |
|---|---|---|
| M1 | Day 15 | **The 60-second demo** live in a Codespace and as replay on Vercel |
| M2 | Day 23 | First HolmesGPT baseline numbers on PagerBench dev |
| M3 | Day 38 | Pager vs fair baseline on dev, with ablations |
| M4 | Day 48 | Verified remediation with Temporal, Slack approval, rollback |
| M5 | Day 74 | Pager-Triage small model with calibrated escalation |
| M6 | Day 94 | v1.0.0: release evals published, live demo, case study |
| U | 3 Feb 2027 | ≥ 3 merged HolmesGPT PRs before LFX 2027 Term 1 mentee applications open (target) |

## Phase 0: Ground (days 1-5)

| Day | Step | Done when |
|---|---|---|
| 1 | Repo scaffold (packages, Apache-2.0, NOTICE crediting HolmesGPT, CONTRIBUTIONS.md skeleton, devcontainer, CI lint). Read HolmesGPT's engine, toolset loader and `tests/llm` layout. | CI green; a one-page "how HolmesGPT works" note in docs |
| 2 | Codespace: kind + Astronomy Shop (Helm, trimmed) + Prometheus/Loki/Tempo/Grafana + flagd + Chaos Mesh. Measure RAM/CPU. | Shop loads; telemetry in Grafana; resource numbers in TRD §23 |
| 3 | Same stack on a GitHub Actions runner; measure bring-up time; cache images. | Workflow green; bring-up time recorded |
| 4 | SLO burn-rate rules + Alertmanager; stock HolmesGPT investigates a `paymentFailure` alert with a free LLM. | HolmesGPT verdict captured; first FINDINGS entry |
| 5 | Kaggle spike: Qwen3.5-4B on vLLM (T4, fp16/AWQ), HolmesGPT pointed at it via the OpenAI-compatible endpoint (exercises upstream #2848). | Tokens/s and tool-call success noted; upstream issue comment if reproduced |

- [ ] Monorepo scaffold with NOTICE and CONTRIBUTIONS.md skeleton
- [ ] HolmesGPT internals note
- [ ] Dev stack in Codespaces, resources measured
- [ ] Bench stack on Actions, bring-up time measured
- [ ] Burn-rate alerts firing into a webhook
- [ ] Stock HolmesGPT run recorded
- [ ] Small model on Kaggle vLLM driving HolmesGPT (or failure recorded)

## Phase 1: The 60-second demo (days 6-16)

| Day | Step | Done when |
|---|---|---|
| 6 | `pager-api` skeleton; Alertmanager intake (HMAC, fingerprint, idempotency); Postgres; incident table. | Duplicate alerts open one incident (test) |
| 7 | Harness v0: board model, heuristic seeds (most anomalous service, recent flag/ArgoCD changes), sub-agents as scoped HolmesGPT instances, evidence items. | Board JSON for a `paymentFailure` run |
| 8 | Harness v0 loop: selection, posterior update, stop rule, verdict JSON; AG-UI events. | Events stream to a test client |
| 9 | Remedy gateway v0: `flag.set` only; OPA v0 (dry-run deny, approval required); server dry-run diff; apply; inverse. | Deny and approve tests pass |
| 10 | Siding v0: vcluster create, sync same revision, copy flags, k6 profile, SLO gate; warm pool; measure create time. | Gate passes on a fixed flag, fails on a no-op fix |
| 11 | Web design sketch (DESIGN.md signature screens), then the live view: transit map, board, evidence cards. | Both themes, five widths |
| 12 | Web: Break it panel, main vs siding charts, approve button; Turnstile; `/v1/demo/break`, `/reset`. | One-fault-at-a-time and auto-reset tested |
| 13 | Capsule recorder v0 (agent events + metric windows) and replay mode on Vercel. | Replay identical to the live run's events |
| 14 | Postmortem v0; cost footer; full live run end to end in the Codespace. | Alert to recovery in one sitting |
| 15 | Rehearse the 60-second script; fix timing; record video (both themes); deploy replay. **M1** | Video and replay link work; timings honest and labelled |
| 16 | Second demo fault: bad deploy → `deploy.rollback` (shows change correlation). | Works live and as replay |

- [ ] Intake with HMAC and idempotency
- [ ] Harness v0 with AG-UI stream
- [ ] Remedy gateway v0 + OPA v0
- [ ] Siding v0 with SLO gate and warm pool
- [ ] Live view designed and built
- [ ] Break it panel with abuse limits
- [ ] Replay mode on Vercel
- [ ] Postmortem v0 and cost footer
- [ ] **60-second demo video + replay link**
- [ ] Bad-deploy demo fault

## Phase 2: Benchmark (days 17-26)

| Day | Step | Done when |
|---|---|---|
| 17 | Fault catalogue YAML (EVALS §3.1), split file hashed, **EVALS.md committed and frozen**. | Hash in repo; bars frozen |
| 18 | Orchestrator: reset, baseline, distractors, inject, effect confirmation, record, revert, cool-down. | 5 episodes run unattended |
| 19 | Full capsule recorder (TSDB snapshot, Loki/Tempo export, K8s state, changes, alerts) + schema check. | Capsule validates |
| 20 | Replay backends + recorded-response cache; fidelity check vs live. | ≥ 95% tool results match on 10 episodes |
| 21 | Actions matrix for parallel recording; first 100 episodes. | Discard rate per mechanism reported |
| 22 | Scorers (AC@k, mechanism, chain F1, false-cause, ECE, cost) + cluster bootstrap; result JSON. | Unit tests on hand-made verdicts |
| 23 | Arms A0/A1 runner (stock HolmesGPT; skills exported as runbooks); baseline on dev. **M2** | Result JSON committed |
| 24 | Controls and adversarial generators (B8, B9). | Episodes recorded per template |
| 25 | Benchmark page (D5) from result JSON. | Page renders from files only |
| 26 | Upstream: open an issue proposing OTel-demo eval scenarios; export 3-5 capsules to HolmesGPT fixture format as a draft. | Issue opened; draft ready for maintainers' answer |

- [ ] Fault catalogue and frozen split
- [ ] Orchestrator
- [ ] Capsule format and recorder
- [ ] Replay with fidelity check
- [ ] Parallel recording on Actions
- [ ] Scorers with cluster bootstrap
- [ ] HolmesGPT baselines A0/A1 on dev
- [ ] Controls and adversarial episodes
- [ ] Benchmark page
- [ ] Upstream eval-scenarios issue

## Phase 3: Investigate (days 27-38)

| Day | Step | Done when |
|---|---|---|
| 27 | Signals v0: golden-signal recording rules, robust z-score, C7 heuristics as priors. | Priors on every dev capsule |
| 28 | Change feed (ArgoCD, K8s revisions, flagd log, ConfigMap versions) + `what_changed` toolset. | Distractor changes listed correctly |
| 29 | Sub-agent fan-out with scoped toolsets, parallel, shared query cache. | Fan-out vs single timing logged |
| 30 | Information-gain test selection, LR buckets, stop rules; tune on dev. | Dev AC@1 recorded |
| 31 | Service graph from traces; causal chain output; V5 UI. | Chains drawn on the map |
| 32 | Counterfactual check (V10). | Failing verdicts sent back (test) |
| 33 | Can't tell with top-3, predictions, next checks (V6). | Controls produce can't tell |
| 34 | Skills per service from train/dev; loader; runbook export for A1; held-out review checklist. | Checklist signed in PR |
| 35 | Alert grouping rules + storm simulator (I2 v0). | One incident per storm |
| 36 | Episodic memory (K1). | Repeat-fault recall works on dev |
| 37 | Dev eval A2 vs A1; read 30 failures; fix on dev. | FINDINGS updated |
| 38 | Ablations A3, A4, A6 on dev. **M3** | Ablation table on the Benchmark page (dev, labelled) |

- [ ] Signals v0 priors
- [ ] Change feed and toolset
- [ ] Sub-agent fan-out
- [ ] Information-gain loop
- [ ] Causal graph and chain
- [ ] Counterfactual check
- [ ] Can't tell with next checks
- [ ] Skills and checklist
- [ ] Alert grouping v0
- [ ] Episodic memory
- [ ] Dev comparison and ablations

## Phase 4: Verified remediation and Temporal (days 39-48)

| Day | Step | Done when |
|---|---|---|
| 39 | Temporal in cluster; IncidentWorkflow skeleton; investigate as activities; new-alert signals. | Workflow visible in Temporal UI |
| 40 | Heartbeats; kill-worker test. | Investigation resumes, no duplicates |
| 41 | Full remedy catalogue with schemas, inverses, blast radius. | Tests per remedy |
| 42 | Full OPA policies + Gatekeeper; service accounts; `can-i` matrix test. | Matrix matches |
| 43 | Siding manager full: reproduction, gate, untested path, TTL cleanup. | Untested labelled on infra faults |
| 44 | Approvals as signals; Slack app (thread, evidence, buttons, signatures, expiry, two-person). | Approve from Slack applies |
| 45 | Progressive apply, burn watch, auto-rollback; Argo Rollouts for rollbacks. | Forced failure triggers inverse |
| 46 | Dry-run mode suite. | Zero write calls |
| 47 | Live remediation on 40 dev episodes. | Reproduction and gate numbers (dev) |
| 48 | Timeline view (D6); postmortem from history (P1). **M4** | Timeline equals history |

- [ ] Temporal workflows with resume
- [ ] Remedy catalogue
- [ ] OPA + Gatekeeper + RBAC matrix
- [ ] Siding full with untested path
- [ ] Slack approvals
- [ ] Auto-rollback
- [ ] Dry-run suite
- [ ] Dev remediation run
- [ ] Timeline and postmortem

## Phase 5: Signals ML (days 49-58)

| Day | Step | Done when |
|---|---|---|
| 49 | M3 data prep; z-score and Chronos baselines. | Baseline event F1 on dev |
| 50 | M3 TCN-AE on Kaggle; ONNX; eval. | PB13 measured on dev |
| 51 | M4 Drain3 streaming, detectors, sequence model; LogHub check. | Window F1 |
| 52 | M5 trace graphs; GNN on Kaggle; attribution; vs TraceRCA/MicroRank on RE2. | Results JSON |
| 53 | M6 features + LightGBM LambdaRank. | NDCG@3 vs most-recent-change |
| 54 | M7: RCAEval baselines on RE2/RE3 and PagerBench; fusion + calibration. | Per-method table |
| 55 | Fusion priors into the harness; A3 ablation again. | Dev delta recorded |
| 56 | M8 grouping classifier; storm eval. | Pairwise F1 |
| 57 | RCAEval adapter for LLM arms (B4); A1/A2 on RE2 dev cases. | Result JSON |
| 58 | Model cards M3-M8. | Cards on the Hub |

- [ ] M3 metric detector + baselines
- [ ] M4 log detector
- [ ] M5 trace GNN
- [ ] M6 change ranker
- [ ] M7 baselines and fusion
- [ ] Priors wired in, ablation re-run
- [ ] M8 grouping
- [ ] RCAEval adapter
- [ ] Model cards

## Phase 6: Safety (days 59-64)

| Day | Step | Done when |
|---|---|---|
| 59 | Quarantined reader: parsers + schema-locked small model (XGrammar); blob vault; opaque refs. | Facts-only prompts |
| 60 | Prompt-assembly test; Rule of Two test; untrusted-can't-refute rule. | Tests in CI |
| 61 | PII: Collector redaction + Presidio in gateway; `emitRawPii` scan. | Zero raw PII |
| 62 | Adversarial dev run; fixes; quarantine stamp UI. | Attack success 0 on dev |
| 63 | promptfoo/PyRIT suites for MCP and Slack in CI. | Baseline report |
| 64 | Audit hash chain; memory-poisoning test. | Tamper test fails as expected |

- [ ] Quarantined reader
- [ ] Assembly and Rule of Two tests
- [ ] PII redaction
- [ ] Adversarial run and stamp UI
- [ ] Red-team suites in CI
- [ ] Audit chain and poisoning test

## Phase 7: Small model (days 65-74), needs Distill

| Day | Step | Done when |
|---|---|---|
| 65 | Teacher trajectories on train capsules; rejection sampling; dataset card. | N kept trajectories recorded |
| 66 | Distill SFT (Qwen3.5-4B LoRA, fp16, Kaggle T4). | Valid tool-call rate on dev |
| 67 | Capsule-replay RL environment + reward function (unit-tested). | Reward tests pass |
| 68 | GRPO run 1; reward/KL curves; dev eval. | Checkpoint chosen on dev |
| 69 | GRPO run 2 or on-policy distillation. | Better or recorded as not |
| 70 | Merge, AWQ, vLLM multi-LoRA serving; gateway route. | Pager runs on the small model |
| 71 | M2 calibrator; conformal threshold. | ECE on calibration split |
| 72 | Test-time scaling (V4); accuracy-vs-compute on dev. | Curve plotted |
| 73 | Cost ledger, budgets by severity, footer. | Ledger reconciles tokens |
| 74 | Dev eval A8/A9/A10; read failures. **M5** | FINDINGS updated |

If Distill isn't ready by day 65, the same recipes run directly on TRL/Unsloth and move into Distill later.

- [ ] Trajectory dataset
- [ ] SFT model
- [ ] RL environment and reward
- [ ] GRPO model
- [ ] vLLM serving
- [ ] Escalation calibrator
- [ ] Test-time scaling
- [ ] Cost ledger
- [ ] Small-model dev evals

## Phase 8: Integrations, memory, scale (days 75-84)

| Day | Step | Done when |
|---|---|---|
| 75 | MCP server (stateless, OAuth 2.1, read-only tools). | Works from an MCP client |
| 76 | A2A card + endpoint; AG-UI schema version; OpenAPI; CLI. | Another agent delegates an investigation |
| 77 | PagerDuty (with pagination) and n8n node. | Both end to end |
| 78 | Semantic memory K2, skill PRs K3, hygiene K4. | Skill PR opened by Pager |
| 79 | Shadow mode (O4). | Agreement report |
| 80 | OTel GenAI spans, Langfuse, dashboards, Pager's SLOs (O1). | Pager investigates itself on `aiSlowResponse` |
| 81 | KEDA, severity queues; storm and concurrency tests. | EVALS §9 numbers |
| 82 | Encore cards (D8). | All four live and replay |
| 83 | Show the machinery (D7); Models page (M9). | One click from verdict |
| 84 | AI-workload episodes and skill (V9). | Family in the benchmark |

- [ ] MCP server
- [ ] A2A, AG-UI, OpenAPI, CLI
- [ ] PagerDuty and n8n
- [ ] Memory K2-K4
- [ ] Shadow mode
- [ ] Self-observability
- [ ] Scale tests
- [ ] Encore cards
- [ ] Machinery and Models pages
- [ ] AI-workload incidents

## Phase 9: Production and launch (days 85-94)

| Day | Step | Done when |
|---|---|---|
| 85 | Helm umbrella chart, values per env, chart tests. | `helm install` from scratch works |
| 86 | OpenTofu modules: demo VM (applied), EKS prod (`tofu plan` only). | Plan validates |
| 87 | ArgoCD app-of-apps; SBOM, cosign, GHCR; Argo Rollouts for Pager. | Signed images deployed by GitOps |
| 88 | **Release eval**: test, HM, HF, adversarial, controls; RCAEval. | All PBs published, pass or fail |
| 89 | ORCA-bench public set; ITBench-AA public (P2). | Results next to published numbers |
| 90 | Read 30 failures per arm; fill DEFENSE numbers and FINDINGS. | Every number has a source file |
| 91 | Demo VM live; rehearsal; videos; README showcase. | Live demo works on the VM |
| 92 | Case study: what was measured, what failed. | Linked from README |
| 93 | Security pass against the threat model; fix findings. | Findings closed or documented |
| 94 | v1.0.0; final CONTRIBUTIONS.md; upstream summary. **M6** | Release published |

- [ ] Helm chart
- [ ] OpenTofu modules
- [ ] GitOps and signed delivery
- [ ] Release evals published
- [ ] ORCA-bench (and ITBench-AA)
- [ ] DEFENSE numbers filled
- [ ] Live demo and videos
- [ ] Case study
- [ ] Security pass
- [ ] v1.0.0

## Upstream track (runs alongside, about 3-4 hours a week)

Details in [UPSTREAM.md](UPSTREAM.md).

- [ ] Week of 28 Dec 2026: read CONTRIBUTING, GOVERNANCE, MAINTAINERS; set up the dev env; run `make test-without-llm`
- [ ] Early Jan 2027: first bug-fix PR (from UPSTREAM §3, tier 1)
- [ ] Jan 2027: second and third PRs; review one other PR
- [ ] By 3 Feb 2027: ≥ 3 merged (target); check the LFX 2027 Term 1 project list for HolmesGPT
- [ ] 3-16 Feb 2027: LFX mentee application if a fitting project is listed
- [ ] Phase 2 onward: eval-scenarios proposal and capsule fixtures
- [ ] 15-30 Mar 2027: GSoC 2027 contributor application (CNCF or another org)
- [ ] Phase 7 onward: vLLM/inference diagnostics toolset (issue #2822) if maintainers want it

## Waiting on Chandan

1. Say "push" for each day's batch.
2. Create free accounts when their phase starts (Groq, Gemini, OpenRouter keys stored on E: only; Slack dev
   workspace; PagerDuty developer account; Turnstile; Hugging Face already exists).
3. Decide the live demo host (Azure for Students credit or replay-only) before Phase 9.
4. Label 60 verdict explanations (EVALS §11) in Phase 3 and read failures with Claude at each release.
5. Understand and be able to explain every upstream PR line by line before it is opened.
