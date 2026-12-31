# In balance: how it is made

Written before building, corrected to what was built (31 Dec 2026).

1. **The thing.** Every part of the shop is one sheet of painted steel with a dead-straight top edge and a belly. Level is a room full of horizontals; an outage is the moment they aren't.
2. **Silhouettes.** Front door: a lintel with an arch cut out. Pages: one long hull. Services: melon slices. Stores: deep pans. Queue: a sheet with three scallops. Every part hangs from its main caller; the five other calls are named beside a part's numbers.
3. **What a lean says.** Angle = `hurt` x 26 degrees, at its recorded second. Down = slower, failing or busier (heavy). Up = quicker or fewer calls (light). `hurt` has no direction, so it is worked out from the raw readings (`mobile.js`, `weigh`). A part with others below it leans to the side where the trouble hangs. Turning about the wire is only air, and never means anything.
4. **The copy** is the same mobile cut hollow: rims only, for the whole visit. Slid over the real one, a rim closes round its plate; where it doesn't belong it hangs in the open. No fading, no tricks: whatever sticks out is the difference.
5. **The weight** is the suspected fault: one small turned weight, on a plate, or on the wire when the suspect is a link. Dropped where nobody ran a copy, the page says so and shows nothing.
6. **Palette.** Sage room #c3cfc2, chalk plates, ink #17231d, steel rims. Broken is lacquer red #cf2f34, on nothing else. Dark is the same room at dusk (#1f2b26), not black.
7. **Type.** Familjen Grotesk for headlines and the names on the plates, Commissioner for reading, numbers and run names.
8. **Light.** One tall window on the left, falling off along the back wall; faint pools on the floor. No shadows on the wall.
9. **Camera.** Eye level, long-ish lens (24 degrees). It frames how far both mobiles reach over the whole recording, so it stays put while you scrub. Drag the room to walk round it; both mobiles share one air, so a match holds from every side. Choose a plate or a row and its branch comes forward.
10. **Where things hang** (`HANG` in `mobile.js`) was searched for by script so that no two plates overlap in either recording, level or tipped.
11. **The opening** (`script` in `main.js`): choose an outage, or wait 3.6 s. 1.6 to 4.2 it goes, in recorded order. 3.5 a level hollow copy comes down beside it. 4.8 to 6.8 the clearest wrong suspect: it leans elsewhere, slides over, rims hang in the open. 6.9 to 9.9 the right one: the same lean, one mobile. 10.8 the question, and it is yours. Seconds after the choice begin at 1.4.
12. **Incident.** Headline on a red plate, minutes along the bottom (the line gives two thirds of itself to the part where things happen; dotted ends are squeezed), one sheet on the right: suspects, signs, the question. What differs always stands above what is the same, and each wrong suspect gets one sentence saying what gives it away.
13. **Small drawings** beside the suspects show only the parts that hang differently on that copy. The right one has none, so it is simply the mobile.
14. **Quiet.** The sheet leaves, the copy goes up, all level. A passing hand stirs the air; five seconds later it comes to rest and nothing is drawn at all.
15. **Phone.** The copy hangs below instead of beside and slides up; the sheet scrolls over the room.

16. **While the weight is in hand** the real mobile fades back, so the copy is what you aim at. With a branch chosen, the rest dims and loses its names.
17. **Signs table.** The words under a part are its size in a typical bad minute (that is how the data measures it); the two columns are the readings at the second on the clock, and say so.

**Our own choices, not the project's:** the cut-offs for *this was it / not this / can't tell* (`verdicts` in `words.js`), and "stand-in" wording for the fix.

**Try:** `?inc=2`, `?theme=dark`, `?gl=0` (no WebGL), `#incident`, `#quiet`. Keys: arrows (Shift for 30 s), Space, 1 to 9 for a suspect, S beside or on, F front, Q quiet, Esc.
