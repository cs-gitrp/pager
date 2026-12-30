# ADR 0003: vLLM to serve Pager-Triage

**Status:** accepted (planning), 24 Dec 2026

## Context

Pager-Triage (Qwen3.5-4B + LoRA) must serve many concurrent sub-agent calls with valid JSON tool calls, behind an
OpenAI-compatible endpoint (HolmesGPT talks to models via LiteLLM), on a T4 in the prototype and a GPU node pool in
production. Distill (the sibling project) standardises on vLLM/SGLang multi-LoRA serving.

## Options

| Option | For | Against |
|---|---|---|
| Ollama / llama.cpp | Easiest; CPU possible | Lower throughput under concurrency; weaker multi-LoRA story |
| TGI | Mature | Less active multi-LoRA and structured-output path for our needs (**verify** current state) |
| SGLang | Fast, good structured output | Equally valid; keep as the alternative |
| **vLLM** | Continuous batching, paged attention, multi-LoRA, OpenAI-compatible server, structured output (XGrammar backend), AWQ | T4 (Turing) lacks some fast kernels; verify AWQ/fp16 path on Kaggle |

## Decision

vLLM, same as Distill, with SGLang as the measured fallback if T4 support disappoints.

## Consequences

- One serving stack across projects; adapters hot-swappable for per-team models later (roadmap v1.3).
- Upstream issue #2848 (tools not visible on OpenAI-compatible endpoints) is on our path; fix or work around it in
  step 5 of the plan.
