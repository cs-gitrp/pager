# Pager: Data, models and APIs

**Status:** 24 Dec 2026, checked again in part on 30 Dec 2026 ([DECISIONS](DECISIONS.md) win where this page disagrees). Every item with link, licence, size, use and what production would need. **verify** means
not confirmed at the source yet; check before use.

## 1. Systems and software we run (as data sources)

| Item | Link | Licence | Size / footprint | Used for | Production implication |
|---|---|---|---|---|---|
| OpenTelemetry Demo (Astronomy Shop) | [opentelemetry.io/docs/demo](https://opentelemetry.io/docs/demo/) | Apache-2.0 | ~20 services; [6 GB of free memory](https://opentelemetry.io/docs/demo/kubernetes-deployment/) for itself | The system we break, patched to give nothing away; its named failure flags only in the leaky second set (ADR 0011) | Fine for demo; customers use their own systems |
| flagd | [flagd.dev](https://flagd.dev/) | Apache-2.0 | small | Ordinary flags, used for innocent changes and the leaky second set | — |
| Chaos Mesh | [chaos-mesh.org](https://chaos-mesh.org/), [CNCF](https://cncf.io/projects/chaosmesh) | Apache-2.0 | controller + daemon per node | Only for open kinds, if it can be hidden from the agent; else plain `tc`, cgroups and clock shifts from the machine underneath | Never in a customer's system |
| HolmesGPT | [GitHub](https://github.com/HolmesGPT/holmesgpt), [PyPI 0.50.0](https://pypi.org/project/holmesgpt/) | Apache-2.0 (MIT before 0.16.3) | Python package + Helm chart | The investigator that ships; its connectors | Pin in its own environment, keep LICENSE, upgrade through the contract tests |

## 2. Benchmarks and datasets

| Dataset | Link | Licence | Size | Used for | Production implication |
|---|---|---|---|---|---|
| **PagerBench capsules** (own) | to be published on HF Hub | planned CC BY 4.0 (data), Apache-2.0 (code) | target ~700 episodes; capsule size **measure** (estimate 20-80 MB each compressed) | Main benchmark, M1-M8 training, replays | Own data, no restrictions; contains only synthetic demo users (PII flag off) |
| RCAEval RE1/RE2/RE3 | [GitHub](https://github.com/phamquiluan/RCAEval), [arXiv](https://arxiv.org/abs/2412.17015) | MIT (authors' code and data); bundled baselines: CIRCA, ε-Diagnosis BSD-3; MicroCause Apache-2.0; CausalRCA and RUN no licence | 735 cases; HF Parquet ~3.4 GB; RE1 ~390 MB, RE2 ~4.21 GB, RE3 ~534 MB archives | Cross-system eval; classical baselines; M3/M5 data | MIT fine commercially. **Don't ship CausalRCA/RUN code** (no licence): run them in eval only, or skip |
| ORCA-bench | [arXiv 2607.28545](https://arxiv.org/abs/2607.28545), [GitHub](https://github.com/ORCA-bench/ORCA-bench), [Harbor hub](https://hub.harborframework.com/datasets/orca-bench/orca-bench) | Apache-2.0 (repository) | 1,079 tasks; >50 GB telemetry | Independent eval on the same system | Eval only until licence known |
| ITBench / ITBench-AA | [GitHub](https://github.com/itbench-hub/ITBench), [AA launch](https://artificialanalysis.ai/articles/itbench-aa-launch) | Apache-2.0 (ITBench); AA not stated | 94 scenarios (ITBench), 40 public AA tasks | Third-party SRE eval (P2) | Eval only |
| OpenRCA | [GitHub](https://github.com/microsoft/OpenRCA), [2.0](https://arxiv.org/abs/2606.27154) | MIT; 2.0 Apache-2.0 per its paper | 335 cases; 2.0: 500, this shop included | Optional eval | Eval only |
| LogHub (HDFS, BGL) | [GitHub](https://github.com/logpai/loghub) | **verify** (research use) | HDFS ~1.5 GB, BGL ~700 MB (**verify**) | M4 comparability | Eval only if research-only |

## 3. Models

| Model | Link | Licence | Size | Used for | Production implication |
|---|---|---|---|---|---|
| Qwen3.5-4B (base for Pager-Triage) | [HF Qwen org](https://huggingface.co/Qwen) ([0.8B card](https://huggingface.co/Qwen/Qwen3.5-0.8B) confirms Apache-2.0 for the family) | Apache-2.0 | 4B; ~3 GB at 4-bit | M1 base | Commercial use fine |
| Qwen3.5-9B (stretch) | same | Apache-2.0 | 9B; ~6 GB at 4-bit | M1 stretch | Fine; needs bigger GPU in prod |
| Qwen3.5-0.8B / 2B | same | Apache-2.0 | small | Quarantined reader (schema-locked extraction) | Fine |
| Gemma 4 small (alternative) | **verify** exact names | Gemma terms (**verify**) | — | Comparison only | Check terms before shipping |
| Qwen3-Embedding-0.6B (memory, grouping) | **verify** name | Apache-2.0 (**verify**) | 0.6B | K1, M8 embeddings | Fine if confirmed |
| Chronos-Bolt small | [GitHub amazon-science/chronos-forecasting](https://github.com/amazon-science/chronos-forecasting) (**verify**) | Apache-2.0 (**verify**) | ~48M (**verify**) | M3 zero-shot baseline | Fine if confirmed |
| TimesFM (alternative) | [GitHub google-research/timesfm](https://github.com/google-research/timesfm) (**verify**) | Apache-2.0 (**verify**) | ~200M | M3 alternative | Fine if confirmed |
| Pager-Triage (own) | HF Hub (planned) | Apache-2.0 (inherits base terms) | LoRA adapter tens of MB | M1 | Own |
| Pager Signals models (own) | HF Hub (planned) | Apache-2.0 | small (ONNX/TorchScript, < 50 MB) | M3-M8 | Own |
| Presidio analyzers | [GitHub microsoft/presidio](https://github.com/microsoft/presidio) | MIT | uses spaCy models (licence per model, **verify**) | PII redaction | Fine |

## 4. LLM APIs (prototype, free tiers, no card)

| Provider | Use | Limits | Production implication |
|---|---|---|---|
| Groq (e.g., gpt-oss-120b, Qwen models; **verify** list) | Teacher trajectories, frontier arm, escalation in demo | Per-model daily token caps (**verify**) | Paid tier or self-hosted; data processing terms needed for customer telemetry |
| Google Gemini (free tier) | Second frontier model for arm-ranking check; escalation fallback | Daily request caps (**verify**); free-tier data may be used to improve products (**verify** terms) | **Never send customer telemetry to a free tier**; paid tier with no-training terms or self-host |
| OpenRouter `:free` models | Fallback | Rate-limited | Same |
| Own vLLM on Kaggle T4 | Pager-Triage, base model arms | Session-bound (~9-12 h sessions, 30 GPU-h/week shared) | Production GPU node pool |

Leave ~10% of each free quota unused for Chandan's own use.

## 5. Other services

| Service | Plan | Use | Production |
|---|---|---|---|
| GitHub Actions | Free for public repos | Benchmark runs on kind, CI | Self-hosted runners or paid larger runners for scale |
| GitHub Codespaces | Free monthly quota (**verify**) | Dev cluster | — |
| Kaggle | Free T4 | Training, eval-time serving | Cloud GPUs |
| Vercel | Hobby | Web app, replay mode | Pro plan if commercial (hobby is non-commercial) |
| Hugging Face Hub | Free | Model cards, datasets | — |
| Langfuse | Cloud hobby or self-host (MIT) | Agent traces | Self-host |
| Slack | Free workspace for dev | Approval flow | Customer's workspace |
| PagerDuty | Free/developer plan (**verify**) | Integration tests | Customer's account |
| Cloudflare Turnstile | Free | Bot check on Break it | — |
| Demo VM | Azure for Students credit or similar (**verify**, no card) | Live demo cluster | Managed K8s |

## 6. Data Pager creates

| Data | Where | Retention | Sensitive? |
|---|---|---|---|
| Capsules (telemetry windows + labels + agent events) | Object storage, HF Hub (public) | Permanent (benchmark) | No (synthetic users) |
| Trajectories for M1 | HF Hub dataset (public after review) | Permanent | No |
| Incident records (demo) | Postgres | 90 days | No |
| Customer incidents (production) | Tenant Postgres | Configurable, default 1 year | **Yes**: processor duties under DPDP (TRD §18.2) |
| Untrusted blobs | Encrypted table | 30 days | Possibly |

Before publishing capsules: scan for secrets (tokens in env dumps, kube configs) and PII; drop the `emitRawPii`
episodes from public sets.
