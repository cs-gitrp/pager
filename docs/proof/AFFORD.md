# What can we afford? (plan step 5)

**Written on 1 January 2027, before any model was measured.** The question: which open model can do the investigating, and how many investigations fit into the free card hours of a week?

## What is done

- **Six outages from the shop, recorded**, one of each open kind: a bad release of card payments, a blocked line to card payments, suggestions with too little memory, a slow database, a bad release of the shipping prices (the quote service), shipping prices without processor time. They are practice: we made them and know them. The sealed ones aren't touched.
- **HolmesGPT 0.50.0, unchanged, behind our gate**, asks each recording, twice per model: 12 investigations a model. At most 30 steps, 600,000 tokens and 20 minutes each. When one of these runs out, the model gets no more tools and has to conclude with what it has.
- **Three open models** on Kaggle's two T4 cards (2 x 16 GB), all Apache-2.0, served by llama.cpp b13855. Each with the settings its maker recommends for thinking, a context of 65,536 tokens, and as many investigations side by side as fit.

| Model | File | On the cards |
|---|---|---|
| gpt-oss-20b (OpenAI) | MXFP4, 12.1 GB | one on each card, one investigation at a time on each |
| Qwen3.5-9B | Q4_K_M, 5.7 GB | one on each card, two at a time on each |
| Qwen4-35B-A3B | UD-Q4_K_S, 22.7 GB, and a look-up table of 11.5 GB that stays on disk | across both cards, two at a time |

- **The machine doesn't know the answers.** The recordings carry letters for names; what was done to the shop stays at home.

## What is counted

1. **Valid tool calls.** The tool exists, and its arguments are JSON that fits what the tool says it takes. **Under 95 in 100, over all 12 investigations, a model is out.** This is the plan's mark.
2. **Questions the source could read.** A question with a mistake in its query language isn't, one that finds nothing is. No mark, but published: a model that can't write queries wastes its steps.
3. **Was the right part among its first three suspects?** The part that was changed, or, for the blocked line, one end of it with the other end named. Three, because Pager tries the first three on copies.
4. **Investigations per card hour**, by the clock, from the first question to the last answer of all 12, loading not counted. Tokens read and written for each.

The code that counts: [`valid.py`](../../packages/pager-holmes/pager_holmes/valid.py) and [`afford_judge.py`](../../packages/pager-examinees/kaggle/afford_judge.py). What runs on Kaggle: [`afford.py`](../../packages/pager-examinees/kaggle/afford.py), [`models.json`](../../packages/pager-examinees/kaggle/models.json).

## How one is chosen

Of the models that pass 1: **the one that is right most often (3)**. If the best two are at most one outage of twelve apart, the one that does more in an hour (4). Twelve investigations are few, so this chooses a model to work with; it says nothing about which model is better in general.

Then the exam's cost is worked out from (4) against 30 card hours a week, which other projects share.

## Results

None yet.
