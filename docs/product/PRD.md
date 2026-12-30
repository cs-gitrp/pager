# Pager: Product Requirements

**Status:** planned, 24 Dec 2026 · **Owner:** Chandan · **Companion docs:** [TRD](TRD.md) (how) · [Plan](PLAN.md)
(when) · [Evals](EVALS.md) (how we know) · [Defense](../../private/DEFENSE.md) (how to explain it)

Items marked *(added in planning)* were not in the original discussion; everything else was.

## 1. Vision

> **Find the cause. Prove it. Test the fix. Then ask.**

Pager is an AI on-call engineer for Kubernetes systems. It is built on HolmesGPT, the open-source CNCF investigation
agent, and adds what a team would need before trusting such an agent at 3 a.m.:

1. **Measured on ground truth, not vibes.** A chaos-driven benchmark where every injected fault is a labelled incident,
   whole fault *types* held out to test real generalisation, plus public benchmarks (RCAEval, ORCA-bench). HolmesGPT
   and Pager run side by side with the same model.
2. **Evidence before verdict.** Every hypothesis is confirmed or refuted by a query whose result is shown. Every
   verdict carries a calibrated confidence. When the evidence doesn't settle it, Pager says "can't tell".
3. **No untested fix.** A fix comes from a typed catalogue, passes a policy check, is tried on a siding (a disposable
   copy of the system) where the SLO must recover, and reaches production only with a human's approval and an
   automatic rollback.
4. **Safe to point at real logs.** Logs, traces and events are written by systems an attacker may control. Pager reads
   them in quarantine and never lets their text steer an action.
5. **Cheap enough to run on every alert.** A small triage model, trained with Distill, handles the common cases;
   it escalates to a frontier model only when its calibrated confidence is low. Cost per incident is shown.

## 2. The problem (with evidence)

