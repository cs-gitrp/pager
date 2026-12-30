# Pager: start here

You are building **Pager, an AI on-call engineer**. An alert wakes it, it investigates by itself, breaks a healthy copy the same way to see if it was right, tries the fixes there, and comes to a
person once: *may I?* *Break it twice, fix it once.* It is Chandan's most serious portfolio project, next to DocuMind and CardioSense: rigorous underneath, and the sleekest, most alive product on top.

1. Read `~/.claude/CONTEXT.md` (who Chandan is, how to talk, one PC shared by many sessions) and `~/.claude/state/pager.md` (where it stands). Keep that page true, in place.
2. The plan, in this order: `docs/product/DECISIONS.md` (**wins over every other page**), `PLAN.md` (what is next), `DESIGN.md` (before any screen), `REDTEAM.md` (what will be asked).
   Look things up in `EVALS.md`, `TRD.md` (§1 HolmesGPT, §9 the proof), `PRD.md`, `DATA.md`, `UPSTREAM.md`, `adr/`.
3. Skills: `chandan-build` for everything, `chandan-design` before any screen, `conventional-push` for commits (no Claude attribution).

What decides an argument:
- **Does it make "is this really the cause?" more certain, or clearer to see?** If neither, it waits.
- **Step 2 first.** If one fault doesn't fail the same way twice, nothing else matters. Don't build round it.
- **Would someone sleep while it works?** It runs alone from alert to question. The proof is what earns that; never let it look like a mere checking tool.
- **One incident, proven and lovely to play with, before going wide** (step 12).
- **Product first.** The incident screen is a tool an engineer would keep open all day. 3D and motion carry real data, or they go.
- **Chandan picks the look**, from three moving worlds (DESIGN §5). Build no final screens before that.

Never:
- Let an investigator, or the proof, learn how an incident was made (ADR 0011). Look at sealed faults, their labels or runs before the exam (EVALS §2), or print them.
- Move a pass mark after the freeze. Miss it, write it down, publish it.
- Edit or copy HolmesGPT's source, or start it with one tool unwrapped.
- Change a system outside the one gate. No model holds a key that can write.
- Say "first", "only", "live" for a recording, or a number without its file. Credit HolmesGPT wherever it runs.
- Plan a step that needs other people. Fresh agents may check; never call them people.
- Cut a feature. Things wait their turn; better ideas may be added, with a reason.

How it runs here:
- This PC: no Docker, GT 730, at most 4 threads a job, 700 MB of memory kept free, heavy jobs one at a time through `bash /e/chandan/.tools/heavy.sh <cmd>`. Work and caches only in `E:\chandan`.
- The shop runs in Codespaces (private phase) and GitHub Actions (16 GB machines need a public repository). Models on Kaggle with `--accelerator NvidiaTeslaT4`. Zero cost, no card; leave 10% of free AI quotas.
- Repository `cs-gitrp/pager`: private now. **Chandan said yes to making it public (30 Dec 2026)**; do it when step 2 starts, after a scan for secrets. The site, releases and data sets: ask first. No secrets, ever.
- `private/` is for Chandan and stays out of git.
- Never touch another session's working copy (`distill*`, `svara*`, `nightkeeper*`, `documind*`, `cardiosense*`, `cs-*`).
