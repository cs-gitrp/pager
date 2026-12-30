# Pager: Design

**Status:** direction, 24 Dec 2026. Built to the `chandan-design` bar: sketch the best version of each screen first,
then build it fully. Nothing default-looking.

## 1. The idea

**Pager is a railway signal box.** Services are stations on a line diagram; request paths are coloured lines; an
incident is a signal turning red; the investigation is the signaller's logbook where possible causes are written in
and crossed out; a fix is first run on a **siding** before it's let onto the **main line**. Production is the main
line; the staging clone is the siding; rollback is throwing the points back.

Why this and not a dashboard: on-call is about *where* a fault is and *what moves next*, which a track diagram shows at
a glance; and "test it on a siding first" makes Pager's core safety idea obvious to a non-engineer in one picture.

Identity test (hide the logo): a line diagram with a pulsing station, a logbook with struck-through entries, two
tracks side by side recovering. It can't be mistaken for DocuMind (paper and passages) or CardioSense (the heart).

## 2. What each page is

| Page | It is | Signature |
|---|---|---|
| Home | The signal box at night, and the story plays itself: a recorded incident runs from red signal to green in ~40 s | The 60-second demo, auto-played from a capsule, with "Try it live" |
| Live demo | The signal box panel: line diagram on top, Break-it levers on the left, logbook on the right, two tracks (main/siding) below | Levers you pull (Break it) with a physical throw and click |
| Incident | The logbook page for one incident: hypotheses written in, evidence pinned under each, refuted ones struck with a single clean line | The strike-through that slides refuted cards down, carrying the query that killed them |
| Benchmark | A timetable board: each fault family a row, each arm a column, flaps flip to the score; held-out rows have a different board colour | Split-flap transitions when switching splits |
| Models | Engine sheds: one card per model with its card data, metrics vs baseline | Small "engine plates" with licence and size |
| Safety | The interlocking frame: the Rule of Two table as levers that physically can't all be pulled at once | Try to pull all three levers; the frame locks |
| About / credits | A builder's plate: "Engine by HolmesGPT (CNCF)", then Pager's parts | Credit first, visibly |

## 3. Visual language

- **Line diagram:** service map laid out like a transit diagram (45° and 90° lines only, ELK layout with orthogonal
  routing, then snapped). Each request path a colour. Stations are rings; the failing one fills and pulses at the rate
  of its error burn. The causal chain is drawn as a bright overlay running *from* cause *to* symptoms.
- **Signals:** three states only: clear (green), caution (amber), danger (red), plus "unknown" (hollow). Never
  colour-only: each has a shape (circle, triangle, square, hollow ring).
- **Logbook:** warm paper surface in light theme; in dark, a lit desk lamp feel (surfaces lifted, real edges).
  Handwritten-feel annotations are *not* used; the type does the work.
- **Type:** a tight, big grotesk for headlines with one word in a book italic (e.g., "Find the cause. *Prove* it.");
  a monospaced face for queries and evidence (they are literal text); open-licence fonts only (e.g., Inter Tight,
  Newsreader italic, JetBrains Mono, **verify** licences).
- **Charts:** error-budget burn as a track gradient toward a buffer stop; main and siding share axes so recovery is
  comparable at a glance; follow the dataviz rules (one palette system, accessible in both themes).
- **Quarantine stamp:** untrusted lines shown in a recessed, hatched panel with a red stamp "untrusted text, not
  followed"; a hover shows which typed fact was extracted from it.
- **Cost ticker:** a small odometer that rolls with tokens and rupees; flips to "escalated" with the reason.

## 4. Motion

| Moment | Motion | It explains |
|---|---|---|
| Break-it lever | Lever throws with a short overshoot, a click, then the signal for that station changes | Cause and effect |
| Hypothesis written in | Card drops into the logbook with a slight settle | A new idea |
| Evidence pinned | Evidence chip slides from the station on the map into the card | Where the evidence came from |
| Refuted | A single stroke draws across, then the card slides down | Ruled out, not deleted |
| Verdict | The causal overlay runs along the lines from cause to symptoms | Propagation |
| Siding test | A train token leaves the main line onto the siding; the siding chart recovers first | Tested before production |
| Approve | Points throw; the token returns to the main line | Production change |

Transform and opacity only, springs with small overshoot, 60 fps on a GT 730; `prefers-reduced-motion` gets complete
still frames with the same information. One animation library for the project (Motion).

## 5. States to design

Empty (no incidents yet: the quiet signal box with all clear), loading (signals blinking hollow), investigation
running, can't tell (the logbook ends with "Not sure" and the three candidates side by side with "check next"),
error (provider down: "Using the smaller model; answers may be slower"), cluster asleep ("Live cluster is resting;
here is a recorded run from <date>"), approval expired, rollback happened, alert storm (many signals, one incident
card), very long service names, one service, hundreds of services (the diagram clusters into lines).

## 6. Honest labels

Replay vs live, compressed demo alert windows, untested fixes, dev vs test results, "planned" features shown quietly
only when someone reaches for them.
