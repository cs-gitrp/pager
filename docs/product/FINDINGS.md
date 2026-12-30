# Pager: Findings ledger

**Empty until real runs exist.** One entry per surprise, failure, missed bar or deviation from the plan. Entries are
never edited after the fact except to add a dated follow-up. DEFENSE.md §5 draws from here.

## Entry format

```markdown
### F-0001 · 24 Dec 2026 · <short title>
- **What happened:** facts, with numbers and the result file or log link
- **Expected:** what the plan or a pass bar said
- **Why (best explanation):** and how sure (checked / likely / guess)
- **What changed:** code, design, or "claim dropped"
- **Pass bar affected:** PB# or none; bars are never moved, only reported
- **Follow-up:** dated notes appended below
```

## Things to watch for first (from the plan, not results)

- Whether the full stack fits a free Actions runner (TRD §12.2).
- Episode discard rate per mechanism (faults that don't move an SLO).
- Whether stock HolmesGPT works with a small model over vLLM (CNCF report says small models struggled).
- vcluster create time vs the 60-second demo.
- Replay fidelity below 95%.

## Entries

None yet.
