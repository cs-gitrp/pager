# Pager: giving back to HolmesGPT

**30 Dec 2026.** A bonus, never a gate: whether something is merged is not in our hands. Replaces the list of eleven bugs of 24 December.

## 1. What the numbers say

Read from GitHub on 30 Dec 2026, for the 60 days before:

- 76 pull requests came from outside the team. **None was merged**, 72 are open, and none of those has a word from a maintainer.
- Since July, 7 of 240 merged ones came from outside. About 190 were closed on 22 December; the ones we looked at said "stale".
- Of the eleven bugs we had picked, **ten already have someone's pull request**.
- The two outside ones that went through fast (#2598, #2612, about 4 days) each brought something their author needed in real use.

So a pile of small fixes would teach us to queue. **What nobody else brings is what we measure.**

## 2. What is worth doing

| | What | Why they might want it | When |
|---|---|---|---|
| 1 | Try [#2886](https://github.com/HolmesGPT/holmesgpt/pull/2886), the open fix for tools that vanish on OpenAI-style servers ([#2848](https://github.com/HolmesGPT/holmesgpt/issues/2848)), on our vLLM, and report | Nobody has to review our code; someone's stuck fix gets evidence | After step 4 |
| 2 | Run the vLLM tests of [#2905](https://github.com/HolmesGPT/holmesgpt/pull/2905) (for #2822) against a real server and post the result | Same | After step 4 |
| 3 | Propose **a hook that every tool answer passes, and that fails closed**. Today a crashing transformer lets the raw text through | A safety gap with a small fix; we need it ourselves | After step 3, issue first |
| 4 | [#2419](https://github.com/HolmesGPT/holmesgpt/issues/2419), scoring how few tool calls a test needs. Someone offered in September; ask first | We have the measurements | After step 19 |
| 5 | Offer 3 to 5 of our incidents as test cases in their format, with exact truth and no telling names | Their tests have no such set | After step 19 |
| 6 | Share the exam: stock HolmesGPT on 30 unseen kinds, with and without a proof, good and bad | Useful to them even if they never touch Pager | After step 47 |

## 3. How

- **Ask in their CNCF Slack channel before writing code.** One paragraph: what we saw, how to repeat it, what we would do.
- Their rules: small, one thing each · tests with it · `git commit -s` (DCO) **and** the EasyCLA check · new commits, never a force-push · `make test-without-llm` first.
- No written rule about AI help was found in their files. Their team uses Claude openly. Say so if asked; follow a rule if one appears.
- **Chandan sends only what they can explain line by line**, and answers the review themselves.
- Never advertise Pager in an issue.

From a separate, real GitHub fork, one branch per change. Pager's own repository never needs a merge: a missing piece is worked around in our wrapper, or sits in `patches/` with its link.

## 4. Programmes in 2027

| Dates | What | Note |
|---|---|---|
| From 6 Jan | Projects for LFX Mentorship, term 1, are listed ([source](https://www.cncf.io/blog/2026/12/21/cncf-celebrates-successful-mentees-from-lfx-mentorship-2026-term-3/)) | Look for HolmesGPT, OpenTelemetry, Chaos Mesh, K8sGPT |
| 3-16 Feb | Mentees apply | Measured reports (rows 1 and 2) are something to show, merged or not |
| End of Feb | Google Summer of Code names its organisations | |
| 15-30 Mar | Contributors apply ([flyer](https://developers.google.com/open-source/gsoc/resources/downloads/GSoC2027Flyer.pdf)) | |

## 5. Done so far

Nothing yet. A line goes here with its link, and into [CONTRIBUTIONS](../CONTRIBUTIONS.md) only once merged.
