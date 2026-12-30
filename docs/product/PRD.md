# Pager: Product Requirements

**Status:** planned, 24 Dec 2026, revised 30 Dec 2026 · [Decisions](DECISIONS.md) (**win where this page disagrees**) · [TRD](TRD.md) (how) · [Plan](PLAN.md) (when) · [Evals](EVALS.md) (how we know)

## 1. Vision

> **Break it twice, fix it once.**

**Pager is an AI on-call engineer.** An alert wakes it, not you. It investigates by itself, and because an AI sounds equally sure when it is wrong, it doesn't stop at an answer: it proves the cause on a copy, tests the fix there, and only then comes to you with one question. *May I?*

1. **It proves the cause.** The suspicion becomes an experiment on a healthy copy. Same failure: proven. Different failure: the AI was wrong, next suspect.
2. **It tries the fix** on the broken copy, beside one that gets no fix, and keeps it only if customers would be served again.
3. **It works alone until then, and asks once.** A person approves; every change has an undo that runs by itself.
4. **It knows its own error rate.** How often the proof passes a wrong cause or fails the right one is measured and shown.
5. **It works with any investigator.** HolmesGPT (CNCF) ships with it. The question we publish is what Pager adds to it, with everything else equal.
6. **It can't be talked into anything.** Logs may be written by an attacker; their text never steers an action.

## 2. The problem (with evidence)

