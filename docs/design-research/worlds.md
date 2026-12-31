# Three worlds, one failure

**31 Dec 2026.** Step 2 of [DESIGN §5](../product/DESIGN.md). Three moving worlds, each with one working product screen, all fed by the same recorded incident. Chandan plays with all three and picks one. Nothing here is final.

**What all three must say in five silent seconds:** something broke; Pager breaks a healthy copy the same way; the two failures are the same, so that was the cause. A wrong suspect is just as visible.

| | The fit | Still water | In balance |
|---|---|---|---|
| What it is | A solid object you hold | A sheet of water seen from above | Two mobiles hanging in a room |
| The failure is | A broken face: the shape it leaves is the outage | Rings, one from each part when it really went | A lean: a part goes heavy and everything above it tips |
| The same means | The two halves close with no gap | One cancels the other and the water goes still | Both hang alike; from the front they become one |
| Not the same looks like | It jams, and light comes through | The water keeps churning, just where they differ | One leans the other way |
| Where it began | The deepest point of the break | Where the first ring came from | The plate that went heavy, and nothing below it did |
| Calm, all day | A flat, closed block | Glass-flat water | It hangs level and drifts in the air |
| Light, camera | Daylight studio, a product shot, you turn it | Light through water onto a tray, straight down | A tall quiet room, eye level, you walk round it |
| Your hand | Press, pull apart, turn, scrub the edge | Put a finger in, drop a drop, pull the copy over it | Pull an arm, clip a weight on, take it off |

**How the seeds ended up.** *The break* became **the fit**: in a real lab the shards say little and the broken face says everything ([lab.md](lab.md)). *The cone* is inside **still water**: rings in time are a cone. *The object* gave way to **in balance**, because a mobile shows cause and effect without a caption: every arm really hangs from the one that calls it.

## What every world must do

1. **The opening, about ten seconds, plays by itself and then it is yours.** Calm (the thing at rest, beautiful) → it breaks, in the real recorded order → a healthy copy arrives → a wrong suspect is tried, and visibly isn't it → the right one is tried, and it is → it asks. A visitor may grab it at any moment and it answers at once.
2. **Choose the outage.** The visitor picks what goes wrong, in a customer's words, takes their hands off and watches Pager take the call. Two recorded outages exist today; the choice sits in the page and never reads "Break it". No night, no sleeper, no phone.
3. **Accuse.** The visitor picks any of the suspects and sees the copy fail that way and the comparison.
4. **Grab time.** Drag through the minutes, both ways, at any speed. Everything on screen is a function of time and state, so it can run backwards.
5. **One product screen** (`#incident`, reached by a movement from the opening, not a page load): the incident at the moment Pager asks *may I?* The world's object is a working part of it, not a picture in a box. It holds:
   - what is wrong now and since when, in a customer's words, with the real numbers
   - the suspects, each with its verdict, how many signs were the same, and the run that says so. Three answers exist: *this was it*, *not this*, *can't tell*
   - the comparison sign by sign, exact enough for an expert: part, sign, when it began in the real one and in the copy, how big. **A mismatch always stands beside the match.**
   - the order in which parts went, and that the first to complain is not always the first to fail
   - the question *may I?* with what exactly would change, and two answers. Fixes have not been tried yet, so this part is a stand-in and says so in its small print
   - a quiet state (nothing wrong), reachable by a control, that you could leave open all day
6. **Both themes**, unless the world has a real reason for one. Desktop first at 1440x900, also right at 1920, 820 and 390 wide.
7. **Less motion:** a complete still version. **No WebGL:** the product screen still works.
8. **60 frames a second on a GT 730** at 1440x900: few draw calls, small shadow maps, resolution drops before frames do, nothing drawn when nothing moves or the tab is hidden.

## Truth

- Everything that moves is a recorded number, or an answer to your hand. Heights, delays, leans and rings come from `data/incident.js`. No invented numbers, names, companies, people or tickets.
- When the file says `standIn`, the screen says "stand-in copy" next to that suspect. Never hide it.
- It was recorded: say "recorded" and the date. The clock shows how much faster than life it plays.
- A repeat is never perfect. Show what is left over; don't round it away.
- Words are short and plain. No exclamation marks, no "AI-powered", no "root cause confirmed". No captions explaining the metaphor: if it needs one, the design is wrong.

## Never

The ban list in [DESIGN §7](../product/DESIGN.md#7-rules) and the kitsch list in [lab.md](lab.md). Also no look of a sibling: paper on a desk (DocuMind), contour hearts (CardioSense), beads, flat electric blue or orange (Distill), wool and threads (Svara), torches, shadow sheets, sand (Nightkeeper). No button called "Break it", no night story.

## How each is built

One folder, `web/worlds/<name>/`, with its own `index.html`, plain modules, three.js and its own fonts (open licence, stored in the folder). Data only through `data/incident.js`. Looked at in a real browser with `node shot.mjs`, also in the middle of movements.