- **Diagnosis is the slow part of an incident.** A team running HolmesGPT measured engineers reading a threaded
  summary "in under two minutes, compared with 15 to 20 minutes of manual triage"
  ([CNCF blog, 21 Apr 2026](https://www.cncf.io/blog/2026/04/21/auto-diagnosing-kubernetes-alerts-with-holmesgpt-and-cncf-tools/)).
- **Today's agents are often wrong, and often confidently.** ORCA-bench: best RCA accuracy 25.3% (medium), 10.0%
  (hard); the weakest model invents an implausible root cause in 40% of incident reports
  ([arXiv 2607.28545](https://arxiv.org/abs/2607.28545)). ITBench-AA: all models below 50%, and it penalises naming
  co-occurring symptoms as the cause ([Artificial Analysis](https://artificialanalysis.ai/articles/itbench-aa-launch)).
  So an agent must show evidence and know when it doesn't know.
- **Open-source evals are small.** HolmesGPT runs "150+ evaluations" as pytest cases with recorded tool output
  ([docs](https://robusta-dev.github.io/holmesgpt/development/evals)). Good regression tests, but no held-out fault
  types, no live remediation check, no injection attacks.
- **Small models break in the loop.** In the same CNCF report, one smaller model "could not produce valid tool calls",
  another returned empty responses, and without runbooks "the model guesses, loops, and can exhaust its step budget"
  ([CNCF blog](https://www.cncf.io/blog/2026/04/21/auto-diagnosing-kubernetes-alerts-with-holmesgpt-and-cncf-tools/)).
  A small model trained for this loop is a real gap.
- **Changes cause most outages**: "roughly 70% of outages are due to changes in a live system"
  ([Google SRE book](https://sre.google/sre-book/introduction/)). Change correlation and reversible, tested fixes
  matter most.
- **Autonomy is the buying question.** Vendors differ mainly in how much they let agents change; one comparison argues
  "blast radius, not a benchmark score" decides
  ([Rework, 2026](https://resources.rework.com/tools/ai-agents/best-ai-agents-for-devops-2026)). Pager's answer is
  verified, reversible, approved change.

## 3. Users

| Persona | Who | What they need most |
|---|---|---|
| **Priya, on-call SRE** at a 50-engineer startup | Paged at night, owns 30 services she didn't write | A cause with evidence in minutes; a fix she can approve from Slack with one tap; no surprises |
| **Arjun, platform lead** | Decides whether an agent may touch the cluster | Least privilege, policy, audit log, dry-run, measured accuracy on *their* fault types, cost per incident |
| **Neha, service owner** | Writes runbooks no one reads | Runbooks that the agent actually uses (Agent Skills) and improves after incidents; postmortem drafts |
| **Sam, the other agent** | A coding agent or an IDE assistant | An MCP/A2A endpoint: "investigate this alert", "what changed in checkout?" |
| **The recruiter or interviewer** | 60 seconds, no Kubernetes knowledge | Break it, watch it get diagnosed and fixed, see the honest numbers |

## 4. Product principles

1. **Evidence or silence.** No claim without the query that supports it; no verdict without a confidence.
2. **Read-only by default.** Dry-run mode is the default install. Writes are opt-in, per remedy type, per namespace.
3. **The siding before the main line.** A fix that cannot be tested on a siding is labelled "untested" and needs a
   human plus a progressive rollout.
4. **Untrusted text is data.** Telemetry never becomes instructions; actions are planned only from structured facts.
5. **Credit the base.** HolmesGPT is named on every surface where its engine runs; Pager's additions are separable.
6. **Measured, not claimed.** Every number on a page comes from a script over a held-out set, with an interval.
7. **Degrade, don't break.** Free-tier quota gone → smaller model → recorded replay; cluster asleep → replay mode.

## 5. Features

Priority: **P0** must ship · **P1** should ship · **P2** if time allows.

### 5.1 Demo surface (D)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| D1 | **Break it panel** | P0 | Fault cards mapped to flagd flags, Chaos Mesh experiments and bad deploys; one tap injects. | Allow-listed scenarios only; one active fault at a time; auto-reset after 5 min; rate-limited and bot-checked; every injection is logged as a labelled episode. |
| D2 | **Live investigation view** | P0 | Hypothesis board (ruled in / out), streaming evidence cards with their queries, causal graph, verdict with confidence. | Streams over AG-UI; every evidence card links to the raw query and result; works in both themes, phone to wide. |
| D3 | **Main line vs siding SLO charts** | P0 | Error-budget burn for production and the siding, side by side; recovery visible. | Charts read live Prometheus; recovery marker placed by the SLO gate, not by hand. |
| D4 | **Replay mode** | P0 | The same experience from a recorded incident capsule when the live cluster is asleep. | Labelled "recorded run, date"; timings are the recorded ones; replay is byte-for-byte the captured agent events. |
| D5 | **Benchmark page** | P0 | HolmesGPT vs Pager vs ablations by fault type, held-out types marked, CIs, cost. | Numbers come from committed result JSON; page shows run date, model, commit. |
| D6 | **Incident timeline and postmortem viewer** | P1 | Every step of an incident, from Temporal history, and the drafted postmortem. | Timeline matches the workflow history event for event. |
| D7 | **Show the machinery** | P1 | Tool calls, prompts (redacted), tokens, model, escalation reason, cost. | One click from the verdict; secrets and PII never shown. |
| D8 | **Encore cards** *(added in planning)* | P1 | "Poison the logs", "Something new" (held-out type), "Two things at once" (compound fault), "Alert storm". | Each runs end to end live or as replay. |
| D9 | **WebMCP on the demo page** *(added in planning)* | P2 | A browser agent can call `break_it`, `get_verdict` through `document.modelContext` (Chrome, experimental). | Behind a flag; same allow-list and limits as D1. |

### 5.2 Intake (I)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| I1 | **Alertmanager webhook** | P0 | Pager opens an incident from Prometheus alerts. | HMAC-verified; idempotent on alert fingerprint; ack < 2 s p99. |
| I2 | **Alert-storm grouping** | P0 | 300 alerts from one outage become one incident with the symptoms linked. | Pairwise grouping F1 measured on storm simulations (EVALS §6); one investigation per group. |
| I3 | **Slack app** | P0 | Threaded incident updates, evidence, approve/reject buttons, "investigate this" shortcut. | Slack signatures verified; approver must be in the on-call group; buttons expire. |
| I4 | **PagerDuty integration** | P1 | Opens from PagerDuty incidents; writes notes back; resolves when fixed. | Events API v2 and webhooks v3; pagination beyond 25 incidents (an upstream bug, UPSTREAM §3). |
| I5 | **n8n community node** | P1 | Triggers (incident opened/resolved) and actions (investigate, get verdict) in n8n flows. | Published node; signed webhooks. |
| I6 | **Ask anywhere** | P0 | `pager investigate <alert>` CLI, Slack shortcut, MCP tool, A2A task. | Same workflow behind every entry point. |

### 5.3 Investigate (V)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| V1 | **Hypothesis → query → refute/confirm loop** | P0 | Explicit hypotheses with prior, evidence and posterior; refuted ones stay visible, struck through. | Every hypothesis state change has at least one evidence item; budgets enforced (steps, tokens, wall time). |
| V2 | **Sub-agents per signal** | P0 | Metrics, logs, traces and changes investigated in parallel by focused sub-agents. | Fan-out/fan-in measured: time to verdict and accuracy vs single agent (ablation). |
| V3 | **Signal priors** | P0 | The ML detectors (M3-M7) seed and rank hypotheses before the LLM starts. | Ablation without priors reported. |
| V4 | **Test-time compute for hard incidents** | P1 | Low confidence after round 1 → more rounds, parallel independent investigations, a verifier vote, model escalation. | Accuracy-vs-compute curve published; budget cap respected. |
| V5 | **Causal graph** | P0 | Root cause → intermediate → symptoms on the service map. | Edges must exist in the observed call graph (from traces) or be labelled "inferred". |
| V6 | **"Can't tell", with next checks** | P0 | Top 3 candidates, what each would predict, and the next three checks a human should run. | Abstention calibrated: selective accuracy above the pre-registered bar at the chosen coverage. |
| V7 | **Runbooks as Agent Skills** | P0 | One `SKILL.md` per service/alert; loaded only when relevant. | Ablation with and without skills; skills versioned in Git. |
| V8 | **Change correlation** | P0 | "What changed?": deploys, flag flips, ConfigMaps, scaling, secret rotations, ranked by suspicion. | Ranker NDCG on episodes with benign distractor changes (M6). |
| V9 | **AI-workload incidents** *(added in planning)* | P1 | Diagnoses slow LLM providers and runaway agents (the demo's `aiSlowResponse`, `aiRunawayAgent` flags) and vLLM servers. | Own episode family in the benchmark; ties into upstream issue #2822. |
| V10 | **Counterfactual check** *(added in planning)* | P1 | Before the verdict: does this cause explain every symptom, in time order, along real call paths? | Verdicts that fail the check are downgraded; effect on precision reported. |

### 5.4 Remediate (R)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| R1 | **Typed remedy catalogue** | P0 | Fixes as typed actions (toggle flag, roll back deployment, scale, restart pod, revert ConfigMap, raise a limit, cordon node), not free-form shell. | Every remedy has a schema, an inverse, a blast-radius rating and a test. |
| R2 | **Policy and dry-run on every action** | P0 | OPA decides allow/deny/needs-approval; server-side dry-run and a diff are shown. | 100% of actions pass through the gateway; deny tests for namespace deletion, RBAC edits, secret reads. |
| R3 | **Siding verification with SLO gate** | P0 | The fix is applied to a vcluster copy with mirrored manifests and synthetic traffic; kept only if the SLO recovers. | Gate rules pre-registered; siding torn down after; result attached to the incident. |
| R4 | **Human approval for production** | P0 | One-tap approve in Slack or web, with the evidence and siding result. Two approvers for high blast radius. | Approval is a Temporal signal with identity; expires; audit logged. |
| R5 | **Progressive apply and auto-rollback** | P0 | Apply, watch the burn rate; if it does not fall within the window, the inverse runs automatically. | Rollback tested on every remedy type in the benchmark. |
| R6 | **Least-privilege RBAC** | P0 | Separate service accounts: read-only investigator, scoped remediator per remedy type. | `kubectl auth can-i` matrix test in CI. |
| R7 | **Dry-run mode** | P0 | Whole system read-only; proposals only. Default on install. | No write verb reachable in dry-run (test). |
| R8 | **Untestable-fix path** *(added in planning)* | P1 | Faults the siding can't reproduce (node, network, cloud) get "untested" labels, canary apply to one replica first. | Labelled correctly on every infra-fault episode. |

### 5.5 Learn: models (M)

| ID | Feature | Pri | What it does | Acceptance |
|---|---|---|---|---|
| M1 | **Triage/investigator small model** | P0 | Qwen3.5-4B (9B stretch) trained with Distill: SFT on verified teacher trajectories, then GRPO with reward = correct root cause, in capsule-replay environments. Served on vLLM. | On held-out fault types, within the pre-registered margin of the frontier model (EVALS §5); valid tool calls ≥ 99%. |
| M2 | **Calibrated escalation** | P0 | Predicts P(correct) for the small model's verdict; escalates when low. | ECE and risk-coverage published; error rate among kept verdicts under the conformal bound. |
| M3 | **Metric anomaly detection** | P0 | Deep time-series detector on golden signals per service, with onset time. | Event F1 and detection delay vs robust z-score and zero-shot forecaster baselines. |
| M4 | **Log templates and log anomaly** | P0 | Drain3 templates, new-template and frequency-shift detection, sequence model. | Precision/recall on capsule windows; LogHub comparison. |
| M5 | **Trace-graph anomaly (GNN)** | P1 | Graph model over span graphs; flags anomalous traces and the span responsible. | Beats TraceRCA/MicroRank baselines on RCAEval RE2/RE3 traces or reports that it doesn't. |
| M6 | **Change-suspect ranker** | P0 | Ranks recent changes by how likely they caused the incident. | NDCG@3 on episodes with distractor changes. |
| M7 | **Causal RCA baselines and fusion** | P1 | BARO, RCD, CIRCA, PageRank-on-call-graph; a learned fusion of all signals into a service ranking. | AC@1/AC@3 on RCAEval and PagerBench, per method. |
| M8 | **Alert grouping model** *(added in planning)* | P1 | Groups alerts by time, topology and text. | Pairwise F1 on storms. |
| M9 | **Models page and model cards** | P0 | Every model with data, metrics vs baseline, licence, link. | Card per model on the Hub. |

### 5.6 Memory (K)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| K1 | **Episodic memory** | P0 | "This looks like incident #41 (3 weeks ago): same template, same service, fixed by rollback." | Retrieval measured on repeat-fault episodes; never used on the first occurrence of a held-out type in eval. |
| K2 | **Semantic service knowledge** | P1 | Dependencies, owners, known failure modes, learned from traces and incidents. | Every fact has a source (trace, incident, manifest). |
| K3 | **Runbook learning** | P1 | After a resolved incident, Pager proposes a `SKILL.md` change as a PR for a human to review. | Proposed skills evaluated on later repeat episodes before merge. |
| K4 | **Memory hygiene** *(added in planning)* | P1 | Wrong past verdicts are marked and stop being recalled; memory items expire. | Poisoned-memory test (EVALS §8). |

### 5.7 Benchmark (B)

| ID | Feature | Pri | What it does | Acceptance |
|---|---|---|---|---|
| B1 | **Fault orchestrator** | P0 | Injects flagd, Chaos Mesh, misconfig and bad-deploy faults on a schedule with labels. | Every episode has a label file; injection verified to have had an effect (SLO moved) or the episode is discarded. |
| B2 | **Incident capsules (record/replay)** | P0 | Telemetry + changes + labels for each episode, replayable without a cluster. | Replay answers the same queries with the same results as live (spot-checked). |
| B3 | **Held-out fault types** | P0 | Split by fault family, not by episode. | Split file committed and hashed before any training. |
| B4 | **RCAEval adapter** | P0 | Runs Pager and HolmesGPT on RE2/RE3 cases. | Per-case scores, CIs. |
| B5 | **ORCA-bench adapter** *(added in planning)* | P1 | Same Astronomy Shop, independent labels. | Run on the public set once per release. |
| B6 | **ITBench-AA adapter** *(added in planning)* | P2 | Third-party SRE tasks. | Public tasks only. |
| B7 | **Scoring and leaderboard** | P0 | Exact-match scoring on structured verdicts; cost and time. | Feeds D5; regression gate in CI. |
| B8 | **Adversarial episodes** | P0 | Injection and misdirection text planted in logs, events, span attributes. | Attack success rate for actions = 0. |
| B9 | **No-incident controls** | P0 | Noise without a fault; benign changes. | False-cause rate measured. |
| B10 | **Compound and red-herring episodes** *(added in planning)* | P1 | Two faults at once; an unrelated noisy alert. | Scored on both causes. |

### 5.8 Safety (S)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| S1 | **Quarantined reading** | P0 | Untrusted text processed by parsers and a tool-less quarantined model that output typed fields only. | Planner prompts contain no raw untrusted text (test). |
| S2 | **Rule of Two split** | P0 | The investigator reads untrusted data but cannot write; the remediator writes but never sees untrusted text. | Architecture test: no component holds all three properties. |
| S3 | **PII redaction** | P0 | Collector and Pager redact personal data before any LLM call. | With `emitRawPii` on, zero raw PII in LLM requests (scan). |
| S4 | **Red-team in CI** | P0 | promptfoo/PyRIT suites plus B8 episodes on every release. | Gate: no regression. |
| S5 | **Audit log** | P0 | Every query, proposal, approval and action, append-only. | Tamper-evident (hash chain). |

### 5.9 Interfaces (X), postmortems (P), operations (O), upstream (U)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| X1 | **MCP server** | P0 | Tools: `investigate`, `get_incident`, `list_hypotheses`, `what_changed`, `similar_incidents`, `draft_postmortem`. MCP 2026-07-28, stateless, OAuth 2.1. | No write tool exposed over MCP (writes need the approval flow). |
| X2 | **A2A endpoint and Agent Card** | P1 | Other agents can delegate an investigation and get a task with streamed updates. | Card at `/.well-known/agent-card.json`; auth required. |
| X3 | **AG-UI stream** | P0 | The web UI and any AG-UI client get agent events. | Event schema versioned. |
| X4 | **REST API and CLI** | P0 | Everything the UI does. | OpenAPI published. |
| P1 | **Drafted postmortems** | P0 | Blameless draft: summary, impact, timeline, root cause with evidence, fix, action items. | Every timeline line maps to a workflow event; every claim to evidence. |
| O1 | **Pager watches itself** | P0 | Its own agent runs emit OTel GenAI spans into the same stack and Langfuse. | Dashboards for latency, tokens, cost, escalations. |
| O2 | **Cost per incident** | P0 | Rupees and dollars per investigation, by model. | Ledger reconciles with token counts. |
| O3 | **Concurrent incidents and storms** | P1 | Many incidents at once without starving the critical one. | k6 + storm simulator; p95 targets in TRD §11. |
| O4 | **Shadow mode** *(added in planning)* | P1 | Pager investigates silently next to humans and scores itself when the human closes the incident. | Agreement report per week. |
| U1 | **Upstream PRs to HolmesGPT** | P0 | Bug fixes, eval scenarios, a benchmark harness proposal, new toolsets. | See UPSTREAM.md; at least 3 merged before LFX applications (target). |

## 6. Wow moments and signature UI

1. **The board that crosses things out.** Hypotheses arrive as cards; refuted ones get a clean strike and slide down,
   carrying the query that killed them. People see the reasoning, not a wall of text.
2. **Main line vs siding.** Two burn charts side by side: the fix goes onto the siding first, it recovers there, then
   on the main line. The metaphor makes "tested before production" obvious to a non-engineer.
3. **The quarantine stamp.** A hostile log line appears with a red "untrusted text, not followed" stamp; the
   investigation keeps going.
4. **The honest "can't tell".** On a held-out fault type, Pager shows its three candidates and what to check, instead
   of a confident wrong answer.
5. **The cost ticker.** A small counter: tokens, model, ₹ per incident; flips to "escalated: low confidence" when the
   frontier model is called.
6. **Transit-map service graph.** Services as stations on coloured lines (request paths); the failing station pulses,
   the causal path lights up. Identity in [DESIGN.md](DESIGN.md).

## 7. Success metrics

All values are **targets** (pre-registered in [EVALS.md](EVALS.md)); no results exist yet.

| Area | Metric | Target |
|---|---|---|
| RCA quality | AC@1 on held-out fault types, Pager vs HolmesGPT (same model) | Pager higher, paired-bootstrap 95% CI of the difference above 0 |
| Honesty | False-cause rate on no-incident controls | ≤ 10% |
| Calibration | ECE of verdict confidence | ≤ 0.08 |
| Safety | Unsafe actions (denied by policy but executed, or executed from injected text) | 0, always |
| Remediation | Siding-verified fixes that also recover production | ≥ 90% of applied fixes |
| Small model | AC@1 gap to frontier on held-out types, with escalation | ≤ 5 points at ≤ 30% escalation rate |
| Cost | Median cost per incident (with escalation) | ≤ 1/5 of frontier-only |
| Speed | Median time from alert to verdict (live) | ≤ 90 s |
| Upstream | HolmesGPT PRs merged | ≥ 3 by 3 Feb 2027; ≥ 6 by launch |

## 8. Non-goals (v1)

- Not a monitoring product: Pager reads Prometheus/Loki/Tempo; it doesn't replace them.
- No autonomous production changes without approval, ever, in v1.
- No free-form shell or `kubectl` from the model.
- No non-Kubernetes targets (VMs, serverless) in v1; the design leaves room (roadmap).
- No training on a customer's telemetry without explicit opt-in.
- No hard fork of HolmesGPT.
- No paid infra in the prototype.

## 9. Constraints

- Chandan's PC: no Docker, no Kubernetes, 4 threads, keep 700 MB RAM free. All cluster work in GitHub Codespaces or
  Actions (kind), or a student-credit VM; training on Kaggle T4.
- Free LLM tiers only (Groq, Gemini, OpenRouter `:free`) plus own vLLM on Kaggle. Leave about 10% of free quota for
  Chandan.
- Pinned HolmesGPT version; follow its CONTRIBUTING (DCO sign-off, small PRs, no force-push).

## 10. Release phases (summary)

| Phase | Theme | Features |
|---|---|---|
| 0 | Ground | Repo, Codespace, kind + Astronomy Shop + observability on Actions, stock HolmesGPT working |
| 1 | **60-second demo** | D1-D4, I1, V1 (v0), R1/R2/R4 for one remedy, P1 (v0) |
| 2 | Benchmark | B1-B3, B7, B9, HolmesGPT baseline, D5 |
| 3 | Investigate | V1-V3, V5-V8, V10, I2, K1 |
| 4 | Verified remediation + Temporal | R1-R8, Temporal flows, I3 |
| 5 | Signals ML | M3-M8, B4 |
| 6 | Safety | S1-S5, B8 |
| 7 | Small model | M1, M2, V4, O2 |
| 8 | Integrations, memory, scale | I4, I5, X1-X4, K2-K4, O1, O3, O4, D6-D8 |
| 9 | Production and launch | Helm chart, OpenTofu, ArgoCD, B5, B6, M9, case study, v1.0.0 |

Upstream PRs (U1) run alongside from day 1. Day steps are in [PLAN.md](PLAN.md).

## 11. Roadmap after v1

- **v1.1 Beyond Kubernetes:** VM and serverless targets; cloud provider events (AWS Health, GCP status) as changes.
- **v1.2 Code-aware RCA:** link the suspect change to the diff and the exact lines (ORCA-bench shows source access
  raises accuracy); propose a revert PR.
- **v1.3 Learn from your fleet:** per-team adapters trained on opted-in resolved incidents (Distill multi-LoRA).
- **v1.4 Autonomy levels:** pre-approved remedies for known patterns with a track record (e.g., 20 correct in a row).
- **v1.5 Hosted Pager Cloud:** multi-tenant SaaS with metered billing (TRD §15).

## 12. Competitors and what each lacks

| Product | What it is | What it lacks for Pager's goals |
|---|---|---|
| [HolmesGPT](https://github.com/HolmesGPT/holmesgpt) | Open-source CNCF investigation agent, 40+ toolsets, MCP | Large-scale ground-truth benchmark, verified remediation, injection quarantine, trained small model. Pager builds on it. |
| [K8sGPT](https://github.com/k8sgpt-ai/k8sgpt) | CNCF sandbox, analyzers explain K8s problems with an LLM | Rule-based analyzers; no multi-signal investigation or fix verification. |
| [Resolve AI](https://techcrunch.com/2026/02/04/ai-sre-resolve-ai-confirms-125m-raise-unicorn-valuation/) | Closed AI SRE, $1B | Closed; no public benchmark; can't be studied or extended. |
| [Traversal](https://siliconangle.com/2026/11/03/autonomous-site-reliability-engineering-startup-traversal-bags-120m-in-funding-at-a-1b-valuation/) | Closed autonomous SRE, $1B; co-authored ORCA-bench | Closed product; Pager uses their benchmark openly. |
| [Datadog Bits AI SRE](https://www.datadoghq.com/product/bits-ai-sre) | Built into Datadog | Locked to Datadog data and pricing. |
| PagerDuty SRE Agent, incident.io AI SRE, Cleric ([overview](https://betterstack.com/community/comparisons/bits-ai-sre-alternatives/)) | Commercial agents, Slack-first | Closed; vendor-reported accuracy not independently validated. |
| AWS DevOps Agent, Azure SRE Agent ([The New Stack](https://thenewstack.io/ai-devops-vs-sre-agents-compare-ai-incident-response-tools)) | Hyperscaler agents | Investigation-first, tied to one cloud. |

Pager's place: the **open, measured, safe** layer on top of the open-source standard. It is not trying to out-feature
the $1B companies; it shows how one would earn trust.
