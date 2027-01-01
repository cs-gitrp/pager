# Security

Pager is a young project. Nothing here runs in anybody's production yet: the "production" in our tests is a demo shop on a throwaway machine, and its customers are made up.

**Found something?** Please tell us in private: *Security → Report a vulnerability* on this repository. You'll get an answer within a week. Please don't open a public issue for it.

## Who can change what

- **No AI model holds a key that can write.** The investigator reads a recording of the outage on a machine of its own, through a gate that refuses every tool that isn't on a short list: no command line, no internet.
- **What the investigator says is never run.** It may pick an experiment from a fixed list, and every part and number in it is checked against the shop first. Experiments happen on copies.
- **One job changes the real shop, after one Yes.** The Yes names one fix and the fingerprint of the plan it belongs to. A plan that changed since, a plan made for another shop, a fix that didn't heal a copy, an undo of something that never changed here, or a part somebody touched in the meantime is refused. If the fix gets stuck or doesn't help, it is taken out again.
- **A model can't say Yes.** The answer is the approval of a protected environment on GitHub, given by its one reviewer.

## Each threat we planned for, and what stops it today

The list is the one in our [plan](docs/product/TRD.md#181-threat-model). "Not yet" means just that.

| Threat | Today | Checked by |
|---|---|---|
| Orders hidden in logs or traces | They can sway the investigator's opinion, not act: no tool writes, and its answer is a choice from a list. A wrong opinion is tried on a copy and falls there | [`test_only_what_is_on_the_list`](packages/pager-oncall/tests/test_oncall.py), [`test_bash_and_internet_are_refused`](packages/pager-holmes/tests/test_gate.py). **Not yet:** how often planted orders sway it (exam, EVALS) |
| A false trail | The copy has to fail the same way, and healing it has to work | [`test_nothing_fits_then_nothing_is_asked`, `test_taking_it_away_must_heal`](packages/pager-oncall/tests/test_oncall.py) |
| An agent with too many rights | The tools are wrapped one by one, and one loose tool stops everything | [`test_one_loose_tool_stops_everything`](packages/pager-holmes/tests/test_gate.py) |
| A stolen key | Keys are GitHub's own, made for one job and dead when it ends. No workflow leaves one in its folder | [zizmor](.github/workflows/check.yml), on every push |
| A forged Yes, or an old one | Only the reviewer's approval counts, and only with the right fingerprint. Every shop makes up a word for itself that is part of it, and a run can't be played twice | [`test_a_yes_belongs_to_one_plan`, `test_who_may_say_yes`, `test_a_run_plays_once`, `test_the_gate_lets_nothing_be_undone_that_was_not_changed`](packages/pager-oncall/tests/test_oncall.py) |
| A message between our machines that somebody else wrote | Any job of a run that may write its diary could write another's. The worst it can do is *ask* for a wrong fix from the list. **Not yet:** signed messages | not tested |
| An alert sent twice | One on-call run at a time. **Not yet:** signed alerts from outside; there are none yet | not tested |
| A poisoned memory | Pager remembers nothing between outages yet | nothing to test |
| Customers' data reaching a model's provider | The model runs on our own free machine, and the shop's customers are made up. **Not yet:** blacking out people's names. Needed before any real system is connected | [`test_no_secret_is_packed`](packages/pager-replay/tests/test_same.py) for recordings |
| A key or password that Pager saw, in its diary | Everything a machine says is searched for keys first. A changed setting or command is said only if it has a shape no key has; otherwise only its name leaves the machine, and the change isn't tried on a copy. Logs are only searched for known shapes, and a new kind of key would slip through. **Not yet:** the recording for the investigator holds the demo shop's settings and logs as they are, and anybody can download it. Nothing in there is ours; with a real shop it may never leave the machine like that | [`test_a_planted_key_is_nowhere_in_the_diary`](packages/pager-oncall/tests/test_oncall.py) |
| Something bad in what we borrow | Every model, program, build step and every Python package the investigator uses is pinned by its checksum or commit; the packages are checked against known holes on every push and every Monday. **Not yet:** the demo shop's own images, which are pinned by version only; a published list of parts; signed releases | [Checks](.github/workflows/check.yml) |
| Somebody burns the free quota | There is no public site yet | nothing to test |
| A copy that reaches the real system | Each copy is a separate machine with no address and no key of the real shop, except to write its diary | by design, not by a test |

No key has been found in any commit; the same search runs on every push.
