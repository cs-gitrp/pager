# ADR 0008: Read untrusted telemetry in quarantine (Rule of Two)

**Status:** accepted (planning), 24 Dec 2026

## Context

Logs, span attributes, event messages, pod names, alert annotations and commit messages can be written by anyone who
can make a service emit text. An agent that reads them and can act is a prompt-injection target.

## Options

| Option | For | Against |
|---|---|---|
| Delimit and warn in the prompt | Easy | Known to fail against determined injections |
| Classifier to filter injections | Catches common attacks | Misses novel ones; still feeds raw text to the planner |
| **Quarantine + Rule of Two** (CaMeL-style: privileged planner never sees raw untrusted text; tool-less, schema-locked reader extracts typed facts) | Structural guarantee for actions; testable | Some information lost in extraction; extra model call |

## Decision

Parsers (Drain3, field extraction) and a tool-less quarantined model with XGrammar-locked output produce typed facts
and opaque refs. Planner and remediator prompts are assembled only from typed fields (a CI test checks). No component
holds untrusted input, sensitive access and state change at once. Text-derived facts may raise hypotheses but never
refute them.

## Consequences

- Measured with adversarial episodes and red-team suites (PB6, PB7).
- A human can still view raw lines in the UI, clearly marked untrusted.
- The reader's schema must grow carefully; each new field is reviewed for what text it lets through.