- **Diagnosis is the slow part of an incident.** A team running HolmesGPT measured engineers reading a threaded
  summary "in under two minutes, compared with 15 to 20 minutes of manual triage"
  ([CNCF blog, 21 Apr 2026](https://www.cncf.io/blog/2026/04/21/auto-diagnosing-kubernetes-alerts-with-holmesgpt-and-cncf-tools/)).
- **Agents got good, and nobody trusts them.** Plain agents find the cause 65-77% of the time on 90 public cases ([2610.35767](https://arxiv.org/abs/2610.35767)); on ORCA-bench's public tasks a vendor reports about 80% in
  December ([Polylane](https://polylane.com/blog/we-benchmarked-frontier-models-for-ai-sre/)), after 25% in July. On failures it hadn't seen, one agent fell from 60.8% to 28.2%
  ([SREGym](https://arxiv.org/abs/2605.07161)). In a survey of 696 paid for by a vendor, 60% named lack of trust
  ([Next Platform](https://nextplatform.com/control/2026/07/15/sres-to-ai-agents-prove-yourself-before-you-touch-production/5271533)). One wrong answer in four, said with full confidence, is the problem left over.
- **The missing piece has been named.** A field study of eight database incidents: a harness that replays production is *"the missing piece between 'I can read the logs' and 'I can reproduce the bug'"*
  ([2611.17304](https://arxiv.org/abs/2611.17304), Nov 2026).
- **Small models break in the loop.** A CNCF report: "The 7B model couldn't produce valid tool calls"
  ([CNCF blog](https://www.cncf.io/blog/2026/04/21/auto-diagnosing-kubernetes-alerts-with-holmesgpt-and-cncf-tools/)). One trained for this loop is a real gap.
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
| **The recruiter or interviewer** | A minute, no Kubernetes knowledge | See a copy break the same way, accuse someone else, pick a bad fix, find the numbers |

## 4. Product principles

1. **Tried, or it stays a suspicion.** No cause is stated as proven without its experiment; no claim without the query behind it.
2. **Read-only by default.** Dry-run mode is the default install. Writes are opt-in, per remedy type, per namespace.
3. **The copy first.** A fix that can't be tested on a copy says so, and needs a person plus a careful rollout.
4. **Untrusted text is data.** Telemetry never becomes instructions; actions are planned only from structured facts.
5. **Credit the base.** HolmesGPT is named on every surface where its engine runs; Pager's additions are separable.
6. **Measured, not claimed.** Every number on a page comes from a script over a held-out set, with an interval.
7. **Degrade, don't break.** Free-tier quota gone → smaller model → recorded replay; no cluster needed for the site at all.

## 5. Features

Priority: **P0** must ship · **P1** should ship · **P2** if time allows.

### 5.0 Prove (Q), the core *(added 30 Dec 2026)*

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| Q1 | **Suspicion to experiment** | P0 | Every suspect becomes one of nine checked experiments, or says *can't be tried*. | A model can only fill in checked values (TRD §9.0). |
| Q2 | **The copy and its twin** | P0 | The state from before the incident, once with the suspicion and once left alone. | The one left alone stays calm. |
| Q3 | **The comparison** | P0 | *Proven* (with its level), *not proven*, *can't tell* and the one check that would settle it. | EVALS P3, P4. |
| Q4 | **Every fix tried** | P0 | For each recorded incident, what each fix really did to customers. | Complete table; EVALS P10. |
| Q5 | **Any investigator** | P0 | HolmesGPT, a bare loop, Claude Code or our board in front of the same proof. | One interface; EVALS §4. |

### 5.1 The site (D)

| ID | Feature | Pri | What the user gets | Acceptance |
|---|---|---|---|---|
| D1 | **Choose the outage, then accuse** | P0 | Pick what goes wrong and watch Pager take the call by itself. Then pick your own suspect; Pager shows what happened when a copy was broken that way. | Every choice was really run; date and real duration shown. *(What can be broken on the site was recorded for real. Breaking a live shop yourself is one command in a Codespace.)* |
| D2 | **Incident screen** | P0 | Suspects, the two failures laid over each other, evidence, fixes with what each really did, approval, cost, record. | Every state in DESIGN §7; works without 3D; both themes, phone to wide. |
| D3 | **Two failures compared** | P0 | The real failure and the copy's, piece by piece, with the score, the limit and the runner-up. | Drawn from the saved runs only. |
| D4 | **Recorded incidents, live questions** | P0 | Always awake. Queries go to the recording and are answered from it. | Says "recorded" with the date; 95% of answers equal live. |
| D5 | **Proof page** | P0 | HolmesGPT with and without Pager, how often the proof itself is wrong, every part on and off, where the bare loop wins, cost; each with its range. | Numbers come from committed result JSON; page shows run date, model, commit. |
| D6 | **Incident timeline and postmortem viewer** | P1 | Every step of an incident, from Temporal history, and the drafted postmortem. | Timeline matches the workflow history event for event. |
| D7 | **Show the machinery** | P1 | Tool calls, prompts (redacted), tokens, model, escalation reason, cost. | One click from the verdict; secrets and PII never shown. |
| D8 | **More to try** | P0/P1 | **Fix it yourself** (any fix, also a bad one) and **Lie to it** (plant a false clue) are P0. "Two things at once" and "Alert storm" are P1. | Each from real runs. |
| D9 | **WebMCP on the demo page** *(added in planning)* | P2 | A browser agent can call `accuse`, `try_fix`, `get_verdict` through `document.modelContext` (Chrome, experimental). | Behind a flag; same allow-list and limits as D1. |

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
| R3 | **Fix test on the copy** | P0 | The fix goes onto the copy broken by the proven cause, beside one that gets no fix; kept only if customers are served again (TRD §9.3). | Gate rules pre-registered; copy torn down after; result attached to the incident. |
| R4 | **Human approval for production** | P0 | One-tap approve in Slack or web, with the evidence and copy result. Two approvers for high blast radius. | Approval is a Temporal signal with identity; expires; audit logged. |
| R5 | **Progressive apply and auto-rollback** | P0 | Apply, watch the burn rate; if it does not fall within the window, the inverse runs automatically. | Rollback tested on every remedy type in the benchmark. |
| R6 | **Least-privilege RBAC** | P0 | Separate service accounts: read-only investigator, scoped remediator per remedy type. | `kubectl auth can-i` matrix test in CI. |
| R7 | **Dry-run mode** | P0 | Whole system read-only; proposals only. Default on install. | No write verb reachable in dry-run (test). |
| R8 | **Untestable-fix path** *(added in planning)* | P1 | Faults the copy can't reproduce (node, network, cloud) get "untested" labels, canary apply to one replica first. | Labelled correctly on every infra-fault episode. |

### 5.5 Learn: models (M)

| ID | Feature | Pri | What it does | Acceptance |
|---|---|---|---|---|
| M1 | **Triage/investigator small model** | P0 | Qwen3.5-4B (9B stretch) trained with Distill: SFT on verified teacher trajectories, then GRPO in recorded incidents, rewarded for suspicions that were proven and fixes that worked. Served on vLLM. | On held-out fault types, within the pre-registered margin of the main model (EVALS §5); valid tool calls ≥ 99%. |
| M2 | **Calibrated escalation** | P0 | Predicts P(correct) for the small model's verdict; escalates when low. | Calibration and risk-coverage published (EVALS P9, P13); a limit on kept errors for seen kinds only. |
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
| B1 | **Fault orchestrator** | P0 | Brings real bad changes and trouble from outside, unseen by the agent (ADR 0011), with labels in a separate file. | Every episode has a label file; injection verified to have had an effect (SLO moved) or the episode is discarded. |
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
| O4 | **Shadow mode** *(added in planning)* | P1 | Pager investigates silently beside whatever normally closes an incident and scores itself against that; proven here on recordings, where the label closes it. | Agreement report per week. |
| U1 | **Giving back to HolmesGPT** | P1 | Test reports, eval scenarios, a hook that no tool answer can slip past. | See UPSTREAM.md. A bonus, never a gate. |

## 6. The moments people should remember

1. **The copy breaks the same way.** Understood without a word.
2. **You accuse the wrong one.** The copy fails differently, and you see how.
3. **You pick a bad fix** and watch it make things worse, because it really did.
4. **The lie in the logs** is stamped and changes nothing.
5. **"Can't tell",** with the one check that would settle it.

How they look: [DESIGN.md](DESIGN.md).

## 7. How success is measured

[EVALS.md](EVALS.md) §5 holds the marks. The headline: *the same HolmesGPT, on the same unseen incidents, states fewer wrong causes with Pager than without.* No results exist yet.

## 8. Non-goals (v1)

- Not a monitoring product: Pager reads Prometheus/Loki/Tempo; it doesn't replace them.
- No autonomous production changes without approval, ever, in v1.
- No free-form shell or `kubectl` from the model.
- No non-Kubernetes targets (VMs, serverless) in v1; the design leaves room (roadmap).
- Not first aid. If one click stops the bleeding, click it; Pager works beside that.
- No training on a customer's telemetry without explicit opt-in.
- No hard fork of HolmesGPT.
- No paid infra in the prototype.

## 9. Constraints

- Chandan's PC: no Docker, no Kubernetes, 4 threads, keep 700 MB RAM free. All cluster work in GitHub Codespaces or
  Actions (kind); training and the exam's main model on Kaggle T4.
- Free LLM tiers only (Groq, Gemini, OpenRouter `:free`) plus own vLLM on Kaggle. Leave about 10% of free quota for
  Chandan.
- Pinned HolmesGPT version; follow its CONTRIBUTING (DCO sign-off, small PRs, no force-push).

## 10. Release phases (summary)

| Phase | Theme | Features |
|---|---|---|
| 0 | The unknowns: does it fail the same way twice? | |
| 1 | **One incident, proven, to play with** | Q1-Q3 (first), D1-D4 |
| 2 | The bench | B1-B4, B7, B9, B10, D5, M7 (known methods) |
| 3 | The proof, for real | Q1-Q3, Q5, V6 |
| 4 | Every fix, really tried | Q4, R1-R8 |
| 5 | **On call, by itself** | I1-I5, D6, P1 |
| 6 | A better detective | M3-M8, V1-V5, V7, V8, V10, K1, K2, K4 |
| 7 | Safety | S1-S5, B8 |
| 8 | The small model | M1, M2 |
| 9 | The exam | B5, B6 |
| 10 | Open to everything else | I6, X1-X4, D7, O1-O4, K3, V9 |
| 11 | Finish | M9, D8, D9, packaging, `v1.0.0` |

U1 (giving back) runs alongside. Steps: [PLAN.md](PLAN.md).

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
| [HolmesGPT](https://github.com/HolmesGPT/holmesgpt) | Open-source CNCF investigation agent, 40+ toolsets, MCP | A test of the cause or of the fix on a copy, automatic undo, unseen kinds of fault, a trained small model (none found on 30 Dec 2026). It already has approved fixes, about 300 mostly live tests and skills. Pager builds on it. |
| [K8sGPT](https://github.com/k8sgpt-ai/k8sgpt) | CNCF sandbox, analyzers explain K8s problems with an LLM | Rule-based analyzers; no multi-signal investigation or fix verification. |
| [Resolve AI](https://techcrunch.com/2026/02/04/ai-sre-resolve-ai-confirms-125m-raise-unicorn-valuation/) | Closed AI SRE, $1B | Closed; no public benchmark; can't be studied or extended. |
| [Traversal](https://siliconangle.com/2026/11/03/autonomous-site-reliability-engineering-startup-traversal-bags-120m-in-funding-at-a-1b-valuation/) | Closed autonomous SRE, $1B; co-authored ORCA-bench | Closed product; Pager uses their benchmark openly. |
| [Datadog Bits AI SRE](https://www.datadoghq.com/product/bits-ai-sre) | Built into Datadog | Locked to Datadog data and pricing. |
| PagerDuty SRE Agent, incident.io AI SRE, Cleric ([overview](https://betterstack.com/community/comparisons/bits-ai-sre-alternatives/)) | Commercial agents, Slack-first | Closed; vendor-reported accuracy not independently validated. |
| AWS DevOps Agent, Azure SRE Agent ([The New Stack](https://thenewstack.io/ai-devops-vs-sre-agents-compare-ai-incident-response-tools)) | Hyperscaler agents | Investigation-first, tied to one cloud. |

Resolve AI (up to 95%) and Traversal (82% and more) publish numbers from their own tests; AWS sets itself 95% and keeps the results to itself. None of the pages we read says how often a stated cause is wrong *and sounds sure*. Pager's place: the open layer that checks any of them.
