# Design research: 24 sites and products, played with and filmed

Opened on **31 December 2026** in a real browser (Edge 159, headless, its own profile, 1440x900) and filmed from the first paint. Step 1 of
[DESIGN §5](../product/DESIGN.md#5-how-the-look-is-chosen). We take principles, never a look, and nothing here proposes one.

The sheets stay on this PC in `docs/design-research/frames/` (git-ignored, because they show other people's work). Each entry names its
sheet. The script is [`film-slow.mjs`](film-slow.mjs).

**How to read the numbers**
- Every painted frame was kept with its time. Times are from the moment we pressed, about ±30 ms, on an old PC with a GT 730.
- "Changed" means the share of the screen that differs from the frame before we acted. "One colour" means the share covered by one flat colour.
- Loading times include this PC's network and are single visits, so they say "quick" or "slow", not more. Megabytes are for a visit with part
  of the site already in the browser's store, so treat them as a floor.
- When something is our guess, or failed, it says so.

**The moment we are designing for:** *it broke; Pager breaks a healthy copy the same way; the two failures match, or they don't.*

Jump to: [A. Rivals and neighbours](#a-rivals-and-neighbours) · [B. Calm and exact](#b-calm-and-exact) · [C. 3D and motion](#c-real-time-3d-and-motion) ·
[D. Explanations you can touch](#d-explanations-you-can-touch) · [What this adds up to](#what-this-adds-up-to) · [Worn out in 2026](#worn-out-in-2026) ·
[Six sheets first](#six-sheets-worth-looking-at-first)

---

## A. Rivals and neighbours

### A01 Antithesis
[antithesis.com](https://antithesis.com/) · sheet `A01-antithesis.jpg`
- **What it does to you:** you watch one line look for trouble, and find it.
- **Principle:** a line runs, splits and splits again. Each split is named at the moment it happens: "Delaying packets", "Pausing thread",
  "Killing node". About 5 s after the first line one branch turns red and ends in a cross; "Program crashed" follows 0.3 s later. Only 7% of
  the screen ever changes.
- **Where it weakens:** it is a film of about 8.6 s, with the same crash every time. The lines dimmed once under our pointer; we couldn't
  tell why. Below it: logos, "40x", three cards.
- **Pager could take:** name each act of breaking as it is done, in two words, at the place it is done.

### A02 Resolve AI
[resolve.ai](https://resolve.ai/) · sheet `A02-resolve.jpg`
- **What it does to you:** you feel sorry for the sleeper, then you scroll past twenty logos.
- **Principle:** the page's best idea is a small card far down. "Root cause confirmed · 4 hypotheses tested", then four suspects: one "Root
  cause", two "Downstream", one struck through, "Ruled out". Below it, "Approve rollback". A whole investigation in six lines.
- **Where it weakens:** "confirmed" is a word on a card. Nothing says how the other three were cleared. The hero is two film shots (sleeper,
  phone) swapping every few seconds.
- **Pager could take:** the four-line verdict, and *downstream* as its own answer. Then add what they leave out: the run that cleared each one.

### A03 incident.io
[incident.io](https://incident.io/) · sheet `A03-incident.jpg`
- **What it does to you:** you smile. The staged outage is "Everyone's Secret Santa is Matthew".
- **Principle:** one small, silly incident is told at once on a phone, in a chat, in a terminal and on a call. The phone shows your own real
  clock (11:33 when we were there). The cause can be read by anybody: one person's reply was stored and served to all 1,412 people.
- **Where it weakens:** four fake windows on a picture, all moving, so the eye never settles. Behind them the ball of dots.
- **Pager could take:** an outage a stranger can retell in one sentence. Not the windows.

### A04 Traversal
[traversal.com](https://www.traversal.com/) · sheet `A04-traversal.jpg`
- **What it does to you:** "that is a lot of dots", and nothing after that.
- **Principle:** the ball can be turned, which few heroes allow. It answers within about 33 ms and drifts on after you let go.
- **Where it weakens:** turning it teaches nothing. Every side looks the same; in our frames no dot was wrong, late or broken. Five labels
  ride on it and collide at the edge. It says "Causal Search Engine" and "1,749,612 total nodes", and shows no cause. Our cookie refusal
  didn't register, so the bar stayed in the picture.
- **Pager could take:** a test. If turning the main object doesn't change what you know, it isn't finished.

---

## B. Calm and exact

### B01 Linear
[linear.app](https://linear.app/) · sheet `B01-linear.jpg` (the home page and the app picture in it; the app itself needs an account)
- **What it does to you:** your shoulders drop.
- **Principle:** at rest, 0.2% of the screen changes in three seconds: one blinking caret. State is a shape: "In progress" is a half-filled
  hexagon, "High" is three bars. The chosen row is one step lighter, with no border and no colour. Rows are 28 px apart, all the way down.
- **Where it weakens:** 55% to 65% of the page is near-black with grey text on it, and further down some of it is hard to read even close
  up. The new home page talks mostly about agents.
- **Pager could take:** the state shapes, the 28 px row, and colour kept back until something is wrong.

### B02 Turbopuffer
[turbopuffer.com](https://turbopuffer.com/) · sheet `B02-turbopuffer.jpg`
- **What it does to you:** you trust it, because it tells you what it can't do.
- **Principle:** nothing moves at rest: no frame was painted in three seconds. The first thing is a price you can drag: from 3 GB to 13 TB
  the bill goes from $7 to $4,299, digit by digit. Beside it, the slow case (874 ms) is drawn under the fast one (14 ms), with a link to the
  test. The limits table separates what is promised from what was "seen".
- **Where it weakens:** all in one typewriter face, which tires. It has a logo wall too.
- **Pager could take:** our worst number next to our best, and *promised* kept apart from *seen*.

### B03 Perfetto
[ui.perfetto.dev](https://ui.perfetto.dev/) · sheet `B03-perfetto.jpg` (Google's viewer for system traces, with its own example)
- **What it does to you:** a wall of confetti, then the calm of being able to go anywhere in it.
- **Principle:** time is one ruler and everything obeys it. W zooms at the pointer, answering in about 20 ms; A and D walk along. Zoom, and
  the log panel keeps only the messages inside the window. Open a process and the empty rows are there at 43 ms, filled by 110 ms: the
  layout never waits for the data.
- **Where it weakens:** colour is given by name, not by state, so nothing looks wrong. Tiny text, and thin slices we couldn't select.
- **Pager could take:** one time ruler for the graph, the logs and the copy, with keys to walk it.

### B04 Honeycomb
[play.honeycomb.io](https://play.honeycomb.io/) · sheet `B04-honeycomb.jpg` (their open demo, no account)
- **What it does to you:** you see the trouble before you know what it is: one wave of slow requests climbing out of a flat band.
- **Principle:** draw a box round the odd ones and about 3 s later it has compared them with *everything else*, field by field, yellow beside
  blue. All the slow ones are POST, on one address. That is plain counting; the panel meant to write "insights" had failed.
- **Where it weakens:** 77 equal boxes and no sentence saying what they mean. A blue tour card covers a corner. Two earlier
  visits hung on a spinner for 45 s.
- **Pager could take:** "what do the broken ones share that the healthy ones don't?" as a picture.

### B05 TigerBeetle's simulator
[sim.tigerbeetle.com](https://sim.tigerbeetle.com/) · sheet `B05-tigerbeetle-sim.jpg`
- **What it does to you:** you hit a database server with a hammer, and grin.
- **Principle:** replication played as a game, at 60 fps. A red ring marks the server you aim at. The hammer lands about 0.3 s after the
  press; the server reels, red, with stars, and is up again some two seconds later. On the left every fault is an exact number (packet loss
  0%, crash 0.00%), and above them the seed, 0x0000EA51.
- **Where it weakens:** crowd, snow and blossom drown five servers. Small text on a busy picture.
- **Pager could take:** the aim shown before the blow, faults as exact numbers, and the seed always in sight, so a run can be had again.

### B06 SpaceX docking simulator
[iss-sim.spacex.com](https://iss-sim.spacex.com/) · sheet `B06-iss-docking.jpg`
- **What it does to you:** you hold your breath and press less.
- **Principle:** two things must line up, and the screen shows only what is left between them. Each value is a pair: how far off (-18.3°)
  and how fast that is changing (-0.2°/s). You are done when every green number is under 0.2. A press is answered in 70 ms by a small blue
  tick; the picture takes seconds to follow.
- **Where it weakens:** a 3 s warp tunnel for show, black with cyan, 12 px numbers.
- **Pager could take:** a match is a set of differences going to nought. Show those, not a score. Answer the hand at once, and let the truth take its time.

---

## C. Real-time 3D and motion

All of these ran on the GT 730's real graphics driver. "fps" is what the page managed there with filming off.

### C01 Igloo
[igloo.inc](https://www.igloo.inc/) · sheet `C01-igloo.jpg`
- **What it does to you:** you want to put your hand on it.
- **Principle:** one solid made of fitted blocks, in one grey-blue material. The blocks lift a little, light comes through the gaps, and they
  settle. You understand at once that it is made of parts. It arrives as a line drawing at 5 s, is solid by 7 s, and the words come at 9 s.
- **Where it weakens:** the opening means nothing. It never rests: up to 45% of the screen moves while you do nothing. 34 fps
  here, 14.6 MB, and 10 px words.
- **Pager could take:** gaps between fitted parts can carry meaning. Which part has come loose, and by how much?

### C02 Lusion
[lusion.co](https://lusion.co/) · sheet `C02-lusion.jpg`
- **What it does to you:** you stir a pile of toys, and then you wait for it.
- **Principle:** contact. A heap of thick crosses shove one another and roll out of the pointer's way. You believe the weight because each one
  moves its neighbours.
- **Where it weakens:** 9 fps on this PC. Our 1.7 s of pointer movement took 7.6 s to play out, so the feeling was gone. Black screen and a
  counter to 100 for about 6 s first; 12.3 MB. The toys stand for nothing.
- **Pager could take:** a part that fails should push the parts that lean on it. And the warning: beauty at 9 fps is a broken page.

### C03 Oryzo
[oryzo.ai](https://oryzo.ai/) · sheet `C03-oryzo.jpg` (a joke product by Lusion; Awwwards site of the month, April 2026)
- **What it does to you:** you laugh at a cork coaster, then notice you know every side of it.
- **Principle:** one object never leaves the screen: on a desk, in the dark, in a hand. The loader is its own construction drawing, so
  even the wait tells you something. The rainbow glow turns up only as a joke about AI.
- **Where it weakens:** 17 s before the scene, 27 fps at rest, 15.6 MB, and a page 56,691 px tall. We dragged the coaster and it didn't
  react (0.34% of the screen changed).
- **Pager could take:** one object through the whole story. And if it looks as if you can pick it up, you must be able to.

### C04 Basement
[basement.studio](https://basement.studio/) · sheet `C04-basement.jpg`
- **What it does to you:** you walk into a room that was a drawing a second ago.
- **Principle:** the same room twice. At about 4 s it is white lines on black; by 8 s it is lit and solid, seen from the same spot. You never
  doubt it is the same place. 57 fps here, for a whole room.
- **Where it weakens:** the room is scenery; you look round it and learn nothing. Then the logo wall. Near-black throughout.
- **Pager could take:** the *reason*, not the look: if the copy and the real system share one shape exactly, any difference between them is
  the finding. (Lines turning solid as an entrance is on the worn-out list.)

### C05 Teenage Engineering
[teenage.engineering](https://teenage.engineering/) · sheet `C05-teenage.jpg`
- **What it does to you:** you lean in.
- **Principle:** one object, one light, cut off by the edge of the screen, with a caption smaller than you expect. On screen within half a
  second, 2 MB. In 2.5 s of rest nothing was painted at all, and that stillness is what makes it look expensive.
- **Where it weakens:** there is nothing to touch. The pointer changed nothing, and it is 65% black. It is a poster.
- **Pager could take:** a healthy system should look like this: lit, still, sure of itself. Then the first movement means something.

### C06 three.js: breaking solids
[threejs.org/examples](https://threejs.org/examples/physics_ammo_break.html) · sheets `C06-three-break.jpg`, `C06b-three-glass.jpg`
- **What it does to you:** you throw a ball at a tower and flinch at what falls.
- **Principle:** the ball leaves 47 ms after the press and the foot of the tower splits. Then, over a second or two, the beam on top, which
  nobody touched, tips and comes down. That is "downstream", without a word.
- **Where it weakens:** cuts are flat and random; nothing cracks or travels. It looks like a demo.
- **Pager could take:** proof that this PC can do it: 60 fps before and after breaking, 0.7 MB. Real see-through glass, in the
  [second example](https://threejs.org/examples/webgl_materials_physical_transmission_alpha.html), drew about 29 frames a second while turning.

### C07 Bruno Simon
[bruno-simon.com](https://bruno-simon.com/) · sheet `C07-bruno-simon.jpg` (Awwwards site of the month, January 2026)
- **What it does to you:** you forget to look for his CV.
- **Principle:** no instructions beyond arrow keys. We drove into a crate; it blew up, and the letters of his name scattered. They *stayed*
  scattered as long as we filmed. Nothing tidied itself, so what we did felt real.
- **Where it weakens:** 15 s before you can start; our click there seemed to do nothing until we pressed a key. 15 to 20 fps on this PC.
  Purple neon.
- **Pager could take:** what you break stays broken until somebody mends it. A failure that heals itself for show is not one.

### C08 Why Zero
[why.zero.university](https://why.zero.university/) · sheet `C08-why-zero.jpg` (Awwwards site of the month, September 2026)
- **What it does to you:** you draw a circle without being asked twice.
- **Principle:** the first act *is* the idea. A finger traces a ring, over and over: "Draw a zero". Your own stroke uncovers the picture from
  32 ms, and closing the ring opens the site. No paragraph comes first. 60 fps, 3.8 MB.
- **Where it weakens:** after that you only scroll: clouds, petals, columns, two reaching hands, script lettering. "+100 XP" cheapens it.
- **Pager could take:** let the first gesture be the proof itself, and show the gesture instead of explaining it.

---

## D. Explanations you can touch

### D01 Mechanical Watch
[ciechanow.ski](https://ciechanow.ski/mechanical-watch/) · sheets `D01-ciechanowski-watch.jpg`, `P02-watch-phone.jpg`
- **What it does to you:** you pull a watch apart and it doesn't frighten you.
- **Principle:** one slider goes from a closed watch to all its layers, answers in 43 ms, and stays exactly where you leave it. Drag to turn
  it. A part has the same colour in the picture and in the sentence about it, so you never hunt. 93 drawings, each doing one thing, and it
  all works the same at 390 px.
- **Where it weakens:** it is an article 74,965 px long. Nobody reads that with a shop down.
- **Pager could take:** one control from whole to opened, and the word and the part always in the same colour.

### D02 Why Momentum Really Works
[distill.pub](https://distill.pub/2017/momentum/) · sheet `D02-distill-momentum.jpg`
- **What it does to you:** you drag one knob and see a calm curve go mad.
- **Principle:** there is no play button. The *whole* path is on screen, and it is redrawn while your finger moves (first change inside about
  50 to 100 ms). You can also drag the starting point, and the entire result changes with it. You learn by trying to be wrong.
- **Where it weakens:** heavy mathematics follows straight away, and most visitors will stop there.
- **Pager could take:** show the full outcome of a suspicion at once, not as a film. Let the visitor move the starting point and see which
  results it would have caused.

### D03 earth
[earth.nullschool.net](https://earth.nullschool.net/) · sheet `D03-earth-nullschool.jpg`
- **What it does to you:** you go quiet.
- **Principle:** real weather and almost no interface: one word in a corner. While you turn the globe the wind lines vanish and only coast and
  colour stay; they come back about a second after you let go. That is how it stays light (0.8 MB). Press any place: a small ring and two
  lines of numbers within 200 ms.
- **Where it weakens:** nothing says what green means. A newcomer sees beauty, not wind speed. 59% black.
- **Pager could take:** drop detail while the hand moves, bring it back at rest. And every point can be pressed for its number.

### D04 Seismic Waves
[earthscope.org](https://www.earthscope.org/app/swaves/) · sheet `D04-seismic-waves.jpg` (the 2004 Sumatra earthquake)
- **What it does to you:** you see one moment travel through a planet.
- **Principle:** two views of one truth. On the right, waves run out from a single point. On the left, each station's line starts to shake only
  when the wave gets there. Stations are sorted by distance, so the arrivals make a slope, and the slope points back to where and when it
  began. (In our 24 s only the nearest had been reached; the loading picture shows the whole slope.) 60 fps.
- **Where it weakens:** old-fashioned: tiny overlapping letters, a box of buttons.
- **Pager could take:** the slope. Sort services by distance from a suspect; if the first bad minutes don't line up, doubt it.

### D05 The Wisdom and/or Madness of Crowds
[ncase.me/crowds](https://ncase.me/crowds/) · sheet `D05-ncase-crowds.jpg`
- **What it does to you:** you cheer for a rumour.
- **Principle:** one step about every 0.75 s, slow enough to follow. Whoever catches it next gets a red halo *before* they turn. They also
  get a hat, so colour isn't the only sign. While it runs, the page greys, drawing is locked, and the button becomes "reset & re-draw".
- **Where it weakens:** a cartoon, half an hour long, and every link counts the same. The line we drew didn't take, and nothing said why.
- **Pager could take:** mark what will break next before it breaks. If the mark is right, the visitor has seen a forecast come true.

### D06 RaftScope
[raft.github.io](https://raft.github.io/raftscope/index.html) · sheet `D06-raftscope.jpg`
- **What it does to you:** you undo an election with your thumb.
- **Principle:** five servers and one time bar. We stopped a server and it went grey. Then we pulled time back: it came alive, votes were
  un-cast, the election had not happened (first change 107 ms). The speed is written on the screen, "1/100x". Paused, every message grows
  an arrow, so the still picture says as much as the moving one.
- **Where it weakens:** plain as a textbook. Pressing a server opens a box over everything.
- **Pager could take:** time you can pull both ways, its speed always written, and arrows whenever motion is off.

---

## What failed, and what we swapped

- **Lichess** asked "Verify you are human". We didn't answer; RaftScope took its place.
- **Grids 03 by Obys** (site of the month, November 2026) also asked; dropped. **Santioni Spirits** (October 2026) asked our age; Why Zero took its place.
- **Grafana Play** still had loading panels after 11 s; Honeycomb took its place. **TigerBeetle's** home page gave way to its simulator.
- No race replay we found opened without an account, so there is none here.
- Honeycomb worked only on a later visit. Perfetto's thin slices, Oryzo's coaster and our drawn line in Crowds never did what we wanted.
- Phones: only Turbopuffer (`P01-turbopuffer-phone.jpg`) and the watch (`P02-watch-phone.jpg`) were filmed at 390 px. Both hold up. The 3D sites were not.

---

## What this adds up to

Ten principles for Pager. They say what the screen must do, not what it should look like.

1. **A match is a difference that goes to nought.** Show each thing that has to agree (which services, in what order, how badly) and how far off it still
   is. Never one score. *(B06)*
2. **Arrival times point back to the start.** Show the spread, and beside it the minute each service went bad, sorted by distance from the
   suspect. The right suspect should make a clean slope and a wrong one a muddle. That is a hope until our recorded runs show it: a shop
   may fail faster than its minutes can tell. *(D04, D05)*
3. **The copy and the real system share one shape exactly.** Same places, same size, same clock, so the eye finds the difference by itself. Say
   which is which in words as well as in the drawing. *(C04, C01)*
4. **Show a suspicion's whole outcome at once, and let the visitor move it.** Being wrong by hand teaches more than watching us be right.
   With recorded runs, they may only move it to places we really ran. *(D02, C08)*
5. **Every suspect gets an answer, with the run that gave it.** *Cause, downstream, ruled out, can't tell.* Resolve shows the first three on a
   card; no rival we saw shows the run. *(A02, C06)*
6. **Time can be pulled both ways, and its speed is written on the screen.** One ruler moves the graph, the logs and the copy together.
   Stopped, arrows say what the motion said. *(D06, B03)*
7. **Aim, name, then break.** Mark the target first, say the act in two words where it happens, keep the exact setting and the seed in sight.
   What is broken stays broken until it is mended. *(B05, A01, C07)*
8. **Compare the odd ones with everything else, and end with a sentence.** Honeycomb finds the difference and leaves you to say it. Pager
   should say it. *(B04)*
9. **Rest is still.** A healthy system paints almost nothing, so the first movement is news. State is a shape before it is a colour. *(C05, B01, B02)*
10. **It must feel instant on this PC.** Answer the hand within 100 ms even when the truth takes minutes, and drop detail while the hand
    moves. Solid pieces breaking held 60 fps here; the three heaviest scenes ran at 9 to 27. *(C06, D03, B06)*

One more, about trust: put our worst number beside our best, and *promised* apart from *seen* (B02).

---

## Worn out in 2026

Seen three times or more, counting our quick first pass (Cleric, Rootly, Modal, Oxide, Railway and others).

| Look | Where |
|---|---|
| A wall of customer logos | Antithesis, Resolve, incident.io, Traversal, Turbopuffer, Basement, Cleric, Rootly |
| Near-black page, often with one glowing colour | Linear, Basement, Teenage Engineering, Modal, Oxide, Docking |
| Three big numbers or three cards in a row | Antithesis, Resolve, Cleric, Rootly |
| A made-up app window floating on a picture | incident.io, Traversal, Rootly, Cleric |
| A ball of dots | Traversal, incident.io, Modal |
| A full-screen wait with a counter or a ring | Lusion, Oryzo, Bruno Simon |
| A line drawing that turns solid as the entrance | Basement, Igloo, Oryzo |
| One object turning over a very long scroll, words fading beside it | Oryzo, Igloo, Why Zero |
| Bookish or script lettering to look wise | Antithesis, incident.io, Cleric, Why Zero |
| Tiny typewriter labels and numbered headings | Igloo, Resolve, Rootly |

The line drawing matters most to us. It is the obvious way to draw "the copy", and everybody is using it as an entrance. If Pager uses it, the lines
must *mean* the copy for the whole visit, not only for the first two seconds.

---

## Six sheets worth looking at first

1. `D04-seismic-waves.jpg`: one start, many arrivals, and the slope between them.
2. `D06-raftscope.jpg`: time pulled back until the failure hasn't happened.
3. `B04-honeycomb.jpg`: the odd ones boxed, then compared with the rest.
4. `C06-three-break.jpg`: the beam nobody touched.
5. `B06-iss-docking.jpg`: two things lining up, told as numbers going to nought.
6. `D01-ciechanowski-watch.jpg`: one slider from whole to opened.
