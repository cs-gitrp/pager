# Pager: how it should look, and how to find that look

**30 Dec 2026. The look is NOT chosen yet.** This page holds what is decided, what is banned, three starting ideas and the way to choose.
It replaces "the signal box" (railway lines, warm paper, a headline with one italic word). Why that went:

- Warm paper is DocuMind's. A soft serif with one italic word is on Chandan's list of worn-out AI looks.
- It was a costume: levers and flaps that need a caption to explain them.
- [Antithesis](https://antithesis.com), the nearest neighbour in spirit, already opens with glowing track lines that branch off into a failure.

## 1. What Chandan wants (30 Dec 2026)

- The **most serious, cleanest, sleekest** thing in the portfolio, next to DocuMind and CardioSense. Distill and Svara are the playful ones.
- Serious does **not** mean still. Lively, 3D, moving, things you can grab. *"Everything has to be in animations."*
- **Product first.** It must feel like a tool a real company sells and an engineer trusts, not a poster with a demo under it.
- Not overwhelming: a recruiter with no Kubernetes gets it within a minute, and an expert finds more the longer they look.
- *"The way a senior designer would have to make it."* No AI slop.
- It may learn from Distill and Svara, but it needs its own best-in-class edge, at DocuMind's level or above.

## 2. The one thing a visitor must see

> Something broke, and nobody is awake. Pager thinks it knows why. So it takes a healthy copy and **breaks it the same way**. If the copy fails
> exactly like the real one, that was the cause. If it doesn't, Pager was wrong, and says so.

Everybody understands this without a word about software. None of the five rivals we filmed shows it. It is the hero, the loading moment, the
logo's idea and the last frame. If a design can't make this clear in five silent seconds, it is the wrong design.

**The second thing: nobody is touching it.** From the alert to the question *may I?* it works alone, and the visitor should feel that before they take over.

**What the visitor does** (each on real recorded data):

| Act | What happens | Why it belongs to Pager |
|---|---|---|
| **Choose the outage** | Pick what goes wrong, take your hands off, and watch Pager take the call | It is an on-call engineer first |
| **Accuse** | Pick your own suspect. Pager breaks the copy your way and lays the two failures over each other | The answer comes from an experiment that was really run, not from a chat reply |
| **Fix it yourself** | Pick any fix, also a bad one, and watch what it really did | Every fix was really tried on every incident ([ADR 0010](../../adr/0010-every-fix-tried.md)) |
| **Grab time** | Pull the incident back and forth. The failure runs back to where it began | Real arrival times from real traces |
| **Lie to it** | Plant a false clue in the logs. See it stamped, and see it change nothing | The defence can be tested in front of you |

## 3. The rivals all have the same page

Filmed on 30 Dec 2026 at 1440x900, from first paint down through the page: Resolve AI, Traversal, incident.io, Rootly, Cleric.

| Seen on | What | So for us |
|---|---|---|
| Traversal, incident.io, Rootly, Cleric | Short headline, two pill buttons, then a fake app window on a picture (hills, clouds, rocks) | Never |
| Traversal, incident.io | A ball or cloud of coloured dots standing for "the system" | Never: it shows size, not cause |
| Resolve, Rootly, incident.io | The person asleep, the phone with the time on it (2:14, 6:12) | No 3 a.m. story, no phone |
| All five | A wall of customer logos. Most add cards with big percentages | We have no customers, and numbers belong where they are proven |
| Modal, TigerBeetle | Near-black with one neon colour | Banned |
| Cleric, incident.io, Antithesis | A literary serif | Banned |

**What was good.** TigerBeetle lets you drag "contention" and see the sum change, so the argument is something you do. Turbopuffer puts a
cost calculator and its own limits near the top: plain, exact, trusted. Teenage Engineering shows one object, lit like
jewellery, with nothing beside it. Linear is calm because every edge is right.

**Not seen properly:** igloo.inc and oryzo.ai were still loading in every frame of this quick pass, a shop pop-up covered
nothing.tech, and Basement's opening stayed black. Look again, slower. The sheets are in `docs/design-research/frames/` (on this PC only).

## 4. Three starting ideas, to beat or to join

They come from what Pager does. **They are seeds, not choices.** The build session researches first and may bring better ones.

**A. The break** (strongest today). The system is one solid object of about twenty fitted parts, made of something you want to touch: glass, ceramic,
machined metal. An outage is a **real crack**: it starts at one point and runs along the real calls, reaching each part when the failure really
reached it. To prove a cause, Pager strikes an identical copy at the suspected point, and the two cracks are laid over each other. Same crack:
proven. Different crack: wrong suspect. The right fix closes it. Engineers really do this: the marks on a broken surface point back to where the break began.
*Visitor:* picks where to strike. *Serious because* it is forensics. *Playful because* you break beautiful things. *Danger:* gold-filled cracks
(worn out), glass shards as decoration, a break that isn't drawn from data.

**B. The cone.** Every failure spreads from one point, one place and one moment, so in space and time it is a cone. The cause is the tip. A
wrong suspect's cone misses some of what broke, or covers things that were fine; you can *see* that it is wrong. *Visitor:* moves the tip
until everything fits, and finds out how hard that is. *Danger:* cold, or a diagram. It may be the hidden geometry inside A.

**C. The object.** An actual pager: one small, perfectly made device that buzzes itself across the page, whose little screen is
the real product, and which opens up to show the copy inside. *Danger:* nostalgia, and hardware looks that Teenage Engineering and Nothing own.
It also depends on keeping the name.

## 5. How the look is chosen

Distill, Svara and CardioSense each found theirs in this kind of way. Don't skip a step.

1. **Study, by playing and filming** (one day). At least 30 references in a real browser, in five shelves: rivals · products that are calm and
   exact · great 3D and motion · real fracture, failure and test-lab imagery · explanations you can touch. For each: what it does to you, the
   principle, where it weakens, what Pager could take, times measured from the frames. Written like `svara/docs/design-research/README.md`
   (`docs/design-research/film.mjs` is a start). Open the ones already done first:
   - `E:\chandan\personal-projects\svara\docs\design-research\` (38 filmed references, ten principles, a list of worn-out looks)
   - `E:\chandan\CardioSense\plans\design-research\approach.md` and `evidence\references-v2\` (Slate, Kind, Meridian, Léo Parpeix, Igloo, Lusion, Apple Watch, Ciechanowski)
   - `E:\chandan\documind\documind-AI\DESIGN.md` (each page is a thing you know) and Distill's `docs/product/DESIGN.md` (the product's own mechanics as the picture)
   - `~/.claude/skills/chandan-design/references/taste.md` (what Chandan loved and sent back, in their words)
2. **Three worlds, moving.** The same ten seconds in three truly different worlds: *a failure spreads, the copy is broken the same way, the two
   match.* Real recorded data if it exists, otherwise a shape clearly marked as a stand-in. Each world also gets **one working product screen**,
   because a hero that can't become a tool is a poster. If two could swap logos, one of them goes.
3. **Chandan plays with all three and picks.** This is the one design decision to wait for. References and material that other AIs gather
   (with the brief Chandan keeps in `private/`) join step 1's study, judged like the rest.
4. **The chosen world, finished in one place:** the opening and the incident screen, both themes, desktop and phone, every state.
5. **Then page by page.** Each is one act that can only belong to Pager. Finish one before starting the next.
6. **Last, one pass over everything,** by fresh agents who haven't seen the plan: *what is this? would you trust it? what looks cheap?*

**The engine doesn't wait for this.** Steps 1 to 3 run beside the first phases of the [plan](PLAN.md).

## 6. The screens to design for

| Screen | Its one act | Must hold |
|---|---|---|
| **Home** | The proof plays, then it is your turn | Opens straight into the thing, not into a claim about it |
| **Incident** (the product itself) | From "it broke" to "proven" to "fixed" | Suspects with the evidence that cleared or kept them, the two failures compared, fixes with what each really did, who approved, cost, the full record. The screen an engineer would leave open all day |
| **Incidents** | See what needs you | One, none, hundreds, a storm folded into one |
| **Proof** | Check Pager's own claims | Every number with its range, sample and run file; the simple agent beside us, also where it wins |
| **Safety** | Try to make it do something bad | The refusals are real |
| **Built on** | What is HolmesGPT's, what is ours | Credit first, checked by a script |

## 7. Rules

**Keep apart from its siblings.** Distill has a "Break it" moment (a bad model is let in, caught and sent back) and Nightkeeper is a game about outages at night. So Pager has no button called "Break it" and no night-shift story; what is its own is the *second* break, on the copy, and the comparison.

**Banned:** cream or charcoal paper with a serif · one italic accent word · near-black with one neon colour · purple or blue gradients and
glows · neon grids, hacker green, Matrix text · a ball of dots as "the system" · fake browser windows · logo walls · heading over stat cards ·
grids of rounded boxes · dot maps · the 3 a.m. phone · railway or circuit-board lines · small capitals above every headline · an arrow on every
button · a metaphor explained in captions · 3D that carries no data.

**Type.** One family with a real voice for headlines, one very readable face, one mono for literal text only (queries, log lines). Open
licences. Try at least six pairings in the real headline and the real incident screen before choosing.

**Colour.** Few. One colour means **broken**, and is used for nothing else. Never colour alone: state also has a shape. Both themes are
designed, unless the chosen world gives a real reason for one.

**Motion.** Physical, quick, interruptible, and it always explains something: where a failure went, what was tried, what matched. In the product
screen everything that moves is data, or an answer to your hand. 60 frames a second on a GT 730, asleep off screen, lower sharpness before a
dropped frame. A complete still version for `prefers-reduced-motion`. No flashing.

**Time.** A real proof takes minutes. The page may play it faster, and the clock on screen says so.

**Words.** Short, plain, sure of itself. No exclamation marks, no "AI-powered". An engineer's word only where an engineer reads it. Visitors
never read "planned", "not tested" or "coming soon": show what works, with its real numbers. Results files stay exact, and a recorded run is called recorded.

**Every state:** quiet, loading, investigating, proven, **not proven**, can't tell, fix refused, approval run out, rolled back, storm, AI
provider down, very long names, one service, hundreds.

## 8. Finished means

- [ ] Hide the logo: nobody could take it for Resolve, Traversal, Linear, DocuMind or Distill
- [ ] Shown five seconds without words, a fresh agent can say what Pager does
- [ ] The incident screen would survive a day's work: readable from across the desk and close up
- [ ] 360, 390, 820, 1440 and 1920 px, light and dark, keyboard alone, less motion, no WebGL, axe clean, no console errors
- [ ] Every picture was looked at, also the ones in the middle of a movement
- [ ] Nothing on screen is invented
