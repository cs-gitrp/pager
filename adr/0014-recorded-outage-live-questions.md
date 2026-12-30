# ADR 0014: The outage is recorded, the questions are live

**Status:** accepted, 30 Dec 2026. Replaces the live demo cluster of the first plan.

## Context

The shop alone asks for 6 GB of memory, with its monitoring about 10 to 14. No free host keeps that running. A demo that is asleep when the recruiter comes is worse than none. And a real proof takes minutes, not 60 seconds.

## Decision

- The site plays **real recorded incidents**. Metrics, logs and traces are served from the recording, so every query a visitor sees is really asked and answered.
- **Every suspect and every fix a visitor can pick was really run beforehand.** Nothing is invented on the spot, nothing is faked.
- The clock on the screen shows the real time an experiment took, and that the page plays it faster.
- A live agent run is offered while the free quota lasts (90% of it at most); after that a recorded one. The page says which.
- One command sets the whole thing up live in a Codespace, for whoever wants to break it themselves.

## Consequences

- Always awake, no abuse problem, no cost, and it works on a phone.
- About 10 show incidents x 20 suspects, plus their fixes, must be run ahead.
- The words *recorded* and the date are on the page. Never "live" for something that isn't.
