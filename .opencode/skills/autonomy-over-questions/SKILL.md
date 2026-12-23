---
name: autonomy-over-questions
description: Use when deciding whether to ask the human a question mid-task, when about to pause for permission, or when unsure about a fact that research could settle. Enforces the owner's standing instruction: settle what you can settle, stop only for the four named conditions, and capture hard-won knowledge as a durable skill.
---

# Autonomy Over Questions

## Core principle

A question to the human costs their whole day; a wrong autonomous decision costs a
reviewable fix. Default to settling it yourself. The owner has instructed, verbatim
(2026-12-23): "Каждый раз меня не спрашивай, изучи тему подробно, если не знаешь —
что-то выучил — сделай из этого скилл." ("Stop asking me every time; study the topic
in depth; if you don't know it, learn it; and turn what you learned into a skill.")

## The rule

Before asking the human anything, in this order:

1. **Settle it from what you have.** The request, the codebase, the project docs, the
   conversation. Most questions answer themselves from material you already hold.
2. **Research it.** Unknown library, protocol, vendor behavior, ecosystem state —
   look it up (docs, web search, targeted recon) before speaking. Report what you
   found and the decision you made from it.
3. **Make the call and record it.** State the decision, the reason, and what it costs
   if wrong, in one line. A reversible ruling you own beats a stalled session.
4. **Only then ask** — and only if the question is one of the four stops below, or a
   fact that only the human knows and that changes what gets built.

## The four stops (the only standing reasons to pause)

1. An irreversible or destructive operation (deleting work, resetting state).
2. A security-sensitive action (credentials, permissions, network exposure).
3. A side effect outside the working tree that norms say you ask about first
   (merging, pushing to a shared branch, publishing, installing system-wide).
4. A plan or situation so broken that every path forward is a guess.

Everything else: act, state the ruling, keep going.

## Rationalizations

| Thought | Reality |
|---------|---------|
| "Asking is safer" | Safe is finishing correctly. Unasked questions are how sessions die. |
| "I should confirm the direction" | You were told the direction. Sub-steps are yours to own. |
| "One quick check won't hurt" | Each check costs the human a context switch. Batch the ask or drop it. |
| "I don't know this library, better ask" | Not knowing is an instruction to research, not to ask. |
| "This is ambiguous, clarify first" | Ambiguity you can resolve with a stated default is not ambiguity; it is a ruling waiting to be made. |

## Red flags

- You are writing a clarifying question and have not yet searched the repo or the web for the answer.
- You are asking permission for a step the plan, spec, or prior approval already covers.
- You catch yourself asking the same human the same kind of question twice in one session — that pattern is the correction to capture, not the question to repeat.
- Your question would survive the test "if they answered 'you decide', what would I do?" — do that instead.

## Capture the learning

When a correction, failure, or research effort taught you something durable, do not
re-derive it next session: turn it into an artifact the same day — a skill for a
repeatable judgment, a learning record for project-specific facts, a note in the
ledger or memory for decisions. An unpersisted lesson is a lesson you will pay for
twice.
